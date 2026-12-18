import frappe


def execute():
	if not frappe.db.table_exists("DoubleT Team Scope Settings"):
		return
	doc = frappe.get_single("DoubleT Team Scope Settings")
	if doc.team_scope_enabled is None:
		doc.team_scope_enabled = 0
	if doc.team_manager_can_write is None:
		doc.team_manager_can_write = 1
	if not doc.member_peer_visibility:
		doc.member_peer_visibility = "Own Only"
	doc.flags.ignore_permissions = True
	doc.save()
	from doublet_crm.permissions import clear_team_scope_cache

	clear_team_scope_cache()
