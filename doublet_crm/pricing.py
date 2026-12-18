"""Permission-aware Product pricing for quotations and future clients."""

from decimal import Decimal, InvalidOperation

import frappe
from frappe import _

from doublet_crm.currency import convert_amount, get_base_currency, round_money, validate_currency_code
from doublet_crm.doublet_crm.doctype.doublet_contact.doublet_contact import contact_belongs_to_company


PRICE_LIST_DOCTYPE = "DoubleT Price List"
PRICING_SETTINGS_DOCTYPE = "DoubleT Pricing Settings"


def decimal_price(value):
    try:
        price = Decimal(str(value))
        if not price.is_finite():
            raise InvalidOperation
        return price
    except (InvalidOperation, TypeError, ValueError):
        frappe.throw(_("Price must be a finite number."))


def readable_doc(doctype, name):
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    return doc


def validate_product(product):
    product.check_permission("read")
    if product.is_sellable():
        return
    if product.product_kind == "Template":
        frappe.throw(_("Product Templates cannot be added to a quotation."))
    frappe.throw(_("Inactive Products cannot be added to a quotation."))


def usable_price_list(price_list_name):
    price_list = readable_doc(PRICE_LIST_DOCTYPE, price_list_name)
    if not price_list.is_active:
        frappe.throw(_("Price List {0} is inactive.").format(price_list.name))
    return price_list


def resolve_price_list(customer_type, contact=None, company=None, price_list=None):
    """Resolve the authorized active Price List for a customer context."""
    if customer_type not in {"PERSONAL", "COMPANY"}:
        frappe.throw(_("Select PERSONAL or COMPANY."))

    contact_doc = readable_doc("DoubleT Contact", contact) if contact else None
    company_doc = readable_doc("DoubleT Company", company) if company else None

    if customer_type == "PERSONAL" and (not contact_doc or company_doc):
        frappe.throw(_("A PERSONAL quotation requires a Contact and no Company."))
    if customer_type == "COMPANY" and not company_doc:
        frappe.throw(_("A COMPANY quotation requires a Company."))
    if customer_type == "COMPANY" and contact_doc and not contact_belongs_to_company(contact_doc, company_doc.name):
        frappe.throw(_("Contact must belong to the selected Company."))

    if price_list:
        return usable_price_list(price_list)
    if customer_type == "COMPANY" and company_doc.price_list:
        return usable_price_list(company_doc.price_list)
    if contact_doc and contact_doc.price_list:
        return usable_price_list(contact_doc.price_list)

    settings = frappe.get_doc(PRICING_SETTINGS_DOCTYPE)
    settings.check_permission("read")
    if settings.default_price_list:
        return usable_price_list(settings.default_price_list)
    return None


def resolve_product_price(
    product,
    customer_type,
    contact=None,
    company=None,
    price_list=None,
    target_currency=None,
    as_of_date=None,
):
    """Return the applicable Product price and its source without mutating data."""
    validate_product(product)
    resolved_price_list = resolve_price_list(
        customer_type,
        contact=contact,
        company=company,
        price_list=price_list,
    )
    base_currency = get_base_currency()
    product_currency = getattr(product, "currency", None) or base_currency

    if not resolved_price_list:
        source_price = decimal_price(product.price)
        source_currency = product_currency
        price_list_name = None
        source = "product"
    else:
        item_price = frappe.db.get_value(
            "DoubleT Price List Item",
            {
                "parent": resolved_price_list.name,
                "parenttype": PRICE_LIST_DOCTYPE,
                "parentfield": "items",
                "product": product.name,
            },
            "price",
        )
        if item_price is None:
            source_price = decimal_price(product.price)
            source_currency = product_currency
            price_list_name = resolved_price_list.name
            source = "product"
        else:
            source_price = decimal_price(item_price)
            source_currency = getattr(resolved_price_list, "currency", None) or base_currency
            price_list_name = resolved_price_list.name
            source = "price_list"

    effective_target = (
        validate_currency_code(target_currency) if target_currency else source_currency
    )
    if effective_target != source_currency:
        converted_price, rate = convert_amount(
            source_price,
            source_currency,
            effective_target,
            as_of_date=as_of_date,
        )
    else:
        converted_price = round_money(source_price, effective_target)
        rate = Decimal("1")

    return {
        "price": converted_price,
        "currency": effective_target,
        "source_price": round_money(source_price, source_currency),
        "source_currency": source_currency,
        "exchange_rate": float(rate),
        "price_list": price_list_name,
        "source": source,
    }


@frappe.whitelist()
def get_product_price(
    product,
    customer_type,
    contact=None,
    company=None,
    price_list=None,
    target_currency=None,
    as_of_date=None,
):
    """Return a single permitted price; callers cannot bypass linked-doc access."""
    product_doc = readable_doc("DoubleT Product", product)
    result = resolve_product_price(
        product_doc,
        customer_type,
        contact=contact,
        company=company,
        price_list=price_list,
        target_currency=target_currency,
        as_of_date=as_of_date,
    )
    return {
        **result,
        "price": str(result["price"]),
        "source_price": str(result["source_price"]),
    }
