import csv
import io
import json
import math

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from doublet_crm.api.marketing import (
	get_campaign_roi_report,
	get_customer_journey_report,
	get_utm_attribution_report,
)
from doublet_crm.report_tools import _safe_cell, export_report
from doublet_crm.reports import get_marketing_roi_journey


class TestMarketingRoiJourneyReport(FrappeTestCase):
	def setUp(self):
		self.suffix = frappe.generate_hash(length=6)
		frappe.set_user("Administrator")
		self.mgr_user = self._ensure_user(f"mkt_mgr_{self.suffix}@example.com", "Sales Manager")
		self.s1_user = self._ensure_user(f"mkt_s1_{self.suffix}@example.com", "Sales User")
		self.s2_user = self._ensure_user(f"mkt_s2_{self.suffix}@example.com", "Sales User")
		self.stage_open = self._ensure_stage(f"MKT Open {self.suffix}", "OPEN")
		self.stage_won = self._ensure_stage(f"MKT Won {self.suffix}", "WON")
		self.cat = self._ensure_category(f"MKT Cat {self.suffix}")
		self.prod = self._ensure_product(f"MKT-P-{self.suffix}", self.cat, 1000)
		self.source_fb = self._ensure_source("Facebook Ads")
		self.source_zalo = self._ensure_source("Zalo OA")

		self.created = []

		# Campaign A: budget 0, actual 1000 (effective = 1000)
		self.camp_paid = frappe.get_doc({
			"doctype": "DoubleT Campaign",
			"campaign_name": f"Paid Camp {self.suffix}",
			"campaign_code": f"paid-{self.suffix}",
			"status": "Active",
			"budget": 0,
			"actual_cost": 1000,
			"start_date": "2026-12-01",
			"end_date": "2026-12-31",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Campaign", self.camp_paid.name))

		# Campaign B: zero cost (budget 0, actual 0) + CSV injection test in name
		self.camp_zero = frappe.get_doc({
			"doctype": "DoubleT Campaign",
			"campaign_name": f"=SUM(1,1) Zero {self.suffix}",
			"campaign_code": f"zero-{self.suffix}",
			"status": "Active",
			"budget": 0,
			"actual_cost": 0,
			"start_date": "2026-12-01",
			"end_date": "2026-12-31",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Campaign", self.camp_zero.name))

		# Sales 1: Lead, Contact, Won Deal, Confirmed Order on Paid Camp (rev = 3000 -> ROAS 3.0, ROI 200%)
		self.l1 = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": f"Lead1 {self.suffix}",
			"lead_owner": self.s1_user,
			"source": self.source_fb,
			"campaign": self.camp_paid.name,
			"utm_source": "facebook",
			"utm_medium": "cpc",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Lead", self.l1.name))

		self.c1 = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Cust1 {self.suffix}",
			"contact_owner": self.s1_user,
			"customer_segment": "Retail",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Contact", self.c1.name))

		self.d1 = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Deal1 {self.suffix}",
			"deal_type": "PERSONAL",
			"contact": self.c1.name,
			"deal_owner": self.s1_user,
			"stage": self.stage_won,
			"source": self.source_fb,
			"campaign": self.camp_paid.name,
			"utm_source": "facebook",
			"utm_medium": "cpc",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Deal", self.d1.name))

		self.o1 = frappe.get_doc({
			"doctype": "DoubleT Order",
			"status": "Draft",
			"order_date": "2026-12-10",
			"customer_type": "PERSONAL",
			"contact": self.c1.name,
			"deal": self.d1.name,
			"items": [{"product": self.prod, "quantity": 3, "unit_price": 1000}],
		}).insert(ignore_permissions=True)
		self.o1.status = "Confirmed"
		self.o1.save(ignore_permissions=True)
		self.created.append(("DoubleT Order", self.o1.name))

		# Sales 2: Lead, Contact, Open Deal, Confirmed Order on Zero Camp (rev = 2000 -> cost=0 -> ROAS=None, ROI=None)
		self.l2 = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": f"Lead2 {self.suffix}",
			"lead_owner": self.s2_user,
			"source": self.source_zalo,
			"campaign": self.camp_zero.name,
			"utm_source": "zalo",
			"utm_medium": "chat",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Lead", self.l2.name))

		self.c2 = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Cust2 {self.suffix}",
			"contact_owner": self.s2_user,
			"customer_segment": "Wholesale",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Contact", self.c2.name))

		self.d2 = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Deal2 {self.suffix}",
			"deal_type": "PERSONAL",
			"contact": self.c2.name,
			"deal_owner": self.s2_user,
			"stage": self.stage_open,
			"source": self.source_zalo,
			"campaign": self.camp_zero.name,
			"utm_source": "zalo",
			"utm_medium": "chat",
		}).insert(ignore_permissions=True)
		self.created.append(("DoubleT Deal", self.d2.name))

		self.o2 = frappe.get_doc({
			"doctype": "DoubleT Order",
			"status": "Draft",
			"order_date": "2026-12-12",
			"customer_type": "PERSONAL",
			"contact": self.c2.name,
			"deal": self.d2.name,
			"items": [{"product": self.prod, "quantity": 2, "unit_price": 1000}],
		}).insert(ignore_permissions=True)
		self.o2.status = "Confirmed"
		self.o2.save(ignore_permissions=True)
		self.created.append(("DoubleT Order", self.o2.name))

	def tearDown(self):
		frappe.set_user("Administrator")
		for dt, name in reversed(self.created):
			if frappe.db.exists(dt, name):
				if dt == "DoubleT Order":
					frappe.db.set_value(dt, name, "status", "Draft", update_modified=False)
				frappe.delete_doc(dt, name, ignore_permissions=True, force=True)

	def _ensure_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}).insert(ignore_permissions=True)
		return user.name

	def _ensure_stage(self, name, stage_type):
		if frappe.db.exists("DoubleT Deal Stage", name):
			return name
		return frappe.get_doc({
			"doctype": "DoubleT Deal Stage",
			"stage_name": name,
			"stage_type": stage_type,
			"sort_order": 10 if stage_type == "OPEN" else 90,
			"enabled": 1,
		}).insert(ignore_permissions=True).name

	def _ensure_category(self, name):
		if frappe.db.exists("DoubleT Product Category", name):
			return name
		return frappe.get_doc({
			"doctype": "DoubleT Product Category",
			"category_name": name,
		}).insert(ignore_permissions=True).name

	def _ensure_product(self, sku, category, price):
		if frappe.db.exists("DoubleT Product", sku):
			return sku
		return frappe.get_doc({
			"doctype": "DoubleT Product",
			"product_name": f"Product {sku}",
			"sku": sku,
			"product_kind": "Standard",
			"category": category,
			"price": price,
			"is_active": 1,
		}).insert(ignore_permissions=True).name

	def _ensure_source(self, name):
		if frappe.db.exists("DoubleT Lead Source", name):
			return name
		return frappe.get_doc({
			"doctype": "DoubleT Lead Source",
			"source_name": name,
		}).insert(ignore_permissions=True).name

	def test_guest_blocked_403(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31")
		with self.assertRaises(frappe.PermissionError):
			export_report("marketing-roi", {"start_date": "2026-12-01", "end_date": "2026-12-31"})

	def test_zero_cost_no_nan_and_matches_canonical_api(self):
		frappe.set_user("Administrator")
		res = get_marketing_roi_journey(from_date="2026-12-01", to_date="2026-12-31")
		self.assertTrue(res["canonical_api_used"])

		# Parity with Tuyền's canonical APIs
		canon_roi = get_campaign_roi_report("2026-12-01", "2026-12-31")
		canon_utm = get_utm_attribution_report("2026-12-01", "2026-12-31", group_by="source_medium")
		canon_journey = get_customer_journey_report("2026-12-01", "2026-12-31")
		self.assertEqual(res["campaign_roi"]["summary"], canon_roi["summary"])
		self.assertEqual(res["utm_attribution"]["summary"], canon_utm["summary"])
		self.assertEqual(res["customer_journey"]["summary"], canon_journey["summary"])

		# Paid campaign math
		paid_row = next(r for r in res["campaign_roi"]["rows"] if r["campaign"] == self.camp_paid.name)
		self.assertEqual(paid_row["effective_cost"], 1000.0)
		self.assertEqual(paid_row["revenue"], 3000.0)
		self.assertEqual(paid_row["roas"], 3.0)
		self.assertEqual(paid_row["roi_percent"], 200.0)
		self.assertEqual(paid_row["won_deal_count"], 1)

		# Zero-cost campaign returns None (not NaN/Infinity/0)
		zero_row = next(r for r in res["campaign_roi"]["rows"] if r["campaign"] == self.camp_zero.name)
		self.assertEqual(zero_row["effective_cost"], 0.0)
		self.assertEqual(zero_row["cost_source"], "none")
		self.assertIsNone(zero_row["roas"])
		self.assertIsNone(zero_row["roi_percent"])
		self.assertIsNone(zero_row["cpl"])
		self.assertIsNone(zero_row["cac"])

		# CSV export with BOM + formula injection protection + N/A for zero cost
		csv_res = export_report(
			"marketing-roi",
			{"start_date": "2026-12-01", "end_date": "2026-12-31"},
		)
		self.assertTrue(csv_res["content"].startswith("\ufeff"))
		self.assertNotIn("NaN", csv_res["content"])
		self.assertNotIn("Infinity", csv_res["content"])
		self.assertIn(f"'=SUM(1,1) Zero {self.suffix}", csv_res["content"])
		reader = list(csv.DictReader(io.StringIO(csv_res["content"].lstrip("\ufeff"))))
		zero_csv = next(r for r in reader if r["section"] == "campaign_roi" and r["campaign"] == self.camp_zero.name)
		self.assertEqual(zero_csv["roas"], "N/A")
		self.assertEqual(zero_csv["roi_percent"], "N/A")

	def test_rbac_admin_manager_sales_user(self):
		# Sales Manager sees both s1 and s2, and can filter by owner
		frappe.set_user(self.mgr_user)
		mgr_all = get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31")
		self.assertTrue(mgr_all["can_filter_owner"])
		self.assertTrue(mgr_all["canonical_api_used"])
		mgr_paid = next(r for r in mgr_all["campaign_roi"]["rows"] if r["campaign"] == self.camp_paid.name)
		mgr_zero = next(r for r in mgr_all["campaign_roi"]["rows"] if r["campaign"] == self.camp_zero.name)
		self.assertEqual(mgr_paid["revenue"], 3000.0)
		self.assertEqual(mgr_zero["revenue"], 2000.0)

		# Sales Manager filtering by s1 sees only s1's revenue/orders
		mgr_s1 = get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31", owner=self.s1_user)
		self.assertFalse(mgr_s1["canonical_api_used"])
		self.assertEqual(mgr_s1["customer_journey"]["summary"]["total_orders"], 1)
		self.assertEqual(mgr_s1["customer_journey"]["summary"]["total_revenue"], 3000.0)
		mgr_s1_zero = next(r for r in mgr_s1["campaign_roi"]["rows"] if r["campaign"] == self.camp_zero.name)
		self.assertEqual(mgr_s1_zero["revenue"], 0.0)
		self.assertEqual(mgr_s1_zero["order_count"], 0)

		# Sales Manager can export CSV (has export perm on DoubleT Campaign)
		mgr_csv = export_report("marketing-roi", {"start_date": "2026-12-01", "end_date": "2026-12-31", "owner": self.s1_user})
		self.assertTrue(mgr_csv["content"].startswith("\ufeff"))
		self.assertIn(self.s1_user, mgr_csv["content"])

		# Sales User sees ONLY own records, never s2's records
		frappe.set_user(self.s1_user)
		s1_res = get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31")
		self.assertFalse(s1_res["can_filter_owner"])
		self.assertFalse(s1_res["canonical_api_used"])
		self.assertEqual(s1_res["customer_journey"]["summary"]["total_orders"], 1)
		self.assertEqual(s1_res["customer_journey"]["summary"]["total_revenue"], 3000.0)
		s1_zero = next(r for r in s1_res["campaign_roi"]["rows"] if r["campaign"] == self.camp_zero.name)
		self.assertEqual(s1_zero["revenue"], 0.0)
		self.assertEqual(s1_zero["lead_count"], 0)
		self.assertEqual(s1_zero["deal_count"], 0)
		self.assertEqual(s1_zero["order_count"], 0)

		# Sales User cannot filter by another owner -> 403
		with self.assertRaises(frappe.PermissionError):
			get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31", owner=self.s2_user)

		# Sales User has no export perm on campaign/lead/deal/order -> 403
		with self.assertRaises(frappe.PermissionError):
			export_report("marketing-roi", {"start_date": "2026-12-01", "end_date": "2026-12-31"})

	def test_invalid_group_by_and_source_filter(self):
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			get_marketing_roi_journey(start_date="2026-12-01", end_date="2026-12-31", group_by="bad_mode")
		filtered = get_marketing_roi_journey(
			start_date="2026-12-01",
			end_date="2026-12-31",
			source=self.source_fb,
		)
		fb_row = next(r for r in filtered["campaign_roi"]["rows"] if r["campaign"] == self.camp_paid.name)
		zalo_row = next(r for r in filtered["campaign_roi"]["rows"] if r["campaign"] == self.camp_zero.name)
		self.assertEqual(fb_row["revenue"], 3000.0)
		self.assertEqual(zalo_row["revenue"], 0.0)
