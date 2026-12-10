from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.doublet_woocommerce_connection import (
    is_local_http_allowed,
    normalize_delivery_base_url,
    normalize_rest_base_url,
    normalize_store_url,
)
from doublet_crm.woocommerce import list_connections, rotate_webhook_secret, save_connection


class TestDoubleTWooCommerceConnection(FrappeTestCase):
    def test_delivery_base_is_origin_only_and_qa_http_is_explicit(self):
        self.assertEqual(normalize_delivery_base_url("HTTP://CRM.EXAMPLE.TEST:8000/"), "http://crm.example.test:8000")
        for value in ("crm.example.test", "https://user@crm.example.test", "https://crm.example.test/path", "https://crm.example.test?q=1"):
            with self.assertRaises(frappe.ValidationError):
                normalize_delivery_base_url(value)
        self.assertEqual(normalize_rest_base_url("HTTP://WORDPRESS-DEMO-WEB:8081/"), "http://wordpress-demo-web:8081")

    def test_store_url_normalization_rejects_unsafe_parts(self):
        self.assertEqual(normalize_store_url("HTTP://LOCALHOST:8081/shop/"), "http://localhost:8081/shop")
        self.assertEqual(normalize_store_url("http://LOCALHOST:80/"), "http://localhost")
        self.assertEqual(normalize_store_url("https://SHOP.EXAMPLE.TEST:443/"), "https://shop.example.test")
        for value in (
            "localhost:8081",
            "ftp://shop.example.test",
            "https://user:password@shop.example.test",
            "https://shop.example.test?redirect=http://metadata",
        ):
            with self.assertRaises(frappe.ValidationError):
                normalize_store_url(value)

    def test_store_identity_is_immutable_and_delete_is_denied(self):
        supplied_key = "caller-controlled-key"
        doc = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection",
            "name": "caller-controlled-name",
            "connection_name": "B12 Test Store",
            "connection_key": supplied_key,
            "store_url": f"http://b12-{frappe.generate_hash(length=8)}.example.test",
            "webhook_secret": "b12-test-secret-value",
        }).insert()
        self.addCleanup(frappe.db.delete, "DoubleT WooCommerce Connection", {"name": doc.name})
        self.assertTrue(doc.connection_key)
        self.assertNotEqual(doc.connection_key, supplied_key)
        self.assertNotEqual(doc.name, "caller-controlled-name")
        self.assertEqual(doc.name, doc.connection_key)

        doc.connection_key = "changed-key"
        with self.assertRaises(frappe.ValidationError):
            doc.save()
        doc.reload()
        doc.store_url = f"http://b12-{frappe.generate_hash(length=8)}.example.test"
        with self.assertRaises(frappe.ValidationError):
            doc.save()
        with self.assertRaises(frappe.ValidationError):
            doc.delete()

    def test_duplicate_canonical_store_and_enabled_without_secret_are_denied(self):
        host = f"b12-{frappe.generate_hash(length=8)}.example.test"
        first = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection",
            "connection_name": "B12 First",
            "store_url": f"https://{host}:443/",
        }).insert()
        self.addCleanup(frappe.db.delete, "DoubleT WooCommerce Connection", {"name": first.name})

        with self.assertRaises(frappe.DuplicateEntryError):
            save_connection("B12 Duplicate", f"https://{host}")
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({
                "doctype": "DoubleT WooCommerce Connection",
                "connection_name": "B12 Missing Secret",
                "store_url": f"https://b12-{frappe.generate_hash(length=8)}.example.test",
                "enabled": 1,
            }).insert()

    def test_api_role_secret_redaction_and_rotation(self):
        original_user = frappe.session.user
        self.addCleanup(frappe.set_user, original_user)
        frappe.set_user("Administrator")
        result = save_connection(
            "B12 Secret Test",
            f"https://b12-{frappe.generate_hash(length=8)}.example.test",
            webhook_secret="b12-initial-secret-value",
            rest_consumer_key="ck_b12_read_only_value",
            rest_consumer_secret="cs_b12_read_only_value",
        )
        self.addCleanup(frappe.db.delete, "DoubleT WooCommerce Connection", {"name": result["name"]})
        self.assertNotIn("webhook_secret", result)
        self.assertNotIn("rest_consumer_key", result)
        self.assertNotIn("rest_consumer_secret", result)
        self.assertTrue(result["rest_credentials_configured"])
        manager_email = f"b12-manager-{frappe.generate_hash(length=8)}@example.invalid"
        frappe.get_doc({
            "doctype": "User",
            "email": manager_email,
            "first_name": "B12 Manager",
            "enabled": 1,
            "send_welcome_email": 0,
            "roles": [{"role": "System Manager"}],
        }).insert()
        self.addCleanup(frappe.db.delete, "User", manager_email)
        frappe.set_user(manager_email)
        listed = next(item for item in list_connections() if item["name"] == result["name"])
        self.assertNotIn("webhook_secret", listed)

        rotated = rotate_webhook_secret(result["name"])
        self.assertGreaterEqual(len(rotated["webhook_secret"]), 40)
        self.assertNotIn("webhook_secret", rotated["connection"])
        stored = frappe.get_doc("DoubleT WooCommerce Connection", result["name"])
        self.assertNotEqual(stored.get("webhook_secret"), rotated["webhook_secret"])
        self.assertFalse(rotated["connection"]["delivery_verified"])
        self.assertNotEqual(stored.get("rest_consumer_secret"), "cs_b12_read_only_value")
        for version_data in frappe.get_all(
            "Version", filters={"ref_doctype": "DoubleT WooCommerce Connection", "docname": result["name"]},
            pluck="data",
        ):
            self.assertNotIn("b12-initial-secret-value", version_data or "")
            self.assertNotIn(rotated["webhook_secret"], version_data or "")
            self.assertNotIn("ck_b12_read_only_value", version_data or "")
            self.assertNotIn("cs_b12_read_only_value", version_data or "")

        frappe.db.set_value("DoubleT WooCommerce Connection", stored.name, {"last_delivery_status": "Success", "last_delivery_error": None})
        stored.reload()
        stored.last_delivery_status = "Failed"
        with self.assertRaises(frappe.PermissionError):
            stored.save()

        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            list_connections()


    def test_new_wizard_secret_is_one_time_and_webhook_only_remains_supported(self):
        result = save_connection("Wizard fixture", f"https://wizard-{frappe.generate_hash(length=8)}.example.invalid")
        self.assertGreaterEqual(len(result["one_time_secret"]), 40)
        self.assertFalse(result["enabled"])
        self.assertFalse(result["rest_credentials_configured"])
        saved_secret = result["one_time_secret"]
        public = next(row for row in list_connections() if row["name"] == result["name"])
        self.assertNotIn("one_time_secret", public)
        self.assertNotIn(saved_secret, str(public))
        again = save_connection(result["connection_name"], result["store_url"], name=result["name"])
        self.assertNotIn("one_time_secret", again)
        self.assertEqual(frappe.get_doc("DoubleT WooCommerce Connection", result["name"]).get_password("webhook_secret"), saved_secret)

    def test_client_cannot_supply_probe_or_verified_evidence(self):
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc({"doctype": "DoubleT WooCommerce Connection", "connection_name": "Forged", "store_url": f"https://forged-{frappe.generate_hash(length=8)}.example.invalid", "webhook_verified_at": "2026-12-04 00:00:00"}).insert()
        result = save_connection("Evidence fixture", f"https://evidence-{frappe.generate_hash(length=8)}.example.invalid")
        doc = frappe.get_doc("DoubleT WooCommerce Connection", result["name"])
        doc.rest_probe_status = "Reachable"
        with self.assertRaises(frappe.PermissionError):
            doc.save()

    def test_local_http_flag_allows_http_and_docker_internal_on_regular_site(self):
        with patch.object(frappe.local, "site", "doublet.localhost"):
            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 0}):
                self.assertFalse(is_local_http_allowed())
                with self.assertRaises(frappe.ValidationError):
                    normalize_delivery_base_url("http://host.docker.internal:8000")
                with self.assertRaises(frappe.ValidationError):
                    normalize_rest_base_url("http://host.docker.internal:8081")
                blocked_doc = frappe.get_doc({
                    "doctype": "DoubleT WooCommerce Connection",
                    "connection_name": "Blocked Host Mismatch",
                    "store_url": f"https://b12-{frappe.generate_hash(length=8)}.example.test",
                    "rest_base_url": "https://host.docker.internal:8081",
                })
                with self.assertRaises(frappe.ValidationError):
                    blocked_doc.validate()

            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 1}):
                self.assertTrue(is_local_http_allowed())
                self.assertEqual(
                    normalize_delivery_base_url("http://host.docker.internal:8000/"),
                    "http://host.docker.internal:8000",
                )
                self.assertEqual(
                    normalize_rest_base_url("http://host.docker.internal:8081/"),
                    "http://host.docker.internal:8081",
                )
                doc = frappe.get_doc({
                    "doctype": "DoubleT WooCommerce Connection",
                    "connection_name": "Local Demo Store",
                    "store_url": f"http://localhost:8081/{frappe.generate_hash(length=8)}",
                    "delivery_base_url": "http://host.docker.internal:8000",
                    "rest_base_url": "http://host.docker.internal:8081",
                }).insert()
                self.addCleanup(frappe.db.delete, "DoubleT WooCommerce Connection", {"name": doc.name})
                self.assertEqual(doc.delivery_base_url, "http://host.docker.internal:8000")
                self.assertEqual(doc.rest_base_url, "http://host.docker.internal:8081")
