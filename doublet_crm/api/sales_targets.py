"""Permission-scoped Sales Target API & progress calculation (X-02)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt, getdate

from doublet_crm import reports
from doublet_crm.api.team_scope import resolve_team_region_filter_owners
from doublet_crm.currency import get_base_currency
from doublet_crm.doublet_crm.doctype.doublet_sales_target.doublet_sales_target import (
	ELIGIBLE_SALESPERSON_ROLES,
	VALID_PERIOD_TYPES,
	VALID_TARGET_METRICS,
	build_target_key,
	compute_period_bounds,
)
from doublet_crm.permissions import get_team_scope, is_team_scope_enabled

MANAGER_ROLES = {"Administrator", "System Manager", "Sales Manager"}


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & MANAGER_ROLES)


def _require_manager():
	_require_authenticated_user()
	if not _is_manager():
		frappe.throw(_("Only Sales Manager or System Manager can manage Sales Targets."), frappe.PermissionError)


def sales_target_permission_query(user=None, doctype=None):
	user = user or frappe.session.user
	if _is_manager(user):
		return ""
	if "Sales User" in frappe.get_roles(user):
		if is_team_scope_enabled():
			scope = get_team_scope(user)
			if scope.get("is_team_manager") and scope.get("scoped_users"):
				escaped_users = ", ".join(frappe.db.escape(u, percent=False) for u in sorted(scope["scoped_users"]))
				return f"`tabDoubleT Sales Target`.`salesperson` in ({escaped_users})"
		escaped = frappe.db.escape(user, percent=False)
		return f"`tabDoubleT Sales Target`.`salesperson` = {escaped}"
	return "1=0"


def sales_target_has_permission(doc, user=None, ptype=None, debug=False):
	user = user or frappe.session.user
	if _is_manager(user):
		return None
	if "Sales User" not in frappe.get_roles(user):
		return False
	if ptype in {"create", "write", "delete"}:
		return False
	if is_team_scope_enabled():
		scope = get_team_scope(user)
		if scope.get("is_team_manager") and doc.salesperson in scope.get("scoped_users", ()):
			return True
	return doc.salesperson == user


def _user_labels(usernames):
	names = [u for u in set(usernames or []) if u]
	if not names:
		return {}
	rows = frappe.get_all(
		"User",
		filters={"name": ["in", names]},
		fields=["name", "full_name"],
		limit_page_length=len(names),
	)
	return {row.name: cstr(row.full_name).strip() or row.name for row in rows}


def _list_eligible_salespeople():
	if not _is_manager():
		user = frappe.session.user
		if is_team_scope_enabled():
			scope = get_team_scope(user)
			if scope.get("is_team_manager") and scope.get("scoped_users"):
				labels = _user_labels(scope["scoped_users"])
				return [
					{"value": u, "label": labels.get(u, u)}
					for u in sorted(scope["scoped_users"], key=lambda x: (labels.get(x, x).lower(), x))
				]
		full_name = frappe.db.get_value("User", user, "full_name") or user
		return [{"value": user, "label": cstr(full_name).strip() or user}]

	users = frappe.get_all(
		"User",
		filters={"enabled": 1, "user_type": "System User", "name": ["not in", ["Guest"]]},
		fields=["name", "full_name"],
		order_by="full_name asc, name asc",
		limit_page_length=200,
	)
	options = []
	for user in users:
		roles = set(frappe.get_roles(user.name))
		if roles & ELIGIBLE_SALESPERSON_ROLES:
			options.append({
				"value": user.name,
				"label": cstr(user.full_name).strip() or user.name,
			})
	return options


def _serialize_target(doc, labels):
	return {
		"name": doc.name,
		"salesperson": doc.salesperson,
		"salesperson_label": labels.get(doc.salesperson, doc.salesperson),
		"period_type": doc.period_type,
		"year": cint(doc.year),
		"period_no": cint(doc.period_no),
		"period_start": str(doc.period_start),
		"period_end": str(doc.period_end),
		"target_metric": doc.target_metric,
		"target_amount": flt(doc.target_amount, 2),
		"currency": doc.currency or get_base_currency(),
		"target_deal_count": cint(doc.target_deal_count),
		"is_active": cint(doc.is_active),
		"notes": cstr(doc.notes).strip(),
	}


def _period_filters(period_type=None, year=None, period_no=None, salesperson=None, target_metric=None, include_inactive=0, team=None, region=None):
	filters = {}
	if period_type:
		if period_type not in VALID_PERIOD_TYPES:
			frappe.throw(_("Invalid Period Type."), frappe.ValidationError)
		filters["period_type"] = period_type
	if year not in (None, ""):
		filters["year"] = cint(year)
	if period_no not in (None, ""):
		filters["period_no"] = cint(period_no)
	if target_metric:
		if target_metric not in VALID_TARGET_METRICS:
			frappe.throw(_("Invalid Target Metric."), frappe.ValidationError)
		filters["target_metric"] = target_metric
	if not cint(include_inactive):
		filters["is_active"] = 1

	req_salesperson = cstr(salesperson).strip() or None
	if not _is_manager():
		scope = get_team_scope(frappe.session.user) if is_team_scope_enabled() else {"is_team_manager": False, "scoped_users": frozenset()}
		if scope.get("is_team_manager"):
			allowed = set(scope.get("scoped_users") or ())
			if req_salesperson:
				if req_salesperson not in allowed:
					frappe.throw(_("You do not have permission to view targets outside your team."), frappe.PermissionError)
				filters["salesperson"] = req_salesperson
			else:
				filters["salesperson"] = ["in", sorted(allowed) or ["__none__"]]
		else:
			filters["salesperson"] = frappe.session.user
	elif req_salesperson:
		filters["salesperson"] = req_salesperson

	team_owners = resolve_team_region_filter_owners(team=team, region=region)
	if team_owners is not None:
		team_set = set(team_owners)
		current = filters.get("salesperson")
		if isinstance(current, str):
			filters["salesperson"] = current if current in team_set else ["in", ["__none__"]]
		elif isinstance(current, list) and len(current) == 2 and current[0] == "in":
			intersection = sorted(set(current[1]) & team_set)
			filters["salesperson"] = ["in", intersection or ["__none__"]]
		else:
			filters["salesperson"] = ["in", sorted(team_set) or ["__none__"]]
	return filters


@frappe.whitelist(methods=["GET", "POST"])
def get_sales_targets(
	period_type=None,
	year=None,
	period_no=None,
	salesperson=None,
	target_metric=None,
	include_inactive=0,
	team=None,
	region=None,
):
	_require_authenticated_user()
	frappe.has_permission("DoubleT Sales Target", "read", throw=True)
	filters = _period_filters(period_type, year, period_no, salesperson, target_metric, include_inactive, team=team, region=region)
	rows = frappe.get_list(
		"DoubleT Sales Target",
		filters=filters,
		fields=[
			"name", "salesperson", "period_type", "year", "period_no",
			"period_start", "period_end", "target_metric", "target_amount",
			"currency", "target_deal_count", "is_active", "notes",
		],
		order_by="year desc, period_no desc, salesperson asc",
		limit_page_length=500,
	)
	labels = _user_labels([r.salesperson for r in rows])
	return {
		"can_manage": _is_manager(),
		"currency": get_base_currency(),
		"salespeople": _list_eligible_salespeople(),
		"targets": [_serialize_target(r, labels) for r in rows],
	}


@frappe.whitelist(methods=["POST"])
def save_sales_target(payload=None):
	_require_manager()
	data = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	if not isinstance(data, dict):
		frappe.throw(_("Target payload must be an object."), frappe.ValidationError)

	name = cstr(data.get("name")).strip()
	if name:
		doc = frappe.get_doc("DoubleT Sales Target", name)
		doc.check_permission("write")
	else:
		frappe.has_permission("DoubleT Sales Target", "create", throw=True)
		doc = frappe.new_doc("DoubleT Sales Target")

	doc.salesperson = cstr(data.get("salesperson")).strip()
	doc.period_type = cstr(data.get("period_type")).strip() or "Monthly"
	doc.year = cint(data.get("year"))
	doc.period_no = cint(data.get("period_no"))
	doc.target_metric = cstr(data.get("target_metric")).strip() or "Won Deal Value"
	doc.target_amount = flt(data.get("target_amount"), 2)
	doc.target_deal_count = cint(data.get("target_deal_count"))
	doc.is_active = 1 if cint(data.get("is_active", 1)) else 0
	doc.notes = cstr(data.get("notes")).strip() or None

	expected_key = build_target_key(
		doc.salesperson, doc.period_type, doc.year, doc.period_no, doc.target_metric
	)
	duplicate = frappe.db.get_value(
		"DoubleT Sales Target",
		{"target_key": expected_key, "name": ["!=", doc.name or ""]},
		"name",
	)
	if duplicate:
		frappe.throw(
			_("A Sales Target already exists for this salesperson, period, and metric."),
			frappe.DuplicateEntryError,
		)

	doc.save()
	labels = _user_labels([doc.salesperson])
	return {
		"target": _serialize_target(doc, labels),
	}


@frappe.whitelist(methods=["POST"])
def delete_sales_target(name):
	_require_manager()
	target_name = cstr(name).strip()
	if not target_name:
		frappe.throw(_("Sales Target name is required."), frappe.ValidationError)
	doc = frappe.get_doc("DoubleT Sales Target", target_name)
	doc.check_permission("delete")
	frappe.delete_doc("DoubleT Sales Target", doc.name)
	return {"deleted": target_name}


def _progress_status(actual, target_amount, restricted):
	if restricted or actual is None:
		return "Unavailable"
	if target_amount <= 0:
		return "Unavailable"
	pct = (actual / target_amount) * 100.0
	if pct >= 100.0:
		return "Achieved"
	if pct >= 70.0:
		return "On Track"
	return "At Risk"


@frappe.whitelist(methods=["GET", "POST"])
def get_sales_target_progress(
	period_type="Monthly",
	year=None,
	period_no=None,
	salesperson=None,
	target_metric=None,
	include_drilldown=0,
	team=None,
	region=None,
):
	_require_authenticated_user()
	frappe.has_permission("DoubleT Sales Target", "read", throw=True)

	today = getdate()
	resolved_type = cstr(period_type).strip() or "Monthly"
	resolved_year = cint(year) if year not in (None, "") else today.year
	if period_no not in (None, ""):
		resolved_period_no = cint(period_no)
	elif resolved_type == "Monthly":
		resolved_period_no = today.month
	elif resolved_type == "Quarterly":
		resolved_period_no = ((today.month - 1) // 3) + 1
	else:
		resolved_period_no = 1

	period_start, period_end = compute_period_bounds(resolved_type, resolved_year, resolved_period_no)
	filters = _period_filters(
		resolved_type, resolved_year, resolved_period_no, salesperson, target_metric, include_inactive=0, team=team, region=region
	)
	target_rows = frappe.get_list(
		"DoubleT Sales Target",
		filters=filters,
		fields=[
			"name", "salesperson", "period_type", "year", "period_no",
			"period_start", "period_end", "target_metric", "target_amount",
			"currency", "target_deal_count", "is_active", "notes",
		],
		order_by="salesperson asc, target_metric asc",
		limit_page_length=500,
	)

	can_read_deals = bool(frappe.has_permission("DoubleT Deal", "read"))
	can_read_orders = bool(frappe.has_permission("DoubleT Order", "read"))

	metrics_needed = {row.target_metric for row in target_rows}
	if not metrics_needed and target_metric in VALID_TARGET_METRICS:
		metrics_needed.add(target_metric)

	won_by_owner = {}
	won_rows_by_owner = {}
	if "Won Deal Value" in metrics_needed and can_read_deals:
		won_deals = reports._outcome_deals(period_start, period_end, "won_on")
		for deal in won_deals:
			owner = deal.deal_owner or ""
			val = reports._base_val(deal, "base_amount", "amount")
			won_by_owner[owner] = won_by_owner.get(owner, 0.0) + val
			won_rows_by_owner.setdefault(owner, []).append(reports._deal_row(deal, "won_on"))

	booked_by_owner = {}
	booked_rows_by_owner = {}
	if "Booked Sales" in metrics_needed and can_read_orders:
		orders = reports._orders_for_period(period_start, period_end)
		deal_map = reports._deal_map({row.deal for row in orders if row.deal}, can_read_deals)
		for order in orders:
			owner = reports._owner_key(order, deal_map)
			val = reports._base_val(order, "base_total", "total")
			booked_by_owner[owner] = booked_by_owner.get(owner, 0.0) + val
			booked_rows_by_owner.setdefault(owner, []).append({
				"name": order.name,
				"order_date": str(order.order_date),
				"status": order.status,
				"total": flt(val, 2),
				"deal": order.deal if order.deal in deal_map else None,
				"deal_label": deal_map[order.deal].deal_title if order.deal in deal_map else None,
				"deal_restricted": bool(order.deal and order.deal not in deal_map),
			})

	labels = _user_labels([r.salesperson for r in target_rows])
	want_drilldown = bool(cint(include_drilldown))
	items = []
	total_target = 0.0
	total_actual = 0.0
	has_available_actual = False

	for row in target_rows:
		metric = row.target_metric
		restricted = False
		actual = None
		actual_count = None
		drilldown = []

		if metric == "Won Deal Value":
			if not can_read_deals:
				restricted = True
			else:
				actual = flt(won_by_owner.get(row.salesperson, 0.0), 2)
				records = won_rows_by_owner.get(row.salesperson, [])
				actual_count = len(records)
				if want_drilldown:
					drilldown = records
		elif metric == "Booked Sales":
			if not can_read_orders:
				restricted = True
			else:
				actual = flt(booked_by_owner.get(row.salesperson, 0.0), 2)
				records = booked_rows_by_owner.get(row.salesperson, [])
				actual_count = len(records)
				if want_drilldown:
					drilldown = records

		target_amt = flt(row.target_amount, 2)
		total_target += target_amt
		if not restricted and actual is not None:
			has_available_actual = True
			total_actual += actual
			attainment_pct = flt((actual / target_amt) * 100.0, 1) if target_amt > 0 else None
			remaining = flt(max(target_amt - actual, 0.0), 2)
		else:
			attainment_pct = None
			remaining = None

		items.append({
			**_serialize_target(row, labels),
			"actual_amount": actual,
			"actual_count": actual_count,
			"attainment_pct": attainment_pct,
			"remaining_amount": remaining,
			"status": _progress_status(actual, target_amt, restricted),
			"restricted": restricted,
			"drilldown": drilldown,
		})

	distinct_metrics = {row.target_metric for row in target_rows}
	mixed_metrics = len(distinct_metrics) > 1

	overall_pct = (
		flt((total_actual / total_target) * 100.0, 1)
		if (not mixed_metrics and has_available_actual and total_target > 0)
		else None
	)
	return {
		"filters": {
			"period_type": resolved_type,
			"year": resolved_year,
			"period_no": resolved_period_no,
			"period_start": str(period_start),
			"period_end": str(period_end),
			"salesperson": frappe.session.user if not _is_manager() else (cstr(salesperson).strip() or None),
			"target_metric": cstr(target_metric).strip() or None,
		},
		"permissions": {
			"can_manage": _is_manager(),
			"deals": can_read_deals,
			"orders": can_read_orders,
		},
		"currency": get_base_currency(),
		"salespeople": _list_eligible_salespeople(),
		"summary": {
			"target_count": len(items),
			"mixed_metrics": mixed_metrics,
			"total_target": None if mixed_metrics else flt(total_target, 2),
			"total_actual": flt(total_actual, 2) if (not mixed_metrics and has_available_actual) else None,
			"attainment_pct": overall_pct,
			"remaining_amount": flt(max(total_target - total_actual, 0.0), 2) if (not mixed_metrics and has_available_actual) else None,
		},
		"items": items,
	}
