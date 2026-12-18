from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, cstr, get_datetime, get_fullname, getdate, now_datetime

from doublet_crm.contact_center_calls import CALLBACK_RESULTS

OPEN_EXCLUDED_STATUSES = ("Done", "Canceled")
PRIORITY_WEIGHTS = {
	"Urgent": 400,
	"High": 250,
	"Medium": 100,
	"Low": 0,
}
MANAGER_ROLES = {"System Manager", "Sales Manager"}


def _require_authenticated_user() -> str:
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	return user


def _is_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & MANAGER_ROLES)


def compute_triage_score(task: dict, reference_now=None) -> tuple[int, str]:
	"""Return deterministic (score, bucket) for a DoubleT Task dict."""
	now_dt = get_datetime(reference_now) if reference_now else now_datetime()
	today = getdate(now_dt)
	score = 0
	bucket = "no_due_date"

	due_raw = task.get("due_date")
	if due_raw:
		due_dt = get_datetime(due_raw)
		due_day = getdate(due_dt)
		if due_dt < now_dt:
			hours_overdue = max(0, int((now_dt - due_dt).total_seconds() // 3600))
			score += 1000 + min(240, hours_overdue)
			bucket = "overdue"
		elif due_day == today:
			score += 600
			bucket = "due_today"
		elif (due_day - today).days <= 7:
			score += 300
			bucket = "upcoming"
		else:
			score += 50
			bucket = "later"
	else:
		score += 100

	score += PRIORITY_WEIGHTS.get(cstr(task.get("priority")).strip(), 0)
	if task.get("callback_call_log"):
		score += 150

	return score, bucket


def _resolve_reference_title(ref_doctype: str | None, ref_name: str | None) -> str | None:
	if not ref_doctype or not ref_name:
		return None
	if not frappe.db.exists(ref_doctype, ref_name):
		return None
	if not frappe.has_permission(ref_doctype, "read", ref_name):
		return None

	if ref_doctype == "DoubleT Deal":
		return frappe.db.get_value(ref_doctype, ref_name, "deal_title") or ref_name
	if ref_doctype == "DoubleT Company":
		return frappe.db.get_value(ref_doctype, ref_name, "company_name") or ref_name
	if ref_doctype in ("DoubleT Lead", "DoubleT Contact"):
		row = frappe.db.get_value(
			ref_doctype, ref_name, ["first_name", "last_name", "company_name"] if ref_doctype == "DoubleT Lead" else ["first_name", "last_name"], as_dict=True
		)
		if not row:
			return ref_name
		full = f"{cstr(row.get('first_name')).strip()} {cstr(row.get('last_name')).strip()}".strip()
		return full or cstr(row.get("company_name")).strip() or ref_name
	return ref_name


def _deals_needing_followup(now_dt) -> list[dict]:
	if not frappe.has_permission("DoubleT Deal", "read"):
		return []

	open_stages = frappe.get_all(
		"DoubleT Deal Stage",
		filters={"stage_type": ["not in", ["WON", "LOST"]]},
		pluck="name",
	)
	if not open_stages:
		return []

	deals = frappe.get_list(
		"DoubleT Deal",
		filters={"stage": ["in", open_stages]},
		fields=[
			"name",
			"deal_title",
			"stage",
			"deal_owner",
			"amount",
			"currency",
			"expected_close_date",
			"modified",
		],
		order_by="modified desc",
		limit_page_length=100,
	)
	if not deals:
		return []

	deal_names = [d["name"] for d in deals]
	related_tasks = frappe.get_list(
		"DoubleT Task",
		filters=[
			["reference_doctype", "=", "DoubleT Deal"],
			["reference_docname", "in", deal_names],
			["status", "not in", list(OPEN_EXCLUDED_STATUSES)],
		],
		fields=["name", "reference_docname", "due_date"],
		limit_page_length=500,
	)

	open_counts: dict[str, int] = {}
	overdue_counts: dict[str, int] = {}
	for t in related_tasks:
		dn = t.get("reference_docname")
		if not dn:
			continue
		open_counts[dn] = open_counts.get(dn, 0) + 1
		if t.get("due_date") and get_datetime(t["due_date"]) < now_dt:
			overdue_counts[dn] = overdue_counts.get(dn, 0) + 1

	result = []
	for d in deals:
		dn = d["name"]
		open_cnt = open_counts.get(dn, 0)
		overdue_cnt = overdue_counts.get(dn, 0)
		if open_cnt == 0 or overdue_cnt > 0:
			result.append(
				{
					"name": dn,
					"deal_title": d.get("deal_title") or dn,
					"stage": d.get("stage"),
					"deal_owner": d.get("deal_owner"),
					"deal_owner_name": get_fullname(d["deal_owner"]) if d.get("deal_owner") else None,
					"amount": d.get("amount"),
					"currency": d.get("currency"),
					"expected_close_date": str(d["expected_close_date"]) if d.get("expected_close_date") else None,
					"open_task_count": open_cnt,
					"overdue_task_count": overdue_cnt,
				}
			)

	result.sort(key=lambda x: (-x["overdue_task_count"], x["open_task_count"], x["deal_title"] or ""))
	return result[:30]


@frappe.whitelist(methods=["GET", "POST"])
def get_triage_queue(owner: str | None = None, include_deals: int = 1, limit: int = 50):
	user = _require_authenticated_user()
	frappe.has_permission("DoubleT Task", "read", throw=True)

	limit_val = max(1, min(100, cint(limit or 50)))
	owner_val = cstr(owner).strip()
	is_mgr = _is_manager(user)

	if owner_val and not is_mgr and owner_val != user:
		frappe.throw(_("You can only filter triage tasks by your own user."), frappe.PermissionError)

	filters: list = [["status", "not in", list(OPEN_EXCLUDED_STATUSES)]]
	if owner_val == "unassigned":
		filters.append(["ifnull(assigned_to, '')", "=", ""])
	elif owner_val:
		filters.append(["assigned_to", "=", owner_val])

	rows = frappe.get_list(
		"DoubleT Task",
		filters=filters,
		fields=[
			"name",
			"title",
			"description",
			"status",
			"priority",
			"due_date",
			"assigned_to",
			"reference_doctype",
			"reference_docname",
			"callback_call_log",
			"callback_result",
			"callback_notes",
			"playbook_stage",
			"modified",
		],
		limit_page_length=500,
	)

	now_dt = now_datetime()
	enriched = []
	for row in rows:
		score, bucket = compute_triage_score(row, reference_now=now_dt)
		item = dict(row)
		item["triage_score"] = score
		item["triage_bucket"] = bucket
		item["is_callback"] = bool(row.get("callback_call_log"))
		item["assigned_to_name"] = get_fullname(row["assigned_to"]) if row.get("assigned_to") else None
		item["reference_title"] = _resolve_reference_title(row.get("reference_doctype"), row.get("reference_docname"))
		item["due_date"] = str(row["due_date"]) if row.get("due_date") else None
		item["modified"] = str(row["modified"]) if row.get("modified") else None
		enriched.append(item)

	enriched.sort(
		key=lambda r: (
			-r["triage_score"],
			r["due_date"] or "9999-12-31 23:59:59",
			r["name"],
		)
	)
	queue = enriched[:limit_val]

	summary = {
		"total": len(enriched),
		"overdue": sum(1 for r in enriched if r["triage_bucket"] == "overdue"),
		"due_today": sum(1 for r in enriched if r["triage_bucket"] == "due_today"),
		"upcoming": sum(1 for r in enriched if r["triage_bucket"] == "upcoming"),
		"callback": sum(1 for r in enriched if r["is_callback"]),
	}

	deals = _deals_needing_followup(now_dt) if cint(include_deals) else []
	return {
		"queue": queue,
		"summary": summary,
		"deals_needing_followup": deals,
		"can_filter_any_owner": is_mgr,
	}


@frappe.whitelist(methods=["POST"])
def triage_task_action(
	task_name: str,
	action: str,
	due_date: str | None = None,
	callback_result: str | None = None,
	callback_notes: str | None = None,
):
	_require_authenticated_user()
	action_key = cstr(action).strip().lower()
	if action_key not in ("start", "complete", "snooze"):
		frappe.throw(_("Invalid triage action."), frappe.ValidationError)

	doc = frappe.get_doc("DoubleT Task", task_name)
	doc.check_permission("write")

	if doc.callback_call_log:
		doc.flags.call_case_workflow = True

	if action_key == "start":
		doc.status = "In Progress"
	elif action_key == "complete":
		if doc.callback_call_log:
			outcome = cstr(callback_result or doc.callback_result).strip()
			if outcome not in CALLBACK_RESULTS:
				frappe.throw(_("Select a valid callback outcome before completing this task."), frappe.ValidationError)
			doc.callback_result = outcome
			if callback_notes is not None:
				doc.callback_notes = cstr(callback_notes).strip()
		doc.status = "Done"
	elif action_key == "snooze":
		if not due_date:
			frappe.throw(_("Select a new due date to snooze."), frappe.ValidationError)
		try:
			new_due = get_datetime(due_date)
		except Exception:
			frappe.throw(_("Invalid due date format."), frappe.ValidationError)
		if new_due <= now_datetime():
			frappe.throw(_("Snooze due date must be in the future."), frappe.ValidationError)
		doc.due_date = new_due

	doc.save()
	return {
		"name": doc.name,
		"status": doc.status,
		"due_date": str(doc.due_date) if doc.due_date else None,
		"callback_result": doc.callback_result,
	}
