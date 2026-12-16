"""Permission-scoped API for Deal Contact Roles (EXT-02)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.doublet_crm.doctype.doublet_deal.doublet_deal import DEAL_CONTACT_ROLES


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _deal_contacts_permlevel(deal_doc):
	field = deal_doc.meta.get_field("deal_contacts")
	return cint(field.permlevel) if field else 0


def _has_deal_contacts_permlevel(deal_doc, ptype):
	if frappe.session.user == "Administrator":
		return True
	permlevel = _deal_contacts_permlevel(deal_doc)
	return permlevel in set(deal_doc.meta.get_permlevel_access(ptype))


def _require_deal_contacts_perm(deal_doc, ptype):
	if not _has_deal_contacts_permlevel(deal_doc, ptype):
		frappe.throw(
			_("You do not have permission to access Deal Contacts."),
			frappe.PermissionError,
		)


def _contact_display_name(contact_doc):
	full_name = " ".join(
		part for part in (cstr(contact_doc.first_name).strip(), cstr(contact_doc.last_name).strip()) if part
	)
	return full_name or contact_doc.name


def _serialize_deal_contact_row(row):
	contact_name = cstr(row.get("contact")).strip()
	base = {
		"name": row.get("name"),
		"contact": contact_name,
		"role": cstr(row.get("role")).strip(),
		"is_primary": cint(row.get("is_primary")),
		"notes": cstr(row.get("notes")).strip(),
	}
	if not contact_name or not frappe.db.exists("DoubleT Contact", contact_name):
		return {
			**base,
			"contact_name": contact_name,
			"email": "",
			"phone": "",
			"job_title": "",
			"company": "",
			"restricted": True,
		}

	contact_doc = frappe.get_doc("DoubleT Contact", contact_name)
	if not frappe.has_permission("DoubleT Contact", "read", doc=contact_doc):
		return {
			**base,
			"contact_name": "",
			"email": "",
			"phone": "",
			"job_title": "",
			"company": "",
			"restricted": True,
		}

	return {
		**base,
		"contact_name": _contact_display_name(contact_doc),
		"email": cstr(contact_doc.email).strip(),
		"phone": cstr(contact_doc.phone).strip(),
		"job_title": cstr(contact_doc.job_title).strip(),
		"company": cstr(contact_doc.company).strip(),
		"restricted": False,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_deal_contacts(deal):
	_require_authenticated_user()
	deal_doc = frappe.get_doc("DoubleT Deal", deal)
	deal_doc.check_permission("read")
	_require_deal_contacts_perm(deal_doc, "read")

	can_write = bool(
		deal_doc.has_permission("write") and _has_deal_contacts_permlevel(deal_doc, "write")
	)
	contacts = [_serialize_deal_contact_row(row) for row in (deal_doc.get("deal_contacts") or [])]

	return {
		"deal": deal_doc.name,
		"deal_type": deal_doc.deal_type,
		"company": deal_doc.company,
		"primary_contact": deal_doc.contact,
		"can_write": can_write,
		"roles": list(DEAL_CONTACT_ROLES),
		"contacts": contacts,
	}


@frappe.whitelist(methods=["POST"])
def save_deal_contacts(deal, contacts=None):
	_require_authenticated_user()
	deal_doc = frappe.get_doc("DoubleT Deal", deal)
	deal_doc.check_permission("write")
	_require_deal_contacts_perm(deal_doc, "write")

	if contacts is None:
		contacts = []
	elif isinstance(contacts, str):
		contacts = frappe.parse_json(contacts)

	if not isinstance(contacts, list):
		frappe.throw(_("Contacts payload must be a list."), frappe.ValidationError)

	deal_doc.set("deal_contacts", [])
	for item in contacts:
		if not isinstance(item, dict):
			frappe.throw(_("Each Deal Contact entry must be an object."), frappe.ValidationError)
		deal_doc.append(
			"deal_contacts",
			{
				"contact": cstr(item.get("contact")).strip(),
				"role": cstr(item.get("role")).strip(),
				"is_primary": 1 if cint(item.get("is_primary")) else 0,
				"notes": cstr(item.get("notes")).strip() or None,
			},
		)

	deal_doc.save()
	return get_deal_contacts(deal_doc.name)
