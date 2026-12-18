from __future__ import annotations

import base64
import csv
import io
import json
from typing import Any

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.api.duplicate_merge import normalize_email, normalize_phone
from doublet_crm.api.tags import get_tagged_docnames
from doublet_crm.report_tools import (
	XLSX_MIME_TYPE,
	_auto_fit_worksheet_columns,
	_safe_cell,
	_xlsx_cell_value,
)

ALLOWED_IMPORT_DOCTYPES = {"DoubleT Lead", "DoubleT Contact"}
ALLOWED_EXPORT_DOCTYPES = {
	"DoubleT Lead",
	"DoubleT Deal",
	"DoubleT Contact",
	"DoubleT Company",
	"DoubleT Task",
}
MAX_IMPORT_FILE_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 500
MAX_EXPORT_ROWS = 5000
MANAGER_ROLES = {"System Manager", "Sales Manager"}
CRM_ROLES = {"System Manager", "Sales Manager", "Sales User"}

IMPORT_COLUMNS = {
	"DoubleT Lead": [
		"first_name",
		"last_name",
		"email",
		"phone",
		"company_name",
		"source",
		"campaign",
		"status",
		"lead_owner",
		"notes",
	],
	"DoubleT Contact": [
		"first_name",
		"last_name",
		"email",
		"phone",
		"company",
		"job_title",
		"source",
		"contact_owner",
		"address",
		"notes",
	],
}

EXPORT_COLUMNS = {
	"DoubleT Lead": [
		"name",
		"first_name",
		"last_name",
		"email",
		"phone",
		"company_name",
		"status",
		"source",
		"lead_owner",
		"modified",
	],
	"DoubleT Deal": [
		"name",
		"deal_title",
		"deal_type",
		"pipeline",
		"stage",
		"amount",
		"currency",
		"contact",
		"company",
		"deal_owner",
		"expected_close_date",
		"modified",
	],
	"DoubleT Contact": [
		"name",
		"first_name",
		"last_name",
		"email",
		"phone",
		"company",
		"job_title",
		"source",
		"contact_owner",
		"modified",
	],
	"DoubleT Company": [
		"name",
		"company_name",
		"tax_id",
		"phone",
		"email",
		"website",
		"industry",
		"company_owner",
		"modified",
	],
	"DoubleT Task": [
		"name",
		"title",
		"status",
		"priority",
		"due_date",
		"assigned_to",
		"reference_doctype",
		"reference_docname",
		"modified",
	],
}

SEARCH_FIELDS = {
	"DoubleT Lead": ["first_name", "last_name", "email", "phone", "company_name"],
	"DoubleT Deal": ["deal_title", "name"],
	"DoubleT Contact": ["first_name", "last_name", "email", "phone"],
	"DoubleT Company": ["company_name", "tax_id", "email", "phone"],
	"DoubleT Task": ["title", "name"],
}

EXPORT_FILTER_ALLOWLIST = {
	"DoubleT Lead": {"status", "source", "lead_owner"},
	"DoubleT Deal": {"pipeline", "stage", "deal_type", "deal_owner"},
	"DoubleT Contact": {"source", "contact_owner", "company"},
	"DoubleT Company": {"industry", "company_owner"},
	"DoubleT Task": {"status", "priority", "assigned_to"},
}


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


def _is_active_crm_user(user_id: str) -> bool:
	if not user_id or user_id in ("Guest", "Administrator"):
		return user_id == "Administrator"
	enabled = frappe.db.get_value("User", user_id, "enabled")
	if not cint(enabled):
		return False
	return bool(set(frappe.get_roles(user_id)) & CRM_ROLES)


def _decode_import_bytes(file_content_b64: str) -> bytes:
	if not file_content_b64:
		frappe.throw(_("Import file is empty."), frappe.ValidationError)
	raw_b64 = cstr(file_content_b64).strip()
	if "," in raw_b64 and raw_b64.lower().startswith("data:"):
		raw_b64 = raw_b64.split(",", 1)[1]
	try:
		decoded = base64.b64decode(raw_b64, validate=True)
	except Exception:
		frappe.throw(_("Invalid base64 file content."), frappe.ValidationError)
	if len(decoded) > MAX_IMPORT_FILE_BYTES:
		frappe.throw(_("Import file exceeds the 5MB limit."), frappe.ValidationError)
	if not decoded:
		frappe.throw(_("Import file is empty."), frappe.ValidationError)
	return decoded


def _parse_import_rows(raw_bytes: bytes, filename: str) -> list[dict[str, Any]]:
	lower_name = cstr(filename).strip().lower()
	if lower_name.endswith(".csv"):
		text = raw_bytes.decode("utf-8-sig", errors="replace")
		reader = csv.DictReader(io.StringIO(text))
		if not reader.fieldnames:
			frappe.throw(_("CSV file is missing a header row."), frappe.ValidationError)
		headers = [cstr(h).strip() for h in reader.fieldnames]
		rows = []
		for row in reader:
			cleaned = {headers[i]: cstr(row.get(orig)).strip() for i, orig in enumerate(reader.fieldnames) if headers[i]}
			if any(v for v in cleaned.values()):
				rows.append(cleaned)
	elif lower_name.endswith(".xlsx"):
		from openpyxl import load_workbook

		wb = load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
		ws = wb.active
		raw_iter = ws.iter_rows(values_only=True)
		try:
			header_row = next(raw_iter)
		except StopIteration:
			frappe.throw(_("Excel file is empty."), frappe.ValidationError)
		headers = [cstr(h).strip() for h in header_row]
		if not any(headers):
			frappe.throw(_("Excel file is missing a header row."), frappe.ValidationError)
		rows = []
		for vals in raw_iter:
			cleaned = {headers[i]: cstr(vals[i]).strip() for i in range(len(headers)) if i < len(vals) and headers[i]}
			if any(v for v in cleaned.values()):
				rows.append(cleaned)
	else:
		frappe.throw(_("Only .csv and .xlsx files are supported."), frappe.ValidationError)

	if not rows:
		frappe.throw(_("Import file contains no data rows."), frappe.ValidationError)
	if len(rows) > MAX_IMPORT_ROWS:
		frappe.throw(_("Import file exceeds the 500-row limit per batch."), frappe.ValidationError)
	return rows


def _existing_duplicate_sets(doctype: str) -> tuple[set[str], set[str]]:
	"""Fetch active (non-soft-merged) normalized emails and phones from DB."""
	rows = frappe.db.sql(
		f"""
		SELECT email, phone
		FROM `tab{doctype}`
		WHERE ifnull(merged_into, '') = ''
		  AND (ifnull(email, '') != '' OR ifnull(phone, '') != '')
		""",
		as_dict=True,
	)
	emails: set[str] = set()
	phones: set[str] = set()
	for r in rows:
		em = normalize_email(r.get("email"))
		if em:
			emails.add(em)
		ph = normalize_phone(r.get("phone"))
		if ph:
			phones.add(ph)
	return emails, phones


def _valid_lead_statuses() -> set[str]:
	meta = frappe.get_meta("DoubleT Lead")
	field = meta.get_field("status")
	options = [o.strip() for o in cstr(field.options if field else "").splitlines() if o.strip()]
	return {o for o in options if o != "CONVERTED"}


def _validate_rows(doctype: str, rows: list[dict[str, Any]], current_user: str) -> dict:
	is_mgr = _is_manager(current_user)
	db_emails, db_phones = _existing_duplicate_sets(doctype)
	seen_emails: set[str] = set()
	seen_phones: set[str] = set()
	valid_lead_statuses = _valid_lead_statuses() if doctype == "DoubleT Lead" else set()
	owner_field = "lead_owner" if doctype == "DoubleT Lead" else "contact_owner"

	errors: list[dict] = []
	preview_rows: list[dict] = []
	valid_records: list[dict] = []
	duplicate_count = 0
	error_count = 0

	for idx, raw in enumerate(rows, start=2):
		row_errors: list[dict] = []
		first_name = cstr(raw.get("first_name")).strip()
		if not first_name:
			row_errors.append({"row": idx, "field": "first_name", "reason": _("First Name is required.")})

		raw_email = cstr(raw.get("email")).strip()
		norm_email = None
		if raw_email:
			norm_email = normalize_email(raw_email)
			if not norm_email:
				row_errors.append({"row": idx, "field": "email", "reason": _("Invalid email format.")})

		raw_phone = cstr(raw.get("phone")).strip()
		norm_phone = None
		if raw_phone:
			norm_phone = normalize_phone(raw_phone)
			if not norm_phone:
				row_errors.append({"row": idx, "field": "phone", "reason": _("Invalid phone number.")})

		source = cstr(raw.get("source")).strip()
		if source and not frappe.db.exists("DoubleT Lead Source", source):
			row_errors.append({"row": idx, "field": "source", "reason": _("Lead Source does not exist.")})

		if doctype == "DoubleT Lead":
			campaign = cstr(raw.get("campaign")).strip()
			if campaign and not frappe.db.exists("DoubleT Campaign", campaign):
				row_errors.append({"row": idx, "field": "campaign", "reason": _("Campaign does not exist.")})
			status = cstr(raw.get("status")).strip()
			if status and status not in valid_lead_statuses:
				row_errors.append({"row": idx, "field": "status", "reason": _("Invalid Lead Status for import.")})
		else:
			company = cstr(raw.get("company")).strip()
			if company:
				if not frappe.db.exists("DoubleT Company", company):
					row_errors.append({"row": idx, "field": "company", "reason": _("Company does not exist.")})
				elif not frappe.has_permission("DoubleT Company", "read", company):
					row_errors.append(
						{"row": idx, "field": "company", "reason": _("Not permitted to link this Company.")}
					)

		owner_val = cstr(raw.get(owner_field)).strip()
		if owner_val:
			if not is_mgr and owner_val != current_user:
				row_errors.append(
					{"row": idx, "field": owner_field, "reason": _("Sales User can only assign records to themselves.")}
				)
			elif not _is_active_crm_user(owner_val):
				row_errors.append(
					{"row": idx, "field": owner_field, "reason": _("Assigned owner must be an active CRM user.")}
				)

		if row_errors:
			error_count += 1
			errors.extend(row_errors)
			preview_rows.append(
				{
					"row": idx,
					"first_name": first_name,
					"email": raw_email,
					"phone": raw_phone,
					"status": "error",
					"reason": row_errors[0]["reason"],
				}
			)
			continue

		matched_by = None
		if norm_email and (norm_email in db_emails or norm_email in seen_emails):
			matched_by = "email"
		elif norm_phone and (norm_phone in db_phones or norm_phone in seen_phones):
			matched_by = "phone"

		if matched_by:
			duplicate_count += 1
			reason = _("Duplicate {0} found.").format(matched_by)
			errors.append({"row": idx, "field": matched_by, "reason": reason})
			preview_rows.append(
				{
					"row": idx,
					"first_name": first_name,
					"email": raw_email,
					"phone": raw_phone,
					"status": "duplicate",
					"matched_by": matched_by,
					"reason": reason,
				}
			)
			continue

		if norm_email:
			seen_emails.add(norm_email)
		if norm_phone:
			seen_phones.add(norm_phone)

		payload = {"doctype": doctype}
		for col in IMPORT_COLUMNS[doctype]:
			val = cstr(raw.get(col)).strip()
			if val:
				payload[col] = val
		if norm_email:
			payload["email"] = norm_email
		if norm_phone:
			payload["phone"] = norm_phone

		valid_records.append({"row": idx, "payload": payload})
		preview_rows.append(
			{
				"row": idx,
				"first_name": first_name,
				"email": norm_email or raw_email,
				"phone": norm_phone or raw_phone,
				"status": "valid",
				"reason": "",
			}
		)

	return {
		"total_rows": len(rows),
		"valid_rows": len(valid_records),
		"duplicate_rows": duplicate_count,
		"error_rows": error_count,
		"preview_rows": preview_rows[:100],
		"errors": errors[:200],
		"valid_records": valid_records,
	}


@frappe.whitelist(methods=["GET", "POST"])
def download_import_template(doctype: str, file_format: str = "xlsx"):
	_require_authenticated_user()
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_IMPORT_DOCTYPES:
		frappe.throw(_("Unsupported DocType for import."), frappe.ValidationError)
	frappe.has_permission(dt, "create", throw=True)

	cols = IMPORT_COLUMNS[dt]
	fmt = cstr(file_format or "xlsx").strip().lower()
	slug = dt.lower().replace(" ", "_")

	if fmt == "csv":
		buf = io.StringIO()
		writer = csv.writer(buf)
		writer.writerow(cols)
		content = ("\ufeff" + buf.getvalue()).encode("utf-8")
		frappe.response["type"] = "binary"
		frappe.response["filename"] = f"{slug}_import_template.csv"
		frappe.response["filecontent"] = content
		frappe.response["content_type"] = "text/csv; charset=utf-8"
		return

	from openpyxl import Workbook

	wb = Workbook()
	ws = wb.active
	ws.title = "Template"
	ws.append(cols)
	_auto_fit_worksheet_columns(ws)
	out = io.BytesIO()
	wb.save(out)
	frappe.response["type"] = "binary"
	frappe.response["filename"] = f"{slug}_import_template.xlsx"
	frappe.response["filecontent"] = out.getvalue()
	frappe.response["content_type"] = XLSX_MIME_TYPE


@frappe.whitelist(methods=["POST"])
def validate_import_file(doctype: str, file_content_b64: str, filename: str, duplicate_policy: str = "skip"):
	user = _require_authenticated_user()
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_IMPORT_DOCTYPES:
		frappe.throw(_("Unsupported DocType for import."), frappe.ValidationError)
	frappe.has_permission(dt, "create", throw=True)

	raw_bytes = _decode_import_bytes(file_content_b64)
	rows = _parse_import_rows(raw_bytes, filename)
	res = _validate_rows(dt, rows, user)
	return {
		"doctype": dt,
		"duplicate_policy": cstr(duplicate_policy or "skip").strip().lower(),
		"total_rows": res["total_rows"],
		"valid_rows": res["valid_rows"],
		"duplicate_rows": res["duplicate_rows"],
		"error_rows": res["error_rows"],
		"preview_rows": res["preview_rows"],
		"errors": res["errors"],
	}


@frappe.whitelist(methods=["POST"])
def execute_import_file(doctype: str, file_content_b64: str, filename: str, duplicate_policy: str = "skip"):
	user = _require_authenticated_user()
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_IMPORT_DOCTYPES:
		frappe.throw(_("Unsupported DocType for import."), frappe.ValidationError)
	frappe.has_permission(dt, "create", throw=True)

	policy = cstr(duplicate_policy or "skip").strip().lower()
	if policy != "skip":
		frappe.throw(_("Only 'skip' duplicate policy is supported."), frappe.ValidationError)

	raw_bytes = _decode_import_bytes(file_content_b64)
	rows = _parse_import_rows(raw_bytes, filename)
	res = _validate_rows(dt, rows, user)

	imported_names: list[str] = []
	errors = list(res["errors"])
	failed = res["error_rows"]

	for item in res["valid_records"]:
		row_num = item["row"]
		sp_name = f"cum2a_import_{row_num}"
		saved_msg_log = list(getattr(frappe.local, "message_log", []) or [])
		try:
			frappe.db.savepoint(sp_name)
			doc = frappe.get_doc(item["payload"])
			doc.insert()
			imported_names.append(doc.name)
		except Exception as exc:
			frappe.db.rollback(save_point=sp_name)
			frappe.local.message_log = saved_msg_log
			failed += 1
			errors.append({"row": row_num, "field": "row", "reason": cstr(exc) or _("Failed to insert row.")})

	return {
		"doctype": dt,
		"total": res["total_rows"],
		"imported": len(imported_names),
		"skipped_duplicates": res["duplicate_rows"],
		"failed": failed,
		"imported_names": imported_names,
		"errors": errors[:200],
	}


def _permitted_export_columns(doctype: str) -> list[str]:
	meta = frappe.get_meta(doctype)
	user_perm_levels = set(meta.get_permlevel_access("read", user=frappe.session.user) or [0])
	cols = []
	for fieldname in EXPORT_COLUMNS[doctype]:
		if fieldname in ("name", "modified"):
			cols.append(fieldname)
			continue
		df = meta.get_field(fieldname)
		permlevel = cint(df.permlevel) if df else 0
		if permlevel in user_perm_levels:
			cols.append(fieldname)
	return cols


@frappe.whitelist(methods=["GET", "POST"])
def export_filtered_list(
	doctype: str,
	file_format: str = "csv",
	filters: str | dict | None = None,
	search: str | None = None,
	tag: str | None = None,
):
	_require_authenticated_user()
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_EXPORT_DOCTYPES:
		frappe.throw(_("Unsupported DocType for export."), frappe.ValidationError)

	frappe.has_permission(dt, "read", throw=True)
	frappe.has_permission(dt, "export", throw=True)

	parsed_filters: dict = {}
	if filters:
		if isinstance(filters, str):
			try:
				parsed_filters = json.loads(filters)
			except Exception:
				parsed_filters = {}
		elif isinstance(filters, dict):
			parsed_filters = dict(filters)

	allowed_filter_keys = EXPORT_FILTER_ALLOWLIST.get(dt, set())
	db_filters: dict = {}
	for k, v in (parsed_filters or {}).items():
		if k in allowed_filter_keys and v is not None and cstr(v).strip():
			db_filters[k] = cstr(v).strip()

	tag_val = cstr(tag).strip()
	if tag_val:
		tagged_res = get_tagged_docnames(dt, tag_val)
		tagged_names = tagged_res.get("docnames") or []
		if not tagged_names:
			rows = []
			cols = _permitted_export_columns(dt)
			return _build_export_response(dt, file_format, cols, rows)
		db_filters["name"] = ["in", tagged_names]

	or_filters = None
	search_val = cstr(search).strip()
	if search_val:
		or_filters = {f: ["like", f"%{search_val}%"] for f in SEARCH_FIELDS.get(dt, ["name"])}

	cols = _permitted_export_columns(dt)
	rows = frappe.get_list(
		dt,
		filters=db_filters,
		or_filters=or_filters,
		fields=cols,
		order_by="modified desc",
		limit_page_length=MAX_EXPORT_ROWS,
	)
	return _build_export_response(dt, file_format, cols, rows)


def _build_export_response(doctype: str, file_format: str, cols: list[str], rows: list[dict]):
	fmt = cstr(file_format or "csv").strip().lower()
	slug = doctype.lower().replace(" ", "_")

	if fmt == "xlsx":
		from openpyxl import Workbook

		wb = Workbook()
		ws = wb.active
		ws.title = doctype[:31]
		ws.append([_safe_cell(c) for c in cols])
		for row in rows:
			ws.append([_xlsx_cell_value(row.get(c)) for c in cols])
		_auto_fit_worksheet_columns(ws)
		out = io.BytesIO()
		wb.save(out)
		frappe.response["type"] = "binary"
		frappe.response["filename"] = f"{slug}_export.xlsx"
		frappe.response["filecontent"] = out.getvalue()
		frappe.response["content_type"] = XLSX_MIME_TYPE
		return

	buf = io.StringIO()
	writer = csv.writer(buf)
	writer.writerow([_safe_cell(c) for c in cols])
	for row in rows:
		writer.writerow([_safe_cell(row.get(c)) for c in cols])
	content = ("\ufeff" + buf.getvalue()).encode("utf-8")
	frappe.response["type"] = "binary"
	frappe.response["filename"] = f"{slug}_export.csv"
	frappe.response["filecontent"] = content
	frappe.response["content_type"] = "text/csv; charset=utf-8"
