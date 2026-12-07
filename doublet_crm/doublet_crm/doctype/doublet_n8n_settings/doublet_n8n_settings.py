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


def validate_auth_header(value):
	header = cstr(value).strip() or DEFAULT_AUTH_HEADER
	if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", header) or header.lower() in RESERVED_HEADERS:
		frappe.throw(_("Enter a custom webhook auth header name."))
	return header


class DoubleTn8nSettings(Document):
	def validate(self):
		self.webhook_url = validate_webhook_url(self.webhook_url, required=bool(cint(self.enabled)))
		self.auth_mode = self.auth_mode or AUTH_HEADER
		if self.auth_mode not in {AUTH_HEADER, AUTH_HMAC}:
			frappe.throw(_("Select a supported webhook authentication mode."))
		self.auth_header_name = validate_auth_header(self.auth_header_name)
		if cint(self.enabled) and not self.has_auth_secret():
			frappe.throw(_("An auth secret is required when n8n is enabled."))
		if self.auth_secret and re.search(r"[\x00-\x1f\x7f]", self.auth_secret):
			frappe.throw(_("The auth secret must be on one line."))

	def has_auth_secret(self):
		return bool(self.get_password("auth_secret", raise_exception=False))
