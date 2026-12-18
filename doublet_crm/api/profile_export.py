from __future__ import annotations

import base64
from html import escape
import io
import re

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt, format_datetime, formatdate, get_fullname, now_datetime
from frappe.utils.pdf import get_pdf

from doublet_crm.api.history import (
	_check_target_access,
	_collect_customer_scopes,
	_require_crm_user,
	get_customer_timeline,
)
from doublet_crm.currency import format_money, get_base_currency
from doublet_crm.report_tools import (
	XLSX_MIME_TYPE,
	_auto_fit_worksheet_columns,
	_safe_cell,
	_xlsx_cell_value,
)

SUPPORTED_EXPORT_DOCTYPES = frozenset({"DoubleT Contact", "DoubleT Company"})
PDF_MIME_TYPE = "application/pdf"


def _fmt_date(value) -> str:
	if not value:
		return "—"
	try:
		return formatdate(str(value)[:10], "dd/MM/yyyy")
	except Exception:
		return cstr(value) or "—"


def _fmt_datetime(value) -> str:
	if not value:
		return "—"
	try:
		return format_datetime(value, "dd/MM/yyyy HH:mm")
	except Exception:
		text = cstr(value)
		if len(text) >= 16:
			return f"{_fmt_date(text[:10])} {text[11:16]}"
		return _fmt_date(text)


def _safe_filename(doctype: str, docname: str, ext: str, generated_at) -> str:
	prefix = "contact" if doctype == "DoubleT Contact" else "company"
	slug = re.sub(r"[^A-Za-z0-9._-]+", "-", cstr(docname)).strip("-") or "profile"
	date_part = cstr(generated_at)[:10] or "export"
	return f"{prefix}-{slug}-{date_part}.{ext}"


def _build_profile_export_context(doctype: str, docname: str) -> dict:
	_require_crm_user()
	dt = cstr(doctype).strip()
	if dt not in SUPPORTED_EXPORT_DOCTYPES:
		frappe.throw(
			_("Profile export only supports DoubleT Contact and DoubleT Company."),
			frappe.ValidationError,
		)
	doc = _check_target_access(dt, cstr(docname).strip())
	doc.apply_fieldlevel_read_permissions()

	summary, _scopes, complete = _collect_customer_scopes(doc)
	timeline = get_customer_timeline(dt, doc.name, channel="All", limit=250)
	activities = [
		item for item in (timeline.get("items") or []) if item.get("channel") != "sales"
	]

	perms = summary.get("permissions") or {}
	base_currency = get_base_currency()
	deals = summary.get("deals") or []
	quotations = summary.get("quotations") or []
	orders = summary.get("orders") or []

	can_deals = bool(perms.get("deals"))
	can_quotations = bool(perms.get("quotations"))
	can_orders = bool(perms.get("orders"))

	deals_total = (
		sum(flt(d.get("base_amount") if d.get("base_amount") is not None else d.get("amount")) for d in deals)
		if can_deals
		else None
	)
	quotations_total = (
		sum(
			flt(q.get("base_grand_total") if q.get("base_grand_total") is not None else q.get("grand_total"))
			for q in quotations
		)
		if can_quotations
		else None
	)
	orders_total = (
		sum(
			flt(o.get("base_total") if o.get("base_total") is not None else o.get("total"))
			for o in orders
			if cstr(o.get("status")) != "Cancelled"
		)
		if can_orders
		else None
	)

	now_dt = now_datetime()
	exported_by = get_fullname(frappe.session.user) or frappe.session.user

	company_label = ""
	if dt == "DoubleT Contact" and doc.get("company"):
		if frappe.has_permission("DoubleT Company", "read", doc=doc.company):
			company_label = frappe.db.get_value("DoubleT Company", doc.company, "company_name") or doc.company
		else:
			company_label = _("Restricted")

	owner_field = "contact_owner" if dt == "DoubleT Contact" else "company_owner"
	owner_user = doc.get(owner_field) or doc.get("owner") or ""
	owner_label = (get_fullname(owner_user) or owner_user) if owner_user else "—"

	record_title = (summary.get("record") or {}).get("title") or doc.name

	profile_fields = [
		(_("Record Type"), _("Contact") if dt == "DoubleT Contact" else _("Company")),
		(_("Record ID"), doc.name),
		(_("Name"), record_title),
		(_("Email"), doc.get("email") or "—"),
		(_("Phone"), doc.get("phone") or "—"),
		(_("Owner"), owner_label),
	]
	if dt == "DoubleT Contact":
		profile_fields.extend(
			[
				(_("Company"), company_label or "—"),
				(_("Job Title"), doc.get("job_title") or "—"),
				(_("Birthday"), _fmt_date(doc.get("birthday"))),
				(_("Address"), doc.get("address") or "—"),
			]
		)
	else:
		profile_fields.extend(
			[
				(_("Tax ID"), doc.get("tax_id") or "—"),
				(_("Industry"), doc.get("industry") or "—"),
				(_("Size"), doc.get("size") or "—"),
				(_("Website"), doc.get("website") or "—"),
				(_("Address"), doc.get("address") or "—"),
			]
		)
	profile_fields.extend(
		[
			(_("Created On"), _fmt_date(doc.get("creation"))),
			(_("Exported At"), _fmt_datetime(now_dt)),
			(_("Exported By"), exported_by),
		]
	)

	kpis = [
		{
			"label": _("Deals"),
			"count": len(deals) if can_deals else None,
			"total": deals_total,
			"restricted": not can_deals,
		},
		{
			"label": _("Quotations"),
			"count": len(quotations) if can_quotations else None,
			"total": quotations_total,
			"restricted": not can_quotations,
		},
		{
			"label": _("Orders (Active)"),
			"count": len(orders) if can_orders else None,
			"total": orders_total,
			"restricted": not can_orders,
		},
		{
			"label": _("Activities / Interactions"),
			"count": len(activities),
			"total": None,
			"restricted": bool(timeline.get("restricted_channels")),
		},
	]

	return {
		"doctype": dt,
		"docname": doc.name,
		"title": record_title,
		"generated_at": now_dt,
		"exported_at_display": _fmt_datetime(now_dt),
		"exported_by": exported_by,
		"base_currency": base_currency,
		"profile_fields": profile_fields,
		"kpis": kpis,
		"deals": deals,
		"quotations": quotations,
		"orders": orders,
		"activities": activities,
		"permissions": perms,
		"restricted_channels": timeline.get("restricted_channels") or [],
		"complete": complete and timeline.get("complete", True),
		"counts": {
			"deals": len(deals) if can_deals else None,
			"quotations": len(quotations) if can_quotations else None,
			"orders": len(orders) if can_orders else None,
			"activities": len(activities),
		},
	}


def _style_header_row(ws, row_idx: int, col_count: int) -> None:
	from openpyxl.styles import Font, PatternFill

	bold_font = Font(bold=True)
	header_fill = PatternFill(fill_type="solid", start_color="F3F4F6", end_color="F3F4F6")
	for col_idx in range(1, col_count + 1):
		cell = ws.cell(row=row_idx, column=col_idx)
		cell.font = bold_font
		cell.fill = header_fill


def _build_profile_xlsx_bytes(ctx: dict) -> bytes:
	from openpyxl import Workbook
	from openpyxl.styles import Font

	wb = Workbook()

	# 1. Overview
	ws_overview = wb.active
	ws_overview.title = "Overview"
	ws_overview.append([_safe_cell(f"{ctx['title']} — {_('360° Customer Profile')}")])
	ws_overview["A1"].font = Font(bold=True, size=14)
	ws_overview.append([])

	ws_overview.append([_safe_cell(_("Field")), _safe_cell(_("Value"))])
	_style_header_row(ws_overview, ws_overview.max_row, 2)
	for label, val in ctx["profile_fields"]:
		ws_overview.append([_xlsx_cell_value(label), _xlsx_cell_value(val)])

	ws_overview.append([])
	ws_overview.append([_safe_cell(_("KPI Summary")), _safe_cell(_("Count")), _safe_cell(f"{_('Total Value')} ({ctx['base_currency']})")])
	_style_header_row(ws_overview, ws_overview.max_row, 3)
	for kpi in ctx["kpis"]:
		count_cell = _("Restricted") if kpi["count"] is None else kpi["count"]
		if kpi["total"] is None:
			total_cell = _("Restricted") if kpi["restricted"] and kpi["count"] is None else "—"
		else:
			total_cell = flt(kpi["total"], 2)
		ws_overview.append([
			_xlsx_cell_value(kpi["label"]),
			_xlsx_cell_value(count_cell),
			_xlsx_cell_value(total_cell),
		])
	_auto_fit_worksheet_columns(ws_overview)

	# 2. Deals
	ws_deals = wb.create_sheet("Deals")
	deal_headers = [
		"ID", "Deal Title", "Stage", "Deal Type", "Amount", "Currency",
		f"Base Amount ({ctx['base_currency']})", "Expected Close Date", "Won On", "Created On",
	]
	ws_deals.append(deal_headers)
	_style_header_row(ws_deals, 1, len(deal_headers))
	if not ctx["permissions"].get("deals"):
		ws_deals.append([_safe_cell(_("You do not have permission to view Deals."))])
	elif not ctx["deals"]:
		ws_deals.append([_safe_cell(_("No authorized deals found."))])
	else:
		for d in ctx["deals"]:
			ws_deals.append([
				_xlsx_cell_value(d.get("name")),
				_xlsx_cell_value(d.get("deal_title") or d.get("label")),
				_xlsx_cell_value(d.get("stage")),
				_xlsx_cell_value(d.get("deal_type")),
				_xlsx_cell_value(d.get("amount")),
				_xlsx_cell_value(d.get("currency")),
				_xlsx_cell_value(d.get("base_amount")),
				_xlsx_cell_value(_fmt_date(d.get("expected_close_date"))),
				_xlsx_cell_value(_fmt_date(d.get("won_on"))),
				_xlsx_cell_value(_fmt_date(d.get("creation"))),
			])
	_auto_fit_worksheet_columns(ws_deals)

	# 3. Quotations
	ws_quotes = wb.create_sheet("Quotations")
	quote_headers = [
		"ID", "Status", "Approval Status", "Quotation Date", "Valid Until",
		"Grand Total", "Currency", f"Base Grand Total ({ctx['base_currency']})", "Deal", "Created On",
	]
	ws_quotes.append(quote_headers)
	_style_header_row(ws_quotes, 1, len(quote_headers))
	if not ctx["permissions"].get("quotations"):
		ws_quotes.append([_safe_cell(_("You do not have permission to view Quotations."))])
	elif not ctx["quotations"]:
		ws_quotes.append([_safe_cell(_("No authorized quotations found."))])
	else:
		for q in ctx["quotations"]:
			ws_quotes.append([
				_xlsx_cell_value(q.get("name")),
				_xlsx_cell_value(q.get("status")),
				_xlsx_cell_value(q.get("approval_status")),
				_xlsx_cell_value(_fmt_date(q.get("quotation_date"))),
				_xlsx_cell_value(_fmt_date(q.get("valid_until"))),
				_xlsx_cell_value(q.get("grand_total")),
				_xlsx_cell_value(q.get("currency")),
				_xlsx_cell_value(q.get("base_grand_total")),
				_xlsx_cell_value(q.get("deal")),
				_xlsx_cell_value(_fmt_date(q.get("creation"))),
			])
	_auto_fit_worksheet_columns(ws_quotes)

	# 4. Orders
	ws_orders = wb.create_sheet("Orders")
	order_headers = [
		"ID", "Status", "Order Source", "Source Order Status", "Order Date",
		"Total", "Currency", f"Base Total ({ctx['base_currency']})", "Deal", "Quotation", "Created On",
	]
	ws_orders.append(order_headers)
	_style_header_row(ws_orders, 1, len(order_headers))
	if not ctx["permissions"].get("orders"):
		ws_orders.append([_safe_cell(_("You do not have permission to view Orders."))])
	elif not ctx["orders"]:
		ws_orders.append([_safe_cell(_("No authorized orders found."))])
	else:
		for o in ctx["orders"]:
			ws_orders.append([
				_xlsx_cell_value(o.get("name")),
				_xlsx_cell_value(o.get("status")),
				_xlsx_cell_value(o.get("order_source")),
				_xlsx_cell_value(o.get("source_order_status")),
				_xlsx_cell_value(_fmt_date(o.get("order_date"))),
				_xlsx_cell_value(o.get("total")),
				_xlsx_cell_value(o.get("currency")),
				_xlsx_cell_value(o.get("base_total")),
				_xlsx_cell_value(o.get("deal")),
				_xlsx_cell_value(o.get("quotation")),
				_xlsx_cell_value(_fmt_date(o.get("creation"))),
			])
	_auto_fit_worksheet_columns(ws_orders)

	# 5. Activities
	ws_activities = wb.create_sheet("Activities")
	act_headers = ["Channel", "Title", "Summary", "Status", "Actor", "Related Record", "Date"]
	ws_activities.append(act_headers)
	_style_header_row(ws_activities, 1, len(act_headers))
	if not ctx["activities"]:
		ws_activities.append([_safe_cell(_("No authorized activities found."))])
	else:
		for a in ctx["activities"]:
			ws_activities.append([
				_xlsx_cell_value(a.get("channel")),
				_xlsx_cell_value(a.get("title")),
				_xlsx_cell_value(a.get("subtitle")),
				_xlsx_cell_value(a.get("status")),
				_xlsx_cell_value(a.get("actor")),
				_xlsx_cell_value(a.get("scope_label") or a.get("scope_name")),
				_xlsx_cell_value(_fmt_datetime(a.get("timestamp"))),
			])
	_auto_fit_worksheet_columns(ws_activities)

	out = io.BytesIO()
	wb.save(out)
	return out.getvalue()


def _render_html_table(headers: list[str], rows: list[list[str]], empty_text: str) -> str:
	if not rows:
		return f"<p class='muted'>{escape(empty_text)}</p>"
	th_html = "".join(f"<th>{escape(cstr(h))}</th>" for h in headers)
	body_html = "".join(
		"<tr>" + "".join(f"<td>{escape(cstr(cell) if cell is not None else '—')}</td>" for cell in row) + "</tr>"
		for row in rows
	)
	return f"<table><thead><tr>{th_html}</tr></thead><tbody>{body_html}</tbody></table>"


def _build_profile_pdf_html(ctx: dict) -> str:
	base_currency = ctx["base_currency"]
	profile_rows = "".join(
		f"<tr><td class='label'>{escape(cstr(k))}</td><td>{escape(cstr(v))}</td></tr>"
		for k, v in ctx["profile_fields"]
	)

	kpi_rows = []
	for kpi in ctx["kpis"]:
		cnt_str = _("Restricted") if kpi["count"] is None else str(kpi["count"])
		if kpi["total"] is None:
			total_str = _("Restricted") if kpi["restricted"] and kpi["count"] is None else "—"
		else:
			total_str = format_money(kpi["total"], base_currency)
		kpi_rows.append([kpi["label"], cnt_str, total_str])
	kpi_table = _render_html_table([_("Metric"), _("Count"), _("Total Value")], kpi_rows, _("No data"))

	if not ctx["permissions"].get("deals"):
		deals_html = f"<p class='muted'>{escape(_('You do not have permission to view Deals.'))}</p>"
	else:
		deals_html = _render_html_table(
			[_("ID"), _("Deal Title"), _("Stage"), _("Amount"), _("Expected Close Date"), _("Created On")],
			[
				[
					d.get("name"),
					d.get("deal_title") or d.get("label"),
					d.get("stage"),
					format_money(d.get("amount"), d.get("currency") or base_currency),
					_fmt_date(d.get("expected_close_date")),
					_fmt_date(d.get("creation")),
				]
				for d in ctx["deals"]
			],
			_("No authorized deals found."),
		)

	if not ctx["permissions"].get("quotations"):
		quotes_html = f"<p class='muted'>{escape(_('You do not have permission to view Quotations.'))}</p>"
	else:
		quotes_html = _render_html_table(
			[_("ID"), _("Status"), _("Quotation Date"), _("Valid Until"), _("Grand Total"), _("Deal")],
			[
				[
					q.get("name"),
					q.get("status"),
					_fmt_date(q.get("quotation_date")),
					_fmt_date(q.get("valid_until")),
					format_money(q.get("grand_total"), q.get("currency") or base_currency),
					q.get("deal") or "—",
				]
				for q in ctx["quotations"]
			],
			_("No authorized quotations found."),
		)

	if not ctx["permissions"].get("orders"):
		orders_html = f"<p class='muted'>{escape(_('You do not have permission to view Orders.'))}</p>"
	else:
		orders_html = _render_html_table(
			[_("ID"), _("Status"), _("Source"), _("Order Date"), _("Total"), _("Deal")],
			[
				[
					o.get("name"),
					o.get("status"),
					o.get("order_source") or "Manual",
					_fmt_date(o.get("order_date")),
					format_money(o.get("total"), o.get("currency") or base_currency),
					o.get("deal") or "—",
				]
				for o in ctx["orders"]
			],
			_("No authorized orders found."),
		)

	activities_html = _render_html_table(
		[_("Channel"), _("Title"), _("Status"), _("Actor"), _("Date")],
		[
			[
				a.get("channel"),
				a.get("title"),
				a.get("status") or "—",
				a.get("actor") or "—",
				_fmt_datetime(a.get("timestamp")),
			]
			for a in ctx["activities"]
		],
		_("No authorized activities found."),
	)

	doc_label = _("Contact") if ctx["doctype"] == "DoubleT Contact" else _("Company")
	return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: "DejaVu Sans", Arial, sans-serif; color: #111827; font-size: 11px; line-height: 1.45; margin: 16px; }}
    .header {{ border-bottom: 2px solid #111827; padding-bottom: 10px; margin-bottom: 14px; }}
    h1 {{ font-size: 18px; margin: 0 0 4px; color: #111827; }}
    h2 {{ font-size: 13px; margin: 16px 0 6px; color: #1f2937; border-bottom: 1px solid #e5e7eb; padding-bottom: 4px; }}
    .meta {{ color: #4b5563; font-size: 10.5px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 6px; margin-bottom: 10px; }}
    th, td {{ border: 1px solid #e5e7eb; padding: 5px 7px; text-align: left; vertical-align: top; word-break: break-word; }}
    th {{ background: #f3f4f6; font-weight: 600; color: #1f2937; }}
    td.label {{ width: 160px; font-weight: 600; background: #f9fafb; color: #374151; }}
    .muted {{ color: #6b7280; font-style: italic; margin: 4px 0 10px; }}
    .footer {{ margin-top: 18px; border-top: 1px solid #e5e7eb; padding-top: 8px; font-size: 10px; color: #6b7280; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>{escape(cstr(ctx['title']))}</h1>
    <div class="meta">
      {escape(doc_label)} &middot; ID: {escape(cstr(ctx['docname']))} &middot;
      {escape(_('Exported At'))}: {escape(ctx['exported_at_display'])} &middot;
      {escape(_('Exported By'))}: {escape(cstr(ctx['exported_by']))}
    </div>
  </div>

  <h2>{escape(_('Profile Overview'))}</h2>
  <table><tbody>{profile_rows}</tbody></table>

  <h2>{escape(_('KPI Summary'))}</h2>
  {kpi_table}

  <h2>{escape(_('Deals'))}</h2>
  {deals_html}

  <h2>{escape(_('Quotations'))}</h2>
  {quotes_html}

  <h2>{escape(_('Orders'))}</h2>
  {orders_html}

  <h2>{escape(_('Activities / Interactions'))}</h2>
  {activities_html}

  <div class="footer">
    {escape(_('DoubleT CRM 360° Customer Profile Export'))} &middot;
    {escape(_('Permission-scoped data for current user'))}
  </div>
</body>
</html>"""


@frappe.whitelist(methods=["GET", "POST"])
def export_profile_xlsx(doctype: str, docname: str, download: int | str = 1):
	"""Export a permission-scoped 360-degree Contact/Company profile to Excel (.xlsx)."""
	ctx = _build_profile_export_context(doctype, docname)
	xlsx_bytes = _build_profile_xlsx_bytes(ctx)
	filename = _safe_filename(ctx["doctype"], ctx["docname"], "xlsx", ctx["generated_at"])

	if cint(download):
		frappe.local.response.filename = filename
		frappe.local.response.filecontent = xlsx_bytes
		frappe.local.response.type = "binary"
		return None

	return {
		"filename": filename,
		"mime_type": XLSX_MIME_TYPE,
		"content_base64": base64.b64encode(xlsx_bytes).decode("ascii"),
		"counts": ctx["counts"],
	}


@frappe.whitelist(methods=["GET", "POST"])
def export_profile_pdf(doctype: str, docname: str, download: int | str = 1):
	"""Export a permission-scoped 360-degree Contact/Company profile to UTF-8 PDF."""
	ctx = _build_profile_export_context(doctype, docname)
	html = _build_profile_pdf_html(ctx)
	pdf_bytes = get_pdf(html, {"page-size": "A4", "orientation": "Portrait"})
	filename = _safe_filename(ctx["doctype"], ctx["docname"], "pdf", ctx["generated_at"])

	if cint(download):
		frappe.local.response.filename = filename
		frappe.local.response.filecontent = pdf_bytes
		frappe.local.response.type = "pdf"
		return None

	return {
		"filename": filename,
		"mime_type": PDF_MIME_TYPE,
		"content_base64": base64.b64encode(pdf_bytes).decode("ascii"),
		"counts": ctx["counts"],
	}
