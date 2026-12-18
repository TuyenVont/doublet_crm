import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr

ELIGIBLE_MEMBER_ROLES = {"Sales User", "Sales Manager"}
VALID_TEAM_ROLES = {"Member", "Manager"}


class DoubleTTeam(Document):
	def validate(self):
		self.team_name = cstr(self.team_name).strip()
		if not self.team_name:
			frappe.throw(_("Team Name is required."), frappe.ValidationError)

		if self.parent_team:
			if self.parent_team == self.name:
				frappe.throw(_("Team hierarchy cannot contain a cycle."), frappe.ValidationError)
			self._validate_no_cycle()

		self._validate_members()

	def _validate_no_cycle(self):
		seen = {self.name} if self.name else set()
		cursor = self.parent_team
		depth = 0
		while cursor:
			if cursor in seen:
				frappe.throw(_("Team hierarchy cannot contain a cycle."), frappe.ValidationError)
			seen.add(cursor)
			depth += 1
			if depth > 5:
				frappe.throw(_("Team hierarchy cannot exceed 5 levels."), frappe.ValidationError)
			cursor = frappe.db.get_value("DoubleT Team", cursor, "parent_team")

	def _validate_members(self):
		seen_users = set()
		for row in self.members or []:
			user = cstr(row.user).strip()
			if not user:
				frappe.throw(_("Team member User is required."), frappe.ValidationError)
			if user in seen_users:
				frappe.throw(_("User is already a member of this team."), frappe.ValidationError)
			seen_users.add(user)

			role = cstr(row.team_role).strip() or "Member"
			if role not in VALID_TEAM_ROLES:
				frappe.throw(_("Invalid Team Role."), frappe.ValidationError)
			row.team_role = role

			if user == "Guest":
				frappe.throw(_("Guest cannot be added to a team."), frappe.ValidationError)

			user_info = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
			if not user_info or not cint(user_info.enabled) or user_info.user_type != "System User":
				frappe.throw(_("Team member must be an active System User."), frappe.ValidationError)

			user_roles = set(frappe.get_roles(user))
			if not (user_roles & ELIGIBLE_MEMBER_ROLES):
				frappe.throw(
					_("Team member must have Sales User or Sales Manager role."),
					frappe.ValidationError,
				)

	def on_update(self):
		from doublet_crm.permissions import clear_team_scope_cache

		clear_team_scope_cache()

	def on_trash(self):
		if any(cint(row.is_active) for row in (self.members or [])):
			frappe.throw(_("Team has active members and cannot be deleted."), frappe.ValidationError)
		if frappe.db.exists("DoubleT Team", {"parent_team": self.name}):
			frappe.throw(_("Team has child teams and cannot be deleted."), frappe.ValidationError)
		from doublet_crm.permissions import clear_team_scope_cache

		clear_team_scope_cache()
