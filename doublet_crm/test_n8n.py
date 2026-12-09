import json
from io import BytesIO
from time import time
from uuid import uuid4
from unittest.mock import patch

import frappe
import requests
from frappe.tests.utils import FrappeTestCase
from frappe.utils.password import remove_encrypted_password
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from doublet_crm.api.n8n import (
	AUTH_HMAC,
	SIGNATURE_HEADER,
	TIMESTAMP_HEADER,
	deliver_log,
	dispatch_lead_event,
	get_lead_sync_status,
	get_logs,
	get_settings,
	on_lead_after_insert,
	on_lead_on_update,
	retry_log,
	save_settings,
	sign,
	test_connection,
	trigger_lead_copilot,
)
from doublet_crm.api.n8n_callbacks import notification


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

	def settings(self, auth_mode="Header", updates=True):
		return save_settings(
			enabled=1, webhook_url="https://n8n.example.invalid/webhook/lead",
			auth_mode=auth_mode, auth_secret="qa-integration-secret",
			trigger_on_lead_create=1, trigger_on_lead_update=updates,
		)

	def lead(self):
		return frappe.get_doc({
			"doctype": "DoubleT Lead", "first_name": f"Webhook {self.tag}", "company_name": "First company",
		}).insert()

	def response(self, status=200, content=b'{"status":"ready"}'):
		response = requests.Response()
		response.status_code = status
		response.raw = BytesIO(content)
		return response

	def callback(self, log, operation="claim", token=None, invalid=False, stale=False):
		timestamp = str(int(time()) - (400 if stale else 0))
		raw = json.dumps({
			"operation": operation, "idempotency_key": log.idempotency_key, "claim_token": token or uuid4().hex,
		}).encode()
		headers = {
			TIMESTAMP_HEADER: timestamp,
			SIGNATURE_HEADER: sign(
				"qa-integration-secret", timestamp, raw, scope="" if invalid else "callback.",
			),
		}
		request = Request(EnvironBuilder(method="POST", data=raw, headers=headers).get_environ())
		with patch.object(frappe.local, "request", request, create=True):
			return notification()["status"]

	def test_settings_require_secret_and_disallow_unsafe_header_and_url(self):
		remove_encrypted_password("DoubleT n8n Settings", "DoubleT n8n Settings", "auth_secret")
		for fields in (
			{"enabled": 1, "webhook_url": "https://n8n.example.invalid/webhook", "auth_secret": ""},
			{"enabled": 1, "webhook_url": "https://user:secret@n8n.example.invalid/webhook", "auth_secret": "test"},
			{"enabled": 1, "webhook_url": "https://n8n.example.invalid/webhook?token=test", "auth_secret": "test"},
			{"enabled": 1, "webhook_url": "https://n8n.example.invalid/webhook", "auth_secret": "test", "auth_header_name": "Host"},
		):
			with self.subTest(fields=fields), self.assertRaises(frappe.ValidationError):
				save_settings(**fields)

	def test_connection_header_and_hmac_auth_and_secret_redaction(self):
		frappe.set_user(self.system_manager.name)
		self.settings()
		with patch("doublet_crm.api.n8n.requests.post", return_value=self.response(content=b"qa-integration-secret")) as post:
			result = test_connection()
			args = post.call_args.kwargs
			self.assertTrue(result["ok"])
			self.assertEqual(args["headers"]["X-DoubleT-Secret"], "qa-integration-secret")
			self.assertEqual(json.loads(args["data"])["event"], "test")
			self.assertFalse(args["allow_redirects"])
			self.assertNotIn("qa-integration-secret", str(result))

		self.settings(AUTH_HMAC)
		with patch("doublet_crm.api.n8n.requests.post", return_value=self.response()) as post:
			self.assertTrue(test_connection()["ok"])
			args = post.call_args.kwargs
			headers = args["headers"]
			self.assertNotIn("X-DoubleT-Secret", headers)
			self.assertEqual(headers[SIGNATURE_HEADER], sign("qa-integration-secret", headers[TIMESTAMP_HEADER], args["data"]))

		with patch("doublet_crm.api.n8n.requests.post", return_value=self.response(content=b'{"status":"unexpected"}')):
			self.assertFalse(test_connection()["ok"])
		with patch("doublet_crm.api.n8n.requests.post", side_effect=requests.Timeout("qa-integration-secret")):
			result = test_connection()
			self.assertEqual(result["error_message"], "Webhook request timed out")
			self.assertNotIn("qa-integration-secret", str(result))

	def test_lead_hooks_capture_distinct_revisions_and_ignore_repeats(self):
		self.settings()
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			lead = self.lead()
			on_lead_after_insert(lead)
			self.assertEqual(enqueue.call_count, 1)
			first_id = enqueue.call_args.kwargs["log_name"]
			self.assertTrue(enqueue.call_args.kwargs["enqueue_after_commit"])
			lead.save()
			self.assertEqual(enqueue.call_count, 1)
			lead.company_name = "Updated company"
			lead.save()
			on_lead_on_update(lead)
			self.assertEqual(enqueue.call_count, 2)
			second_id = enqueue.call_args.kwargs["log_name"]
		first = frappe.get_doc("DoubleT n8n Log", first_id)
		second = frappe.get_doc("DoubleT n8n Log", second_id)
		self.assertNotEqual(first.idempotency_key, second.idempotency_key)
		snapshot = json.loads(first.payload_json)
		self.assertEqual(snapshot["schema_version"], 1)
		self.assertEqual(snapshot["lead"]["company_name"], "First company")
		self.assertEqual(snapshot["lead"]["scoring"], {"score": None, "threshold": None, "qualified": None})
		self.assertTrue(snapshot["lead"]["url"].endswith(f"/doublet-crm/leads/{lead.name}"))
		self.assertNotIn("auth_secret", snapshot)
		self.assertEqual(json.loads(second.payload_json)["lead"]["status"], "NEW")

		with patch("doublet_crm.api.n8n.frappe.enqueue", side_effect=RuntimeError("queue down")):
			self.assertTrue(self.lead().name)

	def test_manager_retry_is_queued_once_and_reuses_snapshot_and_key(self):
		self.settings(updates=False)
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			lead = self.lead()
		log_name = enqueue.call_args.kwargs["log_name"]
		lead.company_name = "Changed after event"
		lead.save()

		with patch.object(frappe.db, "commit"), patch(
			"doublet_crm.api.n8n.requests.post", side_effect=requests.ConnectionError("qa-integration-secret"),
		) as post:
			deliver_log(log_name)
			deliver_log(log_name)
			post.assert_called_once()
			first_body = post.call_args.kwargs["data"]
		frappe.set_user(self.system_manager.name)
		failed = next(row for row in get_logs() if row["name"] == log_name)
		self.assertEqual((failed["status"], failed["error_message"]), ("Failed", "Webhook transport failed"))
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			queued = retry_log(log_name)
			repeated = retry_log(log_name)
			self.assertEqual(queued["status"], "Queued")
			self.assertEqual(repeated["retry_count"], 1)
			enqueue.assert_called_once()
		with patch.object(frappe.db, "commit"), patch(
			"doublet_crm.api.n8n.requests.post", return_value=self.response(),
		) as post:
			deliver_log(log_name)
			args = post.call_args.kwargs
			self.assertEqual(args["data"], first_body)
			self.assertEqual(args["headers"]["Idempotency-Key"], failed["idempotency_key"])
		self.assertEqual(retry_log(log_name)["status"], "Success")

	def test_signed_callback_reserves_once_and_confirms_delivery(self):
		self.settings(AUTH_HMAC)
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			self.lead()
		log = frappe.get_doc("DoubleT n8n Log", enqueue.call_args.kwargs["log_name"])
		first, rejected = uuid4().hex, uuid4().hex
		with self.assertRaises(frappe.PermissionError):
			self.callback(log, token=first, invalid=True)
		with self.assertRaises(frappe.PermissionError):
			self.callback(log, token=first, stale=True)
		with self.assertRaises(frappe.PermissionError):
			self.callback(log, token=first)

		def receiver(*args, **kwargs):
			self.assertEqual(self.callback(log, token=rejected), "claimed")
			self.assertEqual(self.callback(log, token=rejected), "pending")
			self.assertEqual(self.callback(log, "release", rejected), "released")
			self.assertEqual(self.callback(log, token=first), "claimed")
			with self.assertRaises(frappe.PermissionError):
				self.callback(log, "sent", rejected)
			self.assertEqual(self.callback(log, "sent", first), "sent")
			self.assertEqual(self.callback(log, "sent", first), "sent")
			return self.response(content=b'{"status":"sent"}')

		with patch.object(frappe.db, "commit"), patch("doublet_crm.api.n8n.requests.post", side_effect=receiver):
			deliver_log(log.name)
		self.assertEqual(self.callback(log), "already_sent")
		log.reload()
		self.assertEqual((log.status, log.notification_state, log.http_status), ("Success", "Sent", 200))
		self.assertFalse(retry_log(log.name)["can_retry"])

	def test_ambiguous_telegram_outcome_disables_retry(self):
		self.settings(AUTH_HMAC)
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			self.lead()
		log = frappe.get_doc("DoubleT n8n Log", enqueue.call_args.kwargs["log_name"])

		def receiver(*args, **kwargs):
			self.assertEqual(self.callback(log), "claimed")
			raise requests.Timeout("Telegram may have accepted the message")

		with patch.object(frappe.db, "commit"), patch("doublet_crm.api.n8n.requests.post", side_effect=receiver):
			deliver_log(log.name)
		failed = retry_log(log.name)
		self.assertEqual((failed["status"], failed["notification_state"]), ("Failed", "Claimed"))
		self.assertFalse(failed["can_retry"])


	# --- Worker argument regression (frappe.enqueue swallows top-level `event=`) ---

	def test_enqueue_never_passes_top_level_event_and_worker_job_executes(self):
		self.settings()
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			lead = self.lead()
			on_lead_after_insert(lead)
		self.assertNotIn("event", enqueue.call_args.kwargs)

		frappe.set_user(self.system_manager.name)
		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			self.assertEqual(trigger_lead_copilot(lead.name), {"queued": True})
		kwargs = enqueue.call_args.kwargs
		self.assertNotIn("event", kwargs)
		self.assertEqual(kwargs["event_name"], "lead.updated")
		self.assertEqual(kwargs["lead_name"], lead.name)

		# Run the job body exactly as the worker would, with both spellings.
		frappe.set_user("Administrator")
		job_kwargs = {k: v for k, v in kwargs.items() if k not in ("queue", "enqueue_after_commit")}
		with patch.object(frappe.db, "commit"), patch(
			"doublet_crm.api.n8n.requests.post", return_value=self.response(),
		) as post:
			dispatch_lead_event(**job_kwargs)
			dispatch_lead_event(lead.name, "lead.created")
			dispatch_lead_event(lead.name, event_name="lead.created")
		self.assertEqual(post.call_count, 2)  # manual run + one deduped lead.created
		self.assertIsNone(dispatch_lead_event(lead.name, event="bad.event"))
		self.assertIsNone(dispatch_lead_event(lead.name))

	# --- Automation policy ---

	def test_policy_defaults_validation_and_signed_payload(self):
		frappe.set_user(self.system_manager.name)
		frappe.db.sql(
			"delete from `tabSingles` where doctype='DoubleT n8n Settings' and field in %s",
			(("warm_threshold", "hot_threshold", "warm_sla_hours", "hot_sla_hours", "enable_ai_copilot", "enable_telegram_alert"),),
		)
		saved = self.settings(AUTH_HMAC)
		self.assertEqual(
			{k: saved[k] for k in ("warm_threshold", "hot_threshold", "warm_sla_hours", "hot_sla_hours")},
			{"warm_threshold": 40, "hot_threshold": 70, "warm_sla_hours": 24, "hot_sla_hours": 4},
		)
		self.assertTrue(saved["enable_ai_copilot"])
		self.assertFalse(saved["enable_telegram_alert"])
		self.assertNotIn("auth_secret", saved)

		for bad in (
			{"warm_threshold": 70, "hot_threshold": 70}, {"warm_threshold": -1}, {"hot_threshold": 101},
			{"warm_sla_hours": 0}, {"hot_sla_hours": -2},
		):
			with self.subTest(bad=bad), self.assertRaises(frappe.ValidationError):
				save_settings(enabled=1, webhook_url="https://n8n.example.invalid/webhook/lead", **bad)

		updated = save_settings(
			enabled=1, webhook_url="https://n8n.example.invalid/webhook/lead", auth_mode=AUTH_HMAC,
			warm_threshold=30, hot_threshold=80, warm_sla_hours=12, hot_sla_hours=2,
			enable_ai_copilot=0, enable_telegram_alert=1,
		)
		self.assertEqual((updated["warm_threshold"], updated["hot_threshold"]), (30, 80))
		self.assertEqual((updated["enable_ai_copilot"], updated["enable_telegram_alert"]), (False, True))

		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			frappe.set_user("Administrator")
			self.lead()
		log = frappe.get_doc("DoubleT n8n Log", enqueue.call_args.kwargs["log_name"])
		policy = json.loads(log.payload_json)["policy"]
		self.assertEqual(policy, {
			"warm_threshold": 30, "hot_threshold": 80, "warm_sla_hours": 12, "hot_sla_hours": 2,
			"enable_ai_copilot": False, "enable_telegram_alert": True,
		})
		with patch.object(frappe.db, "commit"), patch(
			"doublet_crm.api.n8n.requests.post", return_value=self.response(),
		) as post:
			deliver_log(log.name)
		args = post.call_args.kwargs
		self.assertEqual(json.loads(args["data"])["policy"], policy)
		headers = args["headers"]
		self.assertEqual(headers[SIGNATURE_HEADER], sign("qa-integration-secret", headers[TIMESTAMP_HEADER], args["data"]))

	# --- Lead sync status / trigger / notification ---

	def test_lead_sync_status_and_trigger_are_permission_checked_and_safe(self):
		self.settings()
		with patch("doublet_crm.api.n8n.frappe.enqueue"):
			lead = self.lead()
		status = get_lead_sync_status(lead.name)
		self.assertEqual(set(status), {"enabled", "last_status", "last_event", "last_time", "open_ai_tasks_count"})
		self.assertEqual(status["last_event"], "lead.created")
		self.assertEqual(status["last_status"], "Queued")
		self.assertNotIn("qa-integration-secret", str(status))
		self.assertNotIn("n8n.example.invalid", str(status))

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_lead_sync_status(lead.name)
		with self.assertRaises(frappe.PermissionError):
			trigger_lead_copilot(lead.name)

	def test_lead_task_creates_notification_and_realtime_without_blocking(self):
		def task(**extra):
			return frappe.get_doc({
				"doctype": "DoubleT Task", "title": "AI follow up", "status": "Todo",
				"reference_doctype": "DoubleT Lead", "reference_docname": lead.name, **extra,
			}).insert()

		lead = self.lead()
		with patch("doublet_crm.api.n8n.frappe.publish_realtime") as publish:
			created = task(assigned_to=self.sales_user.name)
			events = [call.args for call in publish.call_args_list]
		self.assertIn(("doublet_lead_ai_updated", {"lead_name": lead.name, "task_name": created.name}), events)
		self.assertTrue(frappe.db.exists("Notification Log", {
			"for_user": self.sales_user.name, "document_type": "DoubleT Task", "document_name": created.name,
		}))

		before = frappe.db.count("Notification Log")
		with patch("doublet_crm.api.n8n.frappe.publish_realtime") as publish:
			task()
			task(assigned_to="Guest")
		self.assertEqual(frappe.db.count("Notification Log"), before)
		self.assertNotIn("doublet_lead_ai_updated", [call.args[0] for call in publish.call_args_list])

		def flaky(event, *args, **kwargs):
			if event == "doublet_lead_ai_updated":
				raise RuntimeError("socket down")

		with patch("doublet_crm.api.n8n.frappe.publish_realtime", side_effect=flaky):
			self.assertTrue(task(assigned_to=self.sales_user.name).name)

	def test_hmac_without_telegram_alert_keeps_success_and_accepts_plain_ready(self):
		frappe.set_user(self.system_manager.name)
		self.settings(AUTH_HMAC)
		save_settings(
			enabled=1, webhook_url="https://n8n.example.invalid/webhook/lead",
			auth_mode=AUTH_HMAC, enable_telegram_alert=0,
		)
		with patch("doublet_crm.api.n8n.requests.post", return_value=self.response(content=b"ready")):
			self.assertTrue(test_connection()["ok"])

		with patch("doublet_crm.api.n8n.frappe.enqueue") as enqueue:
			frappe.set_user("Administrator")
			self.lead()
		log_name = enqueue.call_args.kwargs["log_name"]
		with patch.object(frappe.db, "commit"), patch(
			"doublet_crm.api.n8n.requests.post", return_value=self.response(content=b'{"status":"processed"}'),
		):
			deliver_log(log_name)
		log = frappe.get_doc("DoubleT n8n Log", log_name)
		self.assertEqual(log.status, "Success")
		self.assertEqual(log.error_message or "", "")

	def test_workflow_url_save_load_and_validation(self):
		frappe.set_user(self.system_manager.name)
		saved = save_settings(
			enabled=0,
			webhook_url="",
			workflow_url="https://n8n.example.invalid/workflow/lead-scoring-1",
		)
		self.assertEqual(saved["workflow_url"], "https://n8n.example.invalid/workflow/lead-scoring-1")
		self.assertEqual(get_settings()["workflow_url"], "https://n8n.example.invalid/workflow/lead-scoring-1")

		cleared = save_settings(enabled=0, webhook_url="", workflow_url="")
		self.assertEqual(cleared["workflow_url"], "")

		for bad_url in ("not-a-url", "ftp://n8n.example.invalid/workflow/1", "https://user:pass@n8n.example.invalid/w"):
			with self.assertRaises(frappe.ValidationError):
				save_settings(enabled=0, webhook_url="", workflow_url=bad_url)
