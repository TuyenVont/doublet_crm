import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from doublet_crm.api.task_triage import compute_triage_score, get_triage_queue, triage_task_action


class TestTaskTriage(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"triage-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"triage-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"triage-s2-{self.unique}@example.com", "Sales User")

		self.open_stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"Triage Open {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 910,
				"enabled": 1,
			}
		).insert()

		self.contact_2 = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"Secret Contact {self.unique}",
				"contact_owner": self.sales_user_2,
			}
		).insert()

		self.deal_2 = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Secret Deal {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact_2.name,
				"deal_owner": self.sales_user_2,
				"stage": self.open_stage.name,
				"amount": 50000,
			}
		).insert()

		self.contact_1 = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"S1 Contact {self.unique}",
				"contact_owner": self.sales_user_1,
			}
		).insert()

		self.deal_1 = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"S1 Followup Deal {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact_1.name,
				"deal_owner": self.sales_user_1,
				"stage": self.open_stage.name,
				"amount": 80000,
			}
		).insert()

		now = now_datetime()
		self.task_overdue = frappe.get_doc(
			{
				"doctype": "DoubleT Task",
				"title": f"Overdue Urgent {self.unique}",
				"status": "Todo",
				"priority": "Urgent",
				"due_date": add_to_date(now, hours=-5),
				"assigned_to": self.sales_user_1,
				"reference_doctype": "DoubleT Deal",
				"reference_docname": self.deal_2.name,
			}
		).insert(ignore_permissions=True)

		self.task_upcoming = frappe.get_doc(
			{
				"doctype": "DoubleT Task",
				"title": f"Upcoming Medium {self.unique}",
				"status": "Todo",
				"priority": "Medium",
				"due_date": add_to_date(now, days=2),
				"assigned_to": self.sales_user_1,
			}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email: str, role: str) -> str:
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": email.split("@")[0],
					"enabled": 1,
					"send_welcome_email": 0,
				}
			).insert(ignore_permissions=True)
			user.add_roles(role)
		return email

	def test_guest_blocked(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_triage_queue()
		with self.assertRaises(frappe.PermissionError):
			triage_task_action(self.task_overdue.name, "start")

	def test_scoring_ranking_and_reference_privacy(self):
		now = now_datetime()
		s_overdue, b_overdue = compute_triage_score(
			{"due_date": add_to_date(now, hours=-4), "priority": "Urgent", "callback_call_log": "CALL-1"},
			reference_now=now,
		)
		s_upcoming, b_upcoming = compute_triage_score(
			{"due_date": add_to_date(now, days=2), "priority": "Medium"},
			reference_now=now,
		)
		self.assertEqual(b_overdue, "overdue")
		self.assertEqual(b_upcoming, "upcoming")
		self.assertGreater(s_overdue, s_upcoming)

		frappe.set_user(self.sales_user_1)
		with self.assertRaises(frappe.PermissionError):
			get_triage_queue(owner=self.sales_user_2)

		res = get_triage_queue(owner=self.sales_user_1)
		names = [row["name"] for row in res["queue"]]
		self.assertEqual(names[0], self.task_overdue.name)
		self.assertIn(self.task_upcoming.name, names)
		# sales_user_1 cannot read deal_2 -> reference_title must not leak
		self.assertIsNone(res["queue"][0]["reference_title"])

		deal_names = [d["name"] for d in res["deals_needing_followup"]]
		self.assertIn(self.deal_1.name, deal_names)
		self.assertNotIn(self.deal_2.name, deal_names)

	def test_triage_actions_and_manager_filter(self):
		frappe.set_user(self.sales_user_1)
		started = triage_task_action(self.task_upcoming.name, "start")
		self.assertEqual(started["status"], "In Progress")

		future_due = add_to_date(now_datetime(), days=4)
		snoozed = triage_task_action(self.task_upcoming.name, "snooze", due_date=str(future_due))
		self.assertIsNotNone(snoozed["due_date"])

		completed = triage_task_action(self.task_upcoming.name, "complete")
		self.assertEqual(completed["status"], "Done")

		frappe.set_user(self.sales_manager)
		mgr_res = get_triage_queue(owner=self.sales_user_1)
		self.assertTrue(mgr_res["can_filter_any_owner"])
		self.assertIn(self.task_overdue.name, [r["name"] for r in mgr_res["queue"]])
