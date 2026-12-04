import base64
import hashlib
import hmac
import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from doublet_crm.woocommerce import (
    WooCommerceError,
    _as_execution_user,
    _process_payload,
    _record_log,
    _verify_signature,
    get_identity_review,
    list_logs,
    reconcile_order_metadata,
    receive_webhook,
    retry_log,
    save_identity_resolution,
)


class TestWooCommerceOrderIngestion(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.tag = frappe.generate_hash(length=8)
        self.user = frappe.get_doc({
            "doctype": "User",
            "email": f"woo-{self.tag}@example.invalid",
            "first_name": "Woo Integration",
            "enabled": 1,
            "send_welcome_email": 0,
            "roles": [{"role": "Sales User"}, {"role": "WooCommerce Integration"}],
        }).insert()
        self.category = frappe.get_doc({
            "doctype": "DoubleT Product Category",
            "category_name": f"Woo Test {self.tag}",
        }).insert()
        self.product = frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": "Woo Test Product",
            "sku": f"WOO-{self.tag}",
            "product_kind": "Standard",
            "category": self.category.name,
            "price": 80,
            "is_active": 1,
        }).insert()
        self.connection = frappe.get_doc({
            "doctype": "DoubleT WooCommerce Connection",
            "connection_name": f"Woo Test {self.tag}",
            "store_url": f"https://woo-{self.tag}.example.invalid",
            "enabled": 1,
            "default_owner": self.user.name,
            "execution_user": self.user.name,
            "webhook_secret": "woo-test-secret-value-1234",
        }).insert()

    def payload(self, **overrides):
        payload = {
            "id": 900000 + int(self.tag[:4], 16),
            "status": "processing",
            "currency": "USD",
            "date_created_gmt": "2026-12-03T10:00:00",
            "date_modified_gmt": "2026-12-03T10:00:00",
            "customer_id": 42,
            "billing": {
                "email": f"customer-{self.tag}@example.invalid",
                "first_name": "Test",
                "last_name": "Customer",
                "phone": "+84901234567",
                "address_1": "12 Test Street",
                "city": "Da Nang",
                "country": "VN",
            },
            "shipping": {"first_name": "Test", "last_name": "Customer", "phone": "+84901234567", "address_1": "12 Test Street", "city": "Da Nang", "country": "VN"},
            "payment_method": "cod",
            "payment_method_title": "Cash on delivery",
            "total": "80.00",
            "discount_total": "0.00",
            "total_tax": "0.00",
            "shipping_total": "0.00",
            "shipping_tax": "0.00",
            "fee_lines": [],
            "line_items": [{
                "sku": self.product.sku,
                "quantity": "1",
                "subtotal": "80.00",
                "total": "80.00",
                "subtotal_tax": "0.00",
                "total_tax": "0.00",
            }],
        }
        payload.update(overrides)
        return payload

    def call_webhook(self, raw_body, content_type, headers=None):
        headers = headers or {}
        request = SimpleNamespace(
            args={"connection": self.connection.name},
            content_type=content_type,
            get_data=lambda cache=True: raw_body,
        )
        frappe.local.response = frappe._dict()
        with (
            patch.object(frappe, "request", request),
            patch.object(frappe, "get_request_header", side_effect=lambda name: headers.get(name)),
        ):
            result = receive_webhook()
        return frappe.response.get("http_status_code"), result

    def test_activation_ping_is_narrow_and_has_no_business_side_effects(self):
        before = {
            "contacts": frappe.db.count("DoubleT Contact"),
            "orders": frappe.db.count("DoubleT Order"),
            "logs": frappe.db.count("DoubleT WooCommerce Log"),
            "delivery": frappe.db.get_value(
                "DoubleT WooCommerce Connection",
                self.connection.name,
                ["last_delivery_at", "last_delivery_status", "last_delivery_error"],
            ),
        }
        status, result = self.call_webhook(
            b"webhook_id=123",
            "application/x-www-form-urlencoded; charset=UTF-8",
        )
        self.assertEqual((status, result), (200, {"accepted": True, "ping": True}))
        self.assertEqual(frappe.db.count("DoubleT Contact"), before["contacts"])
        self.assertEqual(frappe.db.count("DoubleT Order"), before["orders"])
        self.assertEqual(frappe.db.count("DoubleT WooCommerce Log"), before["logs"])
        self.assertEqual(
            frappe.db.get_value(
                "DoubleT WooCommerce Connection",
                self.connection.name,
                ["last_delivery_at", "last_delivery_status", "last_delivery_error"],
            ),
            before["delivery"],
        )

        for raw_body, content_type in (
            (b'{"webhook_id":123}', "application/json"),
            (b"webhook_id=123&extra=1", "application/x-www-form-urlencoded"),
        ):
            with self.subTest(raw_body=raw_body):
                status, result = self.call_webhook(raw_body, content_type)
                self.assertEqual((status, result["code"]), (401, "invalid_signature"))

    def test_signed_order_created_still_uses_business_path(self):
        raw_body = json.dumps(self.payload(), separators=(",", ":")).encode()
        signature = base64.b64encode(
            hmac.new(b"woo-test-secret-value-1234", raw_body, hashlib.sha256).digest()
        ).decode()
        status, result = self.call_webhook(
            raw_body,
            "application/json",
            {
                "X-WC-Webhook-Topic": "order.created",
                "X-WC-Webhook-Delivery-ID": f"delivery-{self.tag}",
                "X-WC-Webhook-Signature": signature,
            },
        )
        self.assertEqual((status, result), (200, {"accepted": True, "duplicate": False}))
        self.assertTrue(frappe.db.exists(
            "DoubleT WooCommerce Order",
            {"connection": self.connection.name, "external_order_id": str(self.payload()["id"])},
        ))

    def test_signature_happy_and_negative(self):
        raw = b'{"id":1}'
        secret = "test-secret"
        signature = base64.b64encode(hmac.new(secret.encode(), raw, hashlib.sha256).digest()).decode()
        self.assertTrue(_verify_signature(raw, secret, signature))
        self.assertFalse(_verify_signature(raw, secret, "wrong"))

    def test_malformed_boolean_and_decimal_ids_are_rejected_without_writes(self):
        for value in (True, 12.5, "12.5", ""):
            with self.subTest(value=value), self.assertRaises(WooCommerceError), _as_execution_user(self.user.name):
                _process_payload(self.connection.name, self.payload(id=value))

    def test_order_created_replay_is_idempotent_and_preserves_snapshot(self):
        with _as_execution_user(self.user.name):
            first = _process_payload(self.connection.name, self.payload())
            replay = _process_payload(self.connection.name, self.payload())
        self.assertFalse(first["duplicate"])
        self.assertTrue(replay["duplicate"])
        self.assertEqual(first["order"], replay["order"])
        order = frappe.get_doc("DoubleT Order", first["order"])
        self.assertEqual(order.status, "Draft")
        self.assertFalse(order.quotation)
        self.assertEqual((order.currency, order.total, order.total_discount), ("USD", 80, 0))
        self.assertEqual((order.items[0].sku, order.items[0].quantity, order.items[0].unit_price), (self.product.sku, 1, 80))
        self.assertEqual((order.order_source, order.external_order_id, order.source_order_status), ("WooCommerce", str(self.payload()["id"]), "processing"))
        self.assertEqual((order.billing_phone, order.payment_method_code), ("+84901234567", "cod"))
        contact = frappe.get_doc("DoubleT Contact", first["contact"])
        self.assertEqual(contact.contact_owner, self.user.name)
        self.assertEqual((contact.phone, contact.source), ("+84901234567", "WooCommerce"))
        self.assertIn("12 Test Street", contact.address)

    def test_registered_guest_transition_reuses_contact_and_conflicting_id_reviews(self):
        with _as_execution_user(self.user.name):
            registered = _process_payload(self.connection.name, self.payload())
            guest_payload = self.payload(id=self.payload()["id"] + 1, customer_id=0)
            guest = _process_payload(self.connection.name, guest_payload)
        self.assertEqual(registered["contact"], guest["contact"])
        conflict = self.payload(id=self.payload()["id"] + 2, customer_id=43)
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, conflict)
        self.assertTrue(raised.exception.needs_review)

    def test_order_updated_changes_only_source_status_and_rejects_equal_conflict(self):
        with _as_execution_user(self.user.name):
            created = _process_payload(self.connection.name, self.payload())
            updated = _process_payload(self.connection.name, {"id": self.payload()["id"], "status": "completed", "date_modified_gmt": "2026-12-03T11:00:00"}, topic="order.updated")
        self.assertFalse(updated["duplicate"])
        order = frappe.get_doc("DoubleT Order", created["order"])
        self.assertEqual((order.status, order.source_order_status), ("Draft", "completed"))
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, {"id": self.payload()["id"], "status": "cancelled", "date_modified_gmt": "2026-12-03T11:00:00"}, topic="order.updated")
        self.assertEqual(raised.exception.code, "source_status_conflict")
        with _as_execution_user(self.user.name):
            stale = _process_payload(self.connection.name, {"id": self.payload()["id"], "status": "pending", "date_modified_gmt": "2026-12-03T10:30:00"}, topic="order.updated")
        self.assertTrue(stale["duplicate"])

    def test_order_updated_before_create_is_reconciled_automatically(self):
        payload = {"id": self.payload()["id"] + 50, "status": "completed", "date_modified_gmt": "2026-12-03T12:00:00"}
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, payload, topic="order.updated")
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"update-{self.tag}", "order.updated", payload, error=raised.exception)
            created = _process_payload(self.connection.name, self.payload(id=payload["id"]))
        frappe.set_user("Administrator")
        listed = next(row for row in list_logs(self.connection.name) if row.name == log.name)
        self.assertEqual((created["reconciled_updates"], listed.status, listed.can_retry), (1, "Success", False))
        order_name = frappe.db.get_value("DoubleT WooCommerce Order", {"connection": self.connection.name, "external_order_id": str(payload["id"])}, "order")
        order = frappe.get_doc("DoubleT Order", order_name)
        self.assertEqual((order.status, order.source_order_status), ("Draft", "completed"))
        self.assertFalse(frappe.db.get_value("DoubleT WooCommerce Connection", self.connection.name, "last_delivery_status"))

    def test_pending_stale_update_is_closed_without_regressing_newer_create(self):
        external_id = self.payload()["id"] + 51
        stale = {"id": external_id, "status": "pending", "date_modified_gmt": "2026-12-03T09:00:00"}
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, stale, topic="order.updated")
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"stale-{self.tag}", "order.updated", stale, error=raised.exception)
            created = _process_payload(self.connection.name, self.payload(id=external_id))
        order = frappe.get_doc("DoubleT Order", created["order"])
        log.reload()
        self.assertEqual((created["reconciled_updates"], order.source_order_status, log.status), (1, "processing", "Success"))

    def test_legacy_metadata_reconcile_preserves_customer_and_financial_snapshot(self):
        source = self.payload()
        with _as_execution_user(self.user.name):
            created = _process_payload(self.connection.name, source)
        order = frappe.get_doc("DoubleT Order", created["order"])
        before = (order.contact, order.total, order.total_discount, [(row.product, row.quantity, row.unit_price) for row in order.items])
        frappe.db.set_value(
            "DoubleT Order",
            order.name,
            {
                "order_source": "Manual", "woocommerce_connection": None, "external_order_id": None,
                "billing_name": None, "billing_email": None, "billing_phone": None, "billing_address": None,
                "shipping_name": None, "shipping_phone": None, "shipping_address": None,
                "payment_method_code": None, "payment_method_title": None,
            },
            update_modified=False,
        )
        with patch("doublet_crm.woocommerce_catalog.get_order", return_value=source):
            result = reconcile_order_metadata(self.connection.name, source["id"])
        order.reload()
        after = (order.contact, order.total, order.total_discount, [(row.product, row.quantity, row.unit_price) for row in order.items])
        self.assertTrue(result["metadata_updated"])
        self.assertEqual(before, after)
        self.assertEqual((order.order_source, order.external_order_id, order.billing_phone, order.payment_method_code), ("WooCommerce", str(source["id"]), "+84901234567", "cod"))

        mismatched = self.payload(total="79.00", line_items=[{**source["line_items"][0], "total": "79.00"}])
        with patch("doublet_crm.woocommerce_catalog.get_order", return_value=mismatched), self.assertRaises(frappe.ValidationError):
            reconcile_order_metadata(self.connection.name, source["id"])

    def test_guest_email_reuses_one_contact_without_zero_identity(self):
        payload = self.payload(customer_id=0)
        with _as_execution_user(self.user.name):
            first = _process_payload(self.connection.name, payload)
            payload["id"] += 1
            second = _process_payload(self.connection.name, payload)
        self.assertEqual(first["contact"], second["contact"])
        self.assertFalse(frappe.db.exists("DoubleT WooCommerce Customer", {"connection": self.connection.name, "external_customer_id": "0"}))

    def test_invalid_sku_currency_and_tax_roll_back_customer_and_order(self):
        email = self.payload()["billing"]["email"]
        cases = [
            self.payload(line_items=[{**self.payload()["line_items"][0], "sku": "MISSING"}]),
            self.payload(currency="EUR"),
            self.payload(total_tax="1.00"),
        ]
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(WooCommerceError), _as_execution_user(self.user.name):
                _process_payload(self.connection.name, payload)
            self.assertFalse(frappe.db.exists("DoubleT Contact", {"email": email}))
            self.assertFalse(frappe.db.exists("DoubleT WooCommerce Order", {"connection": self.connection.name, "external_order_id": str(payload["id"])}))

    def test_identity_conflict_needs_review_without_partial_records(self):
        external_order_id = str(self.payload()["id"])
        email = self.payload()["billing"]["email"]
        for index in range(2):
            frappe.get_doc({
                "doctype": "DoubleT Contact",
                "first_name": f"Conflict {index}",
                "email": email,
                "contact_owner": self.user.name,
            }).insert()
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, self.payload())
        self.assertTrue(raised.exception.needs_review)
        self.assertFalse(frappe.db.exists(
            "DoubleT WooCommerce Order",
            {"connection": self.connection.name, "external_order_id": external_order_id},
        ))

    def test_identity_resolution_links_candidate_with_audit_then_retries(self):
        email = self.payload()["billing"]["email"]
        contacts = []
        for index in range(2):
            contacts.append(frappe.get_doc({"doctype": "DoubleT Contact", "first_name": f"Candidate {index}", "email": email, "contact_owner": self.user.name}).insert())
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, self.payload())
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"identity-{self.tag}", "order.created", self.payload(), error=raised.exception)
        frappe.set_user("Administrator")
        review = get_identity_review(log.name)
        self.assertEqual({row.name for row in review["candidates"]}, {row.name for row in contacts})
        listed = next(row for row in list_logs(self.connection.name) if row.name == log.name)
        self.assertTrue(listed.can_resolve)
        self.assertFalse(listed.can_retry)
        decision = save_identity_resolution(log.name, "Link Contact", "Verified billing email", contacts[0].name)
        listed = next(row for row in list_logs(self.connection.name) if row.name == log.name)
        self.assertTrue(listed.can_retry)
        result = retry_log(log.name)
        self.assertEqual((result["status"], result["contact"]), ("Success", contacts[0].name))
        audit = frappe.get_doc("DoubleT WooCommerce Resolution", decision["name"])
        self.assertEqual((audit.decided_by, audit.selected_contact), ("Administrator", contacts[0].name))
        self.assertTrue(audit.result.startswith("Success:"))

    def test_identity_resolution_keep_separate_creates_new_guest_contact(self):
        payload = self.payload(id=self.payload()["id"] + 70, customer_id=0)
        email = payload["billing"]["email"]
        for index in range(2):
            frappe.get_doc({"doctype": "DoubleT Contact", "first_name": f"Ambiguous {index}", "email": email, "contact_owner": self.user.name}).insert()
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, payload)
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"separate-{self.tag}", "order.created", payload, error=raised.exception)
        frappe.set_user("Administrator")
        save_identity_resolution(log.name, "Keep Separate", "Confirmed separate guest checkout")
        result = retry_log(log.name)
        self.assertEqual(result["status"], "Success")
        self.assertEqual(frappe.db.count("DoubleT Contact", {"email": email}), 3)
        self.assertFalse(frappe.db.exists("DoubleT WooCommerce Customer", {"connection": self.connection.name, "external_customer_id": "0"}))

    def test_delivery_id_conflict_does_not_overwrite_success(self):
        first_payload = self.payload()
        raw = json.dumps(first_payload, separators=(",", ":")).encode()
        signature = base64.b64encode(hmac.new(b"woo-test-secret-value-1234", raw, hashlib.sha256).digest()).decode()
        headers = {"X-WC-Webhook-Topic": "order.created", "X-WC-Webhook-Delivery-ID": f"conflict-{self.tag}", "X-WC-Webhook-Signature": signature}
        self.assertEqual(self.call_webhook(raw, "application/json", headers)[0], 200)
        changed = self.payload(total="79.00")
        changed_raw = json.dumps(changed, separators=(",", ":")).encode()
        headers["X-WC-Webhook-Signature"] = base64.b64encode(hmac.new(b"woo-test-secret-value-1234", changed_raw, hashlib.sha256).digest()).decode()
        status, response = self.call_webhook(changed_raw, "application/json", headers)
        self.assertEqual((status, response["code"]), (409, "delivery_conflict"))
        log = frappe.get_doc("DoubleT WooCommerce Log", {"connection": self.connection.name, "delivery_id": headers["X-WC-Webhook-Delivery-ID"]})
        self.assertEqual(log.status, "Success")

    def test_failed_delivery_payload_is_protected_and_retryable(self):
        late_sku = f"LATE-{self.tag}"
        payload = self.payload(
            id=self.payload()["id"] + 99,
            line_items=[{**self.payload()["line_items"][0], "sku": late_sku}],
        )
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, payload)
        with _as_execution_user(self.user.name):
            log = _record_log(
                self.connection,
                f"delivery-{self.tag}",
                "order.created",
                payload,
                error=raised.exception,
            )
        encrypted_field_value = frappe.db.get_value("DoubleT WooCommerce Log", log.name, "retry_payload")
        self.assertNotIn(payload["billing"]["email"], encrypted_field_value or "")
        self.assertIn(payload["billing"]["email"], log.get_password("retry_payload"))

        frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": "Late Woo Product",
            "sku": late_sku,
            "product_kind": "Standard",
            "category": self.category.name,
            "price": 80,
            "is_active": 1,
        }).insert()
        frappe.set_user("Administrator")
        result = retry_log(log.name)
        self.assertEqual(result["status"], "Success")
        log.reload()
        self.assertEqual(log.retry_count, 1)
        self.assertFalse(log.get_password("retry_payload", raise_exception=False))

    def test_runtime_revoked_user_fails_closed(self):
        frappe.db.set_value("User", self.user.name, "enabled", 0)
        with self.assertRaises(WooCommerceError) as raised, _as_execution_user(self.user.name):
            _process_payload(self.connection.name, self.payload())
        self.assertEqual(raised.exception.code, "connection_not_ready")
        frappe.db.set_value("User", self.user.name, "enabled", 1)

    def test_expired_retry_is_terminal_and_clears_protected_payload(self):
        error = WooCommerceError("missing_sku", "SKU unavailable")
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"expired-{self.tag}", "order.created", self.payload(), error=error)
        frappe.db.set_value("DoubleT WooCommerce Log", log.name, "retry_expires_at", add_days(now_datetime(), -1))
        frappe.set_user("Administrator")
        result = retry_log(log.name)
        self.assertEqual(result["error_code"], "retry_expired")
        log.reload()
        self.assertFalse(log.get_password("retry_payload", raise_exception=False))
        self.assertFalse(log.retry_expires_at)

    def test_integration_role_cannot_use_generic_mapping_api(self):
        with _as_execution_user(self.user.name):
            processed = _process_payload(self.connection.name, self.payload())
        frappe.set_user(self.user.name)
        mapping = frappe.get_doc({"doctype": "DoubleT WooCommerce Customer", "connection": self.connection.name, "external_customer_id": "777", "contact": processed["contact"], "normalized_email": "generic@example.invalid"})
        with self.assertRaises(frappe.PermissionError):
            mapping.insert()



    def test_review_candidates_intersect_execution_scope_and_recheck_on_retry(self):
        email = self.payload()["billing"]["email"]
        allowed = frappe.get_doc({"doctype": "DoubleT Contact", "first_name": "Allowed", "email": email, "contact_owner": self.user.name}).insert()
        hidden = frappe.get_doc({"doctype": "DoubleT Contact", "first_name": "Hidden", "email": email}).insert()
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"scope-{self.tag}", "order.created", self.payload(), error=WooCommerceError("identity_review", "Ambiguous", needs_review=True))
        review = get_identity_review(log.name)
        self.assertEqual([row.name for row in review["candidates"]], [allowed.name])
        with self.assertRaises(frappe.ValidationError):
            save_identity_resolution(log.name, "Link Contact", "Not readable", hidden.name)
        audit = save_identity_resolution(log.name, "Link Contact", "Allowed at decision time", allowed.name)
        deadline = frappe.db.get_value("DoubleT WooCommerce Log", log.name, "retry_deadline")
        allowed.contact_owner = None
        allowed.save()
        denied = retry_log(log.name)
        self.assertEqual(denied["error_code"], "identity_resolution_denied")
        log.reload()
        self.assertEqual(log.retry_deadline, deadline)
        self.assertTrue(log.get_password("retry_payload", raise_exception=False))
        with self.assertRaises(frappe.ValidationError):
            save_identity_resolution(log.name, "Keep Separate", "Cannot replace immutable audit")
        allowed.contact_owner = self.user.name
        allowed.save()
        result = retry_log(log.name)
        self.assertEqual((result["status"], result["contact"]), ("Success", allowed.name))
        self.assertEqual(frappe.db.count("DoubleT WooCommerce Resolution", {"log": log.name}), 1)
        self.assertEqual(frappe.get_doc("DoubleT WooCommerce Resolution", audit["name"]).reason, "Allowed at decision time")

    def test_review_deadline_and_changed_email_fail_closed(self):
        email = self.payload()["billing"]["email"]
        contact = frappe.get_doc({"doctype": "DoubleT Contact", "first_name": "Stale", "email": email, "contact_owner": self.user.name}).insert()
        with _as_execution_user(self.user.name):
            log = _record_log(self.connection, f"stale-review-{self.tag}", "order.created", self.payload(), error=WooCommerceError("identity_review", "Ambiguous", needs_review=True))
        save_identity_resolution(log.name, "Link Contact", "Original identity", contact.name)
        contact.email = f"changed-{self.tag}@example.invalid"
        contact.save()
        self.assertEqual(retry_log(log.name)["error_code"], "identity_resolution_stale")
        frappe.db.set_value("DoubleT WooCommerce Log", log.name, "retry_deadline", add_days(now_datetime(), -1))
        with self.assertRaises(frappe.ValidationError):
            get_identity_review(log.name)
        self.assertEqual(retry_log(log.name)["error_code"], "retry_expired")

    def test_contact_owner_lookup_search_and_denial(self):
        from doublet_crm.api import contact_owner_query
        matches = contact_owner_query("User", self.user.name, "name", 0, 20)
        self.assertEqual(matches[0][0], self.user.name)
        with _as_execution_user(self.user.name), self.assertRaises(frappe.PermissionError):
            contact_owner_query("User", self.user.name, "name", 0, 20)
        contact = frappe.get_doc({"doctype": "DoubleT Contact", "first_name": "Owner test", "contact_owner": self.user.name}).insert()
        other = frappe.get_doc({"doctype": "User", "email": f"other-{self.tag}@example.invalid", "first_name": "Other", "enabled": 1, "send_welcome_email": 0, "roles": [{"role": "Sales User"}]}).insert()
        with _as_execution_user(self.user.name), self.assertRaises(frappe.PermissionError):
            contact.contact_owner = other.name
            contact.save()
        contact.reload()
        self.user.enabled = 0
        self.user.save()
        contact.contact_owner = other.name
        contact.save()
        contact.contact_owner = self.user.name
        with self.assertRaises(frappe.ValidationError):
            contact.save()
        self.assertEqual(contact_owner_query("User", self.user.name, "name", 0, 20), [])

    def test_verified_delivery_survives_business_error_and_rotation_resets_it(self):
        from doublet_crm.woocommerce import _public_connection, _set_delivery_state, rotate_webhook_secret
        _set_delivery_state(self.connection, "Success")
        self.connection.reload()
        verified_at = self.connection.webhook_verified_at
        _set_delivery_state(self.connection, "Failed", WooCommerceError("identity_review", "Needs review"))
        self.connection.reload()
        public = _public_connection(self.connection)
        self.assertTrue(public["delivery_verified"])
        self.assertEqual(public["webhook_verified_at"], verified_at)
        self.assertEqual(public["last_delivery_status"], "Failed")
        rotate_webhook_secret(self.connection.name)
        self.connection.reload()
        self.assertFalse(_public_connection(self.connection)["delivery_verified"])
        self.assertIsNone(self.connection.webhook_verified_at)


HTTP_TEST_SECRET = "b12-http-concurrency-secret-value"


def setup_http_concurrency_fixture(tag):
    """Create an exact synthetic fixture for the explicit R05 independent-HTTP check."""
    frappe.set_user("Administrator")
    tag = str(tag)
    user = f"b12-http-{tag.lower()}@example.invalid"
    if not frappe.db.exists("User", user):
        frappe.get_doc({"doctype": "User", "email": user, "first_name": "B12 HTTP", "enabled": 1, "send_welcome_email": 0, "roles": [{"role": "Sales User"}, {"role": "WooCommerce Integration"}]}).insert()
    category = f"B12 HTTP {tag}"
    if not frappe.db.exists("DoubleT Product Category", category):
        frappe.get_doc({"doctype": "DoubleT Product Category", "category_name": category}).insert()
    sku = f"R05-{tag}"
    if not frappe.db.exists("DoubleT Product", sku):
        frappe.get_doc({"doctype": "DoubleT Product", "product_name": f"R05 HTTP {tag}", "sku": sku, "product_kind": "Standard", "category": category, "price": 25, "is_active": 1}).insert()
    connection = frappe.db.get_value("DoubleT WooCommerce Connection", {"connection_name": f"B12 HTTP {tag}"}, "name")
    if not connection:
        doc = frappe.get_doc({"doctype": "DoubleT WooCommerce Connection", "connection_name": f"B12 HTTP {tag}", "store_url": f"https://b12-http-{tag.lower()}.example.invalid", "enabled": 1, "default_owner": user, "execution_user": user, "webhook_secret": HTTP_TEST_SECRET}).insert()
        connection = doc.name
    return {"connection": connection, "sku": sku}


def rotate_http_concurrency_fixture(tag):
    frappe.set_user("Administrator")
    name = frappe.db.get_value("DoubleT WooCommerce Connection", {"connection_name": f"B12 HTTP {tag}"}, "name")
    doc = frappe.get_doc("DoubleT WooCommerce Connection", name, for_update=True)
    doc.webhook_secret = "b12-http-rotated-secret-value"
    doc.save()
    return {"connection": name, "delivery_verified": bool(doc.last_delivery_status == "Success")}


def inspect_http_concurrency_fixture(tag):
    connection = frappe.db.get_value("DoubleT WooCommerce Connection", {"connection_name": f"B12 HTTP {tag}"}, "name")
    return {
        "orders": frappe.db.count("DoubleT WooCommerce Order", {"connection": connection}),
        "customers": frappe.db.count("DoubleT WooCommerce Customer", {"connection": connection}),
        "logs": frappe.db.count("DoubleT WooCommerce Log", {"connection": connection}),
        "delivery_status": frappe.db.get_value("DoubleT WooCommerce Connection", connection, "last_delivery_status"),
    }


def cleanup_http_concurrency_fixture(tag):
    frappe.set_user("Administrator")
    connection = frappe.db.get_value("DoubleT WooCommerce Connection", {"connection_name": f"B12 HTTP {tag}"}, "name")
    if connection:
        order_names = frappe.get_all("DoubleT WooCommerce Order", filters={"connection": connection}, pluck="order")
        contact_names = frappe.get_all("DoubleT WooCommerce Customer", filters={"connection": connection}, pluck="contact")
        frappe.db.delete("DoubleT WooCommerce Resolution", {"connection": connection})
        frappe.db.delete("DoubleT WooCommerce Log", {"connection": connection})
        frappe.db.delete("DoubleT WooCommerce Order", {"connection": connection})
        frappe.db.delete("DoubleT WooCommerce Customer", {"connection": connection})
        for order in order_names:
            frappe.db.delete("DoubleT Order Item", {"parent": order})
            frappe.db.delete("DoubleT Order", {"name": order})
        for contact in contact_names:
            frappe.db.delete("DoubleT Contact", {"name": contact})
        frappe.db.delete("DoubleT WooCommerce Connection", {"name": connection})
    sku = f"R05-{tag}"
    frappe.db.delete("DoubleT Product Category Assignment", {"parent": sku})
    frappe.db.delete("DoubleT Product", {"name": sku})
    frappe.db.delete("DoubleT Product Category", {"name": f"B12 HTTP {tag}"})
    frappe.db.delete("User", {"name": f"b12-http-{str(tag).lower()}@example.invalid"})
    return {"cleaned": True}
