from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr


def validate_webhook_url(url, required=False):
	cleaned = cstr(url).strip()
	if not cleaned:
		if required:
			frappe.throw(_("Webhook URL is required when n8n integration is enabled."), frappe.ValidationError)
		return ""
	parsed = urlparse(cleaned)
	if parsed.scheme not in {"http", "https"} or not parsed.netloc:
		frappe.throw(_("Webhook URL must be a valid http:// or https:// URL."), frappe.ValidationError)
	return cleaned


class DoubleTn8nSettings(Document):
	def validate(self):
		self.webhook_url = validate_webhook_url(self.webhook_url, required=bool(cint(self.enabled)))
		self.auth_header_name = cstr(self.auth_header_name).strip() or "X-DoubleT-Secret"

	def has_auth_secret(self):
		return bool(self.get_password("auth_secret", raise_exception=False))
