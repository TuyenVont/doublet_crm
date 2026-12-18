"""Permission-scoped API for Contact-Company N-N relationships (EXT-01)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.doublet_crm.doctype.doublet_contact.doublet_contact import contact_belongs_to_company


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _serialize_contact_company_row(row):
	company_name = cstr(row.get("company")).strip()
	base = {
		"name": row.get("name"),
		"company": company_name,
		"role_title": cstr(row.get("role_title")).strip(),
		"is_primary": cint(row.get("is_primary")),
		"is_active": cint(row.get("is_active", 1)),
		"notes": cstr(row.get("notes")).strip(),
	}
	if not company_name or not frappe.db.exists("DoubleT Company", company_name):
		return {
			**base,
			"company_name": "",
			"industry": "",
			"phone": "",
			"email": "",
			"restricted": True,
		}

	company_doc = frappe.get_doc("DoubleT Company", company_name)
	if not frappe.has_permission("DoubleT Company", "read", doc=company_doc):
		return {
			**base,
			"company": "",
			"company_name": "",
			"industry": "",
			"phone": "",
			"email": "",
			"restricted": True,
		}

	return {
		**base,
		"company_name": cstr(company_doc.company_name).strip() or company_doc.name,
		"industry": cstr(company_doc.industry).strip(),
		"phone": cstr(company_doc.phone).strip(),
		"email": cstr(company_doc.email).strip(),
		"restricted": False,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_contact_companies(contact):
	_require_authenticated_user()
	contact_name = cstr(contact).strip()
	if not contact_name:
		frappe.throw(_("Contact is required."), frappe.ValidationError)

	contact_doc = frappe.get_doc("DoubleT Contact", contact_name)
	contact_doc.check_permission("read")

	rows = list(contact_doc.get("companies") or [])
	if not rows and contact_doc.company:
		rows = [{"name": None, "company": contact_doc.company, "role_title": contact_doc.job_title, "is_primary": 1, "is_active": 1, "notes": ""}]

	return {
		"contact": contact_doc.name,
		"primary_company": contact_doc.company,
		"can_write": bool(contact_doc.has_permission("write")),
		"companies": [_serialize_contact_company_row(r) for r in rows],
	}


@frappe.whitelist(methods=["POST"])
def save_contact_companies(contact, companies=None):
	_require_authenticated_user()
	contact_name = cstr(contact).strip()
	if not contact_name:
		frappe.throw(_("Contact is required."), frappe.ValidationError)

	contact_doc = frappe.get_doc("DoubleT Contact", contact_name)
	contact_doc.check_permission("write")

	if companies is None:
		companies = []
	elif isinstance(companies, str):
		companies = frappe.parse_json(companies)

	if not isinstance(companies, list):
		frappe.throw(_("Companies payload must be a list."), frappe.ValidationError)

	preserved_restricted = []
	for existing_row in contact_doc.get("companies") or []:
		comp = cstr(existing_row.get("company")).strip()
		if comp and (not frappe.db.exists("DoubleT Company", comp) or not frappe.has_permission("DoubleT Company", "read", comp)):
			preserved_restricted.append({
				"company": comp,
				"role_title": cstr(existing_row.get("role_title")).strip() or None,
				"is_primary": cint(existing_row.get("is_primary")),
				"is_active": cint(existing_row.get("is_active", 1)),
				"notes": cstr(existing_row.get("notes")).strip() or None,
			})

	payload_has_primary = any(
		cint(item.get("is_primary")) and cint(item.get("is_active", 1))
		for item in companies
		if isinstance(item, dict) and cstr(item.get("company")).strip()
	)

	contact_doc.set("companies", [])
	for restricted_row in preserved_restricted:
		if payload_has_primary:
			restricted_row["is_primary"] = 0
		contact_doc.append("companies", restricted_row)

	for item in companies:
		if not isinstance(item, dict):
			frappe.throw(_("Each Contact Company entry must be an object."), frappe.ValidationError)
		comp = cstr(item.get("company")).strip()
		if not comp:
			continue
		if not frappe.has_permission("DoubleT Company", "read", comp):
			frappe.throw(_("You do not have permission to use this Company."), frappe.PermissionError)
		contact_doc.append(
			"companies",
			{
				"company": comp,
				"role_title": cstr(item.get("role_title")).strip() or None,
				"is_primary": 1 if cint(item.get("is_primary")) else 0,
				"is_active": 1 if cint(item.get("is_active", 1)) else 0,
				"notes": cstr(item.get("notes")).strip() or None,
			},
		)

	contact_doc.save()
	return get_contact_companies(contact_doc.name)


@frappe.whitelist(methods=["GET", "POST"])
def get_company_contacts(company, search=None, include_inactive=0, start=0, page_length=20):
	_require_authenticated_user()
	company_name = cstr(company).strip()
	if not company_name:
		frappe.throw(_("Company is required."), frappe.ValidationError)

	company_doc = frappe.get_doc("DoubleT Company", company_name)
	company_doc.check_permission("read")

	offset = max(cint(start), 0)
	limit = min(max(cint(page_length) or 20, 1), 100)
	include_inactive_flag = bool(cint(include_inactive))
	search_text = cstr(search).strip()

	child_filters = {"company": company_name, "parenttype": "DoubleT Contact"}
	if not include_inactive_flag:
		child_filters["is_active"] = 1

	child_rows = frappe.get_all(
		"DoubleT Contact Company",
		filters=child_filters,
		fields=["parent", "role_title", "is_primary", "is_active"],
		limit_page_length=0,
	)
	child_by_contact = {r.parent: r for r in child_rows}

	legacy_names = frappe.get_all(
		"DoubleT Contact",
		filters={"company": company_name},
		pluck="name",
		limit_page_length=0,
	)
	candidate_names = sorted(set(child_by_contact.keys()) | set(legacy_names))
	if not candidate_names:
		return {
			"company": company_doc.name,
			"contacts": [],
			"has_more": False,
			"next_start": offset,
			"total": 0,
		}

	filters = [["DoubleT Contact", "name", "in", candidate_names]]
	or_filters = None
	if search_text:
		like_pattern = f"%{search_text}%"
		or_filters = [
			["DoubleT Contact", "first_name", "like", like_pattern],
			["DoubleT Contact", "last_name", "like", like_pattern],
			["DoubleT Contact", "email", "like", like_pattern],
			["DoubleT Contact", "phone", "like", like_pattern],
		]

	readable_contacts = frappe.get_list(
		"DoubleT Contact",
		filters=filters,
		or_filters=or_filters,
		fields=["name", "first_name", "last_name", "email", "phone", "job_title", "company"],
		order_by="modified desc, name asc",
		start=offset,
		page_length=limit + 1,
	)

	has_more = len(readable_contacts) > limit
	page_rows = readable_contacts[:limit]

	results = []
	for contact in page_rows:
		rel = child_by_contact.get(contact.name)
		full_name = " ".join(
			part for part in (cstr(contact.first_name).strip(), cstr(contact.last_name).strip()) if part
		)
		results.append({
			"name": contact.name,
			"contact_name": full_name or contact.name,
			"first_name": cstr(contact.first_name).strip(),
			"last_name": cstr(contact.last_name).strip(),
			"email": cstr(contact.email).strip(),
			"phone": cstr(contact.phone).strip(),
			"job_title": cstr(contact.job_title).strip(),
			"primary_company": cstr(contact.company).strip(),
			"role_title": cstr(rel.role_title).strip() if rel else cstr(contact.job_title).strip(),
			"is_primary": cint(rel.is_primary) if rel else (1 if contact.company == company_name else 0),
			"is_active": cint(rel.is_active) if rel else 1,
		})

	return {
		"company": company_doc.name,
		"contacts": results,
		"has_more": has_more,
		"next_start": offset + len(page_rows),
	}
