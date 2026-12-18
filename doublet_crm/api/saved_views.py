from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.doublet_crm.doctype.doublet_saved_view.doublet_saved_view import (
	ALLOWED_SAVED_VIEW_DOCTYPES,
	ALLOWED_SCOPES,
	ALLOWED_VIEW_MODES,
	_is_manager,
)

FILTER_ALLOWLIST = {
	"DoubleT Lead": {"search", "status", "source", "lead_owner", "tag"},
	"DoubleT Deal": {"search", "pipeline", "stage", "deal_type", "deal_owner", "tag"},
	"DoubleT Contact": {"search", "source", "contact_owner", "company", "tag"},
	"DoubleT Company": {"search", "industry", "company_owner", "tag"},
	"DoubleT Task": {"myTasks", "status", "priority", "due", "tag"},
}


def _require_authenticated_user() -> str:
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	return user


def _validate_doctype(doctype_name: str) -> str:
	dt = cstr(doctype_name).strip()
	if dt not in ALLOWED_SAVED_VIEW_DOCTYPES:
		frappe.throw(_("Unsupported DocType for Saved Views."), frappe.ValidationError)
	return dt


def sanitize_filters(doctype_name: str, raw_filters) -> dict:
	if not raw_filters:
		return {}
	if isinstance(raw_filters, str):
		try:
			parsed = json.loads(raw_filters)
		except Exception:
			frappe.throw(_("Filters must be valid JSON."), frappe.ValidationError)
	elif isinstance(raw_filters, dict):
		parsed = raw_filters
	else:
		frappe.throw(_("Filters must be a JSON object."), frappe.ValidationError)

	if not isinstance(parsed, dict):
		frappe.throw(_("Filters must be a JSON object."), frappe.ValidationError)

	allowed_keys = FILTER_ALLOWLIST.get(doctype_name, set())
	cleaned = {}
	for key, val in parsed.items():
		if key not in allowed_keys:
			continue
		if isinstance(val, bool):
			cleaned[key] = val
		elif val is None:
			continue
		else:
			text = cstr(val).strip()
			if text:
				cleaned[key] = text
	return cleaned


def _serialize_view(row: dict) -> dict:
	try:
		filters = json.loads(row.get("filters_json") or "{}")
		if not isinstance(filters, dict):
			filters = {}
	except Exception:
		filters = {}
	return {
		"name": row["name"],
		"view_name": row["view_name"],
		"doctype_name": row["doctype_name"],
		"scope": row["scope"],
		"owner_user": row["owner_user"],
		"is_default": cint(row.get("is_default")),
		"view_mode": row.get("view_mode") or "list",
		"filters": filters,
		"sort_by": row.get("sort_by") or "",
		"view_key": row.get("view_key") or "",
	}


def pick_default_saved_view(views: list[dict]) -> dict | None:
	"""Prioritize default Personal view over default Shared view."""
	personal_default = next((v for v in views if cint(v.get("is_default")) == 1 and v.get("scope") == "Personal"), None)
	if personal_default:
		return personal_default
	return next((v for v in views if cint(v.get("is_default")) == 1 and v.get("scope") == "Shared"), None)


def saved_view_permission_query(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if not user or user == "Guest":
		return "1=0"
	if _is_manager(user):
		return ""
	escaped = frappe.db.escape(user)
	return f"(`tabDoubleT Saved View`.scope = 'Shared' OR `tabDoubleT Saved View`.owner_user = {escaped})"


def saved_view_has_permission(doc, user: str | None = None, ptype: str | None = None, debug: bool = False) -> bool:
	user = user or frappe.session.user
	if not user or user == "Guest":
		return False
	if _is_manager(user):
		return True
	ptype = (ptype or "read").lower()
	if ptype in ("read", "select", "report"):
		return doc.scope == "Shared" or doc.owner_user == user
	if ptype == "create":
		return doc.scope == "Personal" and (not doc.owner_user or doc.owner_user == user)
	return doc.scope == "Personal" and doc.owner_user == user


def _clear_sibling_defaults(doctype_name: str, scope: str, owner_user: str, exclude_name: str | None = None):
	filters: dict = {
		"doctype_name": doctype_name,
		"scope": scope,
		"is_default": 1,
	}
	if scope == "Personal":
		filters["owner_user"] = owner_user
	if exclude_name:
		filters["name"] = ["!=", exclude_name]
	siblings = frappe.get_all("DoubleT Saved View", filters=filters, pluck="name")
	for sname in siblings:
		frappe.db.set_value("DoubleT Saved View", sname, "is_default", 0, update_modified=False)


@frappe.whitelist(methods=["GET", "POST"])
def list_saved_views(doctype_name: str):
	user = _require_authenticated_user()
	dt = _validate_doctype(doctype_name)
	frappe.has_permission(dt, "read", throw=True)

	rows = frappe.get_list(
		"DoubleT Saved View",
		filters={"doctype_name": dt},
		fields=[
			"name",
			"view_name",
			"doctype_name",
			"scope",
			"owner_user",
			"is_default",
			"view_mode",
			"filters_json",
			"sort_by",
			"view_key",
		],
		order_by="scope asc, is_default desc, view_name asc",
		limit_page_length=200,
	)
	views = [_serialize_view(r) for r in rows]
	return {
		"doctype_name": dt,
		"views": views,
		"default_view": pick_default_saved_view(views),
		"can_manage_shared": _is_manager(user),
	}


@frappe.whitelist(methods=["POST"])
def save_saved_view(
	doctype_name: str,
	view_name: str,
	filters=None,
	scope: str = "Personal",
	view_mode: str = "list",
	sort_by: str | None = None,
	is_default: int = 0,
	name: str | None = None,
):
	user = _require_authenticated_user()
	dt = _validate_doctype(doctype_name)
	frappe.has_permission(dt, "read", throw=True)

	scope_val = cstr(scope or "Personal").strip()
	if scope_val not in ALLOWED_SCOPES:
		frappe.throw(_("Invalid Saved View scope."), frappe.ValidationError)
	if scope_val == "Shared" and not _is_manager(user):
		frappe.throw(_("Only Sales Manager or System Manager can create or edit Shared views."), frappe.PermissionError)

	cleaned_filters = sanitize_filters(dt, filters)
	mode_val = cstr(view_mode or "list").strip().lower()
	if mode_val not in ALLOWED_VIEW_MODES:
		mode_val = "list"

	if name:
		doc = frappe.get_doc("DoubleT Saved View", name)
		doc.check_permission("write")
		if doc.doctype_name != dt:
			frappe.throw(_("Cannot change DocType of an existing Saved View."), frappe.ValidationError)
	else:
		doc = frappe.new_doc("DoubleT Saved View")
		doc.doctype_name = dt
		doc.owner_user = user

	doc.view_name = cstr(view_name).strip()
	doc.scope = scope_val
	doc.view_mode = mode_val
	doc.sort_by = cstr(sort_by).strip() or None
	doc.filters_json = json.dumps(cleaned_filters, ensure_ascii=False, sort_keys=True)
	doc.is_default = 1 if cint(is_default) else 0

	if not name:
		doc.insert()
	else:
		doc.save()

	if doc.is_default:
		_clear_sibling_defaults(doc.doctype_name, doc.scope, doc.owner_user, exclude_name=doc.name)

	return _serialize_view(doc.as_dict())


@frappe.whitelist(methods=["POST"])
def delete_saved_view(name: str):
	_require_authenticated_user()
	doc = frappe.get_doc("DoubleT Saved View", name)
	doc.check_permission("delete")
	doc.delete()
	return {"deleted": name}


@frappe.whitelist(methods=["POST"])
def set_default_saved_view(name: str):
	_require_authenticated_user()
	doc = frappe.get_doc("DoubleT Saved View", name)
	doc.check_permission("write")
	doc.is_default = 1
	doc.save()
	_clear_sibling_defaults(doc.doctype_name, doc.scope, doc.owner_user, exclude_name=doc.name)
	return _serialize_view(doc.as_dict())
