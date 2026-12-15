"""Bounded, administrator-triggered WooCommerce REST catalog import."""

import ipaddress
import json
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit, urlunsplit

import frappe
import requests
from frappe import _
from frappe.utils import now

from doublet_crm.currency import convert_amount, get_base_currency, get_currency_precision, round_money, validate_currency_code
from oauthlib.oauth1 import Client as OAuthClient
from oauthlib.oauth1 import SIGNATURE_HMAC_SHA256, SIGNATURE_TYPE_QUERY

from doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.doublet_woocommerce_connection import (
    is_local_http_allowed,
    normalize_rest_base_url,
    normalize_store_url,
)
from doublet_crm.doublet_crm.doctype.doublet_woocommerce_product.doublet_woocommerce_product import product_identity_name
from doublet_crm.woocommerce import CONNECTION, PRODUCT, _require_system_manager


MAPPING = "DoubleT WooCommerce Product"
MAX_PRODUCTS = 100
MAX_VARIATIONS_PER_PRODUCT = 100
MAX_REST_RESPONSE_BYTES = 1_000_000
REST_CHUNK_BYTES = 64 * 1024


def _api_url(base, path):
    return f"{base.rstrip('/')}/wp-json/wc/v3/{path.lstrip('/')}"


def _safe_transport_host(base):
    hostname = urlsplit(base).hostname or ""
    if hostname.casefold() == "localhost":
        frappe.throw(_("REST transport cannot target localhost from the CRM runtime."), frappe.ValidationError)
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return
    if address.is_loopback or address.is_link_local or address.is_multicast or address.is_unspecified:
        frappe.throw(_("REST transport target is not allowed."), frappe.ValidationError)


def _rest_targets(connection, path):
    canonical_base = normalize_store_url(connection.store_url)
    explicit_transport = bool(connection.rest_base_url)
    transport_base = normalize_rest_base_url(connection.rest_base_url) if explicit_transport else canonical_base
    canonical = _api_url(canonical_base, path)
    transport = _api_url(transport_base, path)
    parsed_transport = urlsplit(transport_base)
    _safe_transport_host(transport_base)
    if parsed_transport.scheme == "http":
        if not explicit_transport:
            frappe.throw(_("HTTP REST access requires an explicit approved QA transport origin."), frappe.ValidationError)
        if not is_local_http_allowed():
            frappe.throw(_("HTTP REST access is allowed only on an approved QA site."), frappe.ValidationError)
    elif parsed_transport.scheme != "https":
        frappe.throw(_("REST transport must use HTTP or HTTPS."), frappe.ValidationError)
    if not is_local_http_allowed():
        if urlsplit(transport_base).hostname != urlsplit(canonical_base).hostname:
            frappe.throw(_("REST transport host must match Store URL outside an approved QA site."), frappe.ValidationError)
    return canonical, transport, parsed_transport.scheme


def _oauth_transport_url(canonical_url, transport_url, params, key, secret, method="GET"):
    prepared = requests.Request(method, canonical_url, params=params or {}).prepare()
    client = OAuthClient(
        key,
        client_secret=secret,
        signature_method=SIGNATURE_HMAC_SHA256,
        signature_type=SIGNATURE_TYPE_QUERY,
    )
    signed_uri, _, _ = client.sign(prepared.url, http_method=method)
    signed = urlsplit(signed_uri)
    target = urlsplit(transport_url)
    return urlunsplit((target.scheme, target.netloc, target.path, signed.query, ""))


def _read_response(response):
    content_length = response.headers.get("Content-Length")
    if content_length and content_length.isdecimal() and int(content_length) > MAX_REST_RESPONSE_BYTES:
        frappe.throw(_("WooCommerce REST response exceeds the bounded size limit."), frappe.ValidationError)
    body = bytearray()
    for chunk in response.iter_content(chunk_size=REST_CHUNK_BYTES):
        if not chunk:
            continue
        body.extend(chunk)
        if len(body) > MAX_REST_RESPONSE_BYTES:
            frappe.throw(_("WooCommerce REST response exceeds the bounded size limit."), frappe.ValidationError)
    try:
        return json.loads(bytes(body).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        frappe.throw(_("WooCommerce REST response is not valid JSON."), frappe.ValidationError)


def _rest_get_json(connection, path, params=None):
    key = connection.get_password("rest_consumer_key", raise_exception=False)
    secret = connection.get_password("rest_consumer_secret", raise_exception=False)
    if not key or not secret:
        frappe.throw(_("Configure both read-only WooCommerce REST credentials first."), frappe.ValidationError)
    canonical_url, transport_url, scheme = _rest_targets(connection, path)
    request_url = transport_url
    auth = None
    if scheme == "https":
        auth = (key, secret)
    else:
        request_url = _oauth_transport_url(canonical_url, transport_url, params, key, secret)
        params = None
    response = None
    try:
        response = requests.get(
            request_url,
            params=params or {}, auth=auth, timeout=(3, 10), stream=True,
            allow_redirects=False, verify=True, headers={"Accept": "application/json"},
        )
        if 300 <= response.status_code < 400:
            frappe.throw(_("WooCommerce REST redirects are not allowed."), frappe.ValidationError)
        if response.status_code == 401:
            frappe.throw(_("WooCommerce REST authentication failed (HTTP 401)."), frappe.ValidationError)
        if response.status_code == 403:
            frappe.throw(_("WooCommerce REST credential lacks permission (HTTP 403)."), frappe.ValidationError)
        if response.status_code < 200 or response.status_code >= 300:
            frappe.throw(_("WooCommerce REST returned an unexpected HTTP status."), frappe.ValidationError)
        return _read_response(response)
    except requests.Timeout:
        frappe.throw(_("WooCommerce REST request timed out."), frappe.ValidationError)
    except requests.RequestException:
        frappe.throw(_("WooCommerce REST network request failed."), frappe.ValidationError)
    finally:
        if response is not None:
            response.close()


def _rest_get(connection, path, params=None):
    data = _rest_get_json(connection, path, params)
    if not isinstance(data, list):
        frappe.throw(_("WooCommerce REST catalog response is invalid."), frappe.ValidationError)
    return data


def _rest_write_json(connection, method, path, body=None):
    if method not in {"PUT", "POST"}:
        frappe.throw(_("Unsupported WooCommerce REST write method."), frappe.ValidationError)
    key = connection.get_password("rest_consumer_key", raise_exception=False)
    secret = connection.get_password("rest_consumer_secret", raise_exception=False)
    if not key or not secret:
        frappe.throw(_("Configure WooCommerce REST Read/Write credentials first."), frappe.ValidationError)
    canonical_url, transport_url, scheme = _rest_targets(connection, path)
    request_url = transport_url
    auth = None
    if scheme == "https":
        auth = (key, secret)
    else:
        request_url = _oauth_transport_url(canonical_url, transport_url, None, key, secret, method=method)
    sender = requests.put if method == "PUT" else requests.post
    response = None
    try:
        response = sender(
            request_url,
            json=body or {},
            auth=auth,
            timeout=(3, 10),
            stream=True,
            allow_redirects=False,
            verify=True,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        if 300 <= response.status_code < 400:
            frappe.throw(_("WooCommerce REST redirects are not allowed."), frappe.ValidationError)
        if response.status_code in {401, 403}:
            frappe.throw(
                _("WooCommerce REST write failed (HTTP {0}). Ensure the REST key has Read/Write permission.").format(
                    response.status_code
                ),
                frappe.ValidationError,
            )
        if response.status_code == 404:
            frappe.throw(_("WooCommerce product was not found on the store (HTTP 404)."), frappe.ValidationError)
        if response.status_code < 200 or response.status_code >= 300:
            frappe.throw(_("WooCommerce REST returned an unexpected HTTP status."), frappe.ValidationError)
        return _read_response(response)
    except requests.Timeout:
        frappe.throw(_("WooCommerce REST request timed out."), frappe.ValidationError)
    except requests.RequestException:
        frappe.throw(_("WooCommerce REST network request failed."), frappe.ValidationError)
    finally:
        if response is not None:
            response.close()


def get_order(connection, external_order_id):
    order_id = _positive_source_id(external_order_id, _("WooCommerce Order ID"))
    data = _rest_get_json(connection, f"orders/{order_id}")
    if not isinstance(data, dict) or data.get("id") != order_id:
        frappe.throw(_("WooCommerce REST order response is invalid."), frappe.ValidationError)
    return data


def _positive_source_id(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        frappe.throw(_("{0} must be a positive integer.").format(label), frappe.ValidationError)
    return value


def _parse_optional_woo_price(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not parsed.is_finite() or parsed < 0:
        return None
    return parsed.quantize(Decimal("0.01"))


def _price_status(crm_price, woo_price, *, expected_kind):
    if expected_kind == "Template":
        return None
    if woo_price is None:
        return "woo_missing"
    crm_decimal = _parse_optional_woo_price(crm_price)
    if crm_decimal is None:
        return None
    woo_decimal = _parse_optional_woo_price(woo_price)
    if woo_decimal is None:
        return "woo_missing"
    return "in_sync" if crm_decimal == woo_decimal else "crm_differs"


def _source_row(connection, product, variation=None, *, woo_currency=None):
    variation = variation or {}
    product_id = _positive_source_id(product.get("id"), _("WooCommerce Product ID"))
    variation_id = _positive_source_id(variation.get("id"), _("WooCommerce Variation ID")) if variation else 0
    source_type = "variation" if variation else str(product.get("type") or "").lower()
    sku = str((variation or product).get("sku") or "").strip()
    name = str(product.get("name") or "").strip()
    if variation:
        options = [str(row.get("option") or "").strip() for row in variation.get("attributes") or [] if isinstance(row, dict)]
        if options:
            name = f"{name} — {' / '.join(options)}"
    identity = product_identity_name(connection.name, product_id, variation_id)
    mapping = frappe.db.get_value(MAPPING, identity, ["product"], as_dict=True)
    matches = [row for row in frappe.get_all(PRODUCT, filters={"sku": sku}, fields=["name", "sku", "product_kind", "variant_of", "price", "currency", "image"]) if row.sku == sku] if sku else []
    expected_kind = "Variant" if variation else ("Template" if source_type == "variable" else "Standard")
    action, reason, crm_product = "create", None, None
    if source_type not in {"simple", "variable", "variation"}:
        action, reason = "review", _("Only simple products, variable templates and variations are supported.")
    elif not sku:
        action, reason = "review", _("Add a SKU in WooCommerce Product data (and each variation), save it, then refresh Preview.")
    elif mapping:
        crm_product = frappe.db.get_value(PRODUCT, mapping.product, ["name", "sku", "product_kind", "variant_of", "price", "currency", "image"], as_dict=True)
        if not crm_product:
            action, reason = "review", _("The durable catalog mapping points to a missing CRM Product.")
        else:
            action = "update"
    elif len(matches) == 1:
        crm_product = matches[0]
        action = "match"
    elif len(matches) > 1:
        action, reason = "review", _("SKU matches more than one CRM Product.")
    if crm_product:
        if crm_product.product_kind != expected_kind:
            action, reason = "review", _("CRM Product kind does not match the WooCommerce source type.")
        elif crm_product.sku != sku:
            action, reason = "review", _("Mapped WooCommerce SKU differs from the immutable CRM SKU.")
        elif variation:
            parent_product = frappe.db.get_value(MAPPING, product_identity_name(connection.name, product_id, 0), "product")
            if parent_product and crm_product.variant_of != parent_product:
                action, reason = "review", _("CRM Variant belongs to a different Product Template.")
    attributes = []
    if variation:
        raw_attributes = variation.get("attributes")
        if not isinstance(raw_attributes, list) or not raw_attributes:
            action, reason = "review", _("A variation requires source attributes.")
        else:
            for attribute in raw_attributes:
                if not isinstance(attribute, dict) or not str(attribute.get("name") or "").strip() or not str(attribute.get("option") or "").strip():
                    action, reason = "review", _("Variation attributes are invalid.")
                    break
                attributes.append({"attribute_name": str(attribute["name"]).strip(), "attribute_value": str(attribute["option"]).strip()})
    image = variation.get("image") if variation else None
    if not isinstance(image, dict) or not image.get("src"):
        images = product.get("images") or []
        image = images[0] if isinstance(images, list) and images and isinstance(images[0], dict) else {}
    woo_curr = woo_currency or get_base_currency()
    woo_decimal = None if expected_kind == "Template" else _parse_optional_woo_price((variation or product).get("regular_price"))
    woo_price = float(woo_decimal) if woo_decimal is not None else None
    crm_price = crm_product.price if crm_product else None
    crm_curr = (crm_product.get("currency") if crm_product else None) or get_base_currency()
    compared_crm = crm_price
    if crm_price is not None and woo_price is not None and expected_kind != "Template":
        converted_crm, _r = convert_amount(crm_price, crm_curr, woo_curr)
        compared_crm = float(converted_crm)
    return {
        "_image_source": str(image.get("src") or ""),
        "crm_price": crm_price,
        "crm_currency": crm_curr,
        "woo_price": woo_price,
        "woo_currency": woo_curr,
        "price_status": _price_status(compared_crm, woo_price, expected_kind=expected_kind),
        "crm_image": crm_product.image if crm_product and str(crm_product.image or "").startswith(("/files/", "/private/files/")) else None,
        "image_available": bool(image.get("src")),
        "external_product_id": product_id,
        "external_variation_id": variation_id,
        "source_type": source_type,
        "source_name": name,
        "source_sku": sku,
        "description": str(product.get("short_description") or product.get("description") or "").strip()[:500],
        "attributes": attributes,
        "action": action,
        "reason": reason,
        "crm_product": crm_product.name if crm_product else None,
        "expected_kind": expected_kind,
    }


def _catalog_rows(connection):
    products = _rest_get(connection, "products", {"per_page": MAX_PRODUCTS, "page": 1, "orderby": "id", "order": "asc"})
    if len(products) >= MAX_PRODUCTS and _rest_get(connection, "products", {"per_page": 1, "page": MAX_PRODUCTS + 1, "orderby": "id", "order": "asc"}):
        frappe.throw(_("WooCommerce catalog exceeds the bounded preview limit."), frappe.ValidationError)
    woo_currency = _get_woo_store_currency(connection)
    rows = []
    for product in products:
        if not isinstance(product, dict):
            frappe.throw(_("WooCommerce catalog contains an invalid product."), frappe.ValidationError)
        source_type = str(product.get("type") or "").lower()
        if source_type in {"simple", "variable"}:
            rows.append(_source_row(connection, product, woo_currency=woo_currency))
        if source_type == "variable":
            variations = _rest_get(connection, f"products/{product.get('id')}/variations", {"per_page": MAX_VARIATIONS_PER_PRODUCT, "page": 1})
            if len(variations) >= MAX_VARIATIONS_PER_PRODUCT and _rest_get(connection, f"products/{product.get('id')}/variations", {"per_page": 1, "page": MAX_VARIATIONS_PER_PRODUCT + 1}):
                frappe.throw(_("A WooCommerce product exceeds the bounded variation limit."), frappe.ValidationError)
            rows.extend(_source_row(connection, product, variation, woo_currency=woo_currency) for variation in variations)
    return rows


@frappe.whitelist()
def preview_catalog(connection):
    _require_system_manager()
    doc = frappe.get_doc(CONNECTION, connection)
    doc.check_permission("read")
    return [{key: value for key, value in row.items() if not key.startswith("_")} for row in _catalog_rows(doc)]


def _price(value, currency=None):
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        frappe.throw(_("Initial price must be a non-negative number."), frappe.ValidationError)
    precision = get_currency_precision(currency)
    quantum = Decimal("1") if precision == 0 else Decimal("0.01")
    if not parsed.is_finite() or parsed < 0 or parsed != parsed.quantize(quantum):
        frappe.throw(
            _("Initial price must be a non-negative amount with at most {0} decimals.").format(precision),
            frappe.ValidationError,
        )
    return parsed


def _save_mapping(connection, row, product_name):
    identity = product_identity_name(connection.name, row["external_product_id"], row["external_variation_id"])
    mapping = frappe.get_doc(MAPPING, identity) if frappe.db.exists(MAPPING, identity) else frappe.new_doc(MAPPING)
    if mapping.is_new():
        mapping.update({"connection": connection.name, "external_product_id": str(row["external_product_id"]), "external_variation_id": str(row["external_variation_id"]), "product": product_name})
    mapping.update({"source_type": row["source_type"], "source_name": row["source_name"], "source_sku": row["source_sku"], "last_synced_at": now()})
    mapping.flags.allow_woocommerce_write = True
    mapping.insert() if mapping.is_new() else mapping.save()


@frappe.whitelist(methods=["POST"])
def apply_catalog(connection, decisions):
    _require_system_manager()
    connection_doc = frappe.get_doc(CONNECTION, connection, for_update=True)
    connection_doc.check_permission("write")
    if isinstance(decisions, str):
        decisions = frappe.parse_json(decisions)
    if not isinstance(decisions, list) or not decisions:
        frappe.throw(_("Select at least one catalog row."), frappe.ValidationError)
    requested = {}
    for decision in decisions:
        if not isinstance(decision, dict):
            frappe.throw(_("Catalog decisions must be objects."), frappe.ValidationError)
        product_id = _positive_source_id(decision.get("external_product_id"), _("WooCommerce Product ID"))
        variation_value = decision.get("external_variation_id") or 0
        if isinstance(variation_value, bool) or not isinstance(variation_value, int) or variation_value < 0:
            frappe.throw(_("WooCommerce Variation ID must be a non-negative integer."), frappe.ValidationError)
        if (product_id, variation_value) in requested:
            frappe.throw(_("Catalog decisions cannot contain duplicate source identities."), frappe.ValidationError)
        requested[(product_id, variation_value)] = decision
    fresh = {(row["external_product_id"], row["external_variation_id"]): row for row in _catalog_rows(connection_doc)}
    results = []
    savepoint = "woocommerce_catalog_sync"
    frappe.db.savepoint(savepoint)
    try:
        ordered_keys = sorted(requested, key=lambda key: (key[0], 1 if key[1] else 0))
        for key in ordered_keys:
            decision = requested[key]
            row = fresh.get(key)
            if not row or row["action"] == "review":
                frappe.throw(_("A selected catalog row is no longer eligible; refresh the preview."), frappe.ValidationError)
            if row["source_type"] == "variation":
                parent_identity = product_identity_name(connection_doc.name, row["external_product_id"], 0)
                parent_product = frappe.db.get_value(MAPPING, parent_identity, "product")
                if not parent_product:
                    frappe.throw(_("Sync the variable Product template before its variations."), frappe.ValidationError)
            else:
                parent_product = None
            product_name = row["crm_product"]
            price_updated = False
            if product_name:
                product = frappe.get_doc(PRODUCT, product_name, for_update=True)
                if row["source_type"] == "variation" and product.variant_of != parent_product:
                    frappe.throw(_("CRM Variant belongs to a different Product Template."), frappe.ValidationError)
                product.product_name = row["source_name"]
                product.description = row["description"]
                if bool(decision.get("update_price")) and row["source_type"] != "variable":
                    if row.get("woo_price") is None:
                        frappe.throw(
                            _("WooCommerce product {0} has no valid regular_price to pull.").format(row["source_sku"]),
                            frappe.ValidationError,
                        )
                    woo_curr = row.get("woo_currency") or get_base_currency()
                    prod_curr = product.get("currency") or get_base_currency()
                    pulled, _rate = convert_amount(row["woo_price"], woo_curr, prod_curr)
                    product.price = float(pulled)
                    price_updated = True
                product.save()
            else:
                if not connection_doc.catalog_default_category or not frappe.db.exists("DoubleT Product Category", connection_doc.catalog_default_category):
                    frappe.throw(_("Choose an existing Catalog Default Category before creating Products."), frappe.ValidationError)
                target_curr = get_base_currency()
                price = Decimal("0") if row["source_type"] == "variable" else _price(decision.get("initial_price"), target_curr)
                product = frappe.get_doc({
                    "doctype": PRODUCT,
                    "currency": target_curr,
                    "product_name": row["source_name"],
                    "sku": row["source_sku"],
                    "product_kind": row["expected_kind"],
                    "variant_of": parent_product,
                    "variant_attributes": row["attributes"],
                    "category": connection_doc.catalog_default_category,
                    "price": str(price),
                    "description": row["description"],
                    "is_active": 1,
                }).insert()
                product_name = product.name
            _save_mapping(connection_doc, row, product_name)
            results.append({
                "external_product_id": key[0],
                "external_variation_id": key[1],
                "product": product_name,
                "action": row["action"],
                "price": product.price,
                "woo_price": row.get("woo_price"),
                "price_status": _price_status(product.price, row.get("woo_price"), expected_kind=row["expected_kind"]),
                "price_updated": price_updated,
            })
    except Exception:
        frappe.db.rollback(save_point=savepoint)
        raise
    finally:
        frappe.db.release_savepoint(savepoint)
    # Product phase is atomic. Only now fetch/attach images, one isolated savepoint
    # per row. Media failures never claim a product rollback or lose a valid mapping.
    from doublet_crm.woocommerce_media import sync_image
    media_cache = {}
    for result in results:
        row = fresh[(result["external_product_id"], result["external_variation_id"])]
        result["warning"] = sync_image(connection_doc, row, frappe.get_doc(PRODUCT, result["product"]), cache=media_cache)
    return results


@frappe.whitelist(methods=["POST"])
def probe_rest(connection):
    _require_system_manager()
    doc = frappe.get_doc(CONNECTION, connection, for_update=True)
    doc.check_permission("write")
    if not doc.has_rest_credentials():
        return {"status": "Not configured", "checked_at": None, "error": None}
    error = None
    try:
        _rest_get(doc, "products", {"per_page": 1, "page": 1})
        status = "Reachable"
    except (frappe.ValidationError, requests.RequestException) as exc:
        # The R07 client already strips response bodies/URLs; fixed public text
        # also avoids leaking unexpected third-party exception details.
        status = "Failed"
        safe_errors = {
            "authentication failed": _("REST authentication failed (401). Check the Read key and secret."),
            "lacks permission": _("REST permission denied (403). Use a WooCommerce Read key."),
            "timed out": _("REST request timed out. Check network and transport settings."),
            "network request failed": _("REST network request failed. Check Store URL and transport settings."),
            "redirects are not allowed": _("REST redirects are not allowed. Configure the final Store URL."),
        }
        error = next((message for key, message in safe_errors.items() if key in str(exc)),
                     _("REST check failed. Check Read credentials, Store URL and Advanced transport settings."))
    checked_at = now()
    frappe.db.set_value(CONNECTION, doc.name, {"rest_probe_status": status, "rest_probe_at": checked_at, "rest_probe_error": error}, update_modified=False)
    return {"status": status, "checked_at": checked_at, "error": error}


def _woo_product_path(external_product_id, external_variation_id=0):
    try:
        pid = _positive_source_id(int(external_product_id), _("WooCommerce Product ID"))
        vid = int(external_variation_id or 0)
    except (TypeError, ValueError):
        frappe.throw(_("Invalid WooCommerce product mapping identity."), frappe.ValidationError)
    if vid < 0:
        frappe.throw(_("WooCommerce Variation ID must be a non-negative integer."), frappe.ValidationError)
    return pid, vid, (f"products/{pid}/variations/{vid}" if vid > 0 else f"products/{pid}")


def _get_woo_store_currency(connection_doc):
    setting = _rest_get_json(connection_doc, "settings/general/woocommerce_currency")
    currency = str((setting or {}).get("value") or "").strip().upper() if isinstance(setting, dict) else ""
    if not currency:
        frappe.throw(_("Could not determine WooCommerce store currency."), frappe.ValidationError)
    return validate_currency_code(currency)


@frappe.whitelist()
def get_price_status(product, connection=None):
    _require_system_manager()
    product_doc = frappe.get_doc(PRODUCT, product)
    product_doc.check_permission("read")
    crm_currency = product_doc.get("currency") or get_base_currency()
    crm_price = float(product_doc.price or 0)
    if product_doc.product_kind == "Template":
        return {"mapped": False, "product": product_doc.name, "sku": product_doc.sku, "crm_currency": crm_currency, "crm_price": crm_price, "connections": []}
    filters = {"product": product_doc.name}
    if connection:
        filters["connection"] = connection
    mappings = frappe.get_all(
        MAPPING,
        filters=filters,
        fields=["name", "connection", "external_product_id", "external_variation_id", "source_type", "source_sku", "last_synced_at"],
        order_by="creation asc",
    )
    if not mappings:
        return {"mapped": False, "product": product_doc.name, "sku": product_doc.sku, "crm_currency": crm_currency, "crm_price": crm_price, "connections": []}
    rows = []
    for mapping in mappings:
        conn_doc = frappe.get_doc(CONNECTION, mapping.connection)
        conn_doc.check_permission("read")
        pid, vid, woo_path = _woo_product_path(mapping.external_product_id, mapping.external_variation_id)
        entry = {
            "connection": conn_doc.name,
            "connection_name": conn_doc.connection_name,
            "store_url": conn_doc.store_url,
            "enabled": bool(conn_doc.enabled),
            "rest_credentials_configured": conn_doc.has_rest_credentials(),
            "external_product_id": pid,
            "external_variation_id": vid,
            "source_type": mapping.source_type,
            "source_sku": mapping.source_sku,
            "last_synced_at": mapping.last_synced_at,
            "crm_currency": crm_currency,
            "crm_price": crm_price,
            "woo_currency": None,
            "converted_crm_price": crm_price,
            "woo_price": None,
            "price_status": "woo_missing",
            "sku_matches": False,
            "error": None,
        }
        if not conn_doc.has_rest_credentials():
            entry["error"] = _("REST credentials are not configured on this connection.")
            rows.append(entry)
            continue
        try:
            woo_currency = _get_woo_store_currency(conn_doc)
            entry["woo_currency"] = woo_currency
            converted_crm, _rate = convert_amount(crm_price, crm_currency, woo_currency)
            entry["converted_crm_price"] = float(converted_crm)
            woo_item = _rest_get_json(conn_doc, woo_path)
            if not isinstance(woo_item, dict):
                frappe.throw(_("WooCommerce product response is invalid."), frappe.ValidationError)
            woo_sku = str(woo_item.get("sku") or "").strip()
            woo_decimal = _parse_optional_woo_price(woo_item.get("regular_price"))
            woo_price = float(woo_decimal) if woo_decimal is not None else None
            entry["woo_price"] = woo_price
            entry["sku_matches"] = woo_sku == product_doc.sku
            entry["price_status"] = _price_status(converted_crm, woo_price, expected_kind=product_doc.product_kind)
            if not entry["sku_matches"]:
                entry["error"] = _("WooCommerce SKU ({0}) does not match CRM SKU ({1}).").format(
                    woo_sku or _("empty"), product_doc.sku
                )
        except (frappe.ValidationError, requests.RequestException) as exc:
            entry["error"] = str(exc)
        rows.append(entry)
    return {"mapped": True, "product": product_doc.name, "sku": product_doc.sku, "crm_currency": crm_currency, "crm_price": crm_price, "connections": rows}


@frappe.whitelist(methods=["POST"])
def push_price(connection, product):
    _require_system_manager()
    connection_doc = frappe.get_doc(CONNECTION, connection)
    connection_doc.check_permission("write")
    product_doc = frappe.get_doc(PRODUCT, product)
    product_doc.check_permission("read")
    if product_doc.product_kind == "Template":
        frappe.throw(_("Product Templates cannot be pushed to WooCommerce."), frappe.ValidationError)
    mapping_name = frappe.db.get_value(MAPPING, {"connection": connection_doc.name, "product": product_doc.name}, "name")
    if not mapping_name:
        frappe.throw(
            _("Product {0} is not mapped to this WooCommerce connection yet. Sync or match it in Catalog first.").format(
                product_doc.name
            ),
            frappe.ValidationError,
        )
    mapping = frappe.get_doc(MAPPING, mapping_name)
    pid, vid, woo_path = _woo_product_path(mapping.external_product_id, mapping.external_variation_id)
    woo_currency = _get_woo_store_currency(connection_doc)
    woo_item = _rest_get_json(connection_doc, woo_path)
    if not isinstance(woo_item, dict):
        frappe.throw(_("WooCommerce product response is invalid."), frappe.ValidationError)
    woo_sku = str(woo_item.get("sku") or "").strip()
    if woo_sku != product_doc.sku:
        frappe.throw(
            _("WooCommerce SKU ({0}) does not match CRM SKU ({1}). Refresh Catalog preview to review.").format(
                woo_sku or _("empty"), product_doc.sku
            ),
            frappe.ValidationError,
        )
    crm_currency = product_doc.get("currency") or get_base_currency()
    target_amount, _rate = convert_amount(product_doc.price or 0, crm_currency, woo_currency)
    precision = get_currency_precision(woo_currency)
    regular_price = f"{int(target_amount)}" if precision == 0 else f"{target_amount:.2f}"
    updated = _rest_write_json(connection_doc, "PUT", woo_path, {"regular_price": regular_price})
    if not isinstance(updated, dict):
        frappe.throw(_("WooCommerce REST update response is invalid."), frappe.ValidationError)
    mapping.last_synced_at = now()
    mapping.flags.allow_woocommerce_write = True
    mapping.save()
    confirmed_price = _parse_optional_woo_price(updated.get("regular_price"))
    final_woo = float(confirmed_price) if confirmed_price is not None else float(regular_price)
    return {
        "connection": connection_doc.name,
        "product": product_doc.name,
        "sku": product_doc.sku,
        "crm_currency": crm_currency,
        "woo_currency": woo_currency,
        "regular_price": float(regular_price),
        "crm_price": float(product_doc.price or 0),
        "converted_crm_price": float(regular_price),
        "woo_price": final_woo,
        "price_status": _price_status(regular_price, final_woo, expected_kind=product_doc.product_kind),
        "sale_price": str(updated.get("sale_price") if "sale_price" in updated else (woo_item.get("sale_price") or "")),
    }
