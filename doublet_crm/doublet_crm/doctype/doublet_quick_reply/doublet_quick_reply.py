import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr


VALID_QUICK_REPLY_CHANNELS = {"All", "Zalo OA", "Email"}
VALID_QUICK_REPLY_CATEGORIES = {"Greeting", "Pricing", "Support", "Follow-up", "Closing", "General"}
SHORTCUT_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
MAX_TITLE_LENGTH = 140
MAX_CONTENT_LENGTH = 5000


class DoubleTQuickReply(Document):
	def validate(self):
		self.title = cstr(self.title).strip()
		if not self.title or len(self.title) > MAX_TITLE_LENGTH:
			frappe.throw(
				_("Title is required and must be up to {0} characters.").format(MAX_TITLE_LENGTH),
				frappe.ValidationError,
			)

		raw_shortcut = cstr(self.shortcut).strip().lstrip("/").lower()
		if raw_shortcut:
			if not SHORTCUT_RE.fullmatch(raw_shortcut):
				frappe.throw(
					_("Shortcut may only contain lowercase letters, numbers, hyphens, and underscores (up to 40 characters)."),
					frappe.ValidationError,
				)
			duplicate = frappe.db.get_value(
				"DoubleT Quick Reply",
				{"shortcut": raw_shortcut, "name": ["!=", self.name or ""]},
				"name",
			)
			if duplicate:
				frappe.throw(
					_("Shortcut /{0} is already in use.").format(raw_shortcut),
					frappe.ValidationError,
				)
			self.shortcut = raw_shortcut
		else:
			# Normalize empty shortcut to None so unique=1 allows multiple rows without a shortcut.
			self.shortcut = None

		self.channel = cstr(self.channel).strip() or "All"
		if self.channel not in VALID_QUICK_REPLY_CHANNELS:
			frappe.throw(_("Select a valid Quick Reply channel."), frappe.ValidationError)

		self.category = cstr(self.category).strip() or "General"
		if self.category not in VALID_QUICK_REPLY_CATEGORIES:
			frappe.throw(_("Select a valid Quick Reply category."), frappe.ValidationError)

		self.content = cstr(self.content).strip()
		if not self.content or len(self.content) > MAX_CONTENT_LENGTH:
			frappe.throw(
				_("Enter Quick Reply content of up to {0} characters.").format(MAX_CONTENT_LENGTH),
				frappe.ValidationError,
			)

		self.is_active = 1 if cint(self.is_active) else 0
		self.sort_order = cint(self.sort_order)
