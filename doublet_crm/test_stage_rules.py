import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.stage_rules import (
	check_deal_stage_requirements,
	get_stage_required_fields,
	save_stage_required_fields,
	update_deal_stage_with_fields,
)


class TestStageRequiredFields(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"ext16-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"ext16-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"ext16-s2-{self.unique}@example.com", "Sales User")

		self.stage_open = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"EXT16 Open {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 930,
				"enabled": 1,
			}
		).insert()
		self.stage_qualified = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"EXT16 Qualified {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 940,
				"enabled": 1,
			}
		).insert()

		self.contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"EXT16 Contact {self.unique}",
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
				"first_name": "EXT16",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def _make_deal(self, owner=None, stage=None, amount=0):
		return frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"EXT16 Deal {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact.name,
				"stage": stage or self.stage_open.name,
				"deal_owner": owner or self.sales_user_1,
				"amount": amount,
			}
		).insert()

	def test_rbac_config_and_allowlist_validation(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_stage_required_fields()
		with self.assertRaises(frappe.PermissionError):
			save_stage_required_fields(self.stage_qualified.name, [{"fieldname": "amount", "enabled": 1}])

		frappe.set_user(self.sales_user_1)
		res = get_stage_required_fields(self.stage_qualified.name)
		self.assertFalse(res["can_manage"])
		with self.assertRaises(frappe.PermissionError):
			save_stage_required_fields(self.stage_qualified.name, [{"fieldname": "amount", "enabled": 1}])

		frappe.set_user(self.sales_manager)
		with self.assertRaises(frappe.ValidationError):
			save_stage_required_fields(self.stage_qualified.name, [{"fieldname": "name", "enabled": 1}])
		with self.assertRaises(frappe.ValidationError):
			save_stage_required_fields(
				self.stage_qualified.name,
				[{"fieldname": "amount", "enabled": 1}, {"fieldname": "amount", "enabled": 1}],
			)

		saved = save_stage_required_fields(
			self.stage_qualified.name,
			[
				{"fieldname": "amount", "error_message": "Enter deal amount > 0", "enabled": 1},
				{"fieldname": "expected_close_date", "enabled": 1},
				{"fieldname": "company", "enabled": 1},
			],
		)
		self.assertTrue(saved["can_manage"])
		target = next(s for s in saved["stages"] if s["name"] == self.stage_qualified.name)
		self.assertEqual([r["fieldname"] for r in target["required_fields"]], ["amount", "expected_close_date", "company"])

	def test_stage_transition_enforcement_and_personal_company_skip(self):
		frappe.set_user(self.sales_manager)
		save_stage_required_fields(
			self.stage_qualified.name,
			[
				{"fieldname": "amount", "enabled": 1},
				{"fieldname": "expected_close_date", "enabled": 1},
				{"fieldname": "company", "enabled": 1},
			],
		)

		frappe.set_user(self.sales_user_1)
		deal = self._make_deal(owner=self.sales_user_1, stage=self.stage_open.name, amount=0)

		check = check_deal_stage_requirements(deal.name, self.stage_qualified.name)
		self.assertFalse(check["eligible"])
		# PERSONAL deal skips company requirement automatically
		self.assertEqual([m["fieldname"] for m in check["missing_fields"]], ["amount", "expected_close_date"])

		# Direct save into stage without required fields must fail
		deal.stage = self.stage_qualified.name
		with self.assertRaises(frappe.ValidationError):
			deal.save()

		# Another Sales User without access gets PermissionError on check/update
		frappe.set_user(self.sales_user_2)
		with self.assertRaises(frappe.PermissionError):
			check_deal_stage_requirements(deal.name, self.stage_qualified.name)
		with self.assertRaises(frappe.PermissionError):
			update_deal_stage_with_fields(
				deal.name,
				self.stage_qualified.name,
				field_values={"amount": 500, "expected_close_date": "2026-12-31"},
			)

		# Owner completes required fields atomically and moves stage
		frappe.set_user(self.sales_user_1)
		result = update_deal_stage_with_fields(
			deal.name,
			self.stage_qualified.name,
			field_values={"amount": 500, "expected_close_date": "2026-12-31"},
		)
		self.assertEqual(result["stage"], self.stage_qualified.name)
		deal.reload()
		self.assertEqual(deal.stage, self.stage_qualified.name)
		self.assertEqual(deal.amount, 500.0)

	def test_backward_compatibility_for_existing_deal_in_same_stage(self):
		frappe.set_user(self.sales_user_1)
		deal = self._make_deal(owner=self.sales_user_1, stage=self.stage_qualified.name, amount=0)

		# Manager adds required field AFTER deal is already in stage_qualified
		frappe.set_user(self.sales_manager)
		save_stage_required_fields(
			self.stage_qualified.name,
			[{"fieldname": "amount", "enabled": 1}],
		)

		# Editing unrelated field on deal without changing stage must still succeed
		frappe.set_user(self.sales_user_1)
		deal.reload()
		deal.deal_title = f"Updated Title {self.unique}"
		deal.save()
		self.assertEqual(deal.stage, self.stage_qualified.name)

	def test_lost_stage_appends_lost_reason_when_other_required_fields_missing(self):
		stage_lost = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"EXT16 Lost {self.unique}",
				"stage_type": "LOST",
				"sort_order": 950,
				"enabled": 1,
			}
		).insert()
		frappe.set_user(self.sales_manager)
		save_stage_required_fields(stage_lost.name, [{"fieldname": "amount", "enabled": 1}])

		frappe.set_user(self.sales_user_1)
		deal = self._make_deal(owner=self.sales_user_1, stage=self.stage_open.name, amount=0)
		check = check_deal_stage_requirements(deal.name, stage_lost.name)
		self.assertFalse(check["eligible"])
		self.assertEqual([m["fieldname"] for m in check["missing_fields"]], ["amount", "lost_reason"])

		result = update_deal_stage_with_fields(
			deal.name,
			stage_lost.name,
			field_values={"amount": 250, "lost_reason": "Budget cut"},
		)
		self.assertEqual(result["stage"], stage_lost.name)
		self.assertEqual(result["lost_reason"], "Budget cut")
