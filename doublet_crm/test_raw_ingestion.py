import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api import raw_ingestion


def _make_request(raw_bytes: bytes, signature: str | None = None):
	headers = {}
	if signature is not None:
		headers[raw_ingestion.SIGNATURE_HEADER] = signature
	return SimpleNamespace(
		headers=headers,
		get_data=lambda cache=True: raw_bytes,
	)


class TestRawIngestion(FrappeTestCase):
	def setUp(self):
		self.suffix = frappe.generate_hash(length=6)
		self.secret = f"test-secret-{self.suffix}"
		self.event_id = f"evt_{self.suffix}"
		self.phone = f"09{int(self.suffix, 16) % 100000000:08d}"
		self.email = f"raw_{self.suffix}@example.com"
		self.created_leads = []
		frappe.cache().delete_value(raw_ingestion._idempotency_key(self.event_id))

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.cache().delete_value(raw_ingestion._idempotency_key(self.event_id))
		for name in self.created_leads:
			if frappe.db.exists("DoubleT Lead", name):
				frappe.delete_doc("DoubleT Lead", name, ignore_permissions=True, force=True)

	def test_missing_secret_fails_closed(self):
		body = json.dumps({"event_id": self.event_id, "full_name": "Test User"}).encode("utf-8")
		with (
			patch.dict(frappe.conf, {raw_ingestion.SECRET_CONF_KEY: ""}),
			patch.object(frappe, "request", _make_request(body, "sha256=deadbeef"), create=True),
		):
			with self.assertRaises(frappe.PermissionError):
				raw_ingestion.ingest_raw_lead_webhook()
			self.assertEqual(frappe.local.response.get("http_status_code"), 403)

	def test_missing_or_invalid_signature_rejected(self):
		body = json.dumps({"event_id": self.event_id, "full_name": "Test User"}).encode("utf-8")
		with patch.dict(frappe.conf, {raw_ingestion.SECRET_CONF_KEY: self.secret}):
			# Missing signature header
			with patch.object(frappe, "request", _make_request(body, None), create=True):
				with self.assertRaises(frappe.PermissionError):
					raw_ingestion.ingest_raw_lead_webhook()
				self.assertEqual(frappe.local.response.get("http_status_code"), 403)

			# Wrong signature digest
			with patch.object(frappe, "request", _make_request(body, "sha256=0000"), create=True):
				with self.assertRaises(frappe.PermissionError):
					raw_ingestion.ingest_raw_lead_webhook()
				self.assertEqual(frappe.local.response.get("http_status_code"), 403)

	def test_valid_payload_enqueues_and_deduplicates_event_id(self):
		payload = {
			"event_id": self.event_id,
			"customer_name": "Nguyễn Văn Raw",
			"tel": f"+84 {self.phone[1:]}",
		}
		raw_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
		sig = "sha256=" + raw_ingestion.compute_signature(self.secret, raw_bytes)

		with (
			patch.dict(frappe.conf, {raw_ingestion.SECRET_CONF_KEY: self.secret}),
			patch.object(frappe, "request", _make_request(raw_bytes, sig), create=True),
			patch.object(frappe, "enqueue") as mock_enqueue,
		):
			first = raw_ingestion.ingest_raw_lead_webhook()
			self.assertEqual(first, {"status": "queued", "event_id": self.event_id})
			self.assertEqual(frappe.local.response.get("http_status_code"), 202)
			mock_enqueue.assert_called_once_with(
				raw_ingestion.WORKER_METHOD,
				queue="short",
				payload=payload,
				event_id=self.event_id,
			)

			# Retry with same event_id must NOT enqueue again
			second = raw_ingestion.ingest_raw_lead_webhook()
			self.assertEqual(second, {"status": "duplicate", "event_id": self.event_id})
			self.assertEqual(mock_enqueue.call_count, 1)

	def test_worker_normalizes_payload_creates_lead_and_deduplicates(self):
		payload = {
			"customer_name": f"Trần Thị Raw {self.suffix}",
			"tel": f"+84-{self.phone[1:]}",
			"mail": self.email.upper(),
			"company": "Công ty Raw Demo",
			"message": "Cần tư vấn tích hợp webhook",
		}

		res = raw_ingestion.process_raw_lead_payload(payload, event_id=self.event_id)
		self.assertEqual(res["status"], "created")
		lead_name = res["lead"]
		self.created_leads.append(lead_name)

		doc = frappe.get_doc("DoubleT Lead", lead_name)
		self.assertEqual(doc.first_name, "Trần")
		self.assertEqual(doc.last_name, f"Thị Raw {self.suffix}")
		self.assertEqual(doc.phone, self.phone)
		self.assertEqual(doc.email, self.email)
		self.assertEqual(doc.company_name, "Công ty Raw Demo")
		self.assertEqual(doc.utm_source, "direct")
		self.assertEqual(doc.utm_medium, "webhook_raw")
		self.assertEqual(doc.status, "NEW")
		self.assertIn(self.event_id, doc.notes)

		# Duplicate payload with alternate keys and raw +84 phone must be ignored
		dup = raw_ingestion.process_raw_lead_payload(
			{
				"full_name": "Người Khác",
				"phone": f"+84 {self.phone[1:]}",
				"email": "other@example.com",
			},
			event_id=f"{self.event_id}_dup",
		)
		self.assertEqual(dup["status"], "duplicate")
		self.assertEqual(dup["lead"], lead_name)
