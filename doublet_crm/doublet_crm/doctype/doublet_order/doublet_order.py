"""Orders use saved prices, never a live Product/Price List price lookup."""

from decimal import Decimal

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr, getdate, nowdate

from doublet_crm.currency import (
    convert_amount,
    get_base_currency,
    round_money,
    validate_currency_code,
)
from doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation import (
    DoubleTQuotation,
    decimal_value,
    readable_doc,
    usd,
)
from doublet_crm.marketing_attribution import (
    ATTRIBUTION_FIELDS,
    BOOKED_ORDER_STATUSES,
    compute_order_attribution,
    normalize_utm_value,
    resolve_customer_segment,
    sync_customer_lifecycle_stage,
)
from doublet_crm.pricing import resolve_price_list, resolve_product_price


CUSTOMER_FIELDS = ("customer_type", "contact", "company", "deal")
LOCKED_FIELDS = (*CUSTOMER_FIELDS, "quotation", "price_list", "currency", "exchange_rate", "order_date", "notes")
WOO_PROVENANCE_FIELDS = (
    "order_source", "woocommerce_connection", "external_order_id",
    "billing_name", "billing_email", "billing_phone", "billing_address",
    "shipping_name", "shipping_phone", "shipping_address",
    "payment_method_code", "payment_method_title",
)
TRANSITIONS = {
    "Draft": {"Draft", "Confirmed", "Cancelled"},
    "Confirmed": {"Confirmed", "Completed", "Cancelled"},
    "Completed": {"Completed"},
    "Cancelled": {"Cancelled"},
}


class DoubleTOrder(Document):
    def validate(self):
        self.quotation = self.quotation or None
        self.order_source = self.get("order_source") or "Manual"
        previous = self.get_doc_before_save()
        self.validate_lifecycle(previous)
        self.validate_source_snapshot(previous)
        self.validate_attribution_snapshot(previous)
        # Reuse the existing Contact/Company/Deal permission and consistency rules.
        DoubleTQuotation.validate_customer(self)
        if not previous:
            self.customer_segment_snapshot = resolve_customer_segment(
                self.customer_type,
                contact=self.contact,
                company=self.company,
            )
            if not self.quotation and not self.get("price_list"):
                resolved_pl = resolve_price_list(
                    self.customer_type,
                    contact=self.contact,
                    company=self.company,
                )
                if resolved_pl:
                    self.price_list = resolved_pl.name
        elif not (getattr(self, "flags", None) or {}).get("allow_attribution_backfill"):
            if self.has_value_changed("customer_segment_snapshot"):
                self.customer_segment_snapshot = previous.get("customer_segment_snapshot")
        if not self.order_date:
            frappe.throw(_("Order Date is required."))
        getdate(self.order_date)
        base_currency = get_base_currency()
        self.currency = validate_currency_code(self.get("currency") or base_currency)
        quotation = self.validate_quotation(previous)
        if previous and previous.status != "Draft":
            self.currency = previous.get("currency") or base_currency
            self.exchange_rate = previous.get("exchange_rate") or 1
            self.subtotal, self.total_discount, self.total = (
                previous.subtotal, previous.total_discount, previous.total
            )
            self.base_subtotal = previous.get("base_subtotal")
            self.base_total_discount = previous.get("base_total_discount")
            self.base_total = previous.get("base_total")
            for row, old in zip(self.items, previous.items):
                row.subtotal = old.subtotal
            return
        custom_rate = None
        if quotation and quotation.get("exchange_rate"):
            custom_rate = quotation.get("exchange_rate")
        elif self.currency == base_currency:
            custom_rate = 1
        elif previous and not self.has_value_changed("currency") and not self.has_value_changed("exchange_rate") and self.get("exchange_rate"):
            custom_rate = self.get("exchange_rate")
        elif previous and self.has_value_changed("exchange_rate") and self.get("exchange_rate"):
            custom_rate = self.get("exchange_rate")
        elif not previous and self.get("exchange_rate") and Decimal(str(self.get("exchange_rate"))) != Decimal("1"):
            custom_rate = self.get("exchange_rate")
        self.calculate_items(previous, quotation, custom_rate=custom_rate)

    def validate_source_snapshot(self, previous):
        if self.order_source not in {"Manual", "WooCommerce"}:
            frappe.throw(_("Order Source must be Manual or WooCommerce."))
        if self.order_source == "WooCommerce":
            if not previous and frappe.session.user != "Administrator" and not self.flags.allow_woocommerce_write:
                frappe.throw(_("WooCommerce Orders can only be created by verified webhook processing."), frappe.PermissionError)
            if not self.get("woocommerce_connection") or not self.get("external_order_id"):
                frappe.throw(_("WooCommerce Orders require connection provenance and an external Order ID."))
        elif self.get("woocommerce_connection") or self.get("external_order_id"):
            frappe.throw(_("Manual Orders cannot declare WooCommerce provenance."))
        if not previous:
            return
        provenance_changed = any(self.has_value_changed(field) for field in WOO_PROVENANCE_FIELDS)
        if provenance_changed and self.flags.allow_woocommerce_reconcile:
            self.validate_woocommerce_reconcile(previous)
        elif provenance_changed:
            frappe.throw(_("Order source and customer snapshot cannot be changed after creation."))
        if (
            self.has_value_changed("source_order_status")
            or self.has_value_changed("source_order_updated_at")
        ) and not self.flags.allow_source_status_update:
            frappe.throw(_("Source Order Status can only be updated by the verified integration."))

    def validate_woocommerce_reconcile(self, previous):
        if previous.order_source != "Manual" or self.order_source != "WooCommerce":
            frappe.throw(_("Only a legacy Manual Order can receive WooCommerce provenance."))
        if previous.get("woocommerce_connection") or previous.get("external_order_id"):
            frappe.throw(_("Legacy WooCommerce provenance is already assigned."))
        for field in WOO_PROVENANCE_FIELDS:
            if field in {"order_source", "woocommerce_connection", "external_order_id"}:
                continue
            old_value = previous.get(field)
            if old_value not in (None, "") and self.get(field) != old_value:
                frappe.throw(_("Existing Order snapshot metadata cannot be overwritten."))
        mapping = frappe.db.get_value(
            "DoubleT WooCommerce Order",
            {
                "connection": self.woocommerce_connection,
                "external_order_id": self.external_order_id,
                "order": self.name,
            },
            ["contact"],
            as_dict=True,
        )
        if not mapping or mapping.contact != self.contact:
            frappe.throw(_("A matching WooCommerce Order mapping is required for legacy reconciliation."))

    def validate_lifecycle(self, previous):
        if not previous:
            if self.status != "Draft":
                frappe.throw(_("A new Order must be Draft."))
            return
        if self.status not in TRANSITIONS.get(previous.status, set()):
            frappe.throw(_("Invalid Order status transition."))
        if (self.quotation or None) != (previous.quotation or None):
            frappe.throw(_("The source Quotation cannot be changed after creation."))
        if previous.status != "Draft":
            if any(self.has_value_changed(field) for field in LOCKED_FIELDS):
                frappe.throw(_("Order fields are locked after Draft."))
            if [self.item_snapshot(row) for row in self.items] != [
                self.item_snapshot(row) for row in previous.items
            ]:
                frappe.throw(_("Order items are locked after Draft."))

    @staticmethod
    def item_snapshot(row):
        return (
            row.name, row.product, row.product_name, row.sku,
            decimal_value(row.quantity, _("Quantity")),
            decimal_value(row.unit_price, _("Unit Price")),
            row.discount_type or "Percentage",
            decimal_value(row.discount_percent or 0, _("Discount")),
            decimal_value(row.discount_amount or 0, _("Discount Amount")),
        )

    def validate_quotation(self, previous):
        if not self.quotation:
            return None
        if previous:
            return None
        quotation = lock_quotation(self.quotation)
        if quotation.status != "Accepted":
            frappe.throw(_("Only Accepted Quotations can be linked to a new Order."), frappe.ValidationError)
        if any((self.get(field) or None) != (quotation.get(field) or None) for field in CUSTOMER_FIELDS):
            frappe.throw(_("Order customer and Deal must match the source Quotation."))
        if self.currency != (quotation.get("currency") or get_base_currency()):
            frappe.throw(_("Order currency must match the source Quotation."))
        self.validate_quotation_snapshot(quotation)
        return quotation

    def validate_quotation_snapshot(self, quotation):
        if len(self.items or []) != len(quotation.items or []):
            frappe.throw(_("Order items must exactly match the Accepted Quotation snapshot."))
        fields = (
            "product", "quantity", "unit_price", "discount_type",
            "discount_percent", "discount_amount",
        )
        number_fields = {"quantity", "unit_price", "discount_percent", "discount_amount"}
        for order_row, quote_row in zip(self.items, quotation.items):
            for field in fields:
                order_value = order_row.get(field)
                quote_value = quote_row.get(field)
                if field in number_fields:
                    matches = decimal_value(order_value or 0, _(field)) == decimal_value(quote_value or 0, _(field))
                else:
                    matches = (order_value or "Percentage") == (quote_value or "Percentage") if field == "discount_type" else order_value == quote_value
                if not matches:
                    frappe.throw(_("Order items must exactly match the Accepted Quotation snapshot."))

    def calculate_items(self, previous, quotation, custom_rate=None):
        if not self.items:
            frappe.throw(_("At least one item is required."))
        old_items = {row.name: row for row in previous.items} if previous else {}
        gross_total = discount_total = Decimal(0)
        for index, row in enumerate(self.items):
            old = old_items.get(row.name)
            if old and old.product != row.product:
                frappe.throw(_("Remove and add an item to change its Product."))
            product = readable_doc("DoubleT Product", row.product)
            source = quotation.items[index] if quotation and index < len(quotation.items) else None
            source = source if source and source.product == row.product else None
            if not old and not source and not product.is_sellable():
                frappe.throw(_("Select an active Standard Product or Variant."))
            snapshot = old or source or product
            row.product_name, row.sku = snapshot.product_name, snapshot.sku
            quantity = decimal_value(row.quantity, _("Quantity"))
            price = decimal_value(row.unit_price, _("Unit Price"))
            percent = decimal_value(row.discount_percent or 0, _("Discount"))
            amount = decimal_value(row.discount_amount or 0, _("Discount Amount"))
            if quantity <= 0 or price < 0 or not 0 <= percent <= 100:
                frappe.throw(_("Quantity must be positive, price nonnegative and discount between 0 and 100."))
            gross = round_money(quantity * price, self.currency)
            row.discount_type = row.discount_type or "Percentage"
            if row.discount_type == "Percentage":
                discount = round_money(gross * percent / 100, self.currency)
            elif row.discount_type == "Amount":
                if percent or not 0 <= amount <= gross:
                    frappe.throw(_("Amount discounts require zero percent and an amount between zero and the gross line total."))
                discount = round_money(amount, self.currency)
            else:
                frappe.throw(_("Discount Type must be Percentage or Amount."))
            row.discount_amount = float(discount)
            row.subtotal = float(round_money(gross - discount, self.currency))
            gross_total += gross
            discount_total += discount
        self.subtotal = float(round_money(gross_total, self.currency))
        self.total_discount = float(round_money(discount_total, self.currency))
        self.total = float(round_money(gross_total - discount_total, self.currency))
        base_currency = get_base_currency()
        base_sub, eff_rate = convert_amount(self.subtotal, self.currency, base_currency, rate=custom_rate, as_of_date=self.order_date)
        base_disc, _r = convert_amount(self.total_discount, self.currency, base_currency, rate=eff_rate, as_of_date=self.order_date)
        base_tot, _r2 = convert_amount(self.total, self.currency, base_currency, rate=eff_rate, as_of_date=self.order_date)
        self.exchange_rate = float(eff_rate)
        self.base_subtotal = float(base_sub)
        self.base_total_discount = float(base_disc)
        self.base_total = float(base_tot)

    def validate_attribution_snapshot(self, previous):
        if not previous:
            has_explicit_utm = bool(
                normalize_utm_value(self.get("utm_source"))
                and normalize_utm_value(self.get("utm_medium"))
            )
            attr = compute_order_attribution(
                deal=self.deal,
                quotation=self.quotation,
                contact=self.contact,
                order_source=self.order_source,
            )
            if not self.get("source"):
                self.source = attr.get("source")
            if not self.get("campaign"):
                self.campaign = attr.get("campaign")
            if has_explicit_utm:
                self.utm_source = normalize_utm_value(self.get("utm_source"))
                self.utm_medium = normalize_utm_value(self.get("utm_medium"))
            else:
                self.utm_source = attr.get("utm_source")
                self.utm_medium = attr.get("utm_medium")
            return
        if (getattr(self, "flags", None) or {}).get("allow_attribution_backfill"):
            return
        for field in ATTRIBUTION_FIELDS:
            old_val = cstr(previous.get(field) or "").strip()
            new_val = cstr(self.get(field) or "").strip()
            if field in ("utm_source", "utm_medium"):
                old_val = normalize_utm_value(old_val)
                new_val = normalize_utm_value(new_val)
            if old_val != new_val:
                frappe.throw(
                    _("Attribution snapshot cannot be changed after Order creation."),
                    frappe.ValidationError,
                )

    def on_update(self):
        previous = self.get_doc_before_save()
        status_changed = bool(
            (not previous and self.status in BOOKED_ORDER_STATUSES)
            or (previous and previous.status != self.status)
        )
        if status_changed:
            sync_customer_lifecycle_stage(self)

    def on_trash(self):
        if self.status != "Draft":
            frappe.throw(_("Only Draft Orders can be deleted."))


def lock_quotation(name):
    # Serialize all creation paths for this source until the request transaction ends.
    quotation = frappe.get_doc("DoubleT Quotation", name, for_update=True)
    quotation.check_permission("read")
    return quotation


@frappe.whitelist(methods=["POST"])
def create_order_from_quotation(quotation):
    """Create once per saved Quotation, or return the existing readable Order.

    The row lock and unique quotation column protect concurrent requests. No commit
    occurs here: Frappe commits or rolls back the complete POST transaction.
    """
    readable_doc("DoubleT Quotation", quotation)
    source = lock_quotation(quotation)
    existing = frappe.db.get_value(
        "DoubleT Order", {"quotation": quotation}, "name", for_update=True
    )
    if existing:
        return readable_doc("DoubleT Order", existing).name
    if source.status != "Accepted":
        frappe.throw(_("Only Accepted Quotations can be converted to an Order."), frappe.ValidationError)
    frappe.has_permission("DoubleT Order", "create", throw=True)
    order_currency = source.get("currency") or get_base_currency()
    order = frappe.get_doc({
        "doctype": "DoubleT Order",
        "status": "Draft",
        "order_date": nowdate(),
        "quotation": source.name,
        "price_list": source.get("price_list") or None,
        "currency": order_currency,
        "exchange_rate": source.get("exchange_rate") or 1,
        **{field: source.get(field) for field in CUSTOMER_FIELDS},
        "items": [{
            field: row.get(field)
            for field in (
                "product", "quantity", "unit_price", "discount_type",
                "discount_percent", "discount_amount",
            )
        } for row in source.items],
    })
    # Validate and compare before inserting, so a corrupt/unsupported historical
    # snapshot cannot silently produce a different Order total.
    order.validate()
    if (
        round_money(decimal_value(source.subtotal, _("Quotation Subtotal")), order_currency) != round_money(order.subtotal, order_currency)
        or round_money(decimal_value(source.total_discount, _("Quotation Discount")), order_currency) != round_money(order.total_discount, order_currency)
        or round_money(decimal_value(source.grand_total, _("Quotation Total")), order_currency) != round_money(order.total, order_currency)
        or any(round_money(decimal_value(old.line_total, _("Quotation Line Total")), order_currency) != round_money(row.subtotal, order_currency)
               for old, row in zip(source.items, order.items))
    ):
        frappe.throw(_("Stored Quotation totals do not match its item pricing."))
    order.insert()
    order.check_permission("read")
    return order.name


def _ensure_deal_not_lost(deal_doc):
    if not deal_doc.stage:
        return
    stage_type = frappe.db.get_value("DoubleT Deal Stage", deal_doc.stage, "stage_type")
    if stage_type == "LOST":
        frappe.throw(_("Cannot create an Order from a Lost Deal."), frappe.ValidationError)


@frappe.whitelist(methods=["GET", "POST"])
def get_deal_order_prefill(deal):
    """Return permission-scoped prefill context for creating an Order directly from a Deal."""
    if frappe.session.user == "Guest":
        frappe.throw(_("Authentication required."), frappe.PermissionError)
    deal_name = cstr(deal).strip()
    if not deal_name:
        frappe.throw(_("Deal is required."), frappe.ValidationError)
    deal_doc = readable_doc("DoubleT Deal", deal_name)
    frappe.has_permission("DoubleT Order", "create", throw=True)
    _ensure_deal_not_lost(deal_doc)

    customer_type = deal_doc.deal_type
    contact = deal_doc.contact or None
    company = deal_doc.company or None
    order_currency = deal_doc.get("currency") or get_base_currency()
    resolved_pl, pl_source = resolve_price_list(
        customer_type,
        contact=contact,
        company=company,
        return_source=True,
    )
    segment = resolve_customer_segment(customer_type, contact=contact, company=company)
    attr = compute_order_attribution(deal=deal_doc.name, contact=contact, order_source="Manual")

    items = []
    for row in deal_doc.get("interested_products") or []:
        prod_name = cstr(row.get("product")).strip()
        if not prod_name:
            continue
        product = readable_doc("DoubleT Product", prod_name)
        if not product.is_sellable():
            continue
        pricing = resolve_product_price(
            product,
            customer_type,
            contact=contact,
            company=company,
            price_list=resolved_pl.name if resolved_pl else None,
            target_currency=order_currency,
        )
        items.append({
            "product": product.name,
            "product_name": product.product_name,
            "sku": product.sku,
            "quantity": row.get("quantity") or 1,
            "unit_price": str(pricing["price"]),
            "discount_type": "Percentage",
            "discount_percent": 0,
            "discount_amount": 0,
            "pricing_source": pricing["source"],
        })

    return {
        "deal": deal_doc.name,
        "deal_title": deal_doc.deal_title,
        "customer_type": customer_type,
        "contact": contact,
        "company": company,
        "currency": order_currency,
        "exchange_rate": deal_doc.get("exchange_rate") or 1,
        "price_list": resolved_pl.name if resolved_pl else None,
        "price_list_name": (resolved_pl.get("price_list_name") or resolved_pl.name) if resolved_pl else None,
        "price_list_source": pl_source,
        "customer_segment": segment,
        "source": attr.get("source"),
        "campaign": attr.get("campaign"),
        "utm_source": attr.get("utm_source"),
        "utm_medium": attr.get("utm_medium"),
        "items": items,
    }


@frappe.whitelist(methods=["POST"])
def create_order_from_deal(deal, items=None, price_list=None, order_date=None, notes=None):
    """Create a Draft DoubleT Order directly from a readable non-Lost DoubleT Deal."""
    if frappe.session.user == "Guest":
        frappe.throw(_("Authentication required."), frappe.PermissionError)
    deal_name = cstr(deal).strip()
    if not deal_name:
        frappe.throw(_("Deal is required."), frappe.ValidationError)
    deal_doc = readable_doc("DoubleT Deal", deal_name)
    frappe.has_permission("DoubleT Order", "create", throw=True)
    _ensure_deal_not_lost(deal_doc)

    if isinstance(items, str):
        import json
        items = json.loads(items)

    customer_type = deal_doc.deal_type
    contact = deal_doc.contact or None
    company = deal_doc.company or None
    order_currency = deal_doc.get("currency") or get_base_currency()
    effective_date = order_date or nowdate()
    resolved_pl = resolve_price_list(
        customer_type,
        contact=contact,
        company=company,
        price_list=cstr(price_list).strip() or None,
    )
    pl_name = resolved_pl.name if resolved_pl else None

    order_items = []
    source_rows = items if items is not None else [
        {"product": row.get("product"), "quantity": row.get("quantity") or 1}
        for row in (deal_doc.get("interested_products") or [])
    ]
    if not source_rows:
        frappe.throw(_("At least one item is required."), frappe.ValidationError)

    for raw in source_rows:
        prod_name = cstr(raw.get("product")).strip()
        if not prod_name:
            frappe.throw(_("Product is required for each item."), frappe.ValidationError)
        product = readable_doc("DoubleT Product", prod_name)
        unit_price = raw.get("unit_price")
        if unit_price is None or unit_price == "":
            pricing = resolve_product_price(
                product,
                customer_type,
                contact=contact,
                company=company,
                price_list=pl_name,
                target_currency=order_currency,
                as_of_date=effective_date,
            )
            unit_price = pricing["price"]
        order_items.append({
            "product": product.name,
            "quantity": raw.get("quantity") or 1,
            "unit_price": unit_price,
            "discount_type": raw.get("discount_type") or "Percentage",
            "discount_percent": raw.get("discount_percent") or 0,
            "discount_amount": raw.get("discount_amount") or 0,
        })

    order = frappe.get_doc({
        "doctype": "DoubleT Order",
        "status": "Draft",
        "order_date": effective_date,
        "order_source": "Manual",
        "quotation": None,
        "customer_type": customer_type,
        "contact": contact,
        "company": company,
        "deal": deal_doc.name,
        "price_list": pl_name,
        "currency": order_currency,
        "notes": cstr(notes).strip() if notes is not None else "",
        "items": order_items,
    })
    order.insert()
    order.check_permission("read")
    return order.name


@frappe.whitelist()
def list_orders(search=None, status=None, source=None, limit_start=0, limit_page_length=20):
    """Permission-scoped Order search across number, Customer and Deal labels."""
    frappe.has_permission("DoubleT Order", "read", throw=True)
    filters = []
    term = (search or "").strip()
    if term:
        pattern = f"%{term}%"
        companies = frappe.get_list("DoubleT Company", or_filters=[["name", "like", pattern], ["company_name", "like", pattern]], pluck="name", limit_page_length=100) if frappe.has_permission("DoubleT Company", "read") else []
        contacts = frappe.get_list("DoubleT Contact", or_filters=[["name", "like", pattern], ["first_name", "like", pattern], ["last_name", "like", pattern]], pluck="name", limit_page_length=100) if frappe.has_permission("DoubleT Contact", "read") else []
        deals = frappe.get_list("DoubleT Deal", or_filters=[["name", "like", pattern], ["deal_title", "like", pattern]], pluck="name", limit_page_length=100) if frappe.has_permission("DoubleT Deal", "read") else []
        or_filters = [["name", "like", pattern]]
        if companies:
            or_filters.append(["company", "in", companies])
        if contacts:
            or_filters.append(["contact", "in", contacts])
        if deals:
            or_filters.append(["deal", "in", deals])
        names = frappe.get_list("DoubleT Order", or_filters=or_filters, pluck="name", limit_page_length=0)
        if not names:
            return []
        filters.append(["name", "in", names])
    if status:
        filters.append(["status", "=", status])
    if source:
        filters.append(["order_source", "=", source])
    return frappe.get_list(
        "DoubleT Order", fields=["name", "contact", "company", "deal", "quotation", "order_date", "currency", "status", "total", "base_total", "order_source", "external_order_id", "source_order_status"],
        filters=filters, order_by="modified desc", limit_start=max(0, cint(limit_start)),
        limit_page_length=min(100, max(1, cint(limit_page_length) or 20)),
    )


@frappe.whitelist()
def list_contact_orders(contact, limit_start=0, limit_page_length=20):
    """Return only Orders readable by the caller and linked to one readable Contact."""
    readable_doc("DoubleT Contact", contact)
    frappe.has_permission("DoubleT Order", "read", throw=True)
    return frappe.get_list(
        "DoubleT Order",
        filters={"contact": contact},
        fields=[
            "name", "order_date", "currency", "status", "total", "base_total", "order_source",
            "external_order_id", "source_order_status",
        ],
        order_by="order_date desc, modified desc",
        limit_start=max(0, cint(limit_start)),
        limit_page_length=min(100, max(1, cint(limit_page_length) or 20)),
    )
