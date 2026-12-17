from email.utils import getaddresses
import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr, validate_email_address


VALID_REPORT_TYPES = (
	"Sales Performance",
	"Pipeline Analytics",
	"Period Comparison (MoM/QoQ)",
	"Contact Center FRT & CSAT",
)
VALID_FREQUENCIES = ("Daily", "Weekly", "Monthly")
VALID_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
VALID_FORMATS = ("Excel", "PDF", "CSV")
VALID_RUN_STATUSES = ("Never", "Sent", "Skipped", "Failed")
MAX_TITLE_LENGTH = 140
MAX_RECIPIENTS = 50
BASIC_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_and_validate_recipients(raw_recipients):
	"""Parse comma/newline/semicolon-separated emails, deduplicate, and validate each address."""
	raw = cstr(raw_recipients).strip()
	if not raw:
		frappe.throw(_("At least one valid recipient email is required."), frappe.ValidationError)

	tokens = [part.strip() for part in re.split(r"[,;\r\n]+", raw) if part and part.strip()]
	if not tokens:
		frappe.throw(_("At least one valid recipient email is required."), frappe.ValidationError)

	emails = []
	seen = set()
	for token in tokens:
		parsed = [addr.strip() for _label, addr in getaddresses([token]) if addr and addr.strip()]
		if len(parsed) != 1:
			frappe.throw(_("Invalid recipient email address: {0}").format(token), frappe.ValidationError)
		addr = parsed[0]
		validated = validate_email_address(addr, throw=False)
		if not validated or validated != addr or not BASIC_EMAIL_RE.fullmatch(addr):
			frappe.throw(_("Invalid recipient email address: {0}").format(token), frappe.ValidationError)
		lowered = addr.lower()
		if lowered not in seen:
			seen.add(lowered)
			emails.append(addr)

	if len(emails) > MAX_RECIPIENTS:
		frappe.throw(
			_("You can specify at most {0} recipients.").format(MAX_RECIPIENTS),
			frappe.ValidationError,
		)
	return emails


class DoubleTScheduledReport(Document):
	"""Scheduled report configuration with strict schedule and email recipient validation."""

	def validate(self):
		self.report_title = cstr(self.report_title).strip()
		if not self.report_title or len(self.report_title) > MAX_TITLE_LENGTH:
			frappe.throw(
				_("Report title is required and must be up to {0} characters.").format(MAX_TITLE_LENGTH),
				frappe.ValidationError,
			)

		self.report_type = cstr(self.report_type).strip() or "Sales Performance"
		if self.report_type not in VALID_REPORT_TYPES:
			frappe.throw(_("Select a valid Report Type."), frappe.ValidationError)

		self.frequency = cstr(self.frequency).strip() or "Weekly"
		if self.frequency not in VALID_FREQUENCIES:
			frappe.throw(_("Select a valid Frequency (Daily, Weekly, or Monthly)."), frappe.ValidationError)

		hour = cint(self.send_hour)
		if self.send_hour in (None, "") or hour < 0 or hour > 23:
			frappe.throw(_("Send Hour must be between 0 and 23."), frappe.ValidationError)
		self.send_hour = hour

		self.day_of_week = cstr(self.day_of_week).strip() or "Monday"
		if self.day_of_week not in VALID_WEEKDAYS:
			frappe.throw(_("Select a valid Day of Week."), frappe.ValidationError)

		dom = cint(self.day_of_month) if self.day_of_month not in (None, "") else 1
		if self.frequency == "Monthly" and (dom < 1 or dom > 28):
			frappe.throw(_("Day of Month must be between 1 and 28."), frappe.ValidationError)
		if dom < 1 or dom > 28:
			dom = 1
		self.day_of_month = dom

		fmt = cstr(self.attachment_format).strip() or "Excel"
		if fmt.upper() in ("EXCEL", "XLSX"):
			fmt = "Excel"
		elif fmt.upper() in ("CSV", "PDF"):
			fmt = fmt.upper()
		self.attachment_format = fmt
		if self.attachment_format not in VALID_FORMATS:
			frappe.throw(_("Attachment Format must be Excel, PDF, or CSV."), frappe.ValidationError)

		emails = parse_and_validate_recipients(self.recipients)
		self.recipients = ", ".join(emails)

		self.enabled = 1 if cint(self.enabled) else 0
		self.last_run_status = cstr(self.last_run_status).strip() or "Never"
		if self.last_run_status not in VALID_RUN_STATUSES:
			self.last_run_status = "Never"
