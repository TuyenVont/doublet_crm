"""Stage Playbook & Idempotent Auto-Task API (B08: EXT-17, EXT-29)."""

import hashlib

import frappe
from frappe import _
from frappe.utils import add_days, cint, cstr, now_datetime

STAGE_DOCTYPE = "DoubleT Deal Stage"
TASK_DOCTYPE = "DoubleT Task"
DEAL_DOCTYPE = "DoubleT Deal"
LOG_DOCTYPE = "DoubleT Stage Automation Log"
MANAGER_ROLES = {"System Manager", "Sales Manager"}


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_playbook_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def build_automation_key(deal_name, stage_name, step_key):
	"""Return a deterministic idempotency key within MariaDB Data(140) length."""
	raw = f"deal_stage_auto:{cstr(deal_name).strip()}:{cstr(stage_name).strip()}:{cstr(step_key).strip()}"
	if len(raw) <= 140:
		return raw
	digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]
	return f"deal_stage_auto:sha256:{digest}"


def _resolve_step_assignee(step, deal_doc):
	rule = cstr(step.get("assignee_rule")).strip() or "Deal Owner"
	if rule == "Stage Changer":
		candidate = frappe.session.user
	elif rule == "Specific User":
		candidate = cstr(step.get("specific_user")).strip() or deal_doc.get("deal_owner") or frappe.session.user
	else:
		candidate = deal_doc.get("deal_owner") or frappe.session.user
	candidate = cstr(candidate).strip()
	if not candidate or candidate == "Guest":
		return None
	return candidate


def _resolve_step_due_date(step):
	due_in_days = step.get("due_in_days")
	if due_in_days is None or due_in_days == "":
		return None
	return add_days(now_datetime(), cint(due_in_days))


def _write_automation_log(
	deal_name,
	from_stage,
	to_stage,
	step_key,
	step_title,
	idempotency_key,
	status,
	task=None,
	message=None,
):
	"""Persist a system audit log without requiring Sales User write access on the log DocType."""
	try:
		log_doc = frappe.get_doc(
			{
				"doctype": LOG_DOCTYPE,
				"deal": deal_name,
				"from_stage": from_stage or None,
				"to_stage": to_stage,
				"step_key": step_key,
				"step_title": cstr(step_title).strip() or step_key,
				"idempotency_key": idempotency_key,
				"status": status,
				"task": task or None,
				"actor": frappe.session.user if frappe.session.user != "Guest" else None,
				"message": cstr(message).strip() or None,
				"triggered_at": now_datetime(),
			}
		)
		log_doc.insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			title="DoubleT Stage Automation Log Error",
			message=f"Could not write automation log for {deal_name} / {to_stage} / {step_key}.",
		)


def _build_playbook_task_doc(deal_doc, stage_name, step, automation_key, status="Todo"):
	task_doc = frappe.get_doc(
		{
			"doctype": TASK_DOCTYPE,
			"title": cstr(step.get("step_title")).strip(),
			"description": cstr(step.get("step_description")).strip() or None,
			"status": status,
			"priority": cstr(step.get("default_priority")).strip() or "Medium",
			"due_date": _resolve_step_due_date(step),
			"assigned_to": _resolve_step_assignee(step, deal_doc),
			"reference_doctype": DEAL_DOCTYPE,
			"reference_docname": deal_doc.name,
			"playbook_stage": stage_name,
			"playbook_step_key": cstr(step.get("step_key")).strip(),
			"automation_key": automation_key,
		}
	)
	task_doc.flags.stage_playbook_workflow = True
	return task_doc


def evaluate_stage_auto_tasks(deal_doc, from_stage=None):
	"""Create idempotent DoubleT Tasks for enabled auto-task steps of the Deal's current stage."""
	if not deal_doc or not deal_doc.name or not deal_doc.stage:
		return []
	if not frappe.db.exists(STAGE_DOCTYPE, deal_doc.stage):
		return []

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, deal_doc.stage)
	results = []

	for step in stage_doc.get("playbook_steps") or []:
		if not cint(step.get("enabled")) or not cint(step.get("auto_create_task")):
			continue

		step_key = cstr(step.get("step_key")).strip()
		if not step_key:
			continue
		automation_key = build_automation_key(deal_doc.name, stage_doc.name, step_key)

		existing_task = frappe.db.get_value(TASK_DOCTYPE, {"automation_key": automation_key}, "name")
		if existing_task:
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Skipped Duplicate",
				task=existing_task,
				message=_("Task already exists for this Deal stage step."),
			)
			results.append({"step_key": step_key, "status": "Skipped Duplicate", "task": existing_task})
			continue

		if not frappe.has_permission(TASK_DOCTYPE, "create"):
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Skipped Permission",
				message=_("Acting user lacks create permission on DoubleT Task."),
			)
			results.append({"step_key": step_key, "status": "Skipped Permission", "task": None})
			continue

		task_doc = _build_playbook_task_doc(deal_doc, stage_doc.name, step, automation_key, status="Todo")
		try:
			task_doc.insert()
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Created",
				task=task_doc.name,
			)
			results.append({"step_key": step_key, "status": "Created", "task": task_doc.name})
		except (frappe.UniqueValidationError, frappe.DuplicateEntryError):
			existing_task = frappe.db.get_value(TASK_DOCTYPE, {"automation_key": automation_key}, "name")
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Skipped Duplicate",
				task=existing_task,
				message=_("Concurrent duplicate prevented by unique automation key."),
			)
			results.append({"step_key": step_key, "status": "Skipped Duplicate", "task": existing_task})
		except frappe.PermissionError:
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Skipped Permission",
				message=_("Acting user lacks permission to create Task for this Deal."),
			)
			results.append({"step_key": step_key, "status": "Skipped Permission", "task": None})
		except Exception:
			frappe.log_error(
				title="DoubleT Stage Auto-Task Failed",
				message=f"Failed auto-task for Deal {deal_doc.name}, Stage {stage_doc.name}, Step {step_key}.",
			)
			_write_automation_log(
				deal_doc.name,
				from_stage,
				stage_doc.name,
				step_key,
				step.get("step_title"),
				automation_key,
				"Failed",
				message=_("Unexpected error while creating auto-task."),
			)
			results.append({"step_key": step_key, "status": "Failed", "task": None})

	return results


def _serialize_stage_step(row):
	return {
		"name": row.get("name"),
		"step_key": cstr(row.get("step_key")).strip(),
		"step_title": cstr(row.get("step_title")).strip(),
		"step_description": cstr(row.get("step_description")).strip(),
		"auto_create_task": cint(row.get("auto_create_task")),
		"default_priority": cstr(row.get("default_priority")).strip() or "Medium",
		"due_in_days": row.get("due_in_days") if row.get("due_in_days") is not None else None,
		"assignee_rule": cstr(row.get("assignee_rule")).strip() or "Deal Owner",
		"specific_user": cstr(row.get("specific_user")).strip(),
		"is_required": cint(row.get("is_required")),
		"enabled": 1 if (row.get("enabled") is None or cint(row.get("enabled"))) else 0,
	}


def _find_stage_step(stage_doc, step_key):
	target = cstr(step_key).strip()
	for row in stage_doc.get("playbook_steps") or []:
		if cstr(row.get("step_key")).strip() == target and cint(row.get("enabled")):
			return row
	return None


@frappe.whitelist(methods=["GET", "POST"])
def get_deal_playbook(deal):
	"""Return current stage playbook steps, permission-scoped linked Tasks, and progress."""
	_require_authenticated_user()
	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal)
	deal_doc.check_permission("read")

	if not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Deal Stages."), frappe.PermissionError)

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, deal_doc.stage)
	enabled_steps = [
		_serialize_stage_step(row)
		for row in (stage_doc.get("playbook_steps") or [])
		if cint(row.get("enabled"))
	]

	can_read_tasks = bool(frappe.has_permission(TASK_DOCTYPE, "read"))
	can_create_tasks = bool(frappe.has_permission(TASK_DOCTYPE, "create"))
	tasks_by_key = {}

	if can_read_tasks and enabled_steps:
		tasks = frappe.get_list(
			TASK_DOCTYPE,
			filters=[
				["reference_doctype", "=", DEAL_DOCTYPE],
				["reference_docname", "=", deal_doc.name],
				["playbook_stage", "=", stage_doc.name],
			],
			fields=[
				"name",
				"title",
				"status",
				"priority",
				"due_date",
				"assigned_to",
				"playbook_step_key",
				"automation_key",
			],
			order_by="creation desc",
			limit_page_length=200,
		)
		for task in tasks:
			key = cstr(task.get("playbook_step_key")).strip()
			if key and key not in tasks_by_key:
				tasks_by_key[key] = task

	steps_payload = []
	completed_count = 0
	for step in enabled_steps:
		task = tasks_by_key.get(step["step_key"])
		is_done = bool(task and task.get("status") == "Done")
		if is_done:
			completed_count += 1
		steps_payload.append(
			{
				**step,
				"task": task,
				"is_done": is_done,
			}
		)

	recent_logs = []
	if _is_playbook_manager():
		recent_logs = frappe.get_list(
			LOG_DOCTYPE,
			filters={"deal": deal_doc.name, "to_stage": stage_doc.name},
			fields=[
				"name",
				"step_key",
				"step_title",
				"status",
				"task",
				"actor",
				"message",
				"triggered_at",
			],
			order_by="triggered_at desc, creation desc",
			limit_page_length=20,
		)

	return {
		"deal": deal_doc.name,
		"stage": stage_doc.name,
		"stage_name": stage_doc.stage_name or stage_doc.name,
		"stage_type": stage_doc.stage_type,
		"playbook_summary": cstr(stage_doc.get("playbook_summary")).strip(),
		"can_manage_playbooks": _is_playbook_manager(),
		"can_read_tasks": can_read_tasks,
		"can_create_tasks": can_create_tasks,
		"tasks_restricted": not can_read_tasks,
		"total_steps": len(steps_payload),
		"completed_steps": completed_count,
		"steps": steps_payload,
		"recent_logs": recent_logs,
	}


@frappe.whitelist(methods=["POST"])
def create_playbook_task(deal, step_key):
	"""Create (or return existing) DoubleT Task for a playbook step on the Deal's current stage."""
	_require_authenticated_user()
	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal)
	deal_doc.check_permission("read")

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, deal_doc.stage)
	step = _find_stage_step(stage_doc, step_key)
	if not step:
		frappe.throw(_("Playbook step not found on current Deal Stage."), frappe.ValidationError)

	automation_key = build_automation_key(deal_doc.name, stage_doc.name, step.step_key)
	existing_name = frappe.db.get_value(TASK_DOCTYPE, {"automation_key": automation_key}, "name")
	if existing_name:
		existing_task = frappe.get_doc(TASK_DOCTYPE, existing_name)
		existing_task.check_permission("read")
		return get_deal_playbook(deal_doc.name)

	if not frappe.has_permission(TASK_DOCTYPE, "create"):
		frappe.throw(_("You do not have permission to create Tasks."), frappe.PermissionError)

	task_doc = _build_playbook_task_doc(deal_doc, stage_doc.name, step, automation_key, status="Todo")
	task_doc.insert()
	return get_deal_playbook(deal_doc.name)


@frappe.whitelist(methods=["POST"])
def toggle_playbook_step(deal, step_key, done=1):
	"""Mark a playbook step Done/Todo using its linked DoubleT Task (creating one if needed)."""
	_require_authenticated_user()
	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal)
	deal_doc.check_permission("read")

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, deal_doc.stage)
	step = _find_stage_step(stage_doc, step_key)
	if not step:
		frappe.throw(_("Playbook step not found on current Deal Stage."), frappe.ValidationError)

	mark_done = bool(cint(done))
	automation_key = build_automation_key(deal_doc.name, stage_doc.name, step.step_key)
	existing_name = frappe.db.get_value(TASK_DOCTYPE, {"automation_key": automation_key}, "name")

	if existing_name:
		task_doc = frappe.get_doc(TASK_DOCTYPE, existing_name)
		task_doc.check_permission("write")
		task_doc.status = "Done" if mark_done else "Todo"
		task_doc.save()
		return get_deal_playbook(deal_doc.name)

	if not mark_done:
		return get_deal_playbook(deal_doc.name)

	if not frappe.has_permission(TASK_DOCTYPE, "create"):
		frappe.throw(_("You do not have permission to create Tasks."), frappe.PermissionError)

	task_doc = _build_playbook_task_doc(deal_doc, stage_doc.name, step, automation_key, status="Done")
	task_doc.insert()
	return get_deal_playbook(deal_doc.name)


@frappe.whitelist(methods=["GET", "POST"])
def list_stage_playbooks(pipeline=None):
	"""List Deal Stages (optionally filtered by Pipeline) with Playbook configuration and Manager-scoped logs."""
	_require_authenticated_user()
	if not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Deal Stages."), frappe.PermissionError)

	filters = {}
	if pipeline:
		filters["pipeline"] = cstr(pipeline).strip()
	stage_names = frappe.get_list(
		STAGE_DOCTYPE,
		filters=filters,
		pluck="name",
		order_by="sort_order asc, name asc",
		limit_page_length=200,
	)
	stages = []
	for stage_name in stage_names:
		stage_doc = frappe.get_doc(STAGE_DOCTYPE, stage_name)
		stages.append(
			{
				"name": stage_doc.name,
				"stage_name": stage_doc.stage_name or stage_doc.name,
				"pipeline": stage_doc.get("pipeline"),
				"stage_type": stage_doc.stage_type,
				"sort_order": stage_doc.sort_order,
				"enabled": cint(stage_doc.enabled),
				"playbook_summary": cstr(stage_doc.get("playbook_summary")).strip(),
				"steps": [_serialize_stage_step(row) for row in (stage_doc.get("playbook_steps") or [])],
			}
		)

	can_manage = _is_playbook_manager()
	logs = []
	if can_manage:
		logs = frappe.get_list(
			LOG_DOCTYPE,
			fields=[
				"name",
				"deal",
				"from_stage",
				"to_stage",
				"step_key",
				"step_title",
				"idempotency_key",
				"status",
				"task",
				"actor",
				"message",
				"triggered_at",
			],
			order_by="triggered_at desc, creation desc",
			limit_page_length=30,
		)

	return {
		"can_manage": can_manage,
		"stages": stages,
		"logs": logs,
	}


@frappe.whitelist(methods=["POST"])
def save_stage_playbook(stage, playbook_summary=None, steps=None):
	"""Allow Sales Manager / System Manager to update only playbook_summary and playbook_steps."""
	_require_authenticated_user()
	if not _is_playbook_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can configure stage playbooks."),
			frappe.PermissionError,
		)

	if not stage or not frappe.db.exists(STAGE_DOCTYPE, stage):
		frappe.throw(_("Deal Stage '{0}' does not exist.").format(stage), frappe.ValidationError)

	if steps is None:
		steps = []
	elif isinstance(steps, str):
		steps = frappe.parse_json(steps)

	if not isinstance(steps, list):
		frappe.throw(_("Playbook steps payload must be a list."), frappe.ValidationError)

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, stage)
	stage_doc.playbook_summary = cstr(playbook_summary).strip() or None
	stage_doc.set("playbook_steps", [])
	for item in steps:
		if not isinstance(item, dict):
			frappe.throw(_("Each playbook step must be an object."), frappe.ValidationError)
		stage_doc.append(
			"playbook_steps",
			{
				"step_key": cstr(item.get("step_key")).strip(),
				"step_title": cstr(item.get("step_title")).strip(),
				"step_description": cstr(item.get("step_description")).strip() or None,
				"auto_create_task": 1 if cint(item.get("auto_create_task")) else 0,
				"default_priority": cstr(item.get("default_priority")).strip() or "Medium",
				"due_in_days": item.get("due_in_days") if item.get("due_in_days") not in (None, "") else None,
				"assignee_rule": cstr(item.get("assignee_rule")).strip() or "Deal Owner",
				"specific_user": cstr(item.get("specific_user")).strip() or None,
				"is_required": 1 if cint(item.get("is_required")) else 0,
				"enabled": 1 if (item.get("enabled") is None or cint(item.get("enabled"))) else 0,
			},
		)

	# Narrowly scoped save: Sales Manager has read-only DocPerm on DoubleT Deal Stage
	# so Kanban columns/stage master fields remain protected while playbook fields save.
	stage_doc.save(ignore_permissions=True)
	return list_stage_playbooks()
