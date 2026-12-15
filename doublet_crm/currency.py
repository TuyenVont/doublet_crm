"""Multi-currency helpers, exchange rate lookup (2-way), and settings APIs."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json

import frappe
from frappe import _
from frappe.utils import cint, cstr, getdate, nowdate


PRICING_SETTINGS_DOCTYPE = "DoubleT Pricing Settings"
EXCHANGE_RATE_DOCTYPE = "DoubleT Currency Exchange Rate"
DEFAULT_BASE_CURRENCY = "VND"
DEFAULT_USD_TO_VND_RATE = Decimal("25000")
ZERO_DECIMAL_CURRENCIES = frozenset(
	{"VND", "JPY", "KRW", "IDR", "CLP", "ISK", "PYG", "UGX", "VUV", "XAF", "XOF", "XPF"}
)
DEFAULT_SYMBOLS = {
	"VND": "₫",
	"USD": "$",
	"EUR": "€",
	"GBP": "£",
	"JPY": "¥",
	"SGD": "S$",
	"AUD": "A$",
}
CRM_READ_ROLES = {"System Manager", "Sales Manager", "Sales User"}
EXCHANGE_RATE_WRITE_ROLES = {"System Manager", "Sales Manager"}


def clear_currency_cache() -> None:
	cache = frappe.cache()
	cache.delete_value("doublet_crm:base_currency")
	cache.delete_value("doublet_crm:exchange_rates")


def _decimal(value, label="Amount") -> Decimal:
	try:
		dec = Decimal(str(value))
		if not dec.is_finite():
			raise InvalidOperation
		return dec
	except (InvalidOperation, TypeError, ValueError):
		frappe.throw(_("{0} must be a finite number.").format(label), frappe.ValidationError)


def normalize_currency_code(currency: str | None) -> str:
	return cstr(currency).strip().upper()


def validate_currency_code(currency: str | None, *, require_enabled: bool = True) -> str:
	code = normalize_currency_code(currency)
	if not code:
		frappe.throw(_("Currency is required."), frappe.ValidationError)
	if not frappe.db.exists("Currency", code):
		frappe.throw(_("Currency {0} does not exist.").format(code), frappe.ValidationError)
	if require_enabled and not cint(frappe.db.get_value("Currency", code, "enabled")):
		frappe.throw(_("Currency {0} is disabled.").format(code), frappe.ValidationError)
	return code


def ensure_default_currencies() -> None:
	"""Ensure VND and USD Currency records exist and are enabled."""
	defaults = {
		"VND": {"currency_name": "VND", "symbol": "₫", "fraction": "Dong", "fraction_units": 1, "smallest_currency_fraction_value": 1, "number_format": "#.###", "enabled": 1},
		"USD": {"currency_name": "USD", "symbol": "$", "fraction": "Cent", "fraction_units": 100, "smallest_currency_fraction_value": 0.01, "number_format": "#,###.##", "enabled": 1},
	}
	for code, spec in defaults.items():
		if not frappe.db.exists("Currency", code):
			doc = frappe.get_doc({"doctype": "Currency", "name": code, **spec})
			doc.insert(ignore_permissions=True)
			continue
		current = frappe.db.get_value("Currency", code, ["enabled", "symbol"], as_dict=True)
		updates = {}
		if not cint(current.get("enabled")):
			updates["enabled"] = 1
		if not cstr(current.get("symbol")).strip():
			updates["symbol"] = spec["symbol"]
		if updates:
			frappe.db.set_value("Currency", code, updates, update_modified=False)


def get_base_currency() -> str:
	cached = frappe.cache().get_value("doublet_crm:base_currency")
	if cached:
		return cached
	base = None
	if frappe.db.exists("DocType", PRICING_SETTINGS_DOCTYPE):
		base = normalize_currency_code(
			frappe.db.get_single_value(PRICING_SETTINGS_DOCTYPE, "base_currency")
		)
	if not base or not frappe.db.exists("Currency", base):
		base = DEFAULT_BASE_CURRENCY
	frappe.cache().set_value("doublet_crm:base_currency", base)
	return base


def get_currency_precision(currency: str | None = None) -> int:
	code = normalize_currency_code(currency) or get_base_currency()
	if code in ZERO_DECIMAL_CURRENCIES:
		return 0
	if frappe.db.exists("Currency", code):
		smallest = frappe.db.get_value("Currency", code, "smallest_currency_fraction_value")
		if smallest is not None and Decimal(str(smallest)) >= Decimal("1"):
			return 0
	return 2


def get_currency_symbol(currency: str | None = None) -> str:
	code = normalize_currency_code(currency) or get_base_currency()
	symbol = frappe.db.get_value("Currency", code, "symbol") if frappe.db.exists("Currency", code) else None
	return cstr(symbol).strip() or DEFAULT_SYMBOLS.get(code, code)


def round_money(value, currency: str | None = None) -> Decimal:
	precision = get_currency_precision(currency)
	quantum = Decimal("1") if precision == 0 else Decimal("0.01")
	return _decimal(value or 0).quantize(quantum, rounding=ROUND_HALF_UP)


def round_rate(rate) -> Decimal:
	return _decimal(rate, _("Exchange Rate")).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _load_rate_rows() -> list[dict]:
	if not frappe.db.exists("DocType", EXCHANGE_RATE_DOCTYPE):
		return []
	return frappe.get_all(
		EXCHANGE_RATE_DOCTYPE,
		filters={"parent": PRICING_SETTINGS_DOCTYPE, "parenttype": PRICING_SETTINGS_DOCTYPE},
		fields=["name", "from_currency", "to_currency", "exchange_rate", "effective_date", "notes", "idx"],
		order_by="effective_date desc, idx desc",
		limit_page_length=0,
	)


def _find_effective_rate(from_currency: str, to_currency: str, as_of_date=None) -> tuple[Decimal, bool] | tuple[None, bool]:
	target_date = getdate(as_of_date) if as_of_date else getdate(nowdate())
	rows = _load_rate_rows()
	for is_inverse, f_code, t_code in ((False, from_currency, to_currency), (True, to_currency, from_currency)):
		matching = [
			row for row in rows
			if normalize_currency_code(row.get("from_currency")) == f_code
			and normalize_currency_code(row.get("to_currency")) == t_code
		]
		if not matching:
			continue
		on_or_before = [row for row in matching if getdate(row.get("effective_date") or target_date) <= target_date]
		chosen = on_or_before[0] if on_or_before else matching[-1]
		return _decimal(chosen.get("exchange_rate"), _("Exchange Rate")), is_inverse
	return None, False


def get_exchange_rate(from_currency: str, to_currency: str, as_of_date=None, *, exact: bool = False) -> Decimal:
	from_code = normalize_currency_code(from_currency)
	to_code = normalize_currency_code(to_currency)
	if not from_code or not to_code:
		frappe.throw(_("Both source and target currencies are required."), frappe.ValidationError)
	if from_code == to_code:
		return Decimal("1")

	raw_rate, is_inverse = _find_effective_rate(from_code, to_code, as_of_date=as_of_date)
	if raw_rate is None or raw_rate <= 0:
		frappe.throw(
			_("Exchange rate from {0} to {1} is not configured. Configure it in Pricing Settings.").format(
				from_code, to_code
			),
			frappe.ValidationError,
		)

	resolved = (Decimal("1") / raw_rate) if is_inverse else raw_rate
	return resolved if exact else round_rate(resolved)


def convert_amount(amount, from_currency: str, to_currency: str, rate=None, as_of_date=None) -> tuple[Decimal, Decimal]:
	from_code = normalize_currency_code(from_currency)
	to_code = normalize_currency_code(to_currency)
	amt = _decimal(amount or 0)
	if from_code == to_code:
		return round_money(amt, to_code), Decimal("1")

	if rate is not None and rate != "":
		eff_rate = _decimal(rate, _("Exchange Rate"))
		if eff_rate <= 0:
			frappe.throw(_("Exchange Rate must be greater than zero."), frappe.ValidationError)
		return round_money(amt * eff_rate, to_code), round_rate(eff_rate)

	raw_rate, is_inverse = _find_effective_rate(from_code, to_code, as_of_date=as_of_date)
	if raw_rate is None or raw_rate <= 0:
		frappe.throw(
			_("Exchange rate from {0} to {1} is not configured. Configure it in Pricing Settings.").format(
				from_code, to_code
			),
			frappe.ValidationError,
		)
	converted = (amt / raw_rate) if is_inverse else (amt * raw_rate)
	stored_rate = round_rate((Decimal("1") / raw_rate) if is_inverse else raw_rate)
	return round_money(converted, to_code), stored_rate


def format_money(value, currency: str | None = None) -> str:
	if value is None or value == "":
		return "—"
	code = normalize_currency_code(currency) or get_base_currency()
	precision = get_currency_precision(code)
	rounded = round_money(value, code)
	if code == "VND":
		formatted = f"{int(rounded):,}".replace(",", ".")
		return f"{formatted} ₫"
	symbol = get_currency_symbol(code)
	if precision == 0:
		return f"{symbol}{int(rounded):,}"
	return f"{symbol}{rounded:,.2f}"


def get_boot_currency_context() -> dict:
	base_currency = get_base_currency()
	enabled_currencies = frappe.get_all(
		"Currency",
		filters={"enabled": 1},
		fields=["name", "symbol", "currency_name"],
		order_by="name asc",
		limit_page_length=0,
	)
	codes = [c["name"] for c in enabled_currencies]
	if base_currency not in codes:
		codes.insert(0, base_currency)
	precisions = {code: get_currency_precision(code) for code in codes}
	symbols = {code: get_currency_symbol(code) for code in codes}
	rates = [
		{
			"name": row.get("name"),
			"from_currency": normalize_currency_code(row.get("from_currency")),
			"to_currency": normalize_currency_code(row.get("to_currency")),
			"exchange_rate": float(row.get("exchange_rate") or 0),
			"effective_date": cstr(row.get("effective_date") or ""),
			"notes": cstr(row.get("notes") or ""),
		}
		for row in _load_rate_rows()
	]
	return {
		"base_currency": base_currency,
		"supported_currencies": codes,
		"precisions": precisions,
		"symbols": symbols,
		"exchange_rates": rates,
	}


def _require_crm_read():
	if frappe.session.user == "Guest" or not set(frappe.get_roles(frappe.session.user)).intersection(CRM_READ_ROLES):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist()
def get_currency_settings():
	_require_crm_read()
	roles = set(frappe.get_roles(frappe.session.user))
	ctx = get_boot_currency_context()
	return {
		**ctx,
		"can_manage_rates": bool(roles.intersection(EXCHANGE_RATE_WRITE_ROLES)),
		"can_manage_base_currency": "System Manager" in roles,
	}


@frappe.whitelist(methods=["POST"])
def update_currency_settings(base_currency=None, exchange_rates=None):
	_require_crm_read()
	roles = set(frappe.get_roles(frappe.session.user))
	if not roles.intersection(EXCHANGE_RATE_WRITE_ROLES):
		frappe.throw(
			_("Only a Sales Manager or System Manager can update currency settings."),
			frappe.PermissionError,
		)

	settings = frappe.get_doc(PRICING_SETTINGS_DOCTYPE)
	current_base = normalize_currency_code(settings.get("base_currency")) or DEFAULT_BASE_CURRENCY

	if base_currency is not None and cstr(base_currency).strip():
		next_base = validate_currency_code(base_currency)
		if next_base != current_base:
			if "System Manager" not in roles:
				frappe.throw(
					_("Only System Manager can change Base Currency."),
					frappe.PermissionError,
				)
			settings.base_currency = next_base

	if exchange_rates is not None:
		if isinstance(exchange_rates, str):
			try:
				exchange_rates = json.loads(exchange_rates)
			except ValueError:
				frappe.throw(_("Invalid exchange rates payload."), frappe.ValidationError)
		if not isinstance(exchange_rates, list):
			frappe.throw(_("Exchange rates must be a list."), frappe.ValidationError)
		settings.set("exchange_rates", [])
		for row in exchange_rates:
			if not isinstance(row, dict):
				frappe.throw(_("Invalid exchange rate row."), frappe.ValidationError)
			settings.append(
				"exchange_rates",
				{
					"from_currency": row.get("from_currency"),
					"to_currency": row.get("to_currency"),
					"exchange_rate": row.get("exchange_rate"),
					"effective_date": row.get("effective_date") or nowdate(),
					"notes": row.get("notes") or "",
				},
			)

	settings.save(ignore_permissions=True)
	return get_currency_settings()


@frappe.whitelist()
def get_live_exchange_rate(from_currency, to_currency=None, as_of_date=None):
	_require_crm_read()
	from_code = validate_currency_code(from_currency)
	to_code = validate_currency_code(to_currency or get_base_currency())
	rate = get_exchange_rate(from_code, to_code, as_of_date=as_of_date)
	return {
		"from_currency": from_code,
		"to_currency": to_code,
		"exchange_rate": float(rate),
	}
