import re
import unicodedata

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr, flt, getdate

from doublet_crm.currency import convert_amount, get_base_currency, round_money, validate_currency_code


VALID_CAMPAIGN_STATUSES = {"Draft", "Active", "Paused", "Completed"}
SLUG_NON_ALNUM_RE = re.compile(r"[^a-z0-9_-]+")
SLUG_MULTI_DASH_RE = re.compile(r"-{2,}")


def normalize_campaign_code(value):
	raw = cstr(value).strip()
	if not raw:
		return ""
	raw = raw.replace("đ", "d").replace("Đ", "d")
	normalized = unicodedata.normalize("NFKD", raw)
	ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
	slug = SLUG_NON_ALNUM_RE.sub("-", ascii_text)
	slug = SLUG_MULTI_DASH_RE.sub("-", slug).strip("-_")
	return slug[:100]


class DoubleTCampaign(Document):
	def validate(self):
		self.campaign_name = cstr(self.campaign_name).strip()
		if not self.campaign_name:
			frappe.throw(_("Campaign Name is required."), frappe.ValidationError)

		raw_code = cstr(self.campaign_code).strip()
		self.campaign_code = normalize_campaign_code(raw_code or self.campaign_name)
		if not self.campaign_code:
			frappe.throw(
				_("Campaign Code must contain at least one letter or digit."),
				frappe.ValidationError,
			)

		existing = frappe.db.get_value(
			"DoubleT Campaign",
			{"campaign_code": self.campaign_code, "name": ["!=", self.name or ""]},
			"name",
		)
		if existing:
			frappe.throw(
				_("Campaign Code {0} is already in use.").format(self.campaign_code),
				frappe.ValidationError,
			)

		self.status = cstr(self.status).strip() or "Draft"
		if self.status not in VALID_CAMPAIGN_STATUSES:
			frappe.throw(_("Select a valid Campaign Status."), frappe.ValidationError)

		if self.budget is None or self.budget == "":
			self.budget = 0
		if flt(self.budget) < 0:
			frappe.throw(_("Budget cannot be negative."), frappe.ValidationError)

		if self.actual_cost is None or self.actual_cost == "":
			self.actual_cost = 0
		if flt(self.actual_cost) < 0:
			frappe.throw(_("Actual Cost cannot be negative."), frappe.ValidationError)

		base_currency = get_base_currency()
		self.currency = validate_currency_code(self.get("currency") or base_currency)
		self.budget = float(round_money(self.budget or 0, self.currency))
		self.actual_cost = float(round_money(self.actual_cost or 0, self.currency))
		base_budget, rate = convert_amount(
			self.budget,
			self.currency,
			base_currency,
			as_of_date=self.start_date or None,
		)
		base_actual_cost, _rate2 = convert_amount(
			self.actual_cost,
			self.currency,
			base_currency,
			rate=rate,
			as_of_date=self.start_date or None,
		)
		self.exchange_rate = float(rate)
		self.base_budget = float(base_budget)
		self.base_actual_cost = float(base_actual_cost)

		if self.start_date and self.end_date:
			if getdate(self.end_date) < getdate(self.start_date):
				frappe.throw(
					_("End Date cannot be earlier than Start Date."),
					frappe.ValidationError,
				)

		if self.description is not None:
			self.description = cstr(self.description).strip()
