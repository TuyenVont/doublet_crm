"""Manage Frappe's built-in Webhook and Webhook Request Log records."""

import re
from datetime import timedelta
from urllib.parse import urlsplit

import frappe
from frappe import _
from frappe.utils import cint, cstr, now_datetime

WEBHOOK_DOCTYPE = "Webhook"
WEBHOOK_LOG_DOCTYPE = "Webhook Request Log"
ALLOWED_DOCEVENTS = {
	"after_insert",
	"on_update",
	"on_submit",
	"on_cancel",
	"on_trash",
	"on_update_after_submit",
	"on_change",
}
ALLOWED_METHODS = {"POST", "PUT", "DELETE"}
ALLOWED_STRUCTURES = {"", "Form URL-Encoded", "JSON"}
WEBHOOK_FIELDS = [
	"name",
	"webhook_doctype",
	"webhook_docevent",
	"request_url",
	"request_method",
	"request_structure",
	"webhook_json",
	"condition",
	"enabled",
	"enable_security",
	"modified",
]
LOG_FIELDS = ["name", "webhook", "reference_document", "user", "url", "response", "error", "creation"]
LOG_DETAIL_FIELDS = [
	"name",
	"webhook",
	"reference_document",
	"headers",
	"data",
	"user",
	"url",
	"response",
	"error",
	"creation",
]
ALLOWED_LOG_STATUSES = {"", "ok", "error"}
ALLOWED_LOG_DATE_RANGES = {"", "today", "7d", "30d"}


def _require_system_manager():
	if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
		frappe.throw(_("Only a System Manager can manage Webhooks."), frappe.PermissionError)


def _validate_request_url(url):
	cleaned = cstr(url).strip()
	if not cleaned:
		frappe.throw(_("Request URL is required."), frappe.ValidationError)
	try:
		parsed = urlsplit(cleaned)
		valid = (
			parsed.scheme in {"http", "https"}
			and bool(parsed.hostname)
			and not parsed.username
			and parsed.password is None
			and not re.search(r"[\s\x00-\x1f\x7f]", cleaned)
		)
		parsed.port  # Validate an explicit port if present.
	except ValueError:
		valid = False
	if not valid:
		frappe.throw(
			_("Enter a valid HTTP or HTTPS Request URL without inline credentials."),
			frappe.ValidationError,
		)
	return cleaned


def _secret_configured_map(names):
	if not names:
		return set()
	rows = frappe.db.sql(
		"""
		SELECT name
		FROM `__Auth`
		WHERE doctype = %s AND fieldname = 'webhook_secret' AND name IN %s
		""",
		(WEBHOOK_DOCTYPE, tuple(names)),
	)
	return {row[0] for row in rows if row and row[0]}


def _load_webhook_headers_map(names):
	if not names:
		return {}
	rows = frappe.get_all(
		"Webhook Header",
		filters={"parent": ["in", list(names)], "parenttype": WEBHOOK_DOCTYPE, "parentfield": "webhook_headers"},
		fields=["parent", "key", "value", "idx"],
		order_by="idx asc",
	)
	headers_map = {}
	for row in rows:
		parent = row.get("parent")
		if not parent:
			continue
		headers_map.setdefault(parent, []).append({
			"key": cstr(row.get("key") or ""),
			"value": cstr(row.get("value") or ""),
		})
	return headers_map


def _normalize_webhook_headers(raw_headers):
	if raw_headers is None:
		return None
	if isinstance(raw_headers, str):
		raw_headers = frappe.parse_json(raw_headers)
	if not isinstance(raw_headers, list):
		frappe.throw(_("Webhook headers must be a list of key/value pairs."), frappe.ValidationError)
	cleaned = []
	for item in raw_headers:
		if not isinstance(item, dict):
			frappe.throw(_("Each webhook header must be an object with key and value."), frappe.ValidationError)
		key = cstr(item.get("key")).strip()
		value = cstr(item.get("value") or "")
		if not key and not value.strip():
			continue
		if not key:
			frappe.throw(_("Header key is required when value is provided."), frappe.ValidationError)
		if re.search(r"[\r\n\x00-\x1f\x7f]", key) or re.search(r"[\r\n\x00]", value):
			frappe.throw(_("Webhook header contains invalid control characters."), frappe.ValidationError)
		cleaned.append({"key": key, "value": value})
	return cleaned


def _serialize_webhook(doc, has_secret=None, headers=None):
	if has_secret is None:
		has_secret = bool(doc.get_password("webhook_secret", raise_exception=False))
	if headers is None:
		raw_rows = doc.get("webhook_headers") or []
		headers = [
			{"key": cstr(row.get("key") or ""), "value": cstr(row.get("value") or "")}
			for row in raw_rows
		]
	return {
		"name": doc.get("name"),
		"webhook_doctype": doc.get("webhook_doctype") or "",
		"webhook_docevent": doc.get("webhook_docevent") or "",
		"request_url": doc.get("request_url") or "",
		"request_method": doc.get("request_method") or "POST",
		"request_structure": doc.get("request_structure") or "",
		"webhook_json": doc.get("webhook_json") or "",
		"condition": doc.get("condition") or "",
		"webhook_headers": headers,
		"enabled": bool(cint(doc.get("enabled"))),
		"enable_security": bool(cint(doc.get("enable_security"))),
		"has_secret": bool(has_secret),
		"modified": doc.get("modified"),
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_webhook_doctypes():
	_require_system_manager()
	frappe.has_permission(WEBHOOK_DOCTYPE, "read", throw=True)
	rows = frappe.get_all(
		"DocType",
		filters={"istable": 0, "issingle": 0},
		fields=["name", "module"],
		order_by="name asc",
		limit_page_length=0,
	)
	rows.sort(key=lambda r: (0 if cstr(r.get("module")) == "DoubleT CRM" else 1, cstr(r.get("name")).lower()))
	return [{"name": r["name"], "module": r.get("module") or ""} for r in rows]


@frappe.whitelist(methods=["GET", "POST"])
def list_webhooks():
	_require_system_manager()
	frappe.has_permission(WEBHOOK_DOCTYPE, "read", throw=True)
	rows = frappe.get_all(
		WEBHOOK_DOCTYPE,
		fields=WEBHOOK_FIELDS,
		order_by="modified desc",
	)
	names = [row.get("name") for row in rows if row.get("name")]
	secret_names = _secret_configured_map(names)
	headers_map = _load_webhook_headers_map(names)
	return [
		_serialize_webhook(
			row,
			has_secret=row.get("name") in secret_names,
			headers=headers_map.get(row.get("name"), []),
		)
		for row in rows
	]


@frappe.whitelist(methods=["POST"])
def save_webhook(payload=None):
	_require_system_manager()
	if isinstance(payload, str):
		data = frappe.parse_json(payload)
	else:
		data = payload
	if not isinstance(data, dict):
		frappe.throw(_("Invalid webhook payload."), frappe.ValidationError)

	webhook_name = cstr(data.get("name")).strip()
	webhook_doctype = cstr(data.get("webhook_doctype")).strip()
	webhook_docevent = cstr(data.get("webhook_docevent")).strip()
	request_url = _validate_request_url(data.get("request_url"))
	request_method = cstr(data.get("request_method") or "POST").strip().upper()
	request_structure = cstr(data.get("request_structure") or "").strip()
	webhook_json = cstr(data.get("webhook_json") or "")
	condition = cstr(data.get("condition")).strip() if "condition" in data else None
	webhook_headers = _normalize_webhook_headers(data.get("webhook_headers")) if "webhook_headers" in data else None

	if not webhook_doctype:
		frappe.throw(_("DocType is required."), frappe.ValidationError)
	if not frappe.db.exists("DocType", webhook_doctype):
		frappe.throw(_("DocType {0} does not exist.").format(webhook_doctype), frappe.ValidationError)

	if not webhook_docevent or webhook_docevent not in ALLOWED_DOCEVENTS:
		frappe.throw(_("Invalid document event."), frappe.ValidationError)

	if request_method not in ALLOWED_METHODS:
		frappe.throw(_("Invalid HTTP method."), frappe.ValidationError)

	if request_structure not in ALLOWED_STRUCTURES:
		frappe.throw(_("Invalid request structure."), frappe.ValidationError)

	if webhook_json.strip() and not request_structure:
		request_structure = "JSON"
	if request_structure == "JSON" and not webhook_json.strip():
		frappe.throw(
			_("JSON template is required when Request Structure is JSON."),
			frappe.ValidationError,
		)

	if webhook_name:
		frappe.has_permission(WEBHOOK_DOCTYPE, "write", throw=True)
		if not frappe.db.exists(WEBHOOK_DOCTYPE, webhook_name):
			frappe.throw(_("Webhook {0} not found.").format(webhook_name), frappe.DoesNotExistError)
		doc = frappe.get_doc(WEBHOOK_DOCTYPE, webhook_name)
	else:
		frappe.has_permission(WEBHOOK_DOCTYPE, "create", throw=True)
		doc = frappe.new_doc(WEBHOOK_DOCTYPE)
		requested_name = cstr(data.get("new_name")).strip()
		doc.name = requested_name or f"{webhook_doctype}-{webhook_docevent}-{frappe.generate_hash(length=6).upper()}"

	doc.webhook_doctype = webhook_doctype
	doc.webhook_docevent = webhook_docevent
	doc.request_url = request_url
	doc.request_method = request_method
	doc.request_structure = request_structure
	doc.webhook_json = webhook_json if request_structure == "JSON" else ""
	if condition is not None:
		doc.condition = condition
	if webhook_headers is not None:
		doc.set("webhook_headers", webhook_headers)
	doc.enabled = 1 if cint(data.get("enabled", 1)) else 0
	doc.enable_security = 1 if cint(data.get("enable_security", 0)) else 0

	if "webhook_secret" in data:
		secret = cstr(data.get("webhook_secret")).strip()
		if secret:
			doc.webhook_secret = secret

	if webhook_name:
		doc.save()
	else:
		doc.insert()

	return _serialize_webhook(doc)


@frappe.whitelist(methods=["POST"])
def toggle_webhook(name, enabled):
	_require_system_manager()
	frappe.has_permission(WEBHOOK_DOCTYPE, "write", throw=True)
	webhook_name = cstr(name).strip()
	if not webhook_name or not frappe.db.exists(WEBHOOK_DOCTYPE, webhook_name):
		frappe.throw(_("Webhook {0} not found.").format(webhook_name), frappe.DoesNotExistError)
	doc = frappe.get_doc(WEBHOOK_DOCTYPE, webhook_name)
	doc.enabled = 1 if cint(enabled) else 0
	doc.save()
	return _serialize_webhook(doc)


@frappe.whitelist(methods=["POST"])
def delete_webhook(name):
	_require_system_manager()
	frappe.has_permission(WEBHOOK_DOCTYPE, "delete", throw=True)
	webhook_name = cstr(name).strip()
	if not webhook_name or not frappe.db.exists(WEBHOOK_DOCTYPE, webhook_name):
		frappe.throw(_("Webhook {0} not found.").format(webhook_name), frappe.DoesNotExistError)
	frappe.delete_doc(WEBHOOK_DOCTYPE, webhook_name)
	return {"name": webhook_name, "deleted": True}


def _resolve_log_fields(base_fields):
	meta = frappe.get_meta(WEBHOOK_LOG_DOCTYPE)
	fields = [f for f in base_fields if f in ("name", "creation", "modified") or meta.has_field(f)]
	if meta.has_field("reference_doctype") and "reference_doctype" not in fields:
		fields.append("reference_doctype")
	return fields


def _date_range_start(date_range):
	now = now_datetime()
	if date_range == "today":
		return now.replace(hour=0, minute=0, second=0, microsecond=0)
	if date_range == "7d":
		return now - timedelta(days=7)
	if date_range == "30d":
		return now - timedelta(days=30)
	return None


@frappe.whitelist(methods=["GET", "POST"])
def list_webhook_logs(webhook=None, status=None, search=None, date_range=None, limit=50):
	_require_system_manager()
	frappe.has_permission(WEBHOOK_LOG_DOCTYPE, "read", throw=True)
	page_limit = max(1, min(cint(limit) or 50, 200))

	status_key = cstr(status or "").strip().lower()
	if status_key not in ALLOWED_LOG_STATUSES:
		frappe.throw(_("Invalid log status filter."), frappe.ValidationError)

	range_key = cstr(date_range or "").strip().lower()
	if range_key not in ALLOWED_LOG_DATE_RANGES:
		frappe.throw(_("Invalid date range filter."), frappe.ValidationError)

	filters = []
	webhook_name = cstr(webhook).strip()
	if webhook_name:
		filters.append(["webhook", "=", webhook_name])

	if status_key == "error":
		filters.append(["error", "is", "set"])
	elif status_key == "ok":
		filters.append(["error", "in", ["", None]])

	start_dt = _date_range_start(range_key)
	if start_dt is not None:
		filters.append(["creation", ">=", start_dt])

	or_filters = None
	keyword = cstr(search or "").strip()
	if keyword:
		like_val = f"%{keyword}%"
		or_filters = [
			["webhook", "like", like_val],
			["url", "like", like_val],
			["reference_document", "like", like_val],
			["response", "like", like_val],
			["error", "like", like_val],
		]

	return frappe.get_all(
		WEBHOOK_LOG_DOCTYPE,
		filters=filters,
		or_filters=or_filters,
		fields=_resolve_log_fields(LOG_FIELDS),
		order_by="creation desc",
		limit_page_length=page_limit,
	)


@frappe.whitelist(methods=["GET", "POST"])
def get_webhook_log_detail(name):
	_require_system_manager()
	frappe.has_permission(WEBHOOK_LOG_DOCTYPE, "read", throw=True)
	log_name = cstr(name).strip()
	if not log_name or not frappe.db.exists(WEBHOOK_LOG_DOCTYPE, log_name):
		frappe.throw(_("Webhook Request Log {0} not found.").format(log_name), frappe.DoesNotExistError)
	doc = frappe.get_doc(WEBHOOK_LOG_DOCTYPE, log_name)
	meta = frappe.get_meta(WEBHOOK_LOG_DOCTYPE)
	reference_doctype = (
		doc.get("reference_doctype")
		if meta.has_field("reference_doctype")
		else None
	)
	if not reference_doctype and doc.get("webhook"):
		reference_doctype = frappe.db.get_value(WEBHOOK_DOCTYPE, doc.get("webhook"), "webhook_doctype") or ""
	return {
		"name": doc.name,
		"webhook": doc.get("webhook") or "",
		"reference_doctype": reference_doctype or "",
		"reference_document": doc.get("reference_document") or "",
		"user": doc.get("user") or "",
		"url": doc.get("url") or "",
		"headers": doc.get("headers") or "",
		"data": doc.get("data") or "",
		"response": doc.get("response") or "",
		"error": doc.get("error") or "",
		"creation": doc.get("creation"),
	}
