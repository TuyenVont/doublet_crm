from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from doublet_crm.api import duplicate_merge


def _ensure_user(email, role):
    if not frappe.db.exists("User", email):
        user = frappe.get_doc({
            "doctype": "User",
            "email": email,
            "first_name": email.split("@")[0],
            "user_type": "System User",
            "enabled": 1,
            "roles": [{"role": role}],
        })
        user.insert(ignore_permissions=True)
    else:
        user = frappe.get_doc("User", email)
        roles = {r.role for r in user.roles}
        if role not in roles:
            user.append("roles", {"role": role})
            user.save(ignore_permissions=True)
    return email


def _ensure_lead_source(name="Zalo OA"):
    if not frappe.db.exists("DoubleT Lead Source", name):
        frappe.get_doc({"doctype": "DoubleT Lead Source", "source_name": name}).insert(ignore_permissions=True)


def _ensure_deal_stage(name="New"):
    existing = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "OPEN"}, "name")
    if existing:
        return existing
    doc = frappe.get_doc({
        "doctype": "DoubleT Deal Stage",
        "stage_name": name,
        "stage_type": "OPEN",
        "order_index": 1,
    }).insert(ignore_permissions=True)
    return doc.name


class TestDuplicateMerge(FrappeTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.sales_a = _ensure_user("b11_sales_a@example.com", "Sales User")
        self.sales_b = _ensure_user("b11_sales_b@example.com", "Sales User")
        self.sales_mgr = _ensure_user("b11_sales_mgr@example.com", "Sales Manager")
        self.sys_mgr = _ensure_user("b11_sys_mgr@example.com", "System Manager")
        _ensure_lead_source("Zalo OA")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def test_guest_blocked_on_all_endpoints(self):
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.get_unified_needs_review()
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.scan_duplicates("DoubleT Contact")
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.list_merge_requests()
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.preview_merge("DoubleT Contact", "c1", "c2")
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.create_merge_request("DoubleT Contact", "c1", "c2", "dup")

    def test_unified_needs_review_zalo_and_woo_rbac(self):
        suffix = frappe.generate_hash(length=6)
        conv_a = frappe.get_doc({
            "doctype": "DoubleT Conversation",
            "source": "Zalo OA",
            "oa_id": "oa-b11",
            "external_user_id": f"ext-a-{suffix}",
            "identity_status": "Pending",
            "handling_status": "Waiting",
        }).insert(ignore_permissions=True)
        frappe.db.set_value("DoubleT Conversation", conv_a.name, "assigned_to", self.sales_a)

        conv_b = frappe.get_doc({
            "doctype": "DoubleT Conversation",
            "source": "Zalo OA",
            "oa_id": "oa-b11",
            "external_user_id": f"ext-b-{suffix}",
            "identity_status": "Pending",
            "handling_status": "Waiting",
        }).insert(ignore_permissions=True)
        frappe.db.set_value("DoubleT Conversation", conv_b.name, {"assigned_to": self.sales_b, "identity_status": "Conflict"})

        woo_exec = _ensure_user("b11_woo_exec@example.com", "Sales Manager")
        _ensure_user(woo_exec, "WooCommerce Integration")
        conn = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection",
            "connection_name": "B11 Store",
            "store_url": "https://b11-store.example.com",
            "enabled": 1,
            "execution_user": woo_exec,
            "default_owner": self.sales_mgr,
            "webhook_secret": "b11secret1234567890",
        }).insert(ignore_permissions=True)

        woo_log = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Log",
            "connection": conn.name,
            "delivery_id": "b11-deliv-001",
            "topic": "order.created",
            "external_order_id": "9901",
            "status": "Needs Review",
            "error_code": "identity_review",
            "error_message": "Multiple contacts matched",
            "retry_payload": '{"id": 9901}',
            "retry_expires_at": add_days(now_datetime(), 2),
            "retry_deadline": add_days(now_datetime(), 2),
            "last_attempt_at": now_datetime(),
        }).insert(ignore_permissions=True)

        # Sales User A: sees only conv_a, woo is restricted (None)
        frappe.set_user(self.sales_a)
        res_a = duplicate_merge.get_unified_needs_review()
        ids_a = {item["item_id"] for item in res_a["items"]}
        self.assertIn(conv_a.name, ids_a)
        self.assertNotIn(conv_b.name, ids_a)
        self.assertNotIn(woo_log.name, ids_a)
        self.assertFalse(res_a["channel_access"]["woocommerce"])
        self.assertIsNone(res_a["counts"]["woocommerce"])

        # Sales Manager: sees both Zalo conversations, woo still restricted (None)
        frappe.set_user(self.sales_mgr)
        res_mgr = duplicate_merge.get_unified_needs_review()
        ids_mgr = {item["item_id"] for item in res_mgr["items"]}
        self.assertIn(conv_a.name, ids_mgr)
        self.assertIn(conv_b.name, ids_mgr)
        self.assertFalse(res_mgr["channel_access"]["woocommerce"])
        self.assertIsNone(res_mgr["counts"]["woocommerce"])

        # System Manager: sees Zalo + WooCommerce
        frappe.set_user(self.sys_mgr)
        res_sys = duplicate_merge.get_unified_needs_review(channel="woocommerce")
        ids_sys = {item["item_id"] for item in res_sys["items"]}
        self.assertIn(woo_log.name, ids_sys)
        self.assertTrue(res_sys["channel_access"]["woocommerce"])
        self.assertGreaterEqual(res_sys["counts"]["woocommerce"], 1)

    def test_duplicate_detection_normalization_scope_and_keep_separate(self):
        frappe.set_user(self.sales_a)
        c1 = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": "Nguyen",
            "last_name": "An",
            "phone": "+84 901 234 567",
            "email": "AN.NGUYEN@EXAMPLE.COM",
            "contact_owner": self.sales_a,
        }).insert()
        c2 = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": "Nguyen",
            "last_name": "An B",
            "phone": "0901234567",
            "contact_owner": self.sales_a,
        }).insert()

        frappe.set_user(self.sales_b)
        c3 = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": "Tran",
            "last_name": "Binh",
            "phone": "0901234567",
            "contact_owner": self.sales_b,
        }).insert()

        # Sales User A only sees (c1, c2), never c3
        frappe.set_user(self.sales_a)
        scan_a = duplicate_merge.scan_duplicates("DoubleT Contact")
        pair_keys_a = {item["pair_key"] for item in scan_a["items"]}
        expected_key = duplicate_merge._pair_key("DoubleT Contact", c1.name, c2.name)
        self.assertIn(expected_key, pair_keys_a)
        for item in scan_a["items"]:
            self.assertNotIn(c3.name, (item["primary_candidate"]["name"], item["duplicate_candidate"]["name"]))

        # Keep Separate hides the pair from future scans
        dismiss = duplicate_merge.dismiss_duplicate_pair("DoubleT Contact", c1.name, c2.name, "Different family members")
        self.assertEqual(dismiss["status"], "Dismissed")
        scan_after = duplicate_merge.scan_duplicates("DoubleT Contact")
        self.assertNotIn(expected_key, {item["pair_key"] for item in scan_after["items"]})

    def test_merge_approval_workflow_reparenting_snapshot_idempotency_and_rollback(self):
        # Create two Contacts owned by sales_a
        frappe.set_user(self.sales_a)
        primary = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": "Le",
            "last_name": "Minh",
            "email": "le.minh@example.com",
            "contact_owner": self.sales_a,
        }).insert()
        dup = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": "Le",
            "last_name": "Minh Dup",
            "phone": "0988777666",
            "email": "le.minh@example.com",
            "job_title": "Purchasing Manager",
            "contact_owner": self.sales_a,
        }).insert()

        # Linked records on dup (plus Deal + Deal Contact dedupe + Conversation + Quotation + Order + Task + Note + File)
        frappe.set_user("Administrator")
        stage_name = _ensure_deal_stage()
        deal = frappe.get_doc({
            "doctype": "DoubleT Deal",
            "deal_title": "B11 Deal",
            "deal_type": "PERSONAL",
            "stage": stage_name,
            "contact": dup.name,
            "deal_owner": self.sales_a,
            "deal_contacts": [
                {"contact": primary.name, "role": "Decision Maker", "is_primary": 0, "notes": ""},
                {"contact": dup.name, "role": "Decision Maker", "is_primary": 1, "notes": "VIP"},
            ],
        }).insert(ignore_permissions=True)

        conv = frappe.get_doc({
            "doctype": "DoubleT Conversation",
            "source": "Zalo OA",
            "oa_id": "oa-b11-merge",
            "external_user_id": f"ext-merge-{frappe.generate_hash(length=6)}",
            "identity_status": "Pending",
            "handling_status": "Waiting",
        }).insert(ignore_permissions=True)
        frappe.db.set_value("DoubleT Conversation", conv.name, {"contact": dup.name, "identity_status": "Confirmed"})

        if not frappe.db.exists("DoubleT Product", "B11-PROD-01"):
            prod_doc = frappe.get_doc({
                "doctype": "DoubleT Product",
                "product_code": "B11-PROD-01",
                "product_name": "B11 Product",
                "standard_rate": 500000,
                "is_active": 1,
            }).insert(ignore_permissions=True)
            prod_name = prod_doc.name
        else:
            prod_name = "B11-PROD-01"

        quotation = frappe.get_doc({
            "doctype": "DoubleT Quotation",
            "customer_type": "PERSONAL",
            "contact": dup.name,
            "deal": deal.name,
            "currency": "VND",
            "status": "Draft",
            "quotation_date": now_datetime().date(),
            "valid_until": add_days(now_datetime().date(), 7),
            "items": [{"product": prod_name, "quantity": 2, "unit_price": 500000}],
        }).insert(ignore_permissions=True)
        quotation.status = "Sent"
        quotation.save(ignore_permissions=True)
        quotation.status = "Accepted"
        quotation.save(ignore_permissions=True)
        quo_total = quotation.grand_total

        order = frappe.get_doc({
            "doctype": "DoubleT Order",
            "customer_type": "PERSONAL",
            "contact": dup.name,
            "deal": deal.name,
            "quotation": quotation.name,
            "currency": "VND",
            "status": "Draft",
            "order_date": now_datetime().date(),
            "items": [{"product": prod_name, "quantity": 2, "unit_price": 500000}],
        }).insert(ignore_permissions=True)
        order.status = "Confirmed"
        order.save(ignore_permissions=True)
        ord_total = order.total

        task = frappe.get_doc({
            "doctype": "DoubleT Task",
            "title": "B11 Followup",
            "reference_doctype": "DoubleT Contact",
            "reference_docname": dup.name,
            "assigned_to": self.sales_a,
        }).insert(ignore_permissions=True)

        note = frappe.get_doc({
            "doctype": "DoubleT Note",
            "title": "B11 Note",
            "content": "Important note",
            "reference_doctype": "DoubleT Contact",
            "reference_name": dup.name,
        }).insert(ignore_permissions=True)

        priv_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "b11_private.txt",
            "content": "secret",
            "is_private": 1,
            "attached_to_doctype": "DoubleT Contact",
            "attached_to_name": dup.name,
        }).insert(ignore_permissions=True)

        # Sales User cannot auto-approve or approve/reject/execute
        frappe.set_user(self.sales_a)
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.create_merge_request(
                "DoubleT Contact", primary.name, dup.name, "Duplicate email", auto_approve_and_execute=1
            )

        req_res = duplicate_merge.create_merge_request(
            "DoubleT Contact",
            primary.name,
            dup.name,
            "Same customer email",
            field_overrides={"phone": "duplicate", "job_title": "duplicate"},
        )
        self.assertEqual(req_res["status"], "Pending")

        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.approve_merge_request(req_res["name"])
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.reject_merge_request(req_res["name"], "Nope")
        with self.assertRaises(frappe.PermissionError):
            duplicate_merge.execute_merge(req_res["name"])

        # Test rollback on failure first
        frappe.set_user(self.sales_mgr)
        with patch("doublet_crm.api.duplicate_merge._reparent_all", side_effect=RuntimeError("Simulated failure")):
            fail_res = duplicate_merge.approve_merge_request(req_res["name"], review_note="Approving", execute_now=1)
        self.assertEqual(fail_res["status"], "Failed")
        self.assertIsNone(frappe.db.get_value("DoubleT Contact", dup.name, "merged_into"))
        self.assertEqual(frappe.db.get_value("DoubleT Deal", deal.name, "contact"), dup.name)

        # Retry execution cleanly
        ok_res = duplicate_merge.execute_merge(req_res["name"])
        self.assertEqual(ok_res["status"], "Merged")

        # Idempotent retry
        idem_res = duplicate_merge.execute_merge(req_res["name"])
        self.assertEqual(idem_res["status"], "Merged")

        # Verify soft-merge, field overrides, reparenting, private file, and audit log
        primary.reload()
        dup.reload()
        self.assertEqual(primary.phone, "0988777666")
        self.assertEqual(primary.job_title, "Purchasing Manager")
        self.assertEqual(dup.merged_into, primary.name)
        self.assertIsNotNone(dup.merged_at)

        self.assertEqual(frappe.db.get_value("DoubleT Deal", deal.name, "contact"), primary.name)
        deal_contacts = frappe.get_all(
            "DoubleT Deal Contact",
            filters={"parent": deal.name},
            fields=["contact", "role", "is_primary", "notes"],
        )
        self.assertEqual(len(deal_contacts), 1)
        self.assertEqual(deal_contacts[0].contact, primary.name)
        self.assertEqual(deal_contacts[0].is_primary, 1)
        self.assertEqual(deal_contacts[0].notes, "VIP")

        self.assertEqual(frappe.db.get_value("DoubleT Conversation", conv.name, "contact"), primary.name)

        self.assertEqual(frappe.db.get_value("DoubleT Quotation", quotation.name, "contact"), primary.name)
        self.assertEqual(frappe.db.get_value("DoubleT Quotation", quotation.name, "grand_total"), quo_total)
        self.assertEqual(frappe.db.get_value("DoubleT Order", order.name, "contact"), primary.name)
        self.assertEqual(frappe.db.get_value("DoubleT Order", order.name, "total"), ord_total)

        self.assertEqual(frappe.db.get_value("DoubleT Task", task.name, "reference_docname"), primary.name)
        self.assertEqual(frappe.db.get_value("DoubleT Note", note.name, "reference_name"), primary.name)
        self.assertEqual(frappe.db.get_value("File", priv_file.name, "attached_to_name"), primary.name)
        self.assertEqual(frappe.db.get_value("File", priv_file.name, "is_private"), 1)

        logs = frappe.get_all("DoubleT Duplicate Merge Log", filters={"merge_request": req_res["name"]}, pluck="action")
        self.assertIn("Requested", logs)
        self.assertIn("Approved", logs)
        self.assertIn("Failed", logs)
        self.assertIn("Merged", logs)

    def test_converted_lead_merge_direction_blocked(self):
        frappe.set_user(self.sales_mgr)
        lead_new = frappe.get_doc({
            "doctype": "DoubleT Lead",
            "first_name": "Lead",
            "last_name": "New",
            "email": "lead.conv@example.com",
            "status": "NEW",
        }).insert()
        lead_conv = frappe.get_doc({
            "doctype": "DoubleT Lead",
            "first_name": "Lead",
            "last_name": "Converted",
            "email": "lead.conv@example.com",
            "status": "QUALIFIED",
        }).insert()
        frappe.db.set_value("DoubleT Lead", lead_conv.name, "status", "CONVERTED")

        preview = duplicate_merge.preview_merge("DoubleT Lead", lead_new.name, lead_conv.name)
        self.assertTrue(preview["blocking_errors"])
        with self.assertRaises(frappe.ValidationError):
            duplicate_merge.create_merge_request("DoubleT Lead", lead_new.name, lead_conv.name, "Wrong direction")
