import calendar
from datetime import date

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr, flt

from doublet_crm.currency import get_base_currency

VALID_PERIOD_TYPES = ("Monthly", "Quarterly", "Yearly")
VALID_TARGET_METRICS = ("Won Deal Value", "Booked Sales")
ELIGIBLE_SALESPERSON_ROLES = {"Administrator", "System Manager", "Sales Manager", "Sales User"}


def compute_period_bounds(period_type: str, year: int, period_no: int) -> tuple[date, date]:
	if period_type not in VALID_PERIOD_TYPES:
		frappe.throw(_("Invalid Period Type."), frappe.ValidationError)
	if year < 2020 or year > 2100:
		frappe.throw(_("Year must be between 2020 and 2100."), frappe.ValidationError)

	if period_type == "Monthly":
		if period_no < 1 or period_no > 12:
			frappe.throw(_("Month period number must be between 1 and 12."), frappe.ValidationError)
		last_day = calendar.monthrange(year, period_no)[1]
		return date(year, period_no, 1), date(year, period_no, last_day)

	if period_type == "Quarterly":
		if period_no < 1 or period_no > 4:
			frappe.throw(_("Quarter period number must be between 1 and 4."), frappe.ValidationError)
		start_month = (period_no - 1) * 3 + 1
		end_month = start_month + 2
		last_day = calendar.monthrange(year, end_month)[1]
		return date(year, start_month, 1), date(year, end_month, last_day)

	if period_no != 1:
		frappe.throw(_("Yearly period number must be 1."), frappe.ValidationError)
	return date(year, 1, 1), date(year, 12, 31)


def build_target_key(salesperson: str, period_type: str, year: int, period_no: int, target_metric: str) -> str:
	return f"{cstr(salesperson).strip()}|{cstr(period_type).strip()}|{cint(year)}|{cint(period_no)}|{cstr(target_metric).strip()}"


class DoubleTSalesTarget(Document):
	def validate(self):
		self.salesperson = cstr(self.salesperson).strip()
		if not self.salesperson:
			frappe.throw(_("Salesperson is required."), frappe.ValidationError)

		user_row = frappe.db.get_value(
			"User",
			self.salesperson,
			["name", "enabled", "user_type"],
			as_dict=True,
		)
		if not user_row or not cint(user_row.enabled) or user_row.user_type != "System User":
			frappe.throw(_("Salesperson must be an active System User."), frappe.ValidationError)

		roles = set(frappe.get_roles(self.salesperson))
		if not (roles & ELIGIBLE_SALESPERSON_ROLES):
			frappe.throw(
				_("Salesperson must have a Sales User or Manager role."),
				frappe.ValidationError,
			)

		self.period_type = cstr(self.period_type).strip() or "Monthly"
		self.year = cint(self.year)
		self.period_no = cint(self.period_no)
		start_date, end_date = compute_period_bounds(self.period_type, self.year, self.period_no)
		self.period_start = str(start_date)
		self.period_end = str(end_date)

		self.target_metric = cstr(self.target_metric).strip() or "Won Deal Value"
		if self.target_metric not in VALID_TARGET_METRICS:
			frappe.throw(_("Target Metric must be Won Deal Value or Booked Sales."), frappe.ValidationError)

		self.target_amount = flt(self.target_amount, 2)
		if self.target_amount <= 0:
			frappe.throw(_("Target Amount must be greater than zero."), frappe.ValidationError)

		self.target_deal_count = cint(self.target_deal_count)
		if self.target_deal_count < 0:
			frappe.throw(_("Target Count cannot be negative."), frappe.ValidationError)

		self.currency = get_base_currency()
		self.is_active = 1 if cint(self.get("is_active", 1)) else 0
		self.notes = cstr(self.notes).strip() or None
		self.target_key = build_target_key(
			self.salesperson,
			self.period_type,
			self.year,
			self.period_no,
			self.target_metric,
		)
