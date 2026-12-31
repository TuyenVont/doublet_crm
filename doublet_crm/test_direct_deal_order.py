import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from doublet_crm.doublet_crm.doctype.doublet_order.doublet_order import (
	create_order_from_deal,
	get_deal_order_prefill,
)
from doublet_crm.pricing import (
	get_resolved_price_list,
	get_segment_price_list_settings,
	update_segment_price_list_settings,
)


class TestDirectDealOrder(FrappeTestCase):
	def setUp(self):
		self.suffix = frappe.generate_hash(length=6)
		frappe.set_user("Administrator")
		self.stage_open = self._ensure_stage(f"DDO Open {self.suffix}", "OPEN")
		self.stage_lost = self._ensure_stage(f"DDO Lost {self.suffix}", "LOST")
		self.prod = self._ensure_product(f"DDO-P-{self.suffix}", 1000)
		self.pl_company = self._ensure_price_list(f"DDO PL Company {self.suffix}", 800)
		self.pl_contact = self._ensure_price_list(f"DDO PL Contact {self.suffix}", 850)
		self.pl_retail = self._ensure_price_list(f"DDO PL Retail {self.suffix}", 950)
		self.pl_wholesale = self._ensure_price_list(f"DDO PL Wholesale {self.suffix}", 750)
		self.pl_default = self._ensure_price_list(f"DDO PL Default {self.suffix}", 900)

		settings = frappe.get_doc("DoubleT Pricing Settings")
		self._orig_settings = (
			settings.default_price_list,
			settings.retail_price_list,
			settings.wholesale_price_list,
		)
		settings.default_price_list = self.pl_default
		settings.retail_price_list = self.pl_retail
		settings.wholesale_price_list = self.pl_wholesale
		settings.save(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		settings = frappe.get_doc("DoubleT Pricing Settings")
		settings.default_price_list, settings.retail_price_list, settings.wholesale_price_list = self._orig_settings
		settings.save(ignore_permissions=True)

	def _ensure_stage(self, name, stage_type):
		if frappe.db.exists("DoubleT Deal Stage", name):
			return name
		return frappe.get_doc({
			"doctype": "DoubleT Deal Stage",
			"stage_name": name,
			"stage_type": stage_type,
			"sort_order": 10 if stage_type == "OPEN" else 90,
			"enabled": 1,
		}).insert(ignore_permissions=True).name

	def _ensure_product(self, sku, price):
		if frappe.db.exists("DoubleT Product", sku):
			return sku
		return frappe.get_doc({
			"doctype": "DoubleT Product",
			"product_name": f"Product {sku}",
			"sku": sku,
			"product_kind": "Standard",
			"price": price,
			"is_active": 1,
		}).insert(ignore_permissions=True).name

	def _ensure_price_list(self, name, item_price):
		if frappe.db.exists("DoubleT Price List", name):
			return name
		return frappe.get_doc({
			"doctype": "DoubleT Price List",
			"price_list_name": name,
			"is_active": 1,
			"items": [{"product": self.prod, "price": item_price}],
		}).insert(ignore_permissions=True).name

	def test_segment_default_and_auto_price_list_priority(self):
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"DDO Comp {self.suffix}",
		}).insert(ignore_permissions=True)
		self.assertEqual(company.customer_segment, "Retail")

		# Retail segment fallback
		r1 = get_resolved_price_list("COMPANY", company=company.name)
		self.assertEqual(r1["price_list"], self.pl_retail)
		self.assertEqual(r1["resolution_source"], "segment")

		# Wholesale segment fallback
		company.customer_segment = "Wholesale"
		company.save(ignore_permissions=True)
		r2 = get_resolved_price_list("COMPANY", company=company.name)
		self.assertEqual(r2["price_list"], self.pl_wholesale)
		self.assertEqual(r2["resolution_source"], "segment")

		# Contact.price_list beats segment
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"DDO Cont {self.suffix}",
			"company": company.name,
			"price_list": self.pl_contact,
		}).insert(ignore_permissions=True)
		r3 = get_resolved_price_list("COMPANY", contact=contact.name, company=company.name)
		self.assertEqual(r3["price_list"], self.pl_contact)
		self.assertEqual(r3["resolution_source"], "contact")

		# Company.price_list beats Contact.price_list
		company.price_list = self.pl_company
		company.save(ignore_permissions=True)
		r4 = get_resolved_price_list("COMPANY", contact=contact.name, company=company.name)
		self.assertEqual(r4["price_list"], self.pl_company)
		self.assertEqual(r4["resolution_source"], "company")

		# Manual override beats all
		r5 = get_resolved_price_list("COMPANY", contact=contact.name, company=company.name, price_list=self.pl_default)
		self.assertEqual(r5["price_list"], self.pl_default)
		self.assertEqual(r5["resolution_source"], "manual")

	def test_direct_deal_to_order_and_lost_deal_blocked(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Direct {self.suffix}",
			"customer_segment": "Wholesale",
		}).insert(ignore_permissions=True)
		deal = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Direct Deal {self.suffix}",
			"deal_type": "PERSONAL",
			"contact": contact.name,
			"stage": self.stage_open,
			"utm_source": "google",
			"utm_medium": "cpc",
			"interested_products": [{"product": self.prod, "quantity": 3}],
		}).insert(ignore_permissions=True)

		prefill = get_deal_order_prefill(deal.name)
		self.assertEqual(prefill["deal"], deal.name)
		self.assertEqual(prefill["price_list"], self.pl_wholesale)
		self.assertEqual(prefill["utm_source"], "google")
		self.assertEqual(prefill["utm_medium"], "cpc")
		self.assertEqual(len(prefill["items"]), 1)

		order_name = create_order_from_deal(deal.name, order_date=nowdate())
		order = frappe.get_doc("DoubleT Order", order_name)
		self.assertEqual(order.status, "Draft")
		self.assertIsNone(order.quotation)
		self.assertEqual(order.deal, deal.name)
		self.assertEqual(order.price_list, self.pl_wholesale)
		self.assertEqual(order.utm_source, "google")
		self.assertEqual(order.utm_medium, "cpc")
		self.assertEqual(order.customer_segment_snapshot, "Wholesale")
		self.assertEqual(order.total, 2250.0)

		# Lost deal cannot create an Order
		deal.stage = self.stage_lost
		deal.lost_reason = "Budget cut"
		deal.save(ignore_permissions=True)
		with self.assertRaises(frappe.ValidationError):
			get_deal_order_prefill(deal.name)
		with self.assertRaises(frappe.ValidationError):
			create_order_from_deal(deal.name)

		# Guest is rejected
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_deal_order_prefill(deal.name)
		with self.assertRaises(frappe.PermissionError):
			create_order_from_deal(deal.name)

	def test_segment_price_list_settings_rbac(self):
		cfg = get_segment_price_list_settings()
		self.assertTrue(cfg["can_write"])
		updated = update_segment_price_list_settings(
			retail_price_list=self.pl_retail,
			wholesale_price_list=self.pl_wholesale,
		)
		self.assertEqual(updated["retail_price_list"], self.pl_retail)
		self.assertEqual(updated["wholesale_price_list"], self.pl_wholesale)

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_segment_price_list_settings()
		with self.assertRaises(frappe.PermissionError):
			update_segment_price_list_settings(retail_price_list=self.pl_retail)
		frappe.set_user("Administrator")
