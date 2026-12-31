import frappe
from frappe import share
from frappe.utils import cint, cstr


CALL_MANAGER_ROLES = {"System Manager", "Sales Manager"}
CALLBACK_TASK_READ_ROLES = {"Sales Manager", "Sales User"}
ELEVATED_CALL_LOG_ROLES = CALL_MANAGER_ROLES | {"Call Log Viewer"}
CRM_MANAGER_ROLES = {"System Manager", "Sales Manager"}
CRM_OWNER_FIELDS = {
    "DoubleT Lead": "lead_owner",
    "DoubleT Contact": "contact_owner",
    "DoubleT Company": "company_owner",
    "DoubleT Deal": "deal_owner",
}
CRM_READ_SCOPED_TYPES = {"read", "select", "print", "email", "report", "export"}
TEAM_SCOPE_SETTINGS_CACHE_KEY = "doublet_crm:team_scope_settings"
TEAM_SCOPE_VERSION_CACHE_KEY = "doublet_crm:team_scope_version"
MAX_TEAM_HIERARCHY_DEPTH = 5


def _empty_team_scope(enabled=False):
    return {
        "enabled": bool(enabled),
        "is_team_manager": False,
        "teams_managed": [],
        "teams_member": [],
        "scoped_users": frozenset(),
        "peer_users": frozenset(),
    }


def _team_scope_version():
    cache = frappe.cache()
    version = cache.get_value(TEAM_SCOPE_VERSION_CACHE_KEY)
    if not version:
        version = "1"
        cache.set_value(TEAM_SCOPE_VERSION_CACHE_KEY, version)
    return str(version)


def clear_team_scope_cache():
    """Clear both per-request frappe.local and shared Redis cache for Team Scope."""
    for attr in ("doublet_team_scope_settings", "doublet_team_scope_by_user"):
        if hasattr(frappe.local, attr):
            delattr(frappe.local, attr)
    cache = frappe.cache()
    cache.delete_value(TEAM_SCOPE_SETTINGS_CACHE_KEY)
    current = cint(cache.get_value(TEAM_SCOPE_VERSION_CACHE_KEY) or 1)
    cache.set_value(TEAM_SCOPE_VERSION_CACHE_KEY, str(current + 1))


def get_team_scope_settings():
    """Read DoubleT Team Scope Settings without calling permission-gated frappe.get_list."""
    cached_local = getattr(frappe.local, "doublet_team_scope_settings", None)
    if cached_local is not None:
        return cached_local

    defaults = {
        "team_scope_enabled": False,
        "team_manager_can_write": True,
        "member_peer_visibility": "Own Only",
    }
    if not frappe.db.table_exists("DoubleT Team Scope Settings"):
        frappe.local.doublet_team_scope_settings = defaults
        return defaults

    cache = frappe.cache()
    cached_redis = cache.get_value(TEAM_SCOPE_SETTINGS_CACHE_KEY)
    if isinstance(cached_redis, dict):
        frappe.local.doublet_team_scope_settings = cached_redis
        return cached_redis

    enabled = cint(frappe.db.get_single_value("DoubleT Team Scope Settings", "team_scope_enabled"))
    can_write = frappe.db.get_single_value("DoubleT Team Scope Settings", "team_manager_can_write")
    peer_vis = cstr(
        frappe.db.get_single_value("DoubleT Team Scope Settings", "member_peer_visibility")
    ).strip() or "Own Only"
    settings = {
        "team_scope_enabled": bool(enabled),
        "team_manager_can_write": True if can_write is None else bool(cint(can_write)),
        "member_peer_visibility": peer_vis if peer_vis in {"Own Only", "Team Read-only"} else "Own Only",
    }
    cache.set_value(TEAM_SCOPE_SETTINGS_CACHE_KEY, settings)
    frappe.local.doublet_team_scope_settings = settings
    return settings


def is_team_scope_enabled():
    return bool(get_team_scope_settings().get("team_scope_enabled"))


def _expand_child_teams(root_team_names, teams_by_name):
    """Expand child teams when parent has include_child_teams=1, bounded by depth."""
    children_map = {}
    for name, info in teams_by_name.items():
        if info.get("parent_team"):
            children_map.setdefault(info["parent_team"], []).append(name)

    expanded = set(root_team_names)
    frontier = [(name, 0) for name in root_team_names if cint(teams_by_name.get(name, {}).get("include_child_teams"))]
    while frontier:
        current, depth = frontier.pop(0)
        if depth >= MAX_TEAM_HIERARCHY_DEPTH:
            continue
        for child in children_map.get(current, []):
            if child not in expanded:
                expanded.add(child)
                if cint(teams_by_name.get(child, {}).get("include_child_teams")):
                    frontier.append((child, depth + 1))
    return sorted(expanded)


def get_team_scope(user=None):
    """Resolve managed/member teams and scoped users via frappe.get_all (never get_list)."""
    user = user or frappe.session.user
    if not user or user == "Guest" or not is_team_scope_enabled():
        return _empty_team_scope(enabled=False)

    if not (frappe.db.table_exists("DoubleT Team") and frappe.db.table_exists("DoubleT Team Member")):
        return _empty_team_scope(enabled=True)

    local_map = getattr(frappe.local, "doublet_team_scope_by_user", None)
    if local_map is None:
        local_map = {}
        frappe.local.doublet_team_scope_by_user = local_map
    if user in local_map:
        return local_map[user]

    cache = frappe.cache()
    redis_key = f"doublet_crm:team_scope:{_team_scope_version()}:{user}"
    cached_redis = cache.get_value(redis_key)
    if isinstance(cached_redis, dict):
        result = {
            "enabled": True,
            "is_team_manager": bool(cached_redis.get("is_team_manager")),
            "teams_managed": list(cached_redis.get("teams_managed") or []),
            "teams_member": list(cached_redis.get("teams_member") or []),
            "scoped_users": frozenset(cached_redis.get("scoped_users") or ()),
            "peer_users": frozenset(cached_redis.get("peer_users") or ()),
        }
        local_map[user] = result
        return result

    enabled_teams = frappe.get_all(
        "DoubleT Team",
        filters={"enabled": 1},
        fields=["name", "parent_team", "include_child_teams", "region"],
        limit_page_length=0,
    )
    teams_by_name = {t.name: t for t in enabled_teams}
    if not teams_by_name:
        result = _empty_team_scope(enabled=True)
        local_map[user] = result
        return result

    all_members = frappe.get_all(
        "DoubleT Team Member",
        filters={
            "parenttype": "DoubleT Team",
            "parent": ["in", list(teams_by_name.keys())],
            "is_active": 1,
        },
        fields=["parent", "user", "team_role"],
        limit_page_length=0,
    )

    direct_managed = set()
    member_teams = set()
    users_by_team = {}
    for row in all_members:
        if not row.user or row.parent not in teams_by_name:
            continue
        users_by_team.setdefault(row.parent, set()).add(row.user)
        if row.user == user:
            member_teams.add(row.parent)
            if row.team_role == "Manager":
                direct_managed.add(row.parent)

    teams_managed = _expand_child_teams(direct_managed, teams_by_name) if direct_managed else []
    scoped_users = set()
    for team_name in teams_managed:
        scoped_users.update(users_by_team.get(team_name, ()))
    if teams_managed:
        scoped_users.add(user)

    peer_users = set()
    for team_name in member_teams:
        peer_users.update(users_by_team.get(team_name, ()))

    result = {
        "enabled": True,
        "is_team_manager": bool(teams_managed),
        "teams_managed": teams_managed,
        "teams_member": sorted(member_teams),
        "scoped_users": frozenset(scoped_users),
        "peer_users": frozenset(peer_users),
    }
    cache.set_value(
        redis_key,
        {
            "is_team_manager": result["is_team_manager"],
            "teams_managed": result["teams_managed"],
            "teams_member": result["teams_member"],
            "scoped_users": sorted(result["scoped_users"]),
            "peer_users": sorted(result["peer_users"]),
        },
    )
    local_map[user] = result
    return result


def resolve_team_region_users(team=None, region=None):
    """Resolve active member users matching optional team and/or region filters."""
    if not (frappe.db.table_exists("DoubleT Team") and frappe.db.table_exists("DoubleT Team Member")):
        return set()

    team_filters = {"enabled": 1}
    if team:
        team_filters["name"] = team
    if region:
        team_filters["region"] = region

    teams = frappe.get_all(
        "DoubleT Team",
        filters=team_filters,
        fields=["name", "parent_team", "include_child_teams"],
        limit_page_length=0,
    )
    if not teams:
        return set()

    selected_names = [t.name for t in teams]
    if team and not region:
        all_teams = frappe.get_all(
            "DoubleT Team",
            filters={"enabled": 1},
            fields=["name", "parent_team", "include_child_teams"],
            limit_page_length=0,
        )
        selected_names = _expand_child_teams([team], {t.name: t for t in all_teams})

    members = frappe.get_all(
        "DoubleT Team Member",
        filters={
            "parenttype": "DoubleT Team",
            "parent": ["in", selected_names],
            "is_active": 1,
        },
        fields=["user"],
        limit_page_length=0,
    )
    return {row.user for row in members if row.user}


def _conversation_access_condition(doctype, record_expression, user):
    """Return assignment-derived CRM access without exposing the linked Lead."""
    user_value = frappe.db.escape(user, percent=False)
    active_identity = "coalesce(conversation.`identity_status`, 'Pending') != 'Conflict'"
    assigned = f"conversation.`assigned_to` = {user_value} and {active_identity}"

    if doctype == "DoubleT Lead":
        link = f"conversation.`lead` = {record_expression}"
    elif doctype == "DoubleT Contact":
        link = (
            f"conversation.`contact` = {record_expression} or exists ("
            "select 1 from `tabDoubleT Lead` as conversation_lead "
            "where conversation_lead.`name` = conversation.`lead` "
            f"and conversation_lead.`converted_contact` = {record_expression})"
        )
    elif doctype in {"DoubleT Company", "DoubleT Deal"}:
        converted_field = "converted_company" if doctype == "DoubleT Company" else "converted_deal"
        link = (
            "exists (select 1 from `tabDoubleT Lead` as conversation_lead "
            "where conversation_lead.`name` = conversation.`lead` "
            f"and conversation_lead.`{converted_field}` = {record_expression})"
        )
    else:
        return "0=1"

    return (
        "exists (select 1 from `tabDoubleT Conversation` as conversation "
        f"where {assigned} and ({link}))"
    )


def _crm_scope(doctype, user):
    table = f"`tab{doctype}`"
    owner_field = CRM_OWNER_FIELDS[doctype]
    escaped = frappe.db.escape(user, percent=False)
    conditions = [
        f"{table}.`owner` = {escaped}",
        f"{table}.`{owner_field}` = {escaped}",
    ]
    if is_team_scope_enabled():
        scope = get_team_scope(user)
        settings = get_team_scope_settings()
        extra_users = set(scope["scoped_users"])
        if settings.get("member_peer_visibility") == "Team Read-only":
            extra_users.update(scope["peer_users"])
        extra_users.discard(user)
        if extra_users:
            escaped_users = ", ".join(frappe.db.escape(u, percent=False) for u in sorted(extra_users))
            conditions.append(f"{table}.`owner` in ({escaped_users})")
            conditions.append(f"{table}.`{owner_field}` in ({escaped_users})")
    if shared := share.get_shared(doctype, user):
        names = ", ".join(frappe.db.escape(name, percent=False) for name in shared)
        conditions.append(f"{table}.`name` in ({names})")
    conditions.append(_conversation_access_condition(doctype, f"{table}.`name`", user))
    return f"({' or '.join(conditions)})"


def get_crm_permission_query_conditions(user=None, doctype=None):
    user = user or frappe.session.user
    if user == "Administrator" or set(frappe.get_roles(user)) & CRM_MANAGER_ROLES:
        return ""
    if doctype in CRM_OWNER_FIELDS and "Sales User" in frappe.get_roles(user):
        return _crm_scope(doctype, user)
    return "1=0"


def has_crm_permission(doc, user=None, ptype=None, debug=False):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if user == "Administrator" or roles & CRM_MANAGER_ROLES:
        return None
    if "Sales User" not in roles:
        return None
    if ptype == "create":
        return None
    if ptype not in CRM_READ_SCOPED_TYPES | {"write", "delete"}:
        return None
    if ptype == "delete":
        return False
    owner_field = CRM_OWNER_FIELDS.get(doc.doctype)
    if not owner_field:
        return None
    if doc.owner == user or doc.get(owner_field) == user:
        return True
    if doc.name and is_team_scope_enabled():
        scope = get_team_scope(user)
        settings = get_team_scope_settings()
        record_owners = {doc.owner, doc.get(owner_field)} - {None, ""}
        if record_owners & scope["scoped_users"]:
            if ptype in CRM_READ_SCOPED_TYPES:
                return True
            if ptype == "write" and settings.get("team_manager_can_write"):
                return True
        if (
            ptype in CRM_READ_SCOPED_TYPES
            and settings.get("member_peer_visibility") == "Team Read-only"
            and (record_owners & scope["peer_users"])
        ):
            return True
    share_field = "write" if ptype == "write" else "read"
    shared = bool(doc.name and frappe.db.exists("DocShare", {
        "share_doctype": doc.doctype,
        "share_name": doc.name,
        "user": user,
        share_field: 1,
    }))
    if shared:
        return True
    if not doc.name:
        return False
    record_name = frappe.db.escape(doc.name, percent=False)
    condition = _conversation_access_condition(doc.doctype, record_name, user)
    return bool(frappe.db.sql(f"select 1 where {condition} limit 1"))


def validate_crm_protected_fields(doc, method=None):
    """Keep business ownership and conversion links behind backend workflows."""
    owner_field = CRM_OWNER_FIELDS.get(doc.doctype)
    if not owner_field:
        return

    user = frappe.session.user
    roles = set(frappe.get_roles(user))
    elevated = user == "Administrator" or bool(roles & CRM_MANAGER_ROLES)
    previous = doc.get_doc_before_save()

    if doc.doctype == "DoubleT Contact" and (not previous or doc.get(owner_field) != previous.get(owner_field)):
        requested = doc.get(owner_field)
        if requested:
            enabled, user_type = frappe.db.get_value("User", requested, ["enabled", "user_type"]) or (0, None)
            eligible_roles = CRM_MANAGER_ROLES | {"Sales User"}
            if not enabled or user_type != "System User" or not set(frappe.get_roles(requested)) & eligible_roles:
                frappe.throw("Primary Owner must be an active CRM System User.", frappe.ValidationError)

    if not previous:
        if not elevated:
            requested_owner = doc.get(owner_field)
            if (
                requested_owner
                and requested_owner != user
                and not doc.flags.get("allow_crm_owner_assignment")
            ):
                frappe.throw(
                    "You cannot create this record for another CRM owner.",
                    frappe.PermissionError,
                )
            if not requested_owner and user and user != "Guest":
                doc.set(owner_field, user)
        return

    if not elevated and doc.get(owner_field) != previous.get(owner_field):
        if is_team_scope_enabled():
            scope = get_team_scope(user)
            prev_owners = {previous.owner, previous.get(owner_field)} - {None, ""}
            requested_owner = doc.get(owner_field)
            if (
                scope["is_team_manager"]
                and (prev_owners & scope["scoped_users"])
                and (not requested_owner or requested_owner in scope["scoped_users"])
            ):
                return
        frappe.throw("Only a CRM manager can change the CRM owner.", frappe.PermissionError)


def can_manage_calls(user=None):
    user = user or frappe.session.user
    return user == "Administrator" or bool(CALL_MANAGER_ROLES.intersection(frappe.get_roles(user)))


def get_doublet_call_log_permission_query_conditions(user=None, doctype=None):
    user = user or frappe.session.user

    if user == "Administrator":
        return ""

    roles = set(frappe.get_roles(user))

    if roles & ELEVATED_CALL_LOG_ROLES:
        return ""

    if "Sales User" in roles:
        return (
            f"(`tabDoubleT Call Log`.`agent` = {frappe.db.escape(user)} "
            f"or `tabDoubleT Call Log`.`assigned_to` = {frappe.db.escape(user)})"
        )

    return "1=0"


def has_doublet_call_log_permission(
    doc,
    user=None,
    ptype=None,
    debug=False,
):
    user = user or frappe.session.user

    if user == "Administrator":
        return None

    roles = set(frappe.get_roles(user))

    if roles & ELEVATED_CALL_LOG_ROLES:
        return None

    if "Sales User" not in roles:
        return None

    if ptype == "create":
        if doc.agent and doc.agent != user:
            return False
        return None

    if ptype == "read":
        return doc.agent == user or doc.assigned_to == user

    if ptype in {
        "write",
        "delete",
        "submit",
        "cancel",
    }:
        return doc.agent == user

    return None


def _ordinary_task_role_scope(roles, *rights):
    # The shipped Sales read rows exist for callbacks. Custom DocPerm replaces
    # standard permissions and represents the site's own role policy.
    scope = None
    for row in frappe.get_meta("DoubleT Task").permissions:
        if row.role not in roles or cint(row.permlevel):
            continue
        if row.doctype == "DocPerm" and row.role in CALLBACK_TASK_READ_ROLES:
            continue
        if any(row.get(right) for right in rights):
            if not cint(row.get("if_owner")):
                return "all"
            scope = "owner"
    return scope


def get_doublet_task_permission_query_conditions(user=None, doctype=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return ""

    roles = set(frappe.get_roles(user))
    manages_callbacks = bool(roles & CALL_MANAGER_ROLES)
    ordinary_scope = _ordinary_task_role_scope(roles, "read", "select")
    if manages_callbacks and ordinary_scope == "all":
        return ""

    table = "`tabDoubleT Task`"
    callback = f"{table}.`callback_call_log`"
    ordinary = f"coalesce({callback}, '') = ''"
    conditions = []
    user_value = frappe.db.escape(user, percent=False)
    if ordinary_scope == "all":
        conditions.append(ordinary)
    elif ordinary_scope == "owner":
        conditions.append(f"({ordinary} and {table}.`owner` = {user_value})")

    # The merged role capabilities may hide owner-only rules and skip loading
    # ordinary shares when a stock callback read row applies.
    if ordinary_scope != "all" and (names := share.get_shared("DoubleT Task", user)):
        shared = ", ".join(frappe.db.escape(name, percent=False) for name in names)
        conditions.append(f"({ordinary} and {table}.`name` in ({shared}))")

    if manages_callbacks:
        conditions.append(f"coalesce({callback}, '') != ''")
    elif "Sales User" in roles:
        conditions.append(
            f"({table}.`assigned_to` = {user_value} and {_assigned_call_condition(callback, user)})"
        )

    return f"({' or '.join(conditions)})" if conditions else "1=0"


def has_doublet_task_permission(doc, user=None, ptype=None, debug=False):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if user == "Administrator":
        return None

    if doc.callback_call_log:
        return bool(roles & CALL_MANAGER_ROLES) or (
            "Sales User" in roles
            and doc.assigned_to == user
            and _call_assignee(doc.callback_call_log) == user
        )

    if ptype in {"read", "select"}:
        rights = ("read", "select") if ptype == "select" else ("read",)
        scope = _ordinary_task_role_scope(roles, *rights)
        if scope == "owner":
            return (doc.owner or "").lower() == user.lower()
        if scope is None:
            return False
    return None


def can_handle_call(assignee, user=None):
    user = user or frappe.session.user
    return can_manage_calls(user) or (assignee == user and "Sales User" in frappe.get_roles(user))



def can_use_call_summary(call, user=None):
    user = user or frappe.session.user
    return can_handle_call(call.assigned_to, user) or (
        not call.assigned_to and call.agent == user and "Sales User" in frappe.get_roles(user)
    )


def _assigned_call_condition(link_field, user):
    return (
        "exists (select 1 from `tabDoubleT Call Log` as handling_call "
        f"where handling_call.name = {link_field} and handling_call.assigned_to = {frappe.db.escape(user)})"
    )


def _call_assignee(name):
    return frappe.db.get_value("DoubleT Call Log", name, "assigned_to") if name else None


def get_doublet_call_event_permission_query_conditions(user=None, doctype=None):
    user = user or frappe.session.user
    if can_manage_calls(user):
        return ""
    if "Sales User" in frappe.get_roles(user):
        return _assigned_call_condition("`tabDoubleT Call Event`.`call_log`", user)
    return "1=0"


def has_doublet_call_event_permission(doc, user=None, ptype=None, debug=False):
    if ptype in {"read", "select"}:
        return can_handle_call(_call_assignee(doc.call_log), user)


def get_doublet_appointment_permission_query_conditions(user=None, doctype=None):
    user = user or frappe.session.user
    if user == "Administrator" or set(frappe.get_roles(user)) & CALL_MANAGER_ROLES:
        return ""
    escaped = frappe.db.escape(user, percent=False)
    shared = share.get_shared("DoubleT Appointment", user)
    conditions = [
        f"`tabDoubleT Appointment`.`owner` = {escaped}",
        f"`tabDoubleT Appointment`.`assigned_to` = {escaped}",
    ]
    if shared:
        names = ", ".join(frappe.db.escape(name, percent=False) for name in shared)
        conditions.append(f"`tabDoubleT Appointment`.`name` in ({names})")
    return f"({' or '.join(conditions)})"


def has_doublet_appointment_permission(doc, user=None, ptype=None, debug=False):
    user = user or frappe.session.user
    if user == "Administrator" or set(frappe.get_roles(user)) & CALL_MANAGER_ROLES:
        return None
    if ptype in {"read", "select", "write", "delete"}:
        if doc.owner == user or doc.assigned_to == user:
            return None
        share_field = "write" if ptype in {"write", "delete"} else "read"
        return bool(frappe.db.exists("DocShare", {
            "share_doctype": "DoubleT Appointment",
            "share_name": doc.name,
            "user": user,
            share_field: 1,
        }))
    return None
