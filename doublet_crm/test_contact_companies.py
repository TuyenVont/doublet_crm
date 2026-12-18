import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.contact_companies import (
	get_company_contacts,
	get_contact_companies,
	save_contact_companies,
)
from doublet_crm.api.duplicate_merge import approve_merge_request, create_merge_request, execute_merge
from doublet_crm.doublet_crm.doctype.doublet_contact.doublet_contact import contact_belongs_to_company
from doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead import convert_lead
from doublet_crm.patches.backfill_contact_companies import execute as run_backfill_patch


class TestContactCompaniesNN(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"ext01-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"ext01-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"ext01-s2-{self.unique}@example.com", "Sales User")

		self.company_a = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"EXT01 Company A {self.unique}",
				"company_owner": self.sales_user_1,
			}
		).insert()
		self.company_b = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"EXT01 Company B {self.unique}",
				"company_owner": self.sales_user_1,
			}
		).insert()
		self.company_c_unlinked = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"EXT01 Company C {self.unique}",
				"company_owner": self.sales_user_1,
			}
		).insert()

		self.stage_open = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"EXT01 Open {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 960,
				"enabled": 1,
			}
		).insert()

		self.contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"EXT01 Contact {self.unique}",
				"company": self.company_a.name,
				"job_title": "Director",
				"contact_owner": self.sales_user_1,
			}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "EXT01",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def test_nn_sync_and_deal_validation(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_contact_companies(self.contact.name)
		with self.assertRaises(frappe.PermissionError):
			get_company_contacts(self.company_a.name)

		frappe.set_user(self.sales_user_1)
		res = save_contact_companies(
			self.contact.name,
			[
				{"company": self.company_a.name, "role_title": "CEO", "is_primary": 1, "is_active": 1},
				{"company": self.company_b.name, "role_title": "Advisor", "is_primary": 0, "is_active": 1},
			],
		)
		self.assertEqual(res["primary_company"], self.company_a.name)
		self.assertEqual(len(res["companies"]), 2)

		self.contact.reload()
		self.assertTrue(contact_belongs_to_company(self.contact, self.company_a.name))
		self.assertTrue(contact_belongs_to_company(self.contact, self.company_b.name))
		self.assertFalse(contact_belongs_to_company(self.contact, self.company_c_unlinked.name))

		# Deal can now be created for Secondary Company B
		deal_b = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"EXT01 Deal B {self.unique}",
				"deal_type": "COMPANY",
				"company": self.company_b.name,
				"contact": self.contact.name,
				"stage": self.stage_open.name,
				"deal_owner": self.sales_user_1,
			}
		).insert()
		self.assertEqual(deal_b.company, self.company_b.name)

		# Deal for unlinked Company C must fail
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "DoubleT Deal",
					"deal_title": f"EXT01 Deal C {self.unique}",
					"deal_type": "COMPANY",
					"company": self.company_c_unlinked.name,
					"contact": self.contact.name,
					"stage": self.stage_open.name,
					"deal_owner": self.sales_user_1,
				}
			).insert()

		# get_company_contacts returns contact for Secondary Company B
		comp_b_contacts = get_company_contacts(self.company_b.name)
		self.assertTrue(any(c["name"] == self.contact.name for c in comp_b_contacts["contacts"]))

		# Patch backfill is idempotent
		run_backfill_patch()
		self.contact.reload()
		self.assertEqual(len(self.contact.companies), 2)

	def test_lead_conversion_appends_secondary_company(self):
		frappe.set_user(self.sales_user_1)
		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"EXT01 Lead {self.unique}",
				"status": "QUALIFIED",
				"lead_owner": self.sales_user_1,
			}
		).insert()
		out = convert_lead(
			lead_name=lead.name,
			existing_contact=self.contact.name,
			existing_company=self.company_b.name,
			create_deal=0,
		)
		self.assertEqual(out["company"], self.company_b.name)
		self.contact.reload()
		self.assertEqual(self.contact.company, self.company_a.name)
		self.assertTrue(contact_belongs_to_company(self.contact, self.company_b.name))

	def test_company_merge_dedupes_contact_companies_and_preserves_primary(self):
		frappe.set_user("Administrator")
		save_contact_companies(
			self.contact.name,
			[
				{"company": self.company_a.name, "role_title": "CEO", "is_primary": 1, "is_active": 1},
				{"company": self.company_b.name, "role_title": "Advisor", "is_primary": 0, "is_active": 1},
			],
		)
		req = create_merge_request(
			entity_type="DoubleT Company",
			primary_record=self.company_a.name,
			duplicate_record=self.company_b.name,
			reason="Merge duplicate companies",
		)
		approve_merge_request(req["name"], review_note="Approved", execute_now=0)
		res = execute_merge(req["name"])
		self.assertEqual(res["status"], "Merged", res.get("error_message"))

		self.contact.reload()
		self.assertEqual(len(self.contact.companies), 1)
		self.assertEqual(self.contact.companies[0].company, self.company_a.name)
		self.assertEqual(self.contact.companies[0].is_primary, 1)
		self.assertEqual(self.contact.company, self.company_a.name)

	def test_lead_conversion_reactivates_inactive_company_and_preserves_restricted_links(self):
		# 1. Attach inactive company_b and restricted company_d (owned by sales_user_2) as Admin
		frappe.set_user("Administrator")
		company_d_restricted = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"EXT01 Restricted D {self.unique}",
				"company_owner": self.sales_user_2,
			}
		).insert()
		save_contact_companies(
			self.contact.name,
			[
				{"company": self.company_a.name, "role_title": "CEO", "is_primary": 1, "is_active": 1},
				{"company": self.company_b.name, "role_title": "Old", "is_primary": 0, "is_active": 0},
				{"company": company_d_restricted.name, "role_title": "Board", "is_primary": 0, "is_active": 1},
			],
		)

		# 2. sales_user_1 saves readable companies; restricted company_d_restricted must be preserved
		frappe.set_user(self.sales_user_1)
		res = save_contact_companies(
			self.contact.name,
			[
				{"company": self.company_a.name, "role_title": "CEO", "is_primary": 1, "is_active": 1},
				{"company": self.company_b.name, "role_title": "Old", "is_primary": 0, "is_active": 0},
			],
		)
		self.assertTrue(any(r.get("restricted") for r in res["companies"]))
		self.contact.reload()
		self.assertIn(company_d_restricted.name, {r.company for r in self.contact.companies})

		# 3. Lead conversion reusing contact with inactive company_b reactivates row instead of duplicating
		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"EXT01 Reactivate {self.unique}",
				"status": "QUALIFIED",
				"lead_owner": self.sales_user_1,
			}
		).insert()
		convert_lead(
			lead_name=lead.name,
			existing_contact=self.contact.name,
			existing_company=self.company_b.name,
			create_deal=0,
		)
		self.contact.reload()
		b_rows = [r for r in self.contact.companies if r.company == self.company_b.name]
		self.assertEqual(len(b_rows), 1)
		self.assertEqual(b_rows[0].is_active, 1)
