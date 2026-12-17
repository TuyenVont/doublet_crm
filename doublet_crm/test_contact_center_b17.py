from datetime import datetime, timedelta
from email.message import EmailMessage
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.email.receive import InboundMail
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_datetime

from doublet_crm import email_inbound, email_inbox
from doublet_crm.api import contact_center as cc
from doublet_crm.patches.setup_zalo_lead_source import execute as setup_zalo_source
from doublet_crm.zalo_inbox import get_conversation_info, get_messages, list_conversations, save_mock_reply
from doublet_crm.zalo_oa import CONVERSATION, MESSAGE, receive_mock_text
from doublet_crm.zalo_workflow import EVENT, update_conversation


class TestContactCenterB17(FrappeTestCase):
    def setUp(self):
        self.previous_user = frappe.session.user
        frappe.set_user("Administrator")
        setup_zalo_source()
        if not frappe.db.exists("DoubleT Lead Source", "Email"):
            frappe.get_doc({"doctype": "DoubleT Lead Source", "source_name": "Email"}).insert(ignore_permissions=True)
        self.tag = frappe.generate_hash(length=8)
        self.oa_id = f"oa-b17-{self.tag}"
        self._reset_cc_settings()

    def tearDown(self):
        frappe.set_user("Administrator")
        self._reset_cc_settings()
        frappe.set_user(self.previous_user)

    def _reset_cc_settings(self):
        doc = frappe.get_single(cc.SETTINGS_DOCTYPE)
        doc.sla_enabled = 1
        doc.enable_sla_notifications = 1
        doc.frt_warning_minutes = 15
        doc.frt_breach_minutes = 30
        doc.business_hours_timezone = "Asia/Ho_Chi_Minh"
        doc.working_days = "Mon,Tue,Wed,Thu,Fri"
        doc.work_start_time = "08:30"
        doc.work_end_time = "17:30"
        doc.enable_auto_reply = 0
        doc.auto_reply_message = cc.DEFAULT_SETTINGS["auto_reply_message"]
        doc.enable_auto_assignment = 0
        doc.set("queue_members", [])
        doc.last_assigned_user = None
        doc.save(ignore_permissions=True)

    def _create_user(self, label, roles):
        user = frappe.get_doc({
            "doctype": "User",
            "email": f"{label}-{self.tag}-{frappe.generate_hash(length=4)}@example.com",
            "first_name": label,
            "send_welcome_email": 0,
        }).insert(ignore_permissions=True)
        user.add_roles(*roles)
        return user.name

    def _receive_zalo(self, user_suffix="u1", msg_suffix=None, sent_at="2026-12-16T10:00:00+07:00", content="Xin tư vấn"):
        return receive_mock_text(
            oa_id=self.oa_id,
            external_user_id=f"{user_suffix}-{self.tag}",
            external_message_id=msg_suffix or f"msg-{frappe.generate_hash(length=8)}",
            content=content,
            sent_at=sent_at,
        )

    def _act(self, conversation, action, **kwargs):
        version = get_conversation_info(conversation)["version"]
        return update_conversation(conversation, action, frappe.generate_hash(length=16), version, **kwargs)

    def test_ext21_and_cc07_sla_thresholds_filters_and_deduplicated_alerts(self):
        manager = self._create_user("Mgr", ["Sales Manager"])
        agent = self._create_user("Agent", ["Sales User"])

        frappe.set_user(manager)
        with self.assertRaises(frappe.ValidationError):
            cc.save_settings({"frt_warning_minutes": 20, "frt_breach_minutes": 20})
        saved = cc.save_settings({
            "sla_enabled": 1,
            "enable_sla_notifications": 1,
            "frt_warning_minutes": 10,
            "frt_breach_minutes": 25,
        })
        self.assertEqual((saved["frt_warning_minutes"], saved["frt_breach_minutes"]), (10, 25))

        frappe.set_user("Administrator")
        t0 = datetime(2026, 12, 16, 9, 0, 0)
        with patch("doublet_crm.zalo_oa._parse_sent_at", return_value=t0):
            conv = self._receive_zalo("sla-cust")["conversation"]
        self._act(conv, "Assign", assignee=agent)

        # At +5m: on_track (20m remaining)
        with patch("doublet_crm.zalo_inbox.now_datetime", return_value=t0 + timedelta(minutes=5)):
            info = get_conversation_info(conv)
            self.assertEqual(info["sla_status"], "on_track")
            self.assertEqual(info["sla_remaining_seconds"], 20 * 60)
            self.assertEqual(info["sla_overdue_seconds"], 0)
            self.assertEqual(cc.dispatch_due_sla_alerts(now=t0 + timedelta(minutes=5)), [])

        # At +12m: warning (13m remaining) -> 1 alert batch, repeat call -> 0 duplicate alerts
        with patch("doublet_crm.zalo_inbox.now_datetime", return_value=t0 + timedelta(minutes=12)):
            listed = list_conversations(oa_id=self.oa_id, sla_status="warning")
            self.assertEqual([r["name"] for r in listed["conversations"]], [conv])
            self.assertEqual(listed["sla_summary"]["warning"], 1)
            self.assertEqual(listed["sla_summary"]["at_risk"], 1)

        first_warn = cc.dispatch_due_sla_alerts(now=t0 + timedelta(minutes=12))
        self.assertEqual(len(first_warn), 1)
        self.assertEqual(first_warn[0]["sla_status"], "warning")
        self.assertIn(agent, first_warn[0]["recipients"])
        self.assertIn(manager, first_warn[0]["recipients"])
        # Repeat at +14m in same warning stage -> 0 duplicate alerts
        self.assertEqual(cc.dispatch_due_sla_alerts(now=t0 + timedelta(minutes=14)), [])

        # At +30m: breached (5m overdue) -> escalates once to breached, repeat -> 0 duplicate alerts
        with patch("doublet_crm.zalo_inbox.now_datetime", return_value=t0 + timedelta(minutes=30)):
            info = get_conversation_info(conv)
            self.assertEqual(info["sla_status"], "breached")
            self.assertEqual(info["sla_remaining_seconds"], 0)
            self.assertEqual(info["sla_overdue_seconds"], 5 * 60)
            breached_list = list_conversations(oa_id=self.oa_id, sla_status="breached")
            self.assertEqual([r["name"] for r in breached_list["conversations"]], [conv])

        first_breach = cc.dispatch_due_sla_alerts(now=t0 + timedelta(minutes=30))
        self.assertEqual(len(first_breach), 1)
        self.assertEqual(first_breach[0]["sla_status"], "breached")
        self.assertEqual(cc.dispatch_due_sla_alerts(now=t0 + timedelta(minutes=35)), [])

        # Agent accepts and replies -> leaves Needs reply & SLA status becomes None
        frappe.set_user(agent)
        self._act(conv, "Accept")
        with patch("doublet_crm.zalo_inbox.now_datetime", return_value=t0 + timedelta(minutes=31)):
            save_mock_reply(conv, "Đã phản hồi khách")
            replied = get_conversation_info(conv)
            self.assertEqual(replied["reply_status"], "Replied")
            self.assertIsNone(replied["sla_status"])

    def test_cc05_business_hours_auto_reply_zalo_and_email_dedupe_and_bounce_guard(self):
        cc.save_settings({
            "business_hours_timezone": "Asia/Ho_Chi_Minh",
            "working_days_list": ["Mon", "Tue", "Wed", "Thu", "Fri"],
            "work_start_time": "08:30",
            "work_end_time": "17:30",
            "enable_auto_reply": 1,
            "auto_reply_message": "Ngoài giờ làm việc — DoubleT sẽ phản hồi lúc 08:30.",
        })

        # 1) Within business hours (Wednesday 10:00+07:00): no auto-reply
        in_hours = self._receive_zalo("bh-in", sent_at="2026-12-16T10:00:00+07:00")
        msgs_in = get_messages(in_hours["conversation"])["messages"]
        self.assertEqual(len(msgs_in), 1)
        self.assertEqual(msgs_in[0]["direction"], "inbound")

        # 2) Out of business hours (Friday 19:00+07:00 + Saturday 09:00+07:00 = SAME weekend off-hours window!)
        fri_night = self._receive_zalo("bh-out", msg_suffix="fri-1", sent_at="2026-12-18T19:00:00+07:00")
        conv = fri_night["conversation"]
        sat_morn = self._receive_zalo("bh-out", msg_suffix="sat-2", sent_at="2026-12-19T09:00:00+07:00")
        self.assertEqual(sat_morn["conversation"], conv)

        thread_msgs = get_messages(conv)["messages"]
        auto_replies = [m for m in thread_msgs if m["is_auto_reply"]]
        self.assertEqual(len(auto_replies), 1, "Must send only 1 auto-reply in the same off-hours window")
        self.assertEqual(auto_replies[0]["direction"], "outbound")
        self.assertEqual(auto_replies[0]["is_simulated"], 1)
        # Conversation MUST remain Needs reply for a real human response!
        info = get_conversation_info(conv)
        self.assertEqual(info["reply_status"], "Needs reply")
        self.assertIsNone(info["first_response_seconds"])

        # 3) Next off-hours window (Monday night 20:00+07:00): triggers 1 fresh auto-reply
        self._receive_zalo("bh-out", msg_suffix="mon-night", sent_at="2026-12-21T20:00:00+07:00")
        thread_msgs_after = get_messages(conv)["messages"]
        self.assertEqual(len([m for m in thread_msgs_after if m["is_auto_reply"]]), 2)

        # 4) Email channel out-of-hours auto-reply & bounce exclusion
        mailbox_addr = f"cc05-{self.tag}@example.com"
        customer_addr = f"buyer-{self.tag}@example.net"
        account = frappe.get_doc({
            "doctype": "Email Account",
            "name": f"CC05-{self.tag}",
            "email_account_name": f"CC05-{self.tag}",
            "email_id": mailbox_addr,
            "enable_incoming": 1,
            "enable_outgoing": 0,  # MOCK / incoming-only mode respected without SMTP failure
            "use_imap": 1,
            "append_to": "Communication",
        }).db_insert()
        account = frappe.get_doc("Email Account", f"CC05-{self.tag}")

        def ingest_email(subject="Hỏi báo giá", extra_headers=None, date_hdr="Sat, 12 Dec 2026 10:00:00 +0700"):
            mime = EmailMessage()
            mime["From"] = f"Buyer <{customer_addr}>"
            mime["To"] = mailbox_addr
            mime["Subject"] = subject
            mime["Date"] = date_hdr
            mime["Message-ID"] = f"<{uuid4().hex}@example.net>"
            for k, v in (extra_headers or {}).items():
                mime[k] = v
            mime.set_content("Xin báo giá gói CRM.")
            doc = email_inbound.InboxInboundMail(InboundMail(mime.as_bytes(), account, uid=uuid4().hex[:6])).process()
            email_inbound.process_inbound(doc.name)
            return doc.reload()

        with patch.dict(frappe.conf, {"doublet_email_inbox_accounts": {account.name: "Administrator"}}), \
                patch("frappe.enqueue"):
            first_mail = ingest_email()
            second_mail = ingest_email(subject="Re: Hỏi báo giá")
            self.assertEqual(second_mail.get(email_inbound.THREAD), first_mail.name)
            detail = email_inbox.get_thread(first_mail.name)
            email_auto = [m for m in detail["messages"] if m.get("is_auto_reply")]
            self.assertEqual(len(email_auto), 1, "Email thread gets at most 1 auto-reply in same off-hours window")
            self.assertEqual(detail["reply_status"], "Needs reply")

            # Bounce / Auto-Submitted inbound email NEVER triggers auto-reply
            bounce = ingest_email(
                subject="Undeliverable: Hỏi báo giá",
                extra_headers={"Auto-Submitted": "auto-replied"},
            )
            self.assertEqual(bounce.get(email_inbound.STATE), "Ignored")

    def test_cc04_round_robin_queue_filtering_rotation_and_no_overwrite(self):
        agent1 = self._create_user("SalesA", ["Sales User"])
        agent2 = self._create_user("SalesB", ["Sales User"])
        manager = self._create_user("SalesMgr", ["Sales Manager"])
        integration_user = self._create_user("IntegrationBot", ["Sales User", "WooCommerce Integration"])

        # System accounts (Administrator/Guest) and integration accounts must be rejected
        for invalid_agent in ("Administrator", "Guest", integration_user):
            with self.assertRaises(frappe.ValidationError):
                cc.save_settings({
                    "enable_auto_assignment": 1,
                    "queue_members": [{"user": invalid_agent, "is_active": 1}],
                })

        cc.save_settings({
            "enable_auto_assignment": 1,
            "queue_members": [
                {"user": agent1, "is_active": 1},
                {"user": agent2, "is_active": 1},
            ],
        })

        c1 = self._receive_zalo("rr-1")["conversation"]
        c2 = self._receive_zalo("rr-2")["conversation"]
        c3 = self._receive_zalo("rr-3")["conversation"]

        self.assertEqual(frappe.db.get_value(CONVERSATION, c1, "assigned_to"), agent1)
        self.assertEqual(frappe.db.get_value(CONVERSATION, c2, "assigned_to"), agent2)
        self.assertEqual(frappe.db.get_value(CONVERSATION, c3, "assigned_to"), agent1)
        self.assertEqual(
            frappe.db.count(EVENT, {"conversation": c1, "action": "Auto-assigned"}),
            1,
        )

        # Follow-up message or manual transfer to manager MUST NOT be overwritten by Round-Robin
        self._act(c1, "Assign", assignee=manager, reason="VIP escalation")
        self._receive_zalo("rr-1", msg_suffix="rr-1-followup")
        self.assertEqual(frappe.db.get_value(CONVERSATION, c1, "assigned_to"), manager)

        # Disabling agent2 dynamically routes next new conversation solely to agent1
        frappe.db.set_value("User", agent2, "enabled", 0)
        c4 = self._receive_zalo("rr-4")["conversation"]
        self.assertEqual(frappe.db.get_value(CONVERSATION, c4, "assigned_to"), agent1)

    def test_cc08_csat_recording_deduplication_reopen_and_rbac_matrix(self):
        manager = self._create_user("CsatMgr", ["Sales Manager"])
        sales1 = self._create_user("CsatSales1", ["Sales User"])
        sales2 = self._create_user("CsatSales2", ["Sales User"])

        t0 = datetime(2026, 12, 16, 10, 0, 0)
        with patch("doublet_crm.zalo_oa._parse_sent_at", return_value=t0):
            conv = self._receive_zalo("csat-cust")["conversation"]
        self._act(conv, "Assign", assignee=sales1)

        # Guest 403 across all B17 endpoints
        frappe.set_user("Guest")
        for fn, kwargs in [
            (cc.get_settings, {}),
            (cc.save_settings, {"settings": {"sla_enabled": 1}}),
            (cc.check_sla_alerts, {}),
            (cc.get_csat, {"conversation": conv}),
            (cc.record_csat, {"conversation": conv, "rating": 5}),
        ]:
            with self.assertRaises(frappe.PermissionError):
                fn(**kwargs)

        # Sales User cannot mutate settings or trigger global SLA alert scans (403)
        frappe.set_user(sales1)
        ro_settings = cc.get_settings()
        self.assertFalse(ro_settings["can_manage"])
        with self.assertRaises(frappe.PermissionError):
            cc.save_settings({"sla_enabled": 0})
        with self.assertRaises(frappe.PermissionError):
            cc.check_sla_alerts()

        # Cannot record CSAT before conversation is Resolved
        self._act(conv, "Accept")
        with patch("doublet_crm.zalo_inbox.now_datetime", return_value=t0 + timedelta(seconds=45)):
            save_mock_reply(conv, "Đã hỗ trợ xong")
        with self.assertRaises(frappe.ValidationError):
            cc.record_csat(conv, rating=5, comment="Quá sớm")

        # Resolve conversation -> Sales User 2 (unassigned) is blocked 403, Sales User 1 records CSAT
        self._act(conv, "Resolve")
        frappe.set_user(sales2)
        with self.assertRaises(frappe.PermissionError):
            cc.record_csat(conv, rating=5)
        with self.assertRaises(frappe.PermissionError):
            cc.get_csat(conv)

        frappe.set_user(sales1)
        with self.assertRaises(frappe.ValidationError):
            cc.record_csat(conv, rating=6)
        recorded = cc.record_csat(conv, rating=5, comment="Hỗ trợ rất nhanh")
        self.assertEqual(recorded["rating"], 5)
        self.assertEqual(recorded["assigned_agent"], sales1)
        self.assertEqual(recorded["first_response_seconds"], 45)

        # Duplicate CSAT on the same support session is blocked
        with self.assertRaises(frappe.ValidationError):
            cc.record_csat(conv, rating=4, comment="Ghi trùng")

        # Detail payload exposes CSAT & disables can_record_csat for the rated session
        detail = get_conversation_info(conv)
        self.assertEqual(detail["csat"]["rating"], 5)
        self.assertFalse(detail["can_record_csat"])

        # Permission-scoped DocType query: sales2 sees 0 CSAT rows, sales1 & manager see 1
        frappe.set_user(sales2)
        self.assertEqual(frappe.get_list(cc.CSAT_DOCTYPE, filters={"conversation": conv}), [])
        frappe.set_user(sales1)
        self.assertEqual(len(frappe.get_list(cc.CSAT_DOCTYPE, filters={"conversation": conv})), 1)
        frappe.set_user(manager)
        self.assertEqual(len(frappe.get_list(cc.CSAT_DOCTYPE, filters={"conversation": conv})), 1)

        # Reopening on a newer customer inbound message & resolving a 2nd session allows 1 new CSAT
        frappe.set_user("Administrator")
        resolved_at = get_datetime(frappe.db.get_value(CONVERSATION, conv, "resolved_at"))
        with patch("doublet_crm.zalo_oa._parse_sent_at", return_value=resolved_at + timedelta(minutes=5)):
            self._receive_zalo("csat-cust", msg_suffix="reopen-session-2")
        frappe.set_user(sales1)
        self._act(conv, "Accept")
        self._act(conv, "Resolve")
        second_csat = cc.record_csat(conv, rating=4, comment="Phiên hỗ trợ thứ 2")
        self.assertEqual(second_csat["rating"], 4)
        self.assertEqual(frappe.db.count(cc.CSAT_DOCTYPE, {"conversation": conv}), 2)

    def test_email_inbox_sla_metrics_and_sla_filter(self):
        cc.save_settings({
            "sla_enabled": 1,
            "frt_warning_minutes": 10,
            "frt_breach_minutes": 20,
            "enable_auto_reply": 0,
        })
        mailbox_addr = f"sla-mail-{self.tag}@example.com"
        customer_addr = f"sla-buyer-{self.tag}@example.net"
        account = frappe.get_doc({
            "doctype": "Email Account",
            "name": f"SLA-{self.tag}",
            "email_account_name": f"SLA-{self.tag}",
            "email_id": mailbox_addr,
            "enable_incoming": 1,
            "enable_outgoing": 1,
            "use_imap": 1,
            "append_to": "Communication",
            "smtp_server": "localhost",
        }).db_insert()
        account = frappe.get_doc("Email Account", f"SLA-{self.tag}")

        t0 = datetime(2026, 12, 16, 8, 0, 0)
        mime = EmailMessage()
        mime["From"] = f"SLA Buyer <{customer_addr}>"
        mime["To"] = mailbox_addr
        mime["Subject"] = "Urgent SLA email"
        mime["Message-ID"] = f"<{uuid4().hex}@example.net>"
        mime.set_content("Need help quickly.")

        with patch.dict(frappe.conf, {"doublet_email_inbox_accounts": {account.name: "Administrator"}}), \
                patch("frappe.enqueue"):
            comm = email_inbound.InboxInboundMail(InboundMail(mime.as_bytes(), account, uid="901")).process()
            email_inbound.process_inbound(comm.name)
            frappe.db.set_value("Communication", comm.name, "communication_date", t0, update_modified=False)

            with patch("doublet_crm.email_inbox.now_datetime", return_value=t0 + timedelta(minutes=25)):
                breached = email_inbox.list_threads(search=customer_addr, sla_status="breached")
                self.assertEqual([item["name"] for item in breached["items"]], [comm.name])
                self.assertEqual(breached["items"][0]["sla_status"], "breached")
                self.assertEqual(breached["items"][0]["sla_overdue_seconds"], 5 * 60)
                self.assertEqual(breached["sla_summary"]["breached"], 1)
                self.assertEqual(email_inbox.list_threads(search=customer_addr, sla_status="on_track")["items"], [])

    def test_demo_accounts_rbac_when_present_on_site(self):
        required = (
            "calls-demo-manager@example.com",
            "calls-demo-sales1@example.com",
            "calls-demo-sales2@example.com",
        )
        if not all(frappe.db.exists("User", u) for u in required):
            return
        mgr, s1, s2 = required

        frappe.set_user(mgr)
        cfg = cc.save_settings({
            "enable_auto_assignment": 1,
            "queue_members": [
                {"user": s1, "is_active": 1},
                {"user": s2, "is_active": 1},
            ],
        })
        self.assertTrue(cfg["can_manage"])
        self.assertEqual(cfg["active_queue_count"], 2)

        frappe.set_user("Administrator")
        first_conv = self._receive_zalo("demo-rr-1")["conversation"]
        second_conv = self._receive_zalo("demo-rr-2")["conversation"]
        self.assertEqual(
            {
                frappe.db.get_value(CONVERSATION, first_conv, "assigned_to"),
                frappe.db.get_value(CONVERSATION, second_conv, "assigned_to"),
            },
            {s1, s2},
        )
        s1_conv = first_conv if frappe.db.get_value(CONVERSATION, first_conv, "assigned_to") == s1 else second_conv
        s2_conv = second_conv if s1_conv == first_conv else first_conv

        frappe.set_user(s1)
        self.assertTrue(get_conversation_info(s1_conv)["name"] == s1_conv)
        with self.assertRaises(frappe.PermissionError):
            get_conversation_info(s2_conv)
        with self.assertRaises(frappe.PermissionError):
            cc.save_settings({"sla_enabled": 0})
