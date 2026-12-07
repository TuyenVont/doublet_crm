"""Minimal n8n webhook configuration, Lead event dispatch, and log/retry APIs."""

import frappe
import requests
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.doublet_crm.doctype.doublet_n8n_settings.doublet_n8n_settings import (
	validate_webhook_url,
)

SETTINGS_DOCTYPE = "DoubleT n8n Settings"
LOG_DOCTYPE = "DoubleT n8n Log"
DEFAULT_AUTH_HEADER = "X-DoubleT-Secret"
DEFAULT_TIMEOUT_SECONDS = 10
MAX_RESPONSE_BODY_CHARS = 2000
MAX_ERROR_MESSAGE_CHARS = 1000


def _require_system_manager():
	if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
		frappe.throw(_("Only a System Manager can manage n8n integrations."), frappe.PermissionError)


def _serialize_settings(doc):
	return {
		"enabled": bool(cint(doc.enabled)),
		"webhook_url": cstr(doc.webhook_url).strip(),
		"auth_header_name": cstr(doc.auth_header_name).strip() or DEFAULT_AUTH_HEADER,
		"auth_secret_configured": bool(doc.has_auth_secret()),
		"trigger_on_lead_create": bool(cint(doc.trigger_on_lead_create)),
		"trigger_on_lead_update": bool(cint(doc.trigger_on_lead_update)),
	}


def _serialize_log(row):
	return {
		"name": row.get("name"),
		"lead_name": row.get("lead_name"),
		"event": row.get("event"),
		"status": row.get("status"),
		"http_status": cint(row.get("http_status")),
		"response_body": cstr(row.get("response_body")),
		"error_message": cstr(row.get("error_message")),
		"retry_count": cint(row.get("retry_count")),
		"creation": row.get("creation"),
		"modified": row.get("modified"),
	}


def _post_to_n8n(webhook_url, payload, auth_header_name=None, auth_secret=None, timeout=DEFAULT_TIMEOUT_SECONDS):
	headers = {"Content-Type": "application/json"}
	header_name = cstr(auth_header_name).strip() or DEFAULT_AUTH_HEADER
	if auth_secret:
		headers[header_name] = auth_secret

	try:
		response = requests.post(webhook_url, json=payload, headers=headers, timeout=timeout)
		status_code = cint(getattr(response, "status_code", 0))
		body = cstr(getattr(response, "text", ""))[:MAX_RESPONSE_BODY_CHARS]
		if 200 <= status_code < 300:
			return {
				"status": "Success",
				"http_status": status_code,
				"response_body": body,
				"error_message": "",
			}
		return {
			"status": "Failed",
			"http_status": status_code,
			"response_body": body,
			"error_message": f"HTTP {status_code}",
		}
	except Exception as exc:
		return {
			"status": "Failed",
			"http_status": 0,
			"response_body": "",
			"error_message": cstr(exc)[:MAX_ERROR_MESSAGE_CHARS] or "Webhook request failed",
		}


@frappe.whitelist()
def get_settings():
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "read", throw=True)
	doc = frappe.get_single(SETTINGS_DOCTYPE)
	return _serialize_settings(doc)


@frappe.whitelist(methods=["POST"])
def save_settings(
	enabled=0,
	webhook_url="",
	auth_header_name=DEFAULT_AUTH_HEADER,
	auth_secret=None,
	trigger_on_lead_create=1,
	trigger_on_lead_update=0,
):
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "write", throw=True)
	doc = frappe.get_single(SETTINGS_DOCTYPE)
	doc.enabled = cint(enabled)
	doc.webhook_url = cstr(webhook_url).strip()
	doc.auth_header_name = cstr(auth_header_name).strip() or DEFAULT_AUTH_HEADER
	if auth_secret is not None and cstr(auth_secret) != "":
		doc.auth_secret = cstr(auth_secret)
	doc.trigger_on_lead_create = cint(trigger_on_lead_create)
	doc.trigger_on_lead_update = cint(trigger_on_lead_update)
	doc.save()
	return _serialize_settings(doc)


@frappe.whitelist(methods=["POST"])
def test_connection():
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "read", throw=True)
	doc = frappe.get_single(SETTINGS_DOCTYPE)
	webhook_url = validate_webhook_url(doc.webhook_url, required=True)
	secret = doc.get_password("auth_secret", raise_exception=False)
	result = _post_to_n8n(
		webhook_url=webhook_url,
		payload={"event": "test", "source": "doublet_crm"},
		auth_header_name=doc.auth_header_name,
		auth_secret=secret,
	)
	return {
		"ok": result["status"] == "Success",
		**result,
	}


@frappe.whitelist()
def get_logs(limit=20):
	_require_system_manager()
	frappe.has_permission(LOG_DOCTYPE, "read", throw=True)
	row_limit = min(max(cint(limit) or 20, 1), 100)
	rows = frappe.get_all(
		LOG_DOCTYPE,
		fields=[
			"name",
			"lead_name",
			"event",
			"status",
			"http_status",
			"response_body",
			"error_message",
			"retry_count",
			"creation",
			"modified",
		],
		order_by="creation desc, name desc",
		limit_page_length=row_limit,
	)
	return [_serialize_log(row) for row in rows]


@frappe.whitelist(methods=["POST"])
def retry_log(log_name):
	_require_system_manager()
	frappe.has_permission(LOG_DOCTYPE, "write", throw=True)
	log = frappe.get_doc(LOG_DOCTYPE, log_name)
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	webhook_url = validate_webhook_url(settings.webhook_url, required=True)
	secret = settings.get_password("auth_secret", raise_exception=False)
	result = _post_to_n8n(
		webhook_url=webhook_url,
		payload={"lead_name": log.lead_name, "event": log.event},
		auth_header_name=settings.auth_header_name,
		auth_secret=secret,
	)
	log.status = result["status"]
	log.http_status = result["http_status"]
	log.response_body = result["response_body"]
	log.error_message = result["error_message"]
	log.retry_count = cint(log.retry_count) + 1
	log.save(ignore_permissions=True)
	return _serialize_log(log.as_dict())


def dispatch_lead_event(lead_name, event):
	try:
		settings = frappe.get_single(SETTINGS_DOCTYPE)
		if not cint(settings.enabled):
			return None
		webhook_url = cstr(settings.webhook_url).strip()
		if not webhook_url:
			return None
		secret = settings.get_password("auth_secret", raise_exception=False)
		result = _post_to_n8n(
			webhook_url=webhook_url,
			payload={"lead_name": lead_name, "event": event},
			auth_header_name=settings.auth_header_name,
			auth_secret=secret,
		)
		log = frappe.get_doc(
			{
				"doctype": LOG_DOCTYPE,
				"lead_name": lead_name,
				"event": event,
				"status": result["status"],
				"http_status": result["http_status"],
				"response_body": result["response_body"],
				"error_message": result["error_message"],
				"retry_count": 0,
			}
		)
		log.insert(ignore_permissions=True)
		return log.name
	except Exception:
		frappe.log_error(frappe.get_traceback(), "DoubleT n8n dispatch_lead_event failed")
		return None


def _enqueue_lead_event(doc, event, trigger_field):
	try:
		settings = frappe.get_single(SETTINGS_DOCTYPE)
		if not cint(settings.enabled):
			return
		if not cint(settings.get(trigger_field)):
			return
		if not cstr(settings.webhook_url).strip():
			return
		frappe.enqueue(
			"doublet_crm.api.n8n.dispatch_lead_event",
			queue="short",
			enqueue_after_commit=True,
			lead_name=doc.name,
			event=event,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "DoubleT n8n enqueue_lead_event failed")


def on_lead_after_insert(doc, method=None):
	_enqueue_lead_event(doc, "lead.created", "trigger_on_lead_create")


def on_lead_on_update(doc, method=None):
	if getattr(doc.flags, "in_insert", False):
		return
	_enqueue_lead_event(doc, "lead.updated", "trigger_on_lead_update")
