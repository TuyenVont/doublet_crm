"""Signed n8n service callback. User-facing APIs remain System Manager only."""

import hmac
import json
import re
import time

import frappe
from frappe import _

from doublet_crm.api.n8n import (
	AUTH_HMAC,
	LOG_DOCTYPE,
	SETTINGS_DOCTYPE,
	SIGNATURE_HEADER,
	SIGNED_WINDOW_SECONDS,
	TIMESTAMP_HEADER,
	sign,
)

KEY_PATTERN = re.compile(r"[0-9a-f]{64}")
TOKEN_PATTERN = re.compile(r"[0-9a-f]{32}")
SIGNATURE_PATTERN = re.compile(r"sha256=[0-9a-f]{64}")
TIMESTAMP_PATTERN = re.compile(r"[0-9]{1,12}")


def _deny():
	frappe.throw(_("Invalid n8n callback."), frappe.PermissionError)


def _verified_body():
	raw = frappe.request.get_data(cache=True)
	timestamp = frappe.request.headers.get(TIMESTAMP_HEADER, "")
	signature = frappe.request.headers.get(SIGNATURE_HEADER, "")
	if (
		not raw or len(raw) > 2048 or not TIMESTAMP_PATTERN.fullmatch(timestamp)
		or abs(int(time.time()) - int(timestamp)) > SIGNED_WINDOW_SECONDS
		or not SIGNATURE_PATTERN.fullmatch(signature)
	):
		_deny()
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	secret = settings.get_password("auth_secret", raise_exception=False)
	if settings.auth_mode != AUTH_HMAC or not secret or not hmac.compare_digest(
		signature, sign(secret, timestamp, raw, scope="callback."),
	):
		_deny()
	try:
		payload = json.loads(raw)
	except (ValueError, UnicodeError):
		_deny()
	if not isinstance(payload, dict):
		_deny()
	key, token = payload.get("idempotency_key"), payload.get("claim_token")
	operation = payload.get("operation")
	if (
		not isinstance(key, str) or not KEY_PATTERN.fullmatch(key)
		or not isinstance(token, str) or not TOKEN_PATTERN.fullmatch(token)
		or operation not in ("claim", "sent", "release")
	):
		_deny()
	return key, token, operation


@frappe.whitelist(allow_guest=True, methods=["POST"])
def notification():
	key, token, operation = _verified_body()
	row = frappe.db.get_value(
		LOG_DOCTYPE, {"idempotency_key": key},
		["name", "status", "notification_state", "claim_token"], as_dict=True, for_update=True,
	)
	if not row:
		_deny()
	if operation == "claim":
		if row.notification_state == "Sent":
			return {"status": "already_sent"}
		if row.notification_state == "Claimed":
			return {"status": "pending"}
		if row.status != "Sending":
			_deny()
		frappe.db.set_value(LOG_DOCTYPE, row.name, {"notification_state": "Claimed", "claim_token": token})
		return {"status": "claimed"}

	if row.claim_token != token:
		_deny()
	if row.notification_state == "Sent" and operation == "sent":
		return {"status": "sent"}
	if row.notification_state != "Claimed":
		_deny()
	if operation == "release":
		frappe.db.set_value(LOG_DOCTYPE, row.name, {"notification_state": "", "claim_token": ""})
		return {"status": "released"}
	frappe.db.set_value(LOG_DOCTYPE, row.name, {
		"notification_state": "Sent", "status": "Success", "error_message": "", "response_body": "sent",
	})
	return {"status": "sent"}
