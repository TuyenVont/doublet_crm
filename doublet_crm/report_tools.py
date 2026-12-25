"""Safe CSV export and personal saved filters for live CRM reports."""

import base64
import csv
import io
import json
import math
import re

import frappe
from frappe import _
from frappe.model.utils.user_settings import get_user_settings, update_user_settings
from frappe.utils import cint, formatdate, now_datetime

from doublet_crm import reports
from doublet_crm.smart_insights import build_smart_insights


REPORTS = {
	"sales-performance": {
		"label": "Sales Performance", "sources": ("DoubleT Order", "DoubleT Deal"), "method": reports.get_sales_performance,
		"filters": {"start_date", "end_date", "salesperson", "compare_previous", "team", "region"},
	},
	"pipeline-analytics": {
		"label": "Pipeline Analytics", "sources": ("DoubleT Deal", "DoubleT Deal Stage", "Version"), "method": reports.get_pipeline_analytics,
		"filters": {"start_date", "end_date", "salesperson", "compare_previous", "pipeline", "team", "region"},
	},
	"customer-journey": {
		"label": "Customer Journey", "sources": ("DoubleT Lead", "DoubleT Deal", "DoubleT Quotation", "DoubleT Order"), "method": reports.get_customer_journey,
		"filters": {"start_date", "end_date", "salesperson", "source", "compare_previous"},
	},
	"quotation-order": {
		"label": "Quotation & Order", "sources": ("DoubleT Quotation", "DoubleT Order", "DoubleT Deal"), "method": reports.get_quotation_order,
		"filters": {"start_date", "end_date", "salesperson", "compare_previous"},
	},
	"activity-contact-center": {
		"label": "Activity & Contact Center", "sources": ("DoubleT Call Log", "DoubleT Task", "Communication", "DoubleT Conversation", "DoubleT Message", "DoubleT Lead", "DoubleT Deal", "DoubleT Contact", "DoubleT Company", "DoubleT Quotation", "DoubleT Order"), "method": reports.get_activity_contact_center,
		"filters": {"start_date", "end_date", "employee", "channel"},
	},
	"smart-insights": {
		"label": "Smart Insights", "sources": ("DoubleT Deal", "DoubleT Deal Stage", "DoubleT Quotation", "DoubleT Task", "DoubleT Call Log", "Communication", "DoubleT Lead", "DoubleT Contact", "DoubleT Company", "Version"), "method": build_smart_insights,
		"filters": {"as_of_date", "salesperson", "owner", "alert_type", "severity"},
	},
	"contact-center-frt-csat": {
		"label": "Contact Center FRT & CSAT", "sources": ("DoubleT Conversation", "DoubleT Message", "DoubleT Conversation CSAT", "Communication"), "method": reports.get_contact_center_frt_csat,
		"filters": {"start_date", "end_date", "channel", "owner"},
	},
	"period-comparison": {
		"label": "Period Comparison (MoM / QoQ)", "sources": ("DoubleT Order", "DoubleT Deal", "DoubleT Lead"), "method": reports.get_period_comparison,
		"filters": {"mode", "start_date", "end_date", "salesperson", "owner"},
	},
	"marketing-roi": {
		"label": "Marketing & ROI",
		"sources": ("DoubleT Campaign", "DoubleT Lead", "DoubleT Deal", "DoubleT Order"),
		"method": reports.get_marketing_roi_journey,
		"filters": {
			"start_date", "end_date", "from_date", "to_date",
			"owner", "salesperson", "campaign", "status",
			"source", "utm_source", "utm_medium", "group_by",
			"journey_stage", "customer_segment",
		},
	},
}
USER_SETTINGS_DOCTYPE = "DoubleT CRM Reports"
MAX_SAVED_FILTERS = 25
LINKED_FIELDS = {
	("DoubleT Deal", "stage"): "DoubleT Deal Stage",
	("DoubleT Quotation", "deal"): "DoubleT Deal",
	("DoubleT Order", "deal"): "DoubleT Deal",
	("DoubleT Order", "quotation"): "DoubleT Quotation",
	("DoubleT Message", "conversation"): "DoubleT Conversation",
	("DoubleT Conversation", "lead"): "DoubleT Lead",
}
DYNAMIC_LINK_FIELDS = {
	"DoubleT Task": ("reference_doctype", "reference_docname"),
	"Communication": ("reference_doctype", "reference_name"),
}
DERIVED_FIELDS = {
	"DoubleT Deal": {
		"label": (("DoubleT Deal", "deal_title"),), "deal": (("DoubleT Deal", "name"),), "source_doctype": (), "source_id": (("DoubleT Deal", "name"),),
		"source_label": (("DoubleT Deal", "deal_title"),), "owner": (("DoubleT Deal", "deal_owner"),),
		"event_date": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on")),
		"close_duration_days": (("DoubleT Deal", "creation"), ("DoubleT Deal", "won_on")),
		"stage_label": (("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_name")),
		"won": (("DoubleT Deal", "won_on"),),
		"type": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on")),
		"severity": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date")),
		"reason": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date")),
		"next_step": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date")),
		"relevant_date": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date")),
		"days": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date")),
		"score": (), "category": (), "definition": (),
		"weighted_value": (("DoubleT Deal", "amount"), ("DoubleT Deal", "base_amount")), "probability_source": (),
		"stage_entry_date": (("DoubleT Deal", "stage"),), "stage_entry_actor": (("DoubleT Deal", "stage"),),
		"days_in_stage": (("DoubleT Deal", "stage"),), "evidence_source": (("DoubleT Deal", "stage"),),
		"history_status": (("DoubleT Deal", "stage"),), "unknown_reason": (("DoubleT Deal", "stage"),),
	},
	"DoubleT Quotation": {
		"source_doctype": (), "source_id": (("DoubleT Quotation", "name"),), "source_label": (("DoubleT Quotation", "name"),),
		"type": (("DoubleT Quotation", "status"), ("DoubleT Quotation", "valid_until")),
		"severity": (("DoubleT Quotation", "valid_until"),), "reason": (("DoubleT Quotation", "valid_until"),),
		"next_step": (("DoubleT Quotation", "valid_until"),),
		"relevant_date": (("DoubleT Quotation", "valid_until"),), "days": (("DoubleT Quotation", "valid_until"),),
		"owner": (("DoubleT Quotation", "deal"), ("DoubleT Deal", "deal_owner")),
		"linked_deal": (("DoubleT Quotation", "deal"), ("DoubleT Deal", "name")),
		"deal_title": (("DoubleT Quotation", "deal"), ("DoubleT Deal", "deal_title")),
		"converted": (("DoubleT Quotation", "name"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"deal_restricted": (("DoubleT Quotation", "deal"), ("DoubleT Deal", "name")),
	},
	"DoubleT Task": {
		"source_doctype": (), "source_id": (("DoubleT Task", "name"),), "source_label": (("DoubleT Task", "title"),),
		"type": (("DoubleT Task", "status"), ("DoubleT Task", "due_date")), "severity": (("DoubleT Task", "due_date"),),
		"reason": (("DoubleT Task", "status"), ("DoubleT Task", "due_date")), "next_step": (("DoubleT Task", "status"), ("DoubleT Task", "due_date")),
		"relevant_date": (("DoubleT Task", "due_date"),),
		"days": (("DoubleT Task", "due_date"),), "owner": (("DoubleT Task", "assigned_to"),),
	},
	"DoubleT Order": {
		"deal_label": (("DoubleT Order", "deal"), ("DoubleT Deal", "deal_title")),
		"deal_title": (("DoubleT Order", "deal"), ("DoubleT Deal", "deal_title")),
		"is_booked": (("DoubleT Order", "status"),),
		"link_type": (("DoubleT Order", "deal"), ("DoubleT Order", "quotation"), ("DoubleT Deal", "name"), ("DoubleT Quotation", "name")),
		"deal_restricted": (("DoubleT Order", "deal"), ("DoubleT Deal", "name")),
	},
	"DoubleT Lead": {
		"lead_name": (("DoubleT Lead", "first_name"), ("DoubleT Lead", "last_name")),
		"owner": (("DoubleT Lead", "lead_owner"),), "label": (("DoubleT Lead", "lead_owner"),),
	},
}

HEALTH_SCORE_DEPENDENCIES = (
	("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "won_on"),
	("DoubleT Deal", "lost_on"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type"),
	("DoubleT Task", "status"), ("DoubleT Task", "due_date"), ("DoubleT Task", "reference_docname"),
	("DoubleT Quotation", "status"), ("DoubleT Quotation", "valid_until"), ("DoubleT Quotation", "deal"),
	("DoubleT Call Log", "start_time"), ("DoubleT Call Log", "reference_name"),
	("Communication", "creation"), ("Communication", "reference_name"),
)
ALERT_ROW_DEPENDENCIES = {
	"DoubleT Deal": (("DoubleT Deal", "modified"), ("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type")),
	"DoubleT Quotation": (("DoubleT Quotation", "status"), ("DoubleT Quotation", "valid_until")),
	"DoubleT Task": (("DoubleT Task", "status"), ("DoubleT Task", "due_date")),
}
STAGE_AGING_BASE_DEPENDENCIES = (("DoubleT Deal", "stage"),)
STAGE_AGING_EXPLICIT_DEPENDENCIES = (("DoubleT Deal", "stage_entered_on"),)
STAGE_AGING_VERSION_DEPENDENCIES = (
	("Version", "ref_doctype"), ("Version", "docname"), ("Version", "creation"), ("Version", "data"),
)

COMPARISON_FIELDS = {
	"sales-performance": {
		"booked_sales": (("DoubleT Order", "order_date"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"order_count": (("DoubleT Order", "order_date"), ("DoubleT Order", "status")),
		"average_order_value": (("DoubleT Order", "order_date"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"won_count": (("DoubleT Deal", "won_on"),), "lost_count": (("DoubleT Deal", "lost_on"),),
		"won_deal_value": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "amount")),
		"win_rate": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on")),
		"average_close_duration_days": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "creation")),
	},
	"pipeline-analytics": {
		"deal_count": (("DoubleT Deal", "creation"),), "total_deal_value": (("DoubleT Deal", "creation"), ("DoubleT Deal", "amount")),
		"open_pipeline_value": (("DoubleT Deal", "creation"), ("DoubleT Deal", "amount"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type")),
		"lost_reason_deal_count": (("DoubleT Deal", "lost_on"),),
		"overdue_open_count": (("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type")),
		"stale_open_count": (("DoubleT Deal", "modified"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type")),
	},
	"customer-journey": {
		"lead_count": (("DoubleT Lead", "creation"),),
		"deal_count": (("DoubleT Lead", "converted_deal"), ("DoubleT Deal", "source_lead")),
		"won_lead_count": (("DoubleT Lead", "converted_deal"), ("DoubleT Deal", "source_lead"), ("DoubleT Deal", "won_on")),
		"quotation_count": (("DoubleT Deal", "source_lead"), ("DoubleT Quotation", "deal")),
		"order_count": (("DoubleT Deal", "source_lead"), ("DoubleT Order", "deal"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"lead_value": (("DoubleT Deal", "source_lead"), ("DoubleT Deal", "amount")),
		"deal_value": (("DoubleT Deal", "source_lead"), ("DoubleT Deal", "amount")),
		"quotation_value": (("DoubleT Quotation", "deal"), ("DoubleT Quotation", "grand_total")),
		"order_value": (("DoubleT Order", "deal"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"lead_to_deal_rate": (("DoubleT Lead", "creation"), ("DoubleT Lead", "converted_deal"), ("DoubleT Deal", "source_lead")),
		"lead_to_won_rate": (("DoubleT Lead", "creation"), ("DoubleT Deal", "source_lead"), ("DoubleT Deal", "won_on")),
		"deal_to_order_rate": (("DoubleT Deal", "source_lead"), ("DoubleT Order", "deal"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
	},
	"quotation-order": {
		"quotation_count": (("DoubleT Quotation", "quotation_date"),),
		"quotation_value": (("DoubleT Quotation", "quotation_date"), ("DoubleT Quotation", "grand_total")),
		"accepted_count": (("DoubleT Quotation", "quotation_date"), ("DoubleT Quotation", "status")),
		"acceptance_rate": (("DoubleT Quotation", "quotation_date"), ("DoubleT Quotation", "status")),
		"order_count": (("DoubleT Order", "order_date"),),
		"booked_sales": (("DoubleT Order", "order_date"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"booked_order_count": (("DoubleT Order", "order_date"), ("DoubleT Order", "status")),
		"quotations_with_orders": (("DoubleT Quotation", "name"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"quotation_to_order_rate": (("DoubleT Quotation", "name"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"quotation_value_converted": (("DoubleT Quotation", "name"), ("DoubleT Quotation", "grand_total"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"accepted_quotation_count": (("DoubleT Quotation", "status"),),
		"accepted_quotations_with_orders": (("DoubleT Quotation", "name"), ("DoubleT Quotation", "status"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
		"accepted_to_booked_order_rate": (("DoubleT Quotation", "name"), ("DoubleT Quotation", "status"), ("DoubleT Order", "quotation"), ("DoubleT Order", "status")),
	},
	"period-comparison": {
		"won_deal_value": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "amount")),
		"booked_sales": (("DoubleT Order", "order_date"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"new_leads": (("DoubleT Lead", "creation"),),
		"won_deals": (("DoubleT Deal", "won_on"),),
		"lead_conversion_rate": (("DoubleT Lead", "creation"), ("DoubleT Lead", "converted_deal"), ("DoubleT Deal", "source_lead")),
		"win_rate": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on")),
		"average_order_value": (("DoubleT Order", "order_date"), ("DoubleT Order", "status"), ("DoubleT Order", "total")),
		"average_deal_value": (("DoubleT Deal", "won_on"), ("DoubleT Deal", "amount")),
	},
}


def _report(report):
	value = (report or "").strip()
	if value not in REPORTS:
		frappe.throw(_("Report is invalid."), frappe.ValidationError)
	return value, REPORTS[value]


def _filters(report, value):
	if isinstance(value, str):
		try:
			value = json.loads(value or "{}")
		except (TypeError, ValueError):
			frappe.throw(_("Filters must be valid JSON."), frappe.ValidationError)
	if not isinstance(value, dict):
		frappe.throw(_("Filters must be an object."), frappe.ValidationError)
	unknown = set(value) - REPORTS[report]["filters"]
	if unknown:
		frappe.throw(_("Unsupported report filter: {0}").format(", ".join(sorted(unknown))), frappe.ValidationError)
	clean = {}
	for key, item in value.items():
		if item in (None, "", False):
			continue
		if key == "compare_previous":
			clean[key] = cint(item)
		elif isinstance(item, (str, int, float)) and len(str(item)) <= 140:
			clean[key] = item
		else:
			frappe.throw(_("Filter value is invalid."), frappe.ValidationError)
	if report == "smart-insights" and "owner" in clean:
		clean.setdefault("salesperson", clean.pop("owner"))
	return clean


def _dict(value):
	return dict(value) if isinstance(value, dict) else {"value": value}


def _source_permissions(config):
	return {doctype: bool(frappe.has_permission(doctype, "read") and frappe.has_permission(doctype, "export")) for doctype in config["sources"]}


def _permitted_fields(doctype):
	from frappe.model import get_permitted_fields
	meta = frappe.get_meta(doctype)
	return set(get_permitted_fields(doctype, permission_type="read")) | {"name"}, {field.fieldname for field in meta.fields}


def _export_rows(report, data, allowed):
	rows = []
	field_cache = {}
	document_cache = {}

	def field_policy(doctype):
		return field_cache.setdefault(doctype, _permitted_fields(doctype))

	def authorized(dependencies):
		for doctype, fieldname in dependencies:
			if not allowed.get(doctype) or fieldname not in field_policy(doctype)[0]:
				return False
		return True

	def stage_aging_dependencies(value, include_actor=True):
		value = _dict(value)
		dependencies = list(STAGE_AGING_BASE_DEPENDENCIES)
		if value.get("evidence_source") == "deal_transition":
			dependencies.extend(STAGE_AGING_EXPLICIT_DEPENDENCIES)
			if include_actor and value.get("stage_entry_actor"):
				dependencies.append(("DoubleT Deal", "stage_entered_by"))
		elif value.get("evidence_source") == "version":
			dependencies.extend(STAGE_AGING_VERSION_DEPENDENCIES)
			if include_actor and value.get("stage_entry_actor"):
				dependencies.append(("Version", "owner"))
		return tuple(dict.fromkeys(dependencies))

	def document_allowed(doctype, name):
		if not name or not allowed.get(doctype):
			return False
		key = (doctype, str(name))
		if key not in document_cache:
			document_cache[key] = bool(frappe.has_permission(doctype, "read", doc=name))
		return document_cache[key]

	def dependencies_allow_links(doctype, value, dependencies):
		dependency_set = set(dependencies or ())
		for (source_doctype, link_field), target_doctype in LINKED_FIELDS.items():
			if source_doctype != doctype or not any(dependency_doctype == target_doctype for dependency_doctype, _fieldname in dependency_set):
				continue
			if not document_allowed(target_doctype, value.get(link_field)):
				return False
		return True

	def add(section, values, doctype=None, parent=None, parent_doctype=None, extra_dependencies=None):
		if doctype and not allowed.get(doctype):
			return
		policy = field_policy(doctype) if doctype else None
		for value in values or []:
			value = _dict(value)
			row = {"section": section}
			if parent and parent_doctype and authorized(((parent_doctype, "name"),)) and document_allowed(parent_doctype, parent):
				row["parent"] = parent
			dynamic_fields = DYNAMIC_LINK_FIELDS.get(doctype)
			dynamic_link_allowed = True
			if dynamic_fields:
				doctype_field, name_field = dynamic_fields
				target_doctype = value.get(doctype_field)
				dynamic_link_allowed = bool(target_doctype and authorized(((doctype, doctype_field), (doctype, name_field), (target_doctype, "name"))) and document_allowed(target_doctype, value.get(name_field)))
			for key, item in value.items():
				if isinstance(item, (dict, list, tuple)):
					continue
				if dynamic_fields and key in dynamic_fields and not dynamic_link_allowed:
					continue
				target = LINKED_FIELDS.get((doctype, key))
				if target and (not authorized(((doctype, key), (target, "name"))) or (item and not document_allowed(target, item))):
					continue
				if policy and key in policy[0]:
					row[key] = item
					continue
				if policy and key in policy[1]:
					continue
				dependencies = (extra_dependencies or {}).get(key, DERIVED_FIELDS.get(doctype, {}).get(key))
				if dependencies is None or not authorized(dependencies) or not dependencies_allow_links(doctype, value, dependencies):
					continue
				row[key] = item
			rows.append(row)

	def comparison():
		block = data.get("comparison") or {}
		metrics = block.get("metrics") or {}
		for key, value in metrics.items():
			dependencies = COMPARISON_FIELDS.get(report, {}).get(key)
			if dependencies is None or not authorized(dependencies):
				continue
			value = value if isinstance(value, dict) else {"value": value}
			rows.append({"section": "comparison", "metric": key, **{k: v for k, v in value.items() if not isinstance(v, (dict, list, tuple))}})

	if report == "sales-performance":
		add("orders", data.get("order_drilldown"), "DoubleT Order"); add("won_deals", data.get("won_deals"), "DoubleT Deal"); add("lost_deals", data.get("lost_deals"), "DoubleT Deal"); comparison()
	elif report == "pipeline-analytics":
		add("pipeline_deals", data.get("created_deals"), "DoubleT Deal"); add("overdue_deals", data.get("overdue_deals"), "DoubleT Deal"); add("stale_deals", data.get("stale_deals"), "DoubleT Deal")
		for group in data.get("lost_reasons") or []: add("lost_deals", group.get("deals"), "DoubleT Deal")
		forecast = data.get("forecast") or {}
		probability_fields = forecast.get("probability_fields") or {}
		probability_configuration_fields = forecast.get("probability_configuration_fields") or {}
		probability_dependencies = tuple(
			(doctype, fieldname)
			for key, doctype in (("deal", "DoubleT Deal"), ("stage", "DoubleT Deal Stage"))
			for fieldname in (probability_fields.get(key), probability_configuration_fields.get(key))
			if fieldname
		)
		probability_authorized = bool(probability_dependencies) and authorized(probability_dependencies)
		if forecast.get("available") and authorized((("DoubleT Deal", "amount"), ("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "stage"))):
			summary = {"section": "forecast_summary"}
			for key in (
				"open_deal_count", "total_unweighted_pipeline_value", "forecast_deal_count", "unweighted_forecast_value",
				"missing_close_date_count", "missing_close_date_value", "overdue_count", "overdue_value",
				"outside_period_count", "outside_period_value",
			):
				summary[key] = forecast.get(key)
			if probability_authorized:
				for key in ("weighted_forecast_value", "weighted_deal_count", "missing_probability_count", "missing_probability_value"):
					summary[key] = forecast.get(key)
			rows.append(summary)
		for month in forecast.get("months") or []:
			if authorized((("DoubleT Deal", "amount"), ("DoubleT Deal", "expected_close_date"), ("DoubleT Deal", "stage"))):
				month_row = {"section": "forecast_months", **{key: month.get(key) for key in ("month", "deal_count", "unweighted_value")}}
				if probability_authorized:
					month_row.update({key: month.get(key) for key in ("weighted_value", "weighted_deal_count", "missing_probability_count")})
				rows.append(month_row)
		for section, values in (
			("forecast_deals", forecast.get("deals")), ("forecast_missing_close_date", forecast.get("missing_close_date_deals")),
			("forecast_overdue", forecast.get("overdue_deals")), ("forecast_outside_period", forecast.get("outside_period_deals")),
		):
			for value in values or []:
				row = dict(value)
				key = "deal" if (row.get("probability_source") or "").startswith("DoubleT Deal.") else "stage"
				fieldname = probability_fields.get(key)
				probability_doctype = "DoubleT Deal" if key == "deal" else "DoubleT Deal Stage"
				probability_dependency = tuple(
					(probability_doctype, dependency_field)
					for dependency_field in (fieldname, probability_configuration_fields.get(key))
					if dependency_field
				)
				if not fieldname or not authorized(probability_dependency):
					for key in ("probability", "probability_source", "weighted_value"):
						row.pop(key, None)
				add(section, [row], "DoubleT Deal", extra_dependencies={
					"probability": probability_dependency,
					"probability_source": probability_dependency,
					"weighted_value": (("DoubleT Deal", "amount"),) + probability_dependency,
				})
		stage_aging = data.get("stage_aging") or {}
		stage_rows = stage_aging.get("rows") or []
		block_dependencies = tuple(dict.fromkeys(
			dependency
			for value in stage_rows
			for dependency in stage_aging_dependencies(value, include_actor=False)
		)) or STAGE_AGING_BASE_DEPENDENCIES
		if stage_aging.get("available") and authorized(block_dependencies):
			rows.append({"section": "stage_aging_summary", **{key: stage_aging.get(key) for key in ("average_days_in_stage", "known_count", "unknown_count")}})
			for bucket in stage_aging.get("buckets") or []:
				rows.append({"section": "stage_aging_buckets", **{key: bucket.get(key) for key in ("key", "label", "deal_count")}})
			if authorized(block_dependencies + (("DoubleT Deal Stage", "name"), ("DoubleT Deal Stage", "stage_name"))):
				for stage in stage_aging.get("by_stage") or []:
					if stage.get("stage") and not document_allowed("DoubleT Deal Stage", stage["stage"]):
						continue
					rows.append({"section": "stage_aging_by_stage", **{key: stage.get(key) for key in ("stage", "stage_label", "deal_count", "known_count", "unknown_count", "average_days_in_stage")}})
		for value in stage_rows:
			dependencies = stage_aging_dependencies(value)
			if not authorized(dependencies):
				continue
			add("stage_aging_deals", [value], "DoubleT Deal", extra_dependencies={
				key: dependencies
				for key in ("stage_entry_date", "stage_entry_actor", "days_in_stage", "evidence_source", "history_status", "unknown_reason")
			})
		comparison()
	elif report == "customer-journey":
		for journey in data.get("journey_rows") or []:
			lead = {key: journey.get(key) for key in ("name", "lead_name", "lead_owner", "source", "creation")}
			add("leads", [lead], "DoubleT Lead")
			parent = journey.get("name") or journey.get("lead")
			add("journey_deals", journey.get("deals"), "DoubleT Deal", parent, "DoubleT Lead"); add("journey_quotations", journey.get("quotations"), "DoubleT Quotation", parent, "DoubleT Lead"); add("journey_orders", journey.get("orders"), "DoubleT Order", parent, "DoubleT Lead")
		for owner in data.get("by_owner") or []:
			owner_row = {"owner": owner.get("owner"), "label": owner.get("label")}
			owner_dependencies = {}
			for key, dependencies in COMPARISON_FIELDS["customer-journey"].items():
				if key in owner and authorized(dependencies):
					owner_row[key] = owner[key]
					owner_dependencies[key] = dependencies
			add("journey_owners", [owner_row], "DoubleT Lead", extra_dependencies=owner_dependencies)
		comparison()
	elif report == "quotation-order":
		add("quotations", data.get("quotation_drilldown"), "DoubleT Quotation"); add("orders", data.get("order_drilldown"), "DoubleT Order")
		for conversion in (data.get("conversion") or {}).get("accepted_conversion_drilldown") or []:
			add("accepted_quotations", [conversion], "DoubleT Quotation")
			add("accepted_orders", conversion.get("orders"), "DoubleT Order", conversion.get("quotation") or conversion.get("name"), "DoubleT Quotation")
		comparison()
	elif report == "activity-contact-center":
		sources = data.get("sources") or {}
		if (sources.get("calls") or {}).get("selected"): add("calls", (sources.get("calls") or {}).get("rows"), "DoubleT Call Log")
		if (sources.get("tasks") or {}).get("selected"): add("tasks", (sources.get("tasks") or {}).get("rows"), "DoubleT Task")
		if (sources.get("email") or {}).get("selected"): add("email", (sources.get("email") or {}).get("rows"), "Communication")
		if (sources.get("zalo") or {}).get("selected"):
			add("zalo_conversations", (sources.get("zalo") or {}).get("conversations"), "DoubleT Conversation")
			add("zalo_messages", (sources.get("zalo") or {}).get("messages"), "DoubleT Message")
	elif report == "contact-center-frt-csat":
		summary = data.get("summary") or {}
		sla_counts = summary.get("sla_counts") or {}
		rows.append({
			"section": "summary",
			"total_conversations": summary.get("total_conversations"),
			"avg_frt_minutes": summary.get("avg_frt_minutes"),
			"median_frt_minutes": summary.get("median_frt_minutes"),
			"sla_compliance_rate": summary.get("sla_compliance_rate"),
			"sla_on_track": sla_counts.get("on_track"),
			"sla_warning": sla_counts.get("warning"),
			"sla_breached": sla_counts.get("breached"),
			"avg_csat": summary.get("avg_csat"),
			"csat_count": summary.get("csat_count"),
			"csat_response_rate": summary.get("csat_response_rate"),
		})
		for agent in data.get("agent_breakdown") or []:
			rows.append({
				"section": "agent_breakdown",
				"owner": agent.get("owner") or "",
				"agent_label": agent.get("label") or "",
				"conversation_count": agent.get("conversation_count"),
				"avg_frt_minutes": agent.get("avg_frt_minutes"),
				"sla_compliance_rate": agent.get("sla_compliance_rate"),
				"avg_csat": agent.get("avg_csat"),
				"csat_count": agent.get("csat_count"),
			})
		for item in data.get("rows") or []:
			rows.append({
				"section": "conversations",
				"channel": item.get("channel"),
				"conversation_id": item.get("conversation_id"),
				"owner": item.get("owner") or "",
				"owner_label": item.get("owner_label") or "",
				"frt_minutes": item.get("frt_minutes"),
				"sla_status": item.get("sla_status") or "",
				"csat_rating": item.get("csat_rating"),
				"created_at": item.get("created_at") or "",
			})
	elif report == "period-comparison":
		curr_period = data.get("current_period") or {}
		prev_period = data.get("previous_period") or {}
		for item in data.get("rows") or []:
			key = item.get("key")
			dependencies = COMPARISON_FIELDS["period-comparison"].get(key)
			if dependencies is None or not authorized(dependencies):
				continue
			rows.append({
				"section": "comparison",
				"mode": data.get("mode") or "",
				"metric": key,
				"label": item.get("label") or key,
				"current_start": curr_period.get("start_date") or "",
				"current_end": curr_period.get("end_date") or "",
				"previous_start": prev_period.get("start_date") or "",
				"previous_end": prev_period.get("end_date") or "",
				"current": item.get("current"),
				"previous": item.get("previous"),
				"delta": item.get("delta"),
				"pct_change": item.get("pct_change"),
				"trend_label": item.get("trend_label") or "",
			})
	elif report == "marketing-roi":
		roi_block = data.get("campaign_roi") or {}
		roi_summary = roi_block.get("summary") or {}
		if roi_summary:
			rows.append({
				"section": "campaign_roi_summary",
				"campaign_count": roi_summary.get("campaign_count"),
				"total_budget": roi_summary.get("total_budget"),
				"total_actual_cost": roi_summary.get("total_actual_cost"),
				"total_effective_cost": roi_summary.get("total_effective_cost"),
				"total_leads": roi_summary.get("total_leads"),
				"total_deals": roi_summary.get("total_deals"),
				"total_orders": roi_summary.get("total_orders"),
				"total_revenue": roi_summary.get("total_revenue"),
				"overall_roas": "N/A" if roi_summary.get("overall_roas") is None else roi_summary.get("overall_roas"),
				"overall_roi_percent": "N/A" if roi_summary.get("overall_roi_percent") is None else roi_summary.get("overall_roi_percent"),
				"overall_cpl": "N/A" if roi_summary.get("overall_cpl") is None else roi_summary.get("overall_cpl"),
				"overall_cac": "N/A" if roi_summary.get("overall_cac") is None else roi_summary.get("overall_cac"),
			})
		for item in roi_block.get("rows") or []:
			rows.append({
				"section": "campaign_roi",
				"campaign": item.get("campaign") or "",
				"campaign_name": item.get("campaign_name") or "",
				"campaign_code": item.get("campaign_code") or "",
				"status": item.get("status") or "",
				"cost_source": item.get("cost_source") or "",
				"budget": item.get("budget"),
				"actual_cost": item.get("actual_cost"),
				"effective_cost": item.get("effective_cost"),
				"lead_count": item.get("lead_count"),
				"deal_count": item.get("deal_count"),
				"won_deal_count": item.get("won_deal_count"),
				"order_count": item.get("order_count"),
				"revenue": item.get("revenue"),
				"roas": "N/A" if item.get("roas") is None else item.get("roas"),
				"roi_percent": "N/A" if item.get("roi_percent") is None else item.get("roi_percent"),
				"cpl": "N/A" if item.get("cpl") is None else item.get("cpl"),
				"cac": "N/A" if item.get("cac") is None else item.get("cac"),
			})
		for item in (data.get("utm_attribution") or {}).get("rows") or []:
			rows.append({
				"section": "utm_attribution",
				"key": item.get("key") or "",
				"utm_source": item.get("utm_source") or "",
				"utm_medium": item.get("utm_medium") or "",
				"lead_count": item.get("lead_count"),
				"deal_count": item.get("deal_count"),
				"order_count": item.get("order_count"),
				"revenue": item.get("revenue"),
				"revenue_share_percent": item.get("revenue_share_percent"),
				"lead_to_deal_rate": item.get("lead_to_deal_rate"),
				"deal_to_order_rate": item.get("deal_to_order_rate"),
				"avg_order_value": item.get("avg_order_value"),
			})
		journey_block = data.get("customer_journey") or {}
		for stage in journey_block.get("stages") or []:
			rows.append({
				"section": "customer_journey_stage",
				"journey_stage": stage.get("journey_stage") or "",
				"order_count": stage.get("order_count"),
				"unique_customers": stage.get("unique_customers"),
				"revenue": stage.get("revenue"),
				"order_share_percent": stage.get("order_share_percent"),
				"revenue_share_percent": stage.get("revenue_share_percent"),
				"avg_order_value": stage.get("avg_order_value"),
			})
		for seg in journey_block.get("by_segment") or []:
			rows.append({
				"section": "customer_journey_segment",
				"customer_segment": seg.get("customer_segment") or "",
				"order_count": seg.get("order_count"),
				"revenue": seg.get("revenue"),
				"acquisition_orders": seg.get("acquisition_orders"),
				"retention_orders": seg.get("retention_orders"),
				"development_orders": seg.get("development_orders"),
			})
	else:
		for alert in data.get("alerts") or []:
			doctype = alert.get("source_doctype")
			dependencies = stage_aging_dependencies(alert) if alert.get("type") == "prolonged_stage" else ALERT_ROW_DEPENDENCIES.get(doctype)
			if dependencies is not None and authorized(dependencies):
				extra_dependencies = None
				if alert.get("type") == "prolonged_stage":
					extra_dependencies = {key: dependencies for key in ("type", "severity", "reason", "next_step", "relevant_date", "days", "stage_entry_actor", "evidence_source")}
				add("alerts", [alert], doctype, extra_dependencies=extra_dependencies)
		for health in data.get("health") or []:
			eligibility = (("DoubleT Deal", "name"), ("DoubleT Deal", "won_on"), ("DoubleT Deal", "lost_on"), ("DoubleT Deal", "stage"), ("DoubleT Deal Stage", "stage_type"))
			if not authorized(eligibility):
				continue
			row = _dict(health).copy()
			if not authorized(HEALTH_SCORE_DEPENDENCIES):
				for key in ("score", "category", "definition"):
					row.pop(key, None)
			add("deal_health", [row], "DoubleT Deal")
	if not rows:
		rows.append({"section": "empty", "message": "No authorized records matched the applied filters."})
	return rows


def _safe_cell(value):
	if value is None:
		return ""
	text = str(value)
	if re.match(r"^[\t\r\n ]*[=+\-@]", text):
		return "'" + text
	return text


XLSX_MIME_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_cell_value(value):
	if value is None:
		return ""
	if isinstance(value, bool):
		return int(value)
	if isinstance(value, (int, float)):
		if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
			return ""
		return value
	return _safe_cell(value)


def _auto_fit_worksheet_columns(ws):
	for col in ws.columns:
		col_letter = col[0].column_letter
		max_len = 0
		for cell in col:
			val = cell.value
			text_len = len(str(val)) if val is not None else 0
			if text_len > max_len:
				max_len = text_len
		ws.column_dimensions[col_letter].width = max(12, min(48, max_len + 4))


def _format_ddmmyyyy(value):
	if not value:
		return "—"
	return formatdate(str(value)[:10], "dd/MM/yyyy")


def _build_period_comparison_xlsx(data, generated_at, actual_filters, allowed):
	from openpyxl import Workbook
	from openpyxl.styles import Alignment, Font, PatternFill

	wb = Workbook()
	ws = wb.active
	ws.title = "Period Comparison"

	bold_font = Font(bold=True)
	title_font = Font(bold=True, size=14)
	header_fill = PatternFill(fill_type="solid", start_color="F3F4F6", end_color="F3F4F6")

	curr_period = data.get("current_period") or {}
	prev_period = data.get("previous_period") or {}
	curr_range = f"{_format_ddmmyyyy(curr_period.get('start_date'))} - {_format_ddmmyyyy(curr_period.get('end_date'))}"
	prev_range = f"{_format_ddmmyyyy(prev_period.get('start_date'))} - {_format_ddmmyyyy(prev_period.get('end_date'))}"
	gen_disp = f"{_format_ddmmyyyy(generated_at)} {generated_at[11:16]}".strip()

	ws.append([_safe_cell(data.get("mode_label") or "Period Comparison (MoM / QoQ)")])
	ws["A1"].font = title_font
	ws.append(["Mode", _safe_cell(data.get("mode") or "")])
	ws.append(["Current Period", _safe_cell(curr_range)])
	ws.append(["Comparison Period", _safe_cell(prev_range)])
	ws.append(["Currency", _safe_cell(data.get("currency") or "")])
	ws.append(["Salesperson", _safe_cell(actual_filters.get("salesperson") or "All")])
	ws.append(["Generated At", _safe_cell(gen_disp)])
	ws.append([])

	headers = ["Metric", "Current Period", "Previous Period", "Delta", "% Change", "Trend"]
	ws.append(headers)
	header_row_idx = ws.max_row
	for col_idx in range(1, len(headers) + 1):
		cell = ws.cell(row=header_row_idx, column=col_idx)
		cell.font = bold_font
		cell.fill = header_fill
		if col_idx >= 2 and col_idx <= 5:
			cell.alignment = Alignment(horizontal="right")

	field_cache = {}
	def field_policy(doctype):
		return field_cache.setdefault(doctype, _permitted_fields(doctype))

	def authorized(dependencies):
		for doctype, fieldname in dependencies:
			if not allowed.get(doctype) or fieldname not in field_policy(doctype)[0]:
				return False
		return True

	row_count = 0
	for item in data.get("rows") or []:
		key = item.get("key")
		dependencies = COMPARISON_FIELDS["period-comparison"].get(key)
		if dependencies is None or not authorized(dependencies):
			continue
		pct = item.get("pct_change")
		pct_cell = "N/A" if pct is None else pct
		ws.append([
			_xlsx_cell_value(item.get("label") or key),
			_xlsx_cell_value(item.get("current")),
			_xlsx_cell_value(item.get("previous")),
			_xlsx_cell_value(item.get("delta")),
			_xlsx_cell_value(pct_cell),
			_xlsx_cell_value(item.get("trend_label") or ""),
		])
		row_count += 1

	if row_count == 0:
		ws.append(["No authorized records matched the applied filters."])

	_auto_fit_worksheet_columns(ws)
	out = io.BytesIO()
	wb.save(out)
	mode = (data.get("mode") or "mom").strip().lower()
	curr_start = curr_period.get("start_date") or generated_at[:10]
	curr_end = curr_period.get("end_date") or generated_at[:10]
	filename = f"period-comparison-{mode}-{curr_start}-to-{curr_end}.xlsx"
	return filename, out.getvalue(), row_count


def _build_generic_xlsx(report, config, data, rows, generated_at, actual_filters):
	from openpyxl import Workbook
	from openpyxl.styles import Font, PatternFill

	wb = Workbook()
	ws = wb.active
	ws.title = (config["label"] or report)[:31]
	bold_font = Font(bold=True)
	header_fill = PatternFill(fill_type="solid", start_color="F3F4F6", end_color="F3F4F6")

	ws.append([_safe_cell(config["label"])])
	ws["A1"].font = Font(bold=True, size=14)
	ws.append(["Generated At", _safe_cell(f"{_format_ddmmyyyy(generated_at)} {generated_at[11:16]}".strip())])
	ws.append(["Currency", _safe_cell(data.get("currency") or "")])
	ws.append([])

	headers = ["section"]
	for row in rows:
		for key in row:
			if key not in headers:
				headers.append(key)

	ws.append(headers)
	header_row_idx = ws.max_row
	for col_idx in range(1, len(headers) + 1):
		cell = ws.cell(row=header_row_idx, column=col_idx)
		cell.font = bold_font
		cell.fill = header_fill

	for row in rows:
		ws.append([_xlsx_cell_value(row.get(key)) for key in headers])

	_auto_fit_worksheet_columns(ws)
	out = io.BytesIO()
	wb.save(out)
	filename = f"{report}-{generated_at[:10]}.xlsx"
	return filename, out.getvalue(), len(rows)


def export_report_xlsx_payload(report, filters=None):
	"""Build an authorized Excel (.xlsx) workbook for an allowlisted report."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	report, config = _report(report)
	allowed = _source_permissions(config)
	if not any(allowed.values()):
		frappe.throw(_("You do not have export permission for any report source."), frappe.PermissionError)
	applied = _filters(report, filters or {})
	data = config["method"](**applied, limit=None) if report == "smart-insights" else config["method"](**applied)
	generated_at = str(now_datetime())
	actual_filters = dict(data.get("filters") or {})
	for key in ("start_date", "end_date", "as_of_date"):
		if data.get(key) is not None:
			actual_filters[key] = data[key]

	if report == "period-comparison":
		filename, xlsx_bytes, row_count = _build_period_comparison_xlsx(data, generated_at, actual_filters, allowed)
	else:
		rows = _export_rows(report, data, allowed)
		filename, xlsx_bytes, row_count = _build_generic_xlsx(report, config, data, rows, generated_at, actual_filters)
	return filename, xlsx_bytes, row_count, actual_filters


@frappe.whitelist(methods=["GET", "POST"])
def export_report_xlsx(report: str, filters: str | dict | None = None, download: int | str = 0):
	"""Export an allowlisted report as an authorized Excel (.xlsx) file."""
	filename, xlsx_bytes, row_count, actual_filters = export_report_xlsx_payload(report, filters)
	if cint(download):
		frappe.local.response.filename = filename
		frappe.local.response.filecontent = xlsx_bytes
		frappe.local.response.type = "binary"
		return
	return {
		"filename": filename,
		"mime_type": XLSX_MIME_TYPE,
		"content_base64": base64.b64encode(xlsx_bytes).decode("ascii"),
		"row_count": row_count,
		"filters": actual_filters,
	}


@frappe.whitelist()
def export_report(report, filters=None):
	"""Re-run an allowlisted report and return an Excel-compatible authorized CSV."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	report, config = _report(report)
	allowed = _source_permissions(config)
	if not any(allowed.values()):
		frappe.throw(_("You do not have export permission for any report source."), frappe.PermissionError)
	applied = _filters(report, filters or {})
	data = config["method"](**applied, limit=None) if report == "smart-insights" else config["method"](**applied)
	rows = _export_rows(report, data, allowed)
	generated_at = str(now_datetime())
	actual_filters = dict(data.get("filters") or {})
	for key in ("start_date", "end_date", "as_of_date"):
		if data.get(key) is not None: actual_filters[key] = data[key]
	metadata = {
		"report": config["label"], "generated_at": generated_at,
		"currency": data.get("currency") or "",
		"period_start": actual_filters.get("start_date") or actual_filters.get("as_of_date") or "",
		"period_end": actual_filters.get("end_date") or actual_filters.get("as_of_date") or "",
		"applied_filters": json.dumps(actual_filters, ensure_ascii=False, sort_keys=True),
	}
	for row in rows:
		row.update({key: row.get(key, value) for key, value in metadata.items()})
	headers = list(metadata) + ["section"]
	for row in rows:
		for key in row:
			if key not in headers:
				headers.append(key)
	stream = io.StringIO(newline="")
	writer = csv.DictWriter(stream, fieldnames=headers, extrasaction="ignore")
	writer.writeheader()
	writer.writerows({key: _safe_cell(value) for key, value in row.items()} for row in rows)
	return {
		"filename": f"{report}-{generated_at[:10]}.csv",
		"mime_type": "text/csv;charset=utf-8",
		"content": "\ufeff" + stream.getvalue(),
		"row_count": len(rows), "filters": actual_filters,
	}


def _saved_settings():
	try:
		settings = json.loads(get_user_settings(USER_SETTINGS_DOCTYPE) or "{}")
	except (TypeError, ValueError):
		settings = {}
	return settings, settings.get("doublet_crm_saved_report_filters") or {}


@frappe.whitelist()
def get_saved_filters(report):
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	report, _config = _report(report)
	_settings, saved = _saved_settings()
	return saved.get(report) or []


@frappe.whitelist()
def save_filter(report, name, filters):
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	report, _config = _report(report)
	name = " ".join((name or "").strip().split())
	if not name or len(name) > 80:
		frappe.throw(_("Filter name is required and cannot exceed 80 characters."), frappe.ValidationError)
	clean = _filters(report, filters)
	settings, saved = _saved_settings()
	items = [item for item in saved.get(report, []) if item.get("name") != name]
	if len(items) >= MAX_SAVED_FILTERS:
		frappe.throw(_("You can save up to {0} filters per report.").format(MAX_SAVED_FILTERS), frappe.ValidationError)
	items.append({"name": name, "filters": clean})
	saved[report] = sorted(items, key=lambda item: item["name"].lower())
	settings["doublet_crm_saved_report_filters"] = saved
	update_user_settings(USER_SETTINGS_DOCTYPE, {"doublet_crm_saved_report_filters": saved})
	return saved[report]


@frappe.whitelist()
def delete_filter(report, name):
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	report, _config = _report(report)
	settings, saved = _saved_settings()
	saved[report] = [item for item in saved.get(report, []) if item.get("name") != (name or "").strip()]
	settings["doublet_crm_saved_report_filters"] = saved
	update_user_settings(USER_SETTINGS_DOCTYPE, {"doublet_crm_saved_report_filters": saved})
	return saved[report]
