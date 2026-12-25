import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr, now_datetime

from doublet_crm.api.lead_routing import apply_lead_assignment_rules, record_lead_assignment_outcome
from doublet_crm.doublet_crm.doctype.doublet_contact.doublet_contact import contact_belongs_to_company
from doublet_crm.currency import get_base_currency, validate_currency_code
from doublet_crm.marketing_attribution import apply_and_validate_utm


LEAD = "DoubleT Lead"
CONTACT = "DoubleT Contact"
COMPANY = "DoubleT Company"
DEAL = "DoubleT Deal"
DEAL_STAGE = "DoubleT Deal Stage"
CAMPAIGN = "DoubleT Campaign"
CONVERSION_FIELDS = ("converted_on", "converted_contact", "converted_company", "converted_deal")
UTM_FIELDS = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term")


def _require_create_permission(doctype):
	frappe.has_permission(doctype, "create", throw=True)


def _insert_conversion_destination(values, owner, allow_conversion_customer_context=False):
	"""Create one conversion destination with the Lead's authoritative owner."""
	doc = frappe.get_doc(values)
	doc.flags.allow_crm_owner_assignment = True
	doc.flags.allow_conversion_customer_context = allow_conversion_customer_context
	doc.insert()
	# Frappe always assigns technical owner to the session user on insert.
	# Conversion must not leave permanent creator access after handover.
	if owner and doc.owner != owner:
		frappe.db.set_value(doc.doctype, doc.name, "owner", owner, update_modified=False)
		doc.owner = owner
	return doc


def _matching_names(doctype, identity):
	"""Return exact identity matches without exposing restricted record identifiers."""
	matches = set()
	for fieldname, value in identity.items():
		value = cstr(value).strip()
		if value:
			# Locking reads use the latest committed state after the global
			# conversion lock, even under MariaDB's repeatable-read isolation.
			matches.update(frappe.db.sql(
				f"select `name` from `tab{doctype}` where `{fieldname}` = %s for update",
				(value,),
				pluck=True,
			))
	return matches


def _validate_new_contact_identity(lead):
	if _matching_names(CONTACT, {"email": lead.email, "phone": lead.phone}):
		frappe.throw(
			_(
				"A Contact already matches this Lead's email or phone. "
				"Select the existing Contact explicitly."
			),
			frappe.ValidationError,
		)


def _validate_new_company_identity(company_name):
	if _matching_names(COMPANY, {"company_name": company_name}):
		frappe.throw(
			_(
				"A Company with this name already exists. "
				"Select the existing Company explicitly."
			),
			frappe.ValidationError,
		)


def _validate_contact_company(contact, company):
	if company:
		if contact_belongs_to_company(contact, company.name):
			return
		contact.check_permission("write")
		existing_inactive = next(
			(
				row
				for row in (contact.get("companies") or [])
				if cstr(row.get("company")).strip() == company.name
			),
			None,
		)
		if existing_inactive:
			existing_inactive.is_active = 1
		else:
			has_primary = bool(contact.company) or any(
				cint(row.get("is_primary")) and cint(row.get("is_active", 1))
				for row in (contact.get("companies") or [])
			)
			contact.append(
				"companies",
				{
					"company": company.name,
					"is_primary": 0 if has_primary else 1,
					"is_active": 1,
				},
			)
		contact.flags.allow_conversion_customer_context = True
		contact.save()
	elif contact.company or any(cint(row.get("is_active", 1)) for row in (contact.get("companies") or [])):
		frappe.throw(
			_(
				"The selected Contact belongs to a Company. "
				"Select that Company for a company conversion or choose another Contact."
			),
			frappe.ValidationError,
		)


class DoubleTLead(Document):
	def before_insert(self):
		apply_lead_assignment_rules(self)

	def after_insert(self):
		record_lead_assignment_outcome(self)

	def validate(self):
		previous = self.get_doc_before_save()
		apply_and_validate_utm(self, previous=previous)
		if self.get("campaign"):
			campaign_doc = frappe.get_doc(CAMPAIGN, self.campaign)
			if not frappe.has_permission(CAMPAIGN, "read", doc=campaign_doc):
				frappe.throw(_("You do not have permission to use this Campaign."), frappe.PermissionError)
		if not self.flags.get("allow_conversion_fields"):
			changed = any(
				self.get(field)
				if not previous
				else self.get(field) != previous.get(field)
				for field in CONVERSION_FIELDS
			)
			if changed:
				frappe.throw(
					_("Converted customer links can only be changed by Convert Lead."),
					frappe.PermissionError,
				)
		# CONVERTED là trạng thái do hệ thống quản lý.
		# Chỉ convert_lead() được phép chuyển Lead sang trạng thái này.
		if (
			self.status == "CONVERTED"
			and (
				not previous
				or previous.status != "CONVERTED"
			)
			and not self.flags.get(
				"allow_conversion_status"
			)
		):
			frappe.throw(
				_(
					"Use Convert Lead to mark a Lead as converted."
				),
				frappe.ValidationError,
			)
		# Lead đã converted không được đổi ngược
		# về trạng thái thông thường.
		if (
			previous
			and previous.status == "CONVERTED"
			and self.status != "CONVERTED"
		):
			frappe.throw(
				_(
					"A converted Lead cannot be moved back to another status."
				),
				frappe.ValidationError,
			)


@frappe.whitelist()
def check_duplicate_lead(email=None, phone=None):
	email = cstr(email).strip()
	phone = cstr(phone).strip()

	matches = {}

	def add_matches(doctype, fieldname, value, fields):
		if not value:
			return

		rows = frappe.get_list(
			doctype,
			filters={
				fieldname: value,
			},
			fields=fields,
			limit_page_length=10,
		)

		for row in rows:
			key = f"{doctype}:{row.name}"

			if key not in matches:
				full_name = " ".join(
					filter(
						None,
						[
							row.get("first_name"),
							row.get("last_name"),
						],
					)
				)

				matches[key] = {
					"doctype": doctype,
					"name": row.name,
					"full_name": full_name,
					"email": row.get("email"),
					"phone": row.get("phone"),
					"status": row.get("status"),
					"company": (
						row.get("company_name")
						or row.get("company")
					),
					"matched_by": [],
				}

			if fieldname not in matches[key]["matched_by"]:
				matches[key]["matched_by"].append(fieldname)

	lead_fields = [
		"name",
		"first_name",
		"last_name",
		"email",
		"phone",
		"company_name",
		"status",
	]

	contact_fields = [
		"name",
		"first_name",
		"last_name",
		"email",
		"phone",
		"company",
	]

	add_matches(
		LEAD,
		"email",
		email,
		lead_fields,
	)

	add_matches(
		LEAD,
		"phone",
		phone,
		lead_fields,
	)

	add_matches(
		CONTACT,
		"email",
		email,
		contact_fields,
	)

	add_matches(
		CONTACT,
		"phone",
		phone,
		contact_fields,
	)

	return {
		"has_duplicates": bool(matches),
		"matches": list(matches.values()),
	}


@frappe.whitelist(methods=["GET"])
def resolve_company_default(company_name=None):
	"""Resolve a globally unique exact Company without leaking restricted matches."""
	company_name = cstr(company_name).strip()
	if not company_name:
		return {"status": "missing", "company": None}

	matches = frappe.db.get_all(
		COMPANY,
		filters={"company_name": company_name},
		pluck="name",
		limit_page_length=2,
	)
	if not matches:
		return {"status": "missing", "company": None}
	if len(matches) != 1 or not frappe.has_permission(COMPANY, "read", doc=matches[0]):
		return {"status": "unresolved", "company": None}
	return {"status": "unique", "company": matches[0]}


@frappe.whitelist(methods=["GET"])
def get_converted_source_leads(contact_name):
	"""Return every readable Lead actually converted into one readable Contact."""
	contact_name = cstr(contact_name).strip()
	contact = frappe.get_doc(CONTACT, contact_name)
	contact.check_permission("read")
	return frappe.get_list(
		LEAD,
		filters={"converted_contact": contact.name},
		fields=["name", "first_name", "last_name", "status", "source", "modified"],
		order_by="modified desc, name desc",
		page_length=0,
	)


@frappe.whitelist(methods=["POST"])
def convert_lead(
	lead_name,
	existing_contact=None,
	existing_company=None,
	create_company=0,
	company_name=None,
	create_deal=0,
	deal_title=None,
	pipeline=None,
	stage=None,
	amount=0,
):
	"""Convert DoubleT Lead using existing/new Contact and Company."""

	existing_contact = cstr(existing_contact).strip()
	existing_company = cstr(existing_company).strip()

	create_company = cint(create_company)
	create_deal = cint(create_deal)

	company_name = cstr(company_name).strip()
	deal_title = cstr(deal_title).strip()
	pipeline = cstr(pipeline).strip()
	stage = cstr(stage).strip()

	# --------------------------------
	# LOCK LEAD
	# --------------------------------

	frappe.db.get_value(
		LEAD,
		lead_name,
		"name",
		for_update=True,
	)
	# Different Leads can carry the same identity. Serialize the identity
	# validation/create section on a stable metadata row until transaction end.
	frappe.db.sql("select `name` from `tabDocType` where `name` = %s for update", (LEAD,))

	lead = frappe.get_doc(
		LEAD,
		lead_name,
	)

	lead.check_permission("write")

	# --------------------------------
	# TC-03: PREVENT RECONVERSION
	# --------------------------------

	if (
		lead.status == "CONVERTED"
		or lead.converted_contact
	):
		frappe.throw(
			_("This lead has already been converted."),
			frappe.ValidationError,
		)

	# --------------------------------
	# VALIDATION
	# --------------------------------

	if existing_company and create_company:
		frappe.throw(
			_(
				"Choose either an existing company or create a new company."
			),
			frappe.ValidationError,
		)

	if create_company and not company_name:
		frappe.throw(
			_(
				"Company Name is required when creating a company."
			),
			frappe.ValidationError,
		)

	if create_deal and not deal_title:
		frappe.throw(
			_("Deal Title is required."),
			frappe.ValidationError,
		)

	if create_deal and not stage:
		frappe.throw(
			_("Deal Stage is required."),
			frappe.ValidationError,
		)

	# --------------------------------
	# TRANSACTION
	# --------------------------------

	save_point = (
		f"doublet_lead_conversion_"
		f"{frappe.generate_hash(length=12)}"
	)

	frappe.db.savepoint(save_point)

	try:
		contact = None
		company = None
		deal = None

		contact_created = False
		company_created = False
		conversion_owner = (
			lead.lead_owner
			if lead.lead_owner and lead.lead_owner != "Guest"
			else (lead.owner if lead.owner and lead.owner != "Guest" else frappe.session.user)
		)

		# --------------------------------
		# COMPANY
		# --------------------------------

		if existing_company:
			company = frappe.get_doc(
				COMPANY,
				existing_company,
			)

			company.check_permission("read")

		elif create_company:
			_require_create_permission(COMPANY)
			_validate_new_company_identity(company_name)
			company = _insert_conversion_destination({
				"doctype": COMPANY,
				"company_name": company_name,
				"company_owner": conversion_owner,
			}, conversion_owner)

			company_created = True

		# --------------------------------
		# CONTACT
		# --------------------------------

		if existing_contact:
			contact = frappe.get_doc(
				CONTACT,
				existing_contact,
			)

			contact.check_permission("read")

		else:
			_require_create_permission(CONTACT)
			_validate_new_contact_identity(lead)
			contact = _insert_conversion_destination({
				"doctype": CONTACT,
				"first_name": lead.first_name,
				"last_name": lead.last_name,
				"email": lead.email,
				"phone": lead.phone,
				"source": lead.source,
				"contact_owner": conversion_owner,
				"notes": lead.notes,
				"company": (
					company.name
					if company
					else None
				),
			}, conversion_owner, allow_conversion_customer_context=True)

			contact_created = True

		if existing_contact:
			_validate_contact_company(contact, company)

		# --------------------------------
		# DEAL
		# --------------------------------

		if create_deal:
			_require_create_permission(DEAL)
			stage_doc = frappe.get_doc(DEAL_STAGE, stage)
			stage_doc.check_permission("read")
			resolved_pipeline = pipeline or cstr(stage_doc.get("pipeline")).strip() or None
			deal = _insert_conversion_destination({
				"doctype": DEAL,

				"deal_title": deal_title,

				"deal_type": (
					"COMPANY"
					if company
					else "PERSONAL"
				),

				"pipeline": resolved_pipeline,
				"stage": stage,

				"amount": (
					0
					if amount is None
					or amount == ""
					else amount
				),
				"currency": validate_currency_code(get_base_currency()),
				"deal_owner": conversion_owner,
				"source": lead.source,
				"campaign": lead.get("campaign"),
				"utm_source": lead.get("utm_source"),
				"utm_medium": lead.get("utm_medium"),
				"utm_campaign": lead.get("utm_campaign"),
				"utm_content": lead.get("utm_content"),
				"utm_term": lead.get("utm_term"),

				"source_lead": lead.name,

				"contact": contact.name,

				"company": (
					company.name
					if company
					else None
				),
			}, conversion_owner, allow_conversion_customer_context=True)

		# --------------------------------
		# UPDATE LEAD
		# --------------------------------

		lead.status = "CONVERTED"
		lead.flags.allow_conversion_status = True

		lead.converted_on = (
			now_datetime()
		)

		lead.converted_contact = (
			contact.name
		)

		lead.converted_company = (
			company.name
			if company
			else None
		)

		lead.converted_deal = (
			deal.name
			if deal
			else None
		)
		lead.flags.allow_conversion_fields = True

		lead.save()

		# --------------------------------
		# TIMELINE COMMENT
		# --------------------------------

		linked = [
			_("Contact {0}").format(
				contact.name
			)
		]

		if company:
			linked.append(
				_("Company {0}").format(
					company.name
				)
			)

		if deal:
			linked.append(
				_("Deal {0}").format(
					deal.name
				)
			)

		lead.add_comment(
			"Info",
			_(
				"Lead converted: {0}"
			).format(
				", ".join(linked)
			),
		)

	except Exception:
		frappe.db.rollback(
			save_point=save_point
		)
		raise

	else:
		frappe.db.release_savepoint(
			save_point
		)

	# --------------------------------
	# RESPONSE
	# --------------------------------

	return {
		"contact": contact.name,

		"contact_created":
			contact_created,

		"company": (
			company.name
			if company
			else None
		),

		"company_created":
			company_created,

		"deal": (
			deal.name
			if deal
			else None
		),
	}
