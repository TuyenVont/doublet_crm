"""Permission-scoped analytics APIs for the Reports Hub."""

import calendar
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
import statistics

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, now_datetime, nowdate

from doublet_crm.api.team_scope import resolve_team_region_filter_owners
from doublet_crm.currency import get_base_currency, get_currency_precision
from doublet_crm.permissions import CRM_MANAGER_ROLES, get_team_scope, is_team_scope_enabled
from doublet_crm.stage_aging import readable_stage_evidence_fields, stage_aging_for_deals, summarize_stage_aging


def _allowed_owners_set(salesperson=None, team_owners=None):
	if team_owners is not None:
		allowed = set(team_owners)
		return (allowed & {salesperson}) if salesperson else allowed
	return {salesperson} if salesperson else None


def _team_filter_capability():
	user = frappe.session.user
	is_global = user == "Administrator" or bool(set(frappe.get_roles(user)) & CRM_MANAGER_ROLES)
	is_team_mgr = is_team_scope_enabled() and bool(get_team_scope(user).get("is_team_manager"))
	supported = bool(is_global or is_team_mgr)
	return {
		"supported": supported,
		"reason": "" if supported else _("Team/Region filtering is available for managers only."),
	}


def _base_val(row, base_field, fallback_field):
	val = row.get(base_field) if isinstance(row, dict) else getattr(row, base_field, None)
	if val is None:
		val = row.get(fallback_field) if isinstance(row, dict) else getattr(row, fallback_field, 0)
	return flt(val, get_currency_precision(get_base_currency()))

BOOKED_ORDER_STATUSES = ("Confirmed", "Completed")
MAX_REPORT_RANGE_DAYS = 366
RECENT_ORDER_LIMIT = 10
RECENT_DEAL_LIMIT = 20
DEAL_LIFECYCLES = ("OPEN", "WON", "LOST")
STALE_DEAL_DAYS = 30
MISSING_LOST_REASON = "No reason provided"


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
		frappe.throw(_("Date range cannot exceed {0} days.").format(MAX_REPORT_RANGE_DAYS), frappe.ValidationError)
	return start, end


def _previous_period(start, end):
	days = (end - start).days + 1
	return add_days(start, -days), add_days(start, -1)


def _validated_salesperson(salesperson, can_read_deals):
	value = (salesperson or "").strip()
	if not value:
		return None
	if len(value) > 140:
		frappe.throw(_("Salesperson is invalid."), frappe.ValidationError)
	if not can_read_deals:
		frappe.throw(_("You do not have permission to filter by Deal Owner."), frappe.PermissionError)
	if not frappe.get_list("DoubleT Deal", filters={"deal_owner": value}, pluck="name", limit_page_length=1):
		frappe.throw(_("Salesperson must be an owner on a Deal you can access."), frappe.ValidationError)
	return value


def _deal_map(deal_names, can_read_deals):
	if not deal_names or not can_read_deals:
		return {}
	rows = frappe.get_list(
		"DoubleT Deal", filters={"name": ["in", sorted(deal_names)]},
		fields=["name", "deal_title", "deal_owner"], limit_page_length=0,
	)
	return {row.name: row for row in rows}


def _owner_key(row, deals=None):
	if deals is None:
		return row.deal_owner or "__unassigned__"
	if not row.deal:
		return "__unassigned__"
	deal = deals.get(row.deal)
	return (deal.deal_owner or "__unassigned__") if deal else "__restricted__"


def _owner_label(key):
	return _("Unassigned") if key == "__unassigned__" else _("Deal unavailable") if key == "__restricted__" else key


def _summarize(rows, deals):
	trend = defaultdict(lambda: {"booked_sales": 0.0, "order_count": 0})
	owners = defaultdict(lambda: {"booked_sales": 0.0, "order_count": 0})
	booked_sales = 0.0
	for order in rows:
		amount = _base_val(order, "base_total", "total")
		booked_sales += amount
		date_key = str(order.order_date)
		trend[date_key]["booked_sales"] += amount
		trend[date_key]["order_count"] += 1
		owner = owners[_owner_key(order, deals)]
		owner["booked_sales"] += amount
		owner["order_count"] += 1
	order_count = len(rows)
	return {
		"booked_sales": flt(booked_sales, 2), "order_count": order_count,
		"average_order_value": flt(booked_sales / order_count, 2) if order_count else 0.0,
		"trend": [{"date": date, **values} for date, values in sorted(trend.items())],
		"by_salesperson": [{
			"salesperson": None if key.startswith("__") else key, "label": _owner_label(key),
			"assignment_state": key[2:-2] if key.startswith("__") else "assigned",
			"booked_sales": flt(values["booked_sales"], 2), "order_count": values["order_count"],
			"average_order_value": flt(values["booked_sales"] / values["order_count"], 2),
		} for key, values in sorted(owners.items(), key=lambda item: (-item[1]["booked_sales"], item[0]))],
	}


def _deal_row(deal, event_field=None):
	created = get_datetime(deal.creation) if deal.creation else None
	event_value = getattr(deal, event_field, None) if event_field else None
	event = get_datetime(event_value) if event_value else None
	duration = flt((event - created).total_seconds() / 86400, 2) if event_field == "won_on" and created and event and event >= created else None
	return {
		"name": deal.name, "deal_title": deal.deal_title, "deal_owner": deal.deal_owner,
		"amount": _base_val(deal, "base_amount", "amount"), "creation": deal.creation, "event_date": event_value,
		"close_duration_days": duration,
		"lost_reason": (deal.lost_reason or "").strip() if hasattr(deal, "lost_reason") else None,
	}


def _summarize_outcomes(won_deals, lost_deals):
	closed_count = len(won_deals) + len(lost_deals)
	durations = [row["close_duration_days"] for row in (_deal_row(deal, "won_on") for deal in won_deals) if row["close_duration_days"] is not None]
	return {
		"won_count": len(won_deals), "lost_count": len(lost_deals), "closed_count": closed_count,
		"won_deal_value": flt(sum(_base_val(deal, "base_amount", "amount") for deal in won_deals), 2),
		"lost_deal_value": flt(sum(_base_val(deal, "base_amount", "amount") for deal in lost_deals), 2),
		"win_rate": flt(len(won_deals) * 100 / closed_count, 2) if closed_count else 0.0,
		"average_close_duration_days": flt(sum(durations) / len(durations), 2) if durations else None,
		"close_duration_denominator": len(durations),
	}


def _unavailable_outcomes():
	return {
		"won_count": None,
		"lost_count": None,
		"closed_count": None,
		"won_deal_value": None,
		"lost_deal_value": None,
		"win_rate": None,
		"average_close_duration_days": None,
		"close_duration_denominator": None,
	}


def _salesperson_breakdown(order_summary, won_deals, lost_deals, deal_metrics_available=True):
	owners = defaultdict(lambda: {"booked_sales": 0.0, "order_count": 0, "won_count": 0, "lost_count": 0, "won_deal_value": 0.0})
	for row in order_summary["by_salesperson"]:
		key = row["salesperson"] or f"__{row['assignment_state']}__"
		owners[key].update(booked_sales=row["booked_sales"], order_count=row["order_count"])
	for state, deals in (("won", won_deals), ("lost", lost_deals)):
		for deal in deals:
			owner = owners[_owner_key(deal)]
			owner[f"{state}_count"] += 1
			if state == "won":
				owner["won_deal_value"] += _base_val(deal, "base_amount", "amount")
	result = []
	for key, values in owners.items():
		closed = values["won_count"] + values["lost_count"]
		result.append({
			"salesperson": None if key.startswith("__") else key, "label": _owner_label(key), **values,
			"booked_sales": flt(values["booked_sales"], 2), "won_deal_value": flt(values["won_deal_value"], 2),
			"win_rate": flt(values["won_count"] * 100 / closed, 2) if closed else 0.0, "closed_count": closed,
		})
	if not deal_metrics_available:
		for row in result:
			for key in ("won_count", "lost_count", "won_deal_value", "win_rate", "closed_count"):
				row[key] = None
	return sorted(result, key=lambda row: (-(row["won_deal_value"] or 0), -row["booked_sales"], row["label"]))


def _deal_lifecycle(deal, stage=None):
	stage_type = ((stage.stage_type if stage else "") or "").upper()
	if stage_type in DEAL_LIFECYCLES:
		return stage_type
	return "WON" if deal.won_on else "LOST" if deal.lost_on else "OPEN"


def _pipeline_map():
	if not frappe.db.table_exists("DoubleT Pipeline") or not frappe.has_permission("DoubleT Pipeline", "read"):
		return {}
	rows = frappe.get_list(
		"DoubleT Pipeline",
		fields=["name", "pipeline_name", "is_default", "enabled", "sort_order"],
		order_by="is_default desc, sort_order asc, pipeline_name asc",
		limit_page_length=100,
	)
	return {row.name: row for row in rows}


def _validated_pipeline_filter(pipeline):
	value = (pipeline or "").strip()
	if not value:
		return None
	if not frappe.db.table_exists("DoubleT Pipeline"):
		return None
	if not frappe.has_permission("DoubleT Pipeline", "read"):
		frappe.throw(_("You do not have permission to filter by Pipeline."), frappe.PermissionError)
	if not frappe.db.exists("DoubleT Pipeline", value):
		frappe.throw(_("Pipeline '{0}' does not exist.").format(value), frappe.ValidationError)
	return value


def _summarize_pipeline(deals, stages, pipelines=None):
	pipelines = pipelines or {}
	by_stage = {}
	lifecycle = {key: {"deal_count": 0, "deal_value": 0.0} for key in DEAL_LIFECYCLES}
	total_value = 0.0
	for deal in deals:
		stage = stages.get(deal.stage)
		stage_type = _deal_lifecycle(deal, stage)
		amount = _base_val(deal, "base_amount", "amount")
		total_value += amount
		lifecycle[stage_type]["deal_count"] += 1
		lifecycle[stage_type]["deal_value"] += amount
		stage_pipeline = getattr(stage, "pipeline", None) or getattr(deal, "pipeline", None)
		pipeline_doc = pipelines.get(stage_pipeline) if stage_pipeline else None
		group = by_stage.setdefault(deal.stage or "__unassigned__", {
			"name": deal.stage, "label": stage.stage_name if stage else (deal.stage or _("Unassigned Stage")),
			"pipeline": stage_pipeline,
			"pipeline_name": pipeline_doc.pipeline_name if pipeline_doc else None,
			"stage_type": stage_type, "color": stage.color if stage else None,
			"sort_order": stage.sort_order if stage else 999999, "deal_count": 0, "deal_value": 0.0,
		})
		group["deal_count"] += 1
		group["deal_value"] += amount
	for values in lifecycle.values():
		values["deal_value"] = flt(values["deal_value"], 2)
	return {
		"deal_count": len(deals), "total_deal_value": flt(total_value, 2),
		"open_pipeline_value": lifecycle["OPEN"]["deal_value"], "lifecycle": lifecycle,
		"by_stage": [{**row, "deal_value": flt(row["deal_value"], 2)} for row in sorted(by_stage.values(), key=lambda row: (row["sort_order"], row["label"], row["stage_type"]))],
	}


def _summarize_lost_reasons(deals):
	groups = defaultdict(lambda: {"deal_count": 0, "deal_value": 0.0, "deals": []})
	for deal in deals:
		reason = (deal.lost_reason or "").strip() or _(MISSING_LOST_REASON)
		groups[reason]["deal_count"] += 1
		groups[reason]["deal_value"] += _base_val(deal, "base_amount", "amount")
		groups[reason]["deals"].append(_deal_row(deal, "lost_on"))
	total_count, total_value = len(deals), sum(_base_val(deal, "base_amount", "amount") for deal in deals)
	return sorted([{
		"reason": reason, "deal_count": values["deal_count"], "deal_value": flt(values["deal_value"], 2),
		"count_percentage": flt(values["deal_count"] * 100 / total_count, 2) if total_count else 0.0,
		"value_percentage": flt(values["deal_value"] * 100 / total_value, 2) if total_value else 0.0,
		"deals": values["deals"],
	} for reason, values in groups.items()], key=lambda row: (-row["deal_count"], -row["deal_value"], row["reason"]))


def _comparison(current, previous, keys):
	return {key: {
		"current": current.get(key), "previous": previous.get(key),
		"change": flt(current.get(key) - previous.get(key), 2) if current.get(key) is not None and previous.get(key) is not None else None,
	} for key in keys}


def _orders_for_period(start, end):
	return frappe.get_list(
		"DoubleT Order", filters=[["order_date", "between", [start, end]], ["status", "in", BOOKED_ORDER_STATUSES]],
		fields=["name", "order_date", "status", "total", "base_total", "currency", "deal"], order_by="order_date asc, name asc", limit_page_length=0,
	)


def _outcome_deals(start, end, event_field):
	filters = [[event_field, ">=", f"{start} 00:00:00"], [event_field, "<", f"{add_days(end, 1)} 00:00:00"]]
	return frappe.get_list(
		"DoubleT Deal", filters=filters,
		fields=["name", "deal_title", "deal_owner", "amount", "base_amount", "creation", "won_on", "lost_on", "lost_reason"],
		order_by=f"{event_field} desc, name desc", limit_page_length=0,
	)


def _sales_period(start, end, salesperson, can_read_deals, team_owners=None):
	orders = _orders_for_period(start, end)
	deals = _deal_map({row.deal for row in orders if row.deal}, can_read_deals)
	won_deals = _outcome_deals(start, end, "won_on") if can_read_deals else []
	lost_deals = _outcome_deals(start, end, "lost_on") if can_read_deals else []
	available_owners = {deal.deal_owner for deal in deals.values() if deal.deal_owner}
	available_owners.update(deal.deal_owner for deal in won_deals + lost_deals if deal.deal_owner)
	allowed = _allowed_owners_set(salesperson, team_owners)
	if allowed is not None:
		orders = [row for row in orders if deals.get(row.deal) and deals[row.deal].deal_owner in allowed]
		won_deals = [deal for deal in won_deals if deal.deal_owner in allowed]
		lost_deals = [deal for deal in lost_deals if deal.deal_owner in allowed]
	order_summary = _summarize(orders, deals)
	outcomes = _summarize_outcomes(won_deals, lost_deals) if can_read_deals else _unavailable_outcomes()
	return orders, deals, order_summary, won_deals, lost_deals, outcomes, available_owners


@frappe.whitelist()
def get_sales_performance(start_date, end_date, salesperson=None, compare_previous=0, team=None, region=None):
	"""Return booked Order metrics and Deal outcomes, each scoped by its own event date."""
	frappe.has_permission("DoubleT Order", "read", throw=True)
	start, end = _validated_range(start_date, end_date)
	can_read_deals = bool(frappe.has_permission("DoubleT Deal", "read"))
	salesperson = _validated_salesperson(salesperson, can_read_deals)
	team_owners = resolve_team_region_filter_owners(team=team, region=region)
	orders, deals, order_summary, won_deals, lost_deals, outcomes, available_owners = _sales_period(start, end, salesperson, can_read_deals, team_owners=team_owners)
	comparison = None
	if cint(compare_previous):
		previous_start, previous_end = _previous_period(start, end)
		_previous_order_rows, _previous_deal_map, previous_orders, previous_won, previous_lost, previous_outcomes, _previous_owners = _sales_period(previous_start, previous_end, salesperson, can_read_deals, team_owners=team_owners)
		comparison = {
			"definition": _("Immediately preceding period with the same inclusive number of calendar days."),
			"start_date": str(previous_start), "end_date": str(previous_end),
			"metrics": _comparison({**order_summary, **outcomes}, {**previous_orders, **previous_outcomes}, (
				"booked_sales", "order_count", "average_order_value", "won_count", "lost_count", "won_deal_value", "win_rate", "average_close_duration_days",
			)),
			"won_deals": [_deal_row(deal, "won_on") for deal in previous_won],
			"lost_deals": [_deal_row(deal, "lost_on") for deal in previous_lost],
		}
	owners = set(available_owners)
	if salesperson:
		owners.add(salesperson)
	recent = sorted(orders, key=lambda row: (str(row.order_date), row.name), reverse=True)
	return {
		"filters": {"start_date": str(start), "end_date": str(end), "salesperson": salesperson, "team": team or None, "region": region or None},
		"permissions": {"orders": True, "deals": can_read_deals},
		"capabilities": {"team_filter": _team_filter_capability()},
		"currency": get_base_currency(),
		"business_definition": _("Booked Sales uses Confirmed/Completed Order totals by Order Date and is not paid revenue. Won/Lost counts use Won On/Lost On; Won Deal Value is recorded Deal Amount, not revenue. Win Rate = Won / (Won + Lost). Average close duration uses valid Won On minus Creation records."),
		"salespeople": [{"value": owner, "label": owner} for owner in sorted(owners)],
		**order_summary, **outcomes,
		"employee_breakdown": _salesperson_breakdown(order_summary, won_deals, lost_deals, can_read_deals),
		"won_deals": [_deal_row(deal, "won_on") for deal in won_deals],
		"lost_deals": [_deal_row(deal, "lost_on") for deal in lost_deals], "comparison": comparison,
		"recent_orders": [{
			"name": order.name, "order_date": order.order_date, "status": order.status, "total": _base_val(order, "base_total", "total"),
			"deal": order.deal if order.deal in deals else None,
			"deal_label": deals[order.deal].deal_title if order.deal in deals else None,
			"deal_restricted": bool(order.deal and order.deal not in deals),
		} for order in recent[:RECENT_ORDER_LIMIT]],
		"order_drilldown": [{
			"name": order.name, "order_date": order.order_date, "status": order.status,
			"total": _base_val(order, "base_total", "total"), "deal": order.deal if order.deal in deals else None,
			"deal_label": deals[order.deal].deal_title if order.deal in deals else None,
			"deal_restricted": bool(order.deal and order.deal not in deals),
		} for order in recent],
	}


DEAL_REPORT_FIELDS = ["name", "deal_title", "amount", "base_amount", "deal_owner", "pipeline", "stage", "creation", "modified", "expected_close_date", "won_on", "lost_on", "lost_reason"]
PROBABILITY_FIELD_NAMES = ("probability", "win_probability", "conversion_probability", "stage_probability")


def _get_deals(filters, order_by, fields=None):
	return frappe.get_list("DoubleT Deal", filters=filters, fields=fields or DEAL_REPORT_FIELDS, order_by=order_by, limit_page_length=0)


def _stages_for(deal_groups, can_read_stages):
	if not can_read_stages:
		return {}
	stage_names = sorted({deal.stage for deals in deal_groups for deal in deals if deal.stage})
	if not stage_names:
		return {}
	rows = frappe.get_list(
		"DoubleT Deal Stage", filters={"name": ["in", stage_names]},
		fields=["name", "stage_name", "pipeline", "stage_type", "color", "sort_order"], order_by="sort_order asc, name asc", limit_page_length=0,
	)
	return {stage.name: stage for stage in rows}


def _pipeline_rows(start, end, pipeline=None):
	extra = [["pipeline", "=", pipeline]] if pipeline else []
	created = _get_deals([["creation", ">=", f"{start} 00:00:00"], ["creation", "<", f"{add_days(end, 1)} 00:00:00"], *extra], "creation desc, name desc")
	lost = _get_deals([["lost_on", ">=", f"{start} 00:00:00"], ["lost_on", "<", f"{add_days(end, 1)} 00:00:00"], *extra], "lost_on desc, name desc")
	as_of = min(end, getdate(nowdate()))
	overdue_filters = [["expected_close_date", "between", [start, add_days(as_of, -1)]], ["creation", "<", f"{add_days(as_of, 1)} 00:00:00"], *extra] if start < as_of else [["name", "=", "__no_overdue_deals__"]]
	overdue = _get_deals(overdue_filters, "expected_close_date asc, name asc")
	stale_cutoff = add_days(as_of, -STALE_DEAL_DAYS)
	stale = _get_deals([["creation", "<", f"{add_days(as_of, 1)} 00:00:00"], ["modified", "<=", f"{stale_cutoff} 23:59:59.999999"], *extra], "modified asc, name asc")
	return created, lost, overdue, stale, as_of, stale_cutoff


def _pipeline_period(start, end, salesperson, can_read_stages, pipeline=None, pipelines=None, team_owners=None):
	created, lost, overdue_candidates, stale_candidates, as_of, stale_cutoff = _pipeline_rows(start, end, pipeline=pipeline)
	stages = _stages_for((created, lost, overdue_candidates, stale_candidates), can_read_stages)
	overdue = [deal for deal in overdue_candidates if _deal_lifecycle(deal, stages.get(deal.stage)) == "OPEN"]
	stale = [deal for deal in stale_candidates if _deal_lifecycle(deal, stages.get(deal.stage)) == "OPEN"]
	available_owners = {
		deal.deal_owner
		for deals in (created, lost, overdue, stale)
		for deal in deals
		if deal.deal_owner
	}
	allowed = _allowed_owners_set(salesperson, team_owners)
	if allowed is not None:
		created = [deal for deal in created if deal.deal_owner in allowed]
		lost = [deal for deal in lost if deal.deal_owner in allowed]
		overdue = [deal for deal in overdue if deal.deal_owner in allowed]
		stale = [deal for deal in stale if deal.deal_owner in allowed]
	return {
		"created": created, "lost": lost,
		"overdue": overdue,
		"stale": stale,
		"as_of": as_of, "stale_cutoff": stale_cutoff, "stages": stages,
		"owners": available_owners, "summary": _summarize_pipeline(created, stages, pipelines=pipelines),
	}


def _risk_row(deal, stages):
	return {
		**_deal_row(deal), "pipeline": getattr(deal, "pipeline", None), "stage": deal.stage,
		"stage_label": stages[deal.stage].stage_name if deal.stage in stages else (deal.stage or _("Unassigned Stage")),
		"expected_close_date": deal.expected_close_date, "modified": deal.modified,
	}


def _probability_field(doctype):
	"""Return a readable numeric probability field already present in the installed schema."""
	from frappe.model import get_permitted_fields

	permitted = set(get_permitted_fields(doctype, permission_type="read"))
	fields = {field.fieldname: field for field in frappe.get_meta(doctype).fields}
	candidates = list(PROBABILITY_FIELD_NAMES)
	candidates.extend(sorted(
		fieldname for fieldname, field in fields.items()
		if "probability" in f"{fieldname} {field.label or ''}".lower() and fieldname not in candidates
	))
	for fieldname in candidates:
		field = fields.get(fieldname)
		configured_field = fields.get(f"{fieldname}_configured")
		if configured_field and configured_field.fieldname not in permitted:
			continue
		if field and fieldname in permitted and field.fieldtype in ("Percent", "Float", "Int"):
			return fieldname
	return None


def _probability_configuration_field(doctype, probability_field):
	if not probability_field:
		return None
	from frappe.model import get_permitted_fields

	fieldname = f"{probability_field}_configured"
	field = frappe.get_meta(doctype).get_field(fieldname)
	permitted = set(get_permitted_fields(doctype, permission_type="read"))
	return fieldname if field and field.fieldtype == "Check" and fieldname in permitted else None


def _forecast_deal_row(deal, stages, probability=None, probability_source=None):
	amount = _base_val(deal, "base_amount", "amount")
	return {
		"name": deal.name, "deal_title": deal.deal_title, "deal_owner": deal.deal_owner,
		"stage": deal.stage,
		"stage_label": stages[deal.stage].stage_name if deal.stage in stages else (deal.stage or _("Unassigned Stage")),
		"amount": amount, "expected_close_date": deal.expected_close_date,
		"probability": probability, "probability_source": probability_source,
		"weighted_value": flt(amount * probability / 100, 2) if probability is not None else None,
	}


def _normalized_probability(value):
	"""Return a valid 0–100 probability, preserving zero and rejecting invalid legacy values."""
	if value in (None, ""):
		return None
	try:
		probability = Decimal(str(value))
	except (InvalidOperation, TypeError, ValueError):
		return None
	if not probability.is_finite() or probability < 0 or probability > 100:
		return None
	return flt(probability, 2)


def _summarize_forecast(
	deals, stages, start, end, as_of,
	deal_probability_field=None, stage_probability_field=None,
	deal_probability_configured_field=None, stage_probability_configured_field=None,
):
	"""Group each readable Open Deal exactly once and disclose incomplete forecast evidence."""
	monthly = defaultdict(lambda: {"deal_count": 0, "unweighted_value": 0.0, "weighted_value": 0.0, "weighted_deal_count": 0, "deals": []})
	missing_close, overdue, outside = [], [], []
	open_rows = []
	for deal in deals:
		stage = stages.get(deal.stage)
		if _deal_lifecycle(deal, stage) != "OPEN":
			continue
		probability = getattr(deal, deal_probability_field, None) if deal_probability_field else None
		probability_source = None
		deal_probability_configured = (
			bool(cint(getattr(deal, deal_probability_configured_field, 0)))
			if deal_probability_configured_field else probability not in (None, "")
		)
		if deal_probability_configured and deal_probability_field:
			probability_source = f"DoubleT Deal.{deal_probability_field}"
		elif stage_probability_field and stage:
			probability = getattr(stage, stage_probability_field, None)
			stage_probability_configured = (
				bool(cint(getattr(stage, stage_probability_configured_field, 0)))
				if stage_probability_configured_field else probability not in (None, "")
			)
			probability_source = f"DoubleT Deal Stage.{stage_probability_field}" if stage_probability_configured else None
			if not stage_probability_configured:
				probability = None
		else:
			probability = None
		probability = _normalized_probability(probability)
		if probability is None:
			probability_source = None
		item = _forecast_deal_row(deal, stages, probability, probability_source)
		open_rows.append(item)
		if not deal.expected_close_date:
			missing_close.append(item)
			continue
		close_date = getdate(deal.expected_close_date)
		if close_date < as_of:
			overdue.append(item)
			continue
		if close_date < start or close_date > end:
			outside.append(item)
			continue
		month = str(close_date)[:7]
		bucket = monthly[month]
		bucket["deal_count"] += 1
		bucket["unweighted_value"] += item["amount"]
		bucket["deals"].append(item)
		if probability is not None:
			bucket["weighted_deal_count"] += 1
			bucket["weighted_value"] += item["weighted_value"]
	configured = bool(deal_probability_field or stage_probability_field)
	months = []
	for month, values in sorted(monthly.items()):
		values["unweighted_value"] = flt(values["unweighted_value"], 2)
		values["weighted_value"] = flt(values["weighted_value"], 2) if configured and values["weighted_deal_count"] else None
		values["missing_probability_count"] = values["deal_count"] - values["weighted_deal_count"]
		months.append({"month": month, **values})
	forecast_deals = [item for month in months for item in month["deals"]]
	missing_probability = [item for item in forecast_deals if item["probability"] is None]
	weighted_deals = [item for item in forecast_deals if item["weighted_value"] is not None]
	return {
		"available": True, "as_of_date": str(as_of),
		"definition": _("Forecast uses readable Open Deal Amount by Expected Close Date. Weighted value is Amount × configured Close Probability / 100; Deal probability overrides Stage probability. Unknown probability is excluded and disclosed, never treated as zero. This is forecast revenue, not actual booked sales."),
		"probability_fields": {"deal": deal_probability_field, "stage": stage_probability_field},
		"probability_configuration_fields": {"deal": deal_probability_configured_field, "stage": stage_probability_configured_field},
		"weighted_available": configured,
		"weighted_reason": None if configured else _("Weighted forecast is unavailable because no readable numeric probability field exists on Deal or Deal Stage."),
		"open_deal_count": len(open_rows), "total_unweighted_pipeline_value": flt(sum(row["amount"] for row in open_rows), 2),
		"forecast_deal_count": len(forecast_deals), "unweighted_forecast_value": flt(sum(row["amount"] for row in forecast_deals), 2),
		"weighted_deal_count": len(weighted_deals),
		"weighted_forecast_value": flt(sum(row["weighted_value"] for row in weighted_deals), 2) if configured and weighted_deals else None,
		"missing_probability_count": len(missing_probability) if configured else len(forecast_deals),
		"missing_probability_value": flt(sum(row["amount"] for row in missing_probability), 2),
		"missing_close_date_count": len(missing_close), "missing_close_date_value": flt(sum(row["amount"] for row in missing_close), 2),
		"overdue_count": len(overdue), "overdue_value": flt(sum(row["amount"] for row in overdue), 2),
		"outside_period_count": len(outside), "outside_period_value": flt(sum(row["amount"] for row in outside), 2),
		"months": months, "deals": forecast_deals, "missing_close_date_deals": missing_close,
		"overdue_deals": overdue, "outside_period_deals": outside,
	}


def _sales_forecast(start, end, salesperson, can_read_stages, pipeline=None, team_owners=None):
	from frappe.model import get_permitted_fields

	required_fields = {"name", "deal_title", "amount", "deal_owner", "stage", "creation", "expected_close_date", "won_on", "lost_on"}
	permitted_fields = set(get_permitted_fields("DoubleT Deal", permission_type="read")) | {"name"}
	restricted_fields = sorted(required_fields - permitted_fields)
	if restricted_fields:
		return {
			"available": False,
			"reason": _("Sales forecast is unavailable because required Deal fields are restricted: {0}.").format(", ".join(restricted_fields)),
			"weighted_available": False, "months": [], "deals": [], "missing_close_date_deals": [],
			"overdue_deals": [], "outside_period_deals": [], "owners": [],
		}
	deal_probability_field = _probability_field("DoubleT Deal")
	stage_probability_field = _probability_field("DoubleT Deal Stage") if can_read_stages else None
	deal_probability_configured_field = _probability_configuration_field("DoubleT Deal", deal_probability_field)
	stage_probability_configured_field = _probability_configuration_field("DoubleT Deal Stage", stage_probability_field) if can_read_stages else None
	fields = DEAL_REPORT_FIELDS + [
		field for field in (deal_probability_field, deal_probability_configured_field)
		if field and field not in DEAL_REPORT_FIELDS
	]
	forecast_filters = [["creation", "<", f"{add_days(end, 1)} 00:00:00"]]
	if pipeline:
		forecast_filters.append(["pipeline", "=", pipeline])
	deals = frappe.get_list(
		"DoubleT Deal", filters=forecast_filters, fields=fields,
		order_by="expected_close_date asc, name asc", limit_page_length=0,
	)
	allowed = _allowed_owners_set(salesperson, team_owners)
	if allowed is not None:
		deals = [deal for deal in deals if deal.deal_owner in allowed]
	stage_names = sorted({deal.stage for deal in deals if deal.stage})
	stages = {}
	if can_read_stages and stage_names:
		stage_fields = ["name", "stage_name", "pipeline", "stage_type", "color", "sort_order"]
		for field in (stage_probability_field, stage_probability_configured_field):
			if field not in (None, *stage_fields):
				stage_fields.append(field)
		stages = {stage.name: stage for stage in frappe.get_list(
			"DoubleT Deal Stage", filters={"name": ["in", stage_names]}, fields=stage_fields,
			order_by="sort_order asc, name asc", limit_page_length=0,
		)}
	result = _summarize_forecast(
		deals, stages, start, end, min(end, getdate(nowdate())),
		deal_probability_field, stage_probability_field,
		deal_probability_configured_field, stage_probability_configured_field,
	)
	result["owners"] = sorted({deal.deal_owner for deal in deals if deal.deal_owner})
	return result


def _pipeline_stage_aging(end, salesperson, can_read_stages, pipeline=None, team_owners=None):
	fields = DEAL_REPORT_FIELDS + [field for field in readable_stage_evidence_fields() if field not in DEAL_REPORT_FIELDS]
	aging_filters = [["creation", "<", f"{add_days(end, 1)} 00:00:00"]]
	if pipeline:
		aging_filters.append(["pipeline", "=", pipeline])
	deals = _get_deals(aging_filters, "creation asc, name asc", fields)
	allowed = _allowed_owners_set(salesperson, team_owners)
	if allowed is not None:
		deals = [deal for deal in deals if deal.deal_owner in allowed]
	stages = _stages_for((deals,), can_read_stages)
	open_deals = [deal for deal in deals if _deal_lifecycle(deal, stages.get(deal.stage)) == "OPEN"]
	return summarize_stage_aging(stage_aging_for_deals(open_deals, stages, min(end, getdate(nowdate()))))


@frappe.whitelist()
def get_pipeline_analytics(start_date, end_date, salesperson=None, compare_previous=0, pipeline=None, team=None, region=None):
	"""Return current-stage, Lost Reason and open-Deal risk analytics."""
	frappe.has_permission("DoubleT Deal", "read", throw=True)
	start, end = _validated_range(start_date, end_date)
	salesperson = _validated_salesperson(salesperson, can_read_deals=True)
	pipeline = _validated_pipeline_filter(pipeline)
	team_owners = resolve_team_region_filter_owners(team=team, region=region)
	pipelines = _pipeline_map()
	can_read_stages = bool(frappe.has_permission("DoubleT Deal Stage", "read"))
	period = _pipeline_period(start, end, salesperson, can_read_stages, pipeline=pipeline, pipelines=pipelines, team_owners=team_owners)
	forecast = _sales_forecast(start, end, salesperson, can_read_stages, pipeline=pipeline, team_owners=team_owners)
	stage_aging = _pipeline_stage_aging(end, salesperson, can_read_stages, pipeline=pipeline, team_owners=team_owners)
	owners = sorted(period["owners"] | set(forecast.get("owners") or []))
	if salesperson and salesperson not in owners:
		owners.append(salesperson)
	owners.sort()
	comparison = None
	if cint(compare_previous):
		previous_start, previous_end = _previous_period(start, end)
		previous = _pipeline_period(previous_start, previous_end, salesperson, can_read_stages, pipeline=pipeline, pipelines=pipelines, team_owners=team_owners)
		current_metrics = {**period["summary"], "lost_reason_deal_count": len(period["lost"]), "overdue_open_count": len(period["overdue"]), "stale_open_count": len(period["stale"])}
		previous_metrics = {**previous["summary"], "lost_reason_deal_count": len(previous["lost"]), "overdue_open_count": len(previous["overdue"]), "stale_open_count": len(previous["stale"])}
		comparison = {
			"definition": _(
				"Immediately preceding period with the same inclusive number of calendar days. "
				"Created-cohort stage metrics use each Deal's current stage; they are not historical stage snapshots."
			),
			"start_date": str(previous_start), "end_date": str(previous_end),
			"metrics": _comparison(current_metrics, previous_metrics, ("deal_count", "total_deal_value", "open_pipeline_value", "lost_reason_deal_count", "overdue_open_count", "stale_open_count")),
		}
	stages = period["stages"]
	return {
		"filters": {
			"start_date": str(start), "end_date": str(end), "salesperson": salesperson, "pipeline": pipeline,
			"team": team or None, "region": region or None,
			"stage_date_field": "creation", "lost_reason_date_field": "lost_on", "overdue_date_field": "expected_close_date",
		},
		"pipelines": [
			{"value": p.name, "label": p.pipeline_name, "is_default": cint(p.is_default)}
			for p in pipelines.values()
		],
		"permissions": {"deals": True, "stages": can_read_stages},
		"capabilities": {"team_filter": _team_filter_capability()},
		"currency": get_base_currency(),
		"business_definition": _(
			"Current-stage metrics use Deal Creation. Lost Reason uses Lost On. Overdue means an Open Deal "
			"whose Expected Close Date falls within the selected range and is earlier than the report as-of date. "
			"Stale means an Open Deal last modified on or before the 30-day cutoff date as of End Date. "
			"Deal Amount is not paid revenue."
		),
		"rounding_definition": _("Reason percentages are rounded to two decimals; displayed shares can differ from 100% by rounding."),
		"salespeople": [{"value": owner, "label": owner} for owner in owners], **period["summary"],
		"forecast": forecast,
		"stage_aging": stage_aging,
		"lost_reason_count": len(period["lost"]), "lost_reason_value": flt(sum(_base_val(deal, "base_amount", "amount") for deal in period["lost"]), 2),
		"lost_reasons": _summarize_lost_reasons(period["lost"]),
		"overdue_open_count": len(period["overdue"]), "overdue_open_value": flt(sum(_base_val(deal, "base_amount", "amount") for deal in period["overdue"]), 2),
		"overdue_deals": [_risk_row(deal, stages) for deal in period["overdue"]],
		"stale_open_count": len(period["stale"]), "stale_open_value": flt(sum(_base_val(deal, "base_amount", "amount") for deal in period["stale"]), 2),
		"stale_days": STALE_DEAL_DAYS, "stale_cutoff": str(period["stale_cutoff"]),
		"stale_deals": [_risk_row(deal, stages) for deal in period["stale"]], "as_of_date": str(period["as_of"]),
		"created_deals": [_risk_row(deal, stages) for deal in period["created"]],
		"comparison": comparison,
		"recent_deals": [{**_risk_row(deal, stages), "stage_type": _deal_lifecycle(deal, stages.get(deal.stage))} for deal in period["created"][:RECENT_DEAL_LIMIT]],
	}


# ===== Customer Journey Report (REP-06) =====

JOURNEY_QUOTATION_STATUSES = ("Draft", "Sent", "Accepted", "Rejected")
JOURNEY_ORDER_STATUSES = ("Draft", "Confirmed", "Completed", "Cancelled")


def _journey_leads(start, end):
	"""Leads with creation in range."""
	return frappe.get_list(
		"DoubleT Lead", filters=[["creation", ">=", f"{start} 00:00:00"], ["creation", "<", f"{add_days(end, 1)} 00:00:00"]],
		fields=["name", "first_name", "last_name", "lead_owner", "source", "creation", "converted_deal"],
		order_by="creation desc, name desc", limit_page_length=0,
	)


def _lead_display_name(lead):
	full_name = " ".join(filter(None, [getattr(lead, "first_name", None), getattr(lead, "last_name", None)]))
	return getattr(lead, "lead_name", None) or full_name or lead.name


def _journey_deals_from_leads(leads):
	"""Resolve both source_lead and converted_deal without duplicating Deals."""
	if not leads:
		return {}
	lead_names = {lead.name for lead in leads}
	fields = ["name", "deal_title", "deal_owner", "amount", "base_amount", "creation", "won_on", "lost_on", "source_lead"]
	rows = frappe.get_list(
		"DoubleT Deal", filters=[["source_lead", "in", sorted(lead_names)]], fields=fields,
		order_by="creation desc, name desc", limit_page_length=0,
	)
	converted_names = sorted({lead.converted_deal for lead in leads if lead.converted_deal})
	if converted_names:
		rows.extend(frappe.get_list(
			"DoubleT Deal", filters=[["name", "in", converted_names]], fields=fields,
			order_by="creation desc, name desc", limit_page_length=0,
		))
	by_name = {deal.name: deal for deal in rows}
	result = defaultdict(list)
	for deal in by_name.values():
		if deal.source_lead in lead_names:
			result[deal.source_lead].append(deal)
	for lead in leads:
		if lead.converted_deal and lead.converted_deal in by_name:
			if all(deal.name != lead.converted_deal for deal in result[lead.name]):
				result[lead.name].append(by_name[lead.converted_deal])
	for values in result.values():
		values.sort(key=lambda deal: (str(deal.creation or ""), deal.name), reverse=True)
	return dict(result)


def _journey_quotations_for_deals(deal_names):
	"""Quotations linked to the given deals."""
	if not deal_names:
		return {}
	quotations = frappe.get_list(
		"DoubleT Quotation", filters=[["deal", "in", deal_names]],
		fields=["name", "deal", "status", "grand_total", "base_grand_total", "creation"],
		order_by="creation desc, name desc", limit_page_length=0,
	)
	result = defaultdict(list)
	for q in quotations:
		result[q.deal].append(q)
	return dict(result)


def _journey_orders_for_quotations(quotation_names):
	"""Orders linked to the given quotations."""
	if not quotation_names:
		return {}
	orders = frappe.get_list(
		"DoubleT Order", filters=[["quotation", "in", quotation_names]],
		fields=["name", "quotation", "deal", "status", "total", "base_total", "order_date"],
		order_by="order_date desc, name desc", limit_page_length=0,
	)
	result = defaultdict(list)
	for o in orders:
		result[o.quotation].append(o)
	return dict(result)


def _journey_orders_for_deals(deal_names):
	"""Orders directly linked to deals (via deal field)."""
	if not deal_names:
		return {}
	orders = frappe.get_list(
		"DoubleT Order", filters=[["deal", "in", deal_names]],
		fields=["name", "deal", "status", "total", "base_total", "order_date"],
		order_by="order_date desc, name desc", limit_page_length=0,
	)
	result = defaultdict(list)
	for o in orders:
		result[o.deal].append(o)
	return dict(result)


def _journey_entities(lead, deals_for_leads, quotations, orders_by_quotation, orders_by_deal):
	deals = deals_for_leads.get(lead.name, [])
	quote_rows = {quote.name: quote for deal in deals for quote in quotations.get(deal.name, [])}
	order_rows = {}
	for deal in deals:
		for order in orders_by_deal.get(deal.name, []):
			order_rows[order.name] = order
	for quote in quote_rows.values():
		for order in orders_by_quotation.get(quote.name, []):
			order_rows[order.name] = order
	return deals, list(quote_rows.values()), list(order_rows.values())


def _journey_row(lead, deals=None, quotations=None, orders=None, permissions=None):
	"""Build the drill-down from the same deduplicated entities used by the funnel."""
	permissions = permissions or {"deals": True, "quotations": True, "orders": True}
	deals, quotations, orders = deals or [], quotations or [], orders or []
	booked_orders = [order for order in orders if order.status in BOOKED_ORDER_STATUSES]
	stage = "Lead"
	if permissions["deals"] and deals:
		stage = "Deal"
	if permissions["quotations"] and quotations:
		stage = "Quotation Accepted" if any(q.status == "Accepted" for q in quotations) else "Quotation Sent" if any(q.status == "Sent" for q in quotations) else "Quotation"
	if permissions["orders"] and booked_orders:
		stage = "Order"
	primary = deals[0] if deals else None
	deal_rows = [{
		"name": deal.name, "label": deal.deal_title or deal.name,
		"won": bool(deal.won_on), "amount": _base_val(deal, "base_amount", "amount"),
	} for deal in deals] if permissions["deals"] else None
	quotation_rows = [{
		"name": quotation.name, "deal": quotation.deal, "status": quotation.status,
		"grand_total": _base_val(quotation, "base_grand_total", "grand_total"),
	} for quotation in quotations] if permissions["quotations"] else None
	order_rows = [{
		"name": order.name, "deal": order.deal, "quotation": getattr(order, "quotation", None),
		"status": order.status, "total": _base_val(order, "base_total", "total"),
		"link_type": "Quotation" if getattr(order, "quotation", None) else "Direct Deal",
	} for order in orders] if permissions["orders"] else None
	return {
		"name": lead.name, "lead_name": _lead_display_name(lead), "lead_owner": lead.lead_owner,
		"source": lead.source, "creation": lead.creation, "stage": stage,
		"has_deal": bool(deals) if permissions["deals"] else None,
		"deal": primary.name if primary else None, "deal_title": primary.deal_title if primary else None,
		"deal_count": len(deals) if permissions["deals"] else None,
		"deal_amount": flt(sum(_base_val(deal, "base_amount", "amount") for deal in deals), 2) if permissions["deals"] else None,
		"quotation_count": len(quotations) if permissions["quotations"] else None,
		"quotation_value": flt(sum(_base_val(q, "base_grand_total", "grand_total") for q in quotations), 2) if permissions["quotations"] else None,
		"order_count": len(booked_orders) if permissions["orders"] else None,
		"order_value": flt(sum(_base_val(order, "base_total", "total") for order in booked_orders), 2) if permissions["orders"] else None,
		"won_deal_count": sum(bool(deal.won_on) for deal in deals) if permissions["deals"] else None,
		"deals": deal_rows, "quotations": quotation_rows, "orders": order_rows,
	}


def _summarize_journey(leads, deals_for_leads, quotations, orders_by_quotation, orders_by_deal, permissions):
	"""Every funnel count is a unique Lead from the creation cohort."""
	owner_groups = defaultdict(list)
	contexts = []
	for lead in leads:
		deals, quote_rows, order_rows = _journey_entities(lead, deals_for_leads, quotations, orders_by_quotation, orders_by_deal)
		context = (lead, deals, quote_rows, order_rows)
		contexts.append(context)
		owner_groups[lead.lead_owner or "__unassigned__"].append(context)

	def metrics(rows):
		lead_count = len(rows)
		deal_reached = sum(bool(deals) for _lead, deals, _quotes, _orders in rows) if permissions["deals"] else None
		quotation_reached = sum(bool(quotes) for _lead, _deals, quotes, _orders in rows) if permissions["quotations"] else None
		order_reached = sum(any(order.status in BOOKED_ORDER_STATUSES for order in orders) for _lead, _deals, _quotes, orders in rows) if permissions["orders"] else None
		unique_deals = {deal.name: deal for _lead, deals, _quotes, _orders in rows for deal in deals}
		won_leads = sum(any(deal.won_on for deal in deals) for _lead, deals, _quotes, _orders in rows) if permissions["deals"] else None
		unique_quotes = {quote.name: quote for _lead, _deals, quotes, _orders in rows for quote in quotes}
		unique_orders = {order.name: order for _lead, _deals, _quotes, orders in rows for order in orders if order.status in BOOKED_ORDER_STATUSES}
		deal_value = flt(sum(_base_val(deal, "base_amount", "amount") for deal in unique_deals.values()), 2) if permissions["deals"] else None
		quotation_value = flt(sum(_base_val(quote, "base_grand_total", "grand_total") for quote in unique_quotes.values()), 2) if permissions["quotations"] else None
		order_value = flt(sum(_base_val(order, "base_total", "total") for order in unique_orders.values()), 2) if permissions["orders"] else None
		return {
			"lead_count": lead_count, "deal_count": deal_reached, "won_lead_count": won_leads,
			"quotation_count": quotation_reached, "order_count": order_reached,
			"lead_value": deal_value, "deal_value": deal_value, "quotation_value": quotation_value, "order_value": order_value,
			"entity_totals": {
				"leads": lead_count, "deals": len(unique_deals) if permissions["deals"] else None,
				"quotations": len(unique_quotes) if permissions["quotations"] else None,
				"booked_orders": len(unique_orders) if permissions["orders"] else None,
			},
		}

	summary = metrics(contexts)
	summary["lead_to_deal_rate"] = flt(summary["deal_count"] * 100 / summary["lead_count"], 2) if summary["deal_count"] is not None and summary["lead_count"] else (0.0 if summary["deal_count"] is not None else None)
	summary["lead_to_won_rate"] = flt(summary["won_lead_count"] * 100 / summary["lead_count"], 2) if summary["won_lead_count"] is not None and summary["lead_count"] else (0.0 if summary["won_lead_count"] is not None else None)
	summary["deal_to_order_rate"] = flt(summary["order_count"] * 100 / summary["deal_count"], 2) if summary["order_count"] is not None and summary["deal_count"] else (0.0 if summary["order_count"] is not None and summary["deal_count"] == 0 else None)
	summary["funnel"] = [
		{"stage": "Lead", "count": summary["lead_count"], "value": summary["lead_value"]},
		{"stage": "Deal", "count": summary["deal_count"], "value": summary["deal_value"]},
		{"stage": "Quotation", "count": summary["quotation_count"], "value": summary["quotation_value"]},
		{"stage": "Order", "count": summary["order_count"], "value": summary["order_value"]},
	]
	summary["by_owner"] = []
	for key, rows in owner_groups.items():
		values = metrics(rows)
		summary["by_owner"].append({"owner": None if key == "__unassigned__" else key, "label": _("Unassigned") if key == "__unassigned__" else key, **{name: values[name] for name in ("lead_count", "deal_count", "won_lead_count", "quotation_count", "order_count", "lead_value", "deal_value", "quotation_value", "order_value")}})
	summary["by_owner"].sort(key=lambda row: (-row["lead_count"], row["label"]))
	return summary, contexts


def _journey_comparison(current, previous):
	"""Build period-over-period comparison for journey metrics."""
	keys = ("lead_count", "deal_count", "won_lead_count", "quotation_count", "order_count", "lead_value", "deal_value", "quotation_value", "order_value", "lead_to_deal_rate", "lead_to_won_rate", "deal_to_order_rate")
	return {key: {
		"current": current.get(key),
		"previous": previous.get(key),
		"change": flt(current.get(key) - previous.get(key), 2) if current.get(key) is not None and previous.get(key) is not None else None,
	} for key in keys}


def _journey_period(start, end, salesperson, permissions, source=None):
	"""Lead-creation cohort, consistently owned and filtered by Lead Owner."""
	cohort_leads = _journey_leads(start, end)
	available_owners = {lead.lead_owner for lead in cohort_leads if lead.lead_owner}
	available_sources = {lead.source for lead in cohort_leads if lead.source}
	leads = [
		lead for lead in cohort_leads
		if (not salesperson or lead.lead_owner == salesperson) and (not source or lead.source == source)
	]
	deals_for_leads = _journey_deals_from_leads(leads) if leads and permissions["deals"] else {}
	deal_names = sorted({deal.name for deals in deals_for_leads.values() for deal in deals})
	quotations = _journey_quotations_for_deals(deal_names) if deal_names and permissions["quotations"] else {}
	quotation_names = sorted({quote.name for values in quotations.values() for quote in values})
	orders_by_quotation = _journey_orders_for_quotations(quotation_names) if quotation_names and permissions["orders"] else {}
	orders_by_deal = _journey_orders_for_deals(deal_names) if deal_names and permissions["orders"] else {}
	summary, contexts = _summarize_journey(leads, deals_for_leads, quotations, orders_by_quotation, orders_by_deal, permissions)
	journey_rows = [_journey_row(lead, deals, quote_rows, order_rows, permissions) for lead, deals, quote_rows, order_rows in contexts]
	return {
		"leads": leads,
		"deals": deals_for_leads,
		"quotations": quotations,
		"orders_by_deal": orders_by_deal,
		"available_owners": available_owners,
		"available_sources": available_sources,
		"summary": summary,
		"journey_rows": journey_rows,
	}


@frappe.whitelist()
def get_customer_journey(start_date, end_date, salesperson=None, source=None, compare_previous=0):
	"""Return Lead→Deal→Quotation→Order funnel with unique counts and conversion rates."""
	frappe.has_permission("DoubleT Lead", "read", throw=True)
	start, end = _validated_range(start_date, end_date)
	salesperson = (salesperson or "").strip() or None
	source = (source or "").strip() or None
	if salesperson and (len(salesperson) > 140 or not frappe.get_list("DoubleT Lead", filters={"lead_owner": salesperson}, pluck="name", limit_page_length=1)):
		frappe.throw(_("Salesperson must be a Lead Owner on a Lead you can access."), frappe.ValidationError)
	if source and (len(source) > 140 or not frappe.get_list("DoubleT Lead", filters={"source": source}, pluck="name", limit_page_length=1)):
		frappe.throw(_("Source must be present on a Lead you can access."), frappe.ValidationError)
	source_permissions = {
		"leads": True,
		"deals": bool(frappe.has_permission("DoubleT Deal", "read")),
		"quotations": bool(frappe.has_permission("DoubleT Quotation", "read")),
		"orders": bool(frappe.has_permission("DoubleT Order", "read")),
	}
	permissions = {
		"leads": True,
		"deals": source_permissions["deals"],
		"quotations": source_permissions["deals"] and source_permissions["quotations"],
		"orders": source_permissions["deals"] and source_permissions["orders"],
	}
	period = _journey_period(start, end, salesperson, permissions, source)
	owners = sorted(period["available_owners"])
	if salesperson and salesperson not in owners:
		owners.append(salesperson)
	owners.sort()
	comparison = None
	if cint(compare_previous):
		previous_start, previous_end = _previous_period(start, end)
		previous = _journey_period(previous_start, previous_end, salesperson, permissions, source)
		comparison = {
			"definition": _("Immediately preceding period with the same inclusive number of calendar days."),
			"start_date": str(previous_start), "end_date": str(previous_end),
			"metrics": _journey_comparison(period["summary"], previous["summary"]),
		}
	return {
		"filters": {"start_date": str(start), "end_date": str(end), "salesperson": salesperson, "source": source},
		"permissions": permissions,
		"source_permissions": source_permissions,
		"capabilities": {"team_filter": {"supported": False, "reason": _("Team filtering is unavailable because DoubleT Deal has no team field.")}},
		"currency": get_base_currency(),
		"business_definition": _(
			"Cohort is readable Leads created in the selected period and ownership always means Lead Owner. "
			"Each funnel stage counts unique cohort Leads reaching it; entity totals are shown separately. "
			"Lead-to-Deal and Lead-to-Won rates use all unique cohort Leads as their denominator; Won is the current linked Deal outcome, not a historical cohort event. "
			"Deals resolve source_lead and converted_deal; Orders resolve exact Quotation and Deal links without duplication. Order stage includes Confirmed/Completed Orders."
		),
		"salespeople": [{"value": owner, "label": owner} for owner in owners],
		"sources": [{"value": value, "label": value} for value in sorted(period.get("available_sources", set()))],
		**period["summary"],
		"journey_rows": period["journey_rows"],
		"comparison": comparison,
	}


# ===== Quotation & Order Report (REP-04) =====

QUOTATION_STATUSES = ("Draft", "Sent", "Accepted", "Rejected")
ORDER_STATUSES = ("Draft", "Confirmed", "Completed", "Cancelled")
BOOKED_ORDER_STATUSES = ("Confirmed", "Completed")


def _quotation_order_quotations(start, end):
	"""Quotations with quotation_date in range."""
	return frappe.get_list(
		"DoubleT Quotation", filters=[["quotation_date", ">=", start], ["quotation_date", "<=", end]],
		fields=["name", "deal", "status", "grand_total", "base_grand_total", "quotation_date", "valid_until", "approval_status", "creation"],
		order_by="quotation_date desc, name desc", limit_page_length=0,
	)


def _quotation_order_deals(deal_names):
	"""Deals for the given deal names to get owner info."""
	if not deal_names:
		return {}
	deals = frappe.get_list(
		"DoubleT Deal", filters={"name": ["in", deal_names]},
		fields=["name", "deal_title", "deal_owner"], limit_page_length=0,
	)
	return {d.name: d for d in deals}


def _quotation_order_orders(start, end):
	"""All readable Orders in the Order Date range, including standalone Orders."""
	return frappe.get_list(
		"DoubleT Order", filters=[["order_date", ">=", start], ["order_date", "<=", end]],
		fields=["name", "deal", "quotation", "status", "total", "base_total", "order_date"],
		order_by="order_date desc, name desc", limit_page_length=0,
	)


def _quotation_order_conversion_orders(quotation_names):
	"""Orders for the quotation-date cohort; Order Date does not change conversion."""
	if not quotation_names:
		return []
	return frappe.get_list(
		"DoubleT Order", filters=[["quotation", "in", sorted(quotation_names)]],
		fields=["name", "deal", "quotation", "status", "total", "base_total", "order_date"],
		order_by="order_date desc, name desc", limit_page_length=0,
	)


def _summarize_quotations(quotations, deals, as_of=None):
	"""Build quotation summary by status."""
	as_of = getdate(as_of or nowdate())
	status_groups = defaultdict(lambda: {"count": 0, "value": 0.0, "quotations": []})
	approval_groups = defaultdict(int)
	expired_count = 0
	for q in quotations:
		status = q.status or "Draft"
		status_groups[status]["count"] += 1
		status_groups[status]["value"] += _base_val(q, "base_grand_total", "grand_total")
		approval_groups[q.get("approval_status") or "Legacy / Unknown"] += 1
		if status in {"Draft", "Sent"} and q.get("valid_until") and getdate(q.valid_until) < as_of:
			expired_count += 1
		readable_deal = deals.get(q.deal) if q.deal else None
		status_groups[status]["quotations"].append({
			"name": q.name, "deal": readable_deal.name if readable_deal else None,
			"deal_restricted": bool(q.deal and not readable_deal),
			"deal_title": deals.get(q.deal).deal_title if q.deal and q.deal in deals else None,
			"status": status, "quotation_date": q.quotation_date,
			"grand_total": _base_val(q, "base_grand_total", "grand_total"),
		})
	total_count = len(quotations)
	total_value = sum(_base_val(q, "base_grand_total", "grand_total") for q in quotations)
	accepted_count = status_groups.get("Accepted", {}).get("count", 0)
	acceptance_rate = flt(accepted_count * 100 / total_count, 2) if total_count else 0.0
	return {
		"quotation_count": total_count,
		"quotation_value": flt(total_value, 2),
		"accepted_count": accepted_count,
		"expired_count": expired_count,
		"approval_statuses": [{"status": status, "count": count} for status, count in sorted(approval_groups.items())],
		"acceptance_rate": acceptance_rate,
		"by_status": sorted([
			{
				"status": status,
				"count": values["count"],
				"value": flt(values["value"], 2),
				"count_percentage": flt(values["count"] * 100 / total_count, 2) if total_count else 0.0,
				"value_percentage": flt(values["value"] * 100 / total_value, 2) if total_value else 0.0,
				"quotations": values["quotations"],
			}
			for status, values in status_groups.items()
		], key=lambda r: (-r["count"], -r["value"], r["status"])),
	}


def _summarize_orders(orders, deals):
	"""Build order summary by status, only counting booked sales from Confirmed/Completed."""
	status_groups = defaultdict(lambda: {"count": 0, "booked_value": 0.0, "total_value": 0.0, "orders": []})
	booked_orders = [o for o in orders if o.status in BOOKED_ORDER_STATUSES]
	for o in orders:
		status = o.status or "Draft"
		total_val = _base_val(o, "base_total", "total")
		is_booked = o.status in BOOKED_ORDER_STATUSES
		status_groups[status]["count"] += 1
		status_groups[status]["total_value"] += total_val
		if is_booked:
			status_groups[status]["booked_value"] += total_val
		readable_deal = deals.get(o.deal) if o.deal else None
		status_groups[status]["orders"].append({
			"name": o.name, "deal": readable_deal.name if readable_deal else None,
			"deal_restricted": bool(o.deal and not readable_deal),
			"quotation": o.quotation,
			"deal_title": deals.get(o.deal).deal_title if o.deal and o.deal in deals else None,
			"status": status, "order_date": o.order_date,
			"total": total_val, "is_booked": is_booked,
		})
	total_booked = sum(_base_val(o, "base_total", "total") for o in booked_orders)
	total_count = len(orders)
	return {
		"order_count": total_count,
		"booked_sales": flt(total_booked, 2),
		"total_order_value": flt(sum(_base_val(o, "base_total", "total") for o in orders), 2),
		"booked_order_count": len(booked_orders),
		"by_status": sorted([
			{
				"status": status,
				"count": values["count"],
				"booked_value": flt(values["booked_value"], 2),
				"total_value": flt(values["total_value"], 2),
				"orders": values["orders"],
			}
			for status, values in status_groups.items()
		], key=lambda r: (-r["booked_value"], -r["count"], r["status"])),
	}


def _summarize_conversion(quotations, conversion_orders):
	"""Quotation-date cohort converted only by exact booked Order.quotation links."""
	booked_orders_by_quotation = defaultdict(list)
	for order in conversion_orders:
		if order.quotation and order.status in BOOKED_ORDER_STATUSES:
			booked_orders_by_quotation[order.quotation].append(order)
	booked_quotation_names = set(booked_orders_by_quotation)
	converted = [quotation for quotation in quotations if quotation.name in booked_quotation_names]
	accepted = [quotation for quotation in quotations if quotation.status == "Accepted"]
	accepted_converted = [quotation for quotation in accepted if quotation.name in booked_quotation_names]
	quotations_with_orders = len(converted)
	quotation_value_converted = sum(_base_val(quotation, "base_grand_total", "grand_total") for quotation in converted)
	quotation_count = len(quotations)
	conversion_rate = flt(quotations_with_orders * 100 / quotation_count, 2) if quotation_count else 0.0
	return {
		"quotations_with_orders": quotations_with_orders,
		"quotation_value_converted": flt(quotation_value_converted, 2),
		"quotation_to_order_rate": conversion_rate,
		"accepted_quotation_count": len(accepted),
		"accepted_quotations_with_orders": len(accepted_converted),
		"accepted_to_booked_order_rate": flt(len(accepted_converted) * 100 / len(accepted), 2) if accepted else 0.0,
		"accepted_conversion_drilldown": [{
			"name": quotation.name,
			"status": quotation.status,
			"quotation_date": quotation.quotation_date,
			"grand_total": _base_val(quotation, "base_grand_total", "grand_total"),
			"converted": quotation.name in booked_quotation_names,
			"orders": [{
				"name": order.name, "status": order.status, "order_date": order.order_date,
				"total": _base_val(order, "base_total", "total"),
			} for order in booked_orders_by_quotation.get(quotation.name, [])],
		} for quotation in accepted],
	}


def _quotation_order_period(start, end, salesperson, permissions):
	"""Gather all quotation and order data for a period."""
	quotations = _quotation_order_quotations(start, end) if permissions["quotations"] else []
	orders = _quotation_order_orders(start, end) if permissions["orders"] else []
	deal_names = sorted({row.deal for row in quotations + orders if row.deal})
	deals = _quotation_order_deals(deal_names) if deal_names and permissions["deals"] else {}
	available_owners = {deal.deal_owner for deal in deals.values() if deal.deal_owner}
	if salesperson:
		quotations = [row for row in quotations if row.deal in deals and deals[row.deal].deal_owner == salesperson]
		orders = [row for row in orders if row.deal in deals and deals[row.deal].deal_owner == salesperson]
	quotation_summary = _summarize_quotations(quotations, deals, end) if permissions["quotations"] else None
	order_summary = _summarize_orders(orders, deals) if permissions["orders"] else None
	conversion_orders = _quotation_order_conversion_orders([q.name for q in quotations]) if permissions["quotations"] and permissions["orders"] else []
	conversion_summary = _summarize_conversion(quotations, conversion_orders) if permissions["quotations"] and permissions["orders"] else None
	return {
		"quotations": quotations,
		"orders": orders,
		"deals": deals,
		"available_owners": available_owners,
		"quotation_summary": quotation_summary,
		"order_summary": order_summary,
		"conversion": conversion_summary,
	}


def _qo_comparison(current, previous):
	"""Build period-over-period comparison for Quotation & Order metrics."""
	keys = (
		"quotation_count", "quotation_value", "accepted_count", "acceptance_rate",
		"order_count", "booked_sales", "booked_order_count",
		"quotations_with_orders", "quotation_to_order_rate", "quotation_value_converted",
		"accepted_quotation_count", "accepted_quotations_with_orders", "accepted_to_booked_order_rate",
	)
	return {key: {
		"current": current.get(key),
		"previous": previous.get(key),
		"change": flt(current.get(key) - previous.get(key), 2) if current.get(key) is not None and previous.get(key) is not None else None,
	} for key in keys}


@frappe.whitelist()
def get_quotation_order(start_date, end_date, salesperson=None, compare_previous=0):
	"""Return Quotation and Order metrics with status breakdown and conversion tracking."""
	start, end = _validated_range(start_date, end_date)
	permissions = {
		"quotations": bool(frappe.has_permission("DoubleT Quotation", "read")),
		"orders": bool(frappe.has_permission("DoubleT Order", "read")),
		"deals": bool(frappe.has_permission("DoubleT Deal", "read")),
	}
	if not permissions["quotations"] and not permissions["orders"]:
		frappe.throw(_("You do not have permission to view Quotations or Orders."), frappe.PermissionError)
	if salesperson and len(salesperson) > 140:
		frappe.throw(_("Salesperson is invalid."), frappe.ValidationError)
	if salesperson and not permissions["deals"]:
		frappe.throw(_("You do not have permission to filter by Deal Owner."), frappe.PermissionError)
	if salesperson:
		valid_deals = frappe.get_list("DoubleT Deal", filters={"deal_owner": salesperson}, pluck="name", limit_page_length=1)
		if not valid_deals:
			frappe.throw(_("Salesperson must be an owner on a Deal you can access."), frappe.ValidationError)
	period = _quotation_order_period(start, end, salesperson, permissions)
	owners = sorted(period["available_owners"])
	if salesperson and salesperson not in owners:
		owners.append(salesperson)
	owners.sort()
	comparison = None
	if cint(compare_previous):
		previous_start, previous_end = _previous_period(start, end)
		previous = _quotation_order_period(previous_start, previous_end, salesperson, permissions)
		current_metrics = {**(period["quotation_summary"] or {}), **(period["order_summary"] or {}), **(period["conversion"] or {})}
		previous_metrics = {**(previous["quotation_summary"] or {}), **(previous["order_summary"] or {}), **(previous["conversion"] or {})}
		comparison = {
			"definition": _("Immediately preceding period with the same inclusive number of calendar days."),
			"start_date": str(previous_start), "end_date": str(previous_end),
			"metrics": _qo_comparison(current_metrics, previous_metrics),
		}
	# Flatten drill-down data
	quotation_drilldown = []
	for status_row in (period["quotation_summary"] or {}).get("by_status", []):
		quotation_drilldown.extend(status_row["quotations"])
	order_drilldown = []
	for status_row in (period["order_summary"] or {}).get("by_status", []):
		order_drilldown.extend(status_row["orders"])
	return {
		"filters": {"start_date": str(start), "end_date": str(end), "salesperson": salesperson},
		"permissions": permissions,
		"capabilities": {"team_filter": {"supported": False, "reason": _("Team filtering is unavailable because DoubleT Deal has no team field.")}},
		"currency": get_base_currency(),
		"business_definition": _(
			"Quotation metrics use Quotation Date. Order metrics use Order Date. "
			"Booked Sales includes only Confirmed/Completed orders. "
			"Quotation-to-Order cohort is Quotations dated in the selected range; conversion requires an exact Confirmed/Completed Order.quotation link, regardless of Order Date. "
			"Accepted-to-Booked conversion uses unique Quotations whose current status is Accepted as the denominator and deduplicates exact linked booked Orders; it is current status, not a historical acceptance event. "
			"Deal Owner filtering excludes standalone records because they have no owner-bearing Deal."
		),
		"salespeople": [{"value": owner, "label": owner} for owner in owners],
		"quotation_summary": period["quotation_summary"],
		"order_summary": period["order_summary"],
		"conversion": period["conversion"],
		"quotation_drilldown": quotation_drilldown,
		"order_drilldown": order_drilldown,
		"comparison": comparison,
	}


def _activity_date_filters(fieldname, start, end):
	return [
		[fieldname, ">=", f"{start} 00:00:00"],
		[fieldname, "<", f"{add_days(end, 1)} 00:00:00"],
	]


def _activity_rows(doctype, date_field, fields, start, end, order_by, extra_filters=None):
	return frappe.get_list(
		doctype,
		filters=_activity_date_filters(date_field, start, end) + (extra_filters or []),
		fields=fields,
		order_by=order_by,
		limit_page_length=0,
	)


def _activity_source_permission(doctype):
	"""Check each report source independently; a restricted source must not zero-fill metrics."""
	return bool(frappe.has_permission(doctype, "read"))


CRM_EMAIL_REFERENCE_DOCTYPES = (
	"DoubleT Lead", "DoubleT Deal", "DoubleT Contact", "DoubleT Company",
	"DoubleT Quotation", "DoubleT Order",
)


def _activity_trend(start, end, sources):
	series = {}
	day = start
	while day <= end:
		series[str(day)] = {
			"date": str(day),
			"calls": 0 if sources["calls"]["available"] else None,
			"tasks": 0 if sources["tasks"]["available"] else None,
			"appointments": 0 if sources["appointments"]["available"] else None,
			"emails": 0 if sources["email"]["available"] else None,
			"zalo_messages": 0 if sources["zalo"]["messages_available"] else None,
		}
		day = getdate(add_days(day, 1))
	for key, date_field in (("calls", "start_time"), ("tasks", "creation"), ("appointments", "starts_on"), ("email", "creation")):
		for row in sources[key]["rows"]:
			series[str(getdate(row.get(date_field)))][key if key != "email" else "emails"] += 1
	for row in sources["zalo"]["messages"]:
		series[str(getdate(row.sent_at))]["zalo_messages"] += 1
	return list(series.values())


@frappe.whitelist()
def get_activity_contact_center(start_date, end_date, employee=None, channel=None):
	"""Return permission-scoped activity metrics and the exact records behind them."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	start, end = _validated_range(start_date, end_date)
	employee = (employee or "").strip() or None
	channel = (channel or "").strip().title() or None
	if employee and len(employee) > 140:
		frappe.throw(_("Employee is invalid."), frappe.ValidationError)
	if channel not in (None, "Call", "Task", "Appointment", "Email", "Zalo"):
		frappe.throw(_("Channel must be Call, Task, Appointment, Email or Zalo."), frappe.ValidationError)

	permissions = {
		"calls": _activity_source_permission("DoubleT Call Log"),
		"tasks": _activity_source_permission("DoubleT Task"),
		"appointments": _activity_source_permission("DoubleT Appointment"),
		"email": _activity_source_permission("Communication"),
		"zalo_conversations": _activity_source_permission("DoubleT Conversation"),
		"zalo_messages": _activity_source_permission("DoubleT Message"),
	}
	enabled = {
		"calls": channel in (None, "Call"), "tasks": channel in (None, "Task"), "appointments": channel in (None, "Appointment"),
		"email": channel in (None, "Email"), "zalo": channel in (None, "Zalo"),
	}

	call_rows = _activity_rows(
		"DoubleT Call Log", "start_time",
		["name", "agent", "assigned_to", "call_type", "duration", "status", "start_time", "from_number", "to_number"],
		start, end, "start_time desc, name desc",
	) if permissions["calls"] and enabled["calls"] else []
	task_rows = _activity_rows(
		"DoubleT Task", "creation",
		["name", "title", "status", "priority", "due_date", "assigned_to", "reference_doctype", "reference_docname", "reminder_at", "reminder_sent_at", "creation"],
		start, end, "creation desc, name desc",
	) if permissions["tasks"] and enabled["tasks"] else []
	appointment_rows = _activity_rows(
		"DoubleT Appointment", "starts_on",
		["name", "title", "status", "starts_on", "ends_on", "assigned_to", "reference_doctype", "reference_docname", "reminder_at", "reminder_sent_at"],
		start, end, "starts_on desc, name desc",
	) if permissions["appointments"] and enabled["appointments"] else []
	email_rows = _activity_rows(
		"Communication", "creation",
		["name", "subject", "sender", "recipients", "sent_or_received", "reference_doctype", "reference_name", "creation"],
		start, end, "creation desc, name desc",
		[["communication_medium", "=", "Email"], ["communication_type", "=", "Communication"], ["sent_or_received", "in", ["Sent", "Received"]], ["reference_doctype", "in", CRM_EMAIL_REFERENCE_DOCTYPES]],
	) if permissions["email"] and enabled["email"] else []

	conversation_rows = _activity_rows(
		"DoubleT Conversation", "creation",
		["name", "source", "oa_id", "external_user_id", "lead", "creation"],
		start, end, "creation desc, name desc",
	) if permissions["zalo_conversations"] and enabled["zalo"] else []
	message_rows = _activity_rows(
		"DoubleT Message", "sent_at",
		["name", "conversation", "source", "direction", "content", "sent_at", "is_simulated"],
		start, end, "sent_at desc, name desc",
	) if permissions["zalo_messages"] and enabled["zalo"] else []

	employee_values = {row.agent for row in call_rows if row.agent} | {row.assigned_to for row in task_rows + appointment_rows if row.assigned_to}
	if employee:
		employee_values.add(employee)
	employees = sorted(employee_values)
	if employee:
		call_rows = [row for row in call_rows if row.agent == employee]
		task_rows = [row for row in task_rows if row.assigned_to == employee]
		appointment_rows = [row for row in appointment_rows if row.assigned_to == employee]

	pending_statuses = {"Backlog", "Todo", "In Progress"}
	pending_tasks = [row for row in task_rows if row.status in pending_statuses]
	as_of = now_datetime()
	overdue_tasks = [row for row in pending_tasks if row.due_date and get_datetime(row.due_date) < as_of]
	reminder_rows = task_rows + appointment_rows
	pending_reminders = [row for row in reminder_rows if row.get("reminder_at") and not row.get("reminder_sent_at")]
	sent_reminders = [row for row in reminder_rows if row.get("reminder_sent_at")]
	readable_conversations = set()
	if permissions["zalo_conversations"]:
		for conversation in {row.conversation for row in message_rows if row.conversation}:
			if frappe.has_permission("DoubleT Conversation", "read", doc=conversation):
				readable_conversations.add(conversation)
	for row in message_rows:
		if row.conversation not in readable_conversations:
			row.conversation = None

	sources = {
		"calls": {
			"available": permissions["calls"] and enabled["calls"], "permitted": permissions["calls"], "selected": enabled["calls"], "date_field": "start_time", "employee_filter_supported": True,
			"total": len(call_rows) if permissions["calls"] and enabled["calls"] else None,
			"missed": sum(row.status == "Missed" for row in call_rows) if permissions["calls"] and enabled["calls"] else None,
			"duration_seconds": sum(cint(row.duration) for row in call_rows) if permissions["calls"] and enabled["calls"] else None,
			"rows": call_rows,
		},
		"tasks": {
			"available": permissions["tasks"] and enabled["tasks"], "permitted": permissions["tasks"], "selected": enabled["tasks"], "date_field": "creation", "employee_filter_supported": True,
			"overdue_definition": _("Pending tasks created in the selected range whose Due Date is before the report run time."),
			"total": len(task_rows) if permissions["tasks"] and enabled["tasks"] else None,
			"completed": sum(row.status == "Done" for row in task_rows) if permissions["tasks"] and enabled["tasks"] else None,
			"pending": len(pending_tasks) if permissions["tasks"] and enabled["tasks"] else None,
			"overdue": len(overdue_tasks) if permissions["tasks"] and enabled["tasks"] else None,
			"rows": task_rows,
		},
		"appointments": {
			"available": permissions["appointments"] and enabled["appointments"], "permitted": permissions["appointments"], "selected": enabled["appointments"], "date_field": "starts_on", "employee_filter_supported": True,
			"total": len(appointment_rows) if permissions["appointments"] and enabled["appointments"] else None,
			"upcoming": sum(row.status == "Scheduled" and get_datetime(row.starts_on) >= as_of for row in appointment_rows) if permissions["appointments"] and enabled["appointments"] else None,
			"completed": sum(row.status == "Completed" for row in appointment_rows) if permissions["appointments"] and enabled["appointments"] else None,
			"cancelled": sum(row.status == "Cancelled" for row in appointment_rows) if permissions["appointments"] and enabled["appointments"] else None,
			"rows": appointment_rows,
		},
		"reminders": {
			"available": (permissions["tasks"] and enabled["tasks"]) or (permissions["appointments"] and enabled["appointments"]),
			"pending": len(pending_reminders), "sent": len(sent_reminders),
			"definition": _("Reminder counts use the readable Task and Appointment rows in this report range; Pending has Reminder At without Reminder Sent At."),
		},
		"email": {
			"available": permissions["email"] and enabled["email"], "permitted": permissions["email"], "selected": enabled["email"], "date_field": "creation", "employee_filter_supported": False,
			"unsupported_filter_reason": _("Employee filter is not applied: Communication has no verified employee field."),
			"incoming": sum(row.sent_or_received == "Received" for row in email_rows) if permissions["email"] and enabled["email"] else None,
			"outgoing": sum(row.sent_or_received == "Sent" for row in email_rows) if permissions["email"] and enabled["email"] else None,
			"rows": email_rows,
		},
		"zalo": {
			"available": enabled["zalo"] and (permissions["zalo_conversations"] or permissions["zalo_messages"]),
			"permitted": permissions["zalo_conversations"] or permissions["zalo_messages"], "selected": enabled["zalo"],
			"conversations_available": permissions["zalo_conversations"], "messages_available": permissions["zalo_messages"],
			"conversation_date_field": "creation", "message_date_field": "sent_at", "employee_filter_supported": False,
			"unsupported_filter_reason": _("Employee filter is not applied: Zalo conversations and messages have no employee field."),
			"conversations": conversation_rows,
			"conversation_count": len(conversation_rows) if permissions["zalo_conversations"] and enabled["zalo"] else None,
			"messages": message_rows,
			"message_count": len(message_rows) if permissions["zalo_messages"] and enabled["zalo"] else None,
			"simulated_message_count": sum(cint(row.is_simulated) for row in message_rows) if permissions["zalo_messages"] and enabled["zalo"] else None,
			"real_message_count": sum(not cint(row.is_simulated) for row in message_rows) if permissions["zalo_messages"] and enabled["zalo"] else None,
		},
	}
	return {
		"filters": {"start_date": str(start), "end_date": str(end), "employee": employee, "channel": channel},
		"permissions": permissions,
		"channel_options": [{"value": value, "label": value} for value in ("Call", "Task", "Appointment", "Email", "Zalo")],
		"employees": [{"value": value, "label": value} for value in employees],
		"source_definitions": _("Calls use Start Time; Tasks and Email use Creation; Appointments use Starts On; Zalo conversations use Creation and messages use Sent At. Employee applies to Call Agent and Task/Appointment Assignee; Email and Zalo have no verified employee attribution."),
		"as_of": str(as_of),
		"sources": sources,
		"trend": _activity_trend(start, end, sources),
	}


def _frt_sla_status(first_response_seconds, active_sla_status, settings):
	if first_response_seconds is not None:
		warning_sec = max(1, cint(settings.get("frt_warning_minutes", 15))) * 60
		breach_sec = max(warning_sec + 60, cint(settings.get("frt_breach_minutes", 30)) * 60)
		if first_response_seconds >= breach_sec:
			return "breached"
		if first_response_seconds >= warning_sec:
			return "warning"
		return "on_track"
	return active_sla_status


@frappe.whitelist()
def get_contact_center_frt_csat(
	start_date=None,
	end_date=None,
	from_date=None,
	to_date=None,
	channel=None,
	owner=None,
):
	"""Return permission-scoped Contact Center FRT, SLA, and CSAT analytics (X-22)."""
	from doublet_crm.api import contact_center
	from doublet_crm import email_inbox, zalo_inbox, zalo_workflow as workflow
	from doublet_crm.email_inbound import ACTIVE_STATES, COMM, HEADERS, STATE, THREAD, mailboxes
	from doublet_crm.permissions import can_manage_calls

	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)

	is_manager = can_manage_calls(user)
	if not is_manager and "Sales User" not in frappe.get_roles(user):
		frappe.throw(_("You do not have access to Contact Center reports."), frappe.PermissionError)

	start, end = _validated_range(start_date or from_date, end_date or to_date)
	raw_channel = (channel or "").strip()
	channel_map = {"": None, "all": None, "zalo": "Zalo OA", "zalo oa": "Zalo OA", "email": "Email"}
	if raw_channel.lower() not in channel_map:
		frappe.throw(_("Channel must be All, Zalo OA, or Email."), frappe.ValidationError)
	selected_channel = channel_map[raw_channel.lower()]

	requested_owner = (owner or "").strip() or None
	if requested_owner and len(requested_owner) > 140:
		frappe.throw(_("Owner is invalid."), frappe.ValidationError)
	if not is_manager:
		if requested_owner and requested_owner != user:
			frappe.throw(_("You can only view your own Contact Center metrics."), frappe.PermissionError)
		effective_owner = user
	else:
		effective_owner = requested_owner

	as_of = now_datetime()
	settings = contact_center.get_runtime_settings()
	start_dt = f"{start} 00:00:00"
	end_dt = f"{end} 23:59:59"

	items = []
	owner_candidates = set()

	# 1. Zalo OA conversations
	if selected_channel in (None, "Zalo OA") and frappe.has_permission("DoubleT Conversation", "read"):
		conv_filters = _activity_date_filters("creation", start, end) + [["source", "=", zalo_inbox.SOURCE]]
		if effective_owner:
			conv_filters.append(["assigned_to", "=", effective_owner])
		convs = frappe.get_list(
			"DoubleT Conversation",
			filters=conv_filters,
			fields=["name", "oa_id", "assigned_to", "handling_status", "creation"],
			order_by="creation desc, name desc",
			limit_page_length=0,
		)
		conv_names = [c.name for c in convs]
		messages_by_conv = defaultdict(list)
		if conv_names and frappe.has_permission("DoubleT Message", "read"):
			msgs = frappe.get_list(
				"DoubleT Message",
				filters={"conversation": ["in", conv_names], "source": zalo_inbox.SOURCE},
				fields=["name", "conversation", "oa_id", "direction", "sent_at", "creation", "is_auto_reply", "is_internal_note"],
				limit_page_length=0,
			)
			for m in msgs:
				messages_by_conv[m.conversation].append(m)

		csat_by_conv = {}
		if conv_names and frappe.db.exists("DocType", "DoubleT Conversation CSAT") and frappe.has_permission("DoubleT Conversation CSAT", "read"):
			csat_rows = frappe.get_list(
				"DoubleT Conversation CSAT",
				filters={"conversation": ["in", conv_names]},
				fields=["conversation", "rating", "rated_at"],
				order_by="rated_at desc, creation desc",
				limit_page_length=0,
			)
			for row in csat_rows:
				csat_by_conv.setdefault(row.conversation, cint(row.rating))

		for conv in convs:
			conv_msgs = [m for m in messages_by_conv.get(conv.name, ()) if m.oa_id == conv.oa_id]
			metrics, _latest = zalo_inbox._response_metrics(conv_msgs, as_of)
			sla = contact_center.evaluate_sla(
				metrics["waiting_seconds"],
				metrics["reply_status"],
				workflow.status(conv),
				settings,
			)
			frt_sec = metrics.get("first_response_seconds")
			sla_status = _frt_sla_status(frt_sec, sla.get("sla_status"), settings)
			row_owner = conv.assigned_to or None
			if row_owner:
				owner_candidates.add(row_owner)
			items.append({
				"channel": "Zalo OA",
				"conversation_id": conv.name,
				"owner": row_owner,
				"frt_minutes": flt(frt_sec / 60.0, 2) if frt_sec is not None else None,
				"sla_status": sla_status,
				"csat_rating": csat_by_conv.get(conv.name),
				"created_at": str(conv.creation) if conv.creation else None,
			})

	# 2. Email threads
	if selected_channel in (None, "Email") and frappe.has_permission("Communication", "read") and mailboxes():
		principal = (user, is_manager)
		queues = email_inbox._queue_accounts(*principal)
		comm_filters = [
			*([key, "=", val] if not isinstance(val, list) else [key, val[0], val[1]] for key, val in email_inbox._thread_filters().items()),
			*_activity_date_filters("communication_date", start, end),
		]
		thread_ids = frappe.get_all(
			COMM,
			filters=comm_filters,
			pluck=THREAD,
			distinct=True,
			limit_page_length=0,
		)
		csat_by_thread = {}
		if thread_ids and frappe.db.exists("DocType", "DoubleT Conversation CSAT") and frappe.has_permission("DoubleT Conversation CSAT", "read"):
			for row in frappe.get_list(
				"DoubleT Conversation CSAT",
				filters={"email_thread": ["in", thread_ids]},
				fields=["email_thread", "rating", "rated_at"],
				order_by="rated_at desc, creation desc",
				limit_page_length=0,
			):
				csat_by_thread.setdefault(row.email_thread, cint(row.rating))

		for tid in thread_ids:
			if not tid or not frappe.db.exists(COMM, tid):
				continue
			root = frappe.get_doc(COMM, tid)
			if root.get(THREAD) != tid or not email_inbox._allowed(root, principal, queues, "read"):
				continue
			# Determine agent owner from first non-auto-reply Sent message, or root.owner if non-system
			sent_msgs = frappe.get_all(
				COMM,
				filters={
					THREAD: tid,
					STATE: ["in", ACTIVE_STATES],
					"communication_medium": "Email",
					"sent_or_received": "Sent",
				},
				fields=["owner", HEADERS],
				order_by="communication_date asc, creation asc",
				limit_page_length=10,
			)
			thread_owner = None
			for sm in sent_msgs:
				meta = frappe.parse_json(sm.get(HEADERS) or "{}")
				if isinstance(meta, dict) and meta.get("auto_reply"):
					continue
				if sm.owner and sm.owner != "Guest":
					thread_owner = sm.owner
					break
			if not thread_owner and root.owner and root.owner not in ("Administrator", "Guest"):
				thread_owner = root.owner

			if thread_owner:
				owner_candidates.add(thread_owner)
			if effective_owner and thread_owner != effective_owner:
				continue

			sla_metrics = contact_center.email_thread_sla_metrics(tid, root.email_account, now=as_of, settings=settings)
			frt_sec = sla_metrics.get("first_response_seconds")
			sla_status = _frt_sla_status(frt_sec, sla_metrics.get("sla_status"), settings)
			items.append({
				"channel": "Email",
				"conversation_id": tid,
				"owner": thread_owner,
				"frt_minutes": flt(frt_sec / 60.0, 2) if frt_sec is not None else None,
				"sla_status": sla_status,
				"csat_rating": csat_by_thread.get(tid),
				"created_at": str(root.communication_date or root.creation) if (root.communication_date or root.creation) else None,
			})

	# Resolve owner labels
	all_owners = sorted(owner_candidates | ({effective_owner} if effective_owner else set()))
	owner_labels = {}
	if all_owners:
		for u in frappe.get_all("User", filters={"name": ["in", all_owners]}, fields=["name", "full_name"], page_length=0):
			owner_labels[u.name] = u.full_name or u.name
	for item in items:
		item["owner_label"] = owner_labels.get(item["owner"], item["owner"]) if item["owner"] else _("Unassigned")

	# Aggregate KPIs
	total_conversations = len(items)
	frt_values = [item["frt_minutes"] for item in items if item["frt_minutes"] is not None]
	avg_frt_minutes = flt(sum(frt_values) / len(frt_values), 2) if frt_values else None
	median_frt_minutes = flt(statistics.median(frt_values), 2) if frt_values else None

	sla_counts = {"on_track": 0, "warning": 0, "breached": 0}
	for item in items:
		st = item.get("sla_status")
		if st in sla_counts:
			sla_counts[st] += 1
	sla_denominator = sum(sla_counts.values())
	sla_compliant = sla_counts["on_track"] + sla_counts["warning"]
	sla_compliance_rate = flt(sla_compliant * 100.0 / sla_denominator, 2) if sla_denominator else None

	csat_distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
	csat_values = []
	for item in items:
		r = item.get("csat_rating")
		if r is not None and 1 <= cint(r) <= 5:
			csat_values.append(cint(r))
			csat_distribution[str(cint(r))] += 1
	csat_count = len(csat_values)
	avg_csat = flt(sum(csat_values) / csat_count, 2) if csat_count else None
	csat_response_rate = flt(csat_count * 100.0 / total_conversations, 2) if total_conversations else None

	# Agent breakdown
	by_agent = defaultdict(lambda: {"items": []})
	for item in items:
		key = item["owner"] or "__unassigned__"
		by_agent[key]["items"].append(item)

	agent_breakdown = []
	for key, bucket in sorted(by_agent.items(), key=lambda pair: (-len(pair[1]["items"]), pair[0])):
		b_items = bucket["items"]
		b_frts = [x["frt_minutes"] for x in b_items if x["frt_minutes"] is not None]
		b_sla_total = sum(1 for x in b_items if x.get("sla_status") in sla_counts)
		b_sla_ok = sum(1 for x in b_items if x.get("sla_status") in ("on_track", "warning"))
		b_csats = [cint(x["csat_rating"]) for x in b_items if x.get("csat_rating") is not None and 1 <= cint(x["csat_rating"]) <= 5]
		agent_breakdown.append({
			"owner": None if key == "__unassigned__" else key,
			"label": _("Unassigned") if key == "__unassigned__" else owner_labels.get(key, key),
			"conversation_count": len(b_items),
			"avg_frt_minutes": flt(sum(b_frts) / len(b_frts), 2) if b_frts else None,
			"sla_compliance_rate": flt(b_sla_ok * 100.0 / b_sla_total, 2) if b_sla_total else None,
			"avg_csat": flt(sum(b_csats) / len(b_csats), 2) if b_csats else None,
			"csat_count": len(b_csats),
		})

	owner_options = (
		[{"value": o, "label": owner_labels.get(o, o)} for o in all_owners]
		if is_manager
		else [{"value": user, "label": owner_labels.get(user, user)}]
	)

	return {
		"filters": {
			"start_date": str(start),
			"end_date": str(end),
			"channel": selected_channel or "",
			"owner": effective_owner or "",
		},
		"can_filter_owner": bool(is_manager),
		"owners": owner_options,
		"channel_options": [
			{"value": "Zalo OA", "label": "Zalo OA"},
			{"value": "Email", "label": "Email"},
		],
		"summary": {
			"total_conversations": total_conversations,
			"avg_frt_minutes": avg_frt_minutes,
			"median_frt_minutes": median_frt_minutes,
			"sla_compliance_rate": sla_compliance_rate,
			"sla_counts": sla_counts,
			"avg_csat": avg_csat,
			"csat_count": csat_count,
			"csat_distribution": csat_distribution,
			"csat_response_rate": csat_response_rate,
		},
		"agent_breakdown": agent_breakdown,
		"rows": items,
		"as_of": str(as_of),
	}


# ===== Period Comparison Report (X-08: MoM / QoQ / Previous Period) =====

COMPARISON_MODES = ("mom", "qoq", "previous_period")


def _is_month_end(day_value):
	return day_value.day == calendar.monthrange(day_value.year, day_value.month)[1]


def _shift_month(day_value, months):
	"""Shift a calendar date by `months`, clamping day to the target month's length (28/29/30/31)."""
	total_months = (day_value.year * 12 + (day_value.month - 1)) + months
	target_year, zero_based_month = divmod(total_months, 12)
	target_month = zero_based_month + 1
	max_day = calendar.monthrange(target_year, target_month)[1]
	return date(target_year, target_month, min(day_value.day, max_day))


def _quarter_bounds(day_value):
	q_start_month = ((day_value.month - 1) // 3) * 3 + 1
	q_start = date(day_value.year, q_start_month, 1)
	q_end_month = q_start_month + 2
	q_end = date(day_value.year, q_end_month, calendar.monthrange(day_value.year, q_end_month)[1])
	return q_start, q_end


def _comparison_ranges(mode, start_date=None, end_date=None, today=None):
	mode = (mode or "mom").strip().lower()
	if mode not in COMPARISON_MODES:
		frappe.throw(_("Comparison mode must be mom, qoq, or previous_period."), frappe.ValidationError)

	ref_today = getdate(today or nowdate())
	if start_date or end_date:
		curr_start, curr_end = _validated_range(start_date, end_date)
	elif mode == "mom":
		curr_start = date(ref_today.year, ref_today.month, 1)
		curr_end = date(ref_today.year, ref_today.month, calendar.monthrange(ref_today.year, ref_today.month)[1])
	elif mode == "qoq":
		curr_start, curr_end = _quarter_bounds(ref_today)
	else:
		curr_start = getdate(add_days(ref_today, -29))
		curr_end = ref_today

	if mode == "mom":
		if curr_start.day == 1 and _is_month_end(curr_end) and curr_start.year == curr_end.year and curr_start.month == curr_end.month:
			prev_start = _shift_month(curr_start, -1)
			prev_end = date(prev_start.year, prev_start.month, calendar.monthrange(prev_start.year, prev_start.month)[1])
		else:
			prev_start = _shift_month(curr_start, -1)
			prev_end = _shift_month(curr_end, -1)
	elif mode == "qoq":
		q_start, q_end = _quarter_bounds(curr_start)
		if curr_start == q_start and curr_end == q_end:
			prev_start = _shift_month(q_start, -3)
			prev_end = getdate(add_days(q_start, -1))
		else:
			prev_start = _shift_month(curr_start, -3)
			prev_end = _shift_month(curr_end, -3)
	else:
		prev_start, prev_end = _previous_period(curr_start, curr_end)
		prev_start, prev_end = getdate(prev_start), getdate(prev_end)

	return mode, curr_start, curr_end, prev_start, prev_end


def _metric_delta(current, previous):
	if current is None or previous is None:
		return {
			"current": None,
			"previous": None,
			"delta": None,
			"pct_change": None,
			"trend_label": "unavailable",
		}
	delta = flt(current - previous, 2)
	if previous == 0:
		pct_change = None
		trend_label = "new" if current > 0 else "flat"
	else:
		pct_change = round(((current - previous) / previous) * 100, 2)
		trend_label = "up" if delta > 0 else ("down" if delta < 0 else "flat")
	return {
		"current": current,
		"previous": previous,
		"delta": delta,
		"pct_change": pct_change,
		"trend_label": trend_label,
	}


def _comparison_period_snapshot(start, end, salesperson, is_manager, permissions, user):
	orders = []
	order_deals = {}
	if permissions["orders"]:
		orders = frappe.get_list(
			"DoubleT Order",
			filters=[["order_date", "between", [start, end]], ["status", "in", BOOKED_ORDER_STATUSES]],
			fields=["name", "order_date", "status", "total", "base_total", "currency", "deal", "owner"],
			order_by="order_date asc, name asc",
			limit_page_length=0,
		)
		order_deals = _deal_map({row.deal for row in orders if row.deal}, permissions["deals"])

	won_deals = _outcome_deals(start, end, "won_on") if permissions["deals"] else []
	lost_deals = _outcome_deals(start, end, "lost_on") if permissions["deals"] else []
	leads = _journey_leads(start, end) if permissions["leads"] else []

	available_owners = set()
	if is_manager:
		available_owners.update(deal.deal_owner for deal in order_deals.values() if deal.deal_owner)
		available_owners.update(deal.deal_owner for deal in won_deals + lost_deals if deal.deal_owner)
		available_owners.update(lead.lead_owner for lead in leads if lead.lead_owner)

	if salesperson:
		orders = [row for row in orders if order_deals.get(row.deal) and order_deals[row.deal].deal_owner == salesperson]
		won_deals = [deal for deal in won_deals if deal.deal_owner == salesperson]
		lost_deals = [deal for deal in lost_deals if deal.deal_owner == salesperson]
		leads = [lead for lead in leads if lead.lead_owner == salesperson]
	elif not is_manager:
		# DoubleT Order lacks row-level permission_query_conditions; scope Sales User orders strictly to accessible deals or own orders.
		orders = [
			row for row in orders
			if (row.deal and row.deal in order_deals) or (not row.deal and getattr(row, "owner", None) == user)
		]

	booked_sales = flt(sum(_base_val(order, "base_total", "total") for order in orders), 2) if permissions["orders"] else None
	order_count = len(orders) if permissions["orders"] else None
	average_order_value = flt(booked_sales / order_count, 2) if (permissions["orders"] and order_count) else (0.0 if permissions["orders"] else None)

	won_deal_value = flt(sum(_base_val(deal, "base_amount", "amount") for deal in won_deals), 2) if permissions["deals"] else None
	won_count = len(won_deals) if permissions["deals"] else None
	lost_count = len(lost_deals) if permissions["deals"] else None
	closed_count = (won_count + lost_count) if permissions["deals"] else None
	win_rate = flt(won_count * 100.0 / closed_count, 2) if (permissions["deals"] and closed_count) else (0.0 if permissions["deals"] else None)
	average_deal_value = flt(won_deal_value / won_count, 2) if (permissions["deals"] and won_count) else (0.0 if permissions["deals"] else None)

	new_leads = len(leads) if permissions["leads"] else None
	if permissions["leads"] and permissions["deals"]:
		deals_for_leads = _journey_deals_from_leads(leads) if leads else {}
		converted_leads = sum(
			1 for lead in leads
			if getattr(lead, "converted_deal", None) or deals_for_leads.get(lead.name)
		)
		lead_conversion_rate = flt(converted_leads * 100.0 / new_leads, 2) if new_leads else 0.0
	else:
		lead_conversion_rate = None

	return {
		"values": {
			"won_deal_value": won_deal_value,
			"booked_sales": booked_sales,
			"new_leads": new_leads,
			"won_deals": won_count,
			"lead_conversion_rate": lead_conversion_rate,
			"win_rate": win_rate,
			"average_order_value": average_order_value,
			"average_deal_value": average_deal_value,
		},
		"owners": available_owners,
	}


PERIOD_COMPARISON_METRICS = (
	("won_deal_value", "Won Deal Revenue", "currency"),
	("booked_sales", "Booked Sales (Orders)", "currency"),
	("new_leads", "New Leads", "int"),
	("won_deals", "Won Deals", "int"),
	("lead_conversion_rate", "Lead-to-Deal Conversion Rate (%)", "percent"),
	("win_rate", "Deal Win Rate (%)", "percent"),
	("average_order_value", "Average Order Value (AOV)", "currency"),
	("average_deal_value", "Average Won Deal Value", "currency"),
)


@frappe.whitelist()
def get_period_comparison(
	mode="mom",
	start_date=None,
	end_date=None,
	salesperson=None,
	owner=None,
	from_date=None,
	to_date=None,
):
	"""Compare core CRM KPIs across MoM, QoQ, or equal-length Previous Period (X-08)."""
	from doublet_crm.permissions import CRM_MANAGER_ROLES

	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)

	roles = set(frappe.get_roles(user))
	is_manager = user == "Administrator" or bool(roles & CRM_MANAGER_ROLES)
	permissions = {
		"leads": bool(frappe.has_permission("DoubleT Lead", "read")),
		"deals": bool(frappe.has_permission("DoubleT Deal", "read")),
		"orders": bool(frappe.has_permission("DoubleT Order", "read")),
	}
	if not any(permissions.values()):
		frappe.throw(_("You do not have permission to view period comparison reports."), frappe.PermissionError)

	requested_owner = (salesperson or owner or "").strip() or None
	if requested_owner and len(requested_owner) > 140:
		frappe.throw(_("Salesperson is invalid."), frappe.ValidationError)
	if not is_manager:
		if requested_owner and requested_owner != user:
			frappe.throw(_("You can only view your own period comparison metrics."), frappe.PermissionError)
		effective_owner = None
	else:
		effective_owner = requested_owner

	mode, curr_start, curr_end, prev_start, prev_end = _comparison_ranges(
		mode, start_date or from_date, end_date or to_date
	)

	current_snap = _comparison_period_snapshot(curr_start, curr_end, effective_owner, is_manager, permissions, user)
	previous_snap = _comparison_period_snapshot(prev_start, prev_end, effective_owner, is_manager, permissions, user)

	metrics = {}
	rows = []
	for key, label, value_type in PERIOD_COMPARISON_METRICS:
		delta_row = _metric_delta(current_snap["values"].get(key), previous_snap["values"].get(key))
		metrics[key] = delta_row
		rows.append({
			"key": key,
			"label": label,
			"value_type": value_type,
			**delta_row,
		})

	owner_set = set(current_snap["owners"]) | set(previous_snap["owners"])
	if effective_owner:
		owner_set.add(effective_owner)
	if is_manager:
		salespeople = [{"value": item, "label": item} for item in sorted(owner_set)]
	else:
		salespeople = [{"value": user, "label": user}]

	mode_labels = {
		"mom": _("Month over Month (MoM)"),
		"qoq": _("Quarter over Quarter (QoQ)"),
		"previous_period": _("Previous Period"),
	}

	return {
		"mode": mode,
		"mode_label": mode_labels[mode],
		"current_period": {"start_date": str(curr_start), "end_date": str(curr_end)},
		"previous_period": {"start_date": str(prev_start), "end_date": str(prev_end)},
		"filters": {
			"mode": mode,
			"start_date": str(curr_start),
			"end_date": str(curr_end),
			"salesperson": requested_owner or ("" if is_manager else user),
		},
		"permissions": permissions,
		"can_filter_owner": bool(is_manager),
		"salespeople": salespeople,
		"currency": get_base_currency(),
		"metrics": metrics,
		"rows": rows,
	}


def _marketing_filter_orders_by_owner(orders, effective_owner, can_read_deals):
	"""Strictly scope DoubleT Order rows to orders owned by or linked to deals owned by effective_owner."""
	if not effective_owner:
		return orders
	deal_names = sorted({o.get("deal") for o in orders if o.get("deal")})
	deal_owners = {}
	if deal_names and can_read_deals:
		for row in frappe.get_list(
			"DoubleT Deal",
			filters={"name": ["in", deal_names]},
			fields=["name", "deal_owner"],
			page_length=0,
		):
			deal_owners[row.name] = row.deal_owner
	return [
		o
		for o in orders
		if (o.get("deal") and deal_owners.get(o.get("deal")) == effective_owner)
		or (not o.get("deal") and o.get("owner") == effective_owner)
	]


def _marketing_safe_labels(orders):
	"""Resolve permission-scoped Company/Contact display labels for recent orders."""
	company_names = sorted({o.company for o in orders if o.company})
	contact_names = sorted({o.contact for o in orders if o.contact})
	company_labels = {}
	contact_labels = {}
	if company_names and frappe.has_permission("DoubleT Company", "read"):
		for c in frappe.get_list(
			"DoubleT Company",
			filters={"name": ["in", company_names]},
			fields=["name", "company_name"],
			page_length=0,
		):
			company_labels[c.name] = c.company_name or c.name
	if contact_names and frappe.has_permission("DoubleT Contact", "read"):
		for c in frappe.get_list(
			"DoubleT Contact",
			filters={"name": ["in", contact_names]},
			fields=["name", "first_name", "last_name"],
			page_length=0,
		):
			contact_labels[c.name] = " ".join(filter(None, [c.first_name, c.last_name])) or c.name
	return company_labels, contact_labels


def _marketing_source_distribution(leads, deals, orders, field_key, normalize_fn, base_amount_fn, safe_pct_fn, precision):
	buckets = defaultdict(lambda: {"lead_count": 0, "deal_count": 0, "order_count": 0, "revenue": 0.0})
	for row in leads:
		val = normalize_fn(row.get(field_key)) if normalize_fn else (row.get(field_key) or "").strip()
		buckets[val or "unknown"]["lead_count"] += 1
	for row in deals:
		val = normalize_fn(row.get(field_key)) if normalize_fn else (row.get(field_key) or "").strip()
		buckets[val or "unknown"]["deal_count"] += 1
	for row in orders:
		val = normalize_fn(row.get(field_key)) if normalize_fn else (row.get(field_key) or "").strip()
		buckets[val or "unknown"]["order_count"] += 1
		buckets[val or "unknown"]["revenue"] += base_amount_fn(row, "base_total", "total")

	total_leads = sum(b["lead_count"] for b in buckets.values())
	total_revenue = flt(sum(b["revenue"] for b in buckets.values()), precision)
	rows = []
	for key, b in sorted(buckets.items(), key=lambda kv: (-kv[1]["revenue"], -kv[1]["lead_count"], kv[0])):
		rev = flt(b["revenue"], precision)
		rows.append({
			"key": key,
			"lead_count": b["lead_count"],
			"deal_count": b["deal_count"],
			"order_count": b["order_count"],
			"revenue": rev,
			"lead_share_percent": safe_pct_fn(b["lead_count"], total_leads),
			"revenue_share_percent": safe_pct_fn(rev, total_revenue),
		})
	return rows


@frappe.whitelist(methods=["GET", "POST"])
def get_marketing_roi_journey(
	start_date=None,
	end_date=None,
	from_date=None,
	to_date=None,
	owner=None,
	salesperson=None,
	campaign=None,
	status=None,
	source=None,
	utm_source=None,
	utm_medium=None,
	group_by="source_medium",
	journey_stage=None,
	customer_segment=None,
):
	"""Combined permission-scoped Marketing ROI, UTM Attribution, and Customer Journey report.

	Reuses doublet_crm.api.marketing directly for company-wide manager views when no
	owner/source override is applied, and strictly enforces owner RBAC on Leads, Deals,
	and Orders for Sales User / owner-filtered queries.
	"""
	from doublet_crm.api import marketing as mkt

	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)

	permissions = {
		"campaigns": bool(frappe.has_permission("DoubleT Campaign", "read")),
		"leads": bool(frappe.has_permission("DoubleT Lead", "read")),
		"deals": bool(frappe.has_permission("DoubleT Deal", "read")),
		"orders": bool(frappe.has_permission("DoubleT Order", "read")),
	}
	if not any(permissions.values()):
		frappe.throw(_("You do not have permission to view marketing reports."), frappe.PermissionError)

	start, end = _validated_range(start_date or from_date, end_date or to_date)
	roles = set(frappe.get_roles(user))
	is_manager = user == "Administrator" or bool(roles & CRM_MANAGER_ROLES)

	requested_owner = (owner or salesperson or "").strip() or None
	if requested_owner and len(requested_owner) > 140:
		frappe.throw(_("Owner filter is invalid."), frappe.ValidationError)
	if not is_manager:
		if requested_owner and requested_owner != user:
			frappe.throw(_("You can only view your own marketing report data."), frappe.PermissionError)
		effective_owner = user
	else:
		effective_owner = requested_owner

	mode = (group_by or "source_medium").strip() or "source_medium"
	if mode not in {"source_medium", "utm_source", "utm_medium", "source"}:
		frappe.throw(_("Invalid group_by option."), frappe.ValidationError)

	campaign_filter = (campaign or "").strip() or None
	status_filter = (status or "").strip() or None
	source_filter = (source or "").strip() or None
	utm_src = mkt.normalize_utm_value(utm_source) or None
	utm_med = mkt.normalize_utm_value(utm_medium) or None
	stage_filter = (journey_stage or "").strip() or None
	segment_filter = (customer_segment or "").strip() or None

	base_curr = get_base_currency()
	precision = get_currency_precision(base_curr)
	dt_range = [f"{start} 00:00:00", f"{end} 23:59:59"]
	date_range = [str(start), str(end)]

	# Collect scoped Leads / Deals / Orders once for source distribution, owner options, and owner-scoped aggregations
	lead_filters_base = {"creation": ["between", dt_range]}
	if effective_owner:
		lead_filters_base["lead_owner"] = effective_owner
	if campaign_filter:
		lead_filters_base["campaign"] = campaign_filter
	if source_filter:
		lead_filters_base["source"] = source_filter
	if utm_src:
		lead_filters_base["utm_source"] = utm_src
	if utm_med:
		lead_filters_base["utm_medium"] = utm_med

	scoped_leads = (
		frappe.get_list(
			"DoubleT Lead",
			filters=lead_filters_base,
			fields=["name", "lead_owner", "campaign", "source", "utm_source", "utm_medium"],
			page_length=0,
		)
		if permissions["leads"]
		else []
	)

	won_stages = (
		set(frappe.db.get_all("DoubleT Deal Stage", filters={"stage_type": "WON"}, pluck="name"))
		if permissions["deals"]
		else set()
	)
	deal_filters_base = {"creation": ["between", dt_range]}
	if effective_owner:
		deal_filters_base["deal_owner"] = effective_owner
	if campaign_filter:
		deal_filters_base["campaign"] = campaign_filter
	if source_filter:
		deal_filters_base["source"] = source_filter
	if utm_src:
		deal_filters_base["utm_source"] = utm_src
	if utm_med:
		deal_filters_base["utm_medium"] = utm_med

	scoped_deals = (
		frappe.get_list(
			"DoubleT Deal",
			filters=deal_filters_base,
			fields=["name", "deal_owner", "stage", "campaign", "source", "utm_source", "utm_medium"],
			page_length=0,
		)
		if permissions["deals"]
		else []
	)

	order_filters_base = {
		"status": ["in", list(mkt.BOOKED_ORDER_STATUSES)],
		"order_date": ["between", date_range],
	}
	if campaign_filter:
		order_filters_base["campaign"] = campaign_filter
	if source_filter:
		order_filters_base["source"] = source_filter
	if utm_src:
		order_filters_base["utm_source"] = utm_src
	if utm_med:
		order_filters_base["utm_medium"] = utm_med

	scoped_orders = (
		frappe.get_list(
			"DoubleT Order",
			filters=order_filters_base,
			fields=[
				"name",
				"order_date",
				"customer_type",
				"company",
				"contact",
				"deal",
				"owner",
				"source",
				"utm_source",
				"utm_medium",
				"campaign",
				"customer_segment_snapshot",
				"journey_stage",
				"base_total",
				"total",
			],
			order_by="order_date desc, creation desc, name desc",
			page_length=0,
		)
		if permissions["orders"]
		else []
	)
	scoped_orders = _marketing_filter_orders_by_owner(scoped_orders, effective_owner, permissions["deals"])

	# Filter options (owners, sources, campaigns)
	owner_set = set()
	if is_manager:
		if permissions["leads"]:
			owner_set.update(
				x for x in frappe.get_list("DoubleT Lead", filters={"creation": ["between", dt_range]}, pluck="lead_owner", page_length=0) if x
			)
		if permissions["deals"]:
			owner_set.update(
				x for x in frappe.get_list("DoubleT Deal", filters={"creation": ["between", dt_range]}, pluck="deal_owner", page_length=0) if x
			)
		if effective_owner:
			owner_set.add(effective_owner)
		salespeople = [{"value": item, "label": item} for item in sorted(owner_set)]
	else:
		salespeople = [{"value": user, "label": user}]

	all_campaign_rows = (
		frappe.get_list(
			"DoubleT Campaign",
			fields=["name", "campaign_name", "status"],
			order_by="modified desc, name desc",
			page_length=0,
		)
		if permissions["campaigns"]
		else []
	)
	campaign_options = [
		{"value": c.name, "label": c.campaign_name or c.name, "status": c.status or ""}
		for c in all_campaign_rows
	]
	source_set = {
		(row.get("source") or "").strip()
		for row in (scoped_leads + scoped_deals + scoped_orders)
		if (row.get("source") or "").strip()
	}
	if source_filter:
		source_set.add(source_filter)
	available_sources = [{"value": s, "label": s} for s in sorted(source_set)]

	# Use Tuyền's canonical marketing endpoints directly for global manager views without extra owner/source filters
	use_canonical_api = is_manager and not effective_owner and not source_filter

	if use_canonical_api:
		campaign_roi = (
			mkt.get_campaign_roi_report(
				start_date=str(start),
				end_date=str(end),
				campaign=campaign_filter,
				status=status_filter,
				utm_source=utm_src,
				utm_medium=utm_med,
			)
			if permissions["campaigns"]
			else {"currency": base_curr, "summary": {}, "rows": []}
		)
		utm_attribution = mkt.get_utm_attribution_report(
			start_date=str(start),
			end_date=str(end),
			group_by=mode,
			campaign=campaign_filter,
		)
		customer_journey = (
			mkt.get_customer_journey_report(
				start_date=str(start),
				end_date=str(end),
				journey_stage=stage_filter,
				customer_segment=segment_filter,
				utm_source=utm_src,
				campaign=campaign_filter,
			)
			if permissions["orders"]
			else {"currency": base_curr, "summary": {}, "stages": [], "by_segment": [], "recent_orders": []}
		)
	else:
		# 1. Campaign ROI (owner/source-scoped)
		camp_filters = {}
		if campaign_filter:
			camp_filters["name"] = campaign_filter
		if status_filter:
			camp_filters["status"] = status_filter
		campaigns = (
			frappe.get_list(
				"DoubleT Campaign",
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
			if permissions["campaigns"]
			else []
		)
		camp_buckets = {
			c["name"]: {"lead_count": 0, "deal_count": 0, "won_deal_count": 0, "order_count": 0, "revenue": 0.0}
			for c in campaigns
		}
		for row in scoped_leads:
			if row.campaign in camp_buckets:
				camp_buckets[row.campaign]["lead_count"] += 1
		for row in scoped_deals:
			if row.campaign in camp_buckets:
				camp_buckets[row.campaign]["deal_count"] += 1
				if row.stage in won_stages:
					camp_buckets[row.campaign]["won_deal_count"] += 1
		for row in scoped_orders:
			if row.campaign in camp_buckets:
				camp_buckets[row.campaign]["order_count"] += 1
				camp_buckets[row.campaign]["revenue"] += mkt._base_amount(row, "base_total", "total")

		camp_rows = []
		tot_budget = tot_actual = tot_effective = tot_rev = 0.0
		tot_leads = tot_deals = tot_orders = 0
		for c in campaigns:
			b = camp_buckets[c["name"]]
			budget = mkt._base_amount(c, "base_budget", "budget")
			actual = mkt._base_amount(c, "base_actual_cost", "actual_cost")
			if actual > 0:
				effective, cost_source = actual, "actual_cost"
			elif budget > 0:
				effective, cost_source = budget, "budget"
			else:
				effective, cost_source = 0.0, "none"
			rev = flt(b["revenue"], precision)
			tot_budget += budget
			tot_actual += actual
			tot_effective += effective
			tot_rev += rev
			tot_leads += b["lead_count"]
			tot_deals += b["deal_count"]
			tot_orders += b["order_count"]
			camp_rows.append({
				"campaign": c["name"],
				"campaign_name": c.get("campaign_name") or c["name"],
				"campaign_code": c.get("campaign_code") or "",
				"status": c.get("status") or "",
				"start_date": str(c.get("start_date") or ""),
				"end_date": str(c.get("end_date") or ""),
				"budget": budget,
				"actual_cost": actual,
				"effective_cost": effective,
				"cost_source": cost_source,
				"lead_count": b["lead_count"],
				"deal_count": b["deal_count"],
				"won_deal_count": b["won_deal_count"],
				"order_count": b["order_count"],
				"revenue": rev,
				"roas": mkt._safe_div(rev, effective),
				"roi_percent": mkt._safe_pct(rev - effective, effective),
				"cpl": mkt._safe_div(effective, b["lead_count"]) if effective > 0 else None,
				"cac": mkt._safe_div(effective, b["order_count"]) if effective > 0 else None,
			})
		campaign_roi = {
			"currency": base_curr,
			"summary": {
				"campaign_count": len(camp_rows),
				"total_budget": flt(tot_budget, precision),
				"total_actual_cost": flt(tot_actual, precision),
				"total_effective_cost": flt(tot_effective, precision),
				"total_leads": tot_leads,
				"total_deals": tot_deals,
				"total_orders": tot_orders,
				"total_revenue": flt(tot_rev, precision),
				"overall_roas": mkt._safe_div(tot_rev, tot_effective),
				"overall_roi_percent": mkt._safe_pct(tot_rev - tot_effective, tot_effective),
				"overall_cpl": mkt._safe_div(tot_effective, tot_leads) if tot_effective > 0 else None,
				"overall_cac": mkt._safe_div(tot_effective, tot_orders) if tot_effective > 0 else None,
			},
			"rows": camp_rows,
		}

		# 2. UTM Attribution (owner/source-scoped)
		def _utm_key(row):
			u_src = mkt.normalize_utm_value(row.get("utm_source")) or "unknown"
			u_med = mkt.normalize_utm_value(row.get("utm_medium")) or "unknown"
			if mode == "utm_source":
				return u_src, u_src, None
			if mode == "utm_medium":
				return u_med, None, u_med
			if mode == "source":
				return (row.get("source") or "").strip() or "unknown", None, None
			return f"{u_src} / {u_med}", u_src, u_med

		utm_buckets = defaultdict(lambda: {
			"utm_source": None,
			"utm_medium": None,
			"lead_count": 0,
			"deal_count": 0,
			"order_count": 0,
			"revenue": 0.0,
		})
		for row in scoped_leads:
			k, u_src_k, u_med_k = _utm_key(row)
			utm_buckets[k]["utm_source"] = u_src_k
			utm_buckets[k]["utm_medium"] = u_med_k
			utm_buckets[k]["lead_count"] += 1
		for row in scoped_deals:
			k, u_src_k, u_med_k = _utm_key(row)
			utm_buckets[k]["utm_source"] = u_src_k
			utm_buckets[k]["utm_medium"] = u_med_k
			utm_buckets[k]["deal_count"] += 1
		for row in scoped_orders:
			k, u_src_k, u_med_k = _utm_key(row)
			utm_buckets[k]["utm_source"] = u_src_k
			utm_buckets[k]["utm_medium"] = u_med_k
			utm_buckets[k]["order_count"] += 1
			utm_buckets[k]["revenue"] += mkt._base_amount(row, "base_total", "total")

		u_tot_leads = sum(b["lead_count"] for b in utm_buckets.values())
		u_tot_deals = sum(b["deal_count"] for b in utm_buckets.values())
		u_tot_orders = sum(b["order_count"] for b in utm_buckets.values())
		u_tot_rev = flt(sum(b["revenue"] for b in utm_buckets.values()), precision)
		utm_rows = []
		for k, b in sorted(utm_buckets.items(), key=lambda kv: (-kv[1]["revenue"], -kv[1]["order_count"], kv[0])):
			rev = flt(b["revenue"], precision)
			utm_rows.append({
				"key": k,
				"utm_source": b["utm_source"],
				"utm_medium": b["utm_medium"],
				"lead_count": b["lead_count"],
				"deal_count": b["deal_count"],
				"order_count": b["order_count"],
				"revenue": rev,
				"revenue_share_percent": mkt._safe_pct(rev, u_tot_rev),
				"lead_to_deal_rate": mkt._safe_pct(b["deal_count"], b["lead_count"]),
				"deal_to_order_rate": mkt._safe_pct(b["order_count"], b["deal_count"]),
				"avg_order_value": mkt._safe_div(rev, b["order_count"]),
			})
		utm_attribution = {
			"currency": base_curr,
			"summary": {
				"total_leads": u_tot_leads,
				"total_deals": u_tot_deals,
				"total_orders": u_tot_orders,
				"total_revenue": u_tot_rev,
				"lead_to_order_rate": mkt._safe_pct(u_tot_orders, u_tot_leads),
			},
			"rows": utm_rows,
		}

		# 3. Customer Journey (owner/source-scoped)
		journey_orders = [
			o
			for o in scoped_orders
			if (not stage_filter or (o.get("journey_stage") or "Acquisition") == stage_filter)
			and (not segment_filter or (o.get("customer_segment_snapshot") or "Retail") == segment_filter)
		]
		stage_buckets = {
			s: {"order_count": 0, "customers": set(), "revenue": 0.0}
			for s in mkt.VALID_JOURNEY_STAGES
		}
		segment_buckets = {
			"Retail": {"order_count": 0, "revenue": 0.0, "Acquisition": 0, "Retention": 0, "Development": 0},
			"Wholesale": {"order_count": 0, "revenue": 0.0, "Acquisition": 0, "Retention": 0, "Development": 0},
		}
		all_customers = set()
		j_tot_rev = 0.0
		for row in journey_orders:
			stage = (row.get("journey_stage") or "").strip()
			if stage not in stage_buckets:
				stage = "Acquisition"
			seg = (row.get("customer_segment_snapshot") or "").strip()
			if seg not in segment_buckets:
				seg = "Retail"
			ckey = f"COMPANY:{row.company}" if row.customer_type == "COMPANY" and row.company else f"PERSONAL:{row.contact or row.name}"
			rev = mkt._base_amount(row, "base_total", "total")
			j_tot_rev += rev
			all_customers.add(ckey)
			stage_buckets[stage]["order_count"] += 1
			stage_buckets[stage]["customers"].add(ckey)
			stage_buckets[stage]["revenue"] += rev
			segment_buckets[seg]["order_count"] += 1
			segment_buckets[seg]["revenue"] += rev
			segment_buckets[seg][stage] += 1

		j_tot_orders = len(journey_orders)
		j_tot_rev = flt(j_tot_rev, precision)
		repeat_orders = stage_buckets["Retention"]["order_count"] + stage_buckets["Development"]["order_count"]
		top_orders = journey_orders[: mkt.RECENT_ORDER_LIMIT]
		company_labels, contact_labels = _marketing_safe_labels(top_orders)
		recent_orders = []
		for o in top_orders:
			if o.customer_type == "COMPANY" and o.company:
				label = company_labels.get(o.company) or _("Restricted company")
			elif o.contact:
				label = contact_labels.get(o.contact) or _("Restricted contact")
			else:
				label = ""
			recent_orders.append({
				"name": o.name,
				"order_date": str(o.order_date or ""),
				"customer_type": o.customer_type,
				"company": o.company,
				"contact": o.contact,
				"customer_label": label,
				"customer_segment": (o.get("customer_segment_snapshot") or "Retail"),
				"journey_stage": (o.get("journey_stage") or "Acquisition"),
				"utm_source": o.get("utm_source"),
				"utm_medium": o.get("utm_medium"),
				"campaign": o.get("campaign"),
				"base_total": mkt._base_amount(o, "base_total", "total"),
			})

		customer_journey = {
			"currency": base_curr,
			"summary": {
				"total_orders": j_tot_orders,
				"total_revenue": j_tot_rev,
				"unique_customers": len(all_customers),
				"acquisition_orders": stage_buckets["Acquisition"]["order_count"],
				"retention_orders": stage_buckets["Retention"]["order_count"],
				"development_orders": stage_buckets["Development"]["order_count"],
				"repeat_order_rate": mkt._safe_pct(repeat_orders, j_tot_orders),
			},
			"stages": [
				{
					"journey_stage": s,
					"order_count": stage_buckets[s]["order_count"],
					"unique_customers": len(stage_buckets[s]["customers"]),
					"revenue": flt(stage_buckets[s]["revenue"], precision),
					"order_share_percent": mkt._safe_pct(stage_buckets[s]["order_count"], j_tot_orders),
					"revenue_share_percent": mkt._safe_pct(stage_buckets[s]["revenue"], j_tot_rev),
					"avg_order_value": mkt._safe_div(stage_buckets[s]["revenue"], stage_buckets[s]["order_count"]),
				}
				for s in mkt.VALID_JOURNEY_STAGES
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

	# Compact distributions by source / utm_source / utm_medium from the same scoped dataset
	source_distributions = {
		"source": _marketing_source_distribution(
			scoped_leads, scoped_deals, scoped_orders, "source", None, mkt._base_amount, mkt._safe_pct, precision
		),
		"utm_source": _marketing_source_distribution(
			scoped_leads, scoped_deals, scoped_orders, "utm_source", mkt.normalize_utm_value, mkt._base_amount, mkt._safe_pct, precision
		),
		"utm_medium": _marketing_source_distribution(
			scoped_leads, scoped_deals, scoped_orders, "utm_medium", mkt.normalize_utm_value, mkt._base_amount, mkt._safe_pct, precision
		),
	}

	return {
		"filters": {
			"start_date": str(start),
			"end_date": str(end),
			"owner": requested_owner or ("" if is_manager else user),
			"campaign": campaign_filter,
			"status": status_filter,
			"source": source_filter,
			"utm_source": utm_src,
			"utm_medium": utm_med,
			"group_by": mode,
			"journey_stage": stage_filter,
			"customer_segment": segment_filter,
		},
		"currency": base_curr,
		"can_filter_owner": bool(is_manager),
		"salespeople": salespeople,
		"permissions": permissions,
		"sources": available_sources,
		"campaigns": campaign_options,
		"canonical_api_used": use_canonical_api,
		"campaign_roi": {
			"summary": campaign_roi.get("summary") or {},
			"rows": campaign_roi.get("rows") or [],
		},
		"utm_attribution": {
			"summary": utm_attribution.get("summary") or {},
			"rows": utm_attribution.get("rows") or [],
		},
		"customer_journey": {
			"summary": customer_journey.get("summary") or {},
			"stages": customer_journey.get("stages") or [],
			"by_segment": customer_journey.get("by_segment") or [],
			"recent_orders": customer_journey.get("recent_orders") or [],
		},
		"source_distributions": source_distributions,
	}
