import base64
import io
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate
from openpyxl import load_workbook

from doublet_crm.api.audit_log import (
	ALLOWED_AUDIT_DOCTYPES,
	MASKED_SECRET_VALUE,
	RESTRICTED_VALUE,
	_parse_version_entries,
	export_record_audit_log_xlsx,
	get_record_audit_log,
)


def _ensure_test_user(email: str, role: str) -> str:
	if frappe.db.exists("User", email):
		doc = frappe.get_doc("User", email)
	else:
		doc = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"enabled": 1,
			"user_type": "System User",
			"send_welcome_email": 0,
		}).insert(ignore_permissions=True)
	if role and role not in {r.role for r in doc.roles}:
		doc.append("roles", {"role": role})
		doc.save(ignore_permissions=True)
	return doc.name


class TestB10AuditLog(FrappeTestCase):
	def setUp(self):
		self.tag = frappe.generate_hash(length=6)
		self.manager_user = _ensure_test_user(f"b10-mgr-{self.tag}@example.com", "Sales Manager")
		self.sales1_user = _ensure_test_user(f"b10-s1-{self.tag}@example.com", "Sales User")
		self.sales2_user = _ensure_test_user(f"b10-s2-{self.tag}@example.com", "Sales User")

		self.stage = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "OPEN"}, "name")
		if not self.stage:
			self.stage = frappe.get_doc({
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B10 Open {self.tag}",
				"stage_type": "OPEN",
				"sort_order": 1,
			}).insert(ignore_permissions=True).name

		self.product = frappe.get_doc({
			"doctype": "DoubleT Product",
			"product_name": f"B10 Product {self.tag}",
			"sku": f"B10-SKU-{self.tag}",
			"product_kind": "Standard",
			"is_active": 1,
			"default_price": 100000,
		}).insert(ignore_permissions=True)

	def _create_six_core_records(self, owner_user: str):
		frappe.set_user(owner_user)
		lead = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": "An",
			"last_name": f"Lead-{self.tag}",
			"email": f"lead-{self.tag}@example.com",
			"lead_owner": owner_user,
		}).insert()

		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"B10 Corp {self.tag}",
			"phone": "0901000111",
			"company_owner": owner_user,
		}).insert()

		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": "Binh",
			"last_name": f"Contact-{self.tag}",
			"email": f"contact-{self.tag}@example.com",
			"company": company.name,
			"contact_owner": owner_user,
		}).insert()

		deal = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"B10 Deal {self.tag}",
			"deal_type": "COMPANY",
			"company": company.name,
			"contact": contact.name,
			"stage": self.stage,
			"amount": 500000,
			"deal_owner": owner_user,
		}).insert()

		quotation = frappe.get_doc({
			"doctype": "DoubleT Quotation",
			"customer_type": "COMPANY",
			"company": company.name,
			"contact": contact.name,
			"deal": deal.name,
			"quotation_date": nowdate(),
			"valid_until": nowdate(),
			"items": [
				{
					"product": self.product.name,
					"quantity": 2,
					"unit_price": 100000,
					"discount_type": "Percentage",
					"discount_percent": 0,
				}
			],
		}).insert()

		order = frappe.get_doc({
			"doctype": "DoubleT Order",
			"customer_type": "COMPANY",
			"company": company.name,
			"contact": contact.name,
			"deal": deal.name,
			"order_date": nowdate(),
			"items": [
				{
					"product": self.product.name,
					"quantity": 1,
					"unit_price": 100000,
					"discount_type": "Percentage",
					"discount_percent": 0,
				}
			],
		}).insert()

		frappe.set_user("Administrator")
		return {
			"DoubleT Lead": lead,
			"DoubleT Contact": contact,
			"DoubleT Company": company,
			"DoubleT Deal": deal,
			"DoubleT Quotation": quotation,
			"DoubleT Order": order,
		}

	def test_all_six_core_doctypes_have_track_changes_enabled(self):
		self.assertEqual(len(ALLOWED_AUDIT_DOCTYPES), 6)
		for doctype in sorted(ALLOWED_AUDIT_DOCTYPES):
			meta = frappe.get_meta(doctype)
			self.assertEqual(
				int(meta.track_changes or 0),
				1,
				f"Expected track_changes=1 on {doctype}",
			)

	def test_version_tracking_and_parsing_across_all_six_doctypes_and_child_items(self):
		records = self._create_six_core_records(self.sales1_user)

		try:
			frappe.set_user(self.sales1_user)

			# 1. Lead update
			lead = records["DoubleT Lead"]
			lead.first_name = "AnUpdated"
			lead.save(ignore_version=False)
			lead_log = get_record_audit_log("DoubleT Lead", lead.name)
			self.assertTrue(any(e["fieldname"] == "first_name" and e["old_value"] == "An" and e["new_value"] == "AnUpdated" for e in lead_log["entries"]))

			# 2. Contact update
			contact = records["DoubleT Contact"]
			contact.phone = "0909888777"
			contact.save(ignore_version=False)
			contact_log = get_record_audit_log("DoubleT Contact", contact.name)
			self.assertTrue(any(e["fieldname"] == "phone" and e["new_value"] == "0909888777" for e in contact_log["entries"]))

			# 3. Company update
			company = records["DoubleT Company"]
			company.industry = "Technology"
			company.save(ignore_version=False)
			company_log = get_record_audit_log("DoubleT Company", company.name)
			self.assertTrue(any(e["fieldname"] == "industry" and e["new_value"] == "Technology" for e in company_log["entries"]))

			# 4. Deal update
			deal = records["DoubleT Deal"]
			deal.deal_title = f"B10 Deal Renamed {self.tag}"
			deal.save(ignore_version=False)
			deal_log = get_record_audit_log("DoubleT Deal", deal.name)
			self.assertTrue(any(
				e["fieldname"] == "deal_title"
				and e["old_value"] == f"B10 Deal {self.tag}"
				and e["new_value"] == f"B10 Deal Renamed {self.tag}"
				and e["actor"] == self.sales1_user
				and len(e["timestamp_display"]) == 16
				for e in deal_log["entries"]
			))

			# 5. Quotation update including child row edit + child row add
			quo = records["DoubleT Quotation"]
			quo.notes = "Updated quote note"
			quo.items[0].quantity = 5
			quo.append("items", {
				"product": self.product.name,
				"quantity": 3,
				"unit_price": 100000,
				"discount_type": "Percentage",
				"discount_percent": 0,
			})
			quo.save(ignore_version=False)
			quo_log = get_record_audit_log("DoubleT Quotation", quo.name)
			self.assertTrue(any(e["fieldname"] == "notes" and e["new_value"] == "Updated quote note" for e in quo_log["entries"]))
			self.assertTrue(any(e["change_type"] == "row_changed" and e["fieldname"] == "items.quantity" for e in quo_log["entries"]))
			self.assertTrue(any(e["change_type"] == "row_added" and e["table_fieldname"] == "items" for e in quo_log["entries"]))

			# 6. Order update + child row removal
			order = records["DoubleT Order"]
			order.notes = "Urgent delivery"
			order.append("items", {
				"product": self.product.name,
				"quantity": 2,
				"unit_price": 100000,
				"discount_type": "Percentage",
				"discount_percent": 0,
			})
			order.save(ignore_version=False)
			order.reload()
			order.items.pop()
			order.save(ignore_version=False)
			order_log = get_record_audit_log("DoubleT Order", order.name)
			self.assertTrue(any(e["fieldname"] == "notes" and e["new_value"] == "Urgent delivery" for e in order_log["entries"]))
			self.assertTrue(any(e["change_type"] == "row_removed" and e["table_fieldname"] == "items" for e in order_log["entries"]))
		finally:
			frappe.set_user("Administrator")

	def test_filters_pagination_and_whitelist_validation(self):
		records = self._create_six_core_records(self.sales1_user)
		lead = records["DoubleT Lead"]

		frappe.set_user(self.sales1_user)
		lead.first_name = "StepOne"
		lead.save(ignore_version=False)
		lead.first_name = "StepTwo"
		lead.save(ignore_version=False)

		frappe.set_user(self.manager_user)
		lead.reload()
		lead.phone = "0912345678"
		lead.save(ignore_version=False)

		# Filter by fieldname
		by_field = get_record_audit_log("DoubleT Lead", lead.name, fieldname="first_name")
		self.assertGreaterEqual(by_field["total"], 2)
		self.assertTrue(all(e["fieldname"] == "first_name" for e in by_field["entries"]))

		# Filter by actor
		by_actor = get_record_audit_log("DoubleT Lead", lead.name, actor=self.manager_user)
		self.assertTrue(by_actor["entries"])
		self.assertTrue(all(e["actor"] == self.manager_user for e in by_actor["entries"]))

		# Filter by date range (both YYYY-MM-DD and dd/mm/yyyy)
		today_iso = nowdate()
		yyyy, mm, dd = today_iso.split("-")
		today_dmy = f"{dd}/{mm}/{yyyy}"
		by_date = get_record_audit_log("DoubleT Lead", lead.name, from_date=today_dmy, to_date=today_iso)
		self.assertGreaterEqual(by_date["total"], 3)

		future = get_record_audit_log("DoubleT Lead", lead.name, from_date="2099-01-01", to_date="2099-01-02")
		self.assertEqual(future["total"], 0)
		self.assertEqual(future["entries"], [])

		# Pagination
		page1 = get_record_audit_log("DoubleT Lead", lead.name, limit=1, offset=0)
		self.assertEqual(len(page1["entries"]), 1)
		self.assertTrue(page1["has_more"])
		page2 = get_record_audit_log("DoubleT Lead", lead.name, limit=1, offset=1)
		self.assertEqual(len(page2["entries"]), 1)
		self.assertNotEqual(page1["entries"][0], page2["entries"][0])

		# Reject unsupported DocType
		with self.assertRaises(frappe.ValidationError):
			get_record_audit_log("User", self.sales1_user)

		frappe.set_user("Administrator")

	def test_sensitive_fields_and_permlevel_masking(self):
		meta = frappe.get_meta("DoubleT Lead")
		fake_version = frappe._dict({
			"name": "VER-TEST-MASK",
			"owner": self.sales1_user,
			"creation": "2026-12-18 10:15:00",
			"data": frappe.as_json({
				"changed": [
					["api_secret_token", "old-secret-123", "new-secret-456"],
					["first_name", "OldName", "NewName"],
				],
			}),
		})
		# Only permlevel 0 readable
		entries, _fields, _actors = _parse_version_entries([fake_version], "DoubleT Lead", meta, {0})
		secret_entry = next(e for e in entries if e["fieldname"] == "api_secret_token")
		self.assertEqual(secret_entry["old_value"], MASKED_SECRET_VALUE)
		self.assertEqual(secret_entry["new_value"], MASKED_SECRET_VALUE)
		self.assertTrue(secret_entry["is_masked"])

		# Restricted permlevel field (DoubleT Deal.contact has permlevel=2)
		deal_meta = frappe.get_meta("DoubleT Deal")
		deal_version = frappe._dict({
			"name": "VER-TEST-PERMLEVEL",
			"owner": self.sales1_user,
			"creation": "2026-12-18 10:20:00",
			"data": frappe.as_json({
				"changed": [
					["contact", "CON-OLD", "CON-NEW"],
					["deal_title", "A", "B"],
				],
			}),
		})
		deal_entries, _f, _a = _parse_version_entries([deal_version], "DoubleT Deal", deal_meta, {0})
		contact_entry = next(e for e in deal_entries if e["fieldname"] == "contact")
		self.assertEqual(contact_entry["old_value"], RESTRICTED_VALUE)
		self.assertEqual(contact_entry["new_value"], RESTRICTED_VALUE)
		self.assertTrue(contact_entry["is_masked"])

	def test_xlsx_export_and_formula_injection_protection(self):
		records = self._create_six_core_records(self.sales1_user)
		lead = records["DoubleT Lead"]

		frappe.set_user(self.sales1_user)
		lead.first_name = "=SUM(A1)"
		lead.last_name = "+CMD('calc')"
		lead.save(ignore_version=False)

		payload = export_record_audit_log_xlsx("DoubleT Lead", lead.name, download=0)
		self.assertTrue(payload["filename"].endswith(".xlsx"))
		self.assertGreaterEqual(payload["row_count"], 2)

		raw_bytes = base64.b64decode(payload["content_base64"])
		wb = load_workbook(io.BytesIO(raw_bytes))
		ws = wb.active
		rows = list(ws.iter_rows(values_only=True))
		flat_cells = [str(cell) for row in rows for cell in row if cell is not None]
		self.assertIn("'=SUM(A1)", flat_cells)
		self.assertIn("'+CMD('calc')", flat_cells)
		self.assertTrue(any("/" in cell and ":" in cell for cell in flat_cells))

		frappe.set_user("Administrator")

	def test_rbac_four_roles_across_all_six_doctypes(self):
		records = self._create_six_core_records(self.sales1_user)
		# Trigger at least 1 Version on each record
		frappe.set_user(self.sales1_user)
		records["DoubleT Lead"].first_name = "S1Lead"
		records["DoubleT Lead"].save(ignore_version=False)
		records["DoubleT Contact"].phone = "0900000001"
		records["DoubleT Contact"].save(ignore_version=False)
		records["DoubleT Company"].industry = "Retail"
		records["DoubleT Company"].save(ignore_version=False)
		records["DoubleT Deal"].deal_title = f"S1 Deal {self.tag}"
		records["DoubleT Deal"].save(ignore_version=False)
		records["DoubleT Quotation"].notes = "S1 Quote"
		records["DoubleT Quotation"].save(ignore_version=False)
		records["DoubleT Order"].notes = "S1 Order"
		records["DoubleT Order"].save(ignore_version=False)

		try:
			# 1. Guest blocked with 403 on all 6 DocTypes (read + export)
			frappe.set_user("Guest")
			for dt, doc in records.items():
				with self.assertRaises(frappe.PermissionError):
					get_record_audit_log(dt, doc.name)
				with self.assertRaises(frappe.PermissionError):
					export_record_audit_log_xlsx(dt, doc.name, download=0)

			# 2. Sales User 2 (not owner / not shared) blocked with 403 on all 6 DocTypes
			frappe.set_user(self.sales2_user)
			for dt, doc in records.items():
				with self.assertRaises(frappe.PermissionError):
					get_record_audit_log(dt, doc.name)
				with self.assertRaises(frappe.PermissionError):
					export_record_audit_log_xlsx(dt, doc.name, download=0)

			# 3. Sales User 1 (owner) allowed on all 6 DocTypes
			frappe.set_user(self.sales1_user)
			for dt, doc in records.items():
				res = get_record_audit_log(dt, doc.name)
				self.assertGreaterEqual(res["total"], 1, f"Expected audit log entries for {dt}")

			# 4. Sales Manager & Administrator allowed on all 6 DocTypes
			for elevated in (self.manager_user, "Administrator"):
				frappe.set_user(elevated)
				for dt, doc in records.items():
					res = get_record_audit_log(dt, doc.name)
					self.assertGreaterEqual(res["total"], 1)
		finally:
			frappe.set_user("Administrator")
