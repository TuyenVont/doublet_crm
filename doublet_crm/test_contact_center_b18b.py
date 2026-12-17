import unittest
from datetime import timedelta

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import cint, now_datetime

from doublet_crm import report_tools, reports, zalo_inbox
from doublet_crm.api import contact_center, notifications
from doublet_crm.zalo_oa import CONVERSATION, MESSAGE, SOURCE, external_key


class TestContactCenterB18b(FrappeTestCase):
    def setUp(self):
        self.previous_user = frappe.session.user
        self.run_id = frappe.generate_hash(length=8)
        frappe.set_user("Administrator")
        self.sales1 = self._ensure_user("b18b-sales1@example.com", "B18b Sales One", ["Sales User"])
        self.sales2 = self._ensure_user("b18b-sales2@example.com", "B18b Sales Two", ["Sales User"])
        self.manager = self._ensure_user("b18b-manager@example.com", "B18b Manager", ["Sales Manager"])
        self._configure_settings()

    def tearDown(self):
        frappe.set_user(self.previous_user)
        frappe.db.rollback()

    def _ensure_user(self, email, full_name, roles):
        if frappe.db.exists("User", email):
            doc = frappe.get_doc("User", email)
        else:
            doc = frappe.get_doc({
                "doctype": "User",
                "email": email,
                "first_name": full_name,
                "user_type": "System User",
                "send_welcome_email": 0,
            })
            doc.insert(ignore_permissions=True)
        doc.enabled = 1
        doc.user_type = "System User"
        existing = {r.role for r in doc.roles}
        for role in roles:
            if role not in existing:
                doc.append("roles", {"role": role})
        doc.save(ignore_permissions=True)
        frappe.clear_cache(user=email)
        return email

    def _configure_settings(self):
        doc = frappe.get_single("DoubleT Contact Center Settings")
        doc.sla_enabled = 1
        doc.frt_warning_minutes = 15
        doc.frt_breach_minutes = 30
        doc.save(ignore_permissions=True)

    def _create_zalo_conversation(self, suffix, assigned_to=None, created_at=None):
        ext_user = f"b18b-{self.run_id}-{suffix}"
        oa_id = "oa-b18b-1"
        conv_name = external_key(SOURCE, oa_id, ext_user)
        if not frappe.db.exists(CONVERSATION, conv_name):
            doc = frappe.get_doc({
                "doctype": CONVERSATION,
                "source": SOURCE,
                "oa_id": oa_id,
                "external_user_id": ext_user,
                "handling_status": "Waiting",
                "identity_status": "Pending",
            })
            doc.insert(ignore_permissions=True)
            updates = {}
            if assigned_to:
                updates["assigned_to"] = assigned_to
                updates["handling_status"] = "In Progress"
            if created_at:
                updates["creation"] = created_at
            if updates:
                frappe.db.set_value(CONVERSATION, doc.name, updates, update_modified=False)
        return frappe.get_doc(CONVERSATION, conv_name)

    def _add_zalo_message(self, conv, ext_msg_id, direction, content, sent_at, *, is_auto_reply=0, is_internal_note=0):
        doc = frappe.get_doc({
            "doctype": MESSAGE,
            "conversation": conv.name,
            "source": SOURCE,
            "oa_id": conv.oa_id,
            "external_message_id": f"{self.run_id}-{ext_msg_id}",
            "direction": direction,
            "content": content,
            "sent_at": sent_at,
            "is_simulated": 1 if not is_internal_note else 0,
            "is_auto_reply": is_auto_reply,
            "is_internal_note": is_internal_note,
        })
        doc.insert(ignore_permissions=True)
        return doc

    def test_x21_internal_note_anti_leak_and_frt_isolation(self):
        base = now_datetime() - timedelta(minutes=20)
        conv = self._create_zalo_conversation("anti-leak", assigned_to=self.sales1, created_at=base)
        self._add_zalo_message(conv, "in-1", "inbound", "Hello, need help", base)

        frappe.set_user(self.sales1)
        note = contact_center.save_internal_note(
            channel="zalo",
            target_id=conv.name,
            content=f"Internal check @{self.sales2}",
            request_id="req-zalo-note-1",
        )
        self.assertEqual(cint(note["is_internal_note"]), 1)
        self.assertEqual(cint(note["is_simulated"]), 0)

        # FRT & Needs reply must remain unaffected by internal notes
        msgs = frappe.get_all(
            MESSAGE,
            filters={"conversation": conv.name, "source": SOURCE, "oa_id": conv.oa_id},
            fields=["name", "direction", "sent_at", "creation", "is_auto_reply", "is_internal_note"],
            page_length=0,
        )
        metrics, latest = zalo_inbox._response_metrics(msgs, now_datetime())
        self.assertEqual(metrics["reply_status"], "Needs reply")
        self.assertIsNone(metrics["first_response_seconds"])
        self.assertEqual(latest.direction, "inbound")

        page = zalo_inbox.get_messages(conv.name)
        self.assertTrue(any(cint(m.get("is_internal_note")) == 1 for m in page["messages"]))

    def test_x21_mention_notification_dedupe_and_navigation(self):
        base = now_datetime() - timedelta(minutes=10)
        conv = self._create_zalo_conversation("mention", assigned_to=self.sales1, created_at=base)
        frappe.set_user(self.sales1)

        users = contact_center.list_mentionable_users()
        names = {u["name"] for u in users}
        self.assertIn(self.sales2, names)
        self.assertNotIn("Guest", names)

        # Mention sales2 AND self (sales1); self-mention must NOT create notification
        content = f"Please check @{self.sales2} and @{self.sales1}"
        contact_center.save_internal_note(
            channel="zalo",
            target_id=conv.name,
            content=content,
            request_id="req-mention-1",
        )
        # Replay with same request_id must be idempotent (no duplicate notification)
        contact_center.save_internal_note(
            channel="zalo",
            target_id=conv.name,
            content=content,
            request_id="req-mention-1",
        )

        frappe.set_user(self.sales1)
        self_notifs = frappe.get_all(
            "Notification Log",
            filters={"for_user": self.sales1, "document_type": CONVERSATION, "document_name": conv.name, "type": "Mention"},
        )
        self.assertEqual(len(self_notifs), 0)

        frappe.set_user(self.sales2)
        notifs = notifications.get_notifications()
        matched = [n for n in notifs["items"] if n.get("document_name") == conv.name and n.get("type") == "Mention"]
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["channel"], "zalo")
        self.assertEqual(matched[0]["conversation"], conv.name)
        self.assertIn(conv.name, matched[0]["link"])

    def test_x21_rbac_four_roles(self):
        conv = self._create_zalo_conversation("rbac", assigned_to=self.sales1)

        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            contact_center.list_mentionable_users()
        with self.assertRaises(frappe.PermissionError):
            contact_center.save_internal_note(channel="zalo", target_id=conv.name, content="nope", request_id="g1")

        # Sales2 cannot add note to Sales1's conversation
        frappe.set_user(self.sales2)
        with self.assertRaises(frappe.PermissionError):
            contact_center.save_internal_note(channel="zalo", target_id=conv.name, content="cross", request_id="s2")

        # Manager & Admin can
        frappe.set_user(self.manager)
        res = contact_center.save_internal_note(channel="zalo", target_id=conv.name, content="mgr note", request_id="m1")
        self.assertEqual(cint(res["is_internal_note"]), 1)

    def test_x22_frt_sla_csat_report_and_csv_export(self):
        now = now_datetime().replace(hour=12, minute=0, second=0, microsecond=0)
        today = str(now.date())

        # Conv 1 (sales1): FRT 5m -> on_track, CSAT 5
        c1 = self._create_zalo_conversation("rep-1", assigned_to=self.sales1, created_at=now - timedelta(minutes=30))
        self._add_zalo_message(c1, "c1-in", "inbound", "Hi", now - timedelta(minutes=30))
        self._add_zalo_message(c1, "c1-auto", "outbound", "Auto", now - timedelta(minutes=29), is_auto_reply=1)
        self._add_zalo_message(c1, "c1-note", "outbound", "Note", now - timedelta(minutes=28), is_internal_note=1)
        self._add_zalo_message(c1, "c1-out", "outbound", "Reply", now - timedelta(minutes=25))
        frappe.db.set_value(CONVERSATION, c1.name, {"handling_status": "Resolved", "resolved_at": now - timedelta(minutes=20)}, update_modified=False)
        frappe.set_user(self.sales1)
        contact_center.record_csat(conversation=c1.name, rating=5, comment="=SUM(A1)")

        # Conv 2 (sales2): FRT 20m -> warning, CSAT 3
        frappe.set_user("Administrator")
        c2 = self._create_zalo_conversation("rep-2", assigned_to=self.sales2, created_at=now - timedelta(minutes=50))
        self._add_zalo_message(c2, "c2-in", "inbound", "Help", now - timedelta(minutes=50))
        self._add_zalo_message(c2, "c2-out", "outbound", "On it", now - timedelta(minutes=30))
        frappe.db.set_value(CONVERSATION, c2.name, {"handling_status": "Resolved", "resolved_at": now - timedelta(minutes=20)}, update_modified=False)
        frappe.set_user(self.sales2)
        contact_center.record_csat(conversation=c2.name, rating=3, comment="Okay")

        # Conv 3 (sales2): FRT 40m -> breached, no CSAT
        frappe.set_user("Administrator")
        c3 = self._create_zalo_conversation("rep-3", assigned_to=self.sales2, created_at=now - timedelta(minutes=60))
        self._add_zalo_message(c3, "c3-in", "inbound", "Urgent", now - timedelta(minutes=60))
        self._add_zalo_message(c3, "c3-out", "outbound", "Sorry", now - timedelta(minutes=20))

        # Manager sees all 3
        frappe.set_user(self.manager)
        data = reports.get_contact_center_frt_csat(start_date=today, end_date=today, channel="Zalo OA")
        summary = data["summary"]
        self.assertGreaterEqual(summary["total_conversations"], 3)
        self.assertGreaterEqual(summary["sla_counts"]["on_track"], 1)
        self.assertGreaterEqual(summary["sla_counts"]["warning"], 1)
        self.assertGreaterEqual(summary["sla_counts"]["breached"], 1)
        self.assertIsNotNone(summary["avg_frt_minutes"])
        self.assertIsNotNone(summary["median_frt_minutes"])
        self.assertIsNotNone(summary["avg_csat"])
        self.assertGreaterEqual(summary["csat_distribution"]["5"], 1)
        self.assertGreaterEqual(summary["csat_distribution"]["3"], 1)
        self.assertTrue(any(row["owner"] == self.sales1 for row in data["agent_breakdown"]))

        # CSV export with UTF-8 BOM
        csv_res = report_tools.export_report("contact-center-frt-csat", {"start_date": today, "end_date": today, "channel": "Zalo OA"})
        self.assertTrue(csv_res["content"].startswith("\ufeff"))
        self.assertEqual(csv_res["mime_type"], "text/csv;charset=utf-8")

        # Sales1 sees only their own
        frappe.set_user(self.sales1)
        s1_data = reports.get_contact_center_frt_csat(start_date=today, end_date=today, channel="Zalo OA")
        self.assertFalse(s1_data["can_filter_owner"])
        self.assertTrue(all(r["owner"] == self.sales1 for r in s1_data["rows"]))
        with self.assertRaises(frappe.PermissionError):
            reports.get_contact_center_frt_csat(start_date=today, end_date=today, owner=self.sales2)

        # Guest blocked 403
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            reports.get_contact_center_frt_csat(start_date=today, end_date=today)
