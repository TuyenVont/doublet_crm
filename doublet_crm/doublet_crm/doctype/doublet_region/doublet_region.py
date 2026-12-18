import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr


class DoubleTRegion(Document):
	def validate(self):
		self.region_name = cstr(self.region_name).strip()
		if not self.region_name:
			frappe.throw(_("Region Name is required."), frappe.ValidationError)

		if self.parent_region:
			if self.parent_region == self.name:
				frappe.throw(_("Region hierarchy cannot contain a cycle."), frappe.ValidationError)
			self._validate_no_cycle()

	def _validate_no_cycle(self):
		seen = {self.name} if self.name else set()
		cursor = self.parent_region
		depth = 0
		while cursor:
			if cursor in seen:
				frappe.throw(_("Region hierarchy cannot contain a cycle."), frappe.ValidationError)
			seen.add(cursor)
			depth += 1
			if depth > 5:
				frappe.throw(_("Region hierarchy cannot exceed 5 levels."), frappe.ValidationError)
			cursor = frappe.db.get_value("DoubleT Region", cursor, "parent_region")

	def on_update(self):
		from doublet_crm.permissions import clear_team_scope_cache

		clear_team_scope_cache()

	def on_trash(self):
		if frappe.db.exists("DoubleT Team", {"region": self.name}):
			frappe.throw(_("Region is used by a Team and cannot be deleted."), frappe.ValidationError)
		if frappe.db.exists("DoubleT Region", {"parent_region": self.name}):
			frappe.throw(_("Region has child regions and cannot be deleted."), frappe.ValidationError)
		from doublet_crm.permissions import clear_team_scope_cache

		clear_team_scope_cache()
