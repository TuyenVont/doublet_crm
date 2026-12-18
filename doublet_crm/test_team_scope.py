"""Focused tests for EXT-27 Team / Region Scope."""

import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm import permissions, reports
from doublet_crm.api import bulk_actions, sales_targets, team_scope


class TestTeamRegionScope(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.region_north = cls._ensure_region("EXT27 Test North")
		cls.region_south = cls._ensure_region("EXT27 Test South")
		cls.sales_mgr = cls._ensure_user("ext27_sales_mgr@example.com", ["Sales Manager"])
		cls.team_mgr = cls._ensure_user("ext27_team_mgr@example.com", ["Sales User"])
		cls.member_a = cls._ensure_user("ext27_member_a@example.com", ["Sales User"])
		cls.outsider_b = cls._ensure_user("ext27_outsider_b@example.com", ["Sales User"])
		cls.team_north = cls._ensure_team(
			"EXT27 Team North",
			region=cls.region_north,
			members=[
				{"user": cls.team_mgr, "team_role": "Manager", "is_active": 1},
				{"user": cls.member_a, "team_role": "Member", "is_active": 1},
			],
		)
		cls.team_south = cls._ensure_team(
			"EXT27 Team South",
			region=cls.region_south,
			members=[
				{"user": cls.outsider_b, "team_role": "Member", "is_active": 1},
			],
		)

	@staticmethod
	def _ensure_user(email, roles):
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": email.split("@")[0],
					"enabled": 1,
					"user_type": "System User",
					"roles": [{"role": r} for r in roles],
				}
			)
			user.insert(ignore_permissions=True)
		return email

	@staticmethod
	def _ensure_region(name):
		if not frappe.db.exists("DoubleT Region", name):
			doc = frappe.get_doc({"doctype": "DoubleT Region", "region_name": name, "enabled": 1})
			doc.insert(ignore_permissions=True)
		return name

	@staticmethod
	def _ensure_team(name, region=None, members=None):
		if not frappe.db.exists("DoubleT Team", name):
			doc = frappe.get_doc(
				{
					"doctype": "DoubleT Team",
					"team_name": name,
					"region": region,
					"enabled": 1,
					"include_child_teams": 1,
					"members": members or [],
				}
			)
			doc.insert(ignore_permissions=True)
		return name

	def _set_scope_settings(self, enabled=1, can_write=1, peer_vis="Own Only"):
		doc = frappe.get_single("DoubleT Team Scope Settings")
		doc.team_scope_enabled = enabled
		doc.team_manager_can_write = can_write
		doc.member_peer_visibility = peer_vis
		doc.save(ignore_permissions=True)
		permissions.clear_team_scope_cache()

	def tearDown(self):
		self._set_scope_settings(enabled=0, can_write=1, peer_vis="Own Only")
		frappe.set_user("Administrator")

	def test_schema_validation(self):
		frappe.set_user("Administrator")
		dup_doc = frappe.get_doc(
			{
				"doctype": "DoubleT Team",
				"team_name": "EXT27 Dup Member Team",
				"members": [
					{"user": self.member_a, "team_role": "Member", "is_active": 1},
					{"user": self.member_a, "team_role": "Manager", "is_active": 1},
				],
			}
		)
		self.assertRaises(frappe.ValidationError, dup_doc.insert)

		cycle_doc = frappe.get_doc("DoubleT Team", self.team_north)
		cycle_doc.parent_team = self.team_north
		self.assertRaises(frappe.ValidationError, cycle_doc.save)

	def test_flag_off_regression(self):
		self._set_scope_settings(enabled=0)
		cond_mgr = permissions.get_crm_permission_query_conditions(self.team_mgr, "DoubleT Lead")
		self.assertNotIn(self.member_a, cond_mgr)

	def test_team_manager_scope_query_and_has_permission_matrix(self):
		self._set_scope_settings(enabled=1, can_write=1, peer_vis="Own Only")
		frappe.set_user("Administrator")
		lead_a = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "EXT27 Lead A",
				"lead_owner": self.member_a,
			}
		).insert(ignore_permissions=True)
		lead_b = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "EXT27 Lead B",
				"lead_owner": self.outsider_b,
			}
		).insert(ignore_permissions=True)

		# Team Manager sees member_a, not outsider_b; can write member_a, cannot delete
		frappe.set_user(self.team_mgr)
		names = frappe.get_list("DoubleT Lead", pluck="name", limit_page_length=0)
		self.assertIn(lead_a.name, names)
		self.assertNotIn(lead_b.name, names)
		self.assertTrue(permissions.has_crm_permission(lead_a, self.team_mgr, "read"))
		self.assertTrue(permissions.has_crm_permission(lead_a, self.team_mgr, "write"))
		self.assertFalse(permissions.has_crm_permission(lead_a, self.team_mgr, "delete"))
		self.assertFalse(permissions.has_crm_permission(lead_b, self.team_mgr, "read"))

		# Sales User member_a sees own, not outsider_b
		frappe.set_user(self.member_a)
		self.assertFalse(permissions.has_crm_permission(lead_b, self.member_a, "read"))

		# Sales Manager still sees both
		frappe.set_user(self.sales_mgr)
		mgr_names = frappe.get_list("DoubleT Lead", pluck="name", limit_page_length=0)
		self.assertIn(lead_a.name, mgr_names)
		self.assertIn(lead_b.name, mgr_names)

	def test_owner_change_guard(self):
		self._set_scope_settings(enabled=1, can_write=1)
		frappe.set_user("Administrator")
		lead_a = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "EXT27 Owner Guard",
				"lead_owner": self.member_a,
			}
		).insert(ignore_permissions=True)

		frappe.set_user(self.team_mgr)
		lead_a.reload()
		lead_a.lead_owner = self.outsider_b
		self.assertRaises(frappe.PermissionError, lead_a.save)

		lead_a.reload()
		lead_a.lead_owner = self.team_mgr
		lead_a.save()
		self.assertEqual(lead_a.lead_owner, self.team_mgr)

	def test_guest_403_and_api_rbac(self):
		self._set_scope_settings(enabled=1)
		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, team_scope.get_my_team_scope)
		self.assertRaises(frappe.PermissionError, team_scope.list_teams)
		self.assertRaises(frappe.PermissionError, team_scope.save_team_scope_settings, {"team_scope_enabled": 0})

		frappe.set_user(self.member_a)
		self.assertRaises(frappe.PermissionError, team_scope.list_teams)
		self.assertRaises(frappe.PermissionError, team_scope.save_region, {"region_name": "Nope"})
		my_scope = team_scope.get_my_team_scope()
		self.assertFalse(my_scope["can_manage"])
		self.assertFalse(my_scope["is_team_manager"])

		frappe.set_user(self.team_mgr)
		self.assertRaises(frappe.PermissionError, team_scope.save_team, {"team_name": "Nope"})
		self.assertRaises(frappe.PermissionError, bulk_actions.execute_bulk_action, "DoubleT Lead", "bulk_delete", [self.team_north])

	def test_report_and_target_filter_parity(self):
		self._set_scope_settings(enabled=1)
		frappe.set_user(self.member_a)
		self.assertRaises(
			frappe.PermissionError,
			team_scope.resolve_team_region_filter_owners,
			team=self.team_north,
		)
		frappe.set_user(self.team_mgr)
		self.assertRaises(
			frappe.PermissionError,
			team_scope.resolve_team_region_filter_owners,
			team=self.team_south,
		)
		owners = team_scope.resolve_team_region_filter_owners(team=self.team_north)
		self.assertEqual(sorted(owners), sorted([self.team_mgr, self.member_a]))
		self.assertTrue(callable(reports.get_sales_performance))
		self.assertTrue(callable(sales_targets.get_sales_target_progress))
