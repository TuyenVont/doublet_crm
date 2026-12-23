"""Permission-scoped Marketing Attribution & Customer Journey APIs (GVHD-2312).

Standalone module separate from doublet_crm/reports.py per team boundary.
"""

from __future__ import annotations

from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import cstr, flt, getdate

from doublet_crm.api.team_scope import resolve_team_region_filter_owners
from doublet_crm.currency import get_base_currency, get_currency_precision
from doublet_crm.marketing_attribution import (
	BOOKED_ORDER_STATUSES,
	UTM_MEDIUM_SUGGESTIONS,
	UTM_SOURCE_SUGGESTIONS,
	VALID_JOURNEY_STAGES,
	get_source_defaults_map,
	normalize_utm_value,
)
from doublet_crm.permissions import CRM_MANAGER_ROLES, get_team_scope, is_team_scope_enabled

MAX_REPORT_RANGE_DAYS = 366
RECENT_ORDER_LIMIT = 20

CAMPAIGN = "DoubleT Campaign"
LEAD = "DoubleT Lead"
DEAL = "DoubleT Deal"
DEAL_STAGE = "DoubleT Deal Stage"
ORDER = "DoubleT Order"
CONTACT = "DoubleT Contact"
COMPANY = "DoubleT Company"


def _require_authenticated():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _validated_range(start_date, end_date):
	if not start_date or not end_date:
		frappe.throw(_("Start Date and End Date are required."), frappe.ValidationError)
	try:
		start, end = getdate(start_date), getdate(end_date)
	except (TypeError, ValueError):
		frappe.throw(_("Start Date and End Date must be valid dates."), frappe.ValidationError)
	if start > end:
		frappe.throw(_("Start Date cannot be after End Date."), frappe.ValidationError)
	if (end - start).days > MAX_REPORT_RANGE_DAYS:
		frappe.throw(
			_("Date range cannot exceed {0} days.").format(MAX_REPORT_RANGE_DAYS),
			frappe.ValidationError,
		)
	return start, end


def _team_filter_capability():
	user = frappe.session.user
	is_global = user == "Administrator" or bool(set(frappe.get_roles(user)) & CRM_MANAGER_ROLES)
	is_team_mgr = is_team_scope_enabled() and bool(get_team_scope(user).get("is_team_manager"))
	supported = bool(is_global or is_team_mgr)
	return {
		"supported": supported,
		"reason": "" if supported else _("Team/Region filtering is available for managers only."),
	}


def _resolve_team_owners(team=None, region=None):
	team_val = cstr(team).strip() or None
	region_val = cstr(region).strip() or None
	if not team_val and not region_val:
		return None
	owners = resolve_team_region_filter_owners(team=team_val, region=region_val)
	return set(owners) if owners is not None else None


def _base_amount(row, base_field, fallback_field):
	val = row.get(base_field)
	if val is None:
		val = row.get(fallback_field) or 0
	return flt(val, get_currency_precision(get_base_currency()))


def _safe_div(numerator, denominator, precision=2):
	if not denominator or flt(denominator) <= 0:
		return None
	return round(flt(numerator) / flt(denominator), precision)


def _safe_pct(numerator, denominator, precision=2):
	if not denominator or flt(denominator) <= 0:
		return None
	return round((flt(numerator) / flt(denominator)) * 100.0, precision)


def _filter_orders_by_team(orders, team_owners):
	if team_owners is None:
		return orders
	deal_names = sorted({o.get("deal") for o in orders if o.get("deal")})
	deal_owners = {}
	if deal_names and frappe.has_permission(DEAL, "read"):
		for row in frappe.get_list(
			DEAL,
			filters={"name": ["in", deal_names]},
			fields=["name", "deal_owner"],
			page_length=0,
		):
			deal_owners[row.name] = row.deal_owner
	return [
		o
		for o in orders
		if (o.get("deal") and deal_owners.get(o.get("deal")) in team_owners)
		or (not o.get("deal") and o.get("owner") in team_owners)
	]


@frappe.whitelist(methods=["GET"])
def get_utm_suggestions():
	"""Return standardized UTM suggestion lists and source default mappings for UI forms."""
	_require_authenticated()
	return {
		"utm_sources": list(UTM_SOURCE_SUGGESTIONS),
		"utm_mediums": list(UTM_MEDIUM_SUGGESTIONS),
		"source_defaults": get_source_defaults_map(),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_campaign_roi_report(
	start_date,
	end_date,
	campaign=None,
	status=None,
	utm_source=None,
	utm_medium=None,
	team=None,
	region=None,
):
	"""Return Campaign Cost, Revenue (from Confirmed/Completed Orders), ROI and ROAS."""
	_require_authenticated()
	frappe.has_permission(CAMPAIGN, "read", throw=True)
	start, end = _validated_range(start_date, end_date)
	team_owners = _resolve_team_owners(team=team, region=region)
	utm_src = normalize_utm_value(utm_source) or None
	utm_med = normalize_utm_value(utm_medium) or None
	campaign_filter = cstr(campaign).strip() or None
	status_filter = cstr(status).strip() or None

	camp_filters = {}
	if campaign_filter:
		camp_filters["name"] = campaign_filter
	if status_filter:
		camp_filters["status"] = status_filter

	campaigns = frappe.get_list(
		CAMPAIGN,
		filters=camp_filters,
		fields=[
			"name",
			"campaign_name",
			"campaign_code",
			"status",
			"start_date",
			"end_date",
			"budget",
			"base_budget",
			"actual_cost",
			"base_actual_cost",
		],
		order_by="modified desc, name desc",
		page_length=0,
	)

	camp_names = [c["name"] for c in campaigns]
	buckets = {
		name: {
			"lead_count": 0,
			"deal_count": 0,
			"won_deal_count": 0,
			"order_count": 0,
			"revenue": 0.0,
		}
		for name in camp_names
	}

	if camp_names:
		if frappe.has_permission(LEAD, "read"):
			lead_filters = {
				"campaign": ["in", camp_names],
				"creation": ["between", [f"{start} 00:00:00", f"{end} 23:59:59"]],
			}
			if utm_src:
				lead_filters["utm_source"] = utm_src
			if utm_med:
				lead_filters["utm_medium"] = utm_med
			if team_owners is not None:
				lead_filters["lead_owner"] = ["in", sorted(team_owners) or ["__none__"]]
			for row in frappe.get_list(LEAD, filters=lead_filters, fields=["campaign"], page_length=0):
				if row.campaign in buckets:
					buckets[row.campaign]["lead_count"] += 1

		if frappe.has_permission(DEAL, "read"):
			won_stages = set(
				frappe.db.get_all(DEAL_STAGE, filters={"stage_type": "WON"}, pluck="name")
			)
			deal_filters = {
				"campaign": ["in", camp_names],
				"creation": ["between", [f"{start} 00:00:00", f"{end} 23:59:59"]],
			}
			if utm_src:
				deal_filters["utm_source"] = utm_src
			if utm_med:
				deal_filters["utm_medium"] = utm_med
			if team_owners is not None:
				deal_filters["deal_owner"] = ["in", sorted(team_owners) or ["__none__"]]
			for row in frappe.get_list(
				DEAL, filters=deal_filters, fields=["campaign", "stage"], page_length=0
			):
				if row.campaign in buckets:
					buckets[row.campaign]["deal_count"] += 1
					if row.stage in won_stages:
						buckets[row.campaign]["won_deal_count"] += 1

		if frappe.has_permission(ORDER, "read"):
			order_filters = {
				"campaign": ["in", camp_names],
				"status": ["in", list(BOOKED_ORDER_STATUSES)],
				"order_date": ["between", [str(start), str(end)]],
			}
			if utm_src:
				order_filters["utm_source"] = utm_src
			if utm_med:
				order_filters["utm_medium"] = utm_med
			orders = frappe.get_list(
				ORDER,
				filters=order_filters,
				fields=["name", "campaign", "deal", "owner", "base_total", "total"],
				page_length=0,
			)
			orders = _filter_orders_by_team(orders, team_owners)
			for row in orders:
				if row.campaign in buckets:
					buckets[row.campaign]["order_count"] += 1
					buckets[row.campaign]["revenue"] += _base_amount(row, "base_total", "total")

	base_curr = get_base_currency()
	precision = get_currency_precision(base_curr)
	rows = []
	total_budget = total_actual = total_effective = total_revenue = 0.0
	total_leads = total_deals = total_orders = 0

	for c in campaigns:
		b = buckets[c["name"]]
		budget = _base_amount(c, "base_budget", "budget")
		actual = _base_amount(c, "base_actual_cost", "actual_cost")
		if actual > 0:
			effective = actual
			cost_source = "actual_cost"
		elif budget > 0:
			effective = budget
			cost_source = "budget"
		else:
			effective = 0.0
			cost_source = "none"

		revenue = flt(b["revenue"], precision)
		roas = _safe_div(revenue, effective)
		roi_percent = _safe_pct(revenue - effective, effective)
		cpl = _safe_div(effective, b["lead_count"]) if effective > 0 else None
		cac = _safe_div(effective, b["order_count"]) if effective > 0 else None

		total_budget += budget
		total_actual += actual
		total_effective += effective
		total_revenue += revenue
		total_leads += b["lead_count"]
		total_deals += b["deal_count"]
		total_orders += b["order_count"]

		rows.append({
			"campaign": c["name"],
			"campaign_name": c.get("campaign_name") or c["name"],
			"campaign_code": c.get("campaign_code") or "",
			"status": c.get("status") or "",
			"start_date": cstr(c.get("start_date") or ""),
			"end_date": cstr(c.get("end_date") or ""),
			"budget": budget,
			"actual_cost": actual,
			"effective_cost": effective,
			"cost_source": cost_source,
			"lead_count": b["lead_count"],
			"deal_count": b["deal_count"],
			"won_deal_count": b["won_deal_count"],
			"order_count": b["order_count"],
			"revenue": revenue,
			"roas": roas,
			"roi_percent": roi_percent,
			"cpl": cpl,
			"cac": cac,
		})

	return {
		"filters": {
			"start_date": str(start),
			"end_date": str(end),
			"campaign": campaign_filter,
			"status": status_filter,
			"utm_source": utm_src,
			"utm_medium": utm_med,
			"team": cstr(team).strip() or None,
			"region": cstr(region).strip() or None,
		},
		"currency": base_curr,
		"team_filter": _team_filter_capability(),
		"summary": {
			"campaign_count": len(rows),
			"total_budget": flt(total_budget, precision),
			"total_actual_cost": flt(total_actual, precision),
			"total_effective_cost": flt(total_effective, precision),
			"total_leads": total_leads,
			"total_deals": total_deals,
			"total_orders": total_orders,
			"total_revenue": flt(total_revenue, precision),
			"overall_roas": _safe_div(total_revenue, total_effective),
			"overall_roi_percent": _safe_pct(total_revenue - total_effective, total_effective),
			"overall_cpl": _safe_div(total_effective, total_leads) if total_effective > 0 else None,
			"overall_cac": _safe_div(total_effective, total_orders) if total_effective > 0 else None,
		},
		"rows": rows,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_utm_attribution_report(
	start_date,
	end_date,
	group_by="source_medium",
	campaign=None,
	team=None,
	region=None,
):
	"""Return funnel attribution metrics grouped by UTM source/medium or Lead Source."""
	_require_authenticated()
	start, end = _validated_range(start_date, end_date)
	team_owners = _resolve_team_owners(team=team, region=region)
	campaign_filter = cstr(campaign).strip() or None
	mode = cstr(group_by).strip() or "source_medium"
	if mode not in {"source_medium", "utm_source", "utm_medium", "source"}:
		frappe.throw(_("Invalid group_by option."), frappe.ValidationError)

	def _bucket_key(row):
		u_src = normalize_utm_value(row.get("utm_source")) or "unknown"
		u_med = normalize_utm_value(row.get("utm_medium")) or "unknown"
		if mode == "utm_source":
			return u_src, u_src, None
		if mode == "utm_medium":
			return u_med, None, u_med
		if mode == "source":
			src = cstr(row.get("source")).strip() or "unknown"
			return src, None, None
		return f"{u_src} / {u_med}", u_src, u_med

	buckets = defaultdict(lambda: {
		"utm_source": None,
		"utm_medium": None,
		"lead_count": 0,
		"deal_count": 0,
		"order_count": 0,
		"revenue": 0.0,
	})

	if frappe.has_permission(LEAD, "read"):
		lead_filters = {"creation": ["between", [f"{start} 00:00:00", f"{end} 23:59:59"]]}
		if campaign_filter:
			lead_filters["campaign"] = campaign_filter
		if team_owners is not None:
			lead_filters["lead_owner"] = ["in", sorted(team_owners) or ["__none__"]]
		for row in frappe.get_list(
			LEAD,
			filters=lead_filters,
			fields=["source", "utm_source", "utm_medium"],
			page_length=0,
		):
			key, u_src, u_med = _bucket_key(row)
			buckets[key]["utm_source"] = u_src
			buckets[key]["utm_medium"] = u_med
			buckets[key]["lead_count"] += 1

	if frappe.has_permission(DEAL, "read"):
		deal_filters = {"creation": ["between", [f"{start} 00:00:00", f"{end} 23:59:59"]]}
		if campaign_filter:
			deal_filters["campaign"] = campaign_filter
		if team_owners is not None:
			deal_filters["deal_owner"] = ["in", sorted(team_owners) or ["__none__"]]
		for row in frappe.get_list(
			DEAL,
			filters=deal_filters,
			fields=["source", "utm_source", "utm_medium"],
			page_length=0,
		):
			key, u_src, u_med = _bucket_key(row)
			buckets[key]["utm_source"] = u_src
			buckets[key]["utm_medium"] = u_med
			buckets[key]["deal_count"] += 1

	if frappe.has_permission(ORDER, "read"):
		order_filters = {
			"status": ["in", list(BOOKED_ORDER_STATUSES)],
			"order_date": ["between", [str(start), str(end)]],
		}
		if campaign_filter:
			order_filters["campaign"] = campaign_filter
		orders = frappe.get_list(
			ORDER,
			filters=order_filters,
			fields=["name", "deal", "owner", "source", "utm_source", "utm_medium", "base_total", "total"],
			page_length=0,
		)
		orders = _filter_orders_by_team(orders, team_owners)
		for row in orders:
			key, u_src, u_med = _bucket_key(row)
			buckets[key]["utm_source"] = u_src
			buckets[key]["utm_medium"] = u_med
			buckets[key]["order_count"] += 1
			buckets[key]["revenue"] += _base_amount(row, "base_total", "total")

	base_curr = get_base_currency()
	precision = get_currency_precision(base_curr)
	total_leads = sum(b["lead_count"] for b in buckets.values())
	total_deals = sum(b["deal_count"] for b in buckets.values())
	total_orders = sum(b["order_count"] for b in buckets.values())
	total_revenue = flt(sum(b["revenue"] for b in buckets.values()), precision)

	rows = []
	for key, b in sorted(buckets.items(), key=lambda kv: (-kv[1]["revenue"], -kv[1]["order_count"], kv[0])):
		rev = flt(b["revenue"], precision)
		rows.append({
			"key": key,
			"utm_source": b["utm_source"],
			"utm_medium": b["utm_medium"],
			"lead_count": b["lead_count"],
			"deal_count": b["deal_count"],
			"order_count": b["order_count"],
			"revenue": rev,
			"revenue_share_percent": _safe_pct(rev, total_revenue),
			"lead_to_deal_rate": _safe_pct(b["deal_count"], b["lead_count"]),
			"deal_to_order_rate": _safe_pct(b["order_count"], b["deal_count"]),
			"avg_order_value": _safe_div(rev, b["order_count"]),
		})

	return {
		"filters": {
			"start_date": str(start),
			"end_date": str(end),
			"group_by": mode,
			"campaign": campaign_filter,
			"team": cstr(team).strip() or None,
			"region": cstr(region).strip() or None,
		},
		"currency": base_curr,
		"team_filter": _team_filter_capability(),
		"summary": {
			"total_leads": total_leads,
			"total_deals": total_deals,
			"total_orders": total_orders,
			"total_revenue": total_revenue,
			"lead_to_order_rate": _safe_pct(total_orders, total_leads),
		},
		"rows": rows,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_customer_journey_report(
	start_date,
	end_date,
	journey_stage=None,
	customer_segment=None,
	utm_source=None,
	campaign=None,
	team=None,
	region=None,
):
	"""Return Acquisition / Retention / Development order breakdown and segment summary."""
	_require_authenticated()
	frappe.has_permission(ORDER, "read", throw=True)
	start, end = _validated_range(start_date, end_date)
	team_owners = _resolve_team_owners(team=team, region=region)
	stage_filter = cstr(journey_stage).strip() or None
	segment_filter = cstr(customer_segment).strip() or None
	utm_src = normalize_utm_value(utm_source) or None
	campaign_filter = cstr(campaign).strip() or None

	filters = {
		"status": ["in", list(BOOKED_ORDER_STATUSES)],
		"order_date": ["between", [str(start), str(end)]],
	}
	if stage_filter:
		filters["journey_stage"] = stage_filter
	if segment_filter:
		filters["customer_segment_snapshot"] = segment_filter
	if utm_src:
		filters["utm_source"] = utm_src
	if campaign_filter:
		filters["campaign"] = campaign_filter

	orders = frappe.get_list(
		ORDER,
		filters=filters,
		fields=[
			"name",
			"order_date",
			"customer_type",
			"company",
			"contact",
			"deal",
			"owner",
			"customer_segment_snapshot",
			"journey_stage",
			"utm_source",
			"utm_medium",
			"campaign",
			"base_total",
			"total",
		],
		order_by="order_date desc, creation desc, name desc",
		page_length=0,
	)
	orders = _filter_orders_by_team(orders, team_owners)

	base_curr = get_base_currency()
	precision = get_currency_precision(base_curr)

	stage_buckets = {
		s: {"order_count": 0, "customers": set(), "revenue": 0.0}
		for s in VALID_JOURNEY_STAGES
	}
	segment_buckets = {
		"Retail": {"order_count": 0, "revenue": 0.0, "Acquisition": 0, "Retention": 0, "Development": 0},
		"Wholesale": {"order_count": 0, "revenue": 0.0, "Acquisition": 0, "Retention": 0, "Development": 0},
	}
	all_customers = set()
	total_revenue = 0.0

	for row in orders:
		stage = cstr(row.get("journey_stage")).strip()
		if stage not in stage_buckets:
			stage = "Acquisition"
		seg = cstr(row.get("customer_segment_snapshot")).strip()
		if seg not in segment_buckets:
			seg = "Retail"
		ckey = (
			f"COMPANY:{row.company}"
			if row.customer_type == "COMPANY" and row.company
			else f"PERSONAL:{row.contact or row.name}"
		)
		rev = _base_amount(row, "base_total", "total")
		total_revenue += rev
		all_customers.add(ckey)

		sb = stage_buckets[stage]
		sb["order_count"] += 1
		sb["customers"].add(ckey)
		sb["revenue"] += rev

		segb = segment_buckets[seg]
		segb["order_count"] += 1
		segb["revenue"] += rev
		segb[stage] += 1

	total_orders = len(orders)
	total_revenue = flt(total_revenue, precision)
	repeat_orders = stage_buckets["Retention"]["order_count"] + stage_buckets["Development"]["order_count"]

	# Permission-scoped customer labels for recent orders
	company_names = sorted({o.company for o in orders[:RECENT_ORDER_LIMIT] if o.company})
	contact_names = sorted({o.contact for o in orders[:RECENT_ORDER_LIMIT] if o.contact})
	company_labels = {}
	contact_labels = {}
	if company_names and frappe.has_permission(COMPANY, "read"):
		for c in frappe.get_list(COMPANY, filters={"name": ["in", company_names]}, fields=["name", "company_name"], page_length=0):
			company_labels[c.name] = c.company_name or c.name
	if contact_names and frappe.has_permission(CONTACT, "read"):
		for c in frappe.get_list(CONTACT, filters={"name": ["in", contact_names]}, fields=["name", "first_name", "last_name"], page_length=0):
			contact_labels[c.name] = " ".join(filter(None, [c.first_name, c.last_name])) or c.name

	recent_orders = []
	for o in orders[:RECENT_ORDER_LIMIT]:
		if o.customer_type == "COMPANY" and o.company:
			label = company_labels.get(o.company) or _("Restricted company")
		elif o.contact:
			label = contact_labels.get(o.contact) or _("Restricted contact")
		else:
			label = ""
		recent_orders.append({
			"name": o.name,
			"order_date": cstr(o.order_date or ""),
			"customer_type": o.customer_type,
			"company": o.company,
			"contact": o.contact,
			"customer_label": label,
			"customer_segment": cstr(o.get("customer_segment_snapshot") or "Retail"),
			"journey_stage": cstr(o.get("journey_stage") or "Acquisition"),
			"utm_source": o.get("utm_source"),
			"utm_medium": o.get("utm_medium"),
			"campaign": o.get("campaign"),
			"base_total": _base_amount(o, "base_total", "total"),
		})

	return {
		"filters": {
			"start_date": str(start),
			"end_date": str(end),
			"journey_stage": stage_filter,
			"customer_segment": segment_filter,
			"utm_source": utm_src,
			"campaign": campaign_filter,
			"team": cstr(team).strip() or None,
			"region": cstr(region).strip() or None,
		},
		"currency": base_curr,
		"team_filter": _team_filter_capability(),
		"summary": {
			"total_orders": total_orders,
			"total_revenue": total_revenue,
			"unique_customers": len(all_customers),
			"acquisition_orders": stage_buckets["Acquisition"]["order_count"],
			"retention_orders": stage_buckets["Retention"]["order_count"],
			"development_orders": stage_buckets["Development"]["order_count"],
			"repeat_order_rate": _safe_pct(repeat_orders, total_orders),
		},
		"stages": [
			{
				"journey_stage": s,
				"order_count": stage_buckets[s]["order_count"],
				"unique_customers": len(stage_buckets[s]["customers"]),
				"revenue": flt(stage_buckets[s]["revenue"], precision),
				"order_share_percent": _safe_pct(stage_buckets[s]["order_count"], total_orders),
				"revenue_share_percent": _safe_pct(stage_buckets[s]["revenue"], total_revenue),
				"avg_order_value": _safe_div(stage_buckets[s]["revenue"], stage_buckets[s]["order_count"]),
			}
			for s in VALID_JOURNEY_STAGES
		],
		"by_segment": [
			{
				"customer_segment": seg,
				"order_count": segment_buckets[seg]["order_count"],
				"revenue": flt(segment_buckets[seg]["revenue"], precision),
				"acquisition_orders": segment_buckets[seg]["Acquisition"],
				"retention_orders": segment_buckets[seg]["Retention"],
				"development_orders": segment_buckets[seg]["Development"],
			}
			for seg in ("Retail", "Wholesale")
		],
		"recent_orders": recent_orders,
	}
