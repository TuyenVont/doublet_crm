"""Idempotent backfill patch for Multi-Currency & Exchange Rate."""

from __future__ import annotations

import frappe
from frappe.utils import nowdate

from doublet_crm.currency import (
	DEFAULT_BASE_CURRENCY,
	DEFAULT_USD_TO_VND_RATE,
	clear_currency_cache,
	convert_amount,
	ensure_default_currencies,
	get_base_currency,
)


def _seed_pricing_settings():
	settings = frappe.get_doc("DoubleT Pricing Settings")
	changed = False
	if not (settings.get("base_currency") or "").strip():
		settings.base_currency = DEFAULT_BASE_CURRENCY
		changed = True
	if not settings.get("exchange_rates"):
		settings.append(
			"exchange_rates",
			{
				"from_currency": "USD",
				"to_currency": "VND",
				"exchange_rate": float(DEFAULT_USD_TO_VND_RATE),
				"effective_date": "2020-01-01",
				"notes": "Default USD to VND exchange rate",
			},
		)
		changed = True
	if changed:
		settings.save(ignore_permissions=True)
	clear_currency_cache()


def _backfill_simple_currency(doctype: str, default_currency: str):
	rows = frappe.get_all(doctype, fields=["name", "currency"], limit_page_length=0)
	for row in rows:
		if not (row.get("currency") or "").strip():
			frappe.db.set_value(doctype, row.name, "currency", default_currency, update_modified=False)


def _backfill_converted_docs(doctype: str, amount_fields: list[tuple[str, str]], default_currency: str, base_currency: str):
	fields = ["name", "currency", "exchange_rate", *[src for src, _ in amount_fields], *[dst for _, dst in amount_fields]]
	rows = frappe.get_all(doctype, fields=fields, limit_page_length=0)
	for row in rows:
		curr = (row.get("currency") or "").strip() or default_currency
		existing_rate = row.get("exchange_rate")
		rate_to_use = existing_rate if existing_rate and float(existing_rate) > 0 and curr != base_currency else None
		updates = {}
		if not (row.get("currency") or "").strip():
			updates["currency"] = curr
		eff_rate = None
		for src_field, dst_field in amount_fields:
			needs_dst = row.get(dst_field) is None or (float(row.get(src_field) or 0) != 0 and float(row.get(dst_field) or 0) == 0)
			if needs_dst or not existing_rate or float(existing_rate) <= 0:
				converted, eff_rate = convert_amount(row.get(src_field) or 0, curr, base_currency, rate=rate_to_use)
				if needs_dst:
					updates[dst_field] = float(converted)
		if eff_rate is not None and (not existing_rate or float(existing_rate) <= 0 or (curr == base_currency and float(existing_rate) != 1.0)):
			updates["exchange_rate"] = float(eff_rate)
		if updates:
			frappe.db.set_value(doctype, row.name, updates, update_modified=False)


def execute():
	ensure_default_currencies()
	_seed_pricing_settings()
	base_currency = get_base_currency()

	_backfill_simple_currency("DoubleT Product", base_currency)
	_backfill_simple_currency("DoubleT Price List", base_currency)
	_backfill_converted_docs("DoubleT Campaign", [("budget", "base_budget")], base_currency, base_currency)
	_backfill_converted_docs("DoubleT Deal", [("amount", "base_amount")], base_currency, base_currency)
	_backfill_converted_docs(
		"DoubleT Quotation",
		[("subtotal", "base_subtotal"), ("total_discount", "base_total_discount"), ("grand_total", "base_grand_total")],
		base_currency,
		base_currency,
	)
	_backfill_converted_docs(
		"DoubleT Order",
		[("subtotal", "base_subtotal"), ("total_discount", "base_total_discount"), ("total", "base_total")],
		"USD",
		base_currency,
	)

	from doublet_crm.dashboard import sync_dashboard

	sync_dashboard()
