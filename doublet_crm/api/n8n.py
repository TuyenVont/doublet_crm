"""Configure n8n and deliver durable, versioned Lead webhook events."""

import hashlib
import hmac
import json
import time
from datetime import timedelta
from urllib.parse import quote

import frappe
import requests
from frappe import _
from frappe.utils import cint, cstr, get_datetime, get_url, now_datetime

from doublet_crm.doublet_crm.doctype.doublet_n8n_settings.doublet_n8n_settings import (
	AUTH_HEADER,
	AUTH_HMAC,
	DEFAULT_AUTH_HEADER,
	validate_auth_header,
	validate_webhook_url,
)

SETTINGS_DOCTYPE = "DoubleT n8n Settings"
LOG_DOCTYPE = "DoubleT n8n Log"
EVENTS = {"lead.created", "lead.updated"}
ACTIVE_STATUSES = {"Queued", "Sending"}
SIGNED_WINDOW_SECONDS = 300
TIMEOUT_SECONDS = 10
SIGNATURE_HEADER = "X-DoubleT-Signature"
TIMESTAMP_HEADER = "X-DoubleT-Timestamp"
OUTCOMES = {"ready", "sent", "already_sent", "pending", "rejected"}
LOG_FIELDS = [
	"name", "lead_name", "event", "status", "http_status", "response_body", "error_message",
	"retry_count", "idempotency_key", "notification_state", "creation", "modified",
]


def _require_system_manager():
	if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
		frappe.throw(_("Only a System Manager can manage n8n integrations."), frappe.PermissionError)


def sign(secret, timestamp, body, *, scope=""):
	prefix = f"{scope}{timestamp}.".encode()
	return "sha256=" + hmac.new(secret.encode(), prefix + body, hashlib.sha256).hexdigest()


def _serialize_settings(doc):
	url = cstr(doc.webhook_url).strip()
	try:
		url = validate_webhook_url(url)
	except frappe.ValidationError:
		# Previous versions accepted URLs with inline credentials. Require a
		# replacement without returning the old value to the browser.
		frappe.clear_messages()
		url = ""
	return {
		"enabled": bool(cint(doc.enabled)),
		"webhook_url": url,
		"auth_mode": doc.auth_mode or AUTH_HEADER,
		"auth_header_name": cstr(doc.auth_header_name).strip() or DEFAULT_AUTH_HEADER,
		"auth_secret_configured": bool(doc.has_auth_secret()),
		"trigger_on_lead_create": bool(cint(doc.trigger_on_lead_create)),
		"trigger_on_lead_update": bool(cint(doc.trigger_on_lead_update)),
	}


def _can_retry(row):
	if not row.get("idempotency_key") or row.get("notification_state") == "Claimed":
		return False
	if row.get("status") == "Failed":
		return True
	return (
		row.get("status") in ACTIVE_STATUSES and row.get("modified")
		and get_datetime(row.get("modified")) < now_datetime() - timedelta(minutes=5)
	)


def _serialize_log(row):
	result = {field: row.get(field) for field in LOG_FIELDS}
	if not row.get("idempotency_key"):
		# Legacy logs may contain an arbitrary provider body or exception.
		result.update(response_body="", error_message="")
	result["http_status"] = cint(result["http_status"])
	result["retry_count"] = cint(result["retry_count"])
	result["can_retry"] = bool(_can_retry(row))
	return result


def _delivery_result(status, code=0, outcome="", error=""):
	return {"status": status, "http_status": code, "response_body": outcome, "error_message": error}


def _post_to_n8n(settings, payload):
	try:
		url = validate_webhook_url(settings.webhook_url, required=True)
		secret = settings.get_password("auth_secret", raise_exception=False)
		if not secret:
			return _delivery_result("Failed", error="Webhook auth secret is required")
		mode = settings.auth_mode or AUTH_HEADER
		body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
		headers = {"Content-Type": "application/json"}
		if payload.get("idempotency_key"):
			headers["Idempotency-Key"] = payload["idempotency_key"]
		if mode == AUTH_HMAC:
			timestamp = str(int(time.time()))
			headers[TIMESTAMP_HEADER] = timestamp
			headers[SIGNATURE_HEADER] = sign(secret, timestamp, body)
		elif mode == AUTH_HEADER:
			headers[validate_auth_header(settings.auth_header_name)] = secret
		else:
			return _delivery_result("Failed", error="Unsupported webhook authentication mode")

		with requests.post(
			url, data=body, headers=headers, timeout=TIMEOUT_SECONDS, allow_redirects=False, stream=True,
		) as response:
			code = response.status_code
			# Read only a bounded acknowledgement. Arbitrary response content
			# and request exception details can contain credentials.
			outcome = ""
			if mode == AUTH_HMAC:
				chunk = next(response.iter_content(chunk_size=1025), b"")
				if len(chunk) <= 1024:
					try:
						ack = json.loads(chunk)
						state = ack.get("status") if isinstance(ack, dict) else None
						if isinstance(state, str) and state in OUTCOMES:
							outcome = state
					except (ValueError, UnicodeError):
						pass
			if 200 <= code < 300:
				return _delivery_result("Success", code, outcome)
			return _delivery_result("Failed", code, outcome, f"HTTP {code}")
	except requests.Timeout:
		return _delivery_result("Failed", error="Webhook request timed out")
	except (requests.RequestException, OSError):
		return _delivery_result("Failed", error="Webhook transport failed")
	except (frappe.ValidationError, ValueError):
		frappe.clear_messages()
		return _delivery_result("Failed", error="Invalid webhook configuration")


@frappe.whitelist(methods=["GET", "POST"])
def get_settings():
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "read", throw=True)
	return _serialize_settings(frappe.get_single(SETTINGS_DOCTYPE))


@frappe.whitelist(methods=["POST"])
def save_settings(
	enabled=0,
	webhook_url="",
	auth_header_name=DEFAULT_AUTH_HEADER,
	auth_secret=None,
	trigger_on_lead_create=1,
	trigger_on_lead_update=0,
	auth_mode=None,
):
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "write", throw=True)
	doc = frappe.get_single(SETTINGS_DOCTYPE)
	doc.enabled = cint(enabled)
	doc.webhook_url = cstr(webhook_url).strip()
	doc.auth_mode = cstr(auth_mode).strip() or doc.auth_mode or AUTH_HEADER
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
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	result = _post_to_n8n(settings, {"schema_version": 1, "event": "test", "source": "doublet_crm"})
	if settings.auth_mode == AUTH_HMAC and result["status"] == "Success" and result["response_body"] != "ready":
		result.update(status="Failed", error_message="Signed workflow did not acknowledge the test")
	return {"ok": result["status"] == "Success", **result}


@frappe.whitelist(methods=["GET", "POST"])
def get_logs(limit=20):
	_require_system_manager()
	row_limit = min(max(cint(limit) or 20, 1), 100)
	rows = frappe.get_list(
		LOG_DOCTYPE, fields=LOG_FIELDS, order_by="creation desc, name desc", limit_page_length=row_limit,
	)
	return [_serialize_log(row) for row in rows]


def _queue_delivery(log_name):
	frappe.enqueue(
		"doublet_crm.api.n8n.deliver_log", queue="short", enqueue_after_commit=True, log_name=log_name,
	)


@frappe.whitelist(methods=["POST"])
def retry_log(log_name: str):
	_require_system_manager()
	log = frappe.get_doc(LOG_DOCTYPE, log_name, for_update=True)
	log.check_permission("read")
	if not _can_retry(log):
		return _serialize_log(log)
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	if not cint(settings.enabled) or not settings.has_auth_secret():
		frappe.throw(_("Enable the n8n integration and configure its secret before retrying."))
	validate_webhook_url(settings.webhook_url, required=True)
	frappe.db.set_value(LOG_DOCTYPE, log.name, {
		"status": "Queued", "retry_count": cint(log.retry_count) + 1,
		"http_status": 0, "error_message": "", "response_body": "",
	})
	_queue_delivery(log.name)
	return _serialize_log(frappe.get_doc(LOG_DOCTYPE, log.name, for_update=True))


def _lead_context(doc):
	return {
		"name": doc.name,
		"display_name": " ".join(filter(None, (doc.first_name, doc.last_name))) or doc.name,
		"company_name": doc.company_name or None,
		"source": doc.source or None,
		"status": doc.status or None,
		"owner": doc.lead_owner or None,
		"scoring": {
			"score": doc.get("lead_score"),
			"threshold": doc.get("lead_score_threshold"),
			"qualified": doc.get("lead_score_qualified"),
		},
	}


def _snapshot(doc, event):
	revision = cstr(doc.creation if event == "lead.created" else doc.modified)
	event_key = hashlib.sha256(f"{frappe.local.site}\n{event}\n{doc.name}\n{revision}".encode()).hexdigest()
	return {
		"schema_version": 1, "source": "doublet_crm", "event": event, "idempotency_key": event_key,
		"occurred_at": revision, "lead_name": doc.name,
		"lead": {
			**_lead_context(doc),
			"url": get_url(f"/doublet-crm/leads/{quote(doc.name, safe='')}"),
		},
	}


def _save_event(payload):
	key = payload["idempotency_key"]
	if existing := frappe.db.get_value(LOG_DOCTYPE, {"idempotency_key": key}, "name"):
		return existing, False
	savepoint = "n8n_event_insert"
	frappe.db.savepoint(savepoint)
	try:
		log = frappe.get_doc({
			"doctype": LOG_DOCTYPE, "lead_name": payload["lead_name"], "event": payload["event"],
			"status": "Queued", "idempotency_key": key, "payload_json": frappe.as_json(payload),
		}).insert(ignore_permissions=True)
		return log.name, True
	except (frappe.DuplicateEntryError, frappe.UniqueValidationError):
		frappe.db.rollback(save_point=savepoint)
		existing = frappe.db.get_value(LOG_DOCTYPE, {"idempotency_key": key}, "name", for_update=True)
		if not existing:
			raise
		frappe.clear_messages()
		return existing, False


def deliver_log(log_name):
	"""Worker entry point. Commit before HTTP so the receiver can claim the log."""
	log = frappe.get_doc(LOG_DOCTYPE, log_name, for_update=True)
	if log.status != "Queued":
		return log.name
	attempt = cint(log.retry_count)
	payload = json.loads(log.payload_json)
	frappe.db.set_value(LOG_DOCTYPE, log.name, "status", "Sending")
	frappe.db.commit()
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	result = (
		_post_to_n8n(settings, payload) if cint(settings.enabled)
		else _delivery_result("Failed", error="n8n integration is disabled")
	)
	current = frappe.get_doc(LOG_DOCTYPE, log.name, for_update=True)
	if cint(current.retry_count) != attempt or (
		current.status != "Sending" and current.notification_state != "Sent"
	):
		return current.name
	if current.notification_state == "Sent":
		result.update(status="Success", error_message="")
	elif settings.auth_mode == AUTH_HMAC and result["status"] == "Success":
		result.update(status="Failed", error_message="Telegram delivery was not confirmed")
	frappe.db.set_value(LOG_DOCTYPE, current.name, result)
	return current.name


def dispatch_lead_event(lead_name, event):
	"""Compatibility entry point for queued jobs created before this release."""
	if event not in EVENTS or not cint(frappe.get_single(SETTINGS_DOCTYPE).enabled):
		return None
	if not frappe.db.exists("DoubleT Lead", lead_name):
		return None
	doc = frappe.get_doc("DoubleT Lead", lead_name)
	# Old queued update jobs didn't capture a revision or snapshot. The
	# deployment guide calls for draining that queue before migration.
	log_name, _ = _save_event(_snapshot(doc, event))
	return deliver_log(log_name)


def _enqueue_lead_event(doc, event, trigger_field):
	try:
		settings = frappe.get_single(SETTINGS_DOCTYPE)
		if not (cint(settings.enabled) and cint(settings.get(trigger_field)) and settings.has_auth_secret()):
			return
		log_name, created = _save_event(_snapshot(doc, event))
		if created:
			_queue_delivery(log_name)
	except Exception:
		# Keep exception details out of logs: they may contain request/DB data.
		frappe.log_error(
			title="DoubleT n8n Lead event",
			message="Could not queue a Lead event. Check integration settings and the short queue.",
		)


def on_lead_after_insert(doc, method=None):
	_enqueue_lead_event(doc, "lead.created", "trigger_on_lead_create")


def on_lead_on_update(doc, method=None):
	if doc.flags.in_insert:
		return
	previous = doc.get_doc_before_save()
	if not previous:
		return
	scoring_inputs_changed = any(previous.get(field) != doc.get(field) for field in ("email", "phone", "notes"))
	if scoring_inputs_changed or _lead_context(previous) != _lead_context(doc):
		_enqueue_lead_event(doc, "lead.updated", "trigger_on_lead_update")
