"""Permission-scoped API for Email Templates (EXT-22) and Quick Replies (CC-06)."""

import json
import re

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt, fmt_money, formatdate

from doublet_crm.doublet_crm.doctype.doublet_quick_reply.doublet_quick_reply import (
	VALID_QUICK_REPLY_CATEGORIES,
	VALID_QUICK_REPLY_CHANNELS,
)
from doublet_crm.permissions import CRM_MANAGER_ROLES

EMAIL_TEMPLATE_DOCTYPE = "DoubleT Email Template"
QUICK_REPLY_DOCTYPE = "DoubleT Quick Reply"

SUPPORTED_CONTEXT_DOCTYPES = {
	"DoubleT Lead",
	"DoubleT Contact",
	"DoubleT Deal",
	"DoubleT Quotation",
	"DoubleT Conversation",
}

ALLOWED_PLACEHOLDERS = (
	{"key": "customer_name", "label": "Customer Name"},
	{"key": "contact_name", "label": "Contact Name"},
	{"key": "company_name", "label": "Company Name"},
	{"key": "lead_name", "label": "Lead Name"},
	{"key": "customer_email", "label": "Customer Email"},
	{"key": "deal_name", "label": "Deal Name"},
	{"key": "quotation_name", "label": "Quotation ID"},
	{"key": "quotation_total", "label": "Quotation Total"},
	{"key": "quotation_valid_until", "label": "Quotation Valid Until"},
	{"key": "quotation_currency", "label": "Quotation Currency"},
	{"key": "agent_name", "label": "Agent Name"},
	{"key": "agent_email", "label": "Agent Email"},
)
ALLOWED_PLACEHOLDER_KEYS = {item["key"] for item in ALLOWED_PLACEHOLDERS}
PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-z0-9_]+)\s*\}\}")
MAX_LIST_LIMIT = 200


def _is_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	if user == "Guest":
		return False
	return bool(set(frappe.get_roles(user)) & CRM_MANAGER_ROLES)


def _require_crm_user():
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("You do not have permission to access message templates."), frappe.PermissionError)
	if _is_manager(user):
		return user, True
	if "Sales User" not in set(frappe.get_roles(user)):
		frappe.throw(_("You do not have permission to access message templates."), frappe.PermissionError)
	return user, False


def _require_template_manager():
	user, manager = _require_crm_user()
	if not manager:
		frappe.throw(_("Only CRM managers can create, edit, or delete templates."), frappe.PermissionError)
	return user


def _parse_payload(data):
	if isinstance(data, str):
		try:
			data = json.loads(data)
		except ValueError:
			frappe.throw(_("Invalid template payload."), frappe.ValidationError)
	if not isinstance(data, dict):
		frappe.throw(_("Invalid template payload."), frappe.ValidationError)
	return data


def _full_name(first_name, last_name, fallback=""):
	return " ".join(part for part in (cstr(first_name).strip(), cstr(last_name).strip()) if part) or cstr(fallback).strip()


def _read_linked(doctype, name):
	if not name or not frappe.db.exists(doctype, name):
		return None
	if not frappe.has_permission(doctype, "read", doc=name):
		return None
	doc = frappe.get_doc(doctype, name)
	doc.apply_fieldlevel_read_permissions()
	return doc


def _format_quotation_total(amount, currency):
	if amount is None or amount == "":
		return ""
	code = cstr(currency).strip()
	formatted = fmt_money(flt(amount), currency=code or None)
	return cstr(formatted).strip()


def _context_values(reference_doctype="", reference_name=""):
	user = frappe.session.user
	agent_full_name, agent_user_email = frappe.db.get_value(
		"User", user, ["full_name", "email"]
	) or (user, "")
	values = {
		"agent_name": cstr(agent_full_name).strip() or user,
		"agent_email": cstr(agent_user_email).strip() or (user if "@" in user else ""),
	}

	ref_dt = cstr(reference_doctype).strip()
	ref_name = cstr(reference_name).strip()
	if not ref_dt and not ref_name:
		return values
	if ref_dt not in SUPPORTED_CONTEXT_DOCTYPES or not ref_name:
		frappe.throw(_("Select a valid CRM record for template context."), frappe.ValidationError)
	if not frappe.db.exists(ref_dt, ref_name):
		frappe.throw(_("The referenced CRM record was not found."), frappe.DoesNotExistError)

	doc = frappe.get_doc(ref_dt, ref_name)
	doc.check_permission("read")
	doc.apply_fieldlevel_read_permissions()

	if ref_dt == "DoubleT Lead":
		lead_label = _full_name(doc.get("first_name"), doc.get("last_name"), doc.name)
		company_label = cstr(doc.get("company")).strip()
		values.update({
			"lead_name": lead_label,
			"company_name": company_label,
			"customer_email": cstr(doc.get("email")).strip(),
			"customer_name": lead_label or company_label,
		})
	elif ref_dt == "DoubleT Contact":
		contact_label = _full_name(doc.get("first_name"), doc.get("last_name"), doc.name)
		company = _read_linked("DoubleT Company", doc.get("company"))
		company_label = cstr(company.get("company_name")).strip() if company else ""
		values.update({
			"contact_name": contact_label,
			"company_name": company_label,
			"customer_email": cstr(doc.get("email")).strip(),
			"customer_name": contact_label,
		})
	elif ref_dt == "DoubleT Deal":
		contact = _read_linked("DoubleT Contact", doc.get("contact"))
		company = _read_linked("DoubleT Company", doc.get("company"))
		contact_label = _full_name(contact.get("first_name"), contact.get("last_name"), contact.name) if contact else ""
		company_label = cstr(company.get("company_name")).strip() if company else ""
		customer_email = (
			(cstr(contact.get("email")).strip() if contact else "")
			or (cstr(company.get("email")).strip() if company else "")
		)
		values.update({
			"deal_name": cstr(doc.get("deal_title") or doc.get("deal_name")).strip() or doc.name,
			"contact_name": contact_label,
			"company_name": company_label,
			"customer_email": customer_email,
			"customer_name": contact_label or company_label,
		})
	elif ref_dt == "DoubleT Quotation":
		contact = _read_linked("DoubleT Contact", doc.get("contact"))
		company = _read_linked("DoubleT Company", doc.get("company"))
		deal = _read_linked("DoubleT Deal", doc.get("deal"))
		contact_label = _full_name(contact.get("first_name"), contact.get("last_name"), contact.name) if contact else ""
		company_label = cstr(company.get("company_name")).strip() if company else ""
		customer_email = (
			(cstr(contact.get("email")).strip() if contact else "")
			or (cstr(company.get("email")).strip() if company else "")
		)
		valid_until = formatdate(doc.get("valid_until")) if doc.get("valid_until") else ""
		values.update({
			"quotation_name": doc.name,
			"quotation_currency": cstr(doc.get("currency")).strip(),
			"quotation_total": _format_quotation_total(doc.get("grand_total"), doc.get("currency")),
			"quotation_valid_until": cstr(valid_until).strip(),
			"deal_name": (cstr(deal.get("deal_title") or deal.get("deal_name")).strip() or deal.name) if deal else "",
			"contact_name": contact_label,
			"company_name": company_label,
			"customer_email": customer_email,
			"customer_name": contact_label or company_label,
		})
	elif ref_dt == "DoubleT Conversation":
		contact = _read_linked("DoubleT Contact", doc.get("contact"))
		lead = _read_linked("DoubleT Lead", doc.get("lead"))
		contact_label = _full_name(contact.get("first_name"), contact.get("last_name"), contact.name) if contact else ""
		lead_label = _full_name(lead.get("first_name"), lead.get("last_name"), lead.name) if lead else ""
		company_label = cstr(lead.get("company")).strip() if lead else ""
		customer_email = (
			(cstr(contact.get("email")).strip() if contact else "")
			or (cstr(lead.get("email")).strip() if lead else "")
		)
		values.update({
			"contact_name": contact_label,
			"lead_name": lead_label,
			"company_name": company_label,
			"customer_email": customer_email,
			"customer_name": contact_label or lead_label or company_label,
		})

	return {key: val for key, val in values.items() if cstr(val).strip()}


def render_safe_template(text, values):
	"""Substitute only allowlisted {{ key }} tokens; keep unknown/missing tokens literal."""
	missing = []
	seen_missing = set()

	def _replace(match):
		key = match.group(1)
		if key not in ALLOWED_PLACEHOLDER_KEYS:
			return match.group(0)
		val = values.get(key)
		if val is None or not cstr(val).strip():
			if key not in seen_missing:
				seen_missing.add(key)
				missing.append(key)
			return match.group(0)
		return cstr(val)

	rendered = PLACEHOLDER_RE.sub(_replace, cstr(text))
	return rendered, missing


def _serialize_email_template(doc):
	return {
		"name": doc.name,
		"template_name": doc.template_name,
		"category": doc.category,
		"subject": doc.subject,
		"body": doc.body,
		"description": doc.description or "",
		"is_active": cint(doc.is_active),
		"sort_order": cint(doc.sort_order),
		"modified": str(doc.modified),
	}


def _serialize_quick_reply(doc):
	return {
		"name": doc.name,
		"title": doc.title,
		"shortcut": doc.shortcut or "",
		"channel": doc.channel,
		"category": doc.category,
		"content": doc.content,
		"is_active": cint(doc.is_active),
		"sort_order": cint(doc.sort_order),
		"modified": str(doc.modified),
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_email_templates(search: str = "", category: str = "", active_only: int | str = 1):
	_user, manager = _require_crm_user()
	filters = {}
	if not manager or cint(active_only):
		filters["is_active"] = 1
	if category:
		filters["category"] = category

	or_filters = None
	term = cstr(search).strip()[:100]
	if term:
		escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
		pattern = f"%{escaped}%"
		or_filters = [
			["template_name", "like", pattern],
			["subject", "like", pattern],
			["description", "like", pattern],
		]

	rows = frappe.get_list(
		EMAIL_TEMPLATE_DOCTYPE,
		filters=filters,
		or_filters=or_filters,
		fields=["name", "template_name", "category", "subject", "body", "description", "is_active", "sort_order", "modified"],
		order_by="sort_order asc, template_name asc, name asc",
		limit_page_length=MAX_LIST_LIMIT,
	)
	return {
		"items": [_serialize_email_template(row) for row in rows],
		"can_manage": manager,
		"placeholders": list(ALLOWED_PLACEHOLDERS),
	}


@frappe.whitelist(methods=["POST"])
def save_email_template(data):
	_require_template_manager()
	payload = _parse_payload(data)
	name = cstr(payload.get("name")).strip()
	if name:
		if not frappe.db.exists(EMAIL_TEMPLATE_DOCTYPE, name):
			frappe.throw(_("Email Template not found."), frappe.DoesNotExistError)
		doc = frappe.get_doc(EMAIL_TEMPLATE_DOCTYPE, name)
		doc.check_permission("write")
	else:
		doc = frappe.new_doc(EMAIL_TEMPLATE_DOCTYPE)
		doc.check_permission("create")

	for field in ("template_name", "category", "subject", "body", "description"):
		if field in payload:
			doc.set(field, payload.get(field))
	if "is_active" in payload:
		doc.is_active = 1 if cint(payload.get("is_active")) else 0
	if "sort_order" in payload:
		doc.sort_order = cint(payload.get("sort_order"))

	doc.save()
	return _serialize_email_template(doc)


@frappe.whitelist(methods=["POST"])
def delete_email_template(name: str):
	_require_template_manager()
	target = cstr(name).strip()
	if not target or not frappe.db.exists(EMAIL_TEMPLATE_DOCTYPE, target):
		frappe.throw(_("Email Template not found."), frappe.DoesNotExistError)
	doc = frappe.get_doc(EMAIL_TEMPLATE_DOCTYPE, target)
	doc.check_permission("delete")
	doc.delete()
	return {"deleted": target}


@frappe.whitelist(methods=["GET", "POST"])
def render_email_template(template_name: str, reference_doctype: str = "", reference_name: str = ""):
	_user, manager = _require_crm_user()
	target = cstr(template_name).strip()
	if not target or not frappe.db.exists(EMAIL_TEMPLATE_DOCTYPE, target):
		frappe.throw(_("Email Template not found."), frappe.DoesNotExistError)

	doc = frappe.get_doc(EMAIL_TEMPLATE_DOCTYPE, target)
	doc.check_permission("read")
	if not cint(doc.is_active) and not manager:
		frappe.throw(_("This email template is inactive."), frappe.PermissionError)

	values = _context_values(reference_doctype, reference_name)
	subject_raw, missing_subject = render_safe_template(doc.subject, values)
	body, missing_body = render_safe_template(doc.body, values)
	subject = re.sub(r"[\r\n]+", " ", subject_raw).strip()
	missing = list(dict.fromkeys([*missing_subject, *missing_body]))

	return {
		"name": doc.name,
		"template_name": doc.template_name,
		"subject": subject,
		"body": body,
		"missing_placeholders": missing,
		"subject_too_long": len(subject) > 140,
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_quick_replies(search: str = "", channel: str = "", category: str = "", active_only: int | str = 1):
	_user, manager = _require_crm_user()
	filters = {}
	if not manager or cint(active_only):
		filters["is_active"] = 1

	channel = cstr(channel).strip()
	if channel:
		if channel not in VALID_QUICK_REPLY_CHANNELS:
			frappe.throw(_("Select a valid Quick Reply channel."), frappe.ValidationError)
		if channel == "All":
			filters["channel"] = "All"
		else:
			filters["channel"] = ["in", ["All", channel]]

	category = cstr(category).strip()
	if category:
		if category not in VALID_QUICK_REPLY_CATEGORIES:
			frappe.throw(_("Select a valid Quick Reply category."), frappe.ValidationError)
		filters["category"] = category

	or_filters = None
	term = cstr(search).strip().lstrip("/")[:100]
	if term:
		escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
		pattern = f"%{escaped}%"
		or_filters = [
			["title", "like", pattern],
			["shortcut", "like", pattern],
			["content", "like", pattern],
		]

	rows = frappe.get_list(
		QUICK_REPLY_DOCTYPE,
		filters=filters,
		or_filters=or_filters,
		fields=["name", "title", "shortcut", "channel", "category", "content", "is_active", "sort_order", "modified"],
		order_by="sort_order asc, title asc, name asc",
		limit_page_length=MAX_LIST_LIMIT,
	)
	return {
		"items": [_serialize_quick_reply(row) for row in rows],
		"can_manage": manager,
		"placeholders": list(ALLOWED_PLACEHOLDERS),
	}


@frappe.whitelist(methods=["POST"])
def save_quick_reply(data):
	_require_template_manager()
	payload = _parse_payload(data)
	name = cstr(payload.get("name")).strip()
	if name:
		if not frappe.db.exists(QUICK_REPLY_DOCTYPE, name):
			frappe.throw(_("Quick Reply not found."), frappe.DoesNotExistError)
		doc = frappe.get_doc(QUICK_REPLY_DOCTYPE, name)
		doc.check_permission("write")
	else:
		doc = frappe.new_doc(QUICK_REPLY_DOCTYPE)
		doc.check_permission("create")

	for field in ("title", "shortcut", "channel", "category", "content"):
		if field in payload:
			doc.set(field, payload.get(field))
	if "is_active" in payload:
		doc.is_active = 1 if cint(payload.get("is_active")) else 0
	if "sort_order" in payload:
		doc.sort_order = cint(payload.get("sort_order"))

	doc.save()
	return _serialize_quick_reply(doc)


@frappe.whitelist(methods=["POST"])
def delete_quick_reply(name: str):
	_require_template_manager()
	target = cstr(name).strip()
	if not target or not frappe.db.exists(QUICK_REPLY_DOCTYPE, target):
		frappe.throw(_("Quick Reply not found."), frappe.DoesNotExistError)
	doc = frappe.get_doc(QUICK_REPLY_DOCTYPE, target)
	doc.check_permission("delete")
	doc.delete()
	return {"deleted": target}


@frappe.whitelist(methods=["GET", "POST"])
def render_quick_reply(quick_reply_name: str, reference_doctype: str = "", reference_name: str = ""):
	_user, manager = _require_crm_user()
	target = cstr(quick_reply_name).strip()
	if not target or not frappe.db.exists(QUICK_REPLY_DOCTYPE, target):
		frappe.throw(_("Quick Reply not found."), frappe.DoesNotExistError)

	doc = frappe.get_doc(QUICK_REPLY_DOCTYPE, target)
	doc.check_permission("read")
	if not cint(doc.is_active) and not manager:
		frappe.throw(_("This quick reply is inactive."), frappe.PermissionError)

	values = _context_values(reference_doctype, reference_name)
	content, missing = render_safe_template(doc.content, values)
	return {
		"name": doc.name,
		"title": doc.title,
		"shortcut": doc.shortcut or "",
		"content": content,
		"missing_placeholders": missing,
	}
