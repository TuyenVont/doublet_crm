"""Inbound WooCommerce order integration for the approved B12 MVP."""

import base64
import hashlib
import hmac
import json
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qs
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, get_datetime, get_url, getdate, now, now_datetime, nowdate, validate_email_address

from doublet_crm.currency import get_base_currency, get_currency_precision, get_exchange_rate, validate_currency_code

from doublet_crm.doublet_crm.doctype.doublet_call_log.doublet_call_log import normalize_phone_number

from doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.doublet_woocommerce_connection import (
    normalize_delivery_base_url,
    normalize_rest_base_url,
    normalize_store_url,
)
from doublet_crm.doublet_crm.doctype.doublet_woocommerce_customer.doublet_woocommerce_customer import customer_identity_name
from doublet_crm.doublet_crm.doctype.doublet_woocommerce_order.doublet_woocommerce_order import order_identity_name
from doublet_crm.doublet_crm.doctype.doublet_woocommerce_product.doublet_woocommerce_product import product_identity_name


CONNECTION = "DoubleT WooCommerce Connection"
CUSTOMER = "DoubleT WooCommerce Customer"
ORDER_LINK = "DoubleT WooCommerce Order"
LOG = "DoubleT WooCommerce Log"
RESOLUTION = "DoubleT WooCommerce Resolution"
CONTACT = "DoubleT Contact"
ORDER = "DoubleT Order"
PRODUCT = "DoubleT Product"
MAX_PAYLOAD_BYTES = 1_000_000
MAX_RETRY_PAYLOAD_BYTES = 64_000
RETRY_DAYS = 7
WOO_SOURCE = "WooCommerce"
REJECTED_ORDER_STATUSES = {"auto-draft", "checkout-draft", "draft", "cancelled", "failed", "refunded", "trash"}


class WooCommerceError(Exception):
    def __init__(self, code, message, *, http_status=422, needs_review=False, retryable=True):
        super().__init__(message)
        self.code = code
        self.safe_message = message
        self.http_status = http_status
        self.needs_review = needs_review
        self.retryable = retryable


def _get_connection_for_update(name):
    names = frappe.db.sql(
        "select name from `tabDoubleT WooCommerce Connection` where name = %s for update",
        name,
        pluck=True,
    )
    if not names:
        raise frappe.DoesNotExistError
    return frappe.get_doc(CONNECTION, names[0])


def _require_system_manager():
    if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
        frappe.throw(_("Only a System Manager can manage WooCommerce integrations."), frappe.PermissionError)


def _public_connection(doc):
    delivery_verified = bool(doc.enabled and doc.get("webhook_verified_at"))
    return {
        "name": doc.name,
        "connection_name": doc.connection_name,
        "store_url": doc.store_url,
        "enabled": bool(doc.enabled),
        "default_owner": doc.default_owner,
        "execution_user": doc.execution_user,
        "webhook_secret_configured": doc.has_webhook_secret(),
        "webhook_processing_ready": True,
        "delivery_base_url": doc.delivery_base_url,
        "rest_base_url": doc.rest_base_url,
        "rest_credentials_configured": doc.has_rest_credentials(),
        "catalog_default_category": doc.catalog_default_category,
        "webhook_url": f"{(doc.delivery_base_url or frappe.conf.get('host_name') or '').rstrip('/')}/api/method/doublet_crm.woocommerce.receive_webhook?{urlencode({'connection': doc.name})}" if (doc.delivery_base_url or frappe.conf.get("host_name")) else None,
        "delivery_verified": delivery_verified,
        "webhook_verified_at": doc.get("webhook_verified_at"),
        "rest_probe_status": doc.get("rest_probe_status") or ("Not checked" if doc.has_rest_credentials() else "Not configured"),
        "rest_probe_at": doc.get("rest_probe_at"),
        "rest_probe_error": doc.get("rest_probe_error"),
        "last_delivery_at": doc.last_delivery_at,
        "last_delivery_status": doc.last_delivery_status,
        "last_delivery_error": doc.last_delivery_error,
    }


@frappe.whitelist()
def list_connections():
    _require_system_manager()
    frappe.has_permission(CONNECTION, "read", throw=True)
    return [_public_connection(frappe.get_doc(CONNECTION, name)) for name in frappe.get_list(CONNECTION, pluck="name", order_by="creation asc")]


@frappe.whitelist(methods=["POST"])
def save_connection(connection_name, store_url, enabled=0, name=None, webhook_secret=None, default_owner=None, execution_user=None, delivery_base_url=None, rest_base_url=None, rest_consumer_key=None, rest_consumer_secret=None, catalog_default_category=None):
    _require_system_manager()
    if name:
        doc = frappe.get_doc(CONNECTION, name)
        doc.check_permission("write")
        if normalize_store_url(store_url) != doc.store_url:
            frappe.throw(_("Store URL is immutable. Disable this connection and create a new one for another store."), frappe.ValidationError)
    else:
        frappe.has_permission(CONNECTION, "create", throw=True)
        doc = frappe.new_doc(CONNECTION)
        doc.store_url = normalize_store_url(store_url)
        if frappe.db.exists(CONNECTION, {"store_url": doc.store_url}):
            frappe.throw(_("This WooCommerce store already has a connection. Re-enable or rotate that connection instead."), frappe.DuplicateEntryError)
    new_secret = None
    if doc.is_new() and not webhook_secret:
        new_secret = frappe.generate_hash(length=40)
        webhook_secret = new_secret
    doc.connection_name = connection_name
    doc.enabled = cint(enabled)
    doc.default_owner = default_owner
    doc.execution_user = execution_user
    doc.delivery_base_url = normalize_delivery_base_url(delivery_base_url)
    doc.rest_base_url = normalize_rest_base_url(rest_base_url)
    doc.catalog_default_category = catalog_default_category
    if webhook_secret:
        doc.webhook_secret = webhook_secret
    if rest_consumer_key:
        doc.rest_consumer_key = rest_consumer_key
    if rest_consumer_secret:
        doc.rest_consumer_secret = rest_consumer_secret
    if doc.enabled and not (doc.delivery_base_url or frappe.conf.get("host_name")):
        frappe.throw(_("Configure a trusted public CRM Delivery Base URL before enabling."), frappe.ValidationError)
    doc.save()
    result = _public_connection(doc)
    if new_secret:
        result["one_time_secret"] = new_secret
    return result


@frappe.whitelist(methods=["POST"])
def rotate_webhook_secret(name):
    _require_system_manager()
    doc = frappe.get_doc(CONNECTION, name)
    doc.check_permission("write")
    secret = frappe.generate_hash(length=40)
    doc.webhook_secret = secret
    doc.save()
    return {"connection": _public_connection(doc), "webhook_secret": secret}


@contextmanager
def _as_execution_user(user):
    original = frappe.session.user
    frappe.set_user(user)
    try:
        yield
    finally:
        frappe.set_user(original)


def _verify_signature(raw_body, secret, provided):
    expected = base64.b64encode(hmac.new(secret.encode(), raw_body, hashlib.sha256).digest()).decode()
    return bool(provided) and hmac.compare_digest(expected, provided)


def _is_activation_ping(raw_body, content_type):
    """Recognize only WooCommerce's unsigned form-encoded activation ping."""
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type != "application/x-www-form-urlencoded":
        return False
    try:
        values = parse_qs(
            raw_body.decode("ascii"),
            keep_blank_values=True,
            strict_parsing=True,
            max_num_fields=2,
        )
    except (UnicodeDecodeError, ValueError):
        return False
    if set(values) != {"webhook_id"} or len(values["webhook_id"]) != 1:
        return False
    webhook_id = values["webhook_id"][0]
    return bool(webhook_id) and len(webhook_id) <= 20 and webhook_id.isascii() and webhook_id.isdecimal() and not webhook_id.startswith("0")


def _object(value, label, *, required=False):
    if value is None and not required:
        return {}
    if not isinstance(value, dict):
        raise WooCommerceError("invalid_payload", _("{0} must be an object.").format(label), http_status=400)
    return value


def _object_list(value, label, *, required=False):
    if value is None and not required:
        return []
    if not isinstance(value, list) or (required and not value) or any(not isinstance(row, dict) for row in value):
        raise WooCommerceError("invalid_payload", _("{0} must be a list of objects.").format(label), http_status=400)
    return value


def _normalized_phone(value):
    value = str(value or "").strip()
    if not value:
        return None
    normalized = normalize_phone_number(value)
    if not normalized:
        raise WooCommerceError("invalid_phone", _("Billing phone is not valid."), needs_review=True)
    return normalized


def _party_snapshot(value, label):
    party = _object(value, label)
    first = str(party.get("first_name") or "").strip()
    last = str(party.get("last_name") or "").strip()
    address = ", ".join(
        str(party.get(key) or "").strip()
        for key in ("address_1", "address_2", "city", "state", "postcode", "country")
        if str(party.get(key) or "").strip()
    )
    return {
        "name": " ".join(part for part in (first, last) if part),
        "email": str(party.get("email") or "").strip().casefold(),
        "phone": _normalized_phone(party.get("phone")),
        "address": address,
    }


def _decimal(value, label, *, nonnegative=True):
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise WooCommerceError("invalid_money", _("{0} must be a decimal value.").format(label))
    if not parsed.is_finite() or (nonnegative and parsed < 0):
        raise WooCommerceError("invalid_money", _("{0} is outside the supported range.").format(label))
    return parsed


def _money(value, label, currency=None):
    parsed = _decimal(value, label)
    precision = get_currency_precision(currency or "USD")
    quantum = Decimal("1") if precision == 0 else Decimal("0.01")
    if parsed != parsed.quantize(quantum):
        raise WooCommerceError(
            "unsupported_rounding",
            _("{0} must be representable at {1} decimal places.").format(label, precision),
        )
    return parsed


def _positive_id(value, label, *, allow_zero=False):
    if isinstance(value, bool):
        raise WooCommerceError("invalid_identity", _("{0} must be an integer.").format(label))
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and value and value.isascii() and value.isdecimal():
        parsed = int(value)
    else:
        raise WooCommerceError("invalid_identity", _("{0} must be an integer.").format(label))
    if parsed < 0 or (parsed == 0 and not allow_zero):
        raise WooCommerceError("invalid_identity", _("{0} is invalid.").format(label))
    return parsed


def _normalized_email(payload):
    email = ((payload.get("billing") or {}).get("email") or "").strip().casefold()
    if not email or not validate_email_address(email):
        raise WooCommerceError("identity_invalid_email", _("A valid billing email is required for customer matching."), needs_review=True)
    return email


def _validate_payload(payload):
    if not isinstance(payload, dict):
        raise WooCommerceError("invalid_payload", _("Webhook payload must be a JSON object."), http_status=400)
    external_order_id = _positive_id(payload.get("id"), _("WooCommerce Order ID"))
    status = str(payload.get("status") or "").strip().lower()
    if not status or status in REJECTED_ORDER_STATUSES:
        raise WooCommerceError("unsupported_order_status", _("This WooCommerce order status is not supported."))
    currency = str(payload.get("currency") or "").strip().upper()
    if not currency:
        raise WooCommerceError("unsupported_currency", _("WooCommerce order currency is required."))
    try:
        currency = validate_currency_code(currency)
        base_currency = get_base_currency()
        if currency != base_currency:
            get_exchange_rate(currency, base_currency)
    except frappe.ValidationError as exc:
        raise WooCommerceError("unsupported_currency", str(exc))
    for field, label in (("total_tax", _("Tax")), ("shipping_total", _("Shipping")), ("shipping_tax", _("Shipping Tax"))):
        if _money(payload.get(field) or 0, label, currency) != 0:
            raise WooCommerceError("unsupported_charge", _("Tax, shipping, and fees must be zero for this MVP."))
    _object(payload.get("billing"), _("Billing"), required=True)
    _object(payload.get("shipping"), _("Shipping"))
    for fee in _object_list(payload.get("fee_lines"), _("Fee Lines")):
        if _money(fee.get("total") or 0, _("Fee"), currency) != 0 or _money(fee.get("total_tax") or 0, _("Fee Tax"), currency) != 0:
            raise WooCommerceError("unsupported_charge", _("Tax, shipping, and fees must be zero for this MVP."))
    _object_list(payload.get("line_items"), _("Line Items"), required=True)
    return external_order_id


def _minimal_retry_payload(payload, topic="order.created"):
    if not isinstance(payload, dict):
        raise WooCommerceError("invalid_payload", _("Retry payload must be an object."), retryable=False)
    if topic == "order.updated":
        base = {key: payload.get(key) for key in ("id", "status", "date_modified", "date_modified_gmt", "date_created", "date_created_gmt")}
        _positive_id(base.get("id"), _("WooCommerce Order ID"))
        if not str(base.get("status") or "").strip() or not _source_timestamp(base):
            raise WooCommerceError("invalid_payload", _("Order status retry payload is incomplete."), retryable=False)
        return base
    if topic != "order.created":
        raise WooCommerceError("unsupported_topic", _("WooCommerce webhook topic is not retryable."), retryable=False)
    billing = _object(payload.get("billing"), _("Billing"), required=True)
    shipping = _object(payload.get("shipping"), _("Shipping"))
    fees = _object_list(payload.get("fee_lines"), _("Fee Lines"))
    items = _object_list(payload.get("line_items"), _("Line Items"), required=True)
    base = {key: payload.get(key) for key in ("id", "status", "currency", "date_created", "date_created_gmt", "date_modified", "date_modified_gmt", "total", "discount_total", "total_tax", "shipping_total", "shipping_tax", "customer_id", "payment_method", "payment_method_title")}
    party_fields = ("email", "first_name", "last_name", "phone", "address_1", "address_2", "city", "state", "postcode", "country")
    base["billing"] = {key: billing.get(key) for key in party_fields}
    base["shipping"] = {key: shipping.get(key) for key in party_fields if key != "email"}
    base["fee_lines"] = [{key: fee.get(key) for key in ("total", "total_tax")} for fee in fees]
    base["line_items"] = [{key: row.get(key) for key in ("product_id", "variation_id", "sku", "quantity", "subtotal", "total", "subtotal_tax", "total_tax")} for row in items]
    encoded = json.dumps(base, separators=(",", ":"), ensure_ascii=False)
    if len(encoded.encode()) > MAX_RETRY_PAYLOAD_BYTES:
        raise WooCommerceError("retry_payload_too_large", _("Retry payload exceeds the protected retention limit."), retryable=False)
    return base


def _contact_matches(email):
    return frappe.db.sql("select name from `tabDoubleT Contact` where lower(trim(email)) = %s order by name for update", email, pluck=True)


def _new_contact(connection, payload, email):
    billing = payload.get("billing") or {}
    first_name = str(billing.get("first_name") or "").strip()
    if not first_name:
        raise WooCommerceError("identity_missing_name", _("Billing first name is required to create a Contact."), needs_review=True)
    frappe.has_permission(CONTACT, "create", throw=True)
    snapshot = _party_snapshot(billing, _("Billing"))
    contact = frappe.get_doc({
        "doctype": CONTACT, "first_name": first_name,
        "last_name": str(billing.get("last_name") or "").strip(), "email": email,
        "phone": snapshot["phone"], "address": snapshot["address"],
        "source": WOO_SOURCE if frappe.db.exists("DoubleT Lead Source", WOO_SOURCE) else None,
        "contact_owner": connection.default_owner,
    })
    contact.flags.allow_crm_owner_assignment = True
    contact.insert()
    return contact


def _resolve_contact(connection, payload, resolution=None):
    email = _normalized_email(payload)
    customer_id = _positive_id(payload.get("customer_id") or 0, _("WooCommerce Customer ID"), allow_zero=True)
    mapping_name = customer_identity_name(connection.name, customer_id) if customer_id else None
    if mapping_name and frappe.db.exists(CUSTOMER, mapping_name):
        mapping = frappe.get_doc(CUSTOMER, mapping_name, for_update=True)
        if not frappe.has_permission(CONTACT, "read", doc=mapping.contact):
            raise WooCommerceError("identity_review", _("Mapped customer is outside the integration scope."), needs_review=True)
        return frappe.get_doc(CONTACT, mapping.contact)
    matches = _contact_matches(email)
    if resolution:
        action = resolution.get("action")
        if action == "Link Contact":
            selected = resolution.get("selected_contact")
            if selected not in matches:
                raise WooCommerceError("identity_resolution_stale", _("The selected Contact is no longer an eligible candidate."), needs_review=True)
            contact = frappe.get_doc(CONTACT, selected)
            if not contact.has_permission("read"):
                raise WooCommerceError("identity_resolution_denied", _("The selected Contact is outside the integration scope."), needs_review=True)
            existing_mappings = frappe.get_all(CUSTOMER, filters={"connection": connection.name, "contact": contact.name}, pluck="external_customer_id")
            if customer_id and any(str(value) != str(customer_id) for value in existing_mappings):
                raise WooCommerceError("identity_mapping_conflict", _("The selected Contact already has a different WooCommerce identity."), needs_review=True, retryable=False)
            matches = [contact.name]
        elif action == "Keep Separate":
            contact = _new_contact(connection, payload, email)
            matches = []
        else:
            raise WooCommerceError("identity_resolution_invalid", _("Identity resolution action is invalid."), needs_review=True, retryable=False)
    if len(matches) > 1:
        raise WooCommerceError("identity_review", _("Multiple Contacts match the billing email."), needs_review=True)
    if matches:
        contact = frappe.get_doc(CONTACT, matches[0])
        if not contact.has_permission("read"):
            raise WooCommerceError("identity_review", _("Matching Contact is outside the integration scope."), needs_review=True)
        existing_mappings = frappe.get_all(
            CUSTOMER,
            filters={"connection": connection.name, "contact": contact.name},
            pluck="external_customer_id",
        )
        if customer_id and any(str(value) != str(customer_id) for value in existing_mappings):
            raise WooCommerceError("identity_review", _("Contact already has a different WooCommerce identity."), needs_review=True)
    elif not resolution or resolution.get("action") != "Keep Separate":
        contact = _new_contact(connection, payload, email)
    if mapping_name:
        mapping = frappe.get_doc({"doctype": CUSTOMER, "connection": connection.name, "external_customer_id": str(customer_id), "contact": contact.name, "normalized_email": email})
        mapping.flags.allow_woocommerce_write = True
        mapping.insert()
    return contact


def _order_items(payload, connection=None):
    order_currency = str(payload.get("currency") or "USD").strip().upper() or "USD"
    precision = get_currency_precision(order_currency)
    unit_quantum = Decimal("1") if precision == 0 else Decimal("0.01")
    items, expected_total, expected_discount = [], Decimal("0"), Decimal("0")
    for index, row in enumerate(payload.get("line_items") or [], start=1):
        sku = str(row.get("sku") or "").strip()
        products = [
            row.name for row in frappe.db.get_all(PRODUCT, filters={"sku": sku}, fields=["name", "sku"])
            if row.sku == sku
        ] if sku else []
        if len(products) != 1:
            raise WooCommerceError("missing_sku", _("A line item SKU is missing or ambiguous in CRM."))
        product = frappe.get_doc(PRODUCT, products[0])
        if not product.has_permission("read") or not product.is_sellable():
            raise WooCommerceError("missing_sku", _("A line item SKU is unavailable to this integration."))
        if connection and (row.get("product_id") is not None or row.get("variation_id") is not None):
            product_id = _positive_id(row.get("product_id"), _("WooCommerce Product ID"))
            variation_id = _positive_id(row.get("variation_id") or 0, _("WooCommerce Variation ID"), allow_zero=True)
            mapping_name = product_identity_name(connection.name, product_id, variation_id)
            mapping = frappe.db.get_value(
                "DoubleT WooCommerce Product",
                mapping_name,
                ["product", "source_sku"],
                as_dict=True,
            )
            product_mappings = frappe.get_all(
                "DoubleT WooCommerce Product",
                filters={"connection": connection.name, "product": product.name},
                pluck="name",
            )
            if mapping:
                if mapping.product != product.name or mapping.source_sku != sku:
                    raise WooCommerceError("product_mapping_conflict", _("WooCommerce product identity does not match the CRM SKU."), needs_review=True)
                if variation_id:
                    parent_product = frappe.db.get_value(
                        "DoubleT WooCommerce Product",
                        product_identity_name(connection.name, product_id, 0),
                        "product",
                    )
                    if not parent_product or product.product_kind != "Variant" or product.variant_of != parent_product:
                        raise WooCommerceError("product_mapping_conflict", _("WooCommerce variation does not match its CRM Product Template."), needs_review=True)
            elif product_mappings:
                raise WooCommerceError("product_mapping_conflict", _("CRM Product is mapped to a different WooCommerce identity."), needs_review=True)
        quantity = _decimal(row.get("quantity"), _("Line {0} Quantity").format(index), nonnegative=False)
        if quantity <= 0:
            raise WooCommerceError("invalid_quantity", _("Line item quantity must be positive."))
        subtotal = _money(row.get("subtotal"), _("Line {0} Subtotal").format(index), order_currency)
        total = _money(row.get("total"), _("Line {0} Total").format(index), order_currency)
        if total > subtotal:
            raise WooCommerceError("invalid_discount", _("Line total cannot exceed line subtotal."))
        if _money(row.get("subtotal_tax") or 0, _("Line Tax"), order_currency) or _money(row.get("total_tax") or 0, _("Line Tax"), order_currency):
            raise WooCommerceError("unsupported_charge", _("Tax, shipping, and fees must be zero for this MVP."))
        unit_price = subtotal / quantity
        if unit_price != unit_price.quantize(unit_quantum):
            raise WooCommerceError("unsupported_rounding", _("Line unit price cannot be represented exactly."))
        discount = subtotal - total
        items.append({"product": product.name, "quantity": str(quantity), "unit_price": str(unit_price), "discount_type": "Amount", "discount_percent": 0, "discount_amount": str(discount)})
        expected_total += total
        expected_discount += discount
    return items, expected_total, expected_discount


def _source_timestamp(payload):
    value = payload.get("date_modified_gmt") or payload.get("date_created_gmt") or payload.get("date_modified") or payload.get("date_created")
    if not value:
        return None
    try:
        return get_datetime(str(value).replace("Z", ""))
    except Exception:
        raise WooCommerceError("invalid_source_time", _("WooCommerce source timestamp is invalid."), needs_review=True)


def _create_order(connection, contact, payload):
    order_currency = validate_currency_code(str(payload.get("currency") or "USD").strip().upper())
    items, expected_total, expected_discount = _order_items(payload, connection)
    if _money(payload.get("total"), _("Order Total"), order_currency) != expected_total or _money(payload.get("discount_total") or 0, _("Order Discount"), order_currency) != expected_discount:
        raise WooCommerceError("total_mismatch", _("WooCommerce line totals do not match the order totals."))
    frappe.has_permission(ORDER, "create", throw=True)
    date_value = payload.get("date_created_gmt") or payload.get("date_created") or nowdate()
    billing = _party_snapshot(payload.get("billing"), _("Billing"))
    shipping = _party_snapshot(payload.get("shipping"), _("Shipping"))
    order = frappe.get_doc({
        "doctype": ORDER,
        "status": "Draft",
        "order_date": getdate(str(date_value)[:10]),
        "customer_type": "PERSONAL",
        "contact": contact.name,
        "currency": order_currency,
        "order_source": "WooCommerce",
        "source": WOO_SOURCE if frappe.db.exists("DoubleT Lead Source", WOO_SOURCE) else None,
        "utm_source": "woocommerce",
        "utm_medium": "ecommerce",
        "woocommerce_connection": connection.name,
        "external_order_id": str(payload["id"]),
        "source_order_status": str(payload.get("status") or "").strip().lower(),
        "source_order_updated_at": _source_timestamp(payload),
        "billing_name": billing["name"],
        "billing_email": billing["email"],
        "billing_phone": billing["phone"],
        "billing_address": billing["address"],
        "shipping_name": shipping["name"],
        "shipping_phone": shipping["phone"],
        "shipping_address": shipping["address"],
        "payment_method_code": str(payload.get("payment_method") or "").strip(),
        "payment_method_title": str(payload.get("payment_method_title") or "").strip(),
        "items": items,
        "notes": _("Created from verified WooCommerce order."),
    })
    order.flags.allow_woocommerce_write = True
    order.insert()
    if Decimal(str(order.total)) != expected_total or Decimal(str(order.total_discount)) != expected_discount:
        raise WooCommerceError("total_mismatch", _("CRM Order totals do not match the WooCommerce snapshot."))
    return order


def _snapshot_matches_order(order, payload):
    connection = frappe.get_doc(CONNECTION, order.woocommerce_connection) if order.woocommerce_connection else None
    items, expected_total, expected_discount = _order_items(payload, connection)
    if Decimal(str(order.total)) != expected_total or Decimal(str(order.total_discount)) != expected_discount:
        return False
    if len(order.items or []) != len(items):
        return False
    fields = ("product", "quantity", "unit_price", "discount_type", "discount_percent", "discount_amount")
    for current, incoming in zip(order.items, items):
        for field in fields:
            current_value = current.get(field)
            incoming_value = incoming.get(field)
            if field in {"quantity", "unit_price", "discount_percent", "discount_amount"}:
                if Decimal(str(current_value or 0)) != Decimal(str(incoming_value or 0)):
                    return False
            elif (current_value or "") != (incoming_value or ""):
                return False
    return True


@frappe.whitelist(methods=["POST"])
def reconcile_order_metadata(connection, external_order_id):
    """Backfill only missing provenance/party metadata on a mapped legacy Order."""
    _require_system_manager()
    connection_doc = _get_connection_for_update(connection)
    connection_doc.check_permission("write")
    _validate_runtime_connection(connection_doc)
    order_id = _positive_id(external_order_id, _("WooCommerce Order ID"))
    link_name = order_identity_name(connection_doc.name, order_id)
    if not frappe.db.exists(ORDER_LINK, link_name):
        frappe.throw(_("WooCommerce Order has no CRM mapping."), frappe.ValidationError)
    link = frappe.get_doc(ORDER_LINK, link_name, for_update=True)
    order = frappe.get_doc(ORDER, link.order, for_update=True)
    from doublet_crm.woocommerce_catalog import get_order

    payload = get_order(connection_doc, order_id)
    _validate_payload(payload)
    if not _snapshot_matches_order(order, payload):
        frappe.throw(_("WooCommerce order does not match the immutable CRM financial snapshot."), frappe.ValidationError)
    if order.contact != link.contact:
        frappe.throw(_("WooCommerce mapping no longer matches the immutable CRM customer."), frappe.ValidationError)
    if order.order_source == "WooCommerce":
        if order.woocommerce_connection != connection_doc.name or str(order.external_order_id) != str(order_id):
            frappe.throw(_("Order already belongs to a different WooCommerce identity."), frappe.ValidationError)
        metadata_updated = False
    elif order.order_source == "Manual" and not order.woocommerce_connection and not order.external_order_id:
        billing = _party_snapshot(payload.get("billing"), _("Billing"))
        shipping = _party_snapshot(payload.get("shipping"), _("Shipping"))
        values = {
            "order_source": "WooCommerce",
            "woocommerce_connection": connection_doc.name,
            "external_order_id": str(order_id),
            "billing_name": billing["name"],
            "billing_email": billing["email"],
            "billing_phone": billing["phone"],
            "billing_address": billing["address"],
            "shipping_name": shipping["name"],
            "shipping_phone": shipping["phone"],
            "shipping_address": shipping["address"],
            "payment_method_code": str(payload.get("payment_method") or "").strip(),
            "payment_method_title": str(payload.get("payment_method_title") or "").strip(),
        }
        for field, value in values.items():
            if field in {"order_source", "woocommerce_connection", "external_order_id"} or order.get(field) in (None, ""):
                order.set(field, value)
        order.flags.allow_woocommerce_reconcile = True
        order.save()
        metadata_updated = True
    else:
        frappe.throw(_("Only a mapped legacy Order with empty WooCommerce provenance can be reconciled."), frappe.ValidationError)
    with _as_execution_user(connection_doc.execution_user):
        status_result = _update_order_status(connection_doc, payload)
    return {
        "order": order.name,
        "external_order_id": str(order_id),
        "metadata_updated": metadata_updated,
        "status_duplicate": bool(status_result["duplicate"]),
    }


def _validate_runtime_connection(connection):
    if not connection.enabled:
        raise WooCommerceError("connection_disabled", _("WooCommerce connection is disabled."), http_status=403, retryable=False)
    try:
        connection.validate_runtime_users()
    except Exception:
        raise WooCommerceError("connection_not_ready", _("WooCommerce execution user or owner is no longer valid."), http_status=403, retryable=False)


def _update_order_status(connection, payload):
    if not isinstance(payload, dict):
        raise WooCommerceError("invalid_payload", _("Webhook payload must be a JSON object."), http_status=400)
    external_order_id = _positive_id(payload.get("id"), _("WooCommerce Order ID"))
    status = str(payload.get("status") or "").strip().lower()
    if not status:
        raise WooCommerceError("invalid_source_status", _("WooCommerce source status is required."), needs_review=True)
    link_name = order_identity_name(connection.name, external_order_id)
    if not frappe.db.exists(ORDER_LINK, link_name):
        raise WooCommerceError("missing_order_mapping", _("WooCommerce Order has no CRM mapping."), needs_review=True)
    link = frappe.get_doc(ORDER_LINK, link_name, for_update=True)
    order = frappe.get_doc(ORDER, link.order, for_update=True)
    incoming_at = _source_timestamp(payload)
    if not incoming_at:
        raise WooCommerceError("invalid_source_time", _("WooCommerce update timestamp is required."), needs_review=True)
    current_at = get_datetime(order.source_order_updated_at) if order.source_order_updated_at else None
    if current_at and incoming_at < current_at:
        return {"duplicate": True, "contact": link.contact, "order": link.order, "external_order_id": str(external_order_id)}
    if current_at and incoming_at == current_at:
        if order.source_order_status != status:
            raise WooCommerceError("source_status_conflict", _("Equal source timestamps contain different statuses."), needs_review=True)
        return {"duplicate": True, "contact": link.contact, "order": link.order, "external_order_id": str(external_order_id)}
    order.source_order_status = status
    order.source_order_updated_at = incoming_at
    order.flags.allow_source_status_update = True
    order.save()
    return {"duplicate": False, "contact": link.contact, "order": link.order, "external_order_id": str(external_order_id)}


def _reconcile_pending_updates(connection, external_order_id):
    names = frappe.get_all(
        LOG,
        filters={
            "connection": connection.name,
            "external_order_id": str(external_order_id),
            "topic": "order.updated",
            "status": ["in", ["Failed", "Needs Review"]],
            "error_code": "missing_order_mapping",
        },
        pluck="name",
        order_by="first_received_at asc, creation asc",
    )
    reconciled = 0
    for name in names:
        log = frappe.get_doc(LOG, name, for_update=True)
        deadline = min(
            get_datetime(log.retry_expires_at) if log.retry_expires_at else now_datetime(),
            get_datetime(log.retry_deadline) if log.retry_deadline else now_datetime(),
        )
        if not log.retry_expires_at or not log.retry_deadline or now_datetime() > deadline:
            continue
        raw = log.get_password("retry_payload", raise_exception=False)
        if not raw:
            continue
        try:
            payload = json.loads(raw)
            result = _update_order_status(connection, payload)
            _record_log(connection, log.delivery_id, log.topic, payload, result=result, log_name=log.name)
            reconciled += 1
        except (WooCommerceError, TypeError, json.JSONDecodeError):
            # Equal-time conflicts and malformed retained data stay visible for review.
            continue
    return reconciled


def _process_payload(connection_name, payload, topic="order.created", connection_doc=None, resolution=None):
    savepoint = "woocommerce_order_processing"
    frappe.db.savepoint(savepoint)
    try:
        connection = connection_doc or _get_connection_for_update(connection_name)
        _validate_runtime_connection(connection)
        if topic == "order.updated":
            return _update_order_status(connection, payload)
        if topic != "order.created":
            raise WooCommerceError("unsupported_topic", _("WooCommerce webhook topic is not supported."), retryable=False)
        external_order_id = _validate_payload(payload)
        link_name = order_identity_name(connection.name, external_order_id)
        if frappe.db.exists(ORDER_LINK, link_name):
            link = frappe.get_doc(ORDER_LINK, link_name)
            return {"duplicate": True, "contact": link.contact, "order": link.order, "external_order_id": str(external_order_id)}
        contact = _resolve_contact(connection, payload, resolution=resolution)
        order = _create_order(connection, contact, payload)
        link = frappe.get_doc({"doctype": ORDER_LINK, "connection": connection.name, "external_order_id": str(external_order_id), "contact": contact.name, "order": order.name})
        link.flags.allow_woocommerce_write = True
        link.insert()
        reconciled_updates = _reconcile_pending_updates(connection, external_order_id)
        return {"duplicate": False, "contact": contact.name, "order": order.name, "external_order_id": str(external_order_id), "reconciled_updates": reconciled_updates}
    except Exception:
        frappe.db.rollback(save_point=savepoint)
        raise
    finally:
        frappe.db.release_savepoint(savepoint)


def _payload_fingerprint(topic, payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(f"{topic}\x1f{encoded}".encode()).hexdigest()


def _record_log(connection, delivery_id, topic, payload, *, result=None, error=None, log_name=None):
    external_order_id = str(payload.get("id") or "") if isinstance(payload, dict) else ""
    existing = frappe.db.get_value(LOG, {"connection": connection.name, "delivery_id": delivery_id}, "name") if delivery_id and not log_name else None
    doc = frappe.get_doc(LOG, log_name or existing, for_update=True) if (log_name or existing) else frappe.new_doc(LOG)
    fingerprint = _payload_fingerprint(topic, payload)
    if not doc.is_new() and (
        doc.topic != topic
        or (not log_name and doc.payload_fingerprint and doc.payload_fingerprint != fingerprint)
    ):
        raise WooCommerceError("delivery_conflict", _("Delivery ID was already used for a different event."), http_status=409, retryable=False)
    if doc.is_new():
        doc.first_received_at = now()
        doc.retry_deadline = add_to_date(now_datetime(), days=RETRY_DAYS, as_datetime=True)
        doc.payload_fingerprint = fingerprint
    doc.update({"connection": connection.name, "delivery_id": delivery_id[:140], "topic": topic[:140], "external_order_id": external_order_id[:140], "last_attempt_at": now()})
    if result:
        doc.update({"status": "Success", "error_code": None, "error_message": None, "contact": result["contact"], "order": result["order"], "retry_payload": None, "retry_expires_at": None})
    else:
        doc.update({"status": "Needs Review" if error.needs_review else "Failed", "error_code": error.code[:140], "error_message": error.safe_message[:500]})
        if error.retryable and isinstance(payload, dict):
            try:
                retry_payload = json.dumps(_minimal_retry_payload(payload, topic), separators=(",", ":"), ensure_ascii=False)
            except WooCommerceError:
                retry_payload = None
            if retry_payload:
                if doc.is_new() or doc.retry_expires_at:
                    doc.retry_payload = retry_payload
                    doc.retry_expires_at = doc.retry_deadline
            else:
                doc.retry_payload = None
                doc.retry_expires_at = None
        else:
            doc.retry_payload = None
            doc.retry_expires_at = None
    if log_name:
        doc.retry_count = cint(doc.retry_count) + 1
    doc.flags.allow_woocommerce_write = True
    doc.save() if not doc.is_new() else doc.insert()
    return doc


def _set_delivery_state(connection, status, error=None):
    values = {"last_delivery_at": now(), "last_delivery_status": status, "last_delivery_error": error.safe_message[:500] if error else None}
    if status == "Success":
        values["webhook_verified_at"] = now()
    frappe.db.set_value(CONNECTION, connection.name, values, update_modified=False)


def _response(payload, status):
    frappe.response["http_status_code"] = status
    return payload


@frappe.whitelist(allow_guest=True, methods=["POST"])
def receive_webhook(connection=None):
    # Frappe's JSON request parser does not always merge query-string values
    # into whitelisted method arguments. WooCommerce owns the JSON body, so
    # keep the durable connection namespace in the webhook URL query.
    connection = connection or frappe.request.args.get("connection")
    if not connection:
        return _response({"accepted": False, "code": "invalid_connection"}, 404)
    raw_body = frappe.request.get_data(cache=True) or b""
    if len(raw_body) > MAX_PAYLOAD_BYTES:
        return _response({"accepted": False, "code": "payload_too_large"}, 413)
    topic = (frappe.get_request_header("X-WC-Webhook-Topic") or "").strip()
    delivery_id = (frappe.get_request_header("X-WC-Webhook-Delivery-ID") or "").strip()
    signature = (frappe.get_request_header("X-WC-Webhook-Signature") or "").strip()

    # Lock before the final credential/user read. Rotation or disable either
    # completes first, or waits until this delivery and its evidence finish.
    try:
        connection_doc = _get_connection_for_update(connection)
    except frappe.DoesNotExistError:
        return _response({"accepted": False, "code": "invalid_connection"}, 404)
    if not connection_doc.enabled or not connection_doc.execution_user:
        return _response({"accepted": False, "code": "connection_disabled"}, 403)
    secret = connection_doc.get_password("webhook_secret", raise_exception=False)
    if not topic and not signature and _is_activation_ping(raw_body, frappe.request.content_type):
        return _response({"accepted": True, "ping": True}, 200)
    if not secret or not _verify_signature(raw_body, secret, signature):
        return _response({"accepted": False, "code": "invalid_signature"}, 401)
    if topic not in {"order.created", "order.updated"}:
        return _response({"accepted": False, "code": "unsupported_topic"}, 422)
    try:
        payload = json.loads(raw_body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _response({"accepted": False, "code": "invalid_json"}, 400)
    if delivery_id:
        existing_name = frappe.db.get_value(LOG, {"connection": connection_doc.name, "delivery_id": delivery_id}, "name")
        if existing_name:
            existing = frappe.get_doc(LOG, existing_name, for_update=True)
            fingerprint = _payload_fingerprint(topic, payload)
            if existing.topic != topic or (existing.payload_fingerprint and existing.payload_fingerprint != fingerprint):
                return _response({"accepted": False, "code": "delivery_conflict"}, 409)
            if existing.status == "Success":
                return _response({"accepted": True, "duplicate": True}, 200)
    execution_user = connection_doc.execution_user
    with _as_execution_user(execution_user):
        savepoint = "woocommerce_delivery"
        frappe.db.savepoint(savepoint)
        try:
            result = _process_payload(connection_doc.name, payload, topic=topic, connection_doc=connection_doc)
            _record_log(connection_doc, delivery_id, topic, payload, result=result)
            _set_delivery_state(connection_doc, "Success")
            return _response({"accepted": True, "duplicate": result["duplicate"]}, 200)
        except WooCommerceError as error:
            frappe.db.rollback(save_point=savepoint)
            _record_log(connection_doc, delivery_id, topic, payload, error=error)
            _set_delivery_state(connection_doc, "Failed", error)
            return _response({"accepted": False, "code": error.code}, error.http_status)
        except Exception:
            frappe.db.rollback(save_point=savepoint)
            error = WooCommerceError("processing_failed", _("WooCommerce order processing failed."), http_status=500)
            _record_log(connection_doc, delivery_id, topic, payload, error=error)
            _set_delivery_state(connection_doc, "Failed", error)
            return _response({"accepted": False, "code": error.code}, 500)
        finally:
            frappe.db.release_savepoint(savepoint)


@frappe.whitelist()
def list_logs(connection, limit_start=0, limit_page_length=20, status=None, topic=None, external_order_id=None):
    _require_system_manager()
    frappe.get_doc(CONNECTION, connection).check_permission("read")
    filters = {"connection": connection}
    if status in {"Success", "Failed", "Needs Review"}:
        filters["status"] = status
    if topic in {"order.created", "order.updated"}:
        filters["topic"] = topic
    if external_order_id:
        filters["external_order_id"] = str(external_order_id)[:30]
    rows = frappe.get_list(LOG, filters=filters, fields=["name", "delivery_id", "topic", "external_order_id", "status", "error_code", "error_message", "contact", "order", "retry_count", "last_attempt_at", "retry_expires_at", "retry_deadline"], order_by="last_attempt_at desc", limit_start=max(0, cint(limit_start)), limit_page_length=min(100, max(1, cint(limit_page_length) or 20)))
    for row in rows:
        doc = frappe.get_doc(LOG, row.name)
        has_payload = bool(doc.get_password("retry_payload", raise_exception=False))
        unexpired = bool(doc.retry_expires_at and doc.retry_deadline and now_datetime() <= min(get_datetime(doc.retry_expires_at), get_datetime(doc.retry_deadline)))
        supported = doc.topic in {"order.created", "order.updated"}
        has_resolution = bool(frappe.db.exists(RESOLUTION, {"log": doc.name}))
        if row.order:
            if not frappe.db.exists(ORDER, row.order):
                row.order = None
                row.order_deleted = True
            elif not frappe.has_permission(ORDER, "read", doc=row.order):
                row.order = None
        row.can_resolve = bool(doc.status == "Needs Review" and doc.error_code == "identity_review" and has_payload and unexpired and not has_resolution)
        row.can_retry = bool(doc.status in {"Failed", "Needs Review"} and supported and has_payload and unexpired and (doc.error_code != "identity_review" or has_resolution))
    return rows


@frappe.whitelist()
def get_identity_review(name):
    _require_system_manager()
    log = frappe.get_doc(LOG, name)
    log.check_permission("read")
    if log.status != "Needs Review" or log.error_code != "identity_review":
        frappe.throw(_("This delivery is not an unresolved customer identity review."), frappe.ValidationError)
    raw = log.get_password("retry_payload", raise_exception=False)
    if not raw or not log.retry_expires_at or not log.retry_deadline or now_datetime() > min(get_datetime(log.retry_expires_at), get_datetime(log.retry_deadline)):
        frappe.throw(_("The protected review payload is unavailable or expired."), frappe.ValidationError)
    payload = json.loads(raw)
    email = _normalized_email(payload)
    customer_id = _positive_id(payload.get("customer_id") or 0, _("WooCommerce Customer ID"), allow_zero=True)
    connection = frappe.get_doc(CONNECTION, log.connection)
    connection.check_permission("read")
    _validate_runtime_connection(connection)
    # Permission-scoped queries under both principals; never return hidden rows.
    candidate_names = frappe.db.sql("select name from `tabDoubleT Contact` where lower(trim(email)) = %s order by name", email, pluck=True)
    candidates = frappe.get_list(CONTACT, filters={"name": ["in", candidate_names]}, fields=["name", "first_name", "last_name", "email"], order_by="name asc", limit_page_length=100) if candidate_names else []
    with _as_execution_user(connection.execution_user):
        candidates = [row for row in candidates if frappe.has_permission(CONTACT, "read", doc=row.name)]
        can_keep_separate = bool(frappe.has_permission(CONTACT, "create"))
    if customer_id:
        candidates = [row for row in candidates if not any(
            str(value) != str(customer_id) for value in frappe.get_all(CUSTOMER,
                filters={"connection": connection.name, "contact": row.name}, pluck="external_customer_id"))]
    return {"log": log.name, "delivery_id": log.delivery_id, "external_customer_id": str(customer_id), "normalized_email": email, "candidates": candidates, "can_keep_separate": can_keep_separate, "candidate_limit": 100}


@frappe.whitelist(methods=["POST"])
def save_identity_resolution(name, action, reason, selected_contact=None):
    _require_system_manager()
    reason = str(reason or "").strip()
    if not reason or len(reason) > 500:
        frappe.throw(_("A resolution reason of at most 500 characters is required."), frappe.ValidationError)
    connection_name = frappe.db.get_value(LOG, name, "connection")
    if not connection_name:
        frappe.throw(_("Delivery log does not exist."), frappe.DoesNotExistError)
    _get_connection_for_update(connection_name)
    log = frappe.get_doc(LOG, name, for_update=True)
    review = get_identity_review(log.name)
    if frappe.db.exists(RESOLUTION, {"log": log.name}):
        frappe.throw(_("This delivery already has an identity resolution."), frappe.ValidationError)
    if action not in {"Link Contact", "Keep Separate"}:
        frappe.throw(_("Choose Link Contact or Keep Separate."), frappe.ValidationError)
    candidate_names = {row.name for row in review["candidates"]}
    if review["external_customer_id"] != "0" and frappe.db.exists(CUSTOMER, customer_identity_name(connection_name, review["external_customer_id"])):
        frappe.throw(_("An existing registered customer mapping cannot be replaced by a manual resolution."), frappe.ValidationError)
    if action == "Link Contact":
        if selected_contact not in candidate_names:
            frappe.throw(_("Select one of the permission-scoped candidate Contacts."), frappe.ValidationError)
        if review["external_customer_id"] != "0":
            existing = frappe.get_all(CUSTOMER, filters={"connection": connection_name, "contact": selected_contact}, pluck="external_customer_id")
            if any(str(value) != review["external_customer_id"] for value in existing):
                frappe.throw(_("The selected Contact already has a different WooCommerce identity."), frappe.ValidationError)
    else:
        if not review["can_keep_separate"]:
            frappe.throw(_("The execution user cannot create Contacts."), frappe.PermissionError)
        selected_contact = None
    resolution = frappe.get_doc({
        "doctype": RESOLUTION, "log": log.name, "connection": connection_name,
        "delivery_id": log.delivery_id, "external_customer_id": review["external_customer_id"],
        "action": action, "candidate_contact": selected_contact, "selected_contact": selected_contact,
        "reason": reason, "decided_by": frappe.session.user, "decided_at": now(), "result": "Pending retry",
    })
    resolution.flags.allow_woocommerce_write = True
    resolution.insert()
    return {"name": resolution.name, "action": resolution.action, "selected_contact": resolution.selected_contact, "result": resolution.result}


@frappe.whitelist(methods=["POST"])
def retry_log(name):
    _require_system_manager()
    connection_name = frappe.db.get_value(LOG, name, "connection")
    if not connection_name:
        frappe.throw(_("Delivery log does not exist."), frappe.DoesNotExistError)
    connection = _get_connection_for_update(connection_name)
    _validate_runtime_connection(connection)
    log = frappe.get_doc(LOG, name, for_update=True)
    log.check_permission("write")
    if log.status not in {"Failed", "Needs Review"} or log.topic not in {"order.created", "order.updated"}:
        frappe.throw(_("Only eligible failed order events can be retried."), frappe.ValidationError)
    if not log.retry_expires_at or not log.retry_deadline or now_datetime() > min(get_datetime(log.retry_expires_at), get_datetime(log.retry_deadline)):
        log.retry_payload = None
        log.retry_expires_at = None
        log.status = "Failed"
        log.error_code = "retry_expired"
        log.error_message = _("Retry payload has expired.")
        log.flags.allow_woocommerce_write = True
        log.save()
        return {"name": log.name, "status": log.status, "error_code": log.error_code, "contact": log.contact, "order": log.order}
    raw = log.get_password("retry_payload", raise_exception=False)
    if not raw:
        frappe.throw(_("This delivery has no retry payload."), frappe.ValidationError)
    try:
        payload = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        frappe.throw(_("Stored retry payload is invalid."), frappe.ValidationError)
    resolution = frappe.db.get_value(RESOLUTION, {"log": log.name}, ["name", "action", "selected_contact"], as_dict=True)
    if log.error_code == "identity_review" and not resolution:
        frappe.throw(_("Resolve the customer identity before retrying this delivery."), frappe.ValidationError)
    if resolution and resolution.action == "Link Contact" and not frappe.has_permission(CONTACT, "read", doc=resolution.selected_contact):
        frappe.throw(_("The selected Contact is no longer readable by the reviewer."), frappe.PermissionError)
    with _as_execution_user(connection.execution_user):
        savepoint = "woocommerce_retry"
        frappe.db.savepoint(savepoint)
        try:
            result = _process_payload(connection.name, payload, topic=log.topic, connection_doc=connection, resolution=resolution)
            updated = _record_log(connection, log.delivery_id, log.topic, payload, result=result, log_name=log.name)
            if resolution:
                frappe.db.set_value(RESOLUTION, resolution.name, "result", f"Success: {result.get('contact') or ''}", update_modified=False)
        except WooCommerceError as error:
            frappe.db.rollback(save_point=savepoint)
            updated = _record_log(connection, log.delivery_id, log.topic, payload, error=error, log_name=log.name)
            if resolution:
                frappe.db.set_value(RESOLUTION, resolution.name, "result", f"Failed: {error.code}", update_modified=False)
        except Exception:
            frappe.db.rollback(save_point=savepoint)
            error = WooCommerceError("processing_failed", _("WooCommerce order processing failed."), http_status=500)
            updated = _record_log(connection, log.delivery_id, log.topic, payload, error=error, log_name=log.name)
            if resolution:
                frappe.db.set_value(RESOLUTION, resolution.name, "result", "Failed: processing_failed", update_modified=False)
        finally:
            frappe.db.release_savepoint(savepoint)
    return {"name": updated.name, "status": updated.status, "error_code": updated.error_code, "contact": updated.contact, "order": updated.order}


def purge_expired_retry_payloads():
    for name in frappe.get_all(LOG, filters={"retry_expires_at": ["<", now()]}, pluck="name"):
        log = frappe.get_doc(LOG, name, for_update=True)
        log.retry_payload = None
        log.retry_expires_at = None
        log.flags.allow_woocommerce_write = True
        log.save()


@frappe.whitelist()
def setup_defaults():
    _require_system_manager()
    from doublet_crm.api import get_assignment_users
    users = [row for row in get_assignment_users()[1] if row.name not in {"Administrator", "Guest"}]
    execution = [row for row in users if "WooCommerce Integration" in row.roles and set(row.roles) & {"Sales User", "Sales Manager"}]
    return {"delivery_base_url": normalize_delivery_base_url(frappe.conf.get("host_name")),
            "owners": [{"name": row.name, "label": row.full_name or row.name} for row in users],
            "execution_users": [{"name": row.name, "label": row.full_name or row.name} for row in execution]}
