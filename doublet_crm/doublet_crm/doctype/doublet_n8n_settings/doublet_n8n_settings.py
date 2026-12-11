import re
from urllib.parse import urlsplit

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr

AUTH_HEADER = "Header"
AUTH_HMAC = "HMAC-SHA256"
DEFAULT_AUTH_HEADER = "X-DoubleT-Secret"
RESERVED_HEADERS = {
	"connection", "content-encoding", "content-length", "content-type", "cookie",
	"expect", "host", "idempotency-key", "proxy-authorization", "te", "trailer", "transfer-encoding",
	"upgrade", "x-doublet-signature", "x-doublet-timestamp",
}


POLICY_DEFAULTS = {
	"warm_threshold": 40,
	"hot_threshold": 70,
	"warm_sla_hours": 24,
	"hot_sla_hours": 4,
	"enable_ai_copilot": 1,
	"enable_telegram_alert": 0,
}


def apply_policy_defaults(settings):
	"""A Single never saved with a field has no row; its Int/Check value would read as 0."""
	for field, default in POLICY_DEFAULTS.items():
		stored = frappe.db.sql(
			"select 1 from `tabSingles` where doctype=%s and field=%s", (settings.doctype, field),
		)
		if not stored:
			settings.set(field, default)


def policy_value(settings, field):
	value = settings.get(field)
	return POLICY_DEFAULTS[field] if value is None or value == "" else cint(value)


def get_policy(settings):
	apply_policy_defaults(settings)
	return {
		"warm_threshold": policy_value(settings, "warm_threshold"),
		"hot_threshold": policy_value(settings, "hot_threshold"),
		"warm_sla_hours": policy_value(settings, "warm_sla_hours"),
		"hot_sla_hours": policy_value(settings, "hot_sla_hours"),
		"enable_ai_copilot": bool(policy_value(settings, "enable_ai_copilot")),
		"enable_telegram_alert": bool(policy_value(settings, "enable_telegram_alert")),
	}


def validate_policy(settings):
	values = {field: policy_value(settings, field) for field in POLICY_DEFAULTS}
	if not 0 <= values["warm_threshold"] < values["hot_threshold"] <= 100:
		frappe.throw(_("Thresholds must satisfy 0 <= Warm < Hot <= 100."), frappe.ValidationError)
	if values["warm_sla_hours"] <= 0 or values["hot_sla_hours"] <= 0:
		frappe.throw(_("SLA hours must be greater than 0."), frappe.ValidationError)
	for field in POLICY_DEFAULTS:
		settings.set(field, values[field])


def validate_webhook_url(url, required=False):
	cleaned = cstr(url).strip()
	if not cleaned:
		if required:
			frappe.throw(_("Webhook URL is required when n8n integration is enabled."))
		return ""
	try:
		parsed = urlsplit(cleaned)
		valid = (
			parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username
			and parsed.password is None and not parsed.query and not parsed.fragment
			and not re.search(r"[\s\x00-\x1f\x7f]", cleaned)
		)
		parsed.port  # Validate an explicit port.
	except ValueError:
		valid = False
	if not valid:
		frappe.throw(_("Enter an HTTP or HTTPS webhook URL without credentials, query or fragment."))
	return cleaned


def validate_workflow_url(url):
	cleaned = cstr(url).strip()
	if not cleaned:
		return ""
	try:
		parsed = urlsplit(cleaned)
		valid = (
			parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username
			and parsed.password is None and not re.search(r"[\s\x00-\x1f\x7f]", cleaned)
		)
		parsed.port  # Validate an explicit port.
	except ValueError:
		valid = False
	if not valid:
		frappe.throw(_("Enter a valid HTTP or HTTPS n8n Workflow URL."))
	return cleaned


def validate_auth_header(value):
	header = cstr(value).strip() or DEFAULT_AUTH_HEADER
	if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", header) or header.lower() in RESERVED_HEADERS:
		frappe.throw(_("Enter a custom webhook auth header name."))
	return header


class DoubleTn8nSettings(Document):
	def validate(self):
		self.webhook_url = validate_webhook_url(self.webhook_url, required=bool(cint(self.enabled)))
		self.set("workflow_url", validate_workflow_url(self.get("workflow_url")))
		self.auth_mode = self.auth_mode or AUTH_HEADER
		if self.auth_mode not in {AUTH_HEADER, AUTH_HMAC}:
			frappe.throw(_("Select a supported webhook authentication mode."))
		self.auth_header_name = validate_auth_header(self.auth_header_name)
		validate_policy(self)
		if cint(self.enabled) and not self.has_auth_secret():
			frappe.throw(_("An auth secret is required when n8n is enabled."))
		if self.auth_secret and re.search(r"[\x00-\x1f\x7f]", self.auth_secret):
			frappe.throw(_("The auth secret must be on one line."))

	def has_auth_secret(self):
		return bool(self.get_password("auth_secret", raise_exception=False))
