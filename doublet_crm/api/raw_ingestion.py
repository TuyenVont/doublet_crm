"""Sample Raw Payload Webhook Ingestion API with HMAC-SHA256 verification and async queue."""

from __future__ import annotations

import hashlib
import hmac
import json

import frappe
from frappe import _
from frappe.utils import cstr

from doublet_crm.api.duplicate_merge import normalize_email, normalize_phone
from doublet_crm.api.public_lead_form import (
	LEAD_DOCTYPE,
	MAX_NOTES_LEN,
	MAX_TEXT_LEN,
	_find_duplicate_lead,
	_resolve_lead_source,
	_split_full_name,
)
from doublet_crm.marketing_attribution import normalize_utm_value

SIGNATURE_HEADER = "X-DoubleT-Signature"
SECRET_CONF_KEY = "doublet_raw_webhook_secret"
DEFAULT_UTM_SOURCE = "direct"
DEFAULT_UTM_MEDIUM = "webhook_raw"
IDEMPOTENCY_TTL_SECONDS = 86400
MAX_RAW_BYTES = 262144
WORKER_METHOD = "doublet_crm.api.raw_ingestion.process_raw_lead_payload"


def _set_http_status(code: int) -> None:
	if hasattr(frappe, "local") and isinstance(getattr(frappe.local, "response", None), dict):
		frappe.local.response["http_status_code"] = code


def _deny(message: str = "Invalid or missing webhook signature.") -> None:
	_set_http_status(403)
	frappe.throw(_(message), frappe.PermissionError)


def _get_webhook_secret() -> str:
	"""Read shared secret from site config only (no hard-coded fallback)."""
	secret = cstr((getattr(frappe, "conf", None) or {}).get(SECRET_CONF_KEY)).strip()
	if not secret:
		_deny("Raw webhook secret is not configured.")
	return secret


def _get_raw_request_body() -> bytes:
	req = getattr(frappe, "request", None)
	if not req:
		return b""
	data = req.get_data(cache=True)
	if isinstance(data, str):
		return data.encode("utf-8")
	return bytes(data or b"")


def _get_signature_header() -> str:
	req = getattr(frappe, "request", None)
	if not req or not getattr(req, "headers", None):
		return ""
	return cstr(req.headers.get(SIGNATURE_HEADER, "")).strip()


def compute_signature(secret: str, raw_bytes: bytes) -> str:
	"""Compute lowercase hex HMAC-SHA256 digest for raw payload bytes."""
	return hmac.new(secret.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()


def verify_signature(secret: str, raw_bytes: bytes, signature: str) -> bool:
	"""Verify X-DoubleT-Signature header (supports raw hex or 'sha256=<hex>')."""
	provided = cstr(signature).strip().lower()
	if provided.startswith("sha256="):
		provided = provided[7:]
	if not provided or not raw_bytes or not secret:
		return False
	expected = compute_signature(secret, raw_bytes)
	return hmac.compare_digest(provided, expected)


def _idempotency_key(event_id: str) -> str:
	return f"doublet_raw_lead_event:{event_id}"


@frappe.whitelist(allow_guest=True, methods=["POST"])
def ingest_raw_lead_webhook():
	"""Verify HMAC-SHA256 on raw request bytes, deduplicate event_id, and enqueue processing."""
	secret = _get_webhook_secret()
	raw_bytes = _get_raw_request_body()
	if not raw_bytes or len(raw_bytes) > MAX_RAW_BYTES:
		_deny("Invalid webhook payload size.")

	signature = _get_signature_header()
	if not verify_signature(secret, raw_bytes, signature):
		_deny()

	try:
		payload = json.loads(raw_bytes.decode("utf-8"))
	except (ValueError, UnicodeDecodeError):
		_set_http_status(400)
		frappe.throw(_("Invalid JSON payload."), frappe.ValidationError)

	if not isinstance(payload, dict):
		_set_http_status(400)
		frappe.throw(_("JSON payload must be an object."), frappe.ValidationError)

	event_id = cstr(payload.get("event_id")).strip()[:MAX_TEXT_LEN]
	if not event_id:
		_set_http_status(400)
		frappe.throw(_("Missing required field: event_id."), frappe.ValidationError)

	cache = frappe.cache()
	cache_key = _idempotency_key(event_id)
	if cache.get_value(cache_key, expires=True):
		return {"status": "duplicate", "event_id": event_id}

	cache.set_value(cache_key, 1, expires_in_sec=IDEMPOTENCY_TTL_SECONDS)
	try:
		frappe.enqueue(
			WORKER_METHOD,
			queue="short",
			payload=payload,
			event_id=event_id,
		)
	except Exception:
		cache.delete_value(cache_key)
		raise

	_set_http_status(202)
	return {"status": "queued", "event_id": event_id}


def _first_present(data: dict, keys: tuple[str, ...]) -> str:
	for key in keys:
		val = cstr(data.get(key)).strip()
		if val:
			return val
	return ""


def _extract_utm(payload: dict) -> dict[str, str | None]:
	nested = payload.get("utm") if isinstance(payload.get("utm"), dict) else {}

	def _pick(key: str, default: str | None = None) -> str | None:
		raw = payload.get(key)
		if not cstr(raw).strip():
			raw = nested.get(key)
		val = normalize_utm_value(raw) or default
		return val[:MAX_TEXT_LEN] if val else None

	return {
		"utm_source": _pick("utm_source", DEFAULT_UTM_SOURCE),
		"utm_medium": _pick("utm_medium", DEFAULT_UTM_MEDIUM),
		"utm_campaign": _pick("utm_campaign"),
		"utm_content": _pick("utm_content"),
		"utm_term": _pick("utm_term"),
	}


def process_raw_lead_payload(payload: dict | str, event_id: str | None = None) -> dict:
	"""Background worker: normalize heterogeneous raw JSON and create DoubleT Lead safely."""
	if isinstance(payload, str):
		payload = json.loads(payload)
	if not isinstance(payload, dict):
		frappe.throw(_("Payload must be a JSON object."), frappe.ValidationError)

	raw_name = _first_present(payload, ("full_name", "customer_name", "name"))
	if not raw_name:
		first = cstr(payload.get("first_name")).strip()
		last = cstr(payload.get("last_name")).strip()
		raw_name = " ".join(part for part in (first, last) if part)
	cleaned_name = " ".join(raw_name.split())
	if len(cleaned_name) < 2:
		frappe.throw(_("Missing or invalid lead name."), frappe.ValidationError)

	raw_phone = _first_present(payload, ("phone", "tel", "mobile", "phone_number"))
	norm_phone = normalize_phone(raw_phone)
	if not norm_phone:
		frappe.throw(_("Missing or invalid phone number."), frappe.ValidationError)

	raw_email = _first_present(payload, ("email", "mail"))
	norm_email = normalize_email(raw_email) if raw_email else None

	existing = _find_duplicate_lead(norm_phone, norm_email)
	if existing:
		return {"status": "duplicate", "event_id": event_id, "lead": existing}

	first_name, last_name = _split_full_name(cleaned_name)
	utm = _extract_utm(payload)
	company_name = _first_present(payload, ("company_name", "company"))[:MAX_TEXT_LEN] or None
	notes = _first_present(payload, ("notes", "message", "comment"))[:MAX_NOTES_LEN]
	if event_id:
		tag = f"[Raw Webhook] event_id={cstr(event_id).strip()[:MAX_TEXT_LEN]}"
		notes = f"{notes}\n\n{tag}" if notes else tag

	resolved_source = _resolve_lead_source(_first_present(payload, ("source", "lead_source")))

	doc = frappe.get_doc({
		"doctype": LEAD_DOCTYPE,
		"first_name": first_name,
		"last_name": last_name,
		"phone": norm_phone,
		"email": norm_email,
		"company_name": company_name,
		"source": resolved_source,
		"utm_source": utm["utm_source"],
		"utm_medium": utm["utm_medium"],
		"utm_campaign": utm["utm_campaign"],
		"utm_content": utm["utm_content"],
		"utm_term": utm["utm_term"],
		"status": "NEW",
		"notes": notes,
	})
	doc.flags.allow_utm_fallback = True
	doc.flags.require_explicit_utm = False
	doc.insert(ignore_permissions=True)

	return {"status": "created", "event_id": event_id, "lead": doc.name}
