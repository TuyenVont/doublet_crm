import base64
import io

import frappe
from frappe.tests.utils import FrappeTestCase
from openpyxl import load_workbook

from doublet_crm.api import bulk_actions, profile_export


def _ensure_user(email, full_name, role, user_type="System User", enabled=1):
	if frappe.db.exists("User", email):
		doc = frappe.get_doc("User", email)
	else:
		doc = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": full_name,
			"enabled": enabled,
			"user_type": user_type,
			"send_welcome_email": 0,
		}).insert(ignore_permissions=True)
	doc.enabled = enabled
	doc.user_type = user_type
	doc.first_name = full_name
	doc.save(ignore_permissions=True)
	if role and role not in {r.role for r in doc.roles}:
		doc.append("roles", {"role": role})
		doc.save(ignore_permissions=True)
	return doc.name


class TestB15BulkActionsAndProfileExport(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.tag = frappe.generate_hash(length=6)
		self.manager = _ensure_user(f"b15-mgr-{self.tag}@example.com", "B15 Manager", "Sales Manager")
		self.sales1 = _ensure_user(f"b15-s1-{self.tag}@example.com", "B15 Sales 1", "Sales User")
		self.sales2 = _ensure_user(f"b15-s2-{self.tag}@example.com", "B15 Sales 2", "Sales User")
		self.woo_user = _ensure_user(
			f"woo-int-{self.tag}@example.com",
			"Woo Integration Test",
			"WooCommerce Integration",
		)
		self.disabled_sales = _ensure_user(
			f"b15-disabled-{self.tag}@example.com",
			"B15 Disabled",
			"Sales User",
			enabled=0,
		)

		self.open_stage = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "OPEN", "enabled": 1}, "name")
		if not self.open_stage:
			self.open_stage = frappe.get_doc({
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B15 Open {self.tag}",
				"stage_type": "OPEN",
				"sort_order": 910,
				"enabled": 1,
			}).insert(ignore_permissions=True).name

		self.won_stage = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "WON", "enabled": 1}, "name")
		if not self.won_stage:
			self.won_stage = frappe.get_doc({
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B15 Won {self.tag}",
				"stage_type": "WON",
				"sort_order": 911,
				"enabled": 1,
			}).insert(ignore_permissions=True).name

		self.lost_stage = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "LOST", "enabled": 1}, "name")
		if not self.lost_stage:
			self.lost_stage = frappe.get_doc({
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B15 Lost {self.tag}",
				"stage_type": "LOST",
				"sort_order": 912,
				"enabled": 1,
			}).insert(ignore_permissions=True).name

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_lead(self, first_name, owner, status="NEW"):
		doc = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": first_name,
			"lead_owner": owner,
			"status": status,
		})
		doc.flags.allow_crm_owner_assignment = True
		doc.insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Lead", doc.name, "owner", owner, update_modified=False)
		return doc.name

	def _make_deal(self, title, contact, owner, stage=None, amount=1000):
		doc = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": title,
			"deal_type": "PERSONAL",
			"contact": contact,
			"deal_owner": owner,
			"stage": stage or self.open_stage,
			"amount": amount,
		})
		doc.flags.allow_crm_owner_assignment = True
		doc.insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Deal", doc.name, "owner", owner, update_modified=False)
		return doc.name

	def _make_task(self, title, assigned_to=None, status="Backlog", ref_dt=None, ref_dn=None):
		data = {
			"doctype": "DoubleT Task",
			"title": title,
			"status": status,
			"assigned_to": assigned_to,
		}
		if ref_dt and ref_dn:
			data["reference_doctype"] = ref_dt
			data["reference_docname"] = ref_dn
		return frappe.get_doc(data).insert(ignore_permissions=True).name

	# ---------------- X-16 BULK ACTIONS TESTS ----------------

	def test_bulk_validation_limits_and_invalid_inputs(self):
		frappe.set_user(self.manager)
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("User", "update_status", ["Administrator"], "Active")
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "update_status", [], "CONTACTED")
		too_many = [f"LEAD-{i}" for i in range(101)]
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "update_status", too_many, "CONTACTED")
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "update_status", ["X"], "CONVERTED")
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", ["X"], "Guest")
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", ["X"], self.woo_user)
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", ["X"], self.disabled_sales)
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Deal", "update_status", ["X"], self.lost_stage, "")

	def test_bulk_actions_assign_status_and_delete_for_manager_and_admin(self):
		l1 = self._make_lead(f"L1-{self.tag}", self.sales1)
		l2 = self._make_lead(f"L2-{self.tag}", self.sales1)
		c1 = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"C1-{self.tag}",
			"contact_owner": self.sales1,
		}).insert(ignore_permissions=True).name
		d1 = self._make_deal(f"D1-{self.tag}", c1, self.sales1)
		t1 = self._make_task(f"T1-{self.tag}", assigned_to=self.sales1)

		frappe.set_user(self.manager)
		res_assign = bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", [l1, l2], self.sales2)
		self.assertEqual((res_assign["succeeded"], res_assign["failed"]), (2, 0))
		self.assertEqual(frappe.db.get_value("DoubleT Lead", l1, "lead_owner"), self.sales2)
		self.assertEqual(frappe.db.get_value("DoubleT Lead", l2, "lead_owner"), self.sales2)

		res_status = bulk_actions.execute_bulk_action("DoubleT Lead", "update_status", [l1, l2], "QUALIFIED")
		self.assertEqual((res_status["succeeded"], res_status["failed"]), (2, 0))
		self.assertEqual(frappe.db.get_value("DoubleT Lead", l1, "status"), "QUALIFIED")

		res_deal_stage = bulk_actions.execute_bulk_action(
			"DoubleT Deal",
			"update_status",
			[d1],
			self.lost_stage,
			lost_reason="Budget cut",
		)
		self.assertEqual(res_deal_stage["succeeded"], 1)
		self.assertEqual(frappe.db.get_value("DoubleT Deal", d1, "stage"), self.lost_stage)
		self.assertEqual(frappe.db.get_value("DoubleT Deal", d1, "lost_reason"), "Budget cut")

		res_del_lead = bulk_actions.execute_bulk_action("DoubleT Lead", "bulk_delete", [l1])
		self.assertEqual(res_del_lead["succeeded"], 1)
		self.assertFalse(frappe.db.exists("DoubleT Lead", l1))
		self.assertTrue(frappe.db.exists("DoubleT Lead", l2))

		# Administrator can assign/update/delete DoubleT Task
		frappe.set_user("Administrator")
		res_task = bulk_actions.execute_bulk_action("DoubleT Task", "assign_owner", [t1], self.sales2)
		self.assertEqual(res_task["succeeded"], 1)
		self.assertEqual(frappe.db.get_value("DoubleT Task", t1, "assigned_to"), self.sales2)
		res_task_status = bulk_actions.execute_bulk_action("DoubleT Task", "update_status", [t1], "Done")
		self.assertEqual(res_task_status["succeeded"], 1)
		self.assertEqual(frappe.db.get_value("DoubleT Task", t1, "status"), "Done")
		res_task_del = bulk_actions.execute_bulk_action("DoubleT Task", "bulk_delete", [t1])
		self.assertEqual(res_task_del["succeeded"], 1)
		self.assertFalse(frappe.db.exists("DoubleT Task", t1))

	def test_bulk_actions_partial_failure_and_rbac_403_for_sales_user_and_guest(self):
		l_own = self._make_lead(f"Own-{self.tag}", self.sales1, status="NEW")
		l_other = self._make_lead(f"Other-{self.tag}", self.sales2, status="NEW")
		l_missing = f"MISSING-{self.tag}"

		# Guest blocked 403 on all endpoints
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			bulk_actions.get_bulk_action_options("DoubleT Lead")
		with self.assertRaises(frappe.PermissionError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "update_status", [l_own], "CONTACTED")
		with self.assertRaises(frappe.PermissionError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "bulk_delete", [l_own])

		# Sales User blocked 403 on bulk_delete AND assign_owner across all doctypes
		frappe.set_user(self.sales1)
		opts = bulk_actions.get_bulk_action_options("DoubleT Lead")
		self.assertFalse(opts["can_delete"])
		self.assertFalse(opts["can_assign_owner"])
		self.assertEqual(opts["owners"], [])
		for dt in ("DoubleT Lead", "DoubleT Deal", "DoubleT Task"):
			with self.assertRaises(frappe.PermissionError):
				bulk_actions.execute_bulk_action(dt, "bulk_delete", [l_own])
			with self.assertRaises(frappe.PermissionError):
				bulk_actions.execute_bulk_action(dt, "assign_owner", [l_own], self.sales2)

		# Partial failure: sales1 updates own lead + other's lead + missing lead
		res = bulk_actions.execute_bulk_action(
			"DoubleT Lead",
			"update_status",
			[l_own, l_other, l_missing],
			"CONTACTED",
		)
		self.assertEqual(res["total"], 3)
		self.assertEqual(res["succeeded"], 1)
		self.assertEqual(res["failed"], 2)
		self.assertEqual(res["succeeded_names"], [l_own])
		self.assertEqual({e["name"] for e in res["errors"]}, {l_other, l_missing})
		self.assertEqual(frappe.db.get_value("DoubleT Lead", l_own, "status"), "CONTACTED")
		self.assertEqual(frappe.db.get_value("DoubleT Lead", l_other, "status"), "NEW")

		# _Test synthetic users must be filtered out from manager/admin options and rejected as target owner
		frappe.set_user("Administrator")
		junk_user_1 = _ensure_user(f"test{self.tag}@example.com", "_Test", "Sales User")
		junk_user_2 = _ensure_user(f"foo_test_{self.tag}@example.com", "Test Junk", "Sales User")
		for elevated_user in (self.manager, "Administrator"):
			frappe.set_user(elevated_user)
			mgr_opts = bulk_actions.get_bulk_action_options("DoubleT Lead")
			self.assertTrue(mgr_opts["can_assign_owner"])
			owner_names = {o["name"] for o in mgr_opts["owners"]}
			owner_labels = {o["full_name"] for o in mgr_opts["owners"]}
			self.assertNotIn(junk_user_1, owner_names)
			self.assertNotIn(junk_user_2, owner_names)
			self.assertFalse(any(lbl == "_Test" or lbl.startswith("_Test") for lbl in owner_labels))
			self.assertFalse(any(name.startswith("test") and name.endswith("@example.com") for name in owner_names))
			self.assertIn(self.sales1, owner_names)

		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", [l_own], junk_user_1)
		with self.assertRaises(frappe.ValidationError):
			bulk_actions.execute_bulk_action("DoubleT Lead", "assign_owner", [l_own], junk_user_2)

	# ---------------- X-17 PROFILE PDF / EXCEL EXPORT TESTS ----------------

	def test_profile_export_xlsx_5_sheets_formula_injection_and_pdf_utf8(self):
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"=CMD|'/C calc'!A0 Công ty Đỉnh Cao {self.tag}",
			"tax_id": "0312345678",
			"email": "info@dinhcao.vn",
			"company_owner": self.sales1,
		}).insert(ignore_permissions=True)

		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Nguyễn Văn Ánh {self.tag}",
			"last_name": "+Phạm",
			"company": company.name,
			"email": f"anh-{self.tag}@example.com",
			"phone": "0901234567",
			"contact_owner": self.sales1,
		}).insert(ignore_permissions=True)

		d_own = self._make_deal(f"=SUM(1,2) Hợp đồng A {self.tag}", contact.name, self.sales1, stage=self.won_stage, amount=5000)
		self._make_task(f"@Follow-up {self.tag}", assigned_to=self.sales1, ref_dt="DoubleT Contact", ref_dn=contact.name)

		frappe.set_user(self.sales1)
		xlsx_res = profile_export.export_profile_xlsx("DoubleT Contact", contact.name, download=0)
		self.assertEqual(xlsx_res["mime_type"], profile_export.XLSX_MIME_TYPE)
		self.assertTrue(xlsx_res["filename"].endswith(".xlsx"))

		wb = load_workbook(io.BytesIO(base64.b64decode(xlsx_res["content_base64"])))
		self.assertEqual(wb.sheetnames, ["Overview", "Deals", "Quotations", "Orders", "Activities"])
		overview_values = [
			str(cell)
			for row in wb["Overview"].iter_rows(values_only=True)
			for cell in row
			if cell is not None
		]
		joined_overview = "\n".join(overview_values)
		self.assertIn("Nguyễn Văn Ánh", joined_overview)
		# Formula injection neutralized with leading quote
		self.assertTrue(any(v.startswith("'=CMD") for v in overview_values))

		deal_titles = [str(row[1]) for row in wb["Deals"].iter_rows(min_row=2, values_only=True) if row and row[1]]
		self.assertTrue(any(t.startswith("'=SUM(1,2)") for t in deal_titles))

		# PDF UTF-8 check for both Contact and Company (by Manager who can read Company too)
		frappe.set_user(self.manager)
		pdf_contact = profile_export.export_profile_pdf("DoubleT Contact", contact.name, download=0)
		self.assertEqual(pdf_contact["mime_type"], "application/pdf")
		pdf_bytes = base64.b64decode(pdf_contact["content_base64"])
		self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

		pdf_company = profile_export.export_profile_pdf("DoubleT Company", company.name, download=0)
		self.assertTrue(base64.b64decode(pdf_company["content_base64"]).startswith(b"%PDF-"))

		# Verify HTML contains UTF-8 Vietnamese title, dd/mm/yyyy HH:mm and exporter name
		ctx = profile_export._build_profile_export_context("DoubleT Company", company.name)
		html = profile_export._build_profile_pdf_html(ctx)
		self.assertIn("Công ty Đỉnh Cao", html)
		self.assertIn(ctx["exported_by"], html)
		self.assertRegex(ctx["exported_at_display"], r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}")

	def test_profile_export_rbac_scopes_child_records_and_blocks_guest_403(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Scoped Contact {self.tag}",
			"contact_owner": self.sales1,
		}).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Contact", contact.name, "owner", self.sales1, update_modified=False)

		d_s1 = self._make_deal(f"Deal-S1-{self.tag}", contact.name, self.sales1, stage=self.open_stage, amount=100)
		d_s2 = self._make_deal(f"Deal-S2-{self.tag}", contact.name, self.sales2, stage=self.open_stage, amount=9999)

		# Guest blocked 403
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			profile_export.export_profile_xlsx("DoubleT Contact", contact.name, download=0)
		with self.assertRaises(frappe.PermissionError):
			profile_export.export_profile_pdf("DoubleT Contact", contact.name, download=0)

		# Sales2 cannot export Sales1's Contact
		frappe.set_user(self.sales2)
		with self.assertRaises(frappe.PermissionError):
			profile_export.export_profile_xlsx("DoubleT Contact", contact.name, download=0)
		with self.assertRaises(frappe.PermissionError):
			profile_export.export_profile_pdf("DoubleT Contact", contact.name, download=0)

		# Sales1 can export Contact, and ONLY sees Deal-S1 (never Deal-S2)
		frappe.set_user(self.sales1)
		xlsx_res = profile_export.export_profile_xlsx("DoubleT Contact", contact.name, download=0)
		wb = load_workbook(io.BytesIO(base64.b64decode(xlsx_res["content_base64"])))
		deal_ids = {row[0] for row in wb["Deals"].iter_rows(min_row=2, values_only=True) if row and row[0]}
		self.assertIn(d_s1, deal_ids)
		self.assertNotIn(d_s2, deal_ids)
