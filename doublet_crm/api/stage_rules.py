"""Dynamic Stage Required Fields API & validation (EXT-16)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt

STAGE_DOCTYPE = "DoubleT Deal Stage"
DEAL_DOCTYPE = "DoubleT Deal"
MANAGER_ROLES = {"System Manager", "Sales Manager"}

# Explicit allowlist of DoubleT Deal fields that can be configured as stage requirements.
ALLOWED_STAGE_REQUIRED_FIELDS = {
	"amount": {
		"fieldname": "amount",
		"label": "Amount",
		"fieldtype": "Currency",
		"options": None,
		"applicable_deal_type": None,
	},
	"currency": {
		"fieldname": "currency",
		"label": "Currency",
		"fieldtype": "Link",
		"options": "Currency",
		"applicable_deal_type": None,
	},
	"expected_close_date": {
		"fieldname": "expected_close_date",
		"label": "Expected Close Date",
		"fieldtype": "Date",
		"options": None,
		"applicable_deal_type": None,
	},
	"probability": {
		"fieldname": "probability",
		"label": "Close Probability",
		"fieldtype": "Percent",
		"options": None,
		"applicable_deal_type": None,
	},
	"deal_owner": {
		"fieldname": "deal_owner",
		"label": "Deal Owner",
		"fieldtype": "Link",
		"options": "User",
		"applicable_deal_type": None,
	},
	"contact": {
		"fieldname": "contact",
		"label": "Contact",
		"fieldtype": "Link",
		"options": "DoubleT Contact",
		"applicable_deal_type": None,
	},
	"company": {
		"fieldname": "company",
		"label": "Company",
		"fieldtype": "Link",
		"options": "DoubleT Company",
		"applicable_deal_type": "COMPANY",
	},
	"deal_contacts": {
		"fieldname": "deal_contacts",
		"label": "Deal Contacts",
		"fieldtype": "Table",
		"options": "DoubleT Deal Contact",
		"applicable_deal_type": None,
	},
	"interested_products": {
		"fieldname": "interested_products",
		"label": "Interested Products",
		"fieldtype": "Table",
		"options": "DoubleT Deal Product",
		"applicable_deal_type": None,
	},
	"source": {
		"fieldname": "source",
		"label": "Source",
		"fieldtype": "Link",
		"options": "DoubleT Lead Source",
		"applicable_deal_type": None,
	},
	"campaign": {
		"fieldname": "campaign",
		"label": "Campaign",
		"fieldtype": "Link",
		"options": "DoubleT Campaign",
		"applicable_deal_type": None,
	},
	"utm_source": {
		"fieldname": "utm_source",
		"label": "UTM Source",
		"fieldtype": "Data",
		"options": None,
		"applicable_deal_type": None,
	},
	"lost_reason": {
		"fieldname": "lost_reason",
		"label": "Lost Reason",
		"fieldtype": "Small Text",
		"options": None,
		"applicable_deal_type": None,
	},
}


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_stage_rule_manager(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def validate_stage_required_fields_config(stage_doc):
	"""Validate and normalize required_fields child rows on DoubleT Deal Stage."""
	seen = set()
	for row in stage_doc.get("required_fields") or []:
		fieldname = cstr(row.get("fieldname")).strip()
		if not fieldname or fieldname not in ALLOWED_STAGE_REQUIRED_FIELDS:
			frappe.throw(
				_("Field '{0}' is not allowed as a stage required field.").format(fieldname or ""),
				frappe.ValidationError,
			)
		if fieldname in seen:
			frappe.throw(
				_("Duplicate required field '{0}' in Stage '{1}'.").format(
					fieldname, stage_doc.stage_name or stage_doc.name
				),
				frappe.ValidationError,
			)
		seen.add(fieldname)

		meta = ALLOWED_STAGE_REQUIRED_FIELDS[fieldname]
		row.fieldname = fieldname
		row.label = meta["label"]
		row.error_message = cstr(row.get("error_message")).strip()[:200] or None
		row.enabled = 1 if (row.get("enabled") is None or cint(row.get("enabled"))) else 0


def _is_deal_field_missing(deal_doc, fieldname):
	meta = ALLOWED_STAGE_REQUIRED_FIELDS.get(fieldname)
	if not meta:
		return False

	applicable_type = meta.get("applicable_deal_type")
	if applicable_type and cstr(deal_doc.get("deal_type")).strip() != applicable_type:
		return False

	if fieldname == "amount":
		return flt(deal_doc.get("amount")) <= 0
	if fieldname == "probability":
		return not cint(deal_doc.get("probability_configured")) or deal_doc.get("probability") is None
	if meta["fieldtype"] == "Table":
		return len(deal_doc.get(fieldname) or []) == 0
	return not cstr(deal_doc.get(fieldname)).strip()


def _can_user_edit_deal_field(deal_doc, fieldname):
	if not deal_doc.has_permission("write"):
		return False
	meta = frappe.get_meta(DEAL_DOCTYPE)
	df = meta.get_field(fieldname)
	if not df:
		return False
	permlevel = cint(df.permlevel)
	if permlevel == 0:
		return True
	return bool(deal_doc.has_permlevel_access_to(fieldname, df=df, permission_type="write"))


def get_missing_stage_required_fields(deal_doc, stage_doc):
	"""Return missing required field descriptors for deal_doc entering stage_doc."""
	missing = []
	for row in stage_doc.get("required_fields") or []:
		if not cint(row.get("enabled")):
			continue
		fieldname = cstr(row.get("fieldname")).strip()
		meta = ALLOWED_STAGE_REQUIRED_FIELDS.get(fieldname)
		if not meta:
			continue
		if _is_deal_field_missing(deal_doc, fieldname):
			missing.append(
				{
					"fieldname": fieldname,
					"label": meta["label"],
					"fieldtype": meta["fieldtype"],
					"options": meta["options"],
					"error_message": cstr(row.get("error_message")).strip(),
					"can_edit": _can_user_edit_deal_field(deal_doc, fieldname),
				}
			)
	return missing


def validate_deal_stage_required_fields(deal_doc, previous=None):
	"""Enforce dynamic stage required fields only on insert or real stage transition."""
	if not deal_doc or not deal_doc.get("stage"):
		return
	if not deal_doc.is_new() and previous and previous.get("stage") == deal_doc.get("stage"):
		# Preserve backward compatibility when editing existing Deals without changing Stage.
		return
	if not frappe.db.exists(STAGE_DOCTYPE, deal_doc.stage):
		return

	stage_doc = frappe.get_cached_doc(STAGE_DOCTYPE, deal_doc.stage)
	missing = get_missing_stage_required_fields(deal_doc, stage_doc)
	if not missing:
		return

	stage_label = stage_doc.stage_name or stage_doc.name
	details = []
	for item in missing:
		label = _(item["label"])
		if item["error_message"]:
			details.append(f"{label} ({item['error_message']})")
		else:
			details.append(label)

	frappe.throw(
		_("Cannot move Deal to stage '{0}'. Missing required fields: {1}.").format(
			stage_label, ", ".join(details)
		),
		frappe.ValidationError,
	)


def _serialize_required_field(row):
	fieldname = cstr(row.get("fieldname")).strip()
	meta = ALLOWED_STAGE_REQUIRED_FIELDS.get(fieldname, {})
	return {
		"name": row.get("name"),
		"fieldname": fieldname,
		"label": meta.get("label") or cstr(row.get("label")).strip() or fieldname,
		"fieldtype": meta.get("fieldtype") or "Data",
		"options": meta.get("options"),
		"applicable_deal_type": meta.get("applicable_deal_type"),
		"error_message": cstr(row.get("error_message")).strip(),
		"enabled": 1 if (row.get("enabled") is None or cint(row.get("enabled"))) else 0,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_stage_required_fields(stage=None, pipeline=None):
	"""Return allowlisted Deal fields and required_fields rules per Deal Stage."""
	_require_authenticated_user()
	if not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Deal Stages."), frappe.PermissionError)

	filters = {}
	if stage:
		filters["name"] = stage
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
				"required_fields": [
					_serialize_required_field(row) for row in (stage_doc.get("required_fields") or [])
				],
			}
		)

	return {
		"can_manage": _is_stage_rule_manager(),
		"allowed_fields": list(ALLOWED_STAGE_REQUIRED_FIELDS.values()),
		"stages": stages,
	}


@frappe.whitelist(methods=["POST"])
def save_stage_required_fields(stage, required_fields=None):
	"""Allow Sales Manager / System Manager to configure required_fields on a Deal Stage."""
	_require_authenticated_user()
	if not _is_stage_rule_manager():
		frappe.throw(
			_("Only Sales Manager or System Manager can configure stage required fields."),
			frappe.PermissionError,
		)

	stage = cstr(stage).strip()
	if not stage or not frappe.db.exists(STAGE_DOCTYPE, stage):
		frappe.throw(_("Deal Stage '{0}' does not exist.").format(stage), frappe.ValidationError)

	if required_fields is None:
		required_fields = []
	elif isinstance(required_fields, str):
		required_fields = frappe.parse_json(required_fields)

	if not isinstance(required_fields, list):
		frappe.throw(_("Required fields payload must be a list."), frappe.ValidationError)

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, stage)
	stage_doc.set("required_fields", [])
	for item in required_fields:
		if not isinstance(item, dict):
			frappe.throw(_("Each required field entry must be an object."), frappe.ValidationError)
		stage_doc.append(
			"required_fields",
			{
				"fieldname": cstr(item.get("fieldname")).strip(),
				"error_message": cstr(item.get("error_message")).strip() or None,
				"enabled": 1 if (item.get("enabled") is None or cint(item.get("enabled"))) else 0,
			},
		)

	# Narrowly scoped save: Sales Manager has read-only DocPerm on DoubleT Deal Stage.
	stage_doc.save(ignore_permissions=True)
	return get_stage_required_fields()


@frappe.whitelist(methods=["GET", "POST"])
def check_deal_stage_requirements(deal, target_stage, target_pipeline=None):
	"""Evaluate missing required fields before moving a Deal to target_stage."""
	_require_authenticated_user()
	deal = cstr(deal).strip()
	target_stage = cstr(target_stage).strip()
	target_pipeline = cstr(target_pipeline).strip()

	if not deal or not frappe.db.exists(DEAL_DOCTYPE, deal):
		frappe.throw(_("Deal does not exist."), frappe.DoesNotExistError)
	if not target_stage or not frappe.db.exists(STAGE_DOCTYPE, target_stage):
		frappe.throw(_("Deal Stage does not exist."), frappe.ValidationError)
	if not frappe.has_permission(STAGE_DOCTYPE, "read"):
		frappe.throw(_("You do not have permission to read Deal Stages."), frappe.PermissionError)

	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal)
	deal_doc.check_permission("read")
	stage_doc = frappe.get_doc(STAGE_DOCTYPE, target_stage)
	if stage_doc.get("pipeline") and deal_doc.get("pipeline"):
		if target_pipeline and stage_doc.pipeline != target_pipeline:
			frappe.throw(
				_("Stage '{0}' does not belong to the selected Pipeline.").format(stage_doc.stage_name or stage_doc.name),
				frappe.ValidationError,
			)
		if not target_pipeline and stage_doc.pipeline != deal_doc.pipeline:
			frappe.throw(
				_("Stage '{0}' does not belong to this Deal's Pipeline.").format(stage_doc.stage_name or stage_doc.name),
				frappe.ValidationError,
			)

	missing = get_missing_stage_required_fields(deal_doc, stage_doc)
	if (
		missing
		and cstr(stage_doc.stage_type).upper() == "LOST"
		and not cstr(deal_doc.get("lost_reason")).strip()
		and not any(item.get("fieldname") == "lost_reason" for item in missing)
	):
		lost_meta = ALLOWED_STAGE_REQUIRED_FIELDS["lost_reason"]
		missing.append(
			{
				"fieldname": "lost_reason",
				"label": lost_meta["label"],
				"fieldtype": lost_meta["fieldtype"],
				"options": lost_meta["options"],
				"error_message": _("Lost Reason is required when marking a Deal as Lost."),
				"can_edit": _can_user_edit_deal_field(deal_doc, "lost_reason"),
			}
		)
	return {
		"eligible": len(missing) == 0,
		"deal": deal_doc.name,
		"deal_title": deal_doc.deal_title,
		"deal_type": deal_doc.deal_type,
		"company": deal_doc.company,
		"current_stage": deal_doc.stage,
		"target_stage": stage_doc.name,
		"target_stage_name": stage_doc.stage_name or stage_doc.name,
		"stage_type": stage_doc.stage_type,
		"missing_fields": missing,
	}


def apply_stage_field_values(deal_doc, stage_doc, field_values=None, lost_reason=None):
	"""Validate and apply allowlisted scalar field values and LOST reason before Deal save."""
	if field_values is None:
		field_values = {}
	elif isinstance(field_values, str):
		field_values = frappe.parse_json(field_values)
	if not isinstance(field_values, dict):
		frappe.throw(_("Field values payload must be an object."), frappe.ValidationError)

	for fieldname, value in field_values.items():
		meta = ALLOWED_STAGE_REQUIRED_FIELDS.get(fieldname)
		if not meta or meta["fieldtype"] == "Table":
			frappe.throw(
				_("Field '{0}' cannot be updated through stage transition.").format(fieldname),
				frappe.ValidationError,
			)
		if not _can_user_edit_deal_field(deal_doc, fieldname):
			frappe.throw(
				_("You do not have permission to edit field '{0}'.").format(_(meta["label"])),
				frappe.PermissionError,
			)
		if fieldname == "probability":
			if value in (None, ""):
				deal_doc.probability_configured = 0
				deal_doc.probability = None
			else:
				deal_doc.probability_configured = 1
				deal_doc.probability = flt(value)
		else:
			deal_doc.set(fieldname, value)

	if cstr(stage_doc.stage_type).upper() == "LOST":
		reason = cstr(lost_reason if lost_reason is not None else deal_doc.lost_reason).strip()
		if not reason:
			frappe.throw(_("Lost Reason is required."), frappe.ValidationError)
		deal_doc.lost_reason = reason


@frappe.whitelist(methods=["POST"])
def update_deal_stage_with_fields(deal_name, stage, field_values=None, lost_reason=None):
	"""Update missing required scalar fields and transition Deal stage atomically."""
	_require_authenticated_user()
	deal_name = cstr(deal_name).strip()
	stage = cstr(stage).strip()

	if not deal_name or not frappe.db.exists(DEAL_DOCTYPE, deal_name):
		frappe.throw(_("Deal does not exist."), frappe.DoesNotExistError)
	if not stage or not frappe.db.exists(STAGE_DOCTYPE, stage):
		frappe.throw(_("Deal Stage does not exist."), frappe.ValidationError)

	stage_doc = frappe.get_doc(STAGE_DOCTYPE, stage)
	if not stage_doc.enabled:
		frappe.throw(_("Deal Stage is disabled."), frappe.ValidationError)

	deal_doc = frappe.get_doc(DEAL_DOCTYPE, deal_name)
	deal_doc.check_permission("write")

	apply_stage_field_values(deal_doc, stage_doc, field_values=field_values, lost_reason=lost_reason)

	deal_doc.stage = stage
	deal_doc.save()

	return {
		"stage": deal_doc.stage,
		"lost_reason": deal_doc.lost_reason,
		"won_on": deal_doc.won_on,
		"lost_on": deal_doc.lost_on,
		"amount": deal_doc.amount,
		"expected_close_date": deal_doc.expected_close_date,
	}
