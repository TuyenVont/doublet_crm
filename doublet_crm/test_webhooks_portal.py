import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.webhooks import (
	delete_webhook,
	get_webhook_log_detail,
	list_webhook_doctypes,
	list_webhook_logs,
	list_webhooks,
	save_webhook,
	toggle_webhook,
)


class TestWebhooksPortal(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sys_mgr = self._make_user(f"wh-admin-{self.unique}@example.com", "System Manager")
		self.sales_user = self._make_user(f"wh-sales-{self.unique}@example.com", "Sales User")
		self.created_webhooks = []
		self.created_logs = []

	def tearDown(self):
		frappe.set_user("Administrator")
		for log_name in self.created_logs:
			if frappe.db.exists("Webhook Request Log", log_name):
				frappe.delete_doc("Webhook Request Log", log_name, force=1)
		for wh_name in self.created_webhooks:
			if frappe.db.exists("Webhook", wh_name):
				frappe.delete_doc("Webhook", wh_name, force=1)

	def _make_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "WH",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def test_rbac_blocks_guest_and_sales_user(self):
		payload = {
			"webhook_doctype": "DoubleT Lead",
			"webhook_docevent": "after_insert",
			"request_url": f"https://example.com/wh/{self.unique}",
			"request_method": "POST",
		}
		for user in ("Guest", self.sales_user):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError):
				list_webhooks()
			with self.assertRaises(frappe.PermissionError):
				list_webhook_doctypes()
			with self.assertRaises(frappe.PermissionError):
				save_webhook(payload)
			with self.assertRaises(frappe.PermissionError):
				toggle_webhook("nonexistent-webhook", 0)
			with self.assertRaises(frappe.PermissionError):
				list_webhook_logs()
			with self.assertRaises(frappe.PermissionError):
				get_webhook_log_detail("nonexistent-log")
			with self.assertRaises(frappe.PermissionError):
				delete_webhook("nonexistent-webhook")

	def test_list_webhook_doctypes_prioritizes_doublet_crm(self):
		frappe.set_user(self.sys_mgr)
		rows = list_webhook_doctypes()
		self.assertTrue(len(rows) > 0)
		modules = [row["module"] for row in rows]
		crm_indices = [i for i, m in enumerate(modules) if m == "DoubleT CRM"]
		non_crm_indices = [i for i, m in enumerate(modules) if m != "DoubleT CRM"]
		self.assertTrue(len(crm_indices) > 0)
		if non_crm_indices:
			self.assertLess(max(crm_indices), min(non_crm_indices))
		names = {row["name"] for row in rows}
		self.assertIn("DoubleT Lead", names)
		self.assertIn("User", names)

	def test_crud_secret_preservation_and_toggle(self):
		frappe.set_user(self.sys_mgr)

		created = save_webhook(
			{
				"webhook_doctype": "DoubleT Lead",
				"webhook_docevent": "after_insert",
				"request_url": f"https://example.com/wh/{self.unique}",
				"request_method": "POST",
				"request_structure": "JSON",
				"webhook_json": '{"name": "{{ doc.name }}"}',
				"condition": "doc.status == 'Open'",
				"webhook_headers": [
					{"key": "X-Custom-Source", "value": "DoubleT"},
					{"key": "X-Env", "value": "QA"},
				],
				"enabled": 1,
				"enable_security": 1,
				"webhook_secret": "initial-secret-123",
			}
		)
		wh_name = created["name"]
		self.created_webhooks.append(wh_name)

		self.assertEqual(created["webhook_doctype"], "DoubleT Lead")
		self.assertEqual(created["webhook_docevent"], "after_insert")
		self.assertEqual(created["condition"], "doc.status == 'Open'")
		self.assertEqual(
			created["webhook_headers"],
			[
				{"key": "X-Custom-Source", "value": "DoubleT"},
				{"key": "X-Env", "value": "QA"},
			],
		)
		self.assertTrue(created["enabled"])
		self.assertTrue(created["enable_security"])
		self.assertTrue(created["has_secret"])
		self.assertNotIn("webhook_secret", created)

		listed = list_webhooks()
		match = next((row for row in listed if row["name"] == wh_name), None)
		self.assertIsNotNone(match)
		self.assertEqual(match["condition"], "doc.status == 'Open'")
		self.assertEqual(
			match["webhook_headers"],
			[
				{"key": "X-Custom-Source", "value": "DoubleT"},
				{"key": "X-Env", "value": "QA"},
			],
		)
		self.assertTrue(match["has_secret"])
		self.assertNotIn("webhook_secret", match)

		# Updating with blank secret keeps the existing secret intact.
		updated = save_webhook(
			{
				"name": wh_name,
				"webhook_doctype": "DoubleT Lead",
				"webhook_docevent": "after_insert",
				"request_url": f"https://example.com/wh-updated/{self.unique}",
				"request_method": "PUT",
				"request_structure": "JSON",
				"webhook_json": '{"name": "{{ doc.name }}", "status": "updated"}',
				"condition": "doc.status == 'Qualified'",
				"webhook_headers": [{"key": "X-Custom-Source", "value": "Updated"}],
				"enabled": 1,
				"enable_security": 1,
				"webhook_secret": "",
			}
		)
		self.assertEqual(updated["webhook_docevent"], "after_insert")
		self.assertEqual(updated["request_method"], "PUT")
		self.assertEqual(updated["condition"], "doc.status == 'Qualified'")
		self.assertEqual(
			updated["webhook_headers"],
			[{"key": "X-Custom-Source", "value": "Updated"}],
		)
		doc = frappe.get_doc("Webhook", wh_name)
		self.assertEqual(doc.get_password("webhook_secret"), "initial-secret-123")

		# Updating with a new non-empty secret replaces it.
		save_webhook(
			{
				"name": wh_name,
				"webhook_doctype": "DoubleT Lead",
				"webhook_docevent": "after_insert",
				"request_url": f"https://example.com/wh-updated/{self.unique}",
				"request_method": "PUT",
				"request_structure": "JSON",
				"webhook_json": '{"name": "{{ doc.name }}"}',
				"enabled": 1,
				"enable_security": 1,
				"webhook_secret": "rotated-secret-456",
			}
		)
		doc.reload()
		self.assertEqual(doc.get_password("webhook_secret"), "rotated-secret-456")

		# Toggle off and back on.
		toggled_off = toggle_webhook(wh_name, 0)
		self.assertFalse(toggled_off["enabled"])
		toggled_on = toggle_webhook(wh_name, 1)
		self.assertTrue(toggled_on["enabled"])

		# Reject invalid URL and invalid event.
		with self.assertRaises(frappe.ValidationError):
			save_webhook(
				{
					"webhook_doctype": "DoubleT Lead",
					"webhook_docevent": "after_insert",
					"request_url": "ftp://example.com/bad",
				}
			)
		with self.assertRaises(frappe.ValidationError):
			save_webhook(
				{
					"webhook_doctype": "DoubleT Lead",
					"webhook_docevent": "invalid_event",
					"request_url": "https://example.com/ok",
				}
			)

		# Delete webhook and confirm removal.
		deleted = delete_webhook(wh_name)
		self.assertEqual(deleted, {"name": wh_name, "deleted": True})
		self.assertFalse(frappe.db.exists("Webhook", wh_name))
		with self.assertRaises(frappe.DoesNotExistError):
			delete_webhook(wh_name)

	def test_list_webhook_logs_filtering(self):
		frappe.set_user(self.sys_mgr)
		created = save_webhook(
			{
				"webhook_doctype": "DoubleT Deal",
				"webhook_docevent": "on_update",
				"request_url": f"https://example.com/wh-log/{self.unique}",
				"request_method": "POST",
			}
		)
		wh_name = created["name"]
		self.created_webhooks.append(wh_name)

		log_ok = frappe.get_doc(
			{
				"doctype": "Webhook Request Log",
				"webhook": wh_name,
				"reference_document": f"DEAL-{self.unique}",
				"headers": '{"Content-Type": "application/json"}',
				"data": '{"deal": "ok"}',
				"url": f"https://example.com/wh-log/{self.unique}",
				"response": '{"ok": true}',
				"error": "",
			}
		).insert(ignore_permissions=True)
		self.created_logs.append(log_ok.name)

		log_err = frappe.get_doc(
			{
				"doctype": "Webhook Request Log",
				"webhook": wh_name,
				"reference_document": f"DEAL-ERR-{self.unique}",
				"headers": '{"X-Test": "1"}',
				"data": '{"deal": "err"}',
				"url": f"https://example.com/wh-err/{self.unique}",
				"response": "",
				"error": f"Timeout failure {self.unique}",
			}
		).insert(ignore_permissions=True)
		self.created_logs.append(log_err.name)

		# Basic webhook filter
		logs = list_webhook_logs(webhook=wh_name, limit=20)
		log_names = {r["name"] for r in logs}
		self.assertIn(log_ok.name, log_names)
		self.assertIn(log_err.name, log_names)

		# Status filter: ok vs error
		ok_logs = list_webhook_logs(webhook=wh_name, status="ok", limit=20)
		self.assertEqual({r["name"] for r in ok_logs}, {log_ok.name})
		err_logs = list_webhook_logs(webhook=wh_name, status="error", limit=20)
		self.assertEqual({r["name"] for r in err_logs}, {log_err.name})

		# Search filter (by reference_document and error text)
		search_ref = list_webhook_logs(webhook=wh_name, search=f"DEAL-ERR-{self.unique}", limit=20)
		self.assertEqual({r["name"] for r in search_ref}, {log_err.name})
		search_err = list_webhook_logs(webhook=wh_name, search="Timeout failure", limit=20)
		self.assertEqual({r["name"] for r in search_err}, {log_err.name})

		# Date range filter
		today_logs = list_webhook_logs(webhook=wh_name, date_range="today", limit=20)
		self.assertTrue({log_ok.name, log_err.name}.issubset({r["name"] for r in today_logs}))

		# Invalid filter validation
		with self.assertRaises(frappe.ValidationError):
			list_webhook_logs(status="unknown")
		with self.assertRaises(frappe.ValidationError):
			list_webhook_logs(date_range="999d")

		# Detail endpoint returns full headers/data/response/error and derived reference_doctype
		detail = get_webhook_log_detail(log_ok.name)
		self.assertEqual(detail["name"], log_ok.name)
		self.assertEqual(detail["webhook"], wh_name)
		self.assertEqual(detail["reference_doctype"], "DoubleT Deal")
		self.assertEqual(detail["reference_document"], f"DEAL-{self.unique}")
		self.assertEqual(detail["headers"], '{"Content-Type": "application/json"}')
		self.assertEqual(detail["data"], '{"deal": "ok"}')
		self.assertEqual(detail["response"], '{"ok": true}')
		self.assertEqual(detail["error"], "")
		self.assertIn("creation", detail)
