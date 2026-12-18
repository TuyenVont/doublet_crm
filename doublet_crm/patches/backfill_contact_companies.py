import frappe
from frappe.utils import cstr


def execute():
	"""Idempotently backfill DoubleT Contact.company into DoubleT Contact Company."""
	if not frappe.db.table_exists("DoubleT Contact Company"):
		return

	contacts = frappe.get_all(
		"DoubleT Contact",
		filters={"company": ["is", "set"]},
		fields=["name", "company", "job_title"],
		limit_page_length=0,
	)
	for contact in contacts:
		company = cstr(contact.company).strip()
		if not company:
			continue
		exists = frappe.db.exists(
			"DoubleT Contact Company",
			{"parent": contact.name, "parenttype": "DoubleT Contact", "company": company},
		)
		if exists:
			continue

		has_primary = frappe.db.exists(
			"DoubleT Contact Company",
			{"parent": contact.name, "parenttype": "DoubleT Contact", "is_primary": 1},
		)
		max_idx = frappe.db.sql(
			"""
			select coalesce(max(idx), 0)
			from `tabDoubleT Contact Company`
			where parent = %s and parenttype = 'DoubleT Contact'
			""",
			(contact.name,),
		)[0][0]

		row = frappe.new_doc("DoubleT Contact Company")
		row.parent = contact.name
		row.parenttype = "DoubleT Contact"
		row.parentfield = "companies"
		row.idx = int(max_idx or 0) + 1
		row.company = company
		row.role_title = cstr(contact.job_title).strip() or None
		row.is_primary = 0 if has_primary else 1
		row.is_active = 1
		row.db_insert()
