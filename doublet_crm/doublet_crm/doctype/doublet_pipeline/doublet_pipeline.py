import hashlib
import re
import unicodedata

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr

DEFAULT_PIPELINE_CODE = "default"
DEFAULT_PIPELINE_NAME = "Default Sales Pipeline"


def slugify_pipeline_code(raw_value: str) -> str:
	"""Transliterate Vietnamese/Unicode text to a safe lowercase ASCII pipeline_code."""
	text = cstr(raw_value).strip().replace("đ", "d").replace("Đ", "D")
	normalized = unicodedata.normalize("NFKD", text)
	ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
	slug = re.sub(r"[^a-z0-9]+", "_", ascii_text).strip("_")
	if not slug:
		digest = hashlib.sha256(cstr(raw_value).encode("utf-8")).hexdigest()[:8]
		slug = f"pipeline_{digest}"
	return slug[:72]


def _unique_pipeline_code(base_slug: str, exclude_name: str | None = None) -> str:
	candidate = base_slug[:72]
	suffix = 2
	while True:
		existing = frappe.db.get_value("DoubleT Pipeline", {"pipeline_code": candidate}, "name")
		if not existing or existing == exclude_name:
			return candidate
		tail = f"_{suffix}"
		candidate = f"{base_slug[:72 - len(tail)]}{tail}"
		suffix += 1


class DoubleTPipeline(Document):
	def validate(self):
		self.pipeline_name = cstr(self.pipeline_name).strip()
		if not self.pipeline_name:
			frappe.throw(_("Pipeline Name is required."), frappe.ValidationError)

		raw_code = cstr(self.get("pipeline_code")).strip() or self.pipeline_name
		base_slug = slugify_pipeline_code(raw_code)
		self.pipeline_code = _unique_pipeline_code(base_slug, exclude_name=self.name if not self.is_new() else None)
		self.description = cstr(self.get("description")).strip() or None
		self.enabled = 1 if (self.get("enabled") is None or cint(self.get("enabled"))) else 0
		self.is_default = 1 if cint(self.get("is_default")) else 0
		self.sort_order = cint(self.get("sort_order") if self.get("sort_order") not in (None, "") else 10)

		if self.is_default and not self.enabled:
			frappe.throw(_("Default Pipeline must remain enabled."), frappe.ValidationError)

		previous = self.get_doc_before_save() if not self.is_new() else None
		if previous and cint(previous.get("is_default")) and not self.is_default:
			other_default = frappe.db.exists(
				"DoubleT Pipeline",
				{"is_default": 1, "name": ["!=", self.name]},
			)
			if not other_default:
				frappe.throw(
					_("At least one enabled Pipeline must remain marked as Default."),
					frappe.ValidationError,
				)

	def on_update(self):
		if cint(self.is_default):
			others = frappe.get_all(
				"DoubleT Pipeline",
				filters={"is_default": 1, "name": ["!=", self.name]},
				pluck="name",
			)
			for other in others:
				frappe.db.set_value("DoubleT Pipeline", other, "is_default", 0, update_modified=False)

	def on_trash(self):
		if cint(self.is_default):
			frappe.throw(_("Cannot delete the Default Pipeline."), frappe.ValidationError)

		deal_count = frappe.db.count("DoubleT Deal", {"pipeline": self.name})
		if deal_count:
			frappe.throw(
				_("Cannot delete Pipeline '{0}' because {1} Deal(s) still reference it. Disable it instead.").format(
					self.pipeline_name, deal_count
				),
				frappe.ValidationError,
			)

		stage_count = frappe.db.count("DoubleT Deal Stage", {"pipeline": self.name})
		if stage_count:
			frappe.throw(
				_("Cannot delete Pipeline '{0}' while {1} Stage(s) belong to it.").format(
					self.pipeline_name, stage_count
				),
				frappe.ValidationError,
			)
