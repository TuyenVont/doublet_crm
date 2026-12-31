from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from doublet_crm.api.campaigns import get_campaign_stats, save_campaign
from doublet_crm.api.marketing import (
	get_campaign_roi_report,
	get_customer_journey_report,
	get_utm_attribution_report,
	get_utm_suggestions,
)
from doublet_crm.marketing_attribution import (
	apply_and_validate_utm,
	backfill_all_marketing_attribution,
	infer_utm_defaults,
	is_ui_request,
	normalize_utm_value,
)


class TestMarketingAttribution(FrappeTestCase):
	def setUp(self):
		self.suffix = frappe.generate_hash(length=6)
		frappe.set_user("Administrator")
		self.stage_open = self._ensure_stage(f"GVHD Open {self.suffix}", "OPEN")
		self.stage_won = self._ensure_stage(f"GVHD Won {self.suffix}", "WON")
		self.cat_a = self._ensure_category(f"GVHD CatA {self.suffix}")
		self.cat_b = self._ensure_category(f"GVHD CatB {self.suffix}")
		self.prod_a = self._ensure_product(f"GVHD-PA-{self.suffix}", self.cat_a, 1000)
		self.prod_b = self._ensure_product(f"GVHD-PB-{self.suffix}", self.cat_b, 1000)
		self.lead_source = self._ensure_source("Facebook Ads")

	def _ensure_stage(self, name, stage_type):
		if frappe.db.exists("DoubleT Deal Stage", name):
			return name
		doc = frappe.get_doc({
			"doctype": "DoubleT Deal Stage",
			"stage_name": name,
			"stage_type": stage_type,
			"sort_order": 10 if stage_type == "OPEN" else 90,
			"enabled": 1,
		}).insert(ignore_permissions=True)
		return doc.name

	def _ensure_category(self, name):
		if frappe.db.exists("DoubleT Product Category", name):
			return name
		doc = frappe.get_doc({
			"doctype": "DoubleT Product Category",
			"category_name": name,
		}).insert(ignore_permissions=True)
		return doc.name

	def _ensure_product(self, sku, category, price):
		if frappe.db.exists("DoubleT Product", sku):
			return sku
		doc = frappe.get_doc({
			"doctype": "DoubleT Product",
			"product_name": f"Product {sku}",
			"sku": sku,
			"product_kind": "Standard",
			"category": category,
			"price": price,
			"is_active": 1,
		}).insert(ignore_permissions=True)
		return doc.name

	def _ensure_source(self, name):
		if frappe.db.exists("DoubleT Lead Source", name):
			return name
		doc = frappe.get_doc({
			"doctype": "DoubleT Lead Source",
			"source_name": name,
		}).insert(ignore_permissions=True)
		return doc.name

	def test_normalize_and_infer_utm_defaults(self):
		self.assertEqual(normalize_utm_value("  FaceBook  "), "facebook")
		self.assertEqual(infer_utm_defaults("Facebook Ads"), ("facebook", "cpc"))
		self.assertEqual(infer_utm_defaults("Zalo OA"), ("zalo", "chat"))
		self.assertEqual(infer_utm_defaults("Email"), ("email", "email"))
		self.assertEqual(infer_utm_defaults("WooCommerce"), ("woocommerce", "ecommerce"))
		self.assertEqual(infer_utm_defaults("AI Chat n8n"), ("ai_chat", "chat"))
		self.assertEqual(infer_utm_defaults(""), ("direct", "direct"))

	def test_is_ui_request_enforces_rest_and_cmd_while_fallback_works(self):
		doc = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": "RestTest",
			"source": self.lead_source,
		})
		# Simulated REST POST /api/resource/DoubleT Lead with in_test temporarily disabled
		fake_req = SimpleNamespace(
			path="/api/resource/DoubleT Lead",
			method="POST",
			environ={"PATH_INFO": "/api/resource/DoubleT Lead"},
		)
		orig_in_test = frappe.flags.in_test
		orig_req = getattr(frappe.local, "request", None)
		orig_fd = getattr(frappe.local, "form_dict", {})
		try:
			frappe.flags.in_test = False
			frappe.local.request = fake_req
			frappe.local.form_dict = {}
			self.assertTrue(is_ui_request(doc))
			with self.assertRaises(frappe.ValidationError):
				apply_and_validate_utm(doc, previous=None)

			# Explicit cmd=frappe.client.insert also triggers enforcement
			frappe.local.request = SimpleNamespace(path="/api/method/frappe.client.insert", method="POST", environ={})
			frappe.local.form_dict = {"cmd": "frappe.client.insert"}
			self.assertTrue(is_ui_request(doc))
		finally:
			frappe.flags.in_test = orig_in_test
			frappe.local.request = orig_req
			frappe.local.form_dict = orig_fd

		# Fallback works automatically when not a UI request (webhook / automated / test)
		lead = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": "AutoLead",
			"source": self.lead_source,
		}).insert(ignore_permissions=True)
		self.assertEqual(lead.utm_source, "facebook")
		self.assertEqual(lead.utm_medium, "cpc")

	def test_campaign_actual_cost_roi_and_order_attribution_immutability(self):
		camp = save_campaign(
			campaign_name=f"Camp {self.suffix}",
			status="Active",
			budget=1000,
			actual_cost=500,
			start_date=nowdate(),
			end_date=nowdate(),
		)
		self.assertEqual(camp["actual_cost"], 500.0)
		self.assertEqual(camp["effective_cost"], 500.0)

		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Buyer {self.suffix}",
			"customer_segment": "Retail",
		}).insert(ignore_permissions=True)
		deal = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Deal {self.suffix}",
			"deal_type": "PERSONAL",
			"contact": contact.name,
			"stage": self.stage_open,
			"source": self.lead_source,
			"campaign": camp["name"],
			"utm_source": "FACEBOOK",
			"utm_medium": "CPC",
		}).insert(ignore_permissions=True)
		self.assertEqual(deal.utm_source, "facebook")
		self.assertEqual(deal.utm_medium, "cpc")

		# Order inherits immutable 4-field snapshot
		order = frappe.get_doc({
			"doctype": "DoubleT Order",
			"status": "Draft",
			"order_date": nowdate(),
			"customer_type": "PERSONAL",
			"contact": contact.name,
			"deal": deal.name,
			"items": [{"product": self.prod_a, "quantity": 2, "unit_price": 1000}],
		}).insert(ignore_permissions=True)
		self.assertEqual(order.source, self.lead_source)
		self.assertEqual(order.campaign, camp["name"])
		self.assertEqual(order.utm_source, "facebook")
		self.assertEqual(order.utm_medium, "cpc")

		# Modifying attribution after creation must fail
		order.utm_source = "google"
		with self.assertRaises(frappe.ValidationError):
			order.save(ignore_permissions=True)
		order.reload()

		# Confirm order -> Acquisition & feeds ROI/ROAS (revenue=2000, effective_cost=500 -> ROAS=4.0, ROI=300%)
		order.status = "Confirmed"
		order.save(ignore_permissions=True)
		order.reload()
		self.assertEqual(order.journey_stage, "Acquisition")
		contact.reload()
		self.assertEqual(contact.lifecycle_stage, "Acquisition")

		roi_report = get_campaign_roi_report(nowdate(), nowdate(), campaign=camp["name"])
		self.assertEqual(len(roi_report["rows"]), 1)
		row = roi_report["rows"][0]
		self.assertEqual(row["cost_source"], "actual_cost")
		self.assertEqual(row["effective_cost"], 500.0)
		self.assertEqual(row["revenue"], 2000.0)
		self.assertEqual(row["roas"], 4.0)
		self.assertEqual(row["roi_percent"], 300.0)

		stats = get_campaign_stats()
		matched = next(c for c in stats["campaigns"] if c["name"] == camp["name"])
		self.assertEqual(matched["roas"], 4.0)
		self.assertEqual(matched["roi_percent"], 300.0)

		# UTM attribution report
		utm_report = get_utm_attribution_report(nowdate(), nowdate(), campaign=camp["name"])
		self.assertEqual(utm_report["summary"]["total_orders"], 1)
		self.assertEqual(utm_report["summary"]["total_revenue"], 2000.0)

	def test_journey_stage_retention_and_development_branches(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Journey {self.suffix}",
			"customer_segment": "Retail",
		}).insert(ignore_permissions=True)

		def make_confirmed(items, order_date=None):
			o = frappe.get_doc({
				"doctype": "DoubleT Order",
				"status": "Draft",
				"order_date": order_date or nowdate(),
				"customer_type": "PERSONAL",
				"contact": contact.name,
				"items": items,
			}).insert(ignore_permissions=True)
			o.status = "Confirmed"
			o.save(ignore_permissions=True)
			o.reload()
			return o

		o1 = make_confirmed([{"product": self.prod_a, "quantity": 1, "unit_price": 1000}], "2026-12-01")
		self.assertEqual(o1.journey_stage, "Acquisition")

		# Same category, same value -> Retention
		o2 = make_confirmed([{"product": self.prod_a, "quantity": 1, "unit_price": 1000}], "2026-12-05")
		self.assertEqual(o2.journey_stage, "Retention")

		# >= +20% value -> Development (D1)
		o3 = make_confirmed([{"product": self.prod_a, "quantity": 1, "unit_price": 1500}], "2026-12-10")
		self.assertEqual(o3.journey_stage, "Development")

		# New category -> Development (D2)
		o4 = make_confirmed([{"product": self.prod_b, "quantity": 1, "unit_price": 1000}], "2026-12-15")
		self.assertEqual(o4.journey_stage, "Development")

		# Retail -> Wholesale upgrade -> Development (D3)
		contact.reload()
		contact.customer_segment = "Wholesale"
		contact.save(ignore_permissions=True)
		o5 = make_confirmed([{"product": self.prod_a, "quantity": 1, "unit_price": 1000}], "2026-12-20")
		self.assertEqual(o5.journey_stage, "Development")
		contact.reload()
		self.assertEqual(contact.lifecycle_stage, "Development")

		journey_report = get_customer_journey_report("2026-12-01", "2026-12-31")
		self.assertGreaterEqual(journey_report["summary"]["acquisition_orders"], 1)
		self.assertGreaterEqual(journey_report["summary"]["retention_orders"], 1)
		self.assertGreaterEqual(journey_report["summary"]["development_orders"], 3)

	def test_guest_forbidden_on_marketing_apis(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				get_utm_suggestions()
			with self.assertRaises(frappe.PermissionError):
				get_campaign_roi_report(nowdate(), nowdate())
			with self.assertRaises(frappe.PermissionError):
				get_utm_attribution_report(nowdate(), nowdate())
			with self.assertRaises(frappe.PermissionError):
				get_customer_journey_report(nowdate(), nowdate())
		finally:
			frappe.set_user("Administrator")

	def test_backfill_patch_idempotent(self):
		first_run = backfill_all_marketing_attribution()
		second_run = backfill_all_marketing_attribution()
		self.assertIsInstance(first_run, dict)
		self.assertEqual(sum(second_run.values()), 0, f"Second backfill mutated rows: {second_run}")
