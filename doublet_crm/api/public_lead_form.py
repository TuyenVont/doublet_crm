"""Public Guest Lead Capture API with UTM capture, duplicate control, and consent (NĐ 13/2023)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, cstr, now_datetime

from doublet_crm.api.duplicate_merge import normalize_email, normalize_phone
from doublet_crm.marketing_attribution import normalize_utm_value

LEAD_DOCTYPE = "DoubleT Lead"
LEAD_SOURCE_DOCTYPE = "DoubleT Lead Source"
DEFAULT_UTM_SOURCE = "direct"
DEFAULT_UTM_MEDIUM = "web_form"
MAX_TEXT_LEN = 140
MAX_NOTES_LEN = 2000


def _is_truthy(value) -> bool:
	if isinstance(value, bool):
		return value
	if isinstance(value, (int, float)):
		return bool(value)
	return cstr(value).strip().lower() in {"1", "true", "yes", "on"}


def _split_full_name(full_name: str) -> tuple[str, str | None]:
	cleaned = " ".join(cstr(full_name).split())
	parts = cleaned.split(" ", 1)
	first_name = parts[0][:MAX_TEXT_LEN]
	last_name = parts[1][:MAX_TEXT_LEN] if len(parts) > 1 else None
	return first_name, last_name


def _resolve_lead_source(raw_source: str | None) -> str | None:
	"""Match source case-insensitively against existing DoubleT Lead Source records."""
	sources = frappe.get_all(LEAD_SOURCE_DOCTYPE, pluck="name")
	if not sources:
		return None
	lookup = {name.strip().lower(): name for name in sources}
	candidate = cstr(raw_source).strip().lower()
	if candidate and candidate in lookup:
		return lookup[candidate]
	return lookup.get("website")


def _find_duplicate_lead(norm_phone: str, norm_email: str | None) -> str | None:
	"""Check active (non-merged) DoubleT Leads for matching normalized phone or email.

	ponytail: scans non-merged Lead phone/email in Python because stored phones may
	use unnormalized formats (+84, spaces, dashes); add normalized indexed columns
	if DoubleT Lead grows past ~20k rows.
	"""
	filters = {}
	if frappe.db.has_column(LEAD_DOCTYPE, "merged_into"):
		filters["merged_into"] = ["is", "not set"]

	rows = frappe.get_all(
		LEAD_DOCTYPE,
		filters=filters,
		fields=["name", "phone", "email"],
		order_by="creation desc",
		limit_page_length=0,
	)
	for row in rows:
		if norm_phone and normalize_phone(row.get("phone")) == norm_phone:
			return row.name
		if norm_email and normalize_email(row.get("email")) == norm_email:
			return row.name
	return None


@frappe.whitelist(allow_guest=True, methods=["POST"])
def submit_public_lead(
	full_name=None,
	phone=None,
	email=None,
	company_name=None,
	notes=None,
	consent=None,
	utm_source=None,
	utm_medium=None,
	utm_campaign=None,
	utm_content=None,
	utm_term=None,
	source=None,
	website_url=None,
):
	"""Accept a public web form submission and create a DoubleT Lead without leaking CRM data."""
	# Honeypot trap for automated spam bots: pretend success without writing to DB.
	if cstr(website_url).strip():
		return {
			"ok": True,
			"status": "received",
			"message": _("Cảm ơn bạn! Chúng tôi đã nhận được thông tin."),
		}

	cleaned_name = " ".join(cstr(full_name).split())
	if len(cleaned_name) < 2:
		frappe.throw(_("Vui lòng nhập họ và tên (tối thiểu 2 ký tự)."), frappe.ValidationError)
	if len(cleaned_name) > MAX_TEXT_LEN:
		frappe.throw(_("Họ và tên không được vượt quá 140 ký tự."), frappe.ValidationError)

	raw_phone = cstr(phone).strip()
	if not raw_phone:
		frappe.throw(_("Vui lòng nhập số điện thoại."), frappe.ValidationError)
	norm_phone = normalize_phone(raw_phone)
	if not norm_phone:
		frappe.throw(_("Số điện thoại không hợp lệ. Vui lòng nhập tối thiểu 8 chữ số."), frappe.ValidationError)

	raw_email = cstr(email).strip()
	norm_email = None
	if raw_email:
		norm_email = normalize_email(raw_email)
		if not norm_email:
			frappe.throw(_("Địa chỉ email không hợp lệ."), frappe.ValidationError)

	if not _is_truthy(consent):
		frappe.throw(
			_("Vui lòng đồng ý với chính sách xử lý dữ liệu cá nhân (NĐ 13/2023/NĐ-CP) trước khi gửi."),
			frappe.ValidationError,
		)

	cleaned_company = cstr(company_name).strip()[:MAX_TEXT_LEN] or None
	cleaned_notes = cstr(notes).strip()[:MAX_NOTES_LEN]

	# Server-side duplicate control without leaking existing CRM record details to Guest.
	if _find_duplicate_lead(norm_phone, norm_email):
		return {
			"ok": True,
			"status": "duplicate",
			"message": _(
				"Cảm ơn bạn! Thông tin của bạn đã được ghi nhận trước đó. Đội ngũ DoubleT sẽ sớm liên hệ lại."
			),
		}

	first_name, last_name = _split_full_name(cleaned_name)
	utm_src = (normalize_utm_value(utm_source) or DEFAULT_UTM_SOURCE)[:MAX_TEXT_LEN]
	utm_med = (normalize_utm_value(utm_medium) or DEFAULT_UTM_MEDIUM)[:MAX_TEXT_LEN]
	utm_camp = (normalize_utm_value(utm_campaign) or None)
	utm_cont = (normalize_utm_value(utm_content) or None)
	utm_trm = (normalize_utm_value(utm_term) or None)
	if utm_camp:
		utm_camp = utm_camp[:MAX_TEXT_LEN]
	if utm_cont:
		utm_cont = utm_cont[:MAX_TEXT_LEN]
	if utm_trm:
		utm_trm = utm_trm[:MAX_TEXT_LEN]

	resolved_source = _resolve_lead_source(source)
	consent_stamp = now_datetime().strftime("%Y-%m-%d %H:%M:%S")
	consent_note = f"[Consent NĐ 13/2023/NĐ-CP] Đồng ý xử lý dữ liệu cá nhân lúc {consent_stamp}."
	full_notes = f"{cleaned_notes}\n\n{consent_note}" if cleaned_notes else consent_note

	doc = frappe.get_doc({
		"doctype": LEAD_DOCTYPE,
		"first_name": first_name,
		"last_name": last_name,
		"phone": norm_phone,
		"email": norm_email,
		"company_name": cleaned_company,
		"source": resolved_source,
		"utm_source": utm_src,
		"utm_medium": utm_med,
		"utm_campaign": utm_camp,
		"utm_content": utm_cont,
		"utm_term": utm_trm,
		"status": "NEW",
		"notes": full_notes,
	})
	doc.flags.allow_utm_fallback = True
	doc.flags.require_explicit_utm = False
	doc.insert(ignore_permissions=True)

	# Return only a safe acknowledgement — never expose internal IDs, owner, or CRM fields.
	return {
		"ok": True,
		"status": "created",
		"message": _("Cảm ơn bạn! Chúng tôi đã nhận được thông tin và sẽ liên hệ trong thời gian sớm nhất."),
	}
