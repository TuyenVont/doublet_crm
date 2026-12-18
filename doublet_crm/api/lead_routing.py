"""Lead Assignment Rules engine, concurrency-safe Round Robin & RBAC API (EXT-23)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr, now_datetime

RULE_DOCTYPE = "DoubleT Lead Assignment Rule"
LOG_DOCTYPE = "DoubleT Lead Assignment Log"
LEAD_DOCTYPE = "DoubleT Lead"
MANAGER_ROLES = {"System Manager", "Sales Manager"}
ELIGIBLE_CRM_ROLES = {"System Manager", "Sales Manager", "Sales User"}
ASSIGNMENT_MODES = ("Specific User", "Round Robin")


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_routing_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def is_eligible_lead_assignee(user):
	"""Return True iff user is an enabled System User with an active CRM role (excluding Guest/Admin)."""
	user = cstr(user).strip()
	if not user or user in {"Guest", "Administrator"}:
		return False
	meta = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
	if not meta or not cint(meta.enabled) or meta.user_type != "System User":
		return False
	return bool(ELIGIBLE_CRM_ROLES & set(frappe.get_roles(user)))


def validate_assignment_rule_doc(rule_doc):
	"""Validate rule conditions, priority, assignment strategy, and eligible users."""
	rule_doc.rule_name = cstr(rule_doc.get("rule_name")).strip()
	if not rule_doc.rule_name:
		frappe.throw(_("Rule Name is required."), frappe.ValidationError)

	rule_doc.enabled = 1 if (rule_doc.get("enabled") is None or cint(rule_doc.get("enabled"))) else 0
	priority = cint(rule_doc.get("priority") if rule_doc.get("priority") not in (None, "") else 100)
	if priority < 1 or priority > 9999:
		frappe.throw(_("Priority must be between 1 and 9999."), frappe.ValidationError)
	rule_doc.priority = priority

	rule_doc.source = cstr(rule_doc.get("source")).strip() or None
	rule_doc.campaign = cstr(rule_doc.get("campaign")).strip() or None
	rule_doc.utm_source = cstr(rule_doc.get("utm_source")).strip()[:140] or None
	rule_doc.company_keyword = cstr(rule_doc.get("company_keyword")).strip()[:140] or None
	rule_doc.notes = cstr(rule_doc.get("notes")).strip() or None

	mode = cstr(rule_doc.get("assignment_mode")).strip() or "Specific User"
	if mode not in ASSIGNMENT_MODES:
		frappe.throw(_("Invalid Assignment Mode '{0}'.").format(mode), frappe.ValidationError)
	rule_doc.assignment_mode = mode

	fallback_user = cstr(rule_doc.get("fallback_user")).strip() or None
	if fallback_user and not is_eligible_lead_assignee(fallback_user):
		frappe.throw(
			_("Fallback User '{0}' must be an active CRM System User.").format(fallback_user),
			frappe.ValidationError,
		)
	rule_doc.fallback_user = fallback_user

	if mode == "Specific User":
		assign_to_user = cstr(rule_doc.get("assign_to_user")).strip() or None
		if not assign_to_user:
			frappe.throw(_("Assign To User is required for Specific User mode."), frappe.ValidationError)
		if not is_eligible_lead_assignee(assign_to_user):
			frappe.throw(
				_("Assign To User '{0}' must be an active CRM System User.").format(assign_to_user),
				frappe.ValidationError,
			)
		rule_doc.assign_to_user = assign_to_user
	else:
		rule_doc.assign_to_user = None
		members = rule_doc.get("members") or []
		if not members:
			frappe.throw(
				_("At least one Round Robin Member is required for Round Robin mode."),
				frappe.ValidationError,
			)
		seen_users = set()
		enabled_eligible_count = 0
		for row in members:
			user = cstr(row.get("user")).strip()
			if not user:
				frappe.throw(_("User is required for every Round Robin Member row."), frappe.ValidationError)
			if user in seen_users:
				frappe.throw(
					_("Duplicate Round Robin Member '{0}' in rule '{1}'.").format(user, rule_doc.rule_name),
					frappe.ValidationError,
				)
			seen_users.add(user)
			row.user = user
			row.enabled = 1 if (row.get("enabled") is None or cint(row.get("enabled"))) else 0
			if row.enabled:
				if not is_eligible_lead_assignee(user):
					frappe.throw(
						_("Round Robin Member '{0}' must be an active CRM System User.").format(user),
						frappe.ValidationError,
					)
				enabled_eligible_count += 1
		if enabled_eligible_count == 0 and not fallback_user:
			frappe.throw(
				_("Enable at least one Round Robin Member or configure a Fallback User."),
				frappe.ValidationError,
			)


def _rule_matches_lead_fields(rule_doc, source=None, campaign=None, utm_source=None, company_name=None):
	if rule_doc.get("source") and cstr(rule_doc.source).strip() != cstr(source).strip():
		return False
	if rule_doc.get("campaign") and cstr(rule_doc.campaign).strip() != cstr(campaign).strip():
		return False
	if rule_doc.get("utm_source"):
		if cstr(rule_doc.utm_source).strip().lower() != cstr(utm_source).strip().lower():
			return False
	if rule_doc.get("company_keyword"):
		kw = cstr(rule_doc.company_keyword).strip().lower()
		if kw not in cstr(company_name).strip().lower():
			return False
	return True


def _pick_next_round_robin_user(eligible_members, last_assigned_user):
	if not eligible_members:
		return None
	last = cstr(last_assigned_user).strip()
	if last in eligible_members:
		idx = eligible_members.index(last)
		return eligible_members[(idx + 1) % len(eligible_members)]
	return eligible_members[0]


def _resolve_assignee_for_rule(rule_doc, mutate_pointer=True):
	"""Resolve assignee and fallback status for a matched rule. Uses FOR UPDATE when mutating Round Robin."""
	if rule_doc.assignment_mode == "Specific User":
		primary = cstr(rule_doc.assign_to_user).strip()
		if is_eligible_lead_assignee(primary):
			return primary, False, None
		fallback = cstr(rule_doc.fallback_user).strip()
		if is_eligible_lead_assignee(fallback):
			return fallback, True, _("Primary assignee '{0}' is unavailable; used fallback.").format(primary)
		return None, False, _("Primary assignee and fallback are unavailable.")

	# Round Robin
	last_assigned = rule_doc.last_assigned_user
	if mutate_pointer:
		locked = frappe.db.sql(
			"select `name`, `last_assigned_user` from `tabDoubleT Lead Assignment Rule` "
			"where `name` = %s for update",
			(rule_doc.name,),
			as_dict=True,
		)
		if locked:
			last_assigned = locked[0].get("last_assigned_user")

	eligible_members = [
		cstr(row.get("user")).strip()
		for row in (rule_doc.get("members") or [])
		if cint(row.get("enabled")) and is_eligible_lead_assignee(row.get("user"))
	]
	chosen = _pick_next_round_robin_user(eligible_members, last_assigned)
	if chosen:
		if mutate_pointer:
			frappe.db.set_value(
				RULE_DOCTYPE,
				rule_doc.name,
				{
					"last_assigned_user": chosen,
					"last_assigned_at": now_datetime(),
				},
				update_modified=False,
			)
		return chosen, False, None

	fallback = cstr(rule_doc.fallback_user).strip()
	if is_eligible_lead_assignee(fallback):
		return fallback, True, _("No eligible Round Robin members; used fallback.")
	return None, False, _("No eligible Round Robin members or fallback user.")


def _find_matching_rule(source=None, campaign=None, utm_source=None, company_name=None):
	rule_names = frappe.db.get_all(
		RULE_DOCTYPE,
		filters={"enabled": 1},
		pluck="name",
		order_by="priority asc, creation asc, name asc",
		limit_page_length=200,
	)
	for rule_name in rule_names:
		rule_doc = frappe.get_doc(RULE_DOCTYPE, rule_name)
		if _rule_matches_lead_fields(
			rule_doc,
			source=source,
			campaign=campaign,
			utm_source=utm_source,
			company_name=company_name,
		):
			return rule_doc
	return None


def apply_lead_assignment_rules(lead_doc):
	"""Auto-assign lead_owner on DoubleT Lead insert if lead_owner is blank."""
	if not lead_doc:
		return
	if cstr(lead_doc.get("lead_owner")).strip():
		# Respect explicit manual / caller-provided lead_owner.
		return

	rule_doc = _find_matching_rule(
		source=lead_doc.get("source"),
		campaign=lead_doc.get("campaign"),
		utm_source=lead_doc.get("utm_source"),
		company_name=lead_doc.get("company_name"),
	)
	if not rule_doc:
		return

	assigned_user, used_fallback, reason = _resolve_assignee_for_rule(rule_doc, mutate_pointer=True)
	if assigned_user:
		lead_doc.lead_owner = assigned_user
		# Internal-only flag so validate_crm_protected_fields accepts system routing
		# without opening client-supplied owner spoofing.
		lead_doc.flags.allow_crm_owner_assignment = True
		lead_doc.flags.ext23_routing_outcome = {
			"rule": rule_doc.name,
			"rule_name": rule_doc.rule_name,
			"assignment_mode": rule_doc.assignment_mode,
			"assigned_user": assigned_user,
			"used_fallback": 1 if used_fallback else 0,
			"status": "Fallback Assigned" if used_fallback else "Assigned",
			"reason": reason,
		}
	else:
		lead_doc.flags.ext23_routing_outcome = {
			"rule": rule_doc.name,
			"rule_name": rule_doc.rule_name,
			"assignment_mode": rule_doc.assignment_mode,
			"assigned_user": None,
			"used_fallback": 0,
			"status": "No Eligible User",
			"reason": reason,
		}


def record_lead_assignment_outcome(lead_doc):
	"""Persist audit log and notify assigned user after Lead insert."""
	outcome = lead_doc.flags.get("ext23_routing_outcome") if lead_doc else None
	if not outcome or not lead_doc.name:
		return
	lead_doc.flags.ext23_routing_outcome = None

	try:
		frappe.get_doc(
			{
				"doctype": LOG_DOCTYPE,
				"lead": lead_doc.name,
				"rule": outcome.get("rule"),
				"rule_name": outcome.get("rule_name"),
				"assignment_mode": outcome.get("assignment_mode"),
				"assigned_user": outcome.get("assigned_user"),
				"used_fallback": cint(outcome.get("used_fallback")),
				"status": outcome.get("status"),
				"reason": outcome.get("reason"),
				"triggered_by": frappe.session.user if frappe.session.user != "Guest" else None,
				"triggered_at": now_datetime(),
			}
		).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			title="DoubleT Lead Assignment Log Error",
			message=f"Could not write assignment log for Lead {lead_doc.name}.",
		)

	assigned_user = outcome.get("assigned_user")
	if assigned_user and outcome.get("status") in {"Assigned", "Fallback Assigned"} and assigned_user != frappe.session.user:
		try:
			lead_label = " ".join(filter(None, [lead_doc.first_name, lead_doc.last_name])) or lead_doc.name
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"for_user": assigned_user,
					"from_user": frappe.session.user if frappe.session.user != "Guest" else assigned_user,
					"type": "Assignment",
					"document_type": LEAD_DOCTYPE,
					"document_name": lead_doc.name,
					"subject": _("Lead assigned to you: {0}").format(lead_label),
				}
			).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(
				title="DoubleT Lead Assignment Notification Error",
				message=f"Could not notify {assigned_user} for Lead {lead_doc.name}.",
			)


def _user_display_map(usernames):
	names = [u for u in set(usernames or []) if u]
	if not names:
		return {}
	rows = frappe.db.get_all("User", filters={"name": ["in", names]}, fields=["name", "full_name"])
	return {r.name: (r.full_name or r.name) for r in rows}


def _serialize_rule(rule_doc, user_labels=None):
	user_labels = user_labels or {}
	members = []
	for row in rule_doc.get("members") or []:
		u = cstr(row.get("user")).strip()
		members.append(
			{
				"name": row.get("name"),
				"user": u,
				"full_name": user_labels.get(u, u),
				"enabled": cint(row.get("enabled")),
				"eligible": is_eligible_lead_assignee(u) if u else False,
			}
		)

	assign_to = cstr(rule_doc.get("assign_to_user")).strip()
	fallback = cstr(rule_doc.get("fallback_user")).strip()
	last_user = cstr(rule_doc.get("last_assigned_user")).strip()

	return {
		"name": rule_doc.name,
		"rule_name": rule_doc.rule_name,
		"enabled": cint(rule_doc.enabled),
		"priority": cint(rule_doc.priority),
		"source": cstr(rule_doc.get("source")).strip(),
		"campaign": cstr(rule_doc.get("campaign")).strip(),
		"utm_source": cstr(rule_doc.get("utm_source")).strip(),
		"company_keyword": cstr(rule_doc.get("company_keyword")).strip(),
		"assignment_mode": rule_doc.assignment_mode,
		"assign_to_user": assign_to,
		"assign_to_user_label": user_labels.get(assign_to, assign_to) if assign_to else "",
		"assign_to_eligible": is_eligible_lead_assignee(assign_to) if assign_to else True,
		"members": members,
		"fallback_user": fallback,
		"fallback_user_label": user_labels.get(fallback, fallback) if fallback else "",
		"fallback_eligible": is_eligible_lead_assignee(fallback) if fallback else True,
		"last_assigned_user": last_user,
		"last_assigned_user_label": user_labels.get(last_user, last_user) if last_user else "",
		"last_assigned_at": cstr(rule_doc.get("last_assigned_at") or ""),
		"notes": cstr(rule_doc.get("notes")).strip(),
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_lead_assignment_rules():
	"""List Lead Assignment Rules (Manager full CRUD; Sales User read-only; Guest 403)."""
	_require_authenticated_user()
	if not frappe.has_permission(RULE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Lead Assignment Rules."), frappe.PermissionError)

	rule_names = frappe.get_list(
		RULE_DOCTYPE,
		pluck="name",
		order_by="priority asc, creation asc, name asc",
		limit_page_length=200,
	)
	rule_docs = [frappe.get_doc(RULE_DOCTYPE, name) for name in rule_names]
	all_users = []
	for doc in rule_docs:
		all_users.extend([doc.assign_to_user, doc.fallback_user, doc.last_assigned_user])
		all_users.extend(row.user for row in (doc.members or []))
	user_labels = _user_display_map(all_users)

	return {
		"can_manage": _is_routing_manager(),
		"rules": [_serialize_rule(doc, user_labels=user_labels) for doc in rule_docs],
	}


@frappe.whitelist(methods=["POST"])
def save_lead_assignment_rule(data=None):
	"""Create or update a Lead Assignment Rule (Sales Manager / System Manager only)."""
	_require_authenticated_user()
	if not _is_routing_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can manage Lead Assignment Rules."),
			frappe.PermissionError,
		)

	if isinstance(data, str):
		data = frappe.parse_json(data)
	if not isinstance(data, dict):
		frappe.throw(_("Rule payload must be an object."), frappe.ValidationError)

	name = cstr(data.get("name")).strip()
	if name:
		if not frappe.db.exists(RULE_DOCTYPE, name):
			frappe.throw(_("Lead Assignment Rule '{0}' does not exist.").format(name), frappe.DoesNotExistError)
		rule_doc = frappe.get_doc(RULE_DOCTYPE, name)
	else:
		rule_doc = frappe.new_doc(RULE_DOCTYPE)

	rule_doc.rule_name = cstr(data.get("rule_name")).strip()
	rule_doc.enabled = 1 if (data.get("enabled") is None or cint(data.get("enabled"))) else 0
	rule_doc.priority = cint(data.get("priority") if data.get("priority") not in (None, "") else 100)
	rule_doc.source = cstr(data.get("source")).strip() or None
	rule_doc.campaign = cstr(data.get("campaign")).strip() or None
	rule_doc.utm_source = cstr(data.get("utm_source")).strip() or None
	rule_doc.company_keyword = cstr(data.get("company_keyword")).strip() or None
	rule_doc.assignment_mode = cstr(data.get("assignment_mode")).strip() or "Specific User"
	rule_doc.assign_to_user = cstr(data.get("assign_to_user")).strip() or None
	rule_doc.fallback_user = cstr(data.get("fallback_user")).strip() or None
	rule_doc.notes = cstr(data.get("notes")).strip() or None

	rule_doc.set("members", [])
	for item in data.get("members") or []:
		if not isinstance(item, dict):
			continue
		u = cstr(item.get("user")).strip()
		if not u:
			continue
		rule_doc.append(
			"members",
			{
				"user": u,
				"enabled": 1 if (item.get("enabled") is None or cint(item.get("enabled"))) else 0,
			},
		)

	rule_doc.save()
	return list_lead_assignment_rules()


@frappe.whitelist(methods=["POST"])
def delete_lead_assignment_rule(name):
	"""Delete a Lead Assignment Rule (Sales Manager / System Manager only)."""
	_require_authenticated_user()
	if not _is_routing_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can delete Lead Assignment Rules."),
			frappe.PermissionError,
		)

	name = cstr(name).strip()
	if not name or not frappe.db.exists(RULE_DOCTYPE, name):
		frappe.throw(_("Lead Assignment Rule does not exist."), frappe.DoesNotExistError)

	# Preserve audit log history (rule_name snapshot) while detaching the deleted rule link.
	frappe.db.set_value(LOG_DOCTYPE, {"rule": name}, "rule", None, update_modified=False)
	frappe.delete_doc(RULE_DOCTYPE, name)
	return list_lead_assignment_rules()


@frappe.whitelist(methods=["GET", "POST"])
def preview_lead_assignment(source=None, campaign=None, utm_source=None, company_name=None):
	"""Dry-run routing preview without mutating Round Robin pointer (Manager/Admin only)."""
	_require_authenticated_user()
	if not _is_routing_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can preview Lead Assignment Rules."),
			frappe.PermissionError,
		)

	rule_doc = _find_matching_rule(
		source=source,
		campaign=campaign,
		utm_source=utm_source,
		company_name=company_name,
	)
	if not rule_doc:
		return {
			"matched": False,
			"rule": None,
			"rule_name": None,
			"assignment_mode": None,
			"assigned_user": None,
			"assigned_user_label": None,
			"used_fallback": False,
			"reason": _("No enabled Lead Assignment Rule matched these inputs."),
		}

	assigned_user, used_fallback, reason = _resolve_assignee_for_rule(rule_doc, mutate_pointer=False)
	user_labels = _user_display_map([assigned_user]) if assigned_user else {}
	return {
		"matched": True,
		"rule": rule_doc.name,
		"rule_name": rule_doc.rule_name,
		"assignment_mode": rule_doc.assignment_mode,
		"assigned_user": assigned_user,
		"assigned_user_label": user_labels.get(assigned_user, assigned_user) if assigned_user else None,
		"used_fallback": bool(used_fallback),
		"reason": reason,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_lead_assignment_logs(lead=None, rule=None, limit=50):
	"""Return Lead Assignment Logs scoped by Lead read permission or Manager role."""
	_require_authenticated_user()
	lead = cstr(lead).strip()
	rule = cstr(rule).strip()
	limit = min(max(cint(limit or 50), 1), 200)

	if lead:
		if not frappe.db.exists(LEAD_DOCTYPE, lead):
			frappe.throw(_("Lead does not exist."), frappe.DoesNotExistError)
		lead_doc = frappe.get_doc(LEAD_DOCTYPE, lead)
		lead_doc.check_permission("read")
		filters = {"lead": lead_doc.name}
	else:
		if not _is_routing_manager():
			frappe.throw(
				_("Only Sales Manager or System Manager can view all Lead Assignment Logs."),
				frappe.PermissionError,
			)
		filters = {"rule": rule} if rule else {}

	rows = frappe.db.get_all(
		LOG_DOCTYPE,
		filters=filters,
		fields=[
			"name",
			"lead",
			"rule",
			"rule_name",
			"assignment_mode",
			"assigned_user",
			"used_fallback",
			"status",
			"reason",
			"triggered_by",
			"triggered_at",
		],
		order_by="triggered_at desc, creation desc",
		limit_page_length=limit,
	)
	user_labels = _user_display_map([r.assigned_user for r in rows])
	for r in rows:
		r["assigned_user_label"] = user_labels.get(r.assigned_user, r.assigned_user) if r.assigned_user else ""
	return {"logs": rows}
