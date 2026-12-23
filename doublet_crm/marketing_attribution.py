"""Marketing attribution, UTM normalization/validation, and customer journey lifecycle helpers."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cstr, flt, get_datetime, getdate

BOOKED_ORDER_STATUSES = ("Confirmed", "Completed")
ATTRIBUTION_FIELDS = ("source", "campaign", "utm_source", "utm_medium")
VALID_CUSTOMER_SEGMENTS = ("Retail", "Wholesale")
VALID_JOURNEY_STAGES = ("Acquisition", "Retention", "Development")

UTM_SOURCE_SUGGESTIONS = (
	"facebook",
	"google",
	"tiktok",
	"zalo",
	"woocommerce",
	"website",
	"email",
	"ai_chat",
	"referral",
	"direct",
	"offline",
	"event",
	"partner",
)

UTM_MEDIUM_SUGGESTIONS = (
	"cpc",
	"social",
	"organic",
	"ecommerce",
	"chat",
	"email",
	"referral",
	"direct",
	"offline",
	"banner",
	"affiliate",
)

# Ordered from most specific to most general so e.g. "facebook ads" matches before "facebook".
SOURCE_UTM_RULES = (
	(("facebook ads", "fb ads"), ("facebook", "cpc")),
	(("facebook", "fb"), ("facebook", "social")),
	(("google ads", "adwords"), ("google", "cpc")),
	(("google",), ("google", "organic")),
	(("tiktok ads",), ("tiktok", "cpc")),
	(("tiktok",), ("tiktok", "social")),
	(("zalo oa", "zalo"), ("zalo", "chat")),
	(("woocommerce", "woo"), ("woocommerce", "ecommerce")),
	(("email",), ("email", "email")),
	(("ai chat", "n8n", "chatbot"), ("ai_chat", "chat")),
	(("website", "web"), ("website", "organic")),
	(("referral", "giới thiệu", "gioi thieu"), ("referral", "referral")),
)

UI_SAVE_CMDS = {
	"frappe.client.insert",
	"frappe.client.save",
	"frappe.client.set_value",
	"frappe.desk.form.save.savedocs",
}

REST_UTM_PREFIXES = (
	"/api/resource/DoubleT Lead",
	"/api/resource/DoubleT%20Lead",
	"/api/resource/DoubleT Deal",
	"/api/resource/DoubleT%20Deal",
)


def normalize_utm_value(value) -> str:
	"""Trim and lowercase a UTM string value."""
	return cstr(value).strip().lower()


def normalize_customer_segment(value) -> str:
	"""Normalize Retail/Wholesale customer segment; defaults to Retail."""
	cleaned = cstr(value).strip().title()
	if cleaned in VALID_CUSTOMER_SEGMENTS:
		return cleaned
	return "Retail"


def infer_utm_defaults(source=None, order_source=None) -> tuple[str, str]:
	"""Infer standardized lowercase (utm_source, utm_medium) from Lead/Deal Source."""
	source_text = cstr(source).strip().lower()
	if not source_text and cstr(order_source).strip().lower() == "woocommerce":
		return ("woocommerce", "ecommerce")
	for keywords, defaults in SOURCE_UTM_RULES:
		if any(kw in source_text for kw in keywords):
			return defaults
	return ("direct", "direct")


def get_source_defaults_map() -> dict[str, dict[str, str]]:
	"""Return a flat mapping of keyword -> default utm_source/utm_medium for UI hints."""
	return {
		keywords[0]: {"utm_source": pair[0], "utm_medium": pair[1]}
		for keywords, pair in SOURCE_UTM_RULES
	}


def is_ui_request(doc=None) -> bool:
	"""Detect UI/REST write requests for Lead/Deal that must supply explicit UTM values.

	Webhook, inbound channel, n8n, import, migrate, and test flows return False so they
	safely fall back to channel-mapped UTM values without breaking existing integrations.
	"""
	if doc is not None:
		if doc.flags.get("require_explicit_utm"):
			return True
		if doc.flags.get("allow_utm_fallback"):
			return False

	flags = getattr(frappe, "flags", None)
	if flags and (flags.get("in_test") or flags.get("in_migrate") or flags.get("in_import")):
		return False

	local = getattr(frappe, "local", None)
	req = getattr(local, "request", None) if local is not None else None
	if not req:
		return False

	form_dict = getattr(local, "form_dict", None) or {}
	cmd = cstr(form_dict.get("cmd")).strip()
	if cmd in UI_SAVE_CMDS:
		return True

	# Also enforce on Frappe REST resource API writes for Lead/Deal
	path = cstr(getattr(req, "path", "") or (getattr(req, "environ", None) or {}).get("PATH_INFO") or "")
	method = cstr(getattr(req, "method", "")).upper()
	if method in {"POST", "PUT", "PATCH"}:
		for prefix in REST_UTM_PREFIXES:
			if path == prefix or path.startswith(f"{prefix}/"):
				return True

	return False


def apply_and_validate_utm(doc, *, previous=None) -> None:
	"""Normalize UTM values, require explicit utm_source/utm_medium from UI/REST, else fallback."""
	for fieldname in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"):
		raw = doc.get(fieldname)
		norm = normalize_utm_value(raw)
		doc.set(fieldname, norm or None)

	utm_source = doc.get("utm_source")
	utm_medium = doc.get("utm_medium")
	if utm_source and utm_medium:
		return

	enforce_ui = is_ui_request(doc)
	is_new = previous is None
	utm_touched = bool(
		previous
		and (
			normalize_utm_value(previous.get("utm_source")) != (utm_source or "")
			or normalize_utm_value(previous.get("utm_medium")) != (utm_medium or "")
		)
	)

	if enforce_ui and (is_new or utm_touched):
		frappe.throw(
			_("UTM Source and UTM Medium are required."),
			frappe.ValidationError,
		)

	default_source, default_medium = infer_utm_defaults(doc.get("source"))
	if not utm_source:
		doc.utm_source = default_source
	if not utm_medium:
		doc.utm_medium = default_medium


def resolve_customer_segment(customer_type, contact=None, company=None) -> str:
	"""Resolve Retail/Wholesale segment from Company (COMPANY) or Contact (PERSONAL)."""
	seg = None
	if customer_type == "COMPANY" and company:
		seg = frappe.db.get_value("DoubleT Company", company, "customer_segment")
	elif contact:
		seg = frappe.db.get_value("DoubleT Contact", contact, "customer_segment")
	return normalize_customer_segment(seg)


def _read_attribution_row(doctype, name):
	if not name:
		return None
	if not frappe.db.exists(doctype, name):
		return None
	fields = ["source"]
	meta = frappe.get_meta(doctype)
	for f in ("campaign", "utm_source", "utm_medium"):
		if meta.has_field(f):
			fields.append(f)
	return frappe.db.get_value(doctype, name, fields, as_dict=True)


def compute_order_attribution(*, deal=None, quotation=None, contact=None, order_source=None) -> dict[str, str | None]:
	"""Build immutable 4-field attribution snapshot for a new DoubleT Order."""
	source = None
	campaign = None
	utm_source = None
	utm_medium = None

	deal_name = cstr(deal).strip() or None
	if not deal_name and quotation:
		deal_name = frappe.db.get_value("DoubleT Quotation", quotation, "deal")

	if deal_name:
		row = _read_attribution_row("DoubleT Deal", deal_name)
		if row:
			source = cstr(row.get("source")).strip() or None
			campaign = cstr(row.get("campaign")).strip() or None
			utm_source = normalize_utm_value(row.get("utm_source")) or None
			utm_medium = normalize_utm_value(row.get("utm_medium")) or None

	if not source and cstr(order_source).strip().lower() == "woocommerce":
		if frappe.db.exists("DoubleT Lead Source", "WooCommerce"):
			source = "WooCommerce"
		utm_source = utm_source or "woocommerce"
		utm_medium = utm_medium or "ecommerce"

	if not source and contact:
		row = _read_attribution_row("DoubleT Contact", contact)
		if row:
			source = cstr(row.get("source")).strip() or None

	default_utm_source, default_utm_medium = infer_utm_defaults(source, order_source=order_source)
	return {
		"source": source,
		"campaign": campaign,
		"utm_source": utm_source or default_utm_source,
		"utm_medium": utm_medium or default_utm_medium,
	}


def _product_categories(product_names) -> set[str]:
	names = sorted({cstr(p).strip() for p in (product_names or []) if cstr(p).strip()})
	if not names:
		return set()
	categories = set()
	for row in frappe.db.get_all(
		"DoubleT Product",
		filters={"name": ["in", names]},
		fields=["category"],
	):
		cat = cstr(row.get("category")).strip()
		if cat:
			categories.add(cat)
	if frappe.db.table_exists("DoubleT Product Category Assignment"):
		for row in frappe.db.get_all(
			"DoubleT Product Category Assignment",
			filters={"parent": ["in", names], "parenttype": "DoubleT Product"},
			fields=["category"],
		):
			cat = cstr(row.get("category")).strip()
			if cat:
				categories.add(cat)
	return categories


def _order_item_products(order_names) -> dict[str, set[str]]:
	names = sorted({cstr(n).strip() for n in (order_names or []) if cstr(n).strip()})
	if not names:
		return {}
	result: dict[str, set[str]] = {n: set() for n in names}
	rows = frappe.db.get_all(
		"DoubleT Order Item",
		filters={"parent": ["in", names], "parenttype": "DoubleT Order"},
		fields=["parent", "product"],
	)
	for row in rows:
		prod = cstr(row.get("product")).strip()
		if prod:
			result.setdefault(row.parent, set()).add(prod)
	return result


def compute_order_journey_stage(order) -> str | None:
	"""Classify a Confirmed/Completed Order into Acquisition, Retention, or Development."""
	status = cstr(order.get("status")).strip()
	if status not in BOOKED_ORDER_STATUSES:
		return None

	customer_type = cstr(order.get("customer_type")).strip()
	if customer_type == "COMPANY" and order.get("company"):
		customer_filters = {"customer_type": "COMPANY", "company": order.get("company")}
	elif order.get("contact"):
		customer_filters = {"customer_type": "PERSONAL", "contact": order.get("contact")}
	else:
		return "Acquisition"

	order_date = getdate(order.get("order_date")) if order.get("order_date") else None
	order_creation = get_datetime(order.get("creation")) if order.get("creation") else None

	candidates = frappe.db.get_all(
		"DoubleT Order",
		filters={
			**customer_filters,
			"status": ["in", list(BOOKED_ORDER_STATUSES)],
			"name": ["!=", order.get("name") or ""],
		},
		fields=[
			"name",
			"order_date",
			"creation",
			"base_total",
			"total",
			"customer_segment_snapshot",
		],
		order_by="order_date asc, creation asc, name asc",
	)

	prior_orders = []
	for row in candidates:
		row_date = getdate(row.get("order_date")) if row.get("order_date") else None
		row_creation = get_datetime(row.get("creation")) if row.get("creation") else None
		if order_date is None or row_date is None:
			prior_orders.append(row)
			continue
		if row_date < order_date:
			prior_orders.append(row)
		elif row_date == order_date:
			if order_creation is None or row_creation is None:
				if cstr(row.get("name")) < cstr(order.get("name")):
					prior_orders.append(row)
			elif row_creation < order_creation:
				prior_orders.append(row)
			elif row_creation == order_creation and cstr(row.get("name")) < cstr(order.get("name")):
				prior_orders.append(row)

	if not prior_orders:
		return "Acquisition"

	# (D1) Value increase >= +20% vs average of prior booked orders
	prior_totals = [
		flt(r.get("base_total") if r.get("base_total") is not None else r.get("total"))
		for r in prior_orders
	]
	avg_prior = sum(prior_totals) / len(prior_totals) if prior_totals else 0.0
	current_total = flt(
		order.get("base_total") if order.get("base_total") is not None else order.get("total")
	)
	if avg_prior > 0 and current_total >= avg_prior * 1.2:
		return "Development"

	# (D2) At least one new Product Category not bought in prior orders
	current_products = [
		row.get("product")
		for row in (order.get("items") or [])
		if cstr(row.get("product")).strip()
	]
	if not current_products and order.get("name"):
		current_products = list(_order_item_products([order.get("name")]).get(order.get("name"), set()))
	current_categories = _product_categories(current_products)
	if current_categories:
		prior_products_map = _order_item_products([r.get("name") for r in prior_orders])
		prior_all_products = set()
		for prods in prior_products_map.values():
			prior_all_products.update(prods)
		prior_categories = _product_categories(prior_all_products)
		if current_categories - prior_categories:
			return "Development"

	# (D3) Segment upgrade Retail -> Wholesale
	current_segment = normalize_customer_segment(
		order.get("customer_segment_snapshot")
		or resolve_customer_segment(customer_type, contact=order.get("contact"), company=order.get("company"))
	)
	last_prior_segment = normalize_customer_segment(prior_orders[-1].get("customer_segment_snapshot"))
	if current_segment == "Wholesale" and last_prior_segment == "Retail":
		return "Development"

	return "Retention"


def sync_customer_lifecycle_stage(order) -> str | None:
	"""Recompute journey_stage on order and sync latest lifecycle_stage to Company/Contact."""
	stage = compute_order_journey_stage(order)
	if order.get("name") and cstr(order.get("journey_stage") or "") != cstr(stage or ""):
		frappe.db.set_value("DoubleT Order", order.name, "journey_stage", stage, update_modified=False)
		order.journey_stage = stage

	customer_type = cstr(order.get("customer_type")).strip()
	if customer_type == "COMPANY" and order.get("company"):
		target_dt, target_name = "DoubleT Company", order.get("company")
		filters = {"customer_type": "COMPANY", "company": target_name}
	elif order.get("contact"):
		target_dt, target_name = "DoubleT Contact", order.get("contact")
		filters = {"customer_type": "PERSONAL", "contact": target_name}
	else:
		return stage

	latest = frappe.db.get_all(
		"DoubleT Order",
		filters={**filters, "status": ["in", list(BOOKED_ORDER_STATUSES)]},
		fields=["name", "journey_stage"],
		order_by="order_date desc, creation desc, name desc",
		limit_page_length=1,
	)
	latest_stage = latest[0].get("journey_stage") if latest else None
	if frappe.db.exists(target_dt, target_name):
		frappe.db.set_value(target_dt, target_name, "lifecycle_stage", latest_stage, update_modified=False)
	return stage


def backfill_all_marketing_attribution() -> dict[str, int]:
	"""Idempotent migration helper for GVHD-2312."""
	counts = {
		"contacts_segment": 0,
		"companies_segment": 0,
		"leads_utm": 0,
		"deals_utm": 0,
		"orders_attribution": 0,
		"orders_journey": 0,
		"lifecycle_synced": 0,
	}

	# 1. Backfill customer_segment = Retail where empty
	for doctype, key in (("DoubleT Contact", "contacts_segment"), ("DoubleT Company", "companies_segment")):
		if not frappe.db.table_exists(doctype):
			continue
		rows = frappe.db.sql(
			f"SELECT name FROM `tab{doctype}` WHERE IFNULL(customer_segment, '') = ''",
			as_dict=True,
		)
		for row in rows:
			frappe.db.set_value(doctype, row.name, "customer_segment", "Retail", update_modified=False)
			counts[key] += 1

	# 2. Normalize & backfill utm_source / utm_medium on Lead & Deal
	for doctype, key in (("DoubleT Lead", "leads_utm"), ("DoubleT Deal", "deals_utm")):
		if not frappe.db.table_exists(doctype):
			continue
		rows = frappe.db.get_all(
			doctype,
			fields=["name", "source", "utm_source", "utm_medium"],
			page_length=0,
		)
		for row in rows:
			curr_src = cstr(row.get("utm_source"))
			curr_med = cstr(row.get("utm_medium"))
			norm_src = normalize_utm_value(curr_src)
			norm_med = normalize_utm_value(curr_med)
			def_src, def_med = infer_utm_defaults(row.get("source"))
			new_src = norm_src or def_src
			new_med = norm_med or def_med
			updates = {}
			if curr_src != new_src:
				updates["utm_source"] = new_src
			if curr_med != new_med:
				updates["utm_medium"] = new_med
			if updates:
				frappe.db.set_value(doctype, row.name, updates, update_modified=False)
				counts[key] += 1

	# 3. Backfill attribution + customer_segment_snapshot on existing DoubleT Orders
	if frappe.db.table_exists("DoubleT Order"):
		orders = frappe.db.get_all(
			"DoubleT Order",
			fields=[
				"name",
				"order_date",
				"creation",
				"status",
				"customer_type",
				"contact",
				"company",
				"deal",
				"quotation",
				"order_source",
				"source",
				"campaign",
				"utm_source",
				"utm_medium",
				"customer_segment_snapshot",
				"journey_stage",
				"base_total",
				"total",
			],
			order_by="order_date asc, creation asc, name asc",
			page_length=0,
		)
		for order in orders:
			updates = {}
			if not (
				cstr(order.get("utm_source")).strip()
				and cstr(order.get("utm_medium")).strip()
			):
				attr = compute_order_attribution(
					deal=order.get("deal"),
					quotation=order.get("quotation"),
					contact=order.get("contact"),
					order_source=order.get("order_source"),
				)
				for field, val in attr.items():
					if not cstr(order.get(field)).strip() and val:
						updates[field] = val
						order[field] = val
			else:
				norm_s = normalize_utm_value(order.get("utm_source"))
				norm_m = normalize_utm_value(order.get("utm_medium"))
				if order.get("utm_source") != norm_s:
					updates["utm_source"] = norm_s
				if order.get("utm_medium") != norm_m:
					updates["utm_medium"] = norm_m

			if not cstr(order.get("customer_segment_snapshot")).strip():
				seg = resolve_customer_segment(
					order.get("customer_type"),
					contact=order.get("contact"),
					company=order.get("company"),
				)
				updates["customer_segment_snapshot"] = seg
				order["customer_segment_snapshot"] = seg

			if updates:
				frappe.db.set_value("DoubleT Order", order.name, updates, update_modified=False)
				counts["orders_attribution"] += 1

		# 4. Recompute journey_stage chronologically for booked orders and clear non-booked
		latest_by_company: dict[str, str] = {}
		latest_by_contact: dict[str, str] = {}
		for order in orders:
			if cstr(order.get("status")) in BOOKED_ORDER_STATUSES:
				stage = compute_order_journey_stage(order)
				if cstr(order.get("journey_stage") or "") != cstr(stage or ""):
					frappe.db.set_value("DoubleT Order", order.name, "journey_stage", stage, update_modified=False)
					counts["orders_journey"] += 1
				if order.get("customer_type") == "COMPANY" and order.get("company") and stage:
					latest_by_company[order.company] = stage
				elif order.get("contact") and stage:
					latest_by_contact[order.contact] = stage
			elif order.get("journey_stage"):
				frappe.db.set_value("DoubleT Order", order.name, "journey_stage", None, update_modified=False)
				counts["orders_journey"] += 1

		for comp, stage in latest_by_company.items():
			if frappe.db.exists("DoubleT Company", comp):
				curr = frappe.db.get_value("DoubleT Company", comp, "lifecycle_stage")
				if curr != stage:
					frappe.db.set_value("DoubleT Company", comp, "lifecycle_stage", stage, update_modified=False)
					counts["lifecycle_synced"] += 1

		for cont, stage in latest_by_contact.items():
			if frappe.db.exists("DoubleT Contact", cont):
				curr = frappe.db.get_value("DoubleT Contact", cont, "lifecycle_stage")
				if curr != stage:
					frappe.db.set_value("DoubleT Contact", cont, "lifecycle_stage", stage, update_modified=False)
					counts["lifecycle_synced"] += 1

	return counts
