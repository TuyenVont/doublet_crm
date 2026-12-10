import json
from unittest.mock import patch
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm import woocommerce_catalog as catalog
from doublet_crm.woocommerce import WooCommerceError, _order_items


class TestWooCommerceCatalog(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.tag = frappe.generate_hash(length=8)
        self.category = frappe.get_doc({"doctype": "DoubleT Product Category", "category_name": f"Woo Catalog {self.tag}"}).insert()
        self.existing = frappe.get_doc({
            "doctype": "DoubleT Product", "product_name": "Existing Simple", "sku": f"SIMPLE-{self.tag}",
            "product_kind": "Standard", "category": self.category.name, "price": 77, "is_active": 1,
        }).insert()
        self.connection = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection", "connection_name": f"Catalog {self.tag}",
            "store_url": f"https://catalog-{self.tag}.example.invalid", "rest_consumer_key": "ck_read_test_value",
            "rest_consumer_secret": "cs_read_test_value", "catalog_default_category": self.category.name,
        }).insert()

    def source(self, connection, path, params=None):
        products = [
            {"id": 101, "type": "simple", "name": "Simple Updated", "sku": self.existing.sku, "short_description": "Simple metadata"},
            {"id": 202, "type": "variable", "name": "Plans", "sku": f"PLAN-{self.tag}", "short_description": "Variable metadata"},
        ]
        variations = [
            {"id": 203, "sku": f"BASIC-{self.tag}", "attributes": [{"name": "Plan", "option": "Basic"}]},
            {"id": 204, "sku": f"PREMIUM-{self.tag}", "attributes": [{"name": "Plan", "option": "Premium"}]},
        ]
        return variations if "variations" in path else products

    def decisions(self, rows):
        prices = {203: "10.00", 204: "20.00"}
        return [{"external_product_id": row["external_product_id"], "external_variation_id": row["external_variation_id"], "initial_price": prices.get(row["external_variation_id"], "0.00")} for row in rows]

    @staticmethod
    def response(data, status=200, headers=None, chunks=None):
        payload = json.dumps(data).encode()
        response = SimpleNamespace(
            status_code=status,
            headers=headers or {"Content-Length": str(len(payload))},
            iter_content=lambda chunk_size: iter(chunks if chunks is not None else [payload]),
            closed=False,
        )
        response.close = lambda: setattr(response, "closed", True)
        return response

    def test_simple_and_variants_sync_idempotently_without_overwriting_prices(self):
        with patch.object(catalog, "_rest_get", side_effect=self.source):
            preview = catalog.preview_catalog(self.connection.name)
            first = catalog.apply_catalog(self.connection.name, self.decisions(preview))
        self.assertEqual(len(first), 4)
        self.existing.reload()
        self.assertEqual((self.existing.product_name, self.existing.price), ("Simple Updated", 77))
        template = frappe.get_doc("DoubleT Product", f"PLAN-{self.tag}")
        basic = frappe.get_doc("DoubleT Product", f"BASIC-{self.tag}")
        premium = frappe.get_doc("DoubleT Product", f"PREMIUM-{self.tag}")
        self.assertEqual((template.product_kind, basic.product_kind, basic.variant_of), ("Template", "Variant", template.name))
        self.assertEqual((basic.variant_attributes[0].attribute_value, premium.variant_attributes[0].attribute_value), ("Basic", "Premium"))
        line = {"product_id": 202, "variation_id": 203, "sku": basic.sku, "quantity": "1", "subtotal": "10.00", "total": "10.00", "subtotal_tax": "0.00", "total_tax": "0.00"}
        items, total, discount = _order_items({"line_items": [line]}, self.connection)
        self.assertEqual((items[0]["product"], total, discount), (basic.name, 10, 0))
        with self.assertRaises(WooCommerceError):
            _order_items({"line_items": [{**line, "variation_id": 204}]}, self.connection)
        legacy_items, _, _ = _order_items({"line_items": [{key: value for key, value in line.items() if key not in {"product_id", "variation_id"}}]}, self.connection)
        self.assertEqual(legacy_items[0]["product"], basic.name)
        basic.price = 15
        basic.save()
        with patch.object(catalog, "_rest_get", side_effect=self.source):
            second_preview = catalog.preview_catalog(self.connection.name)
            second = catalog.apply_catalog(self.connection.name, self.decisions(second_preview))
        self.assertEqual(len(second), 4)
        basic.reload()
        self.assertEqual(basic.price, 15)
        self.assertEqual(frappe.db.count("DoubleT WooCommerce Product", {"connection": self.connection.name}), 4)

    def test_review_rows_are_not_applied(self):
        bad_products = [{"id": 303, "type": "simple", "name": "Missing SKU", "sku": ""}]
        with patch.object(catalog, "_rest_get", return_value=bad_products):
            preview = catalog.preview_catalog(self.connection.name)
            self.assertEqual(preview[0]["action"], "review")
            with self.assertRaises(frappe.ValidationError):
                catalog.apply_catalog(self.connection.name, [{"external_product_id": 303, "external_variation_id": 0, "initial_price": "1.00"}])

    def test_rest_auth_is_basic_and_credentials_are_not_put_in_url(self):
        response = self.response([])
        with patch.object(catalog.requests, "get", return_value=response) as get:
            self.assertEqual(catalog._rest_get(self.connection, "products", {"per_page": 1}), [])
        args, kwargs = get.call_args
        self.assertNotIn("ck_read_test_value", args[0])
        self.assertNotIn("cs_read_test_value", args[0])
        self.assertEqual(kwargs["auth"], ("ck_read_test_value", "cs_read_test_value"))
        self.assertFalse(kwargs["allow_redirects"])
        self.assertTrue(kwargs["verify"])
        self.assertTrue(kwargs["stream"])
        self.assertTrue(response.closed)

    def test_http_qa_uses_oauth_signed_canonical_url_and_internal_transport(self):
        connection = frappe._dict(
            store_url="http://localhost:8081", rest_base_url="http://wordpress-demo-web",
            get_password=lambda field, raise_exception=False: {
                "rest_consumer_key": "ck_read_test_value",
                "rest_consumer_secret": "cs_read_test_value",
            }[field],
        )
        response = self.response([])
        with patch.object(catalog.requests, "get", return_value=response) as get, patch.object(catalog, "_oauth_transport_url", wraps=catalog._oauth_transport_url) as signer:
            self.assertEqual(catalog._rest_get(connection, "products", {"per_page": 2, "page": 1}), [])
        self.assertEqual(signer.call_args.args[0], "http://localhost:8081/wp-json/wc/v3/products")
        self.assertEqual(signer.call_args.args[1], "http://wordpress-demo-web/wp-json/wc/v3/products")
        request_url = get.call_args.args[0]
        query = parse_qs(urlsplit(request_url).query)
        self.assertEqual(urlsplit(request_url).netloc, "wordpress-demo-web")
        self.assertEqual(query["oauth_consumer_key"], ["ck_read_test_value"])
        self.assertEqual(query["oauth_signature_method"], ["HMAC-SHA256"])
        self.assertEqual(query["per_page"], ["2"])
        self.assertNotIn("cs_read_test_value", request_url)
        self.assertIsNone(get.call_args.kwargs["auth"])
        self.assertEqual(get.call_args.kwargs["params"], {})

    def test_http_fallback_and_non_qa_transport_fail_before_network(self):
        fallback = frappe._dict(
            store_url="http://shop.example.test", rest_base_url=None,
            get_password=lambda field, raise_exception=False: "test-credential-value",
        )
        explicit = frappe._dict(
            store_url="http://shop.example.test", rest_base_url="http://wordpress-demo-web",
            get_password=lambda field, raise_exception=False: "test-credential-value",
        )
        with patch.object(catalog.requests, "get") as get, self.assertRaises(frappe.ValidationError):
            catalog._rest_get(fallback, "products")
        get.assert_not_called()
        with patch.object(catalog, "is_local_http_allowed", return_value=False), patch.object(catalog.requests, "get") as get, self.assertRaises(frappe.ValidationError):
            catalog._rest_get(explicit, "products")
        get.assert_not_called()

        local_conn = frappe._dict(
            store_url="http://localhost:8081/shop",
            rest_base_url="http://host.docker.internal:8081",
            get_password=lambda field, raise_exception=False: "test-credential-value",
        )
        with patch.object(frappe.local, "site", "doublet.localhost"):
            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 0}):
                with patch.object(catalog.requests, "get") as get, self.assertRaises(frappe.ValidationError):
                    catalog._rest_get(local_conn, "products")
                get.assert_not_called()
            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 1}):
                with patch.object(catalog.requests, "get", return_value=self.response([])) as get:
                    self.assertEqual(catalog._rest_get(local_conn, "products"), [])
                self.assertTrue(get.call_args.args[0].startswith("http://host.docker.internal:8081/wp-json/wc/v3/products?"))

    def test_rest_errors_are_filtered_distinct_and_response_is_closed(self):
        cases = [
            (401, "authentication failed"),
            (403, "lacks permission"),
            (302, "redirects are not allowed"),
            (500, "unexpected HTTP status"),
        ]
        for status, message in cases:
            response = self.response({"private": "must-not-leak"}, status=status)
            with self.subTest(status=status), patch.object(catalog.requests, "get", return_value=response), self.assertRaisesRegex(frappe.ValidationError, message):
                catalog._rest_get(self.connection, "products")
            self.assertTrue(response.closed)

        with patch.object(catalog.requests, "get", side_effect=catalog.requests.Timeout("private URL")), self.assertRaisesRegex(frappe.ValidationError, "timed out"):
            catalog._rest_get(self.connection, "products")
        with patch.object(catalog.requests, "get", side_effect=catalog.requests.ConnectionError("private URL")), self.assertRaisesRegex(frappe.ValidationError, "network request failed"):
            catalog._rest_get(self.connection, "products")

    def test_stream_cap_and_invalid_json_are_filtered_and_closed(self):
        oversized = self.response([], headers={}, chunks=[b"x" * catalog.MAX_REST_RESPONSE_BYTES, b"y"])
        with patch.object(catalog.requests, "get", return_value=oversized), self.assertRaisesRegex(frappe.ValidationError, "bounded size"):
            catalog._rest_get(self.connection, "products")
        self.assertTrue(oversized.closed)
        invalid = self.response([], chunks=[b"not-json"])
        with patch.object(catalog.requests, "get", return_value=invalid), self.assertRaisesRegex(frappe.ValidationError, "not valid JSON"):
            catalog._rest_get(self.connection, "products")
        self.assertTrue(invalid.closed)

    def test_catalog_bound_probe_checks_item_after_limit(self):
        products = [{"id": index, "type": "simple", "name": f"P{index}", "sku": f"S{index}"} for index in range(1, catalog.MAX_PRODUCTS + 1)]
        calls = []

        def source(connection, path, params=None):
            calls.append((path, dict(params or {})))
            return products if params.get("per_page") == catalog.MAX_PRODUCTS else []

        with patch.object(catalog, "_rest_get", side_effect=source), patch.object(catalog, "_source_row", side_effect=lambda connection, product, variation=None: {"external_product_id": product["id"]}):
            rows = catalog._catalog_rows(self.connection)
        self.assertEqual(len(rows), catalog.MAX_PRODUCTS)
        self.assertIn(("products", {"per_page": 1, "page": catalog.MAX_PRODUCTS + 1, "orderby": "id", "order": "asc"}), calls)

    def test_variation_bound_probe_checks_item_after_limit(self):
        product = {"id": 901, "type": "variable", "name": "Bounded", "sku": f"BOUND-{self.tag}"}
        variations = [{"id": 1000 + index, "sku": f"V-{self.tag}-{index}", "attributes": [{"name": "Plan", "option": str(index)}]} for index in range(catalog.MAX_VARIATIONS_PER_PRODUCT)]
        calls = []

        def source(connection, path, params=None):
            calls.append((path, dict(params or {})))
            if "variations" not in path:
                return [product]
            return variations if params.get("per_page") == catalog.MAX_VARIATIONS_PER_PRODUCT else []

        with patch.object(catalog, "_rest_get", side_effect=source), patch.object(catalog, "_source_row", side_effect=lambda connection, product, variation=None: {"external_product_id": product["id"]}):
            rows = catalog._catalog_rows(self.connection)
        self.assertEqual(len(rows), catalog.MAX_VARIATIONS_PER_PRODUCT + 1)
        self.assertIn(("products/901/variations", {"per_page": 1, "page": catalog.MAX_VARIATIONS_PER_PRODUCT + 1}), calls)

    def test_duplicate_catalog_decision_is_rejected(self):
        decision = {"external_product_id": 101, "external_variation_id": 0, "initial_price": "1.00"}
        with self.assertRaises(frappe.ValidationError):
            catalog.apply_catalog(self.connection.name, [decision, dict(decision)])

    def test_parent_is_applied_before_existing_variant_and_mismatch_rolls_back(self):
        other_template = frappe.get_doc({
            "doctype": "DoubleT Product", "product_name": "Other Template", "sku": f"OTHER-{self.tag}",
            "product_kind": "Template", "category": self.category.name, "price": 0, "is_active": 1,
        }).insert()
        wrong_variant = frappe.get_doc({
            "doctype": "DoubleT Product", "product_name": "Wrong Basic", "sku": f"WRONG-{self.tag}",
            "product_kind": "Variant", "variant_of": other_template.name,
            "variant_attributes": [{"attribute_name": "Plan", "attribute_value": "Basic"}],
            "category": self.category.name, "price": 10, "is_active": 1,
        }).insert()
        products = [{"id": 501, "type": "variable", "name": "New Plans", "sku": f"NEW-{self.tag}"}]
        variations = [{"id": 502, "sku": wrong_variant.sku, "attributes": [{"name": "Plan", "option": "Basic"}]}]

        def source(connection, path, params=None):
            return variations if "variations" in path else products

        decisions = [
            {"external_product_id": 501, "external_variation_id": 502, "initial_price": "10.00"},
            {"external_product_id": 501, "external_variation_id": 0, "initial_price": "0.00"},
        ]
        with patch.object(catalog, "_rest_get", side_effect=source), self.assertRaisesRegex(frappe.ValidationError, "different Product Template"):
            catalog.apply_catalog(self.connection.name, decisions)
        self.assertFalse(frappe.db.exists("DoubleT Product", f"NEW-{self.tag}"))
        self.assertEqual(frappe.db.count("DoubleT WooCommerce Product", {"connection": self.connection.name, "external_product_id": "501"}), 0)

    def test_preview_sanitizes_images_and_source_fallback_preserves_crm_price(self):
        product = {"id": 301, "type": "variable", "name": "Plans", "sku": f"IMAGE-{self.tag}", "images": [{"src": "https://store.invalid/wp-content/uploads/parent.png?private=signed"}]}
        variation = {"id": 302, "sku": f"IMAGE-V-{self.tag}", "attributes": [{"name": "Plan", "option": "Basic"}]}
        parent = catalog._source_row(self.connection, product)
        variant = catalog._source_row(self.connection, product, variation)
        self.assertEqual(parent["_image_source"], variant["_image_source"])
        variation["image"] = {"src": "https://store.invalid/wp-content/uploads/own.png"}
        self.assertNotEqual(catalog._source_row(self.connection, product, variation)["_image_source"], parent["_image_source"])
        with patch.object(catalog, "_catalog_rows", return_value=[parent]):
            public = catalog.preview_catalog(self.connection.name)[0]
        self.assertNotIn("_image_source", public)
        self.assertNotIn("private=signed", str(public))

    def test_probe_records_real_outcome_and_cannot_verify_webhook(self):
        with patch.object(catalog, "_rest_get", return_value=[]):
            result = catalog.probe_rest(self.connection.name)
        self.assertEqual(result["status"], "Reachable")
        self.connection.reload()
        self.assertIsNone(self.connection.webhook_verified_at)
        with patch.object(catalog, "_rest_get", side_effect=frappe.ValidationError("WooCommerce REST authentication failed (HTTP 401).")):
            result = catalog.probe_rest(self.connection.name)
        self.assertEqual(result["status"], "Failed")
        self.assertIn("401", result["error"])
        self.assertIsNotNone(result["checked_at"])

    def test_product_failure_is_atomic_and_never_starts_media(self):
        from doublet_crm import woocommerce_media
        with patch.object(catalog, "_rest_get", side_effect=self.source):
            rows = catalog.preview_catalog(self.connection.name)
            decisions = self.decisions(rows)
            decisions[-1]["initial_price"] = "invalid"
            with patch.object(woocommerce_media, "sync_image") as sync, self.assertRaises(frappe.ValidationError):
                catalog.apply_catalog(self.connection.name, decisions)
        sync.assert_not_called()
        self.existing.reload()
        self.assertEqual(self.existing.product_name, "Existing Simple")
        self.assertFalse(frappe.db.exists("DoubleT Product", f"PLAN-{self.tag}"))
        self.assertEqual(frappe.db.count(catalog.MAPPING, {"connection": self.connection.name}), 0)


    def test_template_and_variant_representative_images_reuse_valid_blob(self):
        import io
        from PIL import Image
        from doublet_crm import woocommerce_media as media
        shared_url = self.connection.store_url + "/wp-content/uploads/template.png"
        own_url = self.connection.store_url + "/wp-content/uploads/premium.png"
        def source(connection, path, params=None):
            rows = self.source(connection, path, params)
            if "variations" in path:
                rows[1]["image"] = {"src": own_url}
            else:
                rows[1]["images"] = [{"src": shared_url}]
            return rows
        def fetch(connection, source):
            stream = io.BytesIO()
            Image.new("RGB", (2, 2), color="red" if source == shared_url else "blue").save(stream, format="PNG")
            return stream.getvalue(), "png"
        with patch.object(catalog, "_rest_get", side_effect=source), patch.object(media, "fetch_image", side_effect=fetch) as fetcher:
            rows = catalog.preview_catalog(self.connection.name)
            result = catalog.apply_catalog(self.connection.name, self.decisions(rows))
            self.assertTrue(all(not row["warning"] for row in result))
            self.assertEqual(fetcher.call_count, 2)
            template = frappe.get_doc("DoubleT Product", f"PLAN-{self.tag}")
            basic = frappe.get_doc("DoubleT Product", f"BASIC-{self.tag}")
            premium = frappe.get_doc("DoubleT Product", f"PREMIUM-{self.tag}")
            self.assertEqual(template.image, basic.image)
            self.assertNotEqual(template.image, premium.image)
            files = frappe.db.count("File", {"attached_to_name": ["in", [template.name, basic.name, premium.name]]})
            catalog.apply_catalog(self.connection.name, self.decisions(rows))
            self.assertEqual(fetcher.call_count, 2)
            self.assertEqual(frappe.db.count("File", {"attached_to_name": ["in", [template.name, basic.name, premium.name]]}), files)
