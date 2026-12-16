from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.deal_contacts import get_deal_contacts, save_deal_contacts


class TestDoubleTDealContacts(FrappeTestCase):
	def setUp(self):
		unique = frappe.generate_hash(length=10)
		self.stage = frappe.get_doc({
			"doctype": "DoubleT Deal Stage",
			"stage_name": f"Stage-{unique}",
			"sort_order": 1,
			"stage_type": "OPEN",
			"enabled": 1,
		}).insert()
		self.company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Company-{unique}",
		}).insert()
		self.other_company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"OtherCo-{unique}",
		}).insert()

		self.contact_dm = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": "An",
			"last_name": "Nguyen",
			"company": self.company.name,
			"job_title": "CEO",
		}).insert()
		self.contact_op = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": "Binh",
			"last_name": "Tran",
			"company": self.company.name,
			"job_title": "Operations Lead",
		}).insert()
		self.contact_quote = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": "Chi",
			"last_name": "Le",
			"company": self.company.name,
			"job_title": "Procurement",
		}).insert()
		self.contact_other = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": "Dung",
			"last_name": "Pham",
			"company": self.other_company.name,
		}).insert()

		self.deal = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Enterprise Deal {unique}",
			"deal_type": "COMPANY",
			"company": self.company.name,
			"contact": self.contact_dm.name,
			"stage": self.stage.name,
		}).insert()

	def _make_user(self, role):
		return frappe.get_doc({
			"doctype": "User",
			"email": f"b07-{frappe.generate_hash(length=8)}@example.invalid",
			"first_name": role,
			"enabled": 1,
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}).insert()

	def test_save_and_get_multi_role_contacts_preserves_primary_deal_contact(self):
		payload = [
			{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 1, "notes": "Final sign-off"},
			{"contact": self.contact_op.name, "role": "Operator", "is_primary": 0, "notes": ""},
			{"contact": self.contact_quote.name, "role": "Quotation Contact", "is_primary": 0, "notes": "Send PDF"},
		]
		res = save_deal_contacts(self.deal.name, payload)
		self.assertEqual(len(res["contacts"]), 3)
		self.assertEqual(res["primary_contact"], self.contact_dm.name)
		self.assertEqual([c["role"] for c in res["contacts"]], ["Decision Maker", "Operator", "Quotation Contact"])

		reloaded = frappe.get_doc("DoubleT Deal", self.deal.name)
		self.assertEqual(reloaded.contact, self.contact_dm.name)
		self.assertEqual(len(reloaded.deal_contacts), 3)

	def test_validation_rejects_wrong_company_duplicate_pair_invalid_role_and_multiple_primary(self):
		with self.assertRaises(frappe.ValidationError):
			save_deal_contacts(
				self.deal.name,
				[{"contact": self.contact_other.name, "role": "Decision Maker", "is_primary": 0}],
			)

		with self.assertRaises(frappe.ValidationError):
			save_deal_contacts(
				self.deal.name,
				[
					{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 0},
					{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 0},
				],
			)

		with self.assertRaises(frappe.ValidationError):
			save_deal_contacts(
				self.deal.name,
				[{"contact": self.contact_dm.name, "role": "Invalid Role", "is_primary": 0}],
			)

		with self.assertRaises(frappe.ValidationError):
			save_deal_contacts(
				self.deal.name,
				[
					{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 1},
					{"contact": self.contact_op.name, "role": "Operator", "is_primary": 1},
				],
			)

	def test_rbac_guest_sales_users_and_sales_manager(self):
		user_a = self._make_user("Sales User")
		user_b = self._make_user("Sales User")
		manager = self._make_user("Sales Manager")

		self.deal.deal_owner = user_a.name
		self.deal.save()
		for c in (self.contact_dm, self.contact_op):
			c.contact_owner = user_a.name
			c.save()
		self.company.company_owner = user_a.name
		self.company.save()

		prev_user = frappe.session.user
		try:
			frappe.set_user("Guest")
			with self.assertRaises(frappe.PermissionError):
				get_deal_contacts(self.deal.name)
			with self.assertRaises(frappe.PermissionError):
				save_deal_contacts(self.deal.name, [{"contact": self.contact_dm.name, "role": "Decision Maker"}])

			frappe.set_user(user_a.name)
			saved = save_deal_contacts(
				self.deal.name,
				[{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 1}],
			)
			self.assertEqual(len(saved["contacts"]), 1)

			frappe.set_user(user_b.name)
			with self.assertRaises(frappe.PermissionError):
				get_deal_contacts(self.deal.name)
			with self.assertRaises(frappe.PermissionError):
				save_deal_contacts(self.deal.name, [{"contact": self.contact_op.name, "role": "Operator"}])

			frappe.set_user(manager.name)
			mgr_res = save_deal_contacts(
				self.deal.name,
				[
					{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 1},
					{"contact": self.contact_op.name, "role": "Operator", "is_primary": 0},
				],
			)
			self.assertEqual(len(mgr_res["contacts"]), 2)
		finally:
			frappe.set_user(prev_user)

	def test_save_deal_contacts_enforces_permlevel_2_write_access(self):
		manager = self._make_user("Sales Manager")
		prev_user = frappe.session.user
		try:
			frappe.set_user(manager.name)
			with patch("frappe.model.meta.Meta.get_permlevel_access", return_value=[0]):
				with self.assertRaises(frappe.PermissionError):
					save_deal_contacts(
						self.deal.name,
						[{"contact": self.contact_dm.name, "role": "Decision Maker", "is_primary": 1}],
					)
		finally:
			frappe.set_user(prev_user)
