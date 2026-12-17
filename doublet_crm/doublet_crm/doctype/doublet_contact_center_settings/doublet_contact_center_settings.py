import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
QUEUE_ELIGIBLE_ROLES = {"Sales User", "Sales Manager"}
INTEGRATION_ROLES = {"WooCommerce Integration", "Call Log API"}
SYSTEM_USERS = {"Administrator", "Guest"}
TIME_RE = re.compile(r"^(\d{2}):(\d{2})$")
MAX_SLA_MINUTES = 10080


def parse_hhmm(value, label, *, allow_end_of_day=False):
    raw = str(value or "").strip()
    match = TIME_RE.match(raw)
    if not match:
        frappe.throw(_("{0} must use HH:MM 24-hour format.").format(label), frappe.ValidationError)
    hours, minutes = int(match.group(1)), int(match.group(2))
    if allow_end_of_day and hours == 24 and minutes == 0:
        return "24:00", 24 * 60
    if hours > 23 or minutes > 59:
        frappe.throw(_("{0} must be a valid 24-hour time.").format(label), frappe.ValidationError)
    return f"{hours:02d}:{minutes:02d}", hours * 60 + minutes


def normalize_working_days(value):
    if value in (None, ""):
        return ""
    parts = [item.strip() for item in (value if isinstance(value, (list, tuple)) else str(value).split(",")) if str(item).strip()]
    invalid = [item for item in parts if item not in WEEKDAYS]
    if invalid:
        frappe.throw(
            _("Working days must be selected from Mon, Tue, Wed, Thu, Fri, Sat, Sun."),
            frappe.ValidationError,
        )
    selected = set(parts)
    return ",".join(day for day in WEEKDAYS if day in selected)


def is_eligible_queue_user(user):
    user = str(user or "").strip()
    if not user or user in SYSTEM_USERS:
        return False
    info = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
    if not info or not cint(info.enabled) or info.user_type != "System User":
        return False
    roles = set(frappe.get_roles(user))
    if roles & INTEGRATION_ROLES:
        return False
    return bool(roles & QUEUE_ELIGIBLE_ROLES)


class DoubleTContactCenterSettings(Document):
    def validate(self):
        warning = cint(self.frt_warning_minutes)
        breach = cint(self.frt_breach_minutes)
        if warning < 1 or warning > MAX_SLA_MINUTES:
            frappe.throw(
                _("FRT Warning Threshold must be between 1 and {0} minutes.").format(MAX_SLA_MINUTES),
                frappe.ValidationError,
            )
        if breach <= warning or breach > MAX_SLA_MINUTES:
            frappe.throw(
                _("FRT Breach Threshold must be greater than Warning Threshold and at most {0} minutes.").format(MAX_SLA_MINUTES),
                frappe.ValidationError,
            )
        self.frt_warning_minutes = warning
        self.frt_breach_minutes = breach

        tz_name = str(self.business_hours_timezone or "Asia/Ho_Chi_Minh").strip()
        try:
            ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, ValueError):
            frappe.throw(_("Invalid timezone: {0}.").format(tz_name), frappe.ValidationError)
        self.business_hours_timezone = tz_name
        self.working_days = normalize_working_days(self.working_days)

        start_str, start_min = parse_hhmm(self.work_start_time, _("Work Start Time"))
        end_str, end_min = parse_hhmm(self.work_end_time, _("Work End Time"), allow_end_of_day=True)
        if start_min >= end_min:
            frappe.throw(_("Work End Time must be later than Work Start Time."), frappe.ValidationError)
        self.work_start_time = start_str
        self.work_end_time = end_str

        message = str(self.auto_reply_message or "").strip()
        if len(message) > 2000:
            frappe.throw(_("Out-of-Hours Auto-Reply Message cannot exceed 2,000 characters."), frappe.ValidationError)
        if cint(self.enable_auto_reply) and not message:
            frappe.throw(_("Enter an Out-of-Hours Auto-Reply Message before enabling auto-reply."), frappe.ValidationError)
        self.auto_reply_message = message

        seen = set()
        for row in self.queue_members or []:
            agent = str(row.user or "").strip()
            if not agent:
                frappe.throw(_("Select a valid user for every queue row."), frappe.ValidationError)
            if agent in seen:
                frappe.throw(_("Duplicate agent {0} in Round-Robin queue.").format(agent), frappe.ValidationError)
            if not is_eligible_queue_user(agent):
                frappe.throw(
                    _("Agent {0} must be an active Sales User or Sales Manager (system and integration accounts are excluded).").format(agent),
                    frappe.ValidationError,
                )
            row.user = agent
            row.is_active = cint(row.is_active)
            seen.add(agent)
