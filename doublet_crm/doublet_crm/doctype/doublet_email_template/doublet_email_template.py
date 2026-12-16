import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr


VALID_EMAIL_TEMPLATE_CATEGORIES = {"Quotation", "Follow-up", "Introduction", "Aftercare", "General"}
MAX_TEMPLATE_NAME_LENGTH = 140
MAX_SUBJECT_LENGTH = 140
MAX_BODY_LENGTH = 10000
MAX_DESCRIPTION_LENGTH = 300


class DoubleTEmailTemplate(Document):
	def validate(self):
		self.template_name = cstr(self.template_name).strip()
		if not self.template_name or len(self.template_name) > MAX_TEMPLATE_NAME_LENGTH:
			frappe.throw(
				_("Template Name is required and must be up to {0} characters.").format(MAX_TEMPLATE_NAME_LENGTH),
				frappe.ValidationError,
			)

		duplicate = frappe.db.get_value(
			"DoubleT Email Template",
			{"template_name": self.template_name, "name": ["!=", self.name or ""]},
			"name",
		)
		if duplicate:
			frappe.throw(
				_("Template Name {0} is already in use.").format(self.template_name),
				frappe.ValidationError,
			)

		self.category = cstr(self.category).strip() or "General"
		if self.category not in VALID_EMAIL_TEMPLATE_CATEGORIES:
			frappe.throw(_("Select a valid Email Template category."), frappe.ValidationError)

		self.subject = cstr(self.subject).strip()
		if (
			not self.subject
			or len(self.subject) > MAX_SUBJECT_LENGTH
			or "\r" in self.subject
			or "\n" in self.subject
		):
			frappe.throw(
				_("Enter a single-line Subject of up to {0} characters.").format(MAX_SUBJECT_LENGTH),
				frappe.ValidationError,
			)

		self.body = cstr(self.body).strip()
		if not self.body or len(self.body) > MAX_BODY_LENGTH:
			frappe.throw(
				_("Enter a Body of up to {0} characters.").format(MAX_BODY_LENGTH),
				frappe.ValidationError,
			)

		self.description = cstr(self.description).strip()
		if len(self.description) > MAX_DESCRIPTION_LENGTH:
			frappe.throw(
				_("Description must be up to {0} characters.").format(MAX_DESCRIPTION_LENGTH),
				frappe.ValidationError,
			)

		self.is_active = 1 if cint(self.is_active) else 0
		self.sort_order = cint(self.sort_order)
