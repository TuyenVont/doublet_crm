"""Multi-Pipeline Management & Controlled Deal Pipeline Switch API (EXT-18)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt

from doublet_crm.api.stage_rules import apply_stage_field_values
from doublet_crm.patches.backfill_default_pipeline import ensure_default_pipeline

PIPELINE_DOCTYPE = "DoubleT Pipeline"
STAGE_DOCTYPE = "DoubleT Deal Stage"
DEAL_DOCTYPE = "DoubleT Deal"
MANAGER_ROLES = {"System Manager", "Sales Manager"}

DEFAULT_STAGE_TEMPLATES = (
	{"stage_name": "Qualification", "stage_type": "OPEN", "sort_order": 1, "color": "#3B82F6"},
	{"stage_name": "Proposal", "stage_type": "OPEN", "sort_order": 2, "color": "#6366F1"},
	{"stage_name": "Negotiation", "stage_type": "OPEN", "sort_order": 3, "color": "#F59E0B"},
	{"stage_name": "Won", "stage_type": "WON", "sort_order": 4, "color": "#10B981"},
	{"stage_name": "Lost", "stage_type": "LOST", "sort_order": 5, "color": "#EF4444"},
)


def _require_authenticated_user() -> str:
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	return user


def _is_pipeline_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def _require_pipeline_manager():
	_require_authenticated_user()
	if not _is_pipeline_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can manage Pipelines and Stages."),
			frappe.PermissionError,
		)


@frappe.whitelist(methods=["GET", "POST"])
def list_pipelines(include_disabled=0):
	"""Return readable Pipelines with their Stages and permission-scoped Deal counts."""
	_require_authenticated_user()
	if not frappe.has_permission(PIPELINE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Pipelines."), frappe.PermissionError)
	if not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Deal Stages."), frappe.PermissionError)

	default_pipeline = ensure_default_pipeline() if frappe.db.table_exists(PIPELINE_DOCTYPE) else None

	filters = {} if cint(include_disabled) else {"enabled": 1}
	pipelines = frappe.get_list(
		PIPELINE_DOCTYPE,
		filters=filters,
		fields=["name", "pipeline_name", "pipeline_code", "description", "is_default", "enabled", "sort_order"],
		order_by="is_default desc, sort_order asc, pipeline_name asc",
		limit_page_length=100,
	)

	stage_filters = {} if cint(include_disabled) else {"enabled": 1}
	stages = frappe.get_list(
		STAGE_DOCTYPE,
		filters=stage_filters,
		fields=[
			"name",
			"stage_name",
			"pipeline",
			"stage_type",
			"sort_order",
			"color",
			"enabled",
			"probability_configured",
			"probability",
		],
		order_by="sort_order asc, stage_name asc",
		limit_page_length=500,
	)

	stages_by_pipeline = {}
	for st in stages:
		pid = cstr(st.get("pipeline")).strip() or default_pipeline
		stages_by_pipeline.setdefault(pid, []).append(
			{
				"name": st.name,
				"stage_name": st.stage_name or st.name,
				"pipeline": pid,
				"stage_type": st.stage_type,
				"sort_order": cint(st.sort_order),
				"color": st.color,
				"enabled": cint(st.enabled),
				"probability_configured": cint(st.get("probability_configured")),
				"probability": st.get("probability"),
			}
		)

	deal_counts = {}
	if frappe.has_permission(DEAL_DOCTYPE, "read"):
		deal_rows = frappe.get_list(
			DEAL_DOCTYPE,
			fields=["pipeline"],
			limit_page_length=0,
		)
		for row in deal_rows:
			pid = cstr(row.get("pipeline")).strip() or default_pipeline
			if pid:
				deal_counts[pid] = deal_counts.get(pid, 0) + 1

	result = []
	for p in pipelines:
		p_stages = stages_by_pipeline.get(p.name, [])
		result.append(
			{
				"name": p.name,
				"pipeline_name": p.pipeline_name,
				"pipeline_code": p.pipeline_code,
				"description": p.description or "",
				"is_default": cint(p.is_default),
				"enabled": cint(p.enabled),
				"sort_order": cint(p.sort_order),
				"stage_count": len(p_stages),
				"deal_count": deal_counts.get(p.name, 0),
				"stages": p_stages,
			}
		)

	return {
		"can_manage": _is_pipeline_manager(),
		"default_pipeline": default_pipeline,
		"pipelines": result,
	}


@frappe.whitelist(methods=["POST"])
def save_pipeline(
	pipeline=None,
	pipeline_name=None,
	pipeline_code=None,
	description=None,
	is_default=0,
	enabled=1,
	sort_order=10,
	create_default_stages=1,
):
	"""Create or update a DoubleT Pipeline (Sales Manager / System Manager / Administrator only)."""
	_require_pipeline_manager()
	pipeline = cstr(pipeline).strip()
	is_new = not bool(pipeline)

	if is_new:
		doc = frappe.get_doc(
			{
				"doctype": PIPELINE_DOCTYPE,
				"pipeline_name": cstr(pipeline_name).strip(),
				"pipeline_code": cstr(pipeline_code).strip() or None,
				"description": cstr(description).strip() or None,
				"is_default": 1 if cint(is_default) else 0,
				"enabled": 1 if (enabled is None or cint(enabled)) else 0,
				"sort_order": cint(sort_order if sort_order not in (None, "") else 10),
			}
		)
		doc.insert(ignore_permissions=True)
		if cint(create_default_stages):
			for tpl in DEFAULT_STAGE_TEMPLATES:
				stage_doc = frappe.get_doc(
					{
						"doctype": STAGE_DOCTYPE,
						"pipeline": doc.name,
						"stage_name": tpl["stage_name"],
						"stage_type": tpl["stage_type"],
						"sort_order": tpl["sort_order"],
						"color": tpl["color"],
						"enabled": 1,
					}
				)
				stage_doc.insert(ignore_permissions=True)
	else:
		if not frappe.db.exists(PIPELINE_DOCTYPE, pipeline):
			frappe.throw(_("Pipeline does not exist."), frappe.DoesNotExistError)
		doc = frappe.get_doc(PIPELINE_DOCTYPE, pipeline)
		if pipeline_name is not None:
			doc.pipeline_name = cstr(pipeline_name).strip()
		if pipeline_code is not None and cstr(pipeline_code).strip():
			doc.pipeline_code = cstr(pipeline_code).strip()
		if description is not None:
			doc.description = cstr(description).strip() or None
		doc.is_default = 1 if cint(is_default) else 0
		doc.enabled = 1 if (enabled is None or cint(enabled)) else 0
		if sort_order not in (None, ""):
			doc.sort_order = cint(sort_order)
		doc.save(ignore_permissions=True)

	return {
		"name": doc.name,
		"pipeline_name": doc.pipeline_name,
		"pipeline_code": doc.pipeline_code,
		"description": doc.description or "",
		"is_default": cint(doc.is_default),
		"enabled": cint(doc.enabled),
		"sort_order": cint(doc.sort_order),
	}


@frappe.whitelist(methods=["POST"])
def delete_pipeline(pipeline):
	"""Delete a non-default Pipeline if no Deals reference it or its Stages."""
	_require_pipeline_manager()
	pipeline = cstr(pipeline).strip()
	if not pipeline or not frappe.db.exists(PIPELINE_DOCTYPE, pipeline):
		frappe.throw(_("Pipeline does not exist."), frappe.DoesNotExistError)

	doc = frappe.get_doc(PIPELINE_DOCTYPE, pipeline)
	if cint(doc.is_default):
		frappe.throw(_("Cannot delete the Default Pipeline."), frappe.ValidationError)

	deal_count = frappe.db.count(DEAL_DOCTYPE, {"pipeline": pipeline})
	if deal_count:
		frappe.throw(
			_("Cannot delete Pipeline '{0}' because {1} Deal(s) still reference it. Disable it instead.").format(
				doc.pipeline_name, deal_count
			),
			frappe.ValidationError,
		)

	stages = frappe.get_all(STAGE_DOCTYPE, filters={"pipeline": pipeline}, pluck="name")
	for stage_name in stages:
		if frappe.db.exists(DEAL_DOCTYPE, {"stage": stage_name}):
			frappe.throw(
				_("Cannot delete Pipeline '{0}' because Stage '{1}' is still used by Deals.").format(
					doc.pipeline_name, stage_name
				),
				frappe.ValidationError,
			)

	for stage_name in stages:
		frappe.delete_doc(STAGE_DOCTYPE, stage_name, ignore_permissions=True)

	frappe.delete_doc(PIPELINE_DOCTYPE, pipeline, ignore_permissions=True)
	return {"deleted": True, "pipeline": pipeline}


@frappe.whitelist(methods=["POST"])
def save_pipeline_stage(
	pipeline,
	stage=None,
	stage_name=None,
	stage_type="OPEN",
	sort_order=10,
	probability_configured=0,
	probability=None,
	color=None,
	enabled=1,
):
	"""Create or update a Deal Stage within a specific Pipeline."""
	_require_pipeline_manager()
	pipeline = cstr(pipeline).strip()
	stage = cstr(stage).strip()

	if not pipeline or not frappe.db.exists(PIPELINE_DOCTYPE, pipeline):
		frappe.throw(_("Pipeline does not exist."), frappe.DoesNotExistError)

	if not stage:
		doc = frappe.get_doc(
			{
				"doctype": STAGE_DOCTYPE,
				"pipeline": pipeline,
				"stage_name": cstr(stage_name).strip(),
				"stage_type": cstr(stage_type or "OPEN").strip().upper(),
				"sort_order": cint(sort_order if sort_order not in (None, "") else 10),
				"probability_configured": 1 if cint(probability_configured) else 0,
				"probability": flt(probability) if cint(probability_configured) and probability not in (None, "") else None,
				"color": cstr(color).strip() or None,
				"enabled": 1 if (enabled is None or cint(enabled)) else 0,
			}
		)
		doc.insert(ignore_permissions=True)
	else:
		if not frappe.db.exists(STAGE_DOCTYPE, stage):
			frappe.throw(_("Deal Stage does not exist."), frappe.DoesNotExistError)
		doc = frappe.get_doc(STAGE_DOCTYPE, stage)
		if cstr(doc.get("pipeline")).strip() and doc.pipeline != pipeline:
			frappe.throw(_("Stage does not belong to the selected Pipeline."), frappe.ValidationError)
		doc.pipeline = pipeline
		if stage_name is not None:
			doc.stage_name = cstr(stage_name).strip()
		if stage_type is not None:
			doc.stage_type = cstr(stage_type).strip().upper()
		if sort_order not in (None, ""):
			doc.sort_order = cint(sort_order)
		doc.probability_configured = 1 if cint(probability_configured) else 0
		doc.probability = flt(probability) if cint(probability_configured) and probability not in (None, "") else None
		if color is not None:
			doc.color = cstr(color).strip() or None
		doc.enabled = 1 if (enabled is None or cint(enabled)) else 0
		doc.save(ignore_permissions=True)

	return {
		"name": doc.name,
		"stage_name": doc.stage_name,
		"pipeline": doc.pipeline,
		"stage_type": doc.stage_type,
		"sort_order": cint(doc.sort_order),
		"color": doc.color,
		"enabled": cint(doc.enabled),
		"probability_configured": cint(doc.get("probability_configured")),
		"probability": doc.get("probability"),
	}


@frappe.whitelist(methods=["POST"])
def change_deal_pipeline(deal, target_pipeline, target_stage, field_values=None, lost_reason=None):
	"""Atomically move a Deal to target_pipeline + target_stage, enforcing EXT-16, LOST, and B08 auto-tasks."""
	_require_authenticated_user()
	deal = cstr(deal).strip()
	target_pipeline = cstr(target_pipeline).strip()
	target_stage = cstr(target_stage).strip()

	if not deal or not frappe.db.exists(DEAL_DOCTYPE, deal):
		frappe.throw(_("Deal does not exist."), frappe.DoesNotExistError)
	if not target_pipeline or not frappe.db.exists(PIPELINE_DOCTYPE, target_pipeline):
		frappe.throw(_("Target Pipeline does not exist."), frappe.ValidationError)
	if not target_stage or not frappe.db.exists(STAGE_DOCTYPE, target_stage):
		frappe.throw(_("Target Stage does not exist."), frappe.ValidationError)
	if not frappe.has_permission(PIPELINE_DOCTYPE, "read") or not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Pipelines or Stages."), frappe.PermissionError)

	pipeline_doc = frappe.get_doc(PIPELINE_DOCTYPE, target_pipeline)
	if not cint(pipeline_doc.enabled):
		frappe.throw(_("Target Pipeline '{0}' is disabled.").format(pipeline_doc.pipeline_name), frappe.ValidationError)

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, target_stage)
	if not cint(stage_doc.enabled):
		frappe.throw(_("Target Stage '{0}' is disabled.").format(stage_doc.stage_name or stage_doc.name), frappe.ValidationError)
	if cstr(stage_doc.get("pipeline")).strip() != target_pipeline:
		frappe.throw(
			_("Target Stage '{0}' does not belong to Pipeline '{1}'.").format(
				stage_doc.stage_name or stage_doc.name, pipeline_doc.pipeline_name
			),
			frappe.ValidationError,
		)

	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal)
	deal_doc.check_permission("write")

	apply_stage_field_values(deal_doc, stage_doc, field_values=field_values, lost_reason=lost_reason)

	deal_doc.pipeline = target_pipeline
	deal_doc.stage = target_stage
	deal_doc.save()

	return {
		"deal": deal_doc.name,
		"pipeline": deal_doc.pipeline,
		"pipeline_name": pipeline_doc.pipeline_name,
		"stage": deal_doc.stage,
		"stage_name": stage_doc.stage_name or stage_doc.name,
		"stage_type": stage_doc.stage_type,
		"lost_reason": deal_doc.lost_reason,
		"won_on": deal_doc.won_on,
		"lost_on": deal_doc.lost_on,
	}
