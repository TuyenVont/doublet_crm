from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, get_datetime

from doublet_crm.currency import get_base_currency

SUPPORTED_HISTORY_DOCTYPES = frozenset({"DoubleT Contact", "DoubleT Company", "DoubleT Deal"})
ASSIGNABLE_ROLES = ("System Manager", "Sales Manager", "Sales User")
RETURNING_CUSTOMER_MIN_COUNT = 2


def _require_crm_user() -> None:
	if frappe.session.user == "Guest" or not set(frappe.get_roles()).intersection(ASSIGNABLE_ROLES):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _check_target_access(doctype: str, docname: str):
	_require_crm_user()
	if doctype not in SUPPORTED_HISTORY_DOCTYPES:
		frappe.throw(_("Unsupported DocType for customer history"), frappe.ValidationError)
	if not docname or not frappe.db.exists(doctype, docname):
		frappe.throw(_("Document not found"), frappe.DoesNotExistError)
	if not frappe.has_permission(doctype, "read", doc=docname):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_doc(doctype, docname)


def _contact_label(row: dict) -> str:
	full = " ".join(part for part in (row.get("first_name"), row.get("last_name")) if part).strip()
	return full or row.get("name") or ""


def _lead_label(row: dict) -> str:
	full = " ".join(part for part in (row.get("first_name"), row.get("last_name")) if part).strip()
	return full or row.get("company_name") or row.get("name") or ""


def _readable_record_summary(doctype: str, name: str | None, label_fn) -> tuple[dict | None, bool]:
	if not name:
		return None, True
	if not frappe.db.exists(doctype, name) or not frappe.has_permission(doctype, "read", doc=name):
		return {"restricted": True}, False
	doc = frappe.get_doc(doctype, name)
	doc.apply_fieldlevel_read_permissions()
	data = doc.as_dict()
	return {"name": name, "label": label_fn(data)}, True


def _safe_get_list(doctype: str, *, filters=None, or_filters=None, fields=None, order_by="modified desc", limit=100):
	if not frappe.has_permission(doctype, "read"):
		return [], False
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields or ["name"],
		order_by=order_by,
		limit_page_length=limit,
	)
	return rows, True


def _collect_customer_scopes(doc) -> tuple[dict, list[tuple[str, str, str]], bool]:
	"""Return (summary_payload, exact_scopes, complete) for Contact, Company, or Deal."""
	doctype = doc.doctype
	docname = doc.name
	complete = True
	permissions = {
		"leads": frappe.has_permission("DoubleT Lead", "read"),
		"deals": frappe.has_permission("DoubleT Deal", "read"),
		"quotations": frappe.has_permission("DoubleT Quotation", "read"),
		"orders": frappe.has_permission("DoubleT Order", "read"),
		"contacts": frappe.has_permission("DoubleT Contact", "read"),
		"tasks": frappe.has_permission("DoubleT Task", "read"),
		"notes": frappe.has_permission("DoubleT Note", "read"),
		"appointments": frappe.has_permission("DoubleT Appointment", "read"),
		"calls": frappe.has_permission("DoubleT Call Log", "read"),
		"emails": frappe.has_permission("Communication", "read"),
		"zalo": frappe.has_permission("DoubleT Conversation", "read"),
	}

	source_leads: list[dict] = []
	contacts: list[dict] = []
	deals: list[dict] = []
	quotations: list[dict] = []
	orders: list[dict] = []
	linked_contact = None
	linked_company = None
	linked_source_lead = None

	scopes: list[tuple[str, str, str]] = []

	if doctype == "DoubleT Deal":
		scopes.append(("DoubleT Deal", docname, doc.get("deal_title") or docname))

		linked_source_lead, ok = _readable_record_summary("DoubleT Lead", doc.get("source_lead"), _lead_label)
		complete = complete and ok
		if linked_source_lead and not linked_source_lead.get("restricted"):
			lead_doc = frappe.get_doc("DoubleT Lead", doc.source_lead)
			source_leads.append(
				{
					"name": lead_doc.name,
					"label": _lead_label(lead_doc.as_dict()),
					"status": lead_doc.get("status"),
					"source": lead_doc.get("source"),
					"converted_on": lead_doc.get("converted_on"),
					"lead_owner": lead_doc.get("lead_owner"),
				}
			)

		linked_contact, ok = _readable_record_summary("DoubleT Contact", doc.get("contact"), _contact_label)
		complete = complete and ok
		linked_company, ok = _readable_record_summary(
			"DoubleT Company", doc.get("company"), lambda r: r.get("company_name") or r.get("name") or ""
		)
		complete = complete and ok

		quotations, ok = _safe_get_list(
			"DoubleT Quotation",
			filters={"deal": docname},
			fields=[
				"name",
				"status",
				"approval_status",
				"quotation_date",
				"valid_until",
				"currency",
				"grand_total",
				"base_grand_total",
				"deal",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for q in quotations:
			scopes.append(("DoubleT Quotation", q["name"], q["name"]))

		q_names = [q["name"] for q in quotations]
		order_or_filters = [{"deal": docname}]
		if q_names:
			order_or_filters.append({"quotation": ["in", q_names]})
		orders, ok = _safe_get_list(
			"DoubleT Order",
			or_filters=order_or_filters,
			fields=[
				"name",
				"status",
				"source_order_status",
				"order_source",
				"external_order_id",
				"order_date",
				"total",
				"base_total",
				"currency",
				"deal",
				"quotation",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for o in orders:
			scopes.append(("DoubleT Order", o["name"], o["name"]))

	elif doctype == "DoubleT Contact":
		scopes.append(("DoubleT Contact", docname, _contact_label(doc.as_dict())))

		lead_rows, ok = _safe_get_list(
			"DoubleT Lead",
			filters={"converted_contact": docname},
			fields=["name", "first_name", "last_name", "company_name", "status", "source", "converted_on", "lead_owner", "creation"],
			order_by="creation desc",
		)
		complete = complete and ok
		for row in lead_rows:
			label = _lead_label(row)
			source_leads.append({**row, "label": label})
			scopes.append(("DoubleT Lead", row["name"], label))

		deal_rows, ok = _safe_get_list(
			"DoubleT Deal",
			filters={"contact": docname},
			fields=[
				"name",
				"deal_title",
				"stage",
				"currency",
				"amount",
				"base_amount",
				"expected_close_date",
				"deal_type",
				"source_lead",
				"contact",
				"company",
				"won_on",
				"lost_on",
				"creation",
			],
			order_by="modified desc",
		)
		complete = complete and ok
		for row in deal_rows:
			label = row.get("deal_title") or row["name"]
			deals.append({**row, "label": label})
			scopes.append(("DoubleT Deal", row["name"], label))

		deal_names = [d["name"] for d in deals]
		q_or = [{"contact": docname}]
		if deal_names:
			q_or.append({"deal": ["in", deal_names]})
		quotations, ok = _safe_get_list(
			"DoubleT Quotation",
			or_filters=q_or,
			fields=[
				"name",
				"status",
				"approval_status",
				"quotation_date",
				"valid_until",
				"currency",
				"grand_total",
				"base_grand_total",
				"deal",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for q in quotations:
			scopes.append(("DoubleT Quotation", q["name"], q["name"]))

		q_names = [q["name"] for q in quotations]
		o_or = [{"contact": docname}]
		if deal_names:
			o_or.append({"deal": ["in", deal_names]})
		if q_names:
			o_or.append({"quotation": ["in", q_names]})
		orders, ok = _safe_get_list(
			"DoubleT Order",
			or_filters=o_or,
			fields=[
				"name",
				"status",
				"source_order_status",
				"order_source",
				"external_order_id",
				"order_date",
				"total",
				"base_total",
				"currency",
				"deal",
				"quotation",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for o in orders:
			scopes.append(("DoubleT Order", o["name"], o["name"]))

	elif doctype == "DoubleT Company":
		company_title = doc.get("company_name") or docname
		scopes.append(("DoubleT Company", docname, company_title))

		contact_rows, ok = _safe_get_list(
			"DoubleT Contact",
			filters={"company": docname},
			fields=["name", "first_name", "last_name", "email", "phone", "job_title", "creation"],
			order_by="modified desc",
		)
		complete = complete and ok
		for row in contact_rows:
			label = _contact_label(row)
			contacts.append({**row, "label": label})
			scopes.append(("DoubleT Contact", row["name"], label))

		contact_names = [c["name"] for c in contacts]
		lead_or = [{"converted_company": docname}]
		if contact_names:
			lead_or.append({"converted_contact": ["in", contact_names]})
		lead_rows, ok = _safe_get_list(
			"DoubleT Lead",
			or_filters=lead_or,
			fields=["name", "first_name", "last_name", "company_name", "status", "source", "converted_on", "lead_owner", "creation"],
			order_by="creation desc",
		)
		complete = complete and ok
		for row in lead_rows:
			label = _lead_label(row)
			source_leads.append({**row, "label": label})
			scopes.append(("DoubleT Lead", row["name"], label))

		deal_or = [{"company": docname}]
		if contact_names:
			deal_or.append({"contact": ["in", contact_names]})
		deal_rows, ok = _safe_get_list(
			"DoubleT Deal",
			or_filters=deal_or,
			fields=[
				"name",
				"deal_title",
				"stage",
				"currency",
				"amount",
				"base_amount",
				"expected_close_date",
				"deal_type",
				"source_lead",
				"contact",
				"company",
				"won_on",
				"lost_on",
				"creation",
			],
			order_by="modified desc",
		)
		complete = complete and ok
		for row in deal_rows:
			label = row.get("deal_title") or row["name"]
			deals.append({**row, "label": label})
			scopes.append(("DoubleT Deal", row["name"], label))

		deal_names = [d["name"] for d in deals]
		q_or = [{"company": docname}]
		if deal_names:
			q_or.append({"deal": ["in", deal_names]})
		if contact_names:
			q_or.append({"contact": ["in", contact_names]})
		quotations, ok = _safe_get_list(
			"DoubleT Quotation",
			or_filters=q_or,
			fields=[
				"name",
				"status",
				"approval_status",
				"quotation_date",
				"valid_until",
				"currency",
				"grand_total",
				"base_grand_total",
				"deal",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for q in quotations:
			scopes.append(("DoubleT Quotation", q["name"], q["name"]))

		q_names = [q["name"] for q in quotations]
		o_or = [{"company": docname}]
		if deal_names:
			o_or.append({"deal": ["in", deal_names]})
		if q_names:
			o_or.append({"quotation": ["in", q_names]})
		if contact_names:
			o_or.append({"contact": ["in", contact_names]})
		orders, ok = _safe_get_list(
			"DoubleT Order",
			or_filters=o_or,
			fields=[
				"name",
				"status",
				"source_order_status",
				"order_source",
				"external_order_id",
				"order_date",
				"total",
				"base_total",
				"currency",
				"deal",
				"quotation",
				"contact",
				"company",
				"creation",
			],
			order_by="creation desc",
		)
		complete = complete and ok
		for o in orders:
			scopes.append(("DoubleT Order", o["name"], o["name"]))

	# Dedupe scopes preserving order
	seen_scopes = set()
	unique_scopes = []
	for dt, dn, lbl in scopes:
		if (dt, dn) not in seen_scopes:
			seen_scopes.add((dt, dn))
			unique_scopes.append((dt, dn, lbl))

	summary = {
		"record": {
			"doctype": doctype,
			"name": docname,
			"title": doc.get("deal_title") or doc.get("company_name") or _contact_label(doc.as_dict()) or docname,
		},
		"source_leads": source_leads,
		"contacts": contacts,
		"deals": deals,
		"quotations": quotations,
		"orders": orders,
		"linked_contact": linked_contact,
		"linked_company": linked_company,
		"linked_source_lead": linked_source_lead,
		"counts": {
			"source_leads": len(source_leads) if permissions["leads"] else None,
			"contacts": len(contacts) if permissions["contacts"] else None,
			"deals": len(deals) if permissions["deals"] else None,
			"quotations": len(quotations) if permissions["quotations"] else None,
			"orders": len(orders) if permissions["orders"] else None,
		},
		"permissions": permissions,
		"complete": complete,
	}
	return summary, unique_scopes, complete


@frappe.whitelist()
def get_customer_history(doctype: str, docname: str):
	"""Return permission-scoped sales & customer history summary without copying records."""
	doc = _check_target_access(doctype, docname)
	summary, _, _ = _collect_customer_scopes(doc)
	return summary


def _scoped_count(doctype: str, filters: list) -> int | None:
	if not frappe.has_permission(doctype, "read"):
		return None
	return len(
		frappe.get_list(
			doctype,
			filters=filters,
			pluck="name",
			limit_page_length=0,
		)
	)


@frappe.whitelist()
def get_returning_customer_status(contact: str):
	"""Return read-only returning customer status for a Contact based on permitted Orders/Won Deals."""
	_check_target_access("DoubleT Contact", contact)
	won_stages = frappe.get_all("DoubleT Deal Stage", filters={"stage_type": "WON"}, pluck="name")
	order_count = _scoped_count(
		"DoubleT Order",
		[["contact", "=", contact], ["status", "!=", "Cancelled"]],
	)
	if won_stages:
		won_deal_count = _scoped_count(
			"DoubleT Deal",
			[["contact", "=", contact], ["stage", "in", won_stages]],
		)
	else:
		won_deal_count = 0 if frappe.has_permission("DoubleT Deal", "read") else None

	known_counts = [count for count in (order_count, won_deal_count) if count is not None]
	return {
		"is_returning": any(count >= RETURNING_CUSTOMER_MIN_COUNT for count in known_counts),
		"order_count": order_count,
		"won_deal_count": won_deal_count,
		"complete": order_count is not None and won_deal_count is not None,
		"threshold": RETURNING_CUSTOMER_MIN_COUNT,
	}


def _sort_timestamp(value) -> float:
	if not value:
		return 0.0
	try:
		return get_datetime(value).timestamp()
	except Exception:
		return 0.0


@frappe.whitelist()
def get_customer_timeline(doctype: str, docname: str, channel: str = "All", limit: int | str = 100):
	"""Return unified read-only multi-channel timeline across permitted scopes."""
	doc = _check_target_access(doctype, docname)
	max_items = min(max(cint(limit) or 100, 1), 250)
	summary, scopes, complete = _collect_customer_scopes(doc)
	permissions = summary["permissions"]

	# Restrict scopes for Activity/Call/Zalo/Email projection:
	# - For DoubleT Deal: scopes already contains ONLY this Deal + its own Quotations/Orders.
	# - For Contact/Company: scopes contains Contact/Company + its readable Leads/Deals/Quotations/Orders.
	items: list[dict] = []
	seen_ids: set[str] = set()
	restricted_channels: set[str] = set()

	def add_item(item: dict):
		item_id = item["id"]
		if item_id in seen_ids:
			return
		seen_ids.add(item_id)
		items.append(item)

	want = (channel or "All").strip().lower()
	want_all = want in ("", "all")

	# 1. Sales milestones (Leads / Deals / Quotations / Orders)
	if want_all or want == "sales":
		if doctype != "DoubleT Deal":
			for lead in summary["source_leads"]:
				add_item(
					{
						"id": f"sales:DoubleT Lead:{lead['name']}",
						"channel": "sales",
						"source_doctype": "DoubleT Lead",
						"source_name": lead["name"],
						"scope_doctype": "DoubleT Lead",
						"scope_name": lead["name"],
						"scope_label": lead["label"],
						"title": lead["label"],
						"subtitle": _("Source Lead ({0})").format(lead.get("source") or _("Direct")),
						"status": lead.get("status") or "",
						"timestamp": lead.get("converted_on") or lead.get("creation"),
						"actor": lead.get("lead_owner") or "",
						"meta": {"kind": "lead", "source": lead.get("source")},
					}
				)
			for deal in summary["deals"]:
				add_item(
					{
						"id": f"sales:DoubleT Deal:{deal['name']}",
						"channel": "sales",
						"source_doctype": "DoubleT Deal",
						"source_name": deal["name"],
						"scope_doctype": "DoubleT Deal",
						"scope_name": deal["name"],
						"scope_label": deal["label"],
						"title": deal["label"],
						"subtitle": _("Deal · {0}").format(deal.get("stage") or ""),
						"status": deal.get("stage") or "",
						"timestamp": deal.get("won_on") or deal.get("lost_on") or deal.get("creation"),
						"actor": "",
						"meta": {"kind": "deal", "amount": deal.get("amount"), "currency": deal.get("currency") or get_base_currency(), "base_amount": deal.get("base_amount")},
					}
				)
		for q in summary["quotations"]:
			add_item(
				{
					"id": f"sales:DoubleT Quotation:{q['name']}",
					"channel": "sales",
					"source_doctype": "DoubleT Quotation",
					"source_name": q["name"],
					"scope_doctype": "DoubleT Quotation",
					"scope_name": q["name"],
					"scope_label": q["name"],
					"title": q["name"],
					"subtitle": _("Quotation"),
					"status": q.get("status") or "",
					"timestamp": q.get("quotation_date") or q.get("creation"),
					"actor": "",
					"meta": {"kind": "quotation", "grand_total": q.get("grand_total"), "currency": q.get("currency") or get_base_currency(), "base_grand_total": q.get("base_grand_total")},
				}
			)
		for o in summary["orders"]:
			add_item(
				{
					"id": f"sales:DoubleT Order:{o['name']}",
					"channel": "sales",
					"source_doctype": "DoubleT Order",
					"source_name": o["name"],
					"scope_doctype": "DoubleT Order",
					"scope_name": o["name"],
					"scope_label": o["name"],
					"title": o["name"],
					"subtitle": _("Order · {0}").format(o.get("order_source") or "Manual"),
					"status": o.get("status") or "",
					"timestamp": o.get("order_date") or o.get("creation"),
					"actor": "",
					"meta": {
						"kind": "order",
						"total": o.get("total"),
						"base_total": o.get("base_total"),
						"currency": o.get("currency"),
						"external_order_id": o.get("external_order_id"),
					},
				}
			)

	# Activity reference scopes (Tasks, Notes, Appointments, Calls, Zalo only link Lead/Deal/Contact/Company)
	activity_scopes = [(dt, dn, lbl) for dt, dn, lbl in scopes if dt in {"DoubleT Lead", "DoubleT Deal", "DoubleT Contact", "DoubleT Company"}]

	# 2. Tasks, Notes, Appointments, Comments
	for ref_dt, ref_dn, ref_lbl in activity_scopes:
		if want_all or want == "task":
			if permissions["tasks"]:
				tasks = frappe.get_list(
					"DoubleT Task",
					filters={"reference_doctype": ref_dt, "reference_docname": ref_dn},
					fields=["name", "title", "status", "priority", "due_date", "assigned_to", "creation", "owner"],
					order_by="creation desc",
					limit_page_length=50,
				)
				for t in tasks:
					add_item(
						{
							"id": f"task:DoubleT Task:{t['name']}",
							"channel": "task",
							"source_doctype": "DoubleT Task",
							"source_name": t["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": t.get("title") or t["name"],
							"subtitle": t.get("priority") or "",
							"status": t.get("status") or "",
							"timestamp": t.get("due_date") or t.get("creation"),
							"actor": t.get("assigned_to") or t.get("owner") or "",
							"meta": {"due_date": t.get("due_date"), "priority": t.get("priority")},
						}
					)
			else:
				restricted_channels.add("task")

		if want_all or want == "note":
			if permissions["notes"]:
				notes = frappe.get_list(
					"DoubleT Note",
					filters={"reference_doctype": ref_dt, "reference_name": ref_dn},
					fields=["name", "title", "content", "owner", "creation"],
					order_by="creation desc",
					limit_page_length=50,
				)
				for n in notes:
					add_item(
						{
							"id": f"note:DoubleT Note:{n['name']}",
							"channel": "note",
							"source_doctype": "DoubleT Note",
							"source_name": n["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": n.get("title") or _("Note"),
							"subtitle": (n.get("content") or "")[:160],
							"status": "",
							"timestamp": n.get("creation"),
							"actor": n.get("owner") or "",
							"meta": {},
						}
					)
			else:
				restricted_channels.add("note")

		if want_all or want == "appointment":
			if permissions["appointments"]:
				appts = frappe.get_list(
					"DoubleT Appointment",
					filters={"reference_doctype": ref_dt, "reference_docname": ref_dn},
					fields=["name", "title", "starts_on", "ends_on", "status", "assigned_to", "location", "creation", "owner"],
					order_by="starts_on desc",
					limit_page_length=50,
				)
				for a in appts:
					add_item(
						{
							"id": f"appointment:DoubleT Appointment:{a['name']}",
							"channel": "appointment",
							"source_doctype": "DoubleT Appointment",
							"source_name": a["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": a.get("title") or a["name"],
							"subtitle": a.get("location") or "",
							"status": a.get("status") or "",
							"timestamp": a.get("starts_on") or a.get("creation"),
							"actor": a.get("assigned_to") or a.get("owner") or "",
							"meta": {"starts_on": a.get("starts_on"), "ends_on": a.get("ends_on")},
						}
					)
			else:
				restricted_channels.add("appointment")

		# 3. Calls (read-only via frappe.get_list respecting permissions.py)
		if want_all or want == "call":
			if permissions["calls"]:
				calls = frappe.get_list(
					"DoubleT Call Log",
					filters={"reference_doctype": ref_dt, "reference_name": ref_dn},
					fields=["name", "agent", "call_type", "duration", "status", "start_time", "from_number", "to_number", "creation"],
					order_by="creation desc",
					limit_page_length=50,
				)
				for c in calls:
					number = c.get("from_number") if str(c.get("call_type") or "").startswith("Incoming") else c.get("to_number")
					add_item(
						{
							"id": f"call:DoubleT Call Log:{c['name']}",
							"channel": "call",
							"source_doctype": "DoubleT Call Log",
							"source_name": c["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": f"{c.get('call_type') or 'Call'} · {number or c['name']}",
							"subtitle": _("{0}s").format(c.get("duration") or 0),
							"status": c.get("status") or "",
							"timestamp": c.get("start_time") or c.get("creation"),
							"actor": c.get("agent") or "",
							"meta": {"duration": c.get("duration"), "call_type": c.get("call_type")},
						}
					)
			else:
				restricted_channels.add("call")

		# 4. Zalo OA (read-only projection from Thư's zalo_inbox)
		if want_all or want == "zalo":
			try:
				from doublet_crm.zalo_inbox import list_record_conversations

				raw_zalo = list_record_conversations(ref_dt, ref_dn)
				if isinstance(raw_zalo, dict):
					if not raw_zalo.get("can_read", True):
						restricted_channels.add("zalo")
						convs = []
					else:
						convs = raw_zalo.get("conversations") or []
				else:
					convs = raw_zalo or []
				for conv in convs:
					add_item(
						{
							"id": f"zalo:DoubleT Conversation:{conv['name']}",
							"channel": "zalo",
							"source_doctype": "DoubleT Conversation",
							"source_name": conv["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": conv.get("display_name") or conv.get("customer_label") or conv.get("external_user_id") or conv["name"],
							"subtitle": conv.get("last_message_preview") or _("OA {0}").format(conv.get("oa_id") or ""),
							"status": conv.get("handling_status") or "",
							"timestamp": conv.get("last_message_sent_at") or conv.get("modified") or conv.get("creation"),
							"actor": conv.get("assigned_to") or "",
							"meta": {"conversation": conv["name"], "oa_id": conv.get("oa_id")},
						}
					)
			except frappe.PermissionError:
				restricted_channels.add("zalo")
			except Exception:
				frappe.log_error(frappe.get_traceback(), "B03 Customer Timeline Zalo Projection")
				complete = False

	# 5. Email Inbox projection (B16 contract: exact reference_doctype + reference_name, dedupe by thread name)
	if want_all or want == "email":
		if not permissions["emails"]:
			restricted_channels.add("email")
		else:
			from doublet_crm.email_inbox import list_threads

			for ref_dt, ref_dn, ref_lbl in scopes:
				if ref_dt not in {"DoubleT Lead", "DoubleT Contact", "DoubleT Deal", "DoubleT Quotation"}:
					continue
				try:
					res = list_threads(reference_doctype=ref_dt, reference_name=ref_dn) or {}
				except frappe.PermissionError:
					restricted_channels.add("email")
					continue
				except Exception:
					frappe.log_error(frappe.get_traceback(), "B03 Customer Timeline Email Projection")
					complete = False
					continue
				for thread in res.get("items") or []:
					add_item(
						{
							"id": f"email:Communication:{thread['name']}",
							"channel": "email",
							"source_doctype": "Communication",
							"source_name": thread["name"],
							"scope_doctype": ref_dt,
							"scope_name": ref_dn,
							"scope_label": ref_lbl,
							"title": thread.get("subject") or _("(No subject)"),
							"subtitle": thread.get("sender_full_name") or thread.get("sender") or "",
							"status": thread.get("identity_status") or "",
							"timestamp": thread.get("communication_date"),
							"actor": thread.get("sender") or "",
							"meta": {
								"thread": thread["name"],
								"mailbox": thread.get("mailbox"),
								"can_reply": bool(thread.get("can_reply")),
							},
						}
					)

	items.sort(key=lambda row: _sort_timestamp(row.get("timestamp")), reverse=True)

	counts: dict[str, int] = {}
	for row in items:
		ch = row["channel"]
		counts[ch] = counts.get(ch, 0) + 1

	return {
		"items": items[:max_items],
		"total_count": len(items),
		"counts": counts,
		"complete": complete and not restricted_channels,
		"restricted_channels": sorted(restricted_channels),
	}
