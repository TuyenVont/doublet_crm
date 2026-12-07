from types import SimpleNamespace
from unittest.mock import patch

import frappe
import requests
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.n8n import (
	dispatch_lead_event,
	get_logs,
	get_settings,
	retry_log,
	save_settings,
	test_connection,
)


class TestN8nIntegration(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.tag = frappe.generate_hash(length=8)
		self.sales_user = frappe.get_doc(
			{
				"doctype": "User",
				"email": f"n8n-sales-{self.tag}@example.invalid",
				"first_name": "N8N Sales",
				"enabled": 1,
				"send_welcome_email": 0,
				"roles": [{"role": "Sales User"}],
			}
		).insert()
		self.system_manager = frappe.get_doc(
			{
				"doctype": "User",
				"email": f"n8n-admin-{self.tag}@example.invalid",
				"first_name": "N8N Admin",
				"enabled": 1,
				"send_welcome_email": 0,
				"roles": [{"role": "System Manager"}],
			}
		).insert()

	def test_settings_save_and_preserve_secret(self):
		frappe.set_user(self.system_manager.name)
		saved = save_settings(
			enabled=1,
			webhook_url="https://n8n.example.invalid/webhook/lead",
			auth_header_name="X-Custom-Token",
			auth_secret="super-secret-123",
			trigger_on_lead_create=1,
			trigger_on_lead_update=1,
		)
		self.assertTrue(saved["enabled"])
		self.assertEqual(saved["webhook_url"], "https://n8n.example.invalid/webhook/lead")
		self.assertEqual(saved["auth_header_name"], "X-Custom-Token")
		self.assertTrue(saved["auth_secret_configured"])
		self.assertNotIn("auth_secret", saved)

		# Blank secret preserves existing secret
		updated = save_settings(
			enabled=1,
			webhook_url="https://n8n.example.invalid/webhook/lead-v2",
			auth_header_name="X-Custom-Token",
			auth_secret="",
			trigger_on_lead_create=1,
			trigger_on_lead_update=0,
		)
		self.assertTrue(updated["auth_secret_configured"])
		self.assertFalse(updated["trigger_on_lead_update"])
		doc = frappe.get_single("DoubleT n8n Settings")
		self.assertEqual(doc.get_password("auth_secret"), "super-secret-123")

		loaded = get_settings()
		self.assertEqual(loaded["webhook_url"], "https://n8n.example.invalid/webhook/lead-v2")

	def test_settings_rejects_invalid_url_when_enabled(self):
		frappe.set_user(self.system_manager.name)
		with self.assertRaises(frappe.ValidationError):
			save_settings(enabled=1, webhook_url="not-a-url")

	def test_non_admin_blocked_from_all_n8n_apis(self):
		log = frappe.get_doc(
			{
				"doctype": "DoubleT n8n Log",
				"event": "lead.created",
				"status": "Failed",
			}
		).insert()

		for user in (self.sales_user.name, "Guest"):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError):
				get_settings()
			with self.assertRaises(frappe.PermissionError):
				save_settings(enabled=0, webhook_url="")
			with self.assertRaises(frappe.PermissionError):
				test_connection()
			with self.assertRaises(frappe.PermissionError):
				get_logs()
			with self.assertRaises(frappe.PermissionError):
				retry_log(log.name)

	def test_connection_success_and_failure(self):
		frappe.set_user(self.system_manager.name)
		save_settings(
			enabled=1,
			webhook_url="https://n8n.example.invalid/webhook/test",
			auth_header_name="X-DoubleT-Secret",
			auth_secret="tok-999",
		)

		with patch("doublet_crm.api.n8n.requests.post") as mock_post:
			mock_post.return_value = SimpleNamespace(status_code=200, text='{"ok": true}')
			res = test_connection()
			self.assertTrue(res["ok"])
			self.assertEqual(res["http_status"], 200)
			_, kwargs = mock_post.call_args
			self.assertEqual(kwargs["headers"]["X-DoubleT-Secret"], "tok-999")
			self.assertEqual(kwargs["json"]["event"], "test")

		with patch("doublet_crm.api.n8n.requests.post", side_effect=requests.Timeout("timed out")):
			res = test_connection()
			self.assertFalse(res["ok"])
			self.assertEqual(res["status"], "Failed")
			self.assertIn("timed out", res["error_message"])

	def test_lead_hooks_enqueue_and_never_block_lead_save(self):
		frappe.set_user("Administrator")
		save_settings(
			enabled=1,
			webhook_url="https://n8n.example.invalid/webhook/lead",
			trigger_on_lead_create=1,
			trigger_on_lead_update=1,
		)

		with patch("doublet_crm.api.n8n.frappe.enqueue") as mock_enqueue:
			lead = frappe.get_doc(
				{
					"doctype": "DoubleT Lead",
					"first_name": f"N8NLead-{self.tag}",
					"email": f"lead-{self.tag}@example.invalid",
				}
			).insert()
			mock_enqueue.assert_called_once()
			_, kwargs = mock_enqueue.call_args
			self.assertEqual(kwargs["lead_name"], lead.name)
			self.assertEqual(kwargs["event"], "lead.created")

		with patch("doublet_crm.api.n8n.frappe.enqueue") as mock_enqueue:
			lead.company_name = "Updated Co"
			lead.save()
			mock_enqueue.assert_called_once()
			_, kwargs = mock_enqueue.call_args
			self.assertEqual(kwargs["lead_name"], lead.name)
			self.assertEqual(kwargs["event"], "lead.updated")

		# Even if enqueue raises, Lead insert still succeeds
		with patch("doublet_crm.api.n8n.frappe.enqueue", side_effect=RuntimeError("queue down")):
			lead2 = frappe.get_doc(
				{
					"doctype": "DoubleT Lead",
					"first_name": f"N8NLead2-{self.tag}",
				}
			).insert()
			self.assertTrue(lead2.name)

	def test_dispatch_log_and_retry(self):
		frappe.set_user("Administrator")
		save_settings(
			enabled=1,
			webhook_url="https://n8n.example.invalid/webhook/lead",
			auth_header_name="X-DoubleT-Secret",
			auth_secret="retry-secret",
		)
		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"LogLead-{self.tag}",
			}
		).insert()

		with patch("doublet_crm.api.n8n.requests.post", side_effect=requests.ConnectionError("unreachable")):
			log_name = dispatch_lead_event(lead.name, "lead.created")
		self.assertTrue(log_name)

		logs = get_logs(limit=20)
		target = next(row for row in logs if row["name"] == log_name)
		self.assertEqual(target["status"], "Failed")
		self.assertEqual(target["lead_name"], lead.name)
		self.assertEqual(target["retry_count"], 0)
		self.assertIn("unreachable", target["error_message"])

		with patch("doublet_crm.api.n8n.requests.post") as mock_post:
			mock_post.return_value = SimpleNamespace(status_code=200, text="accepted")
			retried = retry_log(log_name)
			self.assertEqual(retried["status"], "Success")
			self.assertEqual(retried["http_status"], 200)
			self.assertEqual(retried["retry_count"], 1)
			_, kwargs = mock_post.call_args
			self.assertEqual(kwargs["json"], {"lead_name": lead.name, "event": "lead.created"})
			self.assertEqual(kwargs["headers"]["X-DoubleT-Secret"], "retry-secret")
