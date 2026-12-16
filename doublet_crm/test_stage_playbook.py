import frappe
from frappe.desk.doctype.kanban_board.kanban_board import add_card, update_order_for_single_card
from frappe.permissions import add_permission, update_permission_property
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api import update_deal_stage
from doublet_crm.api.stage_playbook import (
	build_automation_key,
	create_playbook_task,
	evaluate_stage_auto_tasks,
	get_deal_playbook,
	list_stage_playbooks,
	save_stage_playbook,
	toggle_playbook_step,
)
from doublet_crm.kanban import DEAL_BOARD_NAME, sync_deal_kanban_board


class TestStagePlaybookAndAutoTask(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"b08-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user = self._make_user(f"b08-sales-{self.unique}@example.com", "Sales User")
		self.restricted_user = self._make_user(f"b08-no-task-{self.unique}@example.com", "B08 No Task Role")
		self._ensure_restricted_role()
		add_permission("DoubleT Task", "Sales User", 0)
		update_permission_property("DoubleT Task", "Sales User", 0, "create", 1)
		update_permission_property("DoubleT Task", "Sales User", 0, "write", 1)
		frappe.clear_cache(doctype="DoubleT Task")

		self.stage_open = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B08 Open {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 910,
				"enabled": 1,
			}
		).insert()
		self.stage_proposal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B08 Proposal {self.unique}",
				"stage_type": "OPEN",
				"sort_order": 920,
				"enabled": 1,
			}
		).insert()
		self.board = sync_deal_kanban_board()

		self.contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"B08 Contact {self.unique}",
				"contact_owner": self.sales_user,
			}
		).insert()

	def tearDown(self):
		frappe.set_user("Administrator")

	def _ensure_restricted_role(self):
		role_name = "B08 No Task Role"
		if not frappe.db.exists("Role", role_name):
			frappe.get_doc({"doctype": "Role", "role_name": role_name}).insert(ignore_permissions=True)

	def _make_user(self, email, role):
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role}).insert(ignore_permissions=True)
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "B08",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def _make_deal(self, owner=None, stage=None):
		deal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"B08 Deal {self.unique}",
				"deal_type": "PERSONAL",
				"contact": self.contact.name,
				"stage": stage or self.stage_open.name,
				"deal_owner": owner or self.sales_user,
			}
		).insert()
		add_card(self.board.name, deal.name, deal.stage)
		return deal

	def test_sales_manager_can_save_stage_playbook_and_preserves_kanban(self):
		frappe.set_user(self.sales_manager)
		res = save_stage_playbook(
			self.stage_proposal.name,
			playbook_summary="Verify budget and send proposal.",
			steps=[
				{
					"step_key": "prepare_quote",
					"step_title": "Prepare quotation draft",
					"step_description": "Check pricing list before sending.",
					"auto_create_task": 1,
					"default_priority": "High",
					"due_in_days": 2,
					"assignee_rule": "Deal Owner",
					"is_required": 1,
					"enabled": 1,
				},
				{
					"step_key": "internal_review",
					"step_title": "Internal manager review",
					"auto_create_task": 0,
					"default_priority": "Medium",
					"due_in_days": 3,
					"assignee_rule": "Specific User",
					"specific_user": self.sales_manager,
					"enabled": 1,
				},
			],
		)
		self.assertTrue(res["can_manage"])
		stage_doc = frappe.get_doc("DoubleT Deal Stage", self.stage_proposal.name)
		self.assertEqual(stage_doc.playbook_summary, "Verify budget and send proposal.")
		self.assertEqual(len(stage_doc.playbook_steps), 2)
		self.assertEqual(stage_doc.playbook_steps[0].step_key, "prepare_quote")

		board = frappe.get_doc("Kanban Board", DEAL_BOARD_NAME)
		self.assertIn(self.stage_proposal.name, [c.column_name for c in board.columns])

	def test_sales_user_and_guest_cannot_save_stage_playbook(self):
		frappe.set_user(self.sales_user)
		with self.assertRaises(frappe.PermissionError):
			save_stage_playbook(self.stage_proposal.name, playbook_summary="Unauthorized", steps=[])

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_stage_playbooks()
		with self.assertRaises(frappe.PermissionError):
			save_stage_playbook(self.stage_proposal.name, playbook_summary="Guest", steps=[])

	def test_auto_task_on_stage_change_and_idempotent_retry(self):
		save_stage_playbook(
			self.stage_proposal.name,
			playbook_summary="Proposal checklist",
			steps=[
				{
					"step_key": "send_proposal",
					"step_title": "Send proposal PDF",
					"auto_create_task": 1,
					"default_priority": "High",
					"due_in_days": 2,
					"assignee_rule": "Stage Changer",
					"enabled": 1,
				},
				{
					"step_key": "manual_followup",
					"step_title": "Call to confirm receipt",
					"auto_create_task": 0,
					"default_priority": "Medium",
					"enabled": 1,
				},
			],
		)

		deal = self._make_deal(owner=self.sales_user, stage=self.stage_open.name)

		# Ensure Sales User can change stage via update_deal_stage and write audit log
		frappe.set_user(self.sales_user)
		update_deal_stage(deal.name, self.stage_proposal.name)

		auto_key = build_automation_key(deal.name, self.stage_proposal.name, "send_proposal")
		tasks = frappe.get_all(
			"DoubleT Task",
			filters={"automation_key": auto_key},
			fields=["name", "title", "status", "priority", "assigned_to", "playbook_stage", "playbook_step_key"],
		)
		self.assertEqual(len(tasks), 1)
		self.assertEqual(tasks[0].title, "Send proposal PDF")
		self.assertEqual(tasks[0].status, "Todo")
		self.assertEqual(tasks[0].priority, "High")
		self.assertEqual(tasks[0].assigned_to, self.sales_user)
		self.assertEqual(tasks[0].playbook_stage, self.stage_proposal.name)
		self.assertEqual(tasks[0].playbook_step_key, "send_proposal")

		# Retry / duplicate evaluation must not create a second task
		deal.reload()
		retry_results = evaluate_stage_auto_tasks(deal, from_stage=self.stage_open.name)
		self.assertEqual(retry_results[0]["status"], "Skipped Duplicate")
		self.assertEqual(frappe.db.count("DoubleT Task", {"automation_key": auto_key}), 1)

		# Moving back and re-entering the same stage still keeps only 1 task
		update_deal_stage(deal.name, self.stage_open.name)
		update_deal_stage(deal.name, self.stage_proposal.name)
		self.assertEqual(frappe.db.count("DoubleT Task", {"automation_key": auto_key}), 1)

		frappe.set_user("Administrator")
		logs = frappe.get_all(
			"DoubleT Stage Automation Log",
			filters={"deal": deal.name, "to_stage": self.stage_proposal.name},
			fields=["status", "task"],
		)
		statuses = [row.status for row in logs]
		self.assertIn("Created", statuses)
		self.assertIn("Skipped Duplicate", statuses)

	def test_kanban_stage_move_triggers_auto_task(self):
		save_stage_playbook(
			self.stage_proposal.name,
			steps=[
				{
					"step_key": "kanban_step",
					"step_title": "Kanban triggered task",
					"auto_create_task": 1,
					"default_priority": "Urgent",
					"due_in_days": 1,
					"assignee_rule": "Deal Owner",
					"enabled": 1,
				}
			],
		)
		deal = self._make_deal(owner=self.sales_user, stage=self.stage_open.name)

		update_order_for_single_card(
			self.board.name,
			deal.name,
			self.stage_open.name,
			self.stage_proposal.name,
			0,
			0,
		)
		deal.reload()
		self.assertEqual(deal.stage, self.stage_proposal.name)

		auto_key = build_automation_key(deal.name, self.stage_proposal.name, "kanban_step")
		self.assertEqual(frappe.db.count("DoubleT Task", {"automation_key": auto_key}), 1)

	def test_auto_task_respects_task_create_permission_and_logs_skipped(self):
		save_stage_playbook(
			self.stage_proposal.name,
			steps=[
				{
					"step_key": "restricted_step",
					"step_title": "Should be skipped without Task create perm",
					"auto_create_task": 1,
					"enabled": 1,
				}
			],
		)
		deal = self._make_deal(owner=self.sales_user, stage=self.stage_open.name)
		frappe.share.add("DoubleT Deal", deal.name, self.restricted_user, read=1, write=1)
		frappe.share.add("DoubleT Contact", self.contact.name, self.restricted_user, read=1)

		frappe.set_user(self.restricted_user)
		deal_doc = frappe.get_doc("DoubleT Deal", deal.name)
		deal_doc.stage = self.stage_proposal.name
		deal_doc.save(ignore_permissions=True)

		auto_key = build_automation_key(deal.name, self.stage_proposal.name, "restricted_step")
		self.assertEqual(frappe.db.count("DoubleT Task", {"automation_key": auto_key}), 0)

		frappe.set_user("Administrator")
		log_status = frappe.db.get_value(
			"DoubleT Stage Automation Log",
			{"deal": deal.name, "step_key": "restricted_step"},
			"status",
		)
		self.assertEqual(log_status, "Skipped Permission")

	def test_playbook_checklist_create_toggle_and_tamper_protection(self):
		save_stage_playbook(
			self.stage_open.name,
			playbook_summary="Discovery playbook",
			steps=[
				{
					"step_key": "qualify_need",
					"step_title": "Qualify customer need",
					"auto_create_task": 0,
					"default_priority": "Medium",
					"enabled": 1,
				}
			],
		)
		deal = self._make_deal(owner=self.sales_user, stage=self.stage_open.name)

		frappe.set_user(self.sales_user)
		pb = get_deal_playbook(deal.name)
		self.assertEqual(pb["total_steps"], 1)
		self.assertEqual(pb["completed_steps"], 0)
		self.assertIsNone(pb["steps"][0]["task"])

		pb = create_playbook_task(deal.name, "qualify_need")
		task_name = pb["steps"][0]["task"]["name"]
		self.assertEqual(pb["steps"][0]["task"]["status"], "Todo")

		pb = toggle_playbook_step(deal.name, "qualify_need", done=1)
		self.assertTrue(pb["steps"][0]["is_done"])
		self.assertEqual(pb["completed_steps"], 1)
		self.assertEqual(frappe.db.get_value("DoubleT Task", task_name, "status"), "Done")

		pb = toggle_playbook_step(deal.name, "qualify_need", done=0)
		self.assertFalse(pb["steps"][0]["is_done"])
		self.assertEqual(frappe.db.get_value("DoubleT Task", task_name, "status"), "Todo")

		# Tampering playbook metadata on Task directly must be rejected
		task_doc = frappe.get_doc("DoubleT Task", task_name)
		task_doc.automation_key = "tampered-key"
		with self.assertRaises(frappe.ValidationError):
			task_doc.save()
