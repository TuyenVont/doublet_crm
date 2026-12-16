import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, getdate, nowdate

from doublet_crm.api.recurring_deals import (
	build_renewal_key,
	create_renewal_deal_now,
	get_deal_renewal_context,
	process_due_renewals,
	run_due_renewals_now,
	update_deal_renewal_settings,
)


class TestRecurringRenewalDeals(FrappeTestCase):
	def setUp(self):
		self.unique = frappe.generate_hash(length=8)
		self.open_stage = self._make_stage(f"EXT30-Open-{self.unique}", "OPEN", 1)
		self.followup_open_stage = self._make_stage(f"EXT30-FollowUp-{self.unique}", "OPEN", 2)
		self.won_stage = self._make_stage(f"EXT30-Won-{self.unique}", "WON", 3)

		self.sales_user_a = self._make_user("Sales User", f"ext30-a-{self.unique}")
		self.sales_user_b = self._make_user("Sales User", f"ext30-b-{self.unique}")
		self.sales_manager = self._make_user("Sales Manager", f"ext30-mgr-{self.unique}")

		self.company = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"EXT30 Co {self.unique}",
				"company_owner": self.sales_user_a.name,
			}
		).insert()
		self.contact_a = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"EXT30 Contact A {self.unique}",
				"company": self.company.name,
				"contact_owner": self.sales_user_a.name,
			}
		).insert()
		self.contact_b = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"EXT30 Contact B {self.unique}",
				"company": self.company.name,
				"contact_owner": self.sales_user_b.name,
			}
		).insert()
		self.campaign = frappe.get_doc(
			{
				"doctype": "DoubleT Campaign",
				"campaign_name": f"EXT30 Campaign {self.unique}",
				"campaign_code": f"ext30-{self.unique}".lower(),
				"status": "Active",
			}
		).insert()
		self.product = frappe.get_doc(
			{
				"doctype": "DoubleT Product",
				"product_name": f"EXT30 Product {self.unique}",
				"sku": f"EXT30-SKU-{self.unique}",
				"standard_price": 120,
				"is_active": 1,
			}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_stage(self, name, stage_type, sort_order):
		return frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": name,
				"sort_order": sort_order,
				"stage_type": stage_type,
				"enabled": 1,
			}
		).insert()

	def _make_user(self, role, prefix):
		return frappe.get_doc(
			{
				"doctype": "User",
				"email": f"{prefix}@example.invalid",
				"first_name": prefix,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		).insert()

	def _make_deal(self, **overrides):
		data = {
			"doctype": "DoubleT Deal",
			"deal_title": f"Annual SaaS {self.unique}",
			"deal_type": "COMPANY",
			"company": self.company.name,
			"contact": self.contact_a.name,
			"deal_owner": self.sales_user_a.name,
			"stage": self.open_stage.name,
			"amount": 500,
			"campaign": self.campaign.name,
			"utm_source": "web",
			"utm_medium": "cpc",
			"deal_contacts": [
				{"contact": self.contact_a.name, "role": "Decision Maker", "is_primary": 1}
			],
			"interested_products": [{"product": self.product.name, "quantity": 2}],
		}
		data.update(overrides)
		return frappe.get_doc(data).insert()

	def test_regular_deals_normalize_empty_renewal_key_and_open_deal_allows_blank_next_date(self):
		deal1 = self._make_deal(deal_title=f"Regular 1 {self.unique}")
		deal2 = self._make_deal(
			deal_title=f"Recurring Open {self.unique}",
			is_recurring=1,
			renewal_interval="Monthly",
			renewal_lead_days=14,
		)
		deal1.reload()
		deal2.reload()
		self.assertIsNone(deal1.renewal_key)
		self.assertEqual(deal1.renewal_status, "Inactive")
		self.assertIsNone(deal2.renewal_key)
		self.assertEqual(deal2.renewal_status, "Active")
		self.assertFalse(deal2.next_renewal_date)

		# Moving OPEN recurring deal to WON auto-computes next_renewal_date
		deal2.stage = self.won_stage.name
		deal2.save()
		deal2.reload()
		self.assertTrue(deal2.next_renewal_date)

	def test_preserves_completed_or_paused_status_on_unrelated_deal_edits(self):
		deal = self._make_deal(
			stage=self.won_stage.name,
			is_recurring=1,
			renewal_interval="Monthly",
			next_renewal_date=add_days(nowdate(), 5),
		)
		update_deal_renewal_settings(
			deal.name,
			{
				"is_recurring": 1,
				"renewal_interval": "Monthly",
				"renewal_lead_days": 14,
				"next_renewal_date": str(add_days(nowdate(), 5)),
				"renewal_status": "Paused",
			},
		)
		deal.reload()
		self.assertEqual(deal.renewal_status, "Paused")
		deal.deal_title = f"Updated Title {self.unique}"
		deal.save()
		deal.reload()
		self.assertEqual(deal.renewal_status, "Paused")

	def test_scheduler_due_window_inheritance_idempotency_and_chaining(self):
		due_date = getdate(add_days(nowdate(), 10))
		deal = self._make_deal(
			stage=self.won_stage.name,
			is_recurring=1,
			renewal_interval="Quarterly",
			renewal_lead_days=14,
			renewal_target_stage=self.followup_open_stage.name,
			next_renewal_date=due_date,
		)

		# Before lead window (today - 5 days => 15 days before due > 14 lead_days): not due
		early = process_due_renewals(as_of_date=add_days(due_date, -15))
		self.assertEqual(early["created"], [])

		# Inside lead window (10 days before due <= 14 lead_days): creates renewal deal
		first_run = process_due_renewals(as_of_date=add_days(due_date, -10))
		self.assertEqual(len(first_run["created"]), 1)
		renewal_name = first_run["created"][0]

		# Re-running scheduler does not duplicate
		second_run = process_due_renewals(as_of_date=add_days(due_date, -9))
		self.assertEqual(second_run["created"], [])

		# Manual retry also returns Skipped Duplicate without creating a second deal
		manual_retry = create_renewal_deal_now(deal.name)
		self.assertEqual(manual_retry["status"], "Skipped Duplicate")
		self.assertEqual(manual_retry["renewal_deal"], renewal_name)

		deal.reload()
		self.assertEqual(deal.renewal_status, "Completed")

		renewal = frappe.get_doc("DoubleT Deal", renewal_name)
		self.assertEqual(renewal.deal_title, f"Annual SaaS {self.unique} (Renewal #1)")
		self.assertEqual(renewal.company, self.company.name)
		self.assertEqual(renewal.deal_owner, self.sales_user_a.name)
		self.assertEqual(renewal.stage, self.followup_open_stage.name)
		self.assertEqual(renewal.campaign, self.campaign.name)
		self.assertEqual(renewal.utm_source, "web")
		self.assertEqual(len(renewal.deal_contacts), 1)
		self.assertEqual(len(renewal.interested_products), 1)
		self.assertEqual(renewal.renewed_from_deal, deal.name)
		self.assertEqual(renewal.renewal_root_deal, deal.name)
		self.assertEqual(renewal.renewal_cycle_no, 1)
		self.assertEqual(renewal.renewal_key, build_renewal_key(deal.name, due_date))
		self.assertEqual(getdate(renewal.next_renewal_date), getdate(add_months(due_date, 3)))

		# Open renewal deal does NOT chain further until it is WON
		open_check = process_due_renewals(as_of_date=add_months(due_date, 4))
		self.assertNotIn(renewal.name, open_check["created"])

		# Once cycle #1 is WON and due, cycle #2 is created
		renewal.stage = self.won_stage.name
		renewal.save()
		cycle2_run = process_due_renewals(as_of_date=add_months(due_date, 3))
		self.assertEqual(len(cycle2_run["created"]), 1)
		cycle2 = frappe.get_doc("DoubleT Deal", cycle2_run["created"][0])
		self.assertEqual(cycle2.deal_title, f"Annual SaaS {self.unique} (Renewal #2)")
		self.assertEqual(cycle2.renewed_from_deal, renewal.name)
		self.assertEqual(cycle2.renewal_root_deal, deal.name)
		self.assertEqual(cycle2.renewal_cycle_no, 2)

	def test_renewal_end_date_stops_chain_with_skipped_ended(self):
		due_date = getdate(add_days(nowdate(), 3))
		deal = self._make_deal(
			stage=self.won_stage.name,
			is_recurring=1,
			renewal_interval="Monthly",
			renewal_lead_days=14,
			next_renewal_date=due_date,
			renewal_end_date=add_days(due_date, -1),
		)
		res = process_due_renewals(as_of_date=nowdate())
		self.assertEqual(res["created"], [])
		self.assertTrue(any(item["deal"] == deal.name and item["status"] == "Skipped Ended" for item in res["skipped"]))
		deal.reload()
		self.assertEqual(deal.renewal_status, "Completed")

	def test_rbac_and_manual_contact_filtering_and_manager_batch_owner_preservation(self):
		due_date = getdate(add_days(nowdate(), 5))
		# Deal owned by sales_user_a, containing both contact_a (owned by A) and contact_b (owned by B)
		deal_a = self._make_deal(
			stage=self.won_stage.name,
			is_recurring=1,
			renewal_interval="Custom Days",
			renewal_interval_days=30,
			renewal_lead_days=14,
			next_renewal_date=due_date,
			deal_contacts=[
				{"contact": self.contact_a.name, "role": "Decision Maker", "is_primary": 1},
				{"contact": self.contact_b.name, "role": "Operator", "is_primary": 0},
			],
		)

		# Guest blocked
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_deal_renewal_context(deal_a.name)
		with self.assertRaises(frappe.PermissionError):
			run_due_renewals_now()

		# Sales User B cannot access or trigger Sales User A's deal or run batch
		frappe.set_user(self.sales_user_b.name)
		with self.assertRaises(frappe.PermissionError):
			get_deal_renewal_context(deal_a.name)
		with self.assertRaises(frappe.PermissionError):
			create_renewal_deal_now(deal_a.name)
		with self.assertRaises(frappe.PermissionError):
			run_due_renewals_now()

		# Sales User A can trigger manual renewal; unreadable contact_b is safely filtered out
		frappe.set_user(self.sales_user_a.name)
		manual_res = create_renewal_deal_now(deal_a.name)
		self.assertEqual(manual_res["status"], "Created")
		renewal_a = frappe.get_doc("DoubleT Deal", manual_res["renewal_deal"])
		self.assertEqual([r.contact for r in renewal_a.deal_contacts], [self.contact_a.name])

		# Sales Manager calling run_due_renewals_now preserves original deal_owner (sales_user_a)
		deal_mgr_test = self._make_deal(
			deal_title=f"Manager Batch {self.unique}",
			stage=self.won_stage.name,
			is_recurring=1,
			renewal_interval="Monthly",
			renewal_lead_days=14,
			next_renewal_date=due_date,
		)
		frappe.set_user(self.sales_manager.name)
		mgr_res = run_due_renewals_now(as_of_date=nowdate())
		self.assertIn(deal_mgr_test.name, [
			frappe.db.get_value("DoubleT Deal", d, "renewed_from_deal") for d in mgr_res["created"]
		])
		created_for_mgr_test = frappe.db.get_value(
			"DoubleT Deal",
			{"renewed_from_deal": deal_mgr_test.name},
			["name", "deal_owner"],
			as_dict=True,
		)
		self.assertEqual(created_for_mgr_test.deal_owner, self.sales_user_a.name)
