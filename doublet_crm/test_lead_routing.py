import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.lead_routing import (
	delete_lead_assignment_rule,
	get_lead_assignment_logs,
	list_lead_assignment_rules,
	preview_lead_assignment,
	save_lead_assignment_rule,
)


class TestLeadAssignmentRouting(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"ext23-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"ext23-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"ext23-s2-{self.unique}@example.com", "Sales User")
		self.fallback_user = self._make_user(f"ext23-fb-{self.unique}@example.com", "Sales User")

		self.source_fb = self._ensure_source(f"FB-{self.unique}")
		self.source_web = self._ensure_source(f"WEB-{self.unique}")

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email, role):
		if frappe.db.exists("User", email):
			return email
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "EXT23",
				"last_name": role,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def _ensure_source(self, name):
		if frappe.db.exists("DoubleT Lead Source", name):
			return name
		doc = frappe.get_doc({"doctype": "DoubleT Lead Source", "source_name": name}).insert(ignore_permissions=True)
		return doc.name

	def test_rbac_four_roles_for_rules_and_logs(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_lead_assignment_rules()
		with self.assertRaises(frappe.PermissionError):
			save_lead_assignment_rule({"rule_name": f"GuestRule {self.unique}", "assign_to_user": self.sales_user_1})
		with self.assertRaises(frappe.PermissionError):
			get_lead_assignment_logs()

		frappe.set_user(self.sales_user_1)
		listed = list_lead_assignment_rules()
		self.assertFalse(listed["can_manage"])
		with self.assertRaises(frappe.PermissionError):
			save_lead_assignment_rule({"rule_name": f"UserRule {self.unique}", "assign_to_user": self.sales_user_1})
		with self.assertRaises(frappe.PermissionError):
			preview_lead_assignment(source=self.source_fb)
		with self.assertRaises(frappe.PermissionError):
			get_lead_assignment_logs()

		frappe.set_user(self.sales_manager)
		saved = save_lead_assignment_rule(
			{
				"rule_name": f"MgrRule {self.unique}",
				"priority": 10,
				"source": self.source_fb,
				"assignment_mode": "Specific User",
				"assign_to_user": self.sales_user_1,
				"fallback_user": self.fallback_user,
			}
		)
		self.assertTrue(saved["can_manage"])
		created = next(r for r in saved["rules"] if r["rule_name"] == f"MgrRule {self.unique}")
		delete_lead_assignment_rule(created["name"])

	def test_round_robin_fallback_and_preview_non_mutating(self):
		frappe.set_user(self.sales_manager)
		saved = save_lead_assignment_rule(
			{
				"rule_name": f"RR Rule {self.unique}",
				"priority": 5,
				"source": self.source_fb,
				"utm_source": "Facebook",
				"assignment_mode": "Round Robin",
				"members": [
					{"user": self.sales_user_1, "enabled": 1},
					{"user": self.sales_user_2, "enabled": 1},
				],
				"fallback_user": self.fallback_user,
			}
		)
		rule = next(r for r in saved["rules"] if r["rule_name"] == f"RR Rule {self.unique}")

		# Preview must not mutate pointer
		prev1 = preview_lead_assignment(source=self.source_fb, utm_source="facebook")
		self.assertTrue(prev1["matched"])
		self.assertEqual(prev1["assigned_user"], self.sales_user_1)

		# Lead 1 -> sales_user_1
		lead1 = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Lead1 {self.unique}",
				"source": self.source_fb,
				"utm_source": "facebook",
			}
		).insert()
		self.assertEqual(lead1.lead_owner, self.sales_user_1)

		# Lead 2 -> sales_user_2
		lead2 = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Lead2 {self.unique}",
				"source": self.source_fb,
				"utm_source": "FACEBOOK",
			}
		).insert()
		self.assertEqual(lead2.lead_owner, self.sales_user_2)

		# Disable both members -> fallback_user
		frappe.db.set_value("User", self.sales_user_1, "enabled", 0)
		frappe.db.set_value("User", self.sales_user_2, "enabled", 0)
		frappe.clear_cache(user=self.sales_user_1)
		frappe.clear_cache(user=self.sales_user_2)

		lead3 = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Lead3 {self.unique}",
				"source": self.source_fb,
				"utm_source": "facebook",
			}
		).insert()
		self.assertEqual(lead3.lead_owner, self.fallback_user)

		logs = get_lead_assignment_logs(lead=lead3.name)["logs"]
		self.assertEqual(len(logs), 1)
		self.assertEqual(logs[0]["status"], "Fallback Assigned")
		self.assertEqual(logs[0]["used_fallback"], 1)

		# Re-enable users and clean up rule
		frappe.db.set_value("User", self.sales_user_1, "enabled", 1)
		frappe.db.set_value("User", self.sales_user_2, "enabled", 1)
		delete_lead_assignment_rule(rule["name"])

	def test_manual_owner_respected_and_sales_user_spoofing_still_blocked(self):
		frappe.set_user(self.sales_manager)
		saved = save_lead_assignment_rule(
			{
				"rule_name": f"Web Rule {self.unique}",
				"priority": 1,
				"source": self.source_web,
				"assignment_mode": "Specific User",
				"assign_to_user": self.sales_user_2,
			}
		)
		rule = next(r for r in saved["rules"] if r["rule_name"] == f"Web Rule {self.unique}")

		# Explicit lead_owner from Manager is not overwritten by rule
		manual_lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Manual {self.unique}",
				"source": self.source_web,
				"lead_owner": self.sales_user_1,
			}
		).insert()
		self.assertEqual(manual_lead.lead_owner, self.sales_user_1)

		# Manager can reassign lead_owner later
		manual_lead.lead_owner = self.sales_user_2
		manual_lead.save()
		self.assertEqual(manual_lead.lead_owner, self.sales_user_2)

		# Sales User creating Lead without lead_owner gets auto-assigned by rule
		frappe.set_user(self.sales_user_1)
		auto_lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": f"Auto {self.unique}",
				"source": self.source_web,
			}
		).insert()
		self.assertEqual(auto_lead.lead_owner, self.sales_user_2)

		# Sales User manually trying to spoof lead_owner to another user is still blocked
		with self.assertRaises(frappe.PermissionError):
			frappe.get_doc(
				{
					"doctype": "DoubleT Lead",
					"first_name": f"Spoof {self.unique}",
					"source": self.source_web,
					"lead_owner": self.sales_user_2,
				}
			).insert()

		frappe.set_user(self.sales_manager)
		delete_lead_assignment_rule(rule["name"])
