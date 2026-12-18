import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.custom_fields import (
	delete_custom_field,
	get_custom_fields_schema,
	get_record_custom_fields,
	save_custom_field,
	save_record_custom_fields,
)
from doublet_crm.api.tags import (
	add_record_tag,
	get_record_tags,
	get_tagged_docnames,
	list_available_tags,
	remove_record_tag,
)


class TestCustomFieldsAndTags(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"ext28-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"ext28-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"ext28-s2-{self.unique}@example.com", "Sales User")
		self.created_custom_fields = []

		self.lead_1 = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"EXT28 Lead1 {self.unique}",
				"lead_owner": self.sales_user_1,
			}
		).insert()
		self.lead_2 = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"EXT28 Lead2 {self.unique}",
				"lead_owner": self.sales_user_2,
			}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		for cf_name in self.created_custom_fields:
			if frappe.db.exists("Custom Field", cf_name):
				frappe.delete_doc("Custom Field", cf_name, force=1)
				frappe.clear_cache(doctype="DoubleT Lead")

	def _make_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "EXT28",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def test_custom_field_admin_rbac_permlevel_and_cache_clear(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_custom_fields_schema("DoubleT Lead")

		frappe.set_user(self.sales_manager)
		with self.assertRaises(frappe.PermissionError):
			save_custom_field(
				{
					"dt": "DoubleT Lead",
					"label": f"Segment {self.unique}",
					"fieldtype": "Data",
					"permlevel": 0,
				}
			)

		frappe.set_user("Administrator")
		cf_public = save_custom_field(
			{
				"dt": "DoubleT Lead",
				"fieldname": f"custom_seg_{self.unique}",
				"label": f"Segment {self.unique}",
				"fieldtype": "Select",
				"options": "Enterprise\nSMB",
				"permlevel": 0,
			}
		)["field"]
		self.created_custom_fields.append(cf_public["name"])

		cf_restricted = save_custom_field(
			{
				"dt": "DoubleT Lead",
				"fieldname": f"custom_margin_{self.unique}",
				"label": f"Margin {self.unique}",
				"fieldtype": "Currency",
				"permlevel": 2,
			}
		)["field"]
		self.created_custom_fields.append(cf_restricted["name"])

		# Sales User 1 can read/write permlevel 0 but cannot see or write permlevel 2
		frappe.set_user(self.sales_user_1)
		schema_s1 = get_custom_fields_schema("DoubleT Lead")
		names_s1 = {f["fieldname"] for f in schema_s1["fields"]}
		self.assertIn(cf_public["fieldname"], names_s1)
		self.assertNotIn(cf_restricted["fieldname"], names_s1)

		saved = save_record_custom_fields(
			"DoubleT Lead",
			self.lead_1.name,
			{cf_public["fieldname"]: "Enterprise"},
		)
		self.assertEqual(saved["values"][cf_public["fieldname"]], "Enterprise")

		with self.assertRaises(frappe.PermissionError):
			save_record_custom_fields(
				"DoubleT Lead",
				self.lead_1.name,
				{cf_restricted["fieldname"]: 99},
			)

		frappe.set_user("Administrator")
		delete_custom_field(cf_public["name"])
		self.assertFalse(frappe.db.exists("Custom Field", cf_public["name"]))

	def test_tags_exact_matching_and_no_permission_leakage(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_available_tags("DoubleT Lead")

		frappe.set_user(self.sales_user_1)
		add_record_tag("DoubleT Lead", self.lead_1.name, f"vip-{self.unique}")

		frappe.set_user(self.sales_user_2)
		add_record_tag("DoubleT Lead", self.lead_2.name, f"vip-{self.unique}-pro")

		# Sales User 1 must NOT see tag from Sales User 2's lead, and exact tag match must not match -pro
		frappe.set_user(self.sales_user_1)
		avail = list_available_tags("DoubleT Lead")
		tag_names = {t["tag"] for t in avail["tags"]}
		self.assertIn(f"vip-{self.unique}", tag_names)
		self.assertNotIn(f"vip-{self.unique}-pro", tag_names)

		exact_docs = get_tagged_docnames("DoubleT Lead", f"vip-{self.unique}")["docnames"]
		self.assertEqual(exact_docs, [self.lead_1.name])

		remove_record_tag("DoubleT Lead", self.lead_1.name, f"vip-{self.unique}")
		self.assertEqual(get_record_tags("DoubleT Lead", self.lead_1.name)["tags"], [])
