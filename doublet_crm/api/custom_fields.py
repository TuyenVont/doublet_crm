"""Permission-scoped Custom Fields API reusing Frappe Core Custom Field (EXT-28)."""

import re

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt

ALLOWED_DOCTYPES = (
	"DoubleT Lead",
	"DoubleT Contact",
	"DoubleT Deal",
	"DoubleT Company",
	"DoubleT Campaign",
	"DoubleT Product",
	"DoubleT Product Category",
	"DoubleT Price List",
	"DoubleT Quotation",
	"DoubleT Quotation Template",
	"DoubleT Order",
	"DoubleT Task",
)
ALLOWED_FIELDTYPES = (
	"Data",
	"Small Text",
	"Int",
	"Float",
	"Currency",
	"Date",
	"Datetime",
	"Check",
	"Select",
)
ALLOWED_PERMLEVELS = (0, 1, 2)
ADMIN_ROLES = {"Administrator", "System Manager"}


def _require_authenticated_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)


def _is_schema_admin(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & ADMIN_ROLES)


def _require_schema_admin():
	_require_authenticated_user()
	if not _is_schema_admin():
		frappe.throw(_("Only System Manager can manage Custom Fields."), frappe.PermissionError)


def _validate_doctype(doctype):
	dt = cstr(doctype).strip()
	if dt not in ALLOWED_DOCTYPES:
		frappe.throw(_("Custom Fields are not supported for this DocType."), frappe.ValidationError)
	return dt


def _normalize_fieldname(raw_name, label):
	candidate = cstr(raw_name or label).strip().lower()
	candidate = re.sub(r"[^a-z0-9_]+", "_", candidate).strip("_")
	if not candidate:
		frappe.throw(_("Fieldname or Label is required."), frappe.ValidationError)
	if not candidate.startswith("custom_"):
		candidate = f"custom_{candidate}"
	if not re.match(r"^custom_[a-z0-9_]{1,60}$", candidate):
		frappe.throw(
			_("Fieldname must contain only lowercase letters, numbers, and underscores."),
			frappe.ValidationError,
		)
	return candidate


def _permlevel_access(meta, ptype):
	if frappe.session.user == "Administrator":
		return {0, 1, 2}
	return set(meta.get_permlevel_access(ptype))


def _serialize_custom_field(cf_doc, meta, read_levels, write_levels):
	permlevel = cint(cf_doc.permlevel)
	field_meta = meta.get_field(cf_doc.fieldname)
	read_only = bool(cint(cf_doc.read_only) or (field_meta and cint(field_meta.read_only)))
	return {
		"name": cf_doc.name,
		"dt": cf_doc.dt,
		"fieldname": cf_doc.fieldname,
		"label": cstr(cf_doc.label).strip() or cf_doc.fieldname,
		"fieldtype": cf_doc.fieldtype,
		"options": cstr(cf_doc.options).strip(),
		"default": cf_doc.default if cf_doc.default is not None else "",
		"reqd": cint(cf_doc.reqd),
		"read_only": 1 if read_only else 0,
		"in_list_view": cint(cf_doc.in_list_view),
		"permlevel": permlevel,
		"idx": cint(cf_doc.idx),
		"can_read": permlevel in read_levels,
		"can_write": (permlevel in write_levels) and not read_only,
	}


def _coerce_value(field_meta, value):
	ft = field_meta.fieldtype
	if ft == "Check":
		return 1 if cint(value) else 0
	if value in (None, ""):
		return None if ft in ("Int", "Float", "Currency", "Date", "Datetime") else ""
	if ft == "Int":
		return cint(value)
	if ft in ("Float", "Currency"):
		return flt(value)
	if ft == "Select":
		val = cstr(value).strip()
		allowed = [opt.strip() for opt in cstr(field_meta.options).splitlines() if opt.strip()]
		if val and allowed and val not in allowed:
			frappe.throw(
				_("Invalid option '{0}' for {1}.").format(val, _(field_meta.label or field_meta.fieldname)),
				frappe.ValidationError,
			)
		return val
	return cstr(value).strip()


@frappe.whitelist(methods=["GET", "POST"])
def get_custom_fields_schema(doctype, include_restricted=0):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	is_admin = _is_schema_admin()
	if not is_admin:
		frappe.has_permission(dt, "read", throw=True)

	meta = frappe.get_meta(dt)
	read_levels = _permlevel_access(meta, "read")
	write_levels = _permlevel_access(meta, "write")

	rows = [
		r for r in frappe.get_all(
			"Custom Field",
			filters={"dt": dt, "fieldname": ["like", "custom_%"]},
			fields=[
				"name", "dt", "fieldname", "label", "fieldtype", "options",
				"default", "reqd", "read_only", "in_list_view", "permlevel", "idx",
			],
			order_by="idx asc, creation asc",
			limit_page_length=200,
		)
		if cstr(r.fieldname).startswith("custom_")
	]

	show_all = bool(cint(include_restricted) and is_admin)
	fields = []
	for row in rows:
		permlevel = cint(row.permlevel)
		if not show_all and permlevel not in read_levels:
			continue
		fields.append(_serialize_custom_field(row, meta, read_levels, write_levels))

	return {
		"doctype": dt,
		"can_manage_schema": is_admin,
		"allowed_doctypes": list(ALLOWED_DOCTYPES),
		"allowed_fieldtypes": list(ALLOWED_FIELDTYPES),
		"allowed_permlevels": list(ALLOWED_PERMLEVELS),
		"fields": fields,
	}


@frappe.whitelist(methods=["POST"])
def save_custom_field(payload=None):
	_require_schema_admin()
	data = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	if not isinstance(data, dict):
		frappe.throw(_("Custom Field payload must be an object."), frappe.ValidationError)

	name = cstr(data.get("name")).strip()
	if name:
		cf = frappe.get_doc("Custom Field", name)
		dt = _validate_doctype(cf.dt)
		if not cstr(cf.fieldname).startswith("custom_"):
			frappe.throw(_("Only custom_* fields can be edited here."), frappe.PermissionError)
	else:
		dt = _validate_doctype(data.get("dt") or data.get("doctype"))
		label = cstr(data.get("label")).strip()
		if not label:
			frappe.throw(_("Field Label is required."), frappe.ValidationError)
		fieldname = _normalize_fieldname(data.get("fieldname"), label)

		meta = frappe.get_meta(dt)
		existing_core = next((f for f in meta.fields if f.fieldname == fieldname and not f.get("is_custom_field")), None)
		if existing_core:
			frappe.throw(_("Fieldname conflicts with a core field."), frappe.ValidationError)

		if frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fieldname}):
			frappe.throw(_("A Custom Field with this fieldname already exists."), frappe.DuplicateEntryError)

		cf = frappe.new_doc("Custom Field")
		cf.dt = dt
		cf.fieldname = fieldname

	fieldtype = cstr(data.get("fieldtype")).strip()
	if fieldtype not in ALLOWED_FIELDTYPES:
		frappe.throw(_("Unsupported fieldtype."), frappe.ValidationError)

	label = cstr(data.get("label")).strip()
	if not label:
		frappe.throw(_("Field Label is required."), frappe.ValidationError)

	permlevel = cint(data.get("permlevel"))
	if permlevel not in ALLOWED_PERMLEVELS:
		frappe.throw(_("Permission level must be 0, 1, or 2."), frappe.ValidationError)

	options = cstr(data.get("options")).strip()
	if fieldtype == "Select":
		opts = [opt.strip() for opt in options.splitlines() if opt.strip()]
		if not opts:
			frappe.throw(_("Select fieldtype requires at least one option."), frappe.ValidationError)
		options = "\n".join(opts)
	else:
		options = ""

	cf.label = label
	cf.fieldtype = fieldtype
	cf.options = options
	cf.default = cstr(data.get("default")).strip() or None
	cf.reqd = 1 if cint(data.get("reqd")) else 0
	cf.read_only = 1 if cint(data.get("read_only")) else 0
	cf.in_list_view = 1 if cint(data.get("in_list_view")) else 0
	cf.permlevel = permlevel

	cf.save()
	frappe.clear_cache(doctype=dt)

	meta = frappe.get_meta(dt)
	read_levels = _permlevel_access(meta, "read")
	write_levels = _permlevel_access(meta, "write")
	return {
		"field": _serialize_custom_field(cf, meta, read_levels, write_levels),
	}


@frappe.whitelist(methods=["POST"])
def delete_custom_field(name):
	_require_schema_admin()
	cf_name = cstr(name).strip()
	if not cf_name:
		frappe.throw(_("Custom Field name is required."), frappe.ValidationError)

	cf = frappe.get_doc("Custom Field", cf_name)
	dt = _validate_doctype(cf.dt)
	if not cstr(cf.fieldname).startswith("custom_"):
		frappe.throw(_("Only custom_* fields can be deleted here."), frappe.PermissionError)

	frappe.delete_doc("Custom Field", cf.name)
	frappe.clear_cache(doctype=dt)
	return {"deleted": cf_name, "doctype": dt}


@frappe.whitelist(methods=["GET", "POST"])
def get_record_custom_fields(doctype, docname):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	name = cstr(docname).strip()
	if not name:
		frappe.throw(_("Record name is required."), frappe.ValidationError)

	doc = frappe.get_doc(dt, name)
	doc.check_permission("read")

	meta = frappe.get_meta(dt)
	read_levels = _permlevel_access(meta, "read")
	write_levels = _permlevel_access(meta, "write")
	can_write_doc = bool(doc.has_permission("write"))

	rows = [
		r for r in frappe.get_all(
			"Custom Field",
			filters={"dt": dt, "fieldname": ["like", "custom_%"]},
			fields=[
				"name", "dt", "fieldname", "label", "fieldtype", "options",
				"default", "reqd", "read_only", "in_list_view", "permlevel", "idx",
			],
			order_by="idx asc, creation asc",
			limit_page_length=200,
		)
		if cstr(r.fieldname).startswith("custom_")
	]

	fields = []
	values = {}
	for row in rows:
		permlevel = cint(row.permlevel)
		if permlevel not in read_levels:
			continue
		serialized = _serialize_custom_field(row, meta, read_levels, write_levels)
		serialized["can_write"] = bool(can_write_doc and serialized["can_write"])
		fields.append(serialized)
		values[row.fieldname] = doc.get(row.fieldname)

	return {
		"doctype": dt,
		"docname": doc.name,
		"can_write": can_write_doc,
		"fields": fields,
		"values": values,
	}


@frappe.whitelist(methods=["POST"])
def save_record_custom_fields(doctype, docname, values=None):
	_require_authenticated_user()
	dt = _validate_doctype(doctype)
	name = cstr(docname).strip()
	if not name:
		frappe.throw(_("Record name is required."), frappe.ValidationError)

	payload = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	if not isinstance(payload, dict):
		frappe.throw(_("Custom field values must be an object."), frappe.ValidationError)

	doc = frappe.get_doc(dt, name)
	doc.check_permission("write")

	meta = frappe.get_meta(dt)
	write_levels = _permlevel_access(meta, "write")

	for fieldname, raw_val in payload.items():
		fname = cstr(fieldname).strip()
		if not fname.startswith("custom_"):
			frappe.throw(_("Only custom_* fields can be updated via this endpoint."), frappe.PermissionError)
		field_meta = meta.get_field(fname)
		if not field_meta or not field_meta.get("is_custom_field"):
			frappe.throw(_("Custom Field {0} does not exist on {1}.").format(fname, dt), frappe.ValidationError)
		if cint(field_meta.permlevel) not in write_levels or cint(field_meta.read_only):
			frappe.throw(
				_("You do not have permission to edit field {0}.").format(_(field_meta.label or fname)),
				frappe.PermissionError,
			)
		doc.set(fname, _coerce_value(field_meta, raw_val))

	doc.save()
	return get_record_custom_fields(dt, doc.name)
