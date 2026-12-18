"""Permission-scoped Scheduled Report Digest API and hourly scheduler (X-10)."""

from datetime import date
from html import escape
import json
import re

import frappe
from frappe import _
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.utils import add_days, cint, cstr, formatdate, get_datetime, getdate, now_datetime
from frappe.utils.pdf import get_pdf

from doublet_crm import report_tools, reports
from doublet_crm.doublet_crm.doctype.doublet_scheduled_report.doublet_scheduled_report import (
	VALID_FORMATS,
	VALID_FREQUENCIES,
	VALID_REPORT_TYPES,
	VALID_WEEKDAYS,
	parse_and_validate_recipients,
)
from doublet_crm.permissions import CRM_MANAGER_ROLES


DOCTYPE = "DoubleT Scheduled Report"
REPORT_TYPE_MAP = {
	"Sales Performance": "sales-performance",
	"Pipeline Analytics": "pipeline-analytics",
	"Period Comparison (MoM/QoQ)": "period-comparison",
	"Contact Center FRT & CSAT": "contact-center-frt-csat",
}
WEEKDAY_INDEX = {name: idx for idx, name in enumerate(VALID_WEEKDAYS)}


def _is_manager(user=None):
	user = user or frappe.session.user
	if not user or user == "Guest":
		return False
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & CRM_MANAGER_ROLES)


def _require_manager():
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	if not _is_manager(user):
		frappe.throw(
			_("Only Administrators and Sales Managers can manage scheduled reports."),
			frappe.PermissionError,
		)
	return user


def _parse_payload(data):
	if isinstance(data, str):
		try:
			data = json.loads(data or "{}")
		except (TypeError, ValueError):
			frappe.throw(_("Invalid scheduled report payload."), frappe.ValidationError)
	if not isinstance(data, dict):
		frappe.throw(_("Invalid scheduled report payload."), frappe.ValidationError)
	return data


def _serialize_schedule(doc):
	recipients_str = cstr(doc.recipients).strip()
	return {
		"name": doc.name,
		"report_title": doc.report_title,
		"report_type": doc.report_type,
		"frequency": doc.frequency,
		"send_hour": cint(doc.send_hour),
		"day_of_week": doc.day_of_week or "Monday",
		"day_of_month": cint(doc.day_of_month or 1),
		"attachment_format": doc.attachment_format or "Excel",
		"recipients": recipients_str,
		"recipient_list": [item.strip() for item in recipients_str.split(",") if item.strip()],
		"enabled": 1 if cint(doc.enabled) else 0,
		"last_sent_at": str(doc.last_sent_at) if doc.last_sent_at else None,
		"last_period_key": doc.last_period_key or "",
		"last_run_status": doc.last_run_status or "Never",
		"last_error": doc.last_error or "",
		"owner": doc.owner,
		"modified": str(doc.modified) if doc.modified else None,
	}


def compute_period_key(schedule, now_dt):
	"""Return a deterministic period key for idempotent delivery within Daily/Weekly/Monthly windows."""
	dt = get_datetime(now_dt)
	freq = cstr(schedule.frequency).strip()
	if freq == "Daily":
		return f"daily:{dt.strftime('%Y-%m-%d')}"
	if freq == "Weekly":
		iso_year, iso_week, _ = dt.isocalendar()
		return f"weekly:{iso_year}-W{iso_week:02d}"
	return f"monthly:{dt.strftime('%Y-%m')}"


def is_schedule_due(schedule, now_dt):
	"""Determine whether an enabled schedule is due at `now_dt` and hasn't run for this period."""
	if not cint(schedule.enabled):
		return False, None
	dt = get_datetime(now_dt)
	if dt.hour < cint(schedule.send_hour):
		return False, None
	if schedule.frequency == "Weekly":
		target_weekday = WEEKDAY_INDEX.get(schedule.day_of_week, 0)
		if dt.weekday() != target_weekday:
			return False, None
	elif schedule.frequency == "Monthly":
		target_day = min(28, max(1, cint(schedule.day_of_month or 1)))
		if dt.day != target_day:
			return False, None
	period_key = compute_period_key(schedule, dt)
	if cstr(schedule.last_period_key).strip() == period_key:
		return False, period_key
	return True, period_key


def _report_filters_for_schedule(schedule, now_dt):
	today = getdate(now_dt)
	report_key = REPORT_TYPE_MAP.get(schedule.report_type)
	if not report_key:
		frappe.throw(_("Unsupported report type: {0}").format(schedule.report_type), frappe.ValidationError)

	if report_key == "period-comparison":
		start_date = date(today.year, today.month, 1)
		return report_key, {
			"mode": "mom",
			"start_date": str(start_date),
			"end_date": str(today),
		}

	if schedule.frequency == "Daily":
		start_date = getdate(add_days(today, -1))
	elif schedule.frequency == "Weekly":
		start_date = getdate(add_days(today, -6))
	else:
		start_date = getdate(add_days(today, -29))

	filters = {"start_date": str(start_date), "end_date": str(today)}
	if report_key in ("sales-performance", "pipeline-analytics"):
		filters["compare_previous"] = 1
	return report_key, filters


def _summary_rows_for_digest(report_key, data):
	if report_key == "sales-performance":
		return [
			(_("Booked Sales"), f"{data.get('booked_sales', 0)} {data.get('currency', '')}".strip()),
			(_("Order Count"), data.get("order_count")),
			(_("Won Deals"), data.get("won_count")),
			(_("Won Deal Value"), data.get("won_deal_value")),
			(_("Win Rate (%)"), data.get("win_rate")),
		]
	if report_key == "pipeline-analytics":
		return [
			(_("Created Deals"), data.get("deal_count")),
			(_("Total Deal Value"), f"{data.get('total_deal_value', 0)} {data.get('currency', '')}".strip()),
			(_("Open Pipeline Value"), data.get("open_pipeline_value")),
			(_("Overdue Open Deals"), data.get("overdue_open_count")),
			(_("Stale Open Deals"), data.get("stale_open_count")),
		]
	if report_key == "period-comparison":
		rows = []
		for item in data.get("rows") or []:
			pct = item.get("pct_change")
			pct_text = "N/A" if pct is None else f"{'+' if pct > 0 else ''}{pct}%"
			rows.append((item.get("label") or item.get("key"), f"{item.get('current')} (prev: {item.get('previous')}, {pct_text})"))
		return rows
	summary = data.get("summary") or {}
	return [
		(_("Total Conversations"), summary.get("total_conversations")),
		(_("Avg FRT (min)"), summary.get("avg_frt_minutes")),
		(_("Median FRT (min)"), summary.get("median_frt_minutes")),
		(_("SLA Compliance (%)"), summary.get("sla_compliance_rate")),
		(_("Avg CSAT (1-5)"), summary.get("avg_csat")),
	]


def _format_display_range(filters, data):
	start_str = filters.get("start_date") or (data.get("current_period") or {}).get("start_date") or ""
	end_str = filters.get("end_date") or (data.get("current_period") or {}).get("end_date") or ""
	start_disp = formatdate(start_str, "dd/MM/yyyy") if start_str else "—"
	end_disp = formatdate(end_str, "dd/MM/yyyy") if end_str else "—"
	return f"{start_disp} – {end_disp}"


def _build_digest_html(schedule, report_key, filters, data, summary_rows, is_test=False):
	period_text = _format_display_range(filters, data)
	tag = f" [{_('TEST')}]" if is_test else ""
	rows_html = "".join(
		f"<tr>"
		f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;color:#374151;'>{escape(cstr(label))}</td>"
		f"<td style='padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-weight:600;color:#111827;'>"
		f"{escape('—' if val is None else cstr(val))}</td>"
		f"</tr>"
		for label, val in summary_rows
	)
	return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: "DejaVu Sans", Arial, sans-serif; color: #1f2937; font-size: 13px; line-height: 1.5; }}
    .card {{ max-width: 640px; margin: 0 auto; border: 1px solid #e5e7eb; border-radius: 8px; padding: 20px; background: #ffffff; }}
    h1 {{ font-size: 18px; margin: 0 0 6px; color: #111827; }}
    .meta {{ color: #6b7280; font-size: 12px; margin-bottom: 16px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
    th {{ text-align: left; padding: 8px 10px; background: #f9fafb; border-bottom: 1px solid #e5e7eb; font-size: 12px; color: #4b5563; }}
    .footer {{ margin-top: 16px; font-size: 12px; color: #6b7280; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{escape(cstr(schedule.report_title))}{escape(tag)}</h1>
    <div class="meta">
      {escape(_('Report'))}: {escape(cstr(schedule.report_type))} &middot;
      {escape(_('Frequency'))}: {escape(cstr(schedule.frequency))} &middot;
      {escape(_('Period'))}: {escape(period_text)}
    </div>
    <table>
      <thead>
        <tr>
          <th>{escape(_('Metric'))}</th>
          <th style="text-align:right;">{escape(_('Value'))}</th>
        </tr>
      </thead>
      <tbody>{rows_html}</tbody>
    </table>
    <p class="footer">
      {escape(_('Attachment format'))}: {escape(cstr(schedule.attachment_format))}.
      {escape(_('Generated by DoubleT CRM Scheduled Reports.'))}
    </p>
  </div>
</body>
</html>"""


def _build_attachment(schedule, report_key, filters, data, summary_rows, now_dt):
	today_str = str(getdate(now_dt))
	fmt = cstr(schedule.attachment_format).strip()
	if fmt.upper() in ("EXCEL", "XLSX"):
		filename, xlsx_bytes, _row_count, _actual = report_tools.export_report_xlsx_payload(report_key, filters)
		return filename, xlsx_bytes
	if fmt.upper() == "PDF":
		pdf_html = _build_digest_html(schedule, report_key, filters, data, summary_rows, is_test=False)
		pdf_bytes = get_pdf(pdf_html, {"page-size": "A4", "orientation": "Portrait"})
		return f"{report_key}-{today_str}.pdf", pdf_bytes

	exported = report_tools.export_report(report_key, filters)
	return exported["filename"], exported["content"].encode("utf-8")


def _resolve_outgoing_sender():
	outgoing = EmailAccount.find_outgoing(match_by_doctype=DOCTYPE, _raise_error=False)
	if outgoing and getattr(outgoing, "enable_outgoing", 0) and getattr(outgoing, "email_id", None):
		return outgoing.email_id
	rows = frappe.get_all(
		"Email Account",
		filters={"enable_outgoing": 1},
		fields=["email_id"],
		order_by="default_outgoing desc, modified desc",
		limit_page_length=1,
	)
	if rows and rows[0].get("email_id"):
		return rows[0]["email_id"]
	return None


def _sanitize_error_text(text: str) -> str:
	"""Redact embedded URLs credentials, bearer tokens, or key=value secrets before storing error logs."""
	clean = cstr(text or "").strip()
	clean = re.sub(r"(://[^:/@\s]+:)[^@\s]+(@)", r"\1[REDACTED]\2", clean)
	clean = re.sub(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-+=]+", r"\1 [REDACTED]", clean)
	clean = re.sub(
		r"(?i)\b(password|passwd|pwd|secret|token|api_key|apikey)\s*[:=]\s*[^\s,;\"']+",
		r"\1=[REDACTED]",
		clean,
	)
	return clean


def _deliver_scheduled_report(doc, is_test=False, now=None, period_key=None):
	current_dt = get_datetime(now or now_datetime())
	recipients = parse_and_validate_recipients(doc.recipients)
	report_key, filters = _report_filters_for_schedule(doc, current_dt)
	config = report_tools.REPORTS[report_key]
	data = config["method"](**filters)
	summary_rows = _summary_rows_for_digest(report_key, data)
	html_body = _build_digest_html(doc, report_key, filters, data, summary_rows, is_test=is_test)

	try:
		fname, fcontent = _build_attachment(doc, report_key, filters, data, summary_rows, current_dt)
		sender = _resolve_outgoing_sender()
		prefix = "[TEST] " if is_test else ""
		subject = f"{prefix}{doc.report_title} ({_format_display_range(filters, data)})"
		frappe.sendmail(
			recipients=recipients,
			sender=sender,
			subject=subject,
			message=html_body,
			attachments=[{"fname": fname, "fcontent": fcontent}],
			delayed=False,
			now=True,
			add_unsubscribe_link=0,
			reference_doctype=DOCTYPE,
			reference_name=doc.name,
		)
	except Exception as exc:
		err_text = _sanitize_error_text(cstr(exc).strip() or exc.__class__.__name__)
		doc.db_set("last_run_status", "Failed", update_modified=False)
		doc.db_set("last_error", err_text[:500], update_modified=False)
		doc.last_run_status = "Failed"
		doc.last_error = err_text[:500]
		return {
			"ok": False,
			"status": "Failed",
			"error": err_text[:500],
			"schedule": _serialize_schedule(doc),
		}

	doc.db_set("last_sent_at", current_dt, update_modified=False)
	doc.db_set("last_run_status", "Sent", update_modified=False)
	doc.db_set("last_error", "", update_modified=False)
	doc.last_sent_at = current_dt
	doc.last_run_status = "Sent"
	doc.last_error = ""
	if period_key and not is_test:
		doc.db_set("last_period_key", period_key, update_modified=False)
		doc.last_period_key = period_key

	return {
		"ok": True,
		"status": "Sent",
		"filename": fname,
		"recipients": recipients,
		"schedule": _serialize_schedule(doc),
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_scheduled_reports() -> dict:
	"""List configured scheduled reports for Administrators and Sales Managers."""
	_require_manager()
	rows = frappe.get_list(
		DOCTYPE,
		fields=[
			"name", "report_title", "report_type", "frequency", "send_hour",
			"day_of_week", "day_of_month", "attachment_format", "recipients",
			"enabled", "last_sent_at", "last_period_key", "last_run_status",
			"last_error", "owner", "modified",
		],
		order_by="modified desc, name desc",
		limit_page_length=0,
	)
	return {
		"can_manage": True,
		"items": [_serialize_schedule(frappe._dict(row)) for row in rows],
		"options": {
			"report_types": list(VALID_REPORT_TYPES),
			"frequencies": list(VALID_FREQUENCIES),
			"weekdays": list(VALID_WEEKDAYS),
			"formats": list(VALID_FORMATS),
		},
	}


@frappe.whitelist(methods=["POST"])
def save_scheduled_report(data: str | dict) -> dict:
	"""Create or update a scheduled report configuration."""
	_require_manager()
	payload = _parse_payload(data)
	name = cstr(payload.get("name")).strip()
	fields = {
		"report_title": payload.get("report_title"),
		"report_type": payload.get("report_type") or "Sales Performance",
		"frequency": payload.get("frequency") or "Weekly",
		"send_hour": payload.get("send_hour") if payload.get("send_hour") not in (None, "") else 8,
		"day_of_week": payload.get("day_of_week") or "Monday",
		"day_of_month": payload.get("day_of_month") if payload.get("day_of_month") not in (None, "") else 1,
		"attachment_format": payload.get("attachment_format") or "Excel",
		"recipients": payload.get("recipients"),
		"enabled": 1 if cint(payload.get("enabled", 1)) else 0,
	}
	if name:
		doc = frappe.get_doc(DOCTYPE, name)
		doc.check_permission("write")
		doc.update(fields)
		doc.save()
	else:
		doc = frappe.get_doc({"doctype": DOCTYPE, **fields})
		doc.check_permission("create")
		doc.insert()
	return _serialize_schedule(doc)


@frappe.whitelist(methods=["POST"])
def toggle_scheduled_report(name: str, enabled: int | str) -> dict:
	"""Enable or disable a scheduled report."""
	_require_manager()
	doc = frappe.get_doc(DOCTYPE, cstr(name).strip())
	doc.check_permission("write")
	doc.enabled = 1 if cint(enabled) else 0
	doc.save()
	return _serialize_schedule(doc)


@frappe.whitelist(methods=["POST"])
def delete_scheduled_report(name: str) -> dict:
	"""Delete a scheduled report."""
	_require_manager()
	clean_name = cstr(name).strip()
	doc = frappe.get_doc(DOCTYPE, clean_name)
	doc.check_permission("delete")
	frappe.delete_doc(DOCTYPE, clean_name)
	return {"deleted": clean_name}


@frappe.whitelist(methods=["POST"])
def send_test_now(name: str) -> dict:
	"""Immediately generate and send a test report digest without poisoning scheduled period_key."""
	_require_manager()
	doc = frappe.get_doc(DOCTYPE, cstr(name).strip())
	doc.check_permission("read")
	doc.check_permission("write")
	return _deliver_scheduled_report(doc, is_test=True, now=now_datetime())


def process_due_scheduled_reports(now=None):
	"""Hourly scheduler job: run due scheduled reports idempotently per period_key."""
	current_dt = get_datetime(now or now_datetime())
	names = frappe.get_all(
		DOCTYPE,
		filters={"enabled": 1},
		pluck="name",
		order_by="creation asc, name asc",
		limit_page_length=0,
	)
	results = []
	prev_user = frappe.session.user
	for name in names:
		doc = frappe.get_doc(DOCTYPE, name, for_update=True)
		due, period_key = is_schedule_due(doc, current_dt)
		if not due:
			if cstr(doc.last_period_key).strip() == period_key and period_key:
				results.append({"name": name, "status": "Skipped", "reason": "already_sent_for_period"})
			continue

		owner = doc.owner or "Administrator"
		owner_enabled = owner == "Administrator" or bool(frappe.db.get_value("User", owner, "enabled"))
		if not owner_enabled or not _is_manager(owner):
			doc.db_set("last_run_status", "Skipped", update_modified=False)
			doc.db_set(
				"last_error",
				"Schedule owner is disabled or lacks Administrator / Sales Manager permission.",
				update_modified=False,
			)
			results.append({"name": name, "status": "Skipped", "reason": "unauthorized_owner"})
			continue

		try:
			frappe.set_user(owner)
			outcome = _deliver_scheduled_report(doc, is_test=False, now=current_dt, period_key=period_key)
			results.append({"name": name, "status": outcome["status"], "period_key": period_key})
		finally:
			frappe.set_user(prev_user)

	return results
