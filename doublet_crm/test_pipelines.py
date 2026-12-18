"""Focused tests for Multi-Pipeline (EXT-18, Batch B08)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.bulk_actions import execute_bulk_action, get_bulk_action_options
from doublet_crm.api.pipelines import (
	change_deal_pipeline,
	delete_pipeline,
	list_pipelines,
	save_pipeline,
	save_pipeline_stage,
)
from doublet_crm.api.recurring_deals import create_renewal_deal_for_source
from doublet_crm.api.saved_views import sanitize_filters
from doublet_crm.patches.backfill_default_pipeline import ensure_default_pipeline
from doublet_crm.patches.backfill_default_pipeline import execute as run_backfill_patch
from doublet_crm.reports import get_pipeline_analytics


class TestMultiPipeline(FrappeTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.default_pipeline = ensure_default_pipeline()
		run_backfill_patch()

	def _ensure_user(self, email, role):
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": email.split("@")[0],
					"enabled": 1,
					"user_type": "System User",
					"roles": [{"role": role}],
				}
			)
			user.insert(ignore_permissions=True)
		return email

	def _make_contact(self, suffix):
		doc = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"PipelineContact{suffix}",
				"email": f"pipeline_contact_{suffix}@example.com",
			}
		)
		doc.insert(ignore_permissions=True)
		return doc.name

	def test_backfill_default_pipeline_idempotent(self):
		run_backfill_patch()
		run_backfill_patch()
		defaults = frappe.get_all("DoubleT Pipeline", filters={"is_default": 1}, pluck="name")
		self.assertEqual(len(defaults), 1)
		self.assertEqual(defaults[0], self.default_pipeline)

		stages = frappe.get_all("DoubleT Deal Stage", fields=["name", "pipeline"])
		self.assertTrue(len(stages) > 0)
		for st in stages:
			self.assertTrue(st.pipeline)

	def test_pipeline_and_stage_validation_and_duplicate_stage_names(self):
		p2 = save_pipeline(
			pipeline_name="Quy trình Doanh nghiệp ĐB",
			description="Enterprise B2B",
			is_default=0,
			enabled=1,
			create_default_stages=1,
		)
		self.assertTrue(p2["pipeline_code"].startswith("quy_trinh_doanh_nghiep_db"))

		# Same display stage_name in two different pipelines is allowed
		p3 = save_pipeline(
			pipeline_name="Partner Channel Pipeline",
			is_default=0,
			enabled=1,
			create_default_stages=1,
		)
		p2_info = next(p for p in list_pipelines()["pipelines"] if p["name"] == p2["name"])
		p3_info = next(p for p in list_pipelines()["pipelines"] if p["name"] == p3["name"])
		self.assertIn("Qualification", [s["stage_name"] for s in p2_info["stages"]])
		self.assertIn("Qualification", [s["stage_name"] for s in p3_info["stages"]])
		self.assertIn("Won", [s["stage_name"] for s in p2_info["stages"]])
		self.assertIn("Lost", [s["stage_name"] for s in p2_info["stages"]])

		# Duplicate stage_name within the SAME pipeline must fail
		with self.assertRaises(frappe.ValidationError):
			save_pipeline_stage(pipeline=p2["name"], stage_name="Qualification", stage_type="OPEN")

		# Cannot delete Default Pipeline
		with self.assertRaises(frappe.ValidationError):
			delete_pipeline(self.default_pipeline)

	def test_cross_pipeline_stage_guard_and_controlled_switch(self):
		contact = self._make_contact("guard")
		p2 = save_pipeline(pipeline_name="Enterprise Guard Pipeline", create_default_stages=1)
		p2_data = next(p for p in list_pipelines()["pipelines"] if p["name"] == p2["name"])
		p2_open = next(s["name"] for s in p2_data["stages"] if s["stage_type"] == "OPEN")
		p2_lost = next(s["name"] for s in p2_data["stages"] if s["stage_type"] == "LOST")

		def_data = next(p for p in list_pipelines()["pipelines"] if p["name"] == self.default_pipeline)
		def_open = next(s["name"] for s in def_data["stages"] if s["stage_type"] == "OPEN")

		deal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": "Guard Test Deal",
				"deal_type": "PERSONAL",
				"contact": contact,
				"pipeline": self.default_pipeline,
				"stage": def_open,
				"amount": 1000,
			}
		).insert()

		# Direct cross-pipeline stage move must be rejected
		deal.stage = p2_open
		with self.assertRaises(frappe.ValidationError):
			deal.save()
		deal.reload()
		self.assertEqual(deal.pipeline, self.default_pipeline)
		self.assertEqual(deal.stage, def_open)

		# Controlled switch to LOST without lost_reason must fail
		with self.assertRaises(frappe.ValidationError):
			change_deal_pipeline(deal.name, p2["name"], p2_lost)

		# Controlled switch with lost_reason succeeds atomically
		res = change_deal_pipeline(deal.name, p2["name"], p2_lost, lost_reason="Budget frozen")
		self.assertEqual(res["pipeline"], p2["name"])
		self.assertEqual(res["stage"], p2_lost)
		deal.reload()
		self.assertEqual(deal.pipeline, p2["name"])
		self.assertEqual(deal.lost_reason, "Budget frozen")

		# Deleting p2 while Deal references it must fail
		with self.assertRaises(frappe.ValidationError):
			delete_pipeline(p2["name"])

	def test_cross_module_compatibility(self):
		contact = self._make_contact("compat")
		p2 = save_pipeline(pipeline_name="Renewal Compat Pipeline", create_default_stages=1)
		p2_data = next(p for p in list_pipelines()["pipelines"] if p["name"] == p2["name"])
		p2_open = next(s["name"] for s in p2_data["stages"] if s["stage_type"] == "OPEN")
		p2_won = next(s["name"] for s in p2_data["stages"] if s["stage_type"] == "WON")

		def_data = next(p for p in list_pipelines()["pipelines"] if p["name"] == self.default_pipeline)
		def_open = next(s["name"] for s in def_data["stages"] if s["stage_type"] == "OPEN")

		# 1. EXT-30 Renewal inherits pipeline & selects OPEN stage in same pipeline
		src_deal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": "Recurring P2 Deal",
				"deal_type": "PERSONAL",
				"contact": contact,
				"pipeline": p2["name"],
				"stage": p2_won,
				"amount": 500,
				"is_recurring": 1,
				"renewal_interval": "Monthly",
				"renewal_status": "Active",
				"next_renewal_date": frappe.utils.nowdate(),
			}
		).insert()
		ren = create_renewal_deal_for_source(src_deal.name, trigger_mode="Manual")
		self.assertEqual(ren["status"], "Created")
		ren_doc = frappe.get_doc("DoubleT Deal", ren["renewal_deal"])
		self.assertEqual(ren_doc.pipeline, p2["name"])
		self.assertEqual(frappe.db.get_value("DoubleT Deal Stage", ren_doc.stage, "pipeline"), p2["name"])

		# 2. B15 Bulk Actions rejects cross-pipeline Deal in errors[] while succeeding same-pipeline Deal
		bulk_opts = get_bulk_action_options("DoubleT Deal", pipeline=p2["name"])
		self.assertTrue(all(s["pipeline"] == p2["name"] for s in bulk_opts["statuses"]))

		def_deal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": "Default Pipeline Deal",
				"deal_type": "PERSONAL",
				"contact": contact,
				"pipeline": self.default_pipeline,
				"stage": def_open,
				"amount": 200,
			}
		).insert()
		bulk_res = execute_bulk_action(
			"DoubleT Deal",
			"update_status",
			[ren_doc.name, def_deal.name],
			value=p2_open,
		)
		self.assertIn(ren_doc.name, bulk_res["succeeded_names"])
		self.assertEqual(bulk_res["failed"], 1)
		self.assertEqual(bulk_res["errors"][0]["name"], def_deal.name)

		# 3. EXT-25 Saved Views allows pipeline filter
		cleaned = sanitize_filters("DoubleT Deal", {"pipeline": p2["name"], "stage": p2_open})
		self.assertEqual(cleaned.get("pipeline"), p2["name"])

		# 4. Reports filter by pipeline
		today = frappe.utils.nowdate()
		rep = get_pipeline_analytics(today, today, pipeline=p2["name"])
		self.assertEqual(rep["filters"]["pipeline"], p2["name"])
		self.assertTrue(any(p["value"] == p2["name"] for p in rep["pipelines"]))

	def test_rbac_four_roles_and_guest_403(self):
		mgr = self._ensure_user("pipeline_mgr@example.com", "Sales Manager")
		sales_a = self._ensure_user("pipeline_sales_a@example.com", "Sales User")
		sales_b = self._ensure_user("pipeline_sales_b@example.com", "Sales User")

		# Guest -> 403
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_pipelines()
		with self.assertRaises(frappe.PermissionError):
			save_pipeline(pipeline_name="Guest Pipeline")

		# Sales User -> read OK, write 403
		frappe.set_user(sales_a)
		res = list_pipelines()
		self.assertFalse(res["can_manage"])
		with self.assertRaises(frappe.PermissionError):
			save_pipeline(pipeline_name="Sales User Pipeline")
		with self.assertRaises(frappe.PermissionError):
			save_pipeline_stage(pipeline=self.default_pipeline, stage_name="Illegal Stage")

		# Sales Manager -> can manage
		frappe.set_user(mgr)
		mgr_res = list_pipelines()
		self.assertTrue(mgr_res["can_manage"])
		created = save_pipeline(pipeline_name="Manager Pipeline", create_default_stages=1)
		self.assertTrue(created["name"])

		# Sales User B -> cannot manage
		frappe.set_user(sales_b)
		with self.assertRaises(frappe.PermissionError):
			delete_pipeline(created["name"])
