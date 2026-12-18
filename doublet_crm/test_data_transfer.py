import base64

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.data_transfer import (
	MAX_IMPORT_FILE_BYTES,
	download_import_template,
	execute_import_file,
	export_filtered_list,
	validate_import_file,
)


class TestDataTransfer(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"dt-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"dt-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"dt-s2-{self.unique}@example.com", "Sales User")

		self.company_2 = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"Restricted Co {self.unique}",
				"company_owner": self.sales_user_2,
			}
		).insert()

		self.lead_active = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Active Lead {self.unique}",
				"email": f"active-{self.unique}@example.com",
				"phone": "0901234567",
				"lead_owner": self.sales_user_1,
			}
		).insert()

		self.lead_merged = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Merged Lead {self.unique}",
				"email": f"merged-{self.unique}@example.com",
				"phone": "0907654321",
				"lead_owner": self.sales_user_1,
			}
		).insert()
		frappe.db.set_value("DoubleT Lead", self.lead_merged.name, "merged_into", self.lead_active.name)

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email: str, role: str) -> str:
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": email.split("@")[0],
					"enabled": 1,
					"send_welcome_email": 0,
				}
			).insert(ignore_permissions=True)
			user.add_roles(role)
		return email

	def _b64(self, text: str) -> str:
		return base64.b64encode(text.encode("utf-8")).decode("ascii")

	def test_guest_blocked(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			download_import_template("DoubleT Lead", "csv")
		with self.assertRaises(frappe.PermissionError):
			validate_import_file("DoubleT Lead", self._b64("first_name\nA\n"), "a.csv")
		with self.assertRaises(frappe.PermissionError):
			execute_import_file("DoubleT Lead", self._b64("first_name\nA\n"), "a.csv")
		with self.assertRaises(frappe.PermissionError):
			export_filtered_list("DoubleT Lead", "csv")

	def test_size_and_row_limits(self):
		frappe.set_user(self.sales_user_1)
		oversized = base64.b64encode(b"x" * (MAX_IMPORT_FILE_BYTES + 1)).decode("ascii")
		with self.assertRaises(frappe.ValidationError):
			validate_import_file("DoubleT Lead", oversized, "big.csv")

		many_rows = "first_name\n" + "\n".join(f"Lead{i}" for i in range(501))
		with self.assertRaises(frappe.ValidationError):
			validate_import_file("DoubleT Lead", self._b64(many_rows), "many.csv")

	def test_duplicate_ignores_soft_merged_and_checks_company_permission(self):
		frappe.set_user(self.sales_user_1)
		csv_text = "\n".join(
			[
				"first_name,email,phone,lead_owner",
				f"DupPhone,new1-{self.unique}@example.com,+84901234567,{self.sales_user_1}",
				f"SoftMergedOk,merged-{self.unique}@example.com,0907654321,{self.sales_user_1}",
				f"OtherOwner,new2-{self.unique}@example.com,0912223344,{self.sales_user_2}",
			]
		)
		val = validate_import_file("DoubleT Lead", self._b64(csv_text), "leads.csv")
		self.assertEqual(val["total_rows"], 3)
		self.assertEqual(val["duplicate_rows"], 1)
		self.assertEqual(val["valid_rows"], 1)
		self.assertEqual(val["error_rows"], 1)

		res = execute_import_file("DoubleT Lead", self._b64(csv_text), "leads.csv")
		self.assertEqual(res["imported"], 1)
		self.assertEqual(res["skipped_duplicates"], 1)
		self.assertEqual(res["failed"], 1)

		# Contact linking restricted Company must fail validation
		contact_csv = "\n".join(
			[
				"first_name,email,company",
				f"ContactRestricted,cr-{self.unique}@example.com,{self.company_2.name}",
			]
		)
		c_val = validate_import_file("DoubleT Contact", self._b64(contact_csv), "contacts.csv")
		self.assertEqual(c_val["error_rows"], 1)
		self.assertEqual(c_val["valid_rows"], 0)

	def test_export_formula_injection_and_docperm(self):
		frappe.set_user("Administrator")
		formula_lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "=CMD()",
				"lead_owner": self.sales_user_1,
			}
		).insert()

		frappe.set_user(self.sales_user_1)
		export_filtered_list("DoubleT Lead", "csv", search="=CMD")
		csv_bytes = frappe.response["filecontent"].decode("utf-8-sig")
		self.assertIn("'=CMD()", csv_bytes)
		self.assertIn(formula_lead.name, csv_bytes)

		# DoubleT Task has export=0 for Sales User
		with self.assertRaises(frappe.PermissionError):
			export_filtered_list("DoubleT Task", "csv")

		frappe.set_user("Administrator")
		export_filtered_list("DoubleT Task", "xlsx")
		self.assertTrue(frappe.response["filename"].endswith(".xlsx"))
