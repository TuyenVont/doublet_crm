import base64
from datetime import date, datetime
import io
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from openpyxl import load_workbook

from doublet_crm.api import scheduled_reports
from doublet_crm.report_tools import XLSX_MIME_TYPE, export_report, export_report_xlsx
from doublet_crm.reports import _comparison_ranges, _metric_delta, get_period_comparison


def _ensure_test_user(email, role):
	if frappe.db.exists("User", email):
		doc = frappe.get_doc("User", email)
	else:
		doc = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"enabled": 1,
			"user_type": "System User",
			"send_welcome_email": 0,
		}).insert(ignore_permissions=True)
	if role and role not in {r.role for r in doc.roles}:
		doc.append("roles", {"role": role})
		doc.save(ignore_permissions=True)
	return doc.name


class TestReportsB14(FrappeTestCase):
	def setUp(self):
		self.tag = frappe.generate_hash(length=6)
		self.manager_user = _ensure_test_user(f"b14-mgr-{self.tag}@example.com", "Sales Manager")
		self.sales1_user = _ensure_test_user(f"b14-s1-{self.tag}@example.com", "Sales User")
		self.sales2_user = _ensure_test_user(f"b14-s2-{self.tag}@example.com", "Sales User")

		stage_name = frappe.db.get_value("DoubleT Deal Stage", {"stage_type": "WON"}, "name")
		if not stage_name:
			stage = frappe.get_doc({
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"Won-{self.tag}",
				"stage_type": "WON",
				"enabled": 1,
			}).insert(ignore_permissions=True)
			stage_name = stage.name
		self.won_stage = stage_name

	def test_mom_qoq_previous_period_calendar_math_and_zero_division_safety(self):
		# Non-leap Feb vs Jan (28 vs 31 days)
		mode, cs, ce, ps, pe = _comparison_ranges("mom", "2026-02-01", "2026-02-28")
		self.assertEqual((mode, cs, ce, ps, pe), ("mom", date(2026, 2, 1), date(2026, 2, 28), date(2026, 1, 1), date(2026, 1, 31)))

		# March 1..31 -> Feb 1..28 (2026) and Feb 1..29 (leap 2024)
		_, _, _, ps26, pe26 = _comparison_ranges("mom", "2026-03-01", "2026-03-31")
		self.assertEqual((ps26, pe26), (date(2026, 2, 1), date(2026, 2, 28)))
		_, _, _, ps24, pe24 = _comparison_ranges("mom", "2024-03-01", "2024-03-31")
		self.assertEqual((ps24, pe24), (date(2024, 2, 1), date(2024, 2, 29)))

		# Partial month clamping: 2026-03-31 -> 2026-02-28
		_, _, _, pps, ppe = _comparison_ranges("mom", "2026-03-15", "2026-03-31")
		self.assertEqual((pps, ppe), (date(2026, 2, 15), date(2026, 2, 28)))

		# QoQ across year boundary: Q1 2026 -> Q4 2025
		_, _, _, qps, qpe = _comparison_ranges("qoq", "2026-01-01", "2026-03-31")
		self.assertEqual((qps, qpe), (date(2025, 10, 1), date(2025, 12, 31)))

		# Previous period equal length
		_, _, _, eps, epe = _comparison_ranges("previous_period", "2026-11-11", "2026-11-20")
		self.assertEqual((eps, epe), (date(2026, 11, 1), date(2026, 11, 10)))

		# Formula & zero-previous edge cases
		up = _metric_delta(150, 100)
		self.assertEqual((up["delta"], up["pct_change"], up["trend_label"]), (50, 50.0, "up"))
		down = _metric_delta(75, 100)
		self.assertEqual((down["delta"], down["pct_change"], down["trend_label"]), (-25, -25.0, "down"))
		zero_new = _metric_delta(42, 0)
		self.assertIsNone(zero_new["pct_change"])
		self.assertEqual((zero_new["delta"], zero_new["trend_label"]), (42, "new"))
		zero_flat = _metric_delta(0, 0)
		self.assertIsNone(zero_flat["pct_change"])
		self.assertEqual((zero_flat["delta"], zero_flat["trend_label"]), (0, "flat"))

	def test_period_comparison_rbac_and_csv_formula_injection_protection(self):
		# Seed scoped data across sales1 and sales2 in Nov/Dec 2026
		l1 = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": "=CMD|'/C calc'!A0",
			"lead_owner": self.sales1_user,
			"owner": self.sales1_user,
		}).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Lead", l1.name, "creation", "2026-12-05 10:00:00")

		l2 = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": "Sales2Lead",
			"lead_owner": self.sales2_user,
			"owner": self.sales2_user,
		}).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Lead", l2.name, "creation", "2026-12-06 10:00:00")

		c1 = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"B14C1-{self.tag}",
			"contact_owner": self.sales1_user,
			"owner": self.sales1_user,
		}).insert(ignore_permissions=True)

		c2 = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"B14C2-{self.tag}",
			"contact_owner": self.sales2_user,
			"owner": self.sales2_user,
		}).insert(ignore_permissions=True)

		d1 = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"S1-Won-{self.tag}",
			"deal_type": "PERSONAL",
			"contact": c1.name,
			"amount": 2000,
			"base_amount": 2000,
			"deal_owner": self.sales1_user,
			"owner": self.sales1_user,
			"stage": self.won_stage,
		}).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Deal", d1.name, "won_on", "2026-12-10 11:00:00", update_modified=False)

		d2 = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"S2-Won-{self.tag}",
			"deal_type": "PERSONAL",
			"contact": c2.name,
			"amount": 5000,
			"base_amount": 5000,
			"deal_owner": self.sales2_user,
			"owner": self.sales2_user,
			"stage": self.won_stage,
		}).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Deal", d2.name, "won_on", "2026-11-10 11:00:00", update_modified=False)

		# Guest blocked 403
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_period_comparison(mode="mom", start_date="2026-12-01", end_date="2026-12-31")

		# Sales Manager sees both
		frappe.set_user(self.manager_user)
		mgr_res = get_period_comparison(mode="mom", start_date="2026-12-01", end_date="2026-12-31")
		self.assertGreaterEqual(mgr_res["metrics"]["won_deals"]["current"], 1)
		self.assertGreaterEqual(mgr_res["metrics"]["won_deal_value"]["current"], 2000)
		self.assertGreaterEqual(mgr_res["metrics"]["won_deal_value"]["previous"], 5000)

		# Sales Manager filtering sales1 sees only sales1
		mgr_filtered = get_period_comparison(
			mode="mom", start_date="2026-12-01", end_date="2026-12-31", salesperson=self.sales1_user
		)
		self.assertEqual(mgr_filtered["metrics"]["won_deals"]["current"], 1)
		self.assertEqual(mgr_filtered["metrics"]["won_deal_value"]["current"], 2000)
		self.assertEqual(mgr_filtered["metrics"]["won_deals"]["previous"], 0)
		self.assertIsNone(mgr_filtered["metrics"]["won_deal_value"]["pct_change"])
		self.assertEqual(mgr_filtered["metrics"]["won_deal_value"]["trend_label"], "new")

		# Sales1 cannot filter another owner (403) and sees only own records
		frappe.set_user(self.sales1_user)
		with self.assertRaises(frappe.PermissionError):
			get_period_comparison(mode="mom", start_date="2026-12-01", end_date="2026-12-31", salesperson=self.sales2_user)
		s1_res = get_period_comparison(mode="mom", start_date="2026-12-01", end_date="2026-12-31")
		self.assertEqual(s1_res["metrics"]["won_deals"]["current"], 1)
		self.assertEqual(s1_res["metrics"]["won_deals"]["previous"], 0)

		# CSV export with BOM + formula injection protection (filtering with "=inject" owner/value check via Admin)
		frappe.set_user("Administrator")
		csv_res = export_report(
			"period-comparison",
			{"mode": "mom", "start_date": "2026-12-01", "end_date": "2026-12-31"},
		)
		self.assertTrue(csv_res["content"].startswith("\ufeff"))
		self.assertIn("won_deal_value", csv_res["content"])

		# Direct formula-injection unit check via report_tools._safe_cell
		from doublet_crm.report_tools import _safe_cell
		self.assertEqual(_safe_cell("=SUM(A1)"), "'=SUM(A1)")
		self.assertEqual(_safe_cell("+1+1"), "'+1+1")
		self.assertEqual(_safe_cell("-CMD"), "'-CMD")
		self.assertEqual(_safe_cell("@SUM"), "'@SUM")

		# Excel (.xlsx) export for period-comparison + openpyxl verification + dd/mm/yyyy + formula protection
		xlsx_res = export_report_xlsx(
			"period-comparison",
			{"mode": "mom", "start_date": "2026-12-01", "end_date": "2026-12-31"},
		)
		self.assertEqual(xlsx_res["mime_type"], XLSX_MIME_TYPE)
		self.assertEqual(xlsx_res["filename"], "period-comparison-mom-2026-12-01-to-2026-12-31.xlsx")
		wb = load_workbook(io.BytesIO(base64.b64decode(xlsx_res["content_base64"])))
		ws = wb["Period Comparison"]
		sheet_values = [[cell.value for cell in row] for row in ws.iter_rows()]
		flat_text = " ".join(str(v) for r in sheet_values for v in r if v is not None)
		self.assertIn("01/12/2026 - 31/12/2026", flat_text)
		self.assertIn("01/11/2026 - 30/11/2026", flat_text)
		self.assertIn("Won Deal Revenue", flat_text)
		# Verify bold header row
		header_row_idx = next(idx for idx, r in enumerate(sheet_values, start=1) if r and r[0] == "Metric")
		self.assertTrue(ws.cell(row=header_row_idx, column=1).font.bold)
		# Verify formula injection protection in _xlsx_cell_value
		from doublet_crm.report_tools import _xlsx_cell_value
		self.assertEqual(_xlsx_cell_value("=CMD|'/C calc'!A0"), "'=CMD|'/C calc'!A0")
		self.assertEqual(_xlsx_cell_value(123.45), 123.45)

		# Guest blocked on Excel export
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			export_report_xlsx("period-comparison", {"mode": "mom"})

		frappe.set_user("Administrator")
		frappe.delete_doc("DoubleT Deal", d1.name, ignore_permissions=True)
		frappe.delete_doc("DoubleT Deal", d2.name, ignore_permissions=True)
		frappe.delete_doc("DoubleT Contact", c1.name, ignore_permissions=True)
		frappe.delete_doc("DoubleT Contact", c2.name, ignore_permissions=True)
		frappe.delete_doc("DoubleT Lead", l1.name, ignore_permissions=True)
		frappe.delete_doc("DoubleT Lead", l2.name, ignore_permissions=True)

	def test_scheduled_report_crud_validation_scheduler_idempotency_and_rbac(self):
		# Guest & Sales User blocked 403 on all scheduled_reports APIs
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.list_scheduled_reports()

		frappe.set_user(self.sales1_user)
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.list_scheduled_reports()
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.save_scheduled_report({
				"report_title": "Should Fail",
				"recipients": "a@example.com",
			})

		# Sales Manager can create & validate emails
		frappe.set_user(self.manager_user)
		with self.assertRaises(frappe.ValidationError):
			scheduled_reports.save_scheduled_report({
				"report_title": f"Bad Email {self.tag}",
				"report_type": "Sales Performance",
				"frequency": "Daily",
				"send_hour": 8,
				"attachment_format": "CSV",
				"recipients": "not-an-email",
			})

		with self.assertRaises(frappe.ValidationError):
			scheduled_reports.save_scheduled_report({
				"report_title": f"Bad Hour {self.tag}",
				"report_type": "Sales Performance",
				"frequency": "Daily",
				"send_hour": 25,
				"attachment_format": "CSV",
				"recipients": "ok@example.com",
			})

		created = scheduled_reports.save_scheduled_report({
			"report_title": f"Daily Sales Digest {self.tag}",
			"report_type": "Period Comparison (MoM/QoQ)",
			"frequency": "Daily",
			"send_hour": 8,
			"attachment_format": "CSV",
			"recipients": "boss@example.com, lead@example.com",
			"enabled": 1,
		})
		sched_name = created["name"]
		self.assertEqual(created["recipients"], "boss@example.com, lead@example.com")

		# Sales User cannot toggle, delete, or send_test_now
		frappe.set_user(self.sales1_user)
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.toggle_scheduled_report(sched_name, 0)
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.send_test_now(sched_name)
		with self.assertRaises(frappe.PermissionError):
			scheduled_reports.delete_scheduled_report(sched_name)

		# Scheduler should NOT fire at 07:30 (< send_hour 8)
		frappe.set_user("Administrator")
		with patch("doublet_crm.api.scheduled_reports.frappe.sendmail") as mock_send:
			scheduled_reports.process_due_scheduled_reports(now=datetime(2026, 12, 18, 7, 30))
			self.assertEqual(mock_send.call_count, 0)

		# Scheduler fires at 08:15 once, attaches UTF-8 BOM CSV, and sets period_key
		with patch("doublet_crm.api.scheduled_reports.frappe.sendmail") as mock_send:
			scheduled_reports.process_due_scheduled_reports(now=datetime(2026, 12, 18, 8, 15))
			self.assertEqual(mock_send.call_count, 1)
			kwargs = mock_send.call_args.kwargs
			self.assertEqual(kwargs["recipients"], ["boss@example.com", "lead@example.com"])
			self.assertEqual(len(kwargs["attachments"]), 1)
			self.assertTrue(kwargs["attachments"][0]["fname"].endswith(".csv"))
			self.assertTrue(kwargs["attachments"][0]["fcontent"].startswith(b"\xef\xbb\xbf"))

			# Idempotency: second run on same day at 09:15 MUST NOT resend
			scheduled_reports.process_due_scheduled_reports(now=datetime(2026, 12, 18, 9, 15))
			self.assertEqual(mock_send.call_count, 1)

		doc = frappe.get_doc("DoubleT Scheduled Report", sched_name)
		self.assertEqual(doc.last_run_status, "Sent")
		self.assertEqual(doc.last_period_key, "daily:2026-12-18")

		# send_test_now with Excel (.xlsx) format
		frappe.set_user(self.manager_user)
		scheduled_reports.save_scheduled_report({
			"name": sched_name,
			"report_title": f"Excel Test {self.tag}",
			"report_type": "Period Comparison (MoM/QoQ)",
			"frequency": "Weekly",
			"send_hour": 9,
			"day_of_week": "Friday",
			"attachment_format": "Excel",
			"recipients": "boss@example.com",
			"enabled": 1,
		})
		with patch("doublet_crm.api.scheduled_reports.frappe.sendmail") as mock_send_xlsx:
			res_xlsx = scheduled_reports.send_test_now(sched_name)
			self.assertTrue(res_xlsx["ok"])
			self.assertEqual(mock_send_xlsx.call_count, 1)
			att_xlsx = mock_send_xlsx.call_args.kwargs["attachments"][0]
			self.assertTrue(att_xlsx["fname"].endswith(".xlsx"))
			wb_mail = load_workbook(io.BytesIO(att_xlsx["fcontent"]))
			self.assertIn("Period Comparison", wb_mail.sheetnames)

		# send_test_now with PDF format (mocked sendmail, real get_pdf)
		frappe.set_user(self.manager_user)
		scheduled_reports.save_scheduled_report({
			"name": sched_name,
			"report_title": f"PDF Test {self.tag}",
			"report_type": "Sales Performance",
			"frequency": "Weekly",
			"send_hour": 9,
			"day_of_week": "Friday",
			"attachment_format": "PDF",
			"recipients": "boss@example.com",
			"enabled": 1,
		})
		with patch("doublet_crm.api.scheduled_reports.frappe.sendmail") as mock_send_pdf:
			res_pdf = scheduled_reports.send_test_now(sched_name)
			self.assertTrue(res_pdf["ok"])
			self.assertEqual(mock_send_pdf.call_count, 1)
			att = mock_send_pdf.call_args.kwargs["attachments"][0]
			self.assertTrue(att["fname"].endswith(".pdf"))
			self.assertTrue(att["fcontent"].startswith(b"%PDF"))

		# SMTP failure handled cleanly without crashing 500 and redacts embedded secrets
		with patch(
			"doublet_crm.api.scheduled_reports.frappe.sendmail",
			side_effect=frappe.OutgoingEmailError(
				"SMTP not configured for smtp://crm_user:s3cr3tPass!@smtp.example.com password=my_pw Bearer tok_abc123"
			),
		):
			fail_res = scheduled_reports.send_test_now(sched_name)
			self.assertFalse(fail_res["ok"])
			self.assertEqual(fail_res["status"], "Failed")
			self.assertIn("SMTP not configured", fail_res["error"])
			self.assertNotIn("s3cr3tPass!", fail_res["error"])
			self.assertNotIn("my_pw", fail_res["error"])
			self.assertNotIn("tok_abc123", fail_res["error"])
			self.assertEqual(fail_res["schedule"]["last_run_status"], "Failed")

		# Toggle & Delete
		toggled = scheduled_reports.toggle_scheduled_report(sched_name, 0)
		self.assertEqual(toggled["enabled"], 0)
		deleted = scheduled_reports.delete_scheduled_report(sched_name)
		self.assertEqual(deleted["deleted"], sched_name)
