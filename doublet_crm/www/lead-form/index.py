"""Context loader for the public /lead-form capture page."""

import frappe
from frappe.utils import cstr

no_cache = 1
sitemap = 0


def get_context(context):
	context.no_cache = 1
	context.no_breadcrumbs = 1
	context.show_sidebar = 0
	context.title = "Đăng ký tư vấn — DoubleT CRM"
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.embed_mode = cstr(frappe.form_dict.get("embed")).strip().lower() in {"1", "true", "yes"}
	context.base_url = frappe.utils.get_url("/lead-form")
	context.utm_source = cstr(frappe.form_dict.get("utm_source")).strip().lower() or "direct"
	context.utm_medium = cstr(frappe.form_dict.get("utm_medium")).strip().lower() or "web_form"
	context.utm_campaign = cstr(frappe.form_dict.get("utm_campaign")).strip().lower()
	context.utm_content = cstr(frappe.form_dict.get("utm_content")).strip().lower()
	context.utm_term = cstr(frappe.form_dict.get("utm_term")).strip().lower()
	context.lead_source = cstr(frappe.form_dict.get("source")).strip()
	return context
