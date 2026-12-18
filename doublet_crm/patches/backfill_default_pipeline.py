"""Idempotent migration patch to backfill Default Pipeline on Deal Stages and Deals (EXT-18)."""

import frappe

from doublet_crm.doublet_crm.doctype.doublet_pipeline.doublet_pipeline import (
	DEFAULT_PIPELINE_CODE,
	DEFAULT_PIPELINE_NAME,
)


def ensure_default_pipeline() -> str:
	default_name = frappe.db.get_value("DoubleT Pipeline", {"is_default": 1}, "name")
	if default_name:
		if not frappe.db.get_value("DoubleT Pipeline", default_name, "enabled"):
			frappe.db.set_value("DoubleT Pipeline", default_name, "enabled", 1, update_modified=False)
		return default_name

	by_code = frappe.db.get_value("DoubleT Pipeline", {"pipeline_code": DEFAULT_PIPELINE_CODE}, "name")
	if by_code:
		frappe.db.set_value(
			"DoubleT Pipeline",
			by_code,
			{"is_default": 1, "enabled": 1},
			update_modified=False,
		)
		return by_code

	doc = frappe.get_doc(
		{
			"doctype": "DoubleT Pipeline",
			"pipeline_name": DEFAULT_PIPELINE_NAME,
			"pipeline_code": DEFAULT_PIPELINE_CODE,
			"description": "Default CRM sales pipeline for existing and standard deals.",
			"is_default": 1,
			"enabled": 1,
			"sort_order": 1,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def execute():
	if not frappe.db.table_exists("DoubleT Pipeline"):
		return

	default_pipeline = ensure_default_pipeline()

	# 1. Backfill DoubleT Deal Stage.pipeline without altering existing Stage names.
	frappe.db.sql(
		"""
		UPDATE `tabDoubleT Deal Stage`
		SET pipeline = %s
		WHERE ifnull(pipeline, '') = ''
		""",
		(default_pipeline,),
	)

	# 2. Backfill DoubleT Deal.pipeline from its Stage's pipeline.
	frappe.db.sql(
		"""
		UPDATE `tabDoubleT Deal` d
		INNER JOIN `tabDoubleT Deal Stage` s ON s.name = d.stage
		SET d.pipeline = COALESCE(NULLIF(s.pipeline, ''), %s)
		WHERE ifnull(d.pipeline, '') = ''
		""",
		(default_pipeline,),
	)

	# 3. Fallback any remaining Deals without a valid Stage link.
	frappe.db.sql(
		"""
		UPDATE `tabDoubleT Deal`
		SET pipeline = %s
		WHERE ifnull(pipeline, '') = ''
		""",
		(default_pipeline,),
	)
