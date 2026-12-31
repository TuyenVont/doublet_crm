import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr


def contact_belongs_to_company(contact_doc, company_name: str, allow_inactive: bool = False) -> bool:
	"""Return True if Contact represents the given Company via primary mirror or N-N child rows."""
	if not contact_doc or not company_name:
		return False
	target = cstr(company_name).strip()
	if not target:
		return False
	rows = contact_doc.get("companies") or []
	if rows:
		for row in rows:
			if cstr(row.get("company")).strip() == target:
				if allow_inactive or cint(row.get("is_active", 1)):
					return True
		return False
	return cstr(contact_doc.get("company")).strip() == target


def _snapshot_rows(rows):
	return [
		(
			cstr(row.get("company")).strip(),
			cstr(row.get("role_title")).strip(),
			1 if cint(row.get("is_primary")) else 0,
			1 if cint(row.get("is_active", 1)) else 0,
			cstr(row.get("notes")).strip(),
		)
		for row in (rows or [])
	]


class DoubleTContact(Document):
	def validate(self):
		from doublet_crm.marketing_attribution import normalize_customer_segment

		self.customer_segment = normalize_customer_segment(self.get("customer_segment"))
		previous = self.get_doc_before_save()
		prev_company = cstr(previous.get("company")).strip() if previous else ""
		curr_company = cstr(self.get("company")).strip()
		prev_rows = _snapshot_rows(previous.get("companies") if previous else [])
		curr_rows = _snapshot_rows(self.get("companies"))

		company_changed = bool(previous and curr_company != prev_company)
		rows_changed = bool(not previous or curr_rows != prev_rows)

		allow_bypass_perm = bool(
			self.flags.get("allow_conversion_customer_context")
			or self.flags.get("allow_merge_reparent")
		)

		rows = list(self.get("companies") or [])

		# Case 1: Legacy caller updated `contact.company` without touching `companies`
		if company_changed and not rows_changed:
			if curr_company:
				matched = False
				for row in rows:
					if cstr(row.get("company")).strip() == curr_company:
						row.is_primary = 1
						row.is_active = 1
						matched = True
					else:
						row.is_primary = 0
				if not matched:
					self.append(
						"companies",
						{
							"company": curr_company,
							"is_primary": 1,
							"is_active": 1,
						},
					)
			elif prev_company:
				# Legacy cleared `company`: unset primary and remove if it was the sole auto-mirror row
				if len(rows) == 1 and cstr(rows[0].get("company")).strip() == prev_company:
					self.set("companies", [])
				else:
					for row in rows:
						if cstr(row.get("company")).strip() == prev_company:
							row.is_primary = 0

		# Case 2: New record or caller supplied `company` with empty `companies`
		elif not (self.get("companies") or []) and curr_company:
			self.append(
				"companies",
				{
					"company": curr_company,
					"role_title": cstr(self.get("job_title")).strip() or None,
					"is_primary": 1,
					"is_active": 1,
				},
			)

		# Validate & normalize child rows
		prev_companies = {
			cstr(r.get("company")).strip()
			for r in (previous.get("companies") or [])
			if cstr(r.get("company")).strip()
		} if previous else set()
		seen_companies = set()
		primary_rows = []
		active_rows = []

		for row in self.get("companies") or []:
			comp = cstr(row.get("company")).strip()
			if not comp:
				frappe.throw(_("Company is required for each Contact Company row."), frappe.ValidationError)
			if comp in seen_companies:
				frappe.throw(
					_("Company {0} is already linked to this Contact.").format(comp),
					frappe.ValidationError,
				)
			seen_companies.add(comp)

			if not allow_bypass_perm and comp not in prev_companies and not frappe.has_permission("DoubleT Company", "read", comp):
				frappe.throw(_("You do not have permission to use this Company."), frappe.PermissionError)

			row.company = comp
			row.role_title = cstr(row.get("role_title")).strip() or None
			row.notes = cstr(row.get("notes")).strip() or None
			row.is_primary = 1 if cint(row.get("is_primary")) else 0
			row.is_active = 1 if cint(row.get("is_active", 1)) else 0

			if row.is_primary and not row.is_active:
				frappe.throw(
					_("An inactive Company link cannot be marked as Primary."),
					frappe.ValidationError,
				)
			if row.is_primary:
				primary_rows.append(row)
			if row.is_active:
				active_rows.append(row)

		if len(primary_rows) > 1:
			frappe.throw(_("Only one Company can be marked as Primary for a Contact."), frappe.ValidationError)

		if not primary_rows and active_rows:
			preferred = next(
				(r for r in active_rows if r.company == curr_company),
				active_rows[0],
			)
			preferred.is_primary = 1
			primary_rows = [preferred]

		self.company = primary_rows[0].company if primary_rows else None
