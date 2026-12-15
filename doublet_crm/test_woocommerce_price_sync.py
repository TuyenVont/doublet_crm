import json
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import frappe
import requests
from frappe.tests.utils import FrappeTestCase

from doublet_crm import woocommerce_catalog as catalog


class TestWooCommercePriceSync(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.tag = frappe.generate_hash(length=8)
        self.category = frappe.get_doc({
            "doctype": "DoubleT Product Category",
            "category_name": f"Woo Price {self.tag}",
        }).insert()
        self.simple = frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": "Price Simple",
            "sku": f"PSIMPLE-{self.tag}",
            "product_kind": "Standard",
            "category": self.category.name,
            "price": 45,
            "currency": "USD",
            "is_active": 1,
        }).insert()
        self.template = frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": "Price Template",
            "sku": f"PPLAN-{self.tag}",
            "product_kind": "Template",
            "category": self.category.name,
            "price": 0,
            "is_active": 1,
        }).insert()
        self.variant = frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": "Price Variant",
            "sku": f"PVAR-{self.tag}",
            "product_kind": "Variant",
            "variant_of": self.template.name,
            "variant_attributes": [{"attribute_name": "Tier", "attribute_value": "Pro"}],
            "category": self.category.name,
            "price": 120,
            "currency": "USD",
            "is_active": 1,
        }).insert()
        self.connection = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection",
            "connection_name": f"PriceSync {self.tag}",
            "store_url": f"https://pricesync-{self.tag}.example.invalid",
            "rest_consumer_key": "ck_rw_test_value",
            "rest_consumer_secret": "cs_rw_test_value",
            "catalog_default_category": self.category.name,
        }).insert()
        self.sales_user = self._ensure_sales_user()

    def _ensure_sales_user(self):
        email = f"b12-ps-{self.tag.lower()}@example.com"
        if not frappe.db.exists("User", email):
            frappe.get_doc({
                "doctype": "User",
                "email": email,
                "first_name": "Sales",
                "last_name": "PriceSync",
                "send_welcome_email": 0,
                "roles": [{"role": "Sales User"}],
            }).insert(ignore_permissions=True)
        return email

    @staticmethod
    def _mock_response(data, status=200):
        payload = json.dumps(data).encode()
        resp = SimpleNamespace(
            status_code=status,
            headers={"Content-Length": str(len(payload))},
            iter_content=lambda chunk_size: iter([payload]),
            closed=False,
        )
        resp.close = lambda: setattr(resp, "closed", True)
        return resp

    def _map_product(self, product_doc, ext_id, ext_var_id=0, source_type="simple"):
        mapping = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Product",
            "connection": self.connection.name,
            "external_product_id": str(ext_id),
            "external_variation_id": str(ext_var_id),
            "product": product_doc.name,
            "source_type": source_type,
            "source_name": product_doc.product_name,
            "source_sku": product_doc.sku,
        })
        mapping.flags.allow_woocommerce_write = True
        mapping.insert()
        return mapping

    def test_preview_reports_price_status_and_pull_price_uses_fresh_server_price(self):
        products = [
            {"id": 101, "type": "simple", "name": "Price Simple", "sku": self.simple.sku, "regular_price": "80.00"},
            {"id": 201, "type": "variable", "name": "Price Template", "sku": self.template.sku, "regular_price": ""},
        ]
        variations = [
            {"id": 202, "sku": self.variant.sku, "regular_price": "120.00", "attributes": [{"name": "Tier", "option": "Pro"}]},
        ]
        self._map_product(self.simple, 101, 0, "simple")
        self._map_product(self.template, 201, 0, "variable")
        self._map_product(self.variant, 201, 202, "variation")

        def fake_get(conn, path, params=None):
            return variations if "variations" in path else products

        with (
            patch.object(catalog, "_rest_get", side_effect=fake_get),
            patch.object(catalog, "_get_woo_store_currency", return_value="USD"),
        ):
            preview = catalog.preview_catalog(self.connection.name)

        by_id = {(r["external_product_id"], r["external_variation_id"]): r for r in preview}
        self.assertEqual(by_id[(101, 0)]["woo_price"], 80.0)
        self.assertEqual(by_id[(101, 0)]["price_status"], "crm_differs")
        self.assertIsNone(by_id[(201, 0)]["price_status"])
        self.assertEqual(by_id[(201, 202)]["woo_price"], 120.0)
        self.assertEqual(by_id[(201, 202)]["price_status"], "in_sync")

        # Default apply_catalog preserves CRM price (45.00), ignoring client price field
        with (
            patch.object(catalog, "_rest_get", side_effect=fake_get),
            patch.object(catalog, "_get_woo_store_currency", return_value="USD"),
        ):
            res_keep = catalog.apply_catalog(self.connection.name, [
                {"external_product_id": 101, "external_variation_id": 0, "update_price": False, "initial_price": "999.00"},
            ])
        self.simple.reload()
        self.assertEqual(self.simple.price, 45.0)
        self.assertFalse(res_keep[0]["price_updated"])

        # Explicit update_price=True pulls server fresh woo_price (80.00), NOT client 999.00
        with (
            patch.object(catalog, "_rest_get", side_effect=fake_get),
            patch.object(catalog, "_get_woo_store_currency", return_value="USD"),
        ):
            res_pull = catalog.apply_catalog(self.connection.name, [
                {"external_product_id": 101, "external_variation_id": 0, "update_price": True, "initial_price": "999.00"},
            ])
        self.simple.reload()
        self.assertEqual(self.simple.price, 80.0)
        self.assertTrue(res_pull[0]["price_updated"])
        self.assertEqual(res_pull[0]["price_status"], "in_sync")

    def test_push_price_simple_and_variation_only_put_regular_price(self):
        self._map_product(self.simple, 101, 0, "simple")
        self._map_product(self.template, 201, 0, "variable")
        self._map_product(self.variant, 201, 202, "variation")

        def fake_get_json(conn, path, params=None):
            if path == "settings/general/woocommerce_currency":
                return {"id": "woocommerce_currency", "value": "USD"}
            if path == "products/101":
                return {"id": 101, "sku": self.simple.sku, "regular_price": "80.00", "sale_price": "70.00"}
            if path == "products/201/variations/202":
                return {"id": 202, "sku": self.variant.sku, "regular_price": "99.00", "sale_price": ""}
            raise AssertionError(f"Unexpected GET {path}")

        put_calls = []

        def fake_put(url, **kwargs):
            put_calls.append((url, kwargs))
            return self._mock_response({"id": 101, "regular_price": kwargs["json"]["regular_price"], "sale_price": "70.00"})

        with patch.object(catalog, "_rest_get_json", side_effect=fake_get_json), patch.object(catalog.requests, "put", side_effect=fake_put):
            res_simple = catalog.push_price(self.connection.name, self.simple.name)
            res_var = catalog.push_price(self.connection.name, self.variant.name)

        self.assertEqual(len(put_calls), 2)
        self.assertTrue(put_calls[0][0].endswith("/wp-json/wc/v3/products/101"))
        self.assertEqual(put_calls[0][1]["json"], {"regular_price": "45.00"})
        self.assertEqual(res_simple["sale_price"], "70.00")
        self.assertEqual(res_simple["price_status"], "in_sync")

        self.assertTrue(put_calls[1][0].endswith("/wp-json/wc/v3/products/201/variations/202"))
        self.assertEqual(put_calls[1][1]["json"], {"regular_price": "120.00"})
        self.assertEqual(res_var["price_status"], "in_sync")

        # Template cannot be pushed
        with self.assertRaises(frappe.ValidationError):
            catalog.push_price(self.connection.name, self.template.name)

    def test_push_price_oauth1_signs_put_on_qa_http(self):
        connection = frappe._dict(
            name=self.connection.name,
            store_url="http://localhost:8081",
            rest_base_url="http://wordpress-demo-web",
            get_password=lambda field, raise_exception=False: {
                "rest_consumer_key": "ck_rw_test_value",
                "rest_consumer_secret": "cs_rw_test_value",
            }[field],
        )
        resp = self._mock_response({"id": 27, "regular_price": "45.00"})
        with patch.object(catalog.requests, "put", return_value=resp) as mock_put, patch.object(catalog, "_oauth_transport_url", wraps=catalog._oauth_transport_url) as signer:
            catalog._rest_write_json(connection, "PUT", "products/27", {"regular_price": "45.00"})
        self.assertEqual(signer.call_args.kwargs.get("method"), "PUT")
        req_url = mock_put.call_args.args[0]
        query = parse_qs(urlsplit(req_url).query)
        self.assertEqual(query["oauth_consumer_key"], ["ck_rw_test_value"])
        self.assertEqual(query["oauth_signature_method"], ["HMAC-SHA256"])
        self.assertNotIn("cs_rw_test_value", req_url)
        self.assertIsNone(mock_put.call_args.kwargs["auth"])
        self.assertTrue(resp.closed)

    def test_push_price_errors_readonly_404_offline_sku_mismatch_non_usd(self):
        self._map_product(self.simple, 101, 0, "simple")

        # 1. Multi-currency store converts USD product price to VND
        def fake_vnd_get(conn, path, params=None):
            if "woocommerce_currency" in path:
                return {"id": "woocommerce_currency", "value": "VND"}
            return {"id": 101, "sku": self.simple.sku, "regular_price": "1000000"}

        with (
            patch.object(catalog, "_rest_get_json", side_effect=fake_vnd_get),
            patch.object(catalog.requests, "put", return_value=self._mock_response({"id": 101, "sku": self.simple.sku, "regular_price": "1125000"})) as mock_put_vnd,
        ):
            res_vnd = catalog.push_price(self.connection.name, self.simple.name)
        self.assertEqual(mock_put_vnd.call_args.kwargs["json"], {"regular_price": "1125000"})
        self.assertEqual(res_vnd["woo_currency"], "VND")

        # 2. SKU mismatch rejected before PUT
        def fake_sku_mismatch(conn, path, params=None):
            if "woocommerce_currency" in path:
                return {"value": "USD"}
            return {"id": 101, "sku": "OTHER-SKU", "regular_price": "80.00"}

        with patch.object(catalog, "_rest_get_json", side_effect=fake_sku_mismatch):
            with self.assertRaises(frappe.ValidationError) as ctx:
                catalog.push_price(self.connection.name, self.simple.name)
        self.assertIn("does not match", str(ctx.exception))

        def fake_ok_get(conn, path, params=None):
            if "woocommerce_currency" in path:
                return {"value": "USD"}
            return {"id": 101, "sku": self.simple.sku, "regular_price": "80.00"}

        # 3. 401/403 Read-only key message
        for code in (401, 403):
            with patch.object(catalog, "_rest_get_json", side_effect=fake_ok_get), patch.object(catalog.requests, "put", return_value=self._mock_response({}, status=code)):
                with self.assertRaises(frappe.ValidationError) as ctx:
                    catalog.push_price(self.connection.name, self.simple.name)
            self.assertIn("Read/Write", str(ctx.exception))

        # 4. 404 product missing on Woo
        with patch.object(catalog, "_rest_get_json", side_effect=fake_ok_get), patch.object(catalog.requests, "put", return_value=self._mock_response({}, status=404)):
            with self.assertRaises(frappe.ValidationError) as ctx:
                catalog.push_price(self.connection.name, self.simple.name)
        self.assertIn("404", str(ctx.exception))

        # 5. Offline / RequestException
        with patch.object(catalog, "_rest_get_json", side_effect=fake_ok_get), patch.object(catalog.requests, "put", side_effect=requests.Timeout("timed out")):
            with self.assertRaises(frappe.ValidationError) as ctx:
                catalog.push_price(self.connection.name, self.simple.name)
        self.assertIn("timed out", str(ctx.exception))

    def test_rbac_blocks_sales_user_and_guest(self):
        self._map_product(self.simple, 101, 0, "simple")
        for user in (self.sales_user, "Guest"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                catalog.get_price_status(self.simple.name, self.connection.name)
            with self.assertRaises(frappe.PermissionError):
                catalog.push_price(self.connection.name, self.simple.name)
        frappe.set_user("Administrator")
