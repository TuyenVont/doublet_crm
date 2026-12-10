import io
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from PIL import Image

from doublet_crm import woocommerce_media as media
from doublet_crm import woocommerce_catalog as catalog


class TestWooCommerceMedia(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.tag = frappe.generate_hash(length=8)
        self.connection = frappe._dict(store_url="https://shop.example.test/store", rest_base_url=None)
        self.source = self.connection.store_url + "/wp-content/uploads/2026/12/image.png"
        stream = io.BytesIO()
        Image.new("RGB", (3, 3), color=tuple(bytes.fromhex(self.tag[:6]))).save(stream, format="PNG")
        self.image = stream.getvalue()

    def test_origin_path_dns_and_tls_are_fail_closed(self):
        for source in ("http://shop.example.test/store/wp-content/uploads/a.png", "https://evil.example.test/store/wp-content/uploads/a.png", self.source + "?secret=x", self.source + "#fragment", "https://shop.example.test/store/wp-content/uploads/../bad.png", "https://shop.example.test/store/wp-content/uploads/%252e%252e/bad.png", "https://shop.example.test/other/wp-content/uploads/a.png", "https://user@shop.example.test/store/wp-content/uploads/a.png"):
            with self.subTest(source=source), self.assertRaises(media.UnsafeMedia):
                media.media_target(self.connection, source)
        for address in ("127.0.0.1", "169.254.169.254", "10.0.0.1", "::1", "fe80::1", "0.0.0.0", "224.0.0.1"):
            with patch.object(media.socket, "getaddrinfo", return_value=[(2, 1, 6, "", (address, 443))]), self.assertRaises(media.UnsafeMedia):
                media._resolve_target("shop.example.test", 443, False)
        with patch.object(media.socket, "getaddrinfo", return_value=[(2, 1, 6, "", ("169.254.169.254", 80))]), self.assertRaises(media.UnsafeMedia):
            media._resolve_target("qa-transport", 80, True)

    def test_qa_mapping_retains_exact_upload_path_and_port(self):
        connection = frappe._dict(store_url="http://localhost:8081/store", rest_base_url="http://woo-fixture:8080")
        source = "http://localhost:8081/store/wp-content/uploads/image.png"
        target, qa = media.media_target(connection, source)
        self.assertEqual(target, "http://woo-fixture:8080/store/wp-content/uploads/image.png")
        self.assertTrue(qa)
        with patch.object(media, "is_local_http_allowed", return_value=False), self.assertRaises(media.UnsafeMedia):
            media.media_target(connection, source)

        local_conn = frappe._dict(store_url="http://localhost:8081/store", rest_base_url="http://host.docker.internal:8081")
        with patch.object(frappe.local, "site", "doublet.localhost"):
            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 0}), self.assertRaises(media.UnsafeMedia):
                media.media_target(local_conn, source)
            with patch.dict(frappe.conf, {"woocommerce_allow_local_http": 1}):
                local_target, local_qa = media.media_target(local_conn, source)
                self.assertEqual(local_target, "http://host.docker.internal:8081/store/wp-content/uploads/image.png")
                self.assertTrue(local_qa)
                with patch.object(media.socket, "getaddrinfo", return_value=[(2, 1, 6, "", ("172.18.0.5", 8081))]):
                    self.assertEqual(media._resolve_target("host.docker.internal", 8081, local_qa), "172.18.0.5")

    def test_raster_magic_mime_size_and_dimension_limits(self):
        self.assertEqual(media.validate_image(self.image, "image/png"), (self.image, "png"))
        for data, mime in ((self.image, "image/jpeg"), (b"<svg/>", "image/png"), (b"<html>secret</html>", "image/png"), (b"x" * (media.MAX_IMAGE_BYTES + 1), "image/png"), (self.image[:20], "image/png")):
            with self.assertRaises(media.UnsafeMedia):
                media.validate_image(data, mime)
        stream = io.BytesIO()
        Image.new("RGB", (4097, 1)).save(stream, format="PNG")
        with self.assertRaises(media.UnsafeMedia):
            media.validate_image(stream.getvalue(), "image/png")

    def response(self, status=200, mime="image/png", chunks=None, headers=None):
        self.closed = False
        def close():
            self.closed = True
        return SimpleNamespace(status=status, headers=headers or {"Content-Type": mime}, stream=lambda *args, **kwargs: iter(chunks if chunks is not None else [self.image]), close=close)

    def test_stream_pins_ip_sni_no_auth_no_redirect_and_always_closes(self):
        response = self.response()
        with patch.object(media, "_resolve_target", return_value="93.184.216.34"), patch.object(media.urllib3, "HTTPSConnectionPool") as pool:
            pool.return_value.urlopen.return_value = response
            self.assertEqual(media.fetch_image(self.connection, self.source), (self.image, "png"))
        self.assertEqual(pool.call_args.kwargs["host"], "93.184.216.34")
        self.assertEqual(pool.call_args.kwargs["server_hostname"], "shop.example.test")
        self.assertEqual(pool.call_args.kwargs["assert_hostname"], "shop.example.test")
        self.assertEqual(pool.call_args.kwargs["cert_reqs"], "CERT_REQUIRED")
        args, kwargs = pool.return_value.urlopen.call_args
        self.assertFalse(kwargs["redirect"])
        self.assertFalse(kwargs["retries"])
        self.assertNotIn("Authorization", kwargs["headers"])
        self.assertEqual(args[1], "/store/wp-content/uploads/2026/12/image.png")
        self.assertTrue(self.closed)
        pool.return_value.close.assert_called_once()

    def test_redirect_mime_compressed_stream_and_size_are_rejected(self):
        responses = [self.response(status=302), self.response(mime="image/svg+xml"), self.response(chunks=[b"x" * media.MAX_IMAGE_BYTES, b"y"]), self.response(headers={"Content-Type": "image/png", "Content-Length": str(media.MAX_IMAGE_BYTES + 1)}), self.response(headers={"Content-Type": "image/png", "Content-Encoding": "gzip"})]
        for response in responses:
            with patch.object(media, "_resolve_target", return_value="93.184.216.34"), patch.object(media.urllib3, "HTTPSConnectionPool") as pool, self.assertRaises(media.UnsafeMedia):
                pool.return_value.urlopen.return_value = response
                media.fetch_image(self.connection, self.source)
            self.assertTrue(self.closed)

    def test_file_repeat_no_overwrite_and_media_failure_preserves_product(self):
        category = frappe.get_doc({"doctype": "DoubleT Product Category", "category_name": f"Media {self.tag}"}).insert()
        connection = frappe.get_doc({"doctype": catalog.CONNECTION, "connection_name": f"Media {self.tag}", "store_url": f"https://media-{self.tag}.example.invalid", "catalog_default_category": category.name}).insert()
        row = {"id": 1, "type": "simple", "name": "Media Product", "sku": f"MEDIA-{self.tag}", "images": [{"src": self.source}]}
        decisions = [{"external_product_id": 1, "external_variation_id": 0, "initial_price": "0"}]
        with patch.object(catalog, "_rest_get", return_value=[row]), patch.object(media, "fetch_image", return_value=(self.image, "png")) as fetch:
            result = catalog.apply_catalog(connection.name, decisions)
            self.assertIsNone(result[0]["warning"])
            product = frappe.get_doc(catalog.PRODUCT, row["sku"])
            self.assertTrue(product.image.startswith("/files/"))
            file_count = frappe.db.count("File", {"attached_to_doctype": catalog.PRODUCT, "attached_to_name": product.name})
            catalog.apply_catalog(connection.name, decisions)
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(frappe.db.count("File", {"attached_to_name": product.name}), file_count)
            # Clearing and repeating reuses the existing attachment without a duplicate File.
            product.reload()
            product.image = None
            product.save()
            catalog.apply_catalog(connection.name, decisions)
            self.assertEqual(frappe.db.count("File", {"attached_to_name": product.name}), file_count)
            product.reload()
            saved_image = product.image
            product.image = "/files/manually-set.png"
            product.price = 7
            product.save()
            catalog.apply_catalog(connection.name, decisions)
            product.reload()
            self.assertEqual((product.image, product.price), ("/files/manually-set.png", 7))
        product.image = None
        product.save()
        with patch.object(catalog, "_rest_get", return_value=[row]), patch.object(media, "fetch_image", side_effect=media.UnsafeMedia("bad")):
            result = catalog.apply_catalog(connection.name, decisions)
        self.assertTrue(result[0]["warning"])
        product.reload()
        self.assertFalse(product.image)
        self.assertEqual(product.price, 7)
        self.assertEqual(frappe.db.count(catalog.MAPPING, {"connection": connection.name}), 1)

    def test_file_savepoint_failure_cleans_new_blob(self):
        category = frappe.get_doc({"doctype": "DoubleT Product Category", "category_name": f"Cleanup {self.tag}"}).insert()
        product = frappe.get_doc({"doctype": catalog.PRODUCT, "sku": f"CLEAN-{self.tag}", "product_name": "Cleanup", "category": category.name, "price": 0}).insert()
        files_before = frappe.db.count("File")
        from pathlib import Path
        from frappe.core.doctype.file.file import File
        paths = []
        original = File.after_insert
        def capture(file):
            paths.append(file.get_full_path())
            return original(file)
        with patch.object(File, "after_insert", capture), patch.object(media, "fetch_image", return_value=(self.image, "png")), patch.object(product, "save", side_effect=frappe.ValidationError("test rollback")):
            warning = media.sync_image(self.connection, {"_image_source": self.source}, product)
        self.assertTrue(warning)
        self.assertEqual(frappe.db.count("File"), files_before)
        self.assertTrue(paths)
        self.assertTrue(all(not Path(path).exists() for path in paths))
        product.reload()
        self.assertFalse(product.image)


    def test_stream_wallclock_limit_is_enforced_and_closed(self):
        response = self.response()
        with patch.object(media, "_resolve_target", return_value="93.184.216.34"), patch.object(media.urllib3, "HTTPSConnectionPool") as pool, patch.object(media.time, "monotonic", side_effect=[0, media.MAX_IMAGE_SECONDS + 1]), self.assertRaises(media.UnsafeMedia):
            pool.return_value.urlopen.return_value = response
            media.fetch_image(self.connection, self.source)
        self.assertTrue(self.closed)
