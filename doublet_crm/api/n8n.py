"""Configure n8n and deliver durable, versioned Lead webhook events."""

import hashlib
import hmac
import json
import time
import uuid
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
	apply_policy_defaults,
	get_policy,
	validate_auth_header,
	validate_webhook_url,
	validate_workflow_url,
)

SETTINGS_DOCTYPE = "DoubleT n8n Settings"
LOG_DOCTYPE = "DoubleT n8n Log"
EVENTS = {"lead.created", "lead.updated"}
ACTIVE_STATUSES = {"Queued", "Sending"}
CLOSED_TASK_STATUSES = ("Done", "Canceled", "Cancelled")
LEAD_DOCTYPE = "DoubleT Lead"
EVENT_LEAD_AI_UPDATED = "doublet_lead_ai_updated"
EVENT_DELIVERY_UPDATED = "doublet_n8n_delivery_updated"
SIGNED_WINDOW_SECONDS = 300
TIMEOUT_SECONDS = 30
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
	workflow_url = cstr(doc.get("workflow_url")).strip()
	try:
		workflow_url = validate_workflow_url(workflow_url)
	except frappe.ValidationError:
		frappe.clear_messages()
		workflow_url = ""
	return {
		"enabled": bool(cint(doc.enabled)),
		"webhook_url": url,
		"workflow_url": workflow_url,
		"auth_mode": doc.auth_mode or AUTH_HEADER,
		"auth_header_name": cstr(doc.auth_header_name).strip() or DEFAULT_AUTH_HEADER,
		"auth_secret_configured": bool(doc.has_auth_secret()),
		"trigger_on_lead_create": bool(cint(doc.trigger_on_lead_create)),
		"trigger_on_lead_update": bool(cint(doc.trigger_on_lead_update)),
		**get_policy(doc),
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
						if chunk.strip() == b"ready":
							outcome = "ready"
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
	workflow_url=None,
	auth_header_name=DEFAULT_AUTH_HEADER,
	auth_secret=None,
	trigger_on_lead_create=1,
	trigger_on_lead_update=0,
	auth_mode=None,
	warm_threshold=None,
	hot_threshold=None,
	warm_sla_hours=None,
	hot_sla_hours=None,
	enable_ai_copilot=None,
	enable_telegram_alert=None,
):
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "write", throw=True)
	doc = frappe.get_single(SETTINGS_DOCTYPE)
	apply_policy_defaults(doc)
	doc.enabled = cint(enabled)
	doc.webhook_url = cstr(webhook_url).strip()
	if workflow_url is not None:
		doc.workflow_url = cstr(workflow_url).strip()
	doc.auth_mode = cstr(auth_mode).strip() or doc.auth_mode or AUTH_HEADER
	doc.auth_header_name = cstr(auth_header_name).strip() or DEFAULT_AUTH_HEADER
	if auth_secret is not None and cstr(auth_secret) != "":
		doc.auth_secret = cstr(auth_secret)
	doc.trigger_on_lead_create = cint(trigger_on_lead_create)
	doc.trigger_on_lead_update = cint(trigger_on_lead_update)
	policy_input = {
		"warm_threshold": warm_threshold, "hot_threshold": hot_threshold,
		"warm_sla_hours": warm_sla_hours, "hot_sla_hours": hot_sla_hours,
		"enable_ai_copilot": enable_ai_copilot, "enable_telegram_alert": enable_telegram_alert,
	}
	for field, value in policy_input.items():
		if value is not None and cstr(value) != "":
			doc.set(field, cint(value))
	doc.save()
	return _serialize_settings(doc)


@frappe.whitelist(methods=["POST"])
def test_connection():
	_require_system_manager()
	frappe.has_permission(SETTINGS_DOCTYPE, "read", throw=True)
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	result = _post_to_n8n(settings, {
		"schema_version": 1, "event": "test", "source": "doublet_crm", "policy": get_policy(settings),
	})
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


def _system_manager_users():
	rows = frappe.get_all(
		"Has Role", filters={"role": "System Manager", "parenttype": "User"}, pluck="parent",
	)
	return {user for user in rows if user not in ("Guest",)} | {"Administrator"}


def _publish_delivery(log_name, lead_name=None, status=None):
	"""Tell System Managers a delivery log changed. Never blocks the caller."""
	try:
		message = {"log_name": log_name, "lead_name": lead_name, "status": status}
		for user in _system_manager_users():
			frappe.publish_realtime(EVENT_DELIVERY_UPDATED, message, user=user, after_commit=True)
	except Exception:
		frappe.log_error(title="DoubleT n8n realtime", message="Could not publish a delivery update.")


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
	_publish_delivery(log.name, log.lead_name, "Queued")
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


def _snapshot(doc, event, nonce=None):
	"""Build a signed-event snapshot. A nonce forces a fresh key for manual re-runs."""
	revision = cstr(doc.creation if event == "lead.created" else doc.modified)
	seed = f"{frappe.local.site}\n{event}\n{doc.name}\n{revision}" + (f"\n{nonce}" if nonce else "")
	event_key = hashlib.sha256(seed.encode()).hexdigest()
	return {
		"schema_version": 1, "source": "doublet_crm", "event": event, "idempotency_key": event_key,
		"occurred_at": revision, "lead_name": doc.name,
		"policy": get_policy(frappe.get_single(SETTINGS_DOCTYPE)),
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
		_publish_delivery(log.name, payload["lead_name"], "Queued")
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
	_publish_delivery(log.name, log.lead_name, "Sending")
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
	elif (
		settings.auth_mode == AUTH_HMAC
		and result["status"] == "Success"
		and cint((payload.get("policy") or {}).get("enable_telegram_alert")) == 1
		and current.notification_state in (None, "", "Pending", "Claimed")
	):
		result.update(status="Failed", error_message="Telegram delivery was not confirmed")
	frappe.db.set_value(LOG_DOCTYPE, current.name, result)
	_publish_delivery(current.name, current.lead_name, result.get("status"))
	return current.name


def dispatch_lead_event(lead_name, event=None, event_name=None, **kwargs):
	"""Worker entry point for queued Lead events and old queued jobs.

	frappe.enqueue() consumes a top-level ``event`` argument, so new jobs pass
	``event_name``. Both spellings are accepted. ``manual=1`` (from
	``trigger_lead_copilot``) always creates a new log with a fresh key.
	"""
	event = event or event_name
	if event not in EVENTS or not cint(frappe.get_single(SETTINGS_DOCTYPE).enabled):
		return None
	if not frappe.db.exists(LEAD_DOCTYPE, lead_name):
		return None
	doc = frappe.get_doc(LEAD_DOCTYPE, lead_name)
	# Old queued update jobs didn't capture a revision or snapshot. The
	# deployment guide calls for draining that queue before migration.
	nonce = uuid.uuid4().hex if cint(kwargs.get("manual")) else None
	log_name, _ = _save_event(_snapshot(doc, event, nonce))
	return deliver_log(log_name)


def _settings_state():
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	return settings, bool(cint(settings.enabled) and settings.has_auth_secret())


@frappe.whitelist(methods=["GET", "POST"])
def get_lead_sync_status(lead_name: str):
	"""Safe n8n/AI status for a Lead; never returns URL, secret or raw response."""
	frappe.has_permission(LEAD_DOCTYPE, "read", lead_name, throw=True)
	_, enabled = _settings_state()
	last = frappe.get_all(
		LOG_DOCTYPE, filters={"lead_name": lead_name}, fields=["status", "event", "creation", "modified"],
		order_by="creation desc, name desc", limit_page_length=1,
	)
	last = last[0] if last else {}
	open_tasks = frappe.get_list(
		"DoubleT Task",
		filters={
			"reference_doctype": LEAD_DOCTYPE, "reference_docname": lead_name,
			"status": ("not in", CLOSED_TASK_STATUSES),
		},
		fields=["name"], limit_page_length=0,
	)
	return {
		"enabled": enabled,
		"last_status": last.get("status"),
		"last_event": last.get("event"),
		"last_time": last.get("modified") or last.get("creation"),
		"open_ai_tasks_count": len(open_tasks),
	}


@frappe.whitelist(methods=["POST"])
def trigger_lead_copilot(lead_name: str):
	"""Queue another n8n run for a Lead the caller may write."""
	frappe.has_permission(LEAD_DOCTYPE, "write", lead_name, throw=True)
	_, enabled = _settings_state()
	if not enabled:
		frappe.throw(_("The n8n integration is not enabled."))
	# Never pass a top-level ``event=`` here: frappe.enqueue() would swallow it.
	frappe.enqueue(
		"doublet_crm.api.n8n.dispatch_lead_event", queue="short", enqueue_after_commit=True,
		lead_name=lead_name, event_name="lead.updated", manual=1,
	)
	return {"queued": True}


def _notify_task_assignee(doc):
	assignee = cstr(doc.assigned_to).strip()
	if not assignee or assignee == "Guest" or not frappe.db.get_value("User", assignee, "enabled"):
		return
	frappe.get_doc({
		"doctype": "Notification Log",
		"subject": _("New task for Lead {0}").format(doc.reference_docname),
		"email_content": _("A follow-up task was created for a Lead assigned to you."),
		"for_user": assignee, "type": "Alert", "document_type": doc.doctype, "document_name": doc.name,
		"from_user": "Administrator",
		"link": f"/doublet-crm/leads/{quote(doc.reference_docname, safe='')}",
	}).insert(ignore_permissions=True)
	lead_owner = frappe.db.get_value(LEAD_DOCTYPE, doc.reference_docname, "lead_owner")
	message = {"lead_name": doc.reference_docname, "task_name": doc.name}
	for user in {assignee, lead_owner} - {None, "", "Guest"}:
		frappe.publish_realtime(EVENT_LEAD_AI_UPDATED, message, user=user, after_commit=True)


def on_task_after_insert(doc, method=None):
	"""In-app notification + realtime hint for Lead follow-up Tasks. Never blocks the save."""
	if doc.reference_doctype != LEAD_DOCTYPE or not doc.reference_docname:
		return
	try:
		_notify_task_assignee(doc)
	except Exception:
		frappe.log_error(title="DoubleT Lead task notification", message="Could not notify the task assignee.")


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
