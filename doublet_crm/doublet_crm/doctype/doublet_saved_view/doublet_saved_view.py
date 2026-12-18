from __future__ import annotations

import hashlib
import json
import re
import unicodedata

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr

ALLOWED_SAVED_VIEW_DOCTYPES = {
	"DoubleT Lead",
	"DoubleT Deal",
	"DoubleT Contact",
	"DoubleT Company",
	"DoubleT Task",
}
ALLOWED_SCOPES = {"Personal", "Shared"}
ALLOWED_VIEW_MODES = {"list", "kanban", "triage"}
MANAGER_ROLES = {"System Manager", "Sales Manager"}


def slugify_view_name(value: str) -> str:
	"""Convert Vietnamese/Unicode view_name to an ASCII-safe slug without colliding distinct words."""
	raw = cstr(value).strip()
	if not raw:
		return "view"
	translit = raw.replace("đ", "d").replace("Đ", "D")
	normalized = unicodedata.normalize("NFKD", translit)
	ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
	slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
	if not slug:
		slug = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]
	elif ascii_text.lower() != raw.lower():
		# Append short 4-char hash of original Unicode string so tone-only differences
		# (e.g. "Khách mới" vs "Khach moi") never collide either.
		suffix = hashlib.sha1(raw.lower().encode("utf-8")).hexdigest()[:4]
		slug = f"{slug}-{suffix}"
	return slug[:80]


def _is_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & MANAGER_ROLES)


class DoubleTSavedView(Document):
	def validate(self):
		self.view_name = cstr(self.view_name).strip()
		if not self.view_name:
			frappe.throw(_("View Name is required."), frappe.ValidationError)

		if self.doctype_name not in ALLOWED_SAVED_VIEW_DOCTYPES:
			frappe.throw(_("Unsupported DocType for Saved View."), frappe.ValidationError)

		self.scope = cstr(self.scope or "Personal").strip()
		if self.scope not in ALLOWED_SCOPES:
			frappe.throw(_("Invalid Saved View scope."), frappe.ValidationError)

		current_user = frappe.session.user
		if self.scope == "Shared" and not _is_manager(current_user):
			frappe.throw(_("Only Sales Manager or System Manager can manage Shared views."), frappe.PermissionError)

		if not self.owner_user:
			self.owner_user = current_user
		elif not _is_manager(current_user) and self.owner_user != current_user:
			frappe.throw(_("You can only own Personal views for yourself."), frappe.PermissionError)

		self.view_mode = cstr(self.view_mode or "list").strip().lower()
		if self.view_mode not in ALLOWED_VIEW_MODES:
			self.view_mode = "list"

		if self.filters_json:
			try:
				parsed = json.loads(self.filters_json)
			except Exception:
				frappe.throw(_("Filters JSON must be valid JSON."), frappe.ValidationError)
			if not isinstance(parsed, dict):
				frappe.throw(_("Filters JSON must be a JSON object."), frappe.ValidationError)
		else:
			self.filters_json = "{}"

		owner_segment = "shared" if self.scope == "Shared" else self.owner_user
		slug = slugify_view_name(self.view_name)
		self.view_key = f"{self.scope}|{owner_segment}|{self.doctype_name}|{slug}"
