import frappe
from frappe import _
from frappe.utils import cstr, flt

from doublet_crm.currency import get_base_currency, get_currency_precision


CAMPAIGN = "DoubleT Campaign"
LEAD = "DoubleT Lead"
DEAL = "DoubleT Deal"
DEAL_STAGE = "DoubleT Deal Stage"


def _serialize_campaign(doc, stats=None, base_currency=None):
	stats = stats or {}
	base_curr = base_currency or get_base_currency()
	return {
		"name": doc.get("name"),
		"campaign_name": doc.get("campaign_name"),
		"campaign_code": doc.get("campaign_code"),
		"status": doc.get("status"),
		"start_date": cstr(doc.get("start_date") or ""),
		"end_date": cstr(doc.get("end_date") or ""),
		"currency": doc.get("currency") or base_curr,
		"budget": flt(doc.get("budget")),
		"exchange_rate": flt(doc.get("exchange_rate") or 1),
		"base_budget": flt(doc.get("base_budget") if doc.get("base_budget") is not None else doc.get("budget")),
		"base_currency": base_curr,
		"description": doc.get("description") or "",
		"modified": cstr(doc.get("modified") or ""),
		"lead_count": stats.get("lead_count", 0),
		"deal_count": stats.get("deal_count", 0),
		"won_deal_count": stats.get("won_deal_count", 0),
		"total_deal_value": flt(stats.get("total_deal_value", 0)),
		"won_deal_value": flt(stats.get("won_deal_value", 0)),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_campaign_stats(search=None, status=None):
	"""Return permission-scoped Campaign list with Lead/Deal attribution metrics."""
	frappe.has_permission(CAMPAIGN, "read", throw=True)

	filters = {}
	status_val = cstr(status).strip()
	if status_val:
		filters["status"] = status_val

	or_filters = None
	search_val = cstr(search).strip()
	if search_val:
		like_term = f"%{search_val}%"
		or_filters = [
			["campaign_name", "like", like_term],
			["campaign_code", "like", like_term],
		]

	campaigns = frappe.get_list(
		CAMPAIGN,
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"campaign_name",
			"campaign_code",
			"status",
			"start_date",
			"end_date",
			"currency",
			"budget",
			"exchange_rate",
			"base_budget",
			"description",
			"modified",
		],
		order_by="modified desc, name desc",
		page_length=0,
	)

	campaign_names = [row["name"] for row in campaigns]
	stats_by_campaign = {
		name: {
			"lead_count": 0,
			"deal_count": 0,
			"won_deal_count": 0,
			"total_deal_value": 0.0,
			"won_deal_value": 0.0,
		}
		for name in campaign_names
	}

	if campaign_names:
		if frappe.has_permission(LEAD, "read"):
			leads = frappe.get_list(
				LEAD,
				filters={"campaign": ["in", campaign_names]},
				fields=["name", "campaign"],
				page_length=0,
			)
			for lead in leads:
				cid = lead.get("campaign")
				if cid in stats_by_campaign:
					stats_by_campaign[cid]["lead_count"] += 1

		if frappe.has_permission(DEAL, "read"):
			won_stages = set(
				frappe.db.get_all(
					DEAL_STAGE,
					filters={"stage_type": "WON"},
					pluck="name",
				)
			)
			deals = frappe.get_list(
				DEAL,
				filters={"campaign": ["in", campaign_names]},
				fields=["name", "campaign", "amount", "base_amount", "stage"],
				page_length=0,
			)
			for deal in deals:
				cid = deal.get("campaign")
				if cid not in stats_by_campaign:
					continue
				amount = flt(deal.get("base_amount") if deal.get("base_amount") is not None else deal.get("amount"))
				bucket = stats_by_campaign[cid]
				bucket["deal_count"] += 1
				bucket["total_deal_value"] += amount
				if deal.get("stage") in won_stages:
					bucket["won_deal_count"] += 1
					bucket["won_deal_value"] += amount

	base_curr = get_base_currency()
	precision = get_currency_precision(base_curr)
	rows = [_serialize_campaign(row, stats_by_campaign.get(row["name"]), base_currency=base_curr) for row in campaigns]
	summary = {
		"total_campaigns": len(rows),
		"active_campaigns": sum(1 for r in rows if r["status"] == "Active"),
		"total_leads": sum(r["lead_count"] for r in rows),
		"total_deals": sum(r["deal_count"] for r in rows),
		"won_deals": sum(r["won_deal_count"] for r in rows),
		"total_deal_value": flt(sum(r["total_deal_value"] for r in rows), precision),
		"won_deal_value": flt(sum(r["won_deal_value"] for r in rows), precision),
		"currency": base_curr,
	}

	return {
		"campaigns": rows,
		"summary": summary,
		"currency": base_curr,
		"permissions": {
			"create": bool(frappe.has_permission(CAMPAIGN, "create")),
			"write": bool(frappe.has_permission(CAMPAIGN, "write")),
			"delete": bool(frappe.has_permission(CAMPAIGN, "delete")),
		},
	}


@frappe.whitelist(methods=["POST"])
def save_campaign(
	name=None,
	campaign_name=None,
	campaign_code=None,
	status=None,
	start_date=None,
	end_date=None,
	currency=None,
	budget=0,
	description=None,
):
	"""Create or update a DoubleT Campaign with explicit backend permission checks."""
	name = cstr(name).strip()
	if name:
		doc = frappe.get_doc(CAMPAIGN, name)
		doc.check_permission("write")
	else:
		frappe.has_permission(CAMPAIGN, "create", throw=True)
		doc = frappe.new_doc(CAMPAIGN)

	doc.campaign_name = cstr(campaign_name).strip()
	doc.campaign_code = cstr(campaign_code).strip()
	doc.status = cstr(status).strip() or "Draft"
	doc.start_date = cstr(start_date).strip() or None
	doc.end_date = cstr(end_date).strip() or None
	if currency is not None and cstr(currency).strip():
		doc.currency = cstr(currency).strip().upper()
	elif not doc.get("currency"):
		doc.currency = get_base_currency()
	doc.budget = 0 if budget is None or budget == "" else flt(budget)
	doc.description = cstr(description).strip() if description is not None else ""

	if name:
		doc.save()
	else:
		doc.insert()

	return _serialize_campaign(doc)


@frappe.whitelist(methods=["POST"])
def delete_campaign(name):
	"""Delete a DoubleT Campaign after verifying delete permission."""
	name = cstr(name).strip()
	if not name:
		frappe.throw(_("Campaign ID is required."), frappe.ValidationError)

	doc = frappe.get_doc(CAMPAIGN, name)
	doc.check_permission("delete")
	doc.delete()
	return {"deleted": name}
