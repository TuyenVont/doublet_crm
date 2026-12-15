from decimal import Decimal
import unittest

import frappe
from frappe.utils import add_days, nowdate

from doublet_crm.currency import (
	convert_amount,
	ensure_default_currencies,
	format_money,
	get_base_currency,
	get_exchange_rate,
	round_money,
	update_currency_settings,
)
from doublet_crm.pricing import resolve_product_price


class TestMultiCurrency(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		ensure_default_currencies()
		settings = frappe.get_doc("DoubleT Pricing Settings")
		settings.base_currency = "VND"
		settings.set(
			"exchange_rates",
			[
				{
					"from_currency": "USD",
					"to_currency": "VND",
					"exchange_rate": 25000,
					"effective_date": add_days(nowdate(), -5),
					"notes": "Test rate",
				}
			],
		)
		settings.save(ignore_permissions=True)

	def test_rounding_vnd_and_usd(self):
		self.assertEqual(round_money("1250000.6", "VND"), Decimal("1250001"))
		self.assertEqual(round_money("49.995", "USD"), Decimal("50.00"))
		self.assertEqual(format_money(1250000, "VND"), "1.250.000 ₫")
		self.assertEqual(format_money(49.5, "USD"), "$49.50")

	def test_two_way_exchange_rate_and_convert(self):
		self.assertEqual(get_base_currency(), "VND")
		self.assertEqual(get_exchange_rate("USD", "VND"), Decimal("25000.000000"))
		self.assertEqual(get_exchange_rate("VND", "USD"), Decimal("0.000040"))

		vnd_amt, rate_uv = convert_amount(100, "USD", "VND")
		self.assertEqual(vnd_amt, Decimal("2500000"))
		self.assertEqual(rate_uv, Decimal("25000.000000"))

		usd_amt, rate_vu = convert_amount(2500000, "VND", "USD")
		self.assertEqual(usd_amt, Decimal("100.00"))
		self.assertEqual(rate_vu, Decimal("0.000040"))

	def test_missing_exchange_rate_throws(self):
		with self.assertRaises(frappe.ValidationError):
			get_exchange_rate("EUR", "VND")

	def test_cross_currency_product_price_and_quotation_snapshot_lock(self):
		product = frappe.get_doc(
			{
				"doctype": "DoubleT Product",
				"product_name": "Chuột Demo Multi-Currency",
				"sku": f"MC-MOUSE-{frappe.generate_hash(length=6)}",
				"product_kind": "Standard",
				"currency": "VND",
				"price": 1250000,
				"is_active": 1,
			}
		).insert()
		contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": "Khách",
				"last_name": "Test MC",
			}
		).insert()

		res = resolve_product_price(product, "PERSONAL", contact=contact.name, target_currency="USD")
		self.assertEqual(res["currency"], "USD")
		self.assertEqual(res["price"], Decimal("50.00"))

		quo = frappe.get_doc(
			{
				"doctype": "DoubleT Quotation",
				"customer_type": "PERSONAL",
				"contact": contact.name,
				"quotation_date": nowdate(),
				"valid_until": add_days(nowdate(), 7),
				"currency": "USD",
				"items": [{"product": product.name, "quantity": 2}],
			}
		).insert()
		self.assertEqual(quo.grand_total, 100.0)
		self.assertEqual(quo.base_grand_total, 2500000.0)
		self.assertEqual(quo.exchange_rate, 25000.0)

		quo.status = "Sent"
		quo.save()

		# Updating exchange rate later must NOT mutate Sent Quotation
		settings = frappe.get_doc("DoubleT Pricing Settings")
		settings.append(
			"exchange_rates",
			{
				"from_currency": "USD",
				"to_currency": "VND",
				"exchange_rate": 26000,
				"effective_date": nowdate(),
			},
		)
		settings.save(ignore_permissions=True)

		quo.reload()
		self.assertEqual(quo.exchange_rate, 25000.0)
		self.assertEqual(quo.base_grand_total, 2500000.0)

	def test_currency_settings_permissions(self):
		if not frappe.db.exists("User", "mc-salesuser@example.com"):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": "mc-salesuser@example.com",
					"first_name": "MC SalesUser",
					"enabled": 1,
					"roles": [{"role": "Sales User"}],
				}
			).insert(ignore_permissions=True)
		if not frappe.db.exists("User", "mc-salesmgr@example.com"):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": "mc-salesmgr@example.com",
					"first_name": "MC SalesMgr",
					"enabled": 1,
					"roles": [{"role": "Sales Manager"}],
				}
			).insert(ignore_permissions=True)

		frappe.set_user("mc-salesuser@example.com")
		with self.assertRaises(frappe.PermissionError):
			update_currency_settings(exchange_rates=[])

		frappe.set_user("mc-salesmgr@example.com")
		with self.assertRaises(frappe.PermissionError):
			update_currency_settings(base_currency="USD")

		res = update_currency_settings(
			exchange_rates=[
				{
					"from_currency": "USD",
					"to_currency": "VND",
					"exchange_rate": 25200,
					"effective_date": nowdate(),
				}
			]
		)
		self.assertEqual(res["base_currency"], "VND")
		frappe.set_user("Administrator")
