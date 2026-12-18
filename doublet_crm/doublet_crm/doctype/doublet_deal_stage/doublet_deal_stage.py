import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr

from doublet_crm.api.stage_rules import validate_stage_required_fields_config
from doublet_crm.deal_probability import set_probability_configuration

PLAYBOOK_PRIORITIES = ("Low", "Medium", "High", "Urgent")
PLAYBOOK_ASSIGNEE_RULES = ("Deal Owner", "Stage Changer", "Specific User")
ELIGIBLE_ASSIGNEE_ROLES = {"System Manager", "Sales Manager", "Sales User"}


def normalize_step_key(raw_key, fallback_title="", index=1):
	"""Build a deterministic, URL/DB-safe step key slug."""
	candidate = cstr(raw_key).strip().lower() or cstr(fallback_title).strip().lower()
	slug = re.sub(r"[^a-z0-9]+", "_", candidate).strip("_")
	return (slug or f"step_{index}")[:80]


class DoubleTDealStage(Document):
	def validate(self):
		set_probability_configuration(self, "Default Close Probability")
		self._validate_playbook_steps()
		self._validate_required_fields()

	def _validate_required_fields(self):
		validate_stage_required_fields_config(self)

	def _validate_playbook_steps(self):
		self.playbook_summary = cstr(self.get("playbook_summary")).strip() or None
		seen_keys = set()
		for idx, row in enumerate(self.get("playbook_steps") or [], start=1):
			title = cstr(row.get("step_title")).strip()
			if not title:
				frappe.throw(_("Step Title is required for every playbook step."), frappe.ValidationError)

			step_key = normalize_step_key(row.get("step_key"), title, idx)
			if step_key in seen_keys:
				frappe.throw(
					_("Duplicate playbook step key '{0}' in Stage '{1}'.").format(step_key, self.stage_name or self.name),
					frappe.ValidationError,
				)
			seen_keys.add(step_key)

			priority = cstr(row.get("default_priority")).strip() or "Medium"
			if priority not in PLAYBOOK_PRIORITIES:
				frappe.throw(_("Invalid default priority '{0}'.").format(priority), frappe.ValidationError)

			due_in_days = row.get("due_in_days")
			if due_in_days is not None and due_in_days != "":
				due_days_int = cint(due_in_days)
				if due_days_int < 0 or due_days_int > 365:
					frappe.throw(_("Due In Days must be between 0 and 365."), frappe.ValidationError)
				row.due_in_days = due_days_int
			else:
				row.due_in_days = None

			assignee_rule = cstr(row.get("assignee_rule")).strip() or "Deal Owner"
			if assignee_rule not in PLAYBOOK_ASSIGNEE_RULES:
				frappe.throw(_("Invalid assignee rule '{0}'.").format(assignee_rule), frappe.ValidationError)

			specific_user = cstr(row.get("specific_user")).strip() or None
			if assignee_rule == "Specific User":
				if not specific_user:
					frappe.throw(
						_("Specific User is required when Assignee Rule is Specific User."),
						frappe.ValidationError,
					)
				user_meta = frappe.db.get_value("User", specific_user, ["enabled", "user_type"], as_dict=True)
				if (
					not user_meta
					or not cint(user_meta.enabled)
					or user_meta.user_type != "System User"
					or not (set(frappe.get_roles(specific_user)) & ELIGIBLE_ASSIGNEE_ROLES)
				):
					frappe.throw(
						_("Specific User '{0}' must be an active CRM System User.").format(specific_user),
						frappe.ValidationError,
					)
			else:
				specific_user = None

			row.step_key = step_key
			row.step_title = title
			row.step_description = cstr(row.get("step_description")).strip() or None
			row.auto_create_task = 1 if cint(row.get("auto_create_task")) else 0
			row.default_priority = priority
			row.assignee_rule = assignee_rule
			row.specific_user = specific_user
			row.is_required = 1 if cint(row.get("is_required")) else 0
			row.enabled = 1 if (row.get("enabled") is None or cint(row.get("enabled"))) else 0
