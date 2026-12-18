"""Recurring & Renewal Deals API and Scheduler (EXT-30)."""

import hashlib
import json
import re

import frappe
from frappe import _
from frappe.utils import add_days, cint, cstr, flt, getdate, now_datetime, nowdate

from doublet_crm.doublet_crm.doctype.doublet_deal.doublet_deal import (
	RENEWAL_INTERVALS,
	add_renewal_interval,
)

DEAL_DOCTYPE = "DoubleT Deal"
STAGE_DOCTYPE = "DoubleT Deal Stage"
LOG_DOCTYPE = "DoubleT Renewal Log"
MANAGER_ROLES = {"System Manager", "Sales Manager"}
BATCH_SIZE = 200
RENEWAL_SUFFIX_RE = re.compile(r"\s*\(Renewal #\d+\)\s*$")


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def build_renewal_key(source_deal_name, due_date):
	"""Return a deterministic idempotency key within MariaDB Data(140) length."""
	due_iso = getdate(due_date).isoformat()
	raw = f"renewal:{cstr(source_deal_name).strip()}:{due_iso}"
	if len(raw) <= 140:
		return raw
	digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]
	return f"renewal:sha256:{digest}"


def _strip_renewal_suffix(title):
	cleaned = RENEWAL_SUFFIX_RE.sub("", cstr(title).strip()).strip()
	return cleaned or cstr(title).strip()


def _resolve_target_stage(source_deal):
	source_pipeline = cstr(source_deal.get("pipeline")).strip()
	target = cstr(source_deal.get("renewal_target_stage")).strip()
	if target:
		info = frappe.db.get_value(STAGE_DOCTYPE, target, ["stage_type", "enabled", "pipeline"], as_dict=True)
		same_pipeline = not source_pipeline or not info or not info.get("pipeline") or info.pipeline == source_pipeline
		if info and cint(info.enabled) and info.stage_type == "OPEN" and same_pipeline:
			return target

	filters = {"enabled": 1, "stage_type": "OPEN"}
	if source_pipeline:
		filters["pipeline"] = source_pipeline
	rows = frappe.get_all(
		STAGE_DOCTYPE,
		filters=filters,
		pluck="name",
		order_by="sort_order asc, creation asc",
		limit_page_length=1,
	)
	if not rows:
		frappe.throw(_("No enabled OPEN Deal Stage is available for renewal."), frappe.ValidationError)
	return rows[0]


def _resolve_active_deal_owner(candidate):
	user = cstr(candidate).strip()
	if user and user != "Guest":
		info = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
		if info and cint(info.enabled) and info.user_type == "System User":
			return user
	return "Administrator"


def _inherit_deal_contacts(source_deal, is_scheduler=False):
	rows = []
	for row in source_deal.get("deal_contacts") or []:
		contact_name = cstr(row.get("contact")).strip()
		if not contact_name or not frappe.db.exists("DoubleT Contact", contact_name):
			continue
		if not is_scheduler and not frappe.has_permission("DoubleT Contact", "read", doc=contact_name):
			continue
		rows.append(
			{
				"contact": contact_name,
				"role": row.get("role"),
				"is_primary": cint(row.get("is_primary")),
				"notes": row.get("notes"),
			}
		)
	return rows


def _inherit_interested_products(source_deal):
	rows = []
	for row in source_deal.get("interested_products") or []:
		product_name = cstr(row.get("product")).strip()
		if not product_name or not frappe.db.exists("DoubleT Product", product_name):
			continue
		rows.append(
			{
				"product": product_name,
				"quantity": row.get("quantity") or 1,
			}
		)
	return rows


def _write_renewal_log(
	source_deal,
	status,
	trigger_mode="Manual",
	renewal_deal=None,
	renewal_key=None,
	scheduled_for_date=None,
	message=None,
):
	try:
		log_doc = frappe.get_doc(
			{
				"doctype": LOG_DOCTYPE,
				"source_deal": source_deal,
				"renewal_deal": renewal_deal or None,
				"renewal_key": renewal_key or None,
				"scheduled_for_date": scheduled_for_date or None,
				"trigger_mode": trigger_mode,
				"status": status,
				"actor": frappe.session.user if frappe.session.user != "Guest" else None,
				"message": cstr(message).strip() or None,
				"triggered_at": now_datetime(),
			}
		)
		log_doc.insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			title="DoubleT Renewal Log Error",
			message=f"Could not write renewal log for {source_deal} ({status}).",
		)


def _notify_renewal_created(new_deal, source_deal_name):
	owner = cstr(new_deal.get("deal_owner")).strip()
	if not owner or owner == "Guest" or not cint(frappe.db.get_value("User", owner, "enabled")):
		return
	try:
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": _("Renewal Deal created: {0}").format(new_deal.deal_title),
				"email_content": _("Created from recurring deal {0}.").format(source_deal_name),
				"for_user": owner,
				"type": "Alert",
				"document_type": DEAL_DOCTYPE,
				"document_name": new_deal.name,
				"from_user": "Administrator",
				"link": f"/doublet-crm/deals/{new_deal.name}",
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			title="DoubleT Renewal Notification Error",
			message=f"Could not notify {owner} for renewal deal {new_deal.name}.",
		)


def _compute_source_due_date(source_deal):
	if source_deal.get("next_renewal_date"):
		return getdate(source_deal.next_renewal_date)
	anchor = (
		getdate(source_deal.won_on)
		if source_deal.get("won_on")
		else (
			getdate(source_deal.expected_close_date)
			if source_deal.get("expected_close_date")
			else getdate(nowdate())
		)
	)
	return add_renewal_interval(anchor, source_deal.renewal_interval, source_deal.renewal_interval_days)


def create_renewal_deal_for_source(source_deal_name, trigger_mode="Manual", as_of_date=None):
	"""Idempotently create the next renewal Deal for a WON recurring Deal."""
	is_scheduler = trigger_mode == "Scheduler"
	source_deal = frappe.get_doc(DEAL_DOCTYPE, source_deal_name, for_update=True)

	if not is_scheduler:
		source_deal.check_permission("write")
		if not frappe.has_permission(DEAL_DOCTYPE, "create"):
			frappe.throw(_("You do not have permission to create a Deal."), frappe.PermissionError)

	if not cint(source_deal.get("is_recurring")):
		return {"status": "Skipped Not Due", "message": _("Recurring renewal is not enabled on this Deal.")}

	stage_type = frappe.db.get_value(STAGE_DOCTYPE, source_deal.stage, "stage_type")
	if stage_type != "WON":
		return {"status": "Skipped Not Due", "message": _("Source Deal must be in a WON stage.")}

	due_date = _compute_source_due_date(source_deal)
	renewal_key = build_renewal_key(source_deal.name, due_date)
	existing = frappe.db.get_value(DEAL_DOCTYPE, {"renewal_key": renewal_key}, "name")
	if existing:
		if source_deal.get("renewal_status") != "Completed":
			source_deal.db_set("renewal_status", "Completed", update_modified=False)
		_write_renewal_log(
			source_deal.name,
			"Skipped Duplicate",
			trigger_mode=trigger_mode,
			renewal_deal=existing,
			renewal_key=renewal_key,
			scheduled_for_date=due_date,
			message=_("Renewal Deal {0} already exists for this cycle.").format(existing),
		)
		return {
			"status": "Skipped Duplicate",
			"renewal_deal": existing,
			"renewal_key": renewal_key,
			"scheduled_for_date": str(due_date),
		}

	if source_deal.get("renewal_status") not in {"Active"}:
		return {
			"status": "Skipped Not Due",
			"message": _("Renewal status is {0}.").format(source_deal.get("renewal_status") or "Inactive"),
		}

	if is_scheduler:
		current_date = getdate(as_of_date or nowdate())
		trigger_on = add_days(due_date, -cint(source_deal.renewal_lead_days))
		if current_date < trigger_on:
			return {"status": "Skipped Not Due", "scheduled_for_date": str(due_date)}

	if source_deal.get("renewal_end_date") and due_date > getdate(source_deal.renewal_end_date):
		source_deal.db_set("renewal_status", "Completed", update_modified=False)
		_write_renewal_log(
			source_deal.name,
			"Skipped Ended",
			trigger_mode=trigger_mode,
			scheduled_for_date=due_date,
			message=_("Next renewal date exceeds renewal end date."),
		)
		return {"status": "Skipped Ended", "scheduled_for_date": str(due_date)}

	next_cycle_no = cint(source_deal.get("renewal_cycle_no")) + 1
	root_deal = source_deal.get("renewal_root_deal") or source_deal.name
	base_title = _strip_renewal_suffix(source_deal.deal_title)
	next_title = f"{base_title} (Renewal #{next_cycle_no})"
	target_stage = _resolve_target_stage(source_deal)
	next_after_due = add_renewal_interval(due_date, source_deal.renewal_interval, source_deal.renewal_interval_days)
	resolved_owner = _resolve_active_deal_owner(source_deal.get("deal_owner"))

	payload = {
		"doctype": DEAL_DOCTYPE,
		"deal_title": next_title,
		"currency": source_deal.currency,
		"amount": flt(source_deal.amount),
		"deal_owner": resolved_owner,
		"source": source_deal.get("source"),
		"campaign": source_deal.get("campaign"),
		"utm_source": source_deal.get("utm_source"),
		"utm_medium": source_deal.get("utm_medium"),
		"utm_campaign": source_deal.get("utm_campaign"),
		"utm_content": source_deal.get("utm_content"),
		"utm_term": source_deal.get("utm_term"),
		"deal_type": source_deal.deal_type,
		"contact": source_deal.get("contact"),
		"company": source_deal.get("company"),
		"deal_contacts": _inherit_deal_contacts(source_deal, is_scheduler=is_scheduler),
		"interested_products": _inherit_interested_products(source_deal),
		"expected_close_date": due_date,
		"pipeline": source_deal.get("pipeline"),
		"stage": target_stage,
		"is_recurring": 1,
		"renewal_interval": source_deal.renewal_interval,
		"renewal_interval_days": source_deal.renewal_interval_days,
		"renewal_lead_days": source_deal.renewal_lead_days,
		"next_renewal_date": next_after_due,
		"renewal_status": "Active",
		"renewal_target_stage": source_deal.get("renewal_target_stage"),
		"renewal_end_date": source_deal.get("renewal_end_date"),
		"renewed_from_deal": source_deal.name,
		"renewal_root_deal": root_deal,
		"renewal_cycle_no": next_cycle_no,
		"renewal_key": renewal_key,
	}

	new_deal = frappe.get_doc(payload)
	new_deal.flags.ext30_renewal_workflow = True
	if is_scheduler:
		new_deal.flags.allow_conversion_customer_context = True
		new_deal.flags.allow_crm_owner_assignment = True

	try:
		new_deal.insert()
	except (frappe.UniqueValidationError, frappe.DuplicateEntryError):
		existing = frappe.db.get_value(DEAL_DOCTYPE, {"renewal_key": renewal_key}, "name")
		source_deal.db_set("renewal_status", "Completed", update_modified=False)
		_write_renewal_log(
			source_deal.name,
			"Skipped Duplicate",
			trigger_mode=trigger_mode,
			renewal_deal=existing,
			renewal_key=renewal_key,
			scheduled_for_date=due_date,
			message=_("Concurrent renewal creation prevented by unique renewal_key."),
		)
		return {
			"status": "Skipped Duplicate",
			"renewal_deal": existing,
			"renewal_key": renewal_key,
			"scheduled_for_date": str(due_date),
		}

	source_deal.db_set("renewal_status", "Completed", update_modified=False)
	_notify_renewal_created(new_deal, source_deal.name)
	_write_renewal_log(
		source_deal.name,
		"Created",
		trigger_mode=trigger_mode,
		renewal_deal=new_deal.name,
		renewal_key=renewal_key,
		scheduled_for_date=due_date,
		message=_("Created renewal Deal {0} (Cycle #{1}).").format(new_deal.name, next_cycle_no),
	)
	return {
		"status": "Created",
		"renewal_deal": new_deal.name,
		"renewal_title": new_deal.deal_title,
		"renewal_key": renewal_key,
		"scheduled_for_date": str(due_date),
	}


def process_due_renewals(as_of_date=None):
	"""Daily scheduler job: scan active recurring WON Deals in keyset batches and create due renewals."""
	current_date = getdate(as_of_date or nowdate())
	won_stages = tuple(
		frappe.get_all(STAGE_DOCTYPE, filters={"stage_type": "WON"}, pluck="name") or []
	)
	if not won_stages:
		return {"processed": 0, "created": [], "skipped": [], "failed": []}

	cursor = None
	summary = {"processed": 0, "created": [], "skipped": [], "failed": []}
	while True:
		filters = [
			["is_recurring", "=", 1],
			["renewal_status", "=", "Active"],
			["stage", "in", won_stages],
		]
		if cursor:
			filters.append(["name", ">", cursor])
		names = frappe.get_all(
			DEAL_DOCTYPE,
			filters=filters,
			pluck="name",
			order_by="name asc",
			limit_page_length=BATCH_SIZE,
		)
		if not names:
			break

		for name in names:
			summary["processed"] += 1
			try:
				res = create_renewal_deal_for_source(
					name,
					trigger_mode="Scheduler",
					as_of_date=current_date,
				)
				if res["status"] == "Created":
					summary["created"].append(res["renewal_deal"])
				elif res["status"] != "Skipped Not Due":
					summary["skipped"].append({"deal": name, "status": res["status"]})
			except Exception as exc:
				_write_renewal_log(
					name,
					"Failed",
					trigger_mode="Scheduler",
					message=cstr(exc)[:500],
				)
				summary["failed"].append({"deal": name, "error": cstr(exc)})

		next_cursor = names[-1]
		if len(names) < BATCH_SIZE or next_cursor == cursor:
			break
		cursor = next_cursor

	return summary


@frappe.whitelist(methods=["GET", "POST"])
def get_deal_renewal_context(deal_name):
	"""Return renewal configuration, lineage chain (permission-scoped), and recent logs for a Deal."""
	_require_authenticated_user()
	deal = frappe.get_doc(DEAL_DOCTYPE, deal_name)
	deal.check_permission("read")

	stage_type = frappe.db.get_value(STAGE_DOCTYPE, deal.stage, "stage_type")
	can_write = bool(deal.has_permission("write"))
	can_create = bool(frappe.has_permission(DEAL_DOCTYPE, "create"))
	can_trigger_now = (
		can_write
		and can_create
		and cint(deal.get("is_recurring")) == 1
		and stage_type == "WON"
		and deal.get("renewal_status") == "Active"
	)

	root_name = deal.get("renewal_root_deal") or deal.name
	chain_rows = frappe.get_list(
		DEAL_DOCTYPE,
		filters={"renewal_root_deal": root_name},
		fields=["name", "deal_title", "stage", "expected_close_date", "renewal_cycle_no", "renewal_status"],
		order_by="renewal_cycle_no asc, creation asc",
		limit_page_length=50,
	)
	root_rows = frappe.get_list(
		DEAL_DOCTYPE,
		filters={"name": root_name},
		fields=["name", "deal_title", "stage", "expected_close_date", "renewal_cycle_no", "renewal_status"],
		limit_page_length=1,
	)
	seen_chain = set()
	chain = []
	for row in root_rows + chain_rows:
		if row["name"] not in seen_chain:
			seen_chain.add(row["name"])
			chain.append(row)

	renewed_from = None
	if deal.get("renewed_from_deal") and frappe.has_permission(DEAL_DOCTYPE, "read", doc=deal.renewed_from_deal):
		renewed_from = frappe.db.get_value(
			DEAL_DOCTYPE,
			deal.renewed_from_deal,
			["name", "deal_title", "stage"],
			as_dict=True,
		)

	open_stage_filters = {"enabled": 1, "stage_type": "OPEN"}
	if deal.get("pipeline"):
		open_stage_filters["pipeline"] = deal.get("pipeline")
	open_stages = frappe.get_all(
		STAGE_DOCTYPE,
		filters=open_stage_filters,
		fields=["name", "stage_name", "sort_order"],
		order_by="sort_order asc, creation asc",
		limit_page_length=50,
	)

	logs = frappe.get_all(
		LOG_DOCTYPE,
		filters={"source_deal": deal.name},
		fields=["name", "renewal_deal", "scheduled_for_date", "trigger_mode", "status", "message", "triggered_at"],
		order_by="triggered_at desc",
		limit_page_length=10,
	)
	for log in logs:
		if log.get("renewal_deal") and not frappe.has_permission(DEAL_DOCTYPE, "read", doc=log["renewal_deal"]):
			log["renewal_deal"] = None

	return {
		"deal": deal.name,
		"stage_type": stage_type,
		"can_write": can_write,
		"can_trigger_now": can_trigger_now,
		"settings": {
			"is_recurring": cint(deal.get("is_recurring")),
			"renewal_interval": deal.get("renewal_interval") or "",
			"renewal_interval_days": cint(deal.get("renewal_interval_days")),
			"renewal_lead_days": 14 if deal.get("renewal_lead_days") is None else cint(deal.get("renewal_lead_days")),
			"next_renewal_date": str(deal.next_renewal_date) if deal.get("next_renewal_date") else "",
			"renewal_status": deal.get("renewal_status") or "Inactive",
			"renewal_target_stage": deal.get("renewal_target_stage") or "",
			"renewal_end_date": str(deal.renewal_end_date) if deal.get("renewal_end_date") else "",
			"renewed_from_deal": deal.get("renewed_from_deal") or "",
			"renewal_root_deal": deal.get("renewal_root_deal") or "",
			"renewal_cycle_no": cint(deal.get("renewal_cycle_no")),
		},
		"renewed_from": renewed_from,
		"chain": chain,
		"open_stages": open_stages,
		"logs": logs,
	}


@frappe.whitelist(methods=["POST"])
def update_deal_renewal_settings(deal_name, settings):
	"""Save recurring/renewal settings for a Deal with permission and status checks."""
	_require_authenticated_user()
	if isinstance(settings, str):
		settings = json.loads(settings)
	settings = settings or {}

	deal = frappe.get_doc(DEAL_DOCTYPE, deal_name)
	deal.check_permission("write")

	is_recurring = 1 if cint(settings.get("is_recurring")) else 0
	deal.is_recurring = is_recurring
	if not is_recurring:
		deal.renewal_status = "Inactive"
	else:
		interval = cstr(settings.get("renewal_interval")).strip()
		if interval not in RENEWAL_INTERVALS:
			frappe.throw(_("Renewal Interval is required when recurring is enabled."), frappe.ValidationError)
		deal.renewal_interval = interval
		deal.renewal_interval_days = cint(settings.get("renewal_interval_days")) if interval == "Custom Days" else 0
		raw_lead = settings.get("renewal_lead_days")
		deal.renewal_lead_days = 14 if raw_lead in (None, "") else cint(raw_lead)
		deal.next_renewal_date = cstr(settings.get("next_renewal_date")).strip() or None
		deal.renewal_target_stage = cstr(settings.get("renewal_target_stage")).strip() or None
		deal.renewal_end_date = cstr(settings.get("renewal_end_date")).strip() or None

		requested_status = cstr(settings.get("renewal_status")).strip()
		if requested_status in {"Active", "Paused"}:
			if deal.get("renewal_status") == "Completed" and requested_status == "Paused":
				frappe.throw(_("Completed renewal cannot be paused."), frappe.ValidationError)
			deal.renewal_status = requested_status
		elif deal.get("renewal_status") in {"Inactive", None, ""}:
			deal.renewal_status = "Active"

	deal.flags.ext30_renewal_workflow = True
	deal.save()
	return get_deal_renewal_context(deal.name)


@frappe.whitelist(methods=["POST"])
def create_renewal_deal_now(deal_name):
	"""Manually trigger idempotent creation of the next renewal Deal."""
	_require_authenticated_user()
	result = create_renewal_deal_for_source(deal_name, trigger_mode="Manual")
	if result["status"] not in {"Created", "Skipped Duplicate"}:
		frappe.throw(result.get("message") or _("Could not create renewal Deal."), frappe.ValidationError)
	return result


@frappe.whitelist(methods=["POST"])
def run_due_renewals_now(as_of_date=None):
	"""Allow Sales/System Managers to trigger the due-renewal batch on demand."""
	_require_authenticated_user()
	if not _is_manager():
		frappe.throw(_("Only Sales Manager or System Manager can run due renewals."), frappe.PermissionError)
	return process_due_renewals(as_of_date=as_of_date)
