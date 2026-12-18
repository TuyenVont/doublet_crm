"""Permission-scoped Tags API reusing Frappe Core Tag / Tag Link (EXT-28)."""

import frappe
from frappe import _
from frappe.desk.doctype.tag.tag import add_tag as frappe_add_tag, remove_tag as frappe_remove_tag
from frappe.utils import cint, cstr

from doublet_crm.api.custom_fields import ALLOWED_DOCTYPES


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _validate_doctype(doctype):
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_DOCTYPES:
		frappe.throw(_("Tags are not supported for this DocType."), frappe.ValidationError)
	return dt


def _normalize_tag(tag):
	val = cstr(tag).strip()
	if not val:
		frappe.throw(_("Tag cannot be empty."), frappe.ValidationError)
	if len(val) > 60:
		frappe.throw(_("Tag cannot exceed 60 characters."), frappe.ValidationError)
	if "," in val or any(ord(ch) < 32 for ch in val):
		frappe.throw(_("Tag contains invalid characters."), frappe.ValidationError)
	return val


@frappe.whitelist(methods=["GET", "POST"])
def list_available_tags(doctype, search=None, limit=50):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	frappe.has_permission(dt, "read", throw=True)

	readable_names = frappe.get_list(dt, pluck="name", limit_page_length=0)
	if not readable_names:
		return {"doctype": dt, "tags": []}

	filters = {
		"document_type": dt,
		"document_name": ["in", readable_names],
	}
	search_text = cstr(search).strip()
	if search_text:
		filters["tag"] = ["like", f"%{search_text}%"]

	rows = frappe.get_all(
		"Tag Link",
		filters=filters,
		fields=["tag", "count(name) as count"],
		group_by="tag",
		order_by="count desc, tag asc",
		limit_page_length=min(max(cint(limit) or 50, 1), 200),
	)
	return {
		"doctype": dt,
		"tags": [{"tag": r.tag, "count": cint(r.count)} for r in rows if r.tag],
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_tagged_docnames(doctype, tag):
	"""Return permission-scoped record names matching an exact Tag Link (no LIKE false positives)."""
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	frappe.has_permission(dt, "read", throw=True)
	exact_tag = _normalize_tag(tag)

	matched = frappe.get_all(
		"Tag Link",
		filters={"document_type": dt, "tag": exact_tag},
		pluck="document_name",
		limit_page_length=0,
	)
	if not matched:
		return {"doctype": dt, "tag": exact_tag, "docnames": []}

	readable = frappe.get_list(
		dt,
		filters={"name": ["in", matched]},
		pluck="name",
		limit_page_length=0,
	)
	return {"doctype": dt, "tag": exact_tag, "docnames": readable}


@frappe.whitelist(methods=["GET", "POST"])
def get_record_tags(doctype, docname):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	name = cstr(docname).strip()
	if not name:
		frappe.throw(_("Record name is required."), frappe.ValidationError)

	doc = frappe.get_doc(dt, name)
	doc.check_permission("read")

	tags = frappe.get_all(
		"Tag Link",
		filters={"document_type": dt, "document_name": doc.name},
		pluck="tag",
		order_by="creation asc",
		limit_page_length=100,
	)
	return {
		"doctype": dt,
		"docname": doc.name,
		"can_write": bool(doc.has_permission("write")),
		"tags": tags,
	}


@frappe.whitelist(methods=["POST"])
def add_record_tag(doctype, docname, tag):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	name = cstr(docname).strip()
	if not name:
		frappe.throw(_("Record name is required."), frappe.ValidationError)

	doc = frappe.get_doc(dt, name)
	doc.check_permission("write")

	clean_tag = _normalize_tag(tag)
	frappe_add_tag(clean_tag, dt, doc.name)
	return get_record_tags(dt, doc.name)


@frappe.whitelist(methods=["POST"])
def remove_record_tag(doctype, docname, tag):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	name = cstr(docname).strip()
	if not name:
		frappe.throw(_("Record name is required."), frappe.ValidationError)

	doc = frappe.get_doc(dt, name)
	doc.check_permission("write")

	clean_tag = _normalize_tag(tag)
	frappe_remove_tag(clean_tag, dt, doc.name)
	return get_record_tags(dt, doc.name)
