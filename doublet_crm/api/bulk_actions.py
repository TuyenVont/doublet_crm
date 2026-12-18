from __future__ import annotations

import json
import re

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.api import _assignable_user_names, _user_profiles
from doublet_crm.permissions import CRM_OWNER_FIELDS, get_team_scope, get_team_scope_settings, is_team_scope_enabled

ALLOWED_DOCTYPES = frozenset({"DoubleT Lead", "DoubleT Deal", "DoubleT Task"})
ALLOWED_ACTIONS = frozenset({"assign_owner", "update_status", "bulk_delete"})
MAX_BULK_RECORDS = 100

OWNER_FIELDS = {
	"DoubleT Lead": "lead_owner",
	"DoubleT Deal": "deal_owner",
	"DoubleT Task": "assigned_to",
}

LEAD_UPDATABLE_STATUSES = (
	"NEW",
	"CONTACTED",
	"NURTURE",
	"QUALIFIED",
	"UNQUALIFIED",
	"JUNK",
)
TASK_STATUSES = ("Backlog", "Todo", "In Progress", "Done", "Canceled")
CRM_ROLES = frozenset({"Administrator", "System Manager", "Sales Manager", "Sales User"})
MANAGER_ROLES = frozenset({"System Manager", "Sales Manager"})
EXCLUDED_OWNER_ROLES = frozenset({"WooCommerce Integration"})
EXCLUDED_OWNER_ACCOUNTS = frozenset({"Guest", "woo-integration@example.com"})


def _require_crm_user() -> set[str]:
	user = frappe.session.user
	roles = set(frappe.get_roles(user))
	if user == "Guest" or (user != "Administrator" and not (roles & CRM_ROLES)):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return roles


def _is_manager_or_admin(roles: set[str] | None = None) -> bool:
	user = frappe.session.user
	if user == "Administrator":
		return True
	active_roles = roles if roles is not None else set(frappe.get_roles(user))
	return bool(active_roles & MANAGER_ROLES)


def _validate_doctype(doctype: str) -> str:
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_DOCTYPES:
		frappe.throw(
			_("Unsupported DocType for bulk action: {0}").format(dt or _("(empty)")),
			frappe.ValidationError,
		)
	return dt


def _parse_names(names) -> list[str]:
	raw = names
	if isinstance(names, str):
		try:
			raw = frappe.parse_json(names)
		except (TypeError, ValueError):
			frappe.throw(_("Invalid record list."), frappe.ValidationError)

	if not isinstance(raw, list) or not raw:
		frappe.throw(_("Select at least one record."), frappe.ValidationError)

	if len(raw) > MAX_BULK_RECORDS:
		frappe.throw(
			_("Cannot process more than {0} records at a time.").format(MAX_BULK_RECORDS),
			frappe.ValidationError,
		)

	unique_names: list[str] = []
	seen: set[str] = set()
	for item in raw:
		if not isinstance(item, str) or not item.strip():
			frappe.throw(_("Each selected record name must be a non-empty string."), frappe.ValidationError)
		clean = item.strip()
		if clean not in seen:
			seen.add(clean)
			unique_names.append(clean)

	return unique_names


def _is_synthetic_test_user(user: str, first_name: str | None = None, full_name: str | None = None) -> bool:
	first_clean = cstr(first_name).strip()
	full_clean = cstr(full_name).strip()
	if first_clean == "_Test" or full_clean == "_Test" or first_clean.startswith("_Test") or full_clean.startswith("_Test"):
		return True
	email_lower = cstr(user).strip().lower()
	local_part = email_lower.split("@", 1)[0]
	if re.match(r"^test[^@]*@example\.com$", email_lower):
		return True
	if "_test" in local_part:
		return True
	return False


def _is_eligible_owner(user: str) -> bool:
	if not user or user in EXCLUDED_OWNER_ACCOUNTS:
		return False
	row = frappe.db.get_value(
		"User",
		user,
		["name", "enabled", "user_type", "first_name", "full_name"],
		as_dict=True,
	)
	if not row or not cint(row.enabled) or row.user_type != "System User":
		return False
	if _is_synthetic_test_user(row.name, row.first_name, row.full_name):
		return False
	if user == "Administrator":
		return True
	roles = set(frappe.get_roles(user))
	if roles & EXCLUDED_OWNER_ROLES:
		return False
	return bool(roles & CRM_ROLES)


def _validate_target_owner(value: str | None) -> str:
	owner = cstr(value).strip()
	if not owner:
		frappe.throw(_("Target owner is required."), frappe.ValidationError)
	if not _is_eligible_owner(owner):
		frappe.throw(
			_("Target owner must be an active CRM user (Guest and integration accounts are not allowed)."),
			frappe.ValidationError,
		)
	return owner


def _validate_target_status(doctype: str, value: str | None, lost_reason: str | None = None) -> tuple[str, str | None, str]:
	target = cstr(value).strip()
	if not target:
		frappe.throw(_("Target status or stage is required."), frappe.ValidationError)

	if doctype == "DoubleT Lead":
		if target == "CONVERTED":
			frappe.throw(_("Use Convert Lead to mark a Lead as converted."), frappe.ValidationError)
		if target not in LEAD_UPDATABLE_STATUSES:
			frappe.throw(_("Invalid Lead status: {0}").format(target), frappe.ValidationError)
		return target, None, ""

	if doctype == "DoubleT Task":
		if target not in TASK_STATUSES:
			frappe.throw(_("Invalid Task status: {0}").format(target), frappe.ValidationError)
		return target, None, ""

	# DoubleT Deal -> stage
	if not frappe.db.exists("DoubleT Deal Stage", target):
		frappe.throw(_("Deal Stage does not exist: {0}").format(target), frappe.ValidationError)
	stage_doc = frappe.db.get_value(
		"DoubleT Deal Stage",
		target,
		["name", "enabled", "stage_type"],
		as_dict=True,
	)
	if not stage_doc or not cint(stage_doc.enabled):
		frappe.throw(_("Deal Stage is disabled: {0}").format(target), frappe.ValidationError)
	stage_type = cstr(stage_doc.stage_type).upper()
	clean_reason = cstr(lost_reason).strip()
	if stage_type == "LOST" and not clean_reason:
		frappe.throw(_("Lost Reason is required for a lost deal."), frappe.ValidationError)
	return target, stage_type, clean_reason


def _extract_reason(exc: Exception, new_messages: list) -> str:
	text = cstr(exc).strip()
	if text:
		return text
	for entry in reversed(new_messages or []):
		try:
			payload = json.loads(entry) if isinstance(entry, str) else entry
			if isinstance(payload, dict) and payload.get("message"):
				return cstr(payload["message"]).strip()
		except Exception:
			pass
	if isinstance(exc, frappe.PermissionError):
		return _("Permission denied")
	if isinstance(exc, frappe.DoesNotExistError):
		return _("Document not found")
	return exc.__class__.__name__


@frappe.whitelist(methods=["GET", "POST"])
def get_bulk_action_options(doctype: str, pipeline: str | None = None):
	"""Return allowed bulk action metadata (owners, statuses/stages, delete capability) for a DocType."""
	roles = _require_crm_user()
	dt = _validate_doctype(doctype)
	is_manager = _is_manager_or_admin(roles)
	team_scope = get_team_scope(frappe.session.user) if is_team_scope_enabled() else {"is_team_manager": False, "scoped_users": frozenset()}
	can_team_write = bool(get_team_scope_settings().get("team_manager_can_write")) if is_team_scope_enabled() else False
	is_team_manager = bool(team_scope.get("is_team_manager")) and can_team_write and dt in CRM_OWNER_FIELDS

	can_assign_owner = is_manager or is_team_manager
	can_delete = is_manager and bool(frappe.has_permission(dt, "delete"))

	if can_assign_owner:
		eligible_names = [u for u in _assignable_user_names() if _is_eligible_owner(u)]
		if not is_manager:
			allowed_users = set(team_scope.get("scoped_users") or ())
			eligible_names = [u for u in eligible_names if u in allowed_users]
		owners = [
			{
				"name": u.name,
				"full_name": u.full_name or u.name,
				"role": u.role,
			}
			for u in _user_profiles(eligible_names)
			if not _is_synthetic_test_user(u.name, u.get("first_name"), u.get("full_name"))
		]
	else:
		owners = []

	if dt == "DoubleT Lead":
		statuses = [{"value": s, "label": _(s)} for s in LEAD_UPDATABLE_STATUSES]
	elif dt == "DoubleT Task":
		statuses = [{"value": s, "label": _(s)} for s in TASK_STATUSES]
	else:
		stage_filters = {"enabled": 1}
		pipeline_clean = cstr(pipeline).strip()
		if pipeline_clean:
			stage_filters["pipeline"] = pipeline_clean
		stages = frappe.get_all(
			"DoubleT Deal Stage",
			filters=stage_filters,
			fields=["name", "stage_name", "stage_type", "pipeline"],
			order_by="sort_order asc",
			limit_page_length=200,
		)
		pipeline_names = {}
		if frappe.db.table_exists("DoubleT Pipeline"):
			for p in frappe.get_all("DoubleT Pipeline", fields=["name", "pipeline_name"]):
				pipeline_names[p.name] = p.pipeline_name
		statuses = [
			{
				"value": s.name,
				"label": s.stage_name or s.name,
				"stage_type": cstr(s.stage_type).upper(),
				"pipeline": s.get("pipeline"),
				"pipeline_name": pipeline_names.get(s.get("pipeline"), ""),
			}
			for s in stages
		]

	return {
		"doctype": dt,
		"max_records": MAX_BULK_RECORDS,
		"can_delete": can_delete,
		"can_assign_owner": can_assign_owner,
		"can_assign": can_assign_owner,
		"owners": owners,
		"statuses": statuses,
	}


@frappe.whitelist(methods=["POST"])
def execute_bulk_action(
	doctype: str,
	action: str,
	names,
	value: str | None = None,
	lost_reason: str | None = None,
):
	"""Execute a permission-scoped bulk action with per-record partial failure isolation."""
	roles = _require_crm_user()
	dt = _validate_doctype(doctype)
	act = cstr(action).strip()
	if act not in ALLOWED_ACTIONS:
		frappe.throw(_("Unsupported bulk action: {0}").format(act or _("(empty)")), frappe.ValidationError)

	is_global_manager = _is_manager_or_admin(roles)
	team_scope = get_team_scope(frappe.session.user) if is_team_scope_enabled() else {"is_team_manager": False, "scoped_users": frozenset()}
	can_team_write = bool(get_team_scope_settings().get("team_manager_can_write")) if is_team_scope_enabled() else False
	is_team_manager = bool(team_scope.get("is_team_manager")) and can_team_write and dt in CRM_OWNER_FIELDS

	if act == "bulk_delete" and not is_global_manager:
		frappe.throw(_("Only Administrators or Sales Managers can delete records in bulk."), frappe.PermissionError)
	if act == "assign_owner" and not (is_global_manager or is_team_manager):
		frappe.throw(_("Only Administrators or Sales Managers can assign record owners in bulk."), frappe.PermissionError)

	unique_names = _parse_names(names)

	target_value = None
	target_stage_type = None
	clean_reason = ""
	if act == "assign_owner":
		target_value = _validate_target_owner(value)
		if not is_global_manager and target_value not in set(team_scope.get("scoped_users") or ()):
			frappe.throw(_("You cannot assign records outside your team."), frappe.PermissionError)
	elif act == "update_status":
		target_value, target_stage_type, clean_reason = _validate_target_status(dt, value, lost_reason)

	succeeded_names: list[str] = []
	errors: list[dict[str, str]] = []

	for idx, name in enumerate(unique_names):
		savepoint = f"b15_bulk_{idx}"
		frappe.db.savepoint(savepoint)
		prev_messages = list(getattr(frappe.local, "message_log", None) or [])
		try:
			if not frappe.db.exists(dt, name):
				frappe.throw(_("{0} {1} was not found.").format(dt, name), frappe.DoesNotExistError)

			doc = frappe.get_doc(dt, name)
			if act == "bulk_delete":
				doc.check_permission("delete")
				doc.delete()
			else:
				doc.check_permission("write")
				if act == "assign_owner":
					doc.set(OWNER_FIELDS[dt], target_value)
				else:
					if dt == "DoubleT Deal":
						doc.stage = target_value
						if target_stage_type == "LOST":
							doc.lost_reason = clean_reason
					else:
						doc.status = target_value
				doc.save()

			succeeded_names.append(name)
		except Exception as exc:
			frappe.db.rollback(save_point=savepoint)
			current_messages = list(getattr(frappe.local, "message_log", None) or [])
			new_messages = current_messages[len(prev_messages) :]
			frappe.local.message_log = prev_messages
			errors.append({"name": name, "reason": _extract_reason(exc, new_messages)})

	return {
		"doctype": dt,
		"action": act,
		"total": len(unique_names),
		"succeeded": len(succeeded_names),
		"failed": len(errors),
		"succeeded_names": succeeded_names,
		"errors": errors,
	}
