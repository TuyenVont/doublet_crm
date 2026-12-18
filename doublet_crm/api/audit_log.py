from __future__ import annotations

import base64
import io
import json
import re
from datetime import date, datetime

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, now_datetime

from doublet_crm.report_tools import XLSX_MIME_TYPE, _auto_fit_worksheet_columns, _safe_cell

ALLOWED_AUDIT_DOCTYPES = frozenset({
	"DoubleT Lead",
	"DoubleT Deal",
	"DoubleT Contact",
	"DoubleT Company",
	"DoubleT Quotation",
	"DoubleT Order",
})

CRM_ALLOWED_ROLES = frozenset({"System Manager", "Sales Manager", "Sales User"})
MANAGER_ROLES = frozenset({"System Manager", "Sales Manager"})
SENSITIVE_FIELD_MARKERS = (
	"password",
	"secret",
	"token",
	"api_key",
	"private_key",
	"passphrase",
	"credential",
)
INTERNAL_CHILD_KEYS = frozenset({
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"parent",
	"parentfield",
	"parenttype",
	"idx",
	"docstatus",
	"doctype",
	"__islocal",
	"__unsaved",
	"__unedited",
})
MASKED_SECRET_VALUE = "••••••"
RESTRICTED_VALUE = "[Restricted]"


def _require_crm_user() -> tuple[str, set[str]]:
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	roles = set(frappe.get_roles(user))
	if user != "Administrator" and not roles.intersection(CRM_ALLOWED_ROLES):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return user, roles


def _has_sales_document_scope(doc, user: str) -> bool:
	"""Enforce CRM scope on Quotation/Order when caller is a Sales User."""
	if doc.owner == user:
		return True
	if frappe.db.exists(
		"DocShare",
		{"share_doctype": doc.doctype, "share_name": doc.name, "user": user, "read": 1},
	):
		return True
	if doc.get("deal"):
		return bool(frappe.has_permission("DoubleT Deal", "read", doc=doc.deal))
	if doc.get("company"):
		return bool(frappe.has_permission("DoubleT Company", "read", doc=doc.company))
	if doc.get("contact"):
		return bool(frappe.has_permission("DoubleT Contact", "read", doc=doc.contact))
	return False


def _authorize_record(doctype: str, docname: str):
	user, roles = _require_crm_user()
	clean_doctype = (doctype or "").strip()
	if clean_doctype not in ALLOWED_AUDIT_DOCTYPES:
		frappe.throw(
			_("Audit log is not supported for DocType {0}.").format(clean_doctype or _("(empty)")),
			frappe.ValidationError,
		)

	clean_name = (docname or "").strip()
	if not clean_name or not frappe.db.exists(clean_doctype, clean_name):
		frappe.throw(_("Document not found"), frappe.DoesNotExistError)

	doc = frappe.get_doc(clean_doctype, clean_name)
	if not frappe.has_permission(clean_doctype, "read", doc=doc):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	is_manager = user == "Administrator" or bool(roles.intersection(MANAGER_ROLES))
	if not is_manager and clean_doctype in {"DoubleT Quotation", "DoubleT Order"}:
		if not _has_sales_document_scope(doc, user):
			frappe.throw(_("Not permitted"), frappe.PermissionError)

	return doc, user, roles


def _parse_filter_date(value: str | date | datetime | None) -> date | None:
	if value is None:
		return None
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	text = str(value).strip()
	if not text:
		return None
	if re.fullmatch(r"\d{2}/\d{2}/\d{4}", text):
		day, month, year = text.split("/")
		try:
			return date(int(year), int(month), int(day))
		except ValueError:
			frappe.throw(_("Invalid date filter: {0}").format(text), frappe.ValidationError)
	if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
		try:
			return date.fromisoformat(text)
		except ValueError:
			frappe.throw(_("Invalid date filter: {0}").format(text), frappe.ValidationError)
	frappe.throw(_("Invalid date filter: {0}").format(text), frappe.ValidationError)


def _format_ddmmyyyy_hhmm(value) -> str:
	if not value:
		return ""
	dt = value if isinstance(value, datetime) else get_datetime(value)
	return dt.strftime("%d/%m/%Y %H:%M")


def _is_sensitive_field(df, fieldname: str) -> bool:
	if df and getattr(df, "fieldtype", None) == "Password":
		return True
	lower_name = (fieldname or "").lower()
	return any(marker in lower_name for marker in SENSITIVE_FIELD_MARKERS)


def _is_restricted_permlevel(df, readable_permlevels: set[int]) -> bool:
	if not df:
		return False
	return cint(getattr(df, "permlevel", 0)) not in readable_permlevels


def _clean_value(value) -> str:
	if value is None:
		return ""
	if isinstance(value, bool):
		return "1" if value else "0"
	if isinstance(value, (dict, list)):
		return json.dumps(value, ensure_ascii=False)
	return str(value)


def _mask_pair(df, fieldname: str, old_val, new_val, readable_permlevels: set[int]) -> tuple[str, str, bool]:
	if _is_sensitive_field(df, fieldname):
		return MASKED_SECRET_VALUE, MASKED_SECRET_VALUE, True
	if _is_restricted_permlevel(df, readable_permlevels):
		return RESTRICTED_VALUE, RESTRICTED_VALUE, True
	return _clean_value(old_val), _clean_value(new_val), False


def _meta_field_map(meta) -> dict[str, object]:
	return {df.fieldname: df for df in (getattr(meta, "fields", None) or []) if getattr(df, "fieldname", None)}


def _field_label(df, fieldname: str) -> str:
	if df and getattr(df, "label", None):
		return _(df.label)
	if fieldname == "docstatus":
		return _("Document Status")
	if fieldname == "name":
		return _("ID")
	return (fieldname or "").replace("_", " ").strip().title() or _("(Unknown Field)")


def _child_row_summary(
	row_dict: dict,
	child_fields: dict[str, object],
	child_readable_permlevels: set[int],
) -> str:
	if not isinstance(row_dict, dict):
		return _clean_value(row_dict)
	parts = []
	for key, val in row_dict.items():
		if key in INTERNAL_CHILD_KEYS or val in (None, ""):
			continue
		cdf = child_fields.get(key)
		if _is_sensitive_field(cdf, key):
			display_val = MASKED_SECRET_VALUE
		elif _is_restricted_permlevel(cdf, child_readable_permlevels):
			display_val = RESTRICTED_VALUE
		else:
			display_val = _clean_value(val)
		if display_val == "":
			continue
		label = _field_label(cdf, key)
		parts.append(f"{label}: {display_val}")
		if len(parts) >= 4:
			break
	return " · ".join(parts) if parts else _("(Empty row)")


def _parse_version_entries(
	version_rows: list,
	doctype: str,
	meta,
	readable_permlevels: set[int],
) -> tuple[list[dict], list[dict], list[dict]]:
	parent_fields = _meta_field_map(meta)
	child_meta_cache: dict[str, tuple[object, dict[str, object], set[int]]] = {}

	def get_child_info(table_fieldname: str):
		tdf = parent_fields.get(table_fieldname)
		child_dt = getattr(tdf, "options", None) if tdf else None
		if not child_dt:
			return None, {}, {0}
		if child_dt not in child_meta_cache:
			cmeta = frappe.get_meta(child_dt)
			cperms = set(cmeta.get_permlevel_access("read"))
			child_meta_cache[child_dt] = (cmeta, _meta_field_map(cmeta), cperms)
		return child_meta_cache[child_dt]

	actor_ids = sorted({row.owner or "System" for row in version_rows})
	actor_map: dict[str, str] = {}
	if actor_ids:
		for user_row in frappe.get_all(
			"User",
			filters={"name": ["in", actor_ids]},
			fields=["name", "full_name"],
			limit_page_length=0,
		):
			actor_map[user_row.name] = (user_row.full_name or "").strip() or user_row.name

	entries: list[dict] = []
	field_options: dict[str, str] = {}
	actor_options: dict[str, str] = {}

	for version in version_rows:
		try:
			payload = frappe.parse_json(version.data or "{}")
		except (TypeError, ValueError):
			continue
		if not isinstance(payload, dict):
			continue

		actor = version.owner or "System"
		actor_name = actor_map.get(actor) or actor
		created_dt = get_datetime(version.creation) if version.creation else None
		created_iso = str(version.creation or "")
		created_display = _format_ddmmyyyy_hhmm(created_dt) if created_dt else ""
		actor_options[actor] = actor_name

		# 1) Scalar field changes: [[fieldname, old, new], ...]
		for item in payload.get("changed") or []:
			if not isinstance(item, (list, tuple)) or len(item) < 3:
				continue
			fieldname, old_val, new_val = item[0], item[1], item[2]
			if not fieldname:
				continue
			df = parent_fields.get(fieldname)
			label = _field_label(df, fieldname)
			old_clean, new_clean, masked = _mask_pair(df, fieldname, old_val, new_val, readable_permlevels)
			field_options[fieldname] = label
			entries.append({
				"version_name": version.name,
				"timestamp": created_iso,
				"timestamp_display": created_display,
				"created_date": created_dt.date().isoformat() if created_dt else "",
				"actor": actor,
				"actor_name": actor_name,
				"change_type": "changed",
				"fieldname": fieldname,
				"table_fieldname": "",
				"field_label": label,
				"row_label": "",
				"old_value": old_clean,
				"new_value": new_clean,
				"is_masked": masked,
			})

		# 2) Child table rows added / removed: [[table_fieldname, row_dict], ...]
		for action_key, change_type in (("added", "row_added"), ("removed", "row_removed")):
			for item in payload.get(action_key) or []:
				if not isinstance(item, (list, tuple)) or len(item) < 2:
					continue
				table_fieldname, row_dict = item[0], item[1]
				if not table_fieldname:
					continue
				tdf = parent_fields.get(table_fieldname)
				table_label = _field_label(tdf, table_fieldname)
				table_restricted = _is_restricted_permlevel(tdf, readable_permlevels)
				_cmeta, cfields, cperms = get_child_info(table_fieldname)
				if table_restricted:
					summary = RESTRICTED_VALUE
				else:
					summary = _child_row_summary(row_dict, cfields, cperms)
				idx_val = row_dict.get("idx") if isinstance(row_dict, dict) else None
				row_label = f"#{idx_val}" if idx_val else ""
				field_options[table_fieldname] = table_label
				entries.append({
					"version_name": version.name,
					"timestamp": created_iso,
					"timestamp_display": created_display,
					"created_date": created_dt.date().isoformat() if created_dt else "",
					"actor": actor,
					"actor_name": actor_name,
					"change_type": change_type,
					"fieldname": table_fieldname,
					"table_fieldname": table_fieldname,
					"field_label": table_label,
					"row_label": row_label,
					"old_value": summary if change_type == "row_removed" else "",
					"new_value": summary if change_type == "row_added" else "",
					"is_masked": table_restricted,
				})

		# 3) Child table row updates:
		# Frappe 15 emits (table_fieldname, row_idx, row_name, [[child_field, old, new], ...])
		# Docstring also documents (table_fieldname, row_name, row_idx, [...]); support both.
		for item in payload.get("row_changed") or []:
			if not isinstance(item, (list, tuple)) or len(item) < 4:
				continue
			table_fieldname = item[0]
			if not table_fieldname:
				continue
			row_idx = item[1] if isinstance(item[1], int) else (item[2] if isinstance(item[2], int) else None)
			row_changes = item[3]
			if not isinstance(row_changes, (list, tuple)):
				continue

			tdf = parent_fields.get(table_fieldname)
			table_label = _field_label(tdf, table_fieldname)
			table_restricted = _is_restricted_permlevel(tdf, readable_permlevels)
			_cmeta, cfields, cperms = get_child_info(table_fieldname)
			row_num = f"#{row_idx + 1}" if isinstance(row_idx, int) else ""

			for sub in row_changes:
				if not isinstance(sub, (list, tuple)) or len(sub) < 3:
					continue
				cfieldname, old_val, new_val = sub[0], sub[1], sub[2]
				if not cfieldname:
					continue
				cdf = cfields.get(cfieldname)
				clabel = _field_label(cdf, cfieldname)
				combined_fieldname = f"{table_fieldname}.{cfieldname}"
				combined_label = f"{table_label} · {clabel}"
				if table_restricted:
					old_clean, new_clean, masked = RESTRICTED_VALUE, RESTRICTED_VALUE, True
				else:
					old_clean, new_clean, masked = _mask_pair(cdf, cfieldname, old_val, new_val, cperms)
				field_options[combined_fieldname] = combined_label
				entries.append({
					"version_name": version.name,
					"timestamp": created_iso,
					"timestamp_display": created_display,
					"created_date": created_dt.date().isoformat() if created_dt else "",
					"actor": actor,
					"actor_name": actor_name,
					"change_type": "row_changed",
					"fieldname": combined_fieldname,
					"table_fieldname": table_fieldname,
					"field_label": combined_label,
					"row_label": row_num,
					"old_value": old_clean,
					"new_value": new_clean,
					"is_masked": masked,
				})

	available_fields = [
		{"fieldname": fname, "label": label}
		for fname, label in sorted(field_options.items(), key=lambda pair: (pair[1].lower(), pair[0]))
	]
	available_actors = [
		{"actor": act, "actor_name": name}
		for act, name in sorted(actor_options.items(), key=lambda pair: (pair[1].lower(), pair[0]))
	]
	return entries, available_fields, available_actors


def _collect_filtered_audit_log(
	doctype: str,
	docname: str,
	fieldname: str | None = None,
	actor: str | None = None,
	from_date: str | date | datetime | None = None,
	to_date: str | date | datetime | None = None,
) -> tuple[object, list[dict], list[dict], list[dict]]:
	doc, _user, _roles = _authorize_record(doctype, docname)
	parsed_from = _parse_filter_date(from_date)
	parsed_to = _parse_filter_date(to_date)
	if parsed_from and parsed_to and parsed_from > parsed_to:
		frappe.throw(_("From Date must be on or before To Date."), frappe.ValidationError)

	meta = frappe.get_meta(doc.doctype)
	readable_permlevels = set(meta.get_permlevel_access("read"))
	version_rows = frappe.get_all(
		"Version",
		filters={"ref_doctype": doc.doctype, "docname": doc.name},
		fields=["name", "owner", "creation", "data"],
		order_by="creation desc, name desc",
		limit_page_length=0,
	)

	entries, available_fields, available_actors = _parse_version_entries(
		version_rows, doc.doctype, meta, readable_permlevels
	)

	clean_field = (fieldname or "").strip()
	clean_actor = (actor or "").strip()
	filtered = []
	for entry in entries:
		if clean_field and entry["fieldname"] != clean_field and entry["table_fieldname"] != clean_field:
			continue
		if clean_actor and entry["actor"] != clean_actor:
			continue
		entry_date = _parse_filter_date(entry["created_date"]) if entry["created_date"] else None
		if parsed_from and (not entry_date or entry_date < parsed_from):
			continue
		if parsed_to and (not entry_date or entry_date > parsed_to):
			continue
		filtered.append(entry)

	return doc, filtered, available_fields, available_actors


@frappe.whitelist(methods=["GET", "POST"])
def get_record_audit_log(
	doctype: str,
	docname: str,
	fieldname: str | None = None,
	actor: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
	limit: int | str = 50,
	offset: int | str = 0,
):
	"""Return permission-scoped field audit history from Frappe Version records."""
	_doc, filtered, available_fields, available_actors = _collect_filtered_audit_log(
		doctype=doctype,
		docname=docname,
		fieldname=fieldname,
		actor=actor,
		from_date=from_date,
		to_date=to_date,
	)

	page_limit = max(1, min(200, cint(limit) or 50))
	page_offset = max(0, cint(offset))
	total = len(filtered)
	paged = filtered[page_offset : page_offset + page_limit]

	return {
		"doctype": (doctype or "").strip(),
		"docname": (docname or "").strip(),
		"entries": paged,
		"total": total,
		"limit": page_limit,
		"offset": page_offset,
		"has_more": (page_offset + len(paged)) < total,
		"available_fields": available_fields,
		"available_actors": available_actors,
	}


def _change_type_label(change_type: str) -> str:
	if change_type == "row_added":
		return _("Added row")
	if change_type == "row_removed":
		return _("Removed row")
	if change_type == "row_changed":
		return _("Updated row")
	return _("Changed")


def _build_audit_log_xlsx(doc, entries: list[dict], filters_summary: dict) -> tuple[str, bytes, int]:
	from openpyxl import Workbook
	from openpyxl.styles import Font, PatternFill

	wb = Workbook()
	ws = wb.active
	ws.title = "Audit Log"

	title_font = Font(bold=True, size=13)
	header_font = Font(bold=True, color="111827")
	header_fill = PatternFill(fill_type="solid", start_color="F3F4F6", end_color="F3F4F6")

	ws.append([_safe_cell(f"Audit Log — {doc.doctype} ({doc.name})")])
	ws["A1"].font = title_font
	ws.append([_("DocType"), _safe_cell(doc.doctype)])
	ws.append([_("Record"), _safe_cell(doc.name)])
	ws.append([_("Exported At"), _safe_cell(_format_ddmmyyyy_hhmm(now_datetime()))])
	if any(filters_summary.values()):
		parts = [f"{k}={v}" for k, v in filters_summary.items() if v]
		ws.append([_("Filters"), _safe_cell(", ".join(parts))])
	ws.append([])

	headers = [
		_("Timestamp"),
		_("Actor"),
		_("Actor Email"),
		_("Action"),
		_("Field"),
		_("Row"),
		_("Old Value"),
		_("New Value"),
	]
	ws.append(headers)
	header_row_idx = ws.max_row
	for col_idx in range(1, len(headers) + 1):
		cell = ws.cell(row=header_row_idx, column=col_idx)
		cell.font = header_font
		cell.fill = header_fill

	for entry in entries:
		ws.append([
			_safe_cell(entry.get("timestamp_display") or ""),
			_safe_cell(entry.get("actor_name") or ""),
			_safe_cell(entry.get("actor") or ""),
			_safe_cell(_change_type_label(entry.get("change_type") or "changed")),
			_safe_cell(entry.get("field_label") or entry.get("fieldname") or ""),
			_safe_cell(entry.get("row_label") or "—"),
			_safe_cell(entry.get("old_value") if entry.get("old_value") not in (None, "") else "—"),
			_safe_cell(entry.get("new_value") if entry.get("new_value") not in (None, "") else "—"),
		])

	_auto_fit_worksheet_columns(ws)
	stream = io.BytesIO()
	wb.save(stream)
	safe_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", doc.name).strip("-") or "record"
	dt_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", doc.doctype.lower()).strip("-")
	filename = f"audit-log-{dt_slug}-{safe_slug}.xlsx"
	return filename, stream.getvalue(), len(entries)


@frappe.whitelist(methods=["GET", "POST"])
def export_record_audit_log_xlsx(
	doctype: str,
	docname: str,
	fieldname: str | None = None,
	actor: str | None = None,
	from_date: str | None = None,
	to_date: str | None = None,
	download: int | str = 1,
):
	"""Export permission-scoped record audit log as an Excel (.xlsx) workbook."""
	doc, entries, _available_fields, _available_actors = _collect_filtered_audit_log(
		doctype=doctype,
		docname=docname,
		fieldname=fieldname,
		actor=actor,
		from_date=from_date,
		to_date=to_date,
	)

	filters_summary = {
		"fieldname": (fieldname or "").strip(),
		"actor": (actor or "").strip(),
		"from_date": (from_date or "").strip(),
		"to_date": (to_date or "").strip(),
	}
	filename, xlsx_bytes, row_count = _build_audit_log_xlsx(doc, entries, filters_summary)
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
	}
