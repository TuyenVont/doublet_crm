import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from doublet_crm.api.sales_targets import (
	delete_sales_target,
	get_sales_target_progress,
	get_sales_targets,
	save_sales_target,
)


class TestSalesTargets(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"x02-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"x02-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"x02-s2-{self.unique}@example.com", "Sales User")

		self.stage_won = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"X02 Won {self.unique}",
				"stage_type": "WON",
				"sort_order": 950,
				"enabled": 1,
			}
		).insert()

		self.contact_1 = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"X02 Contact1 {self.unique}",
				"contact_owner": self.sales_user_1,
			}
		).insert()

		self.contact_2 = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"X02 Contact2 {self.unique}",
				"contact_owner": self.sales_user_2,
			}
		).insert()

		self.today = getdate()

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "X02",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def test_rbac_crud_and_guest_blocked(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_sales_targets()
		with self.assertRaises(frappe.PermissionError):
			get_sales_target_progress()
		with self.assertRaises(frappe.PermissionError):
			save_sales_target({"salesperson": self.sales_user_1, "period_type": "Monthly", "year": self.today.year, "period_no": self.today.month, "target_amount": 1000})

		frappe.set_user(self.sales_user_1)
		with self.assertRaises(frappe.PermissionError):
			save_sales_target({"salesperson": self.sales_user_1, "period_type": "Monthly", "year": self.today.year, "period_no": self.today.month, "target_amount": 1000})

		frappe.set_user(self.sales_manager)
		res = save_sales_target(
			{
				"salesperson": self.sales_user_1,
				"period_type": "Monthly",
				"year": self.today.year,
				"period_no": self.today.month,
				"target_metric": "Won Deal Value",
				"target_amount": 500000,
			}
		)
		t1 = res["target"]["name"]
		with self.assertRaises(frappe.DuplicateEntryError):
			save_sales_target(
				{
					"salesperson": self.sales_user_1,
					"period_type": "Monthly",
					"year": self.today.year,
					"period_no": self.today.month,
					"target_metric": "Won Deal Value",
					"target_amount": 600000,
				}
			)

		save_sales_target(
			{
				"salesperson": self.sales_user_2,
				"period_type": "Monthly",
				"year": self.today.year,
				"period_no": self.today.month,
				"target_metric": "Won Deal Value",
				"target_amount": 300000,
			}
		)

		frappe.set_user(self.sales_user_1)
		s1_list = get_sales_targets(period_type="Monthly", year=self.today.year, period_no=self.today.month)
		self.assertFalse(s1_list["can_manage"])
		self.assertEqual([t["salesperson"] for t in s1_list["targets"]], [self.sales_user_1])
		with self.assertRaises(frappe.PermissionError):
			delete_sales_target(t1)

		frappe.set_user(self.sales_manager)
		delete_sales_target(t1)
		self.assertFalse(frappe.db.exists("DoubleT Sales Target", t1))

	def test_progress_won_deal_and_booked_sales_permission_scoped(self):
		frappe.set_user(self.sales_manager)
		save_sales_target(
			{
				"salesperson": self.sales_user_1,
				"period_type": "Monthly",
				"year": self.today.year,
				"period_no": self.today.month,
				"target_metric": "Won Deal Value",
				"target_amount": 1000,
			}
		)
		save_sales_target(
			{
				"salesperson": self.sales_user_2,
				"period_type": "Monthly",
				"year": self.today.year,
				"period_no": self.today.month,
				"target_metric": "Won Deal Value",
				"target_amount": 1000,
			}
		)

		frappe.set_user("Administrator")
		deal1 = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"X02 Won 1 {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact_1.name,
				"stage": self.stage_won.name,
				"deal_owner": self.sales_user_1,
				"amount": 800,
				"won_on": str(self.today),
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"X02 Won 2 {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact_2.name,
				"stage": self.stage_won.name,
				"deal_owner": self.sales_user_2,
				"amount": 1200,
				"won_on": str(self.today),
			}
		).insert()

		frappe.set_user(self.sales_user_1)
		prog_s1 = get_sales_target_progress(
			period_type="Monthly",
			year=self.today.year,
			period_no=self.today.month,
			salesperson=self.sales_user_2,  # must be ignored and scoped to self
			include_drilldown=1,
		)
		self.assertEqual(len(prog_s1["items"]), 1)
		item = prog_s1["items"][0]
		self.assertEqual(item["salesperson"], self.sales_user_1)
		self.assertGreaterEqual(item["actual_amount"], 800)
		self.assertTrue(any(d["name"] == deal1.name for d in item["drilldown"]))

		frappe.set_user(self.sales_manager)
		prog_mgr = get_sales_target_progress(
			period_type="Monthly",
			year=self.today.year,
			period_no=self.today.month,
		)
		salespeople = {i["salesperson"] for i in prog_mgr["items"]}
		self.assertTrue({self.sales_user_1, self.sales_user_2}.issubset(salespeople))
		self.assertFalse(prog_mgr["summary"]["mixed_metrics"])

		# Mixed metrics (Won Deal Value + Booked Sales) must NOT sum totals
		save_sales_target(
			{
				"salesperson": self.sales_user_1,
				"period_type": "Monthly",
				"year": self.today.year,
				"period_no": self.today.month,
				"target_metric": "Booked Sales",
				"target_amount": 2000,
			}
		)
		mixed = get_sales_target_progress(
			period_type="Monthly",
			year=self.today.year,
			period_no=self.today.month,
		)
		self.assertTrue(mixed["summary"]["mixed_metrics"])
		self.assertIsNone(mixed["summary"]["total_target"])
		self.assertIsNone(mixed["summary"]["total_actual"])
		self.assertIsNone(mixed["summary"]["attainment_pct"])
		self.assertIsNone(mixed["summary"]["remaining_amount"])
