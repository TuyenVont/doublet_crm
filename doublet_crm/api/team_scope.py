"""Team & Region Scope configuration, resolver & filter APIs (EXT-27)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr

from doublet_crm.permissions import (
	CRM_MANAGER_ROLES,
	CRM_OWNER_FIELDS,
	clear_team_scope_cache,
	get_crm_permission_query_conditions,
	get_team_scope,
	get_team_scope_settings,
	is_team_scope_enabled,
	resolve_team_region_users,
)

ELIGIBLE_MEMBER_ROLES = {"Sales User", "Sales Manager"}


def _require_authenticated_user():
	if not frappe.session.user or frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_global_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & CRM_MANAGER_ROLES)


def _require_global_manager():
	_require_authenticated_user()
	if not _is_global_manager():
		frappe.throw(_("Only a CRM manager can change team structure."), frappe.PermissionError)


def _require_manager_or_team_manager():
	_require_authenticated_user()
	if _is_global_manager():
		return "global"
	if is_team_scope_enabled() and get_team_scope(frappe.session.user).get("is_team_manager"):
		return "team"
	frappe.throw(_("Insufficient permissions to access Team Scope."), frappe.PermissionError)


def _user_labels(usernames):
	names = [u for u in set(usernames or []) if u]
	if not names:
		return {}
	rows = frappe.get_all(
		"User",
		filters={"name": ["in", names]},
		fields=["name", "full_name"],
		limit_page_length=len(names),
	)
	return {row.name: cstr(row.full_name).strip() or row.name for row in rows}


def _serialize_team(doc, labels=None):
	labels = labels or {}
	members = []
	manager_names = []
	for row in doc.members or []:
		label = labels.get(row.user, row.user)
		members.append(
			{
				"name": row.name,
				"user": row.user,
				"user_label": label,
				"team_role": row.team_role or "Member",
				"is_active": cint(row.is_active),
			}
		)
		if cint(row.is_active) and row.team_role == "Manager":
			manager_names.append(label)

	return {
		"name": doc.name,
		"team_name": doc.team_name,
		"region": doc.region or "",
		"parent_team": doc.parent_team or "",
		"enabled": cint(doc.enabled),
		"include_child_teams": cint(doc.include_child_teams),
		"description": cstr(doc.description).strip(),
		"member_count": sum(1 for m in members if m["is_active"]),
		"manager_names": manager_names,
		"members": members,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_team_scope_settings_api():
	_require_manager_or_team_manager()
	settings = get_team_scope_settings()
	return {
		"can_manage": _is_global_manager(),
		"settings": {
			"team_scope_enabled": 1 if settings.get("team_scope_enabled") else 0,
			"team_manager_can_write": 1 if settings.get("team_manager_can_write") else 0,
			"member_peer_visibility": settings.get("member_peer_visibility") or "Own Only",
		},
	}


@frappe.whitelist(methods=["POST"])
def save_team_scope_settings(payload=None):
	_require_global_manager()
	data = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	if not isinstance(data, dict):
		frappe.throw(_("Settings payload must be an object."), frappe.ValidationError)

	peer_vis = cstr(data.get("member_peer_visibility")).strip() or "Own Only"
	if peer_vis not in {"Own Only", "Team Read-only"}:
		frappe.throw(_("Invalid Member Peer Visibility option."), frappe.ValidationError)

	doc = frappe.get_single("DoubleT Team Scope Settings")
	doc.check_permission("write")
	doc.team_scope_enabled = 1 if cint(data.get("team_scope_enabled")) else 0
	doc.team_manager_can_write = 1 if cint(data.get("team_manager_can_write", 1)) else 0
	doc.member_peer_visibility = peer_vis
	doc.save()
	clear_team_scope_cache()
	return get_team_scope_settings_api()


@frappe.whitelist(methods=["GET", "POST"])
def list_regions(include_disabled=1):
	level = _require_manager_or_team_manager()
	filters = {} if cint(include_disabled) else {"enabled": 1}
	rows = frappe.get_all(
		"DoubleT Region",
		filters=filters,
		fields=["name", "region_name", "parent_region", "enabled", "description"],
		order_by="region_name asc",
		limit_page_length=500,
	)
	if level == "team":
		scope = get_team_scope(frappe.session.user)
		managed = scope.get("teams_managed") or []
		allowed_regions = {
			r.region
			for r in frappe.get_all(
				"DoubleT Team",
				filters={"name": ["in", managed]} if managed else {"name": ["in", ["__none__"]]},
				fields=["region"],
				limit_page_length=0,
			)
			if r.region
		}
		rows = [r for r in rows if r.name in allowed_regions]
	return {"can_manage": _is_global_manager(), "regions": rows}


@frappe.whitelist(methods=["POST"])
def save_region(payload=None):
	_require_global_manager()
	data = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	if not isinstance(data, dict):
		frappe.throw(_("Region payload must be an object."), frappe.ValidationError)

	name = cstr(data.get("name")).strip()
	if name:
		doc = frappe.get_doc("DoubleT Region", name)
		doc.check_permission("write")
	else:
		frappe.has_permission("DoubleT Region", "create", throw=True)
		doc = frappe.new_doc("DoubleT Region")
		doc.region_name = cstr(data.get("region_name")).strip()

	doc.parent_region = cstr(data.get("parent_region")).strip() or None
	doc.enabled = 1 if cint(data.get("enabled", 1)) else 0
	doc.description = cstr(data.get("description")).strip()
	doc.save()
	clear_team_scope_cache()
	return {"region": doc.as_dict()}


@frappe.whitelist(methods=["POST"])
def delete_region(name):
	_require_global_manager()
	name = cstr(name).strip()
	if not name:
		frappe.throw(_("Region name is required."), frappe.ValidationError)
	doc = frappe.get_doc("DoubleT Region", name)
	doc.check_permission("delete")
	doc.delete()
	clear_team_scope_cache()
	return {"deleted": name}


@frappe.whitelist(methods=["GET", "POST"])
def list_teams(include_disabled=1, region=None):
	level = _require_manager_or_team_manager()
	filters = {} if cint(include_disabled) else {"enabled": 1}
	region_val = cstr(region).strip()
	if region_val:
		filters["region"] = region_val
	if level == "team":
		managed = get_team_scope(frappe.session.user).get("teams_managed") or []
		if not managed:
			return {"can_manage": False, "teams": []}
		filters["name"] = ["in", managed]

	team_rows = frappe.get_all(
		"DoubleT Team",
		filters=filters,
		fields=["name", "team_name", "region", "parent_team", "enabled", "include_child_teams", "description"],
		order_by="team_name asc",
		limit_page_length=500,
	)
	team_names = [t.name for t in team_rows]
	members_by_team = {}
	all_usernames = set()
	if team_names:
		member_rows = frappe.get_all(
			"DoubleT Team Member",
			filters={"parenttype": "DoubleT Team", "parent": ["in", team_names]},
			fields=["name", "parent", "user", "team_role", "is_active"],
			order_by="idx asc",
			limit_page_length=0,
		)
		for m in member_rows:
			members_by_team.setdefault(m.parent, []).append(m)
			if m.user:
				all_usernames.add(m.user)

	labels = _user_labels(all_usernames)
	serialized = []
	for t in team_rows:
		t_members = members_by_team.get(t.name, [])
		manager_names = [
			labels.get(m.user, m.user)
			for m in t_members
			if cint(m.is_active) and m.team_role == "Manager"
		]
		serialized.append(
			{
				"name": t.name,
				"team_name": t.team_name,
				"region": t.region or "",
				"parent_team": t.parent_team or "",
				"enabled": cint(t.enabled),
				"include_child_teams": cint(t.include_child_teams),
				"description": cstr(t.description).strip(),
				"member_count": sum(1 for m in t_members if cint(m.is_active)),
				"manager_names": manager_names,
				"members": [
					{
						"name": m.name,
						"user": m.user,
						"user_label": labels.get(m.user, m.user),
						"team_role": m.team_role or "Member",
						"is_active": cint(m.is_active),
					}
					for m in t_members
				],
			}
		)

	return {"can_manage": _is_global_manager(), "teams": serialized}


@frappe.whitelist(methods=["GET", "POST"])
def get_team(name):
	level = _require_manager_or_team_manager()
	name = cstr(name).strip()
	if not name:
		frappe.throw(_("Team name is required."), frappe.ValidationError)
	if level == "team":
		managed = get_team_scope(frappe.session.user).get("teams_managed") or []
		if name not in managed:
			frappe.throw(_("You do not have permission to view this team."), frappe.PermissionError)

	doc = frappe.get_doc("DoubleT Team", name)
	labels = _user_labels([m.user for m in doc.members or []])
	return {"can_manage": _is_global_manager(), "team": _serialize_team(doc, labels)}


@frappe.whitelist(methods=["POST"])
def save_team(payload=None):
	_require_global_manager()
	data = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	if not isinstance(data, dict):
		frappe.throw(_("Team payload must be an object."), frappe.ValidationError)

	name = cstr(data.get("name")).strip()
	if name:
		doc = frappe.get_doc("DoubleT Team", name)
		doc.check_permission("write")
	else:
		frappe.has_permission("DoubleT Team", "create", throw=True)
		doc = frappe.new_doc("DoubleT Team")
		doc.team_name = cstr(data.get("team_name")).strip()

	doc.region = cstr(data.get("region")).strip() or None
	doc.parent_team = cstr(data.get("parent_team")).strip() or None
	doc.enabled = 1 if cint(data.get("enabled", 1)) else 0
	doc.include_child_teams = 1 if cint(data.get("include_child_teams", 1)) else 0
	doc.description = cstr(data.get("description")).strip()

	if "members" in data:
		members = data.get("members") or []
		if not isinstance(members, list):
			frappe.throw(_("Members must be a list."), frappe.ValidationError)
		doc.set("members", [])
		for m in members:
			if not isinstance(m, dict):
				continue
			doc.append(
				"members",
				{
					"user": cstr(m.get("user")).strip(),
					"team_role": cstr(m.get("team_role")).strip() or "Member",
					"is_active": 1 if cint(m.get("is_active", 1)) else 0,
				},
			)

	doc.save()
	clear_team_scope_cache()
	labels = _user_labels([m.user for m in doc.members or []])
	return {"team": _serialize_team(doc, labels)}


@frappe.whitelist(methods=["POST"])
def set_team_enabled(name, enabled=1):
	_require_global_manager()
	name = cstr(name).strip()
	if not name:
		frappe.throw(_("Team name is required."), frappe.ValidationError)
	doc = frappe.get_doc("DoubleT Team", name)
	doc.check_permission("write")
	doc.enabled = 1 if cint(enabled) else 0
	doc.save()
	clear_team_scope_cache()
	return {"name": doc.name, "enabled": cint(doc.enabled)}


@frappe.whitelist(methods=["POST"])
def delete_team(name):
	_require_global_manager()
	name = cstr(name).strip()
	if not name:
		frappe.throw(_("Team name is required."), frappe.ValidationError)
	doc = frappe.get_doc("DoubleT Team", name)
	doc.check_permission("delete")
	doc.delete()
	clear_team_scope_cache()
	return {"deleted": name}


@frappe.whitelist(methods=["GET", "POST"])
def list_team_candidates(search=None):
	_require_global_manager()
	filters = {"enabled": 1, "user_type": "System User", "name": ["not in", ["Guest"]]}
	or_filters = None
	q = cstr(search).strip()
	if q:
		or_filters = {"name": ["like", f"%{q}%"], "full_name": ["like", f"%{q}%"]}

	users = frappe.get_all(
		"User",
		filters=filters,
		or_filters=or_filters,
		fields=["name", "full_name"],
		order_by="full_name asc, name asc",
		limit_page_length=200,
	)
	options = []
	for user in users:
		roles = set(frappe.get_roles(user.name))
		if roles & ELIGIBLE_MEMBER_ROLES:
			options.append(
				{
					"value": user.name,
					"label": cstr(user.full_name).strip() or user.name,
				}
			)
	return {"candidates": options}


@frappe.whitelist(methods=["GET", "POST"])
def get_my_team_scope():
	_require_authenticated_user()
	user = frappe.session.user
	is_global = _is_global_manager(user)
	enabled = is_team_scope_enabled()
	scope = get_team_scope(user) if enabled else {"is_team_manager": False, "teams_managed": [], "teams_member": [], "scoped_users": frozenset()}

	teams = []
	regions = []
	if is_global or (enabled and scope.get("is_team_manager")):
		team_filters = {"enabled": 1}
		if not is_global:
			team_filters["name"] = ["in", scope.get("teams_managed") or ["__none__"]]
		if frappe.db.table_exists("DoubleT Team"):
			teams = frappe.get_all(
				"DoubleT Team",
				filters=team_filters,
				fields=["name", "team_name", "region"],
				order_by="team_name asc",
				limit_page_length=200,
			)
		if frappe.db.table_exists("DoubleT Region"):
			region_filters = {"enabled": 1}
			if not is_global:
				allowed_regions = sorted({t.region for t in teams if t.region})
				if allowed_regions:
					region_filters["name"] = ["in", allowed_regions]
				else:
					region_filters["name"] = ["in", ["__none__"]]
			regions = frappe.get_all(
				"DoubleT Region",
				filters=region_filters,
				fields=["name", "region_name"],
				order_by="region_name asc",
				limit_page_length=200,
			)

	return {
		"enabled": enabled,
		"can_manage": is_global,
		"is_team_manager": bool(scope.get("is_team_manager")),
		"teams_managed": list(scope.get("teams_managed") or []),
		"teams_member": list(scope.get("teams_member") or []),
		"teams": [{"value": t.name, "label": t.team_name or t.name, "region": t.region or ""} for t in teams],
		"regions": [{"value": r.name, "label": r.region_name or r.name} for r in regions],
		"region_filters_available": bool(is_global or (enabled and scope.get("is_team_manager"))),
	}


@frappe.whitelist(methods=["GET", "POST"])
def preview_user_scope(user):
	_require_global_manager()
	target_user = cstr(user).strip()
	if not target_user or target_user == "Guest" or not frappe.db.exists("User", target_user):
		frappe.throw(_("Valid System User is required."), frappe.ValidationError)

	counts = {}
	for doctype in CRM_OWNER_FIELDS:
		cond = get_crm_permission_query_conditions(user=target_user, doctype=doctype)
		where_sql = f" where {cond}" if cond else ""
		counts[doctype] = cint(frappe.db.sql(f"select count(*) from `tab{doctype}`{where_sql}")[0][0])
	scope = get_team_scope(target_user)
	return {
		"user": target_user,
		"enabled": is_team_scope_enabled(),
		"is_team_manager": bool(scope.get("is_team_manager")),
		"teams_managed": list(scope.get("teams_managed") or []),
		"teams_member": list(scope.get("teams_member") or []),
		"scoped_user_count": len(scope.get("scoped_users") or ()),
		"counts": counts,
	}


def resolve_team_region_filter_owners(team=None, region=None):
	"""Return list of allowed owner usernames for team/region filter, or None if no filter.

	Never falls back to unfiltered data: if team/region resolves to 0 members, returns [].
	"""
	team_val = cstr(team).strip() or None
	region_val = cstr(region).strip() or None
	if not team_val and not region_val:
		return None

	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)

	is_global = _is_global_manager(user)
	scope = get_team_scope(user) if is_team_scope_enabled() else {"is_team_manager": False, "teams_managed": [], "scoped_users": frozenset()}
	if not is_global and not scope.get("is_team_manager"):
		frappe.throw(_("You do not have permission to filter by Team or Region."), frappe.PermissionError)

	if team_val:
		if not frappe.db.exists("DoubleT Team", {"name": team_val, "enabled": 1}):
			frappe.throw(_("Selected Team does not exist or is disabled."), frappe.ValidationError)
		if not is_global and team_val not in (scope.get("teams_managed") or []):
			frappe.throw(_("You do not have permission to filter by this Team."), frappe.PermissionError)

	if region_val:
		if not frappe.db.exists("DoubleT Region", {"name": region_val, "enabled": 1}):
			frappe.throw(_("Selected Region does not exist or is disabled."), frappe.ValidationError)
		if not is_global:
			managed_regions = {
				t.region
				for t in frappe.get_all(
					"DoubleT Team",
					filters={"name": ["in", scope.get("teams_managed") or ["__none__"]], "enabled": 1},
					fields=["region"],
					limit_page_length=0,
				)
				if t.region
			}
			if region_val not in managed_regions:
				frappe.throw(_("You do not have permission to filter by this Region."), frappe.PermissionError)

	users = resolve_team_region_users(team=team_val, region=region_val)
	if not is_global:
		users = users & set(scope.get("scoped_users") or ())
	return sorted(users)


@frappe.whitelist(methods=["GET", "POST"])
def get_team_region_filter_owners(team=None, region=None):
	_require_authenticated_user()
	return {"owners": resolve_team_region_filter_owners(team=team, region=region)}
