import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr, flt, getdate, nowdate

from doublet_crm.currency import clear_currency_cache, validate_currency_code


class DoubleTPricingSettings(Document):
	def validate(self):
		self.base_currency = validate_currency_code(self.get("base_currency") or "VND")
		seen = set()
		for row in self.get("exchange_rates") or []:
			row.from_currency = validate_currency_code(row.get("from_currency"))
			row.to_currency = validate_currency_code(row.get("to_currency"))
			if row.from_currency == row.to_currency:
				frappe.throw(
					_("From Currency and To Currency must be different ({0}).").format(row.from_currency),
					frappe.ValidationError,
				)
			rate = flt(row.get("exchange_rate"))
			if rate <= 0:
				frappe.throw(
					_("Exchange Rate must be greater than zero."),
					frappe.ValidationError,
				)
			row.effective_date = str(getdate(row.get("effective_date") or nowdate()))
			row.notes = cstr(row.get("notes")).strip()
			key = (row.from_currency, row.to_currency, row.effective_date)
			if key in seen:
				frappe.throw(
					_("Duplicate exchange rate entry for {0} -> {1} on {2}.").format(*key),
					frappe.ValidationError,
				)
			seen.add(key)

	def on_update(self):
		clear_currency_cache()
