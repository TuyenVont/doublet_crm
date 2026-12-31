import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, add_months, cint, cstr, flt, getdate, now_datetime, nowdate

from doublet_crm.api.stage_rules import validate_deal_stage_required_fields
from doublet_crm.currency import convert_amount, get_base_currency, round_money, validate_currency_code
from doublet_crm.deal_probability import set_probability_configuration
from doublet_crm.doublet_crm.doctype.doublet_contact.doublet_contact import contact_belongs_to_company
from doublet_crm.marketing_attribution import apply_and_validate_utm
from doublet_crm.pricing import readable_doc, resolve_product_price

CAMPAIGN = "DoubleT Campaign"
UTM_FIELDS = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term")
DEAL_CONTACT_ROLES = (
	"Decision Maker",
	"Operator",
	"Quotation Contact",
	"Technical Evaluator",
	"Billing / Finance",
	"Other",
)
RENEWAL_INTERVALS = ("Monthly", "Quarterly", "Semi-Annual", "Annual", "Custom Days")
RENEWAL_STATUSES = ("Inactive", "Active", "Paused", "Completed")


def add_renewal_interval(base_date, interval, custom_days=0):
	"""Compute the next renewal date from base_date according to the configured interval."""
	anchor = getdate(base_date)
	if interval == "Monthly":
		return add_months(anchor, 1)
	if interval == "Quarterly":
		return add_months(anchor, 3)
	if interval == "Semi-Annual":
		return add_months(anchor, 6)
	if interval == "Annual":
		return add_months(anchor, 12)
	if interval == "Custom Days":
		return add_days(anchor, cint(custom_days))
	frappe.throw(_("Select a valid Renewal Interval."), frappe.ValidationError)


def positive_quantity(value):
	from decimal import Decimal, InvalidOperation

	try:
		quantity = Decimal(str(value))
		if not quantity.is_finite() or quantity <= 0:
			raise InvalidOperation
		return quantity
	except (InvalidOperation, TypeError, ValueError):
		frappe.throw(_("Quantity must be a positive finite number."), frappe.ValidationError)


def variant_attributes_label(product):
	return ", ".join(
		f"{cstr(row.attribute_name).strip()}: {cstr(row.attribute_value).strip()}"
		for row in (product.variant_attributes or [])
		if cstr(row.attribute_name).strip() and cstr(row.attribute_value).strip()
	)


class DoubleTDeal(Document):
	def before_insert(self):
		# Conversion supplies the inherited business owner explicitly.
		if not self.deal_owner:
			self.deal_owner = frappe.session.user

	def _set_defaults(self):
		# Frappe otherwise fills a missing Select with its first option before validate.
		deal_type = self.get("deal_type")
		super()._set_defaults()
		self.deal_type = deal_type

	def validate(self):
		if flt(self.amount) < 0:
			frappe.throw(_("Amount cannot be negative."))
		previous = self.get_doc_before_save()
		base_currency = get_base_currency()
		self.currency = validate_currency_code(self.get("currency") or base_currency)
		self.amount = float(round_money(self.amount or 0, self.currency))
		previous_stage_type_for_rate = (
			frappe.db.get_value("DoubleT Deal Stage", previous.stage, "stage_type")
			if previous and previous.stage
			else None
		)
		if previous and previous_stage_type_for_rate in {"WON", "LOST"} and previous.get("currency") == self.currency and flt(previous.get("exchange_rate")) > 0:
			self.exchange_rate = float(previous.get("exchange_rate"))
			base_amt, _rate = convert_amount(self.amount, self.currency, base_currency, rate=self.exchange_rate)
		else:
			custom_rate = None
			if self.currency == base_currency:
				custom_rate = 1
			elif previous and not self.has_value_changed("currency") and not self.has_value_changed("exchange_rate") and flt(self.get("exchange_rate")) > 0:
				custom_rate = self.get("exchange_rate")
			elif previous and self.has_value_changed("exchange_rate") and flt(self.get("exchange_rate")) > 0:
				custom_rate = self.get("exchange_rate")
			elif not previous and flt(self.get("exchange_rate")) > 0 and flt(self.get("exchange_rate")) != 1.0:
				custom_rate = self.get("exchange_rate")
			base_amt, eff_rate = convert_amount(self.amount, self.currency, base_currency, rate=custom_rate)
			self.exchange_rate = float(eff_rate)
		self.base_amount = float(base_amt)
		set_probability_configuration(self, _("Close Probability"))

		if self.deal_type not in {"PERSONAL", "COMPANY"}:
			frappe.throw(_("Deal Type must be PERSONAL or COMPANY."), frappe.ValidationError)
		if self.deal_type == "PERSONAL":
			if not self.contact:
				frappe.throw(_("Contact is required for a PERSONAL deal."), frappe.ValidationError)
			if self.company:
				frappe.throw(_("Company must be empty for a PERSONAL deal."), frappe.ValidationError)
		elif not self.company:
			frappe.throw(_("Company is required for a COMPANY deal."), frappe.ValidationError)

		self._validate_customer_context()
		self._validate_deal_contacts()
		self._validate_attribution()

		if not self.stage:
			frappe.throw(_("Deal Stage is required."), frappe.ValidationError)
		stage_info = frappe.db.get_value(
			"DoubleT Deal Stage",
			self.stage,
			["name", "pipeline", "stage_type", "enabled"],
			as_dict=True,
		)
		stage_type = stage_info.stage_type if stage_info else None
		if stage_type not in {"OPEN", "WON", "LOST"}:
			frappe.throw(_("Select a valid Deal Stage."), frappe.ValidationError)

		previous = self.get_doc_before_save()
		self._validate_pipeline_and_stage(stage_info, previous)
		self._set_stage_transition_evidence(previous)
		previous_stage_type = (
			frappe.db.get_value("DoubleT Deal Stage", previous.stage, "stage_type")
			if previous and previous.stage
			else None
		)

		if stage_type == "OPEN":
			self.won_on = None
			self.lost_on = None
			self.lost_reason = None
		elif stage_type == "WON":
			self.won_on = (
				previous.won_on if previous_stage_type == "WON" and previous.won_on else now_datetime()
			)
			self.lost_on = None
			self.lost_reason = None
		else:
			self.lost_reason = cstr(self.lost_reason).strip()
			if not self.lost_reason:
				frappe.throw(
					_("Lost Reason is required for a lost deal. Open the Deal and enter a reason first."),
					frappe.ValidationError,
				)
			self.lost_on = (
				previous.lost_on if previous_stage_type == "LOST" and previous.lost_on else now_datetime()
			)
			self.won_on = None

		self.validate_interested_products()
		validate_deal_stage_required_fields(self, previous=previous)
		self._validate_renewal_settings(previous, stage_type)

	def after_insert(self):
		self._run_stage_auto_tasks()

	def on_update(self):
		self._run_stage_auto_tasks()

	def _run_stage_auto_tasks(self):
		if not self.flags.get("b08_stage_entered"):
			return
		from_stage = self.flags.get("b08_from_stage")
		self.flags.b08_stage_entered = False
		self.flags.b08_from_stage = None
		from doublet_crm.api.stage_playbook import evaluate_stage_auto_tasks

		evaluate_stage_auto_tasks(self, from_stage=from_stage)

	def _validate_customer_context(self):
		"""Keep Deal customer links permission-scoped and internally consistent."""
		allow_conversion_context = self.flags.get("allow_conversion_customer_context")
		contact = None
		if self.contact:
			contact = frappe.get_doc("DoubleT Contact", self.contact)
			if not allow_conversion_context and not frappe.has_permission("DoubleT Contact", "read", doc=contact):
				frappe.throw(_("You do not have permission to use this Contact."), frappe.PermissionError)

		if self.company:
			company = frappe.get_doc("DoubleT Company", self.company)
			if not allow_conversion_context and not frappe.has_permission("DoubleT Company", "read", doc=company):
				frappe.throw(_("You do not have permission to use this Company."), frappe.PermissionError)

		if self.deal_type == "COMPANY" and contact and not contact_belongs_to_company(contact, self.company):
			frappe.throw(
				_("Contact must belong to the selected Company."),
				frappe.ValidationError,
			)

	def _validate_deal_contacts(self):
		"""Validate Deal Contact roles, Company alignment, uniqueness, and Contact read access."""
		allow_conversion_context = self.flags.get("allow_conversion_customer_context")
		seen_pairs = set()
		primary_count = 0

		for row in self.get("deal_contacts") or []:
			contact_name = cstr(row.get("contact")).strip()
			if not contact_name:
				frappe.throw(_("Contact is required for each Deal Contact row."), frappe.ValidationError)

			role = cstr(row.get("role")).strip()
			if role not in DEAL_CONTACT_ROLES:
				frappe.throw(_("Select a valid Contact Role."), frappe.ValidationError)

			contact_doc = frappe.get_doc("DoubleT Contact", contact_name)
			if not allow_conversion_context and not frappe.has_permission("DoubleT Contact", "read", doc=contact_doc):
				frappe.throw(_("You do not have permission to use this Contact."), frappe.PermissionError)

			if self.deal_type == "COMPANY" and not contact_belongs_to_company(contact_doc, self.company):
				frappe.throw(
					_("Contact must belong to the selected Company."),
					frappe.ValidationError,
				)

			pair = (contact_name, role)
			if pair in seen_pairs:
				frappe.throw(
					_("Contact {0} already has role {1} in this Deal.").format(contact_name, _(role)),
					frappe.ValidationError,
				)
			seen_pairs.add(pair)

			row.contact = contact_name
			row.role = role
			row.is_primary = 1 if cint(row.get("is_primary")) else 0
			row.notes = cstr(row.get("notes")).strip() or None
			if row.is_primary:
				primary_count += 1

		if primary_count > 1:
			frappe.throw(_("Only one Contact can be marked as Primary in a Deal."), frappe.ValidationError)

	def _validate_attribution(self):
		"""Normalize UTM fields, enforce UI requirements, and keep Campaign link permission-scoped."""
		previous = self.get_doc_before_save()
		apply_and_validate_utm(self, previous=previous)
		if self.get("campaign"):
			campaign_doc = frappe.get_doc(CAMPAIGN, self.campaign)
			allow_conversion_context = self.flags.get("allow_conversion_customer_context")
			if not allow_conversion_context and not frappe.has_permission(CAMPAIGN, "read", doc=campaign_doc):
				frappe.throw(_("You do not have permission to use this Campaign."), frappe.PermissionError)

	def validate_interested_products(self):
		seen_products = set()
		seen_skus = set()
		for row in self.get("interested_products") or []:
			quantity = positive_quantity(row.quantity)
			product = readable_doc("DoubleT Product", row.product)
			if product.name in seen_products or product.sku in seen_skus:
				frappe.throw(_("Product SKU {0} is already in this Deal.").format(product.sku))
			resolution = resolve_product_price(
				product,
				self.deal_type,
				contact=self.contact,
				company=self.company,
				target_currency=getattr(self, "currency", None),
			)
			seen_products.add(product.name)
			seen_skus.add(product.sku)
			row.product_name = product.product_name
			row.sku = product.sku
			row.variant_attributes = variant_attributes_label(product)
			row.quantity = quantity
			row.reference_price = resolution["price"]

	def _validate_pipeline_and_stage(self, stage_info, previous):
		"""Ensure Deal pipeline is valid and Stage belongs to the Deal's Pipeline."""
		if not frappe.db.table_exists("DoubleT Pipeline"):
			return

		from doublet_crm.patches.backfill_default_pipeline import ensure_default_pipeline

		stage_pipeline = cstr(stage_info.get("pipeline")).strip() if stage_info else ""
		deal_pipeline = cstr(self.get("pipeline")).strip()
		if not deal_pipeline:
			deal_pipeline = stage_pipeline or ensure_default_pipeline()
			self.pipeline = deal_pipeline

		pipeline_info = frappe.db.get_value(
			"DoubleT Pipeline",
			deal_pipeline,
			["name", "pipeline_name", "enabled"],
			as_dict=True,
		)
		if not pipeline_info:
			frappe.throw(_("Select a valid Pipeline."), frappe.ValidationError)

		pipeline_changed = bool(previous and cstr(previous.get("pipeline")).strip() != deal_pipeline)
		if (self.is_new() or pipeline_changed) and not cint(pipeline_info.enabled):
			frappe.throw(
				_("Pipeline '{0}' is disabled and cannot be assigned to new or moved Deals.").format(
					pipeline_info.pipeline_name or deal_pipeline
				),
				frappe.ValidationError,
			)

		if stage_pipeline and stage_pipeline != deal_pipeline:
			frappe.throw(
				_(
					"Stage '{0}' does not belong to Pipeline '{1}'. Use Change Pipeline to move this Deal to another pipeline."
				).format(self.stage, pipeline_info.pipeline_name or deal_pipeline),
				frappe.ValidationError,
			)

		stage_changed = bool(previous and previous.stage != self.stage)
		if (self.is_new() or stage_changed) and not cint(stage_info.get("enabled")):
			frappe.throw(
				_("Stage '{0}' is disabled and cannot be selected.").format(self.stage),
				frappe.ValidationError,
			)

	def _set_stage_transition_evidence(self, previous):
		"""Record a real initial Stage entry or Stage transition exactly once per save."""
		if self.is_new() or (previous and previous.stage != self.stage):
			self.stage_entered_on = now_datetime()
			self.stage_entered_by = frappe.session.user
			self.flags.b08_stage_entered = True
			self.flags.b08_from_stage = previous.stage if previous else None
		elif previous:
			# Read-only evidence cannot be reset by unrelated edits or client payloads.
			self.stage_entered_on = previous.stage_entered_on
			self.stage_entered_by = previous.stage_entered_by
			self.flags.b08_stage_entered = False
			self.flags.b08_from_stage = None

	def _validate_renewal_settings(self, previous, stage_type):
		"""Validate recurring/renewal configuration and protect system lineage/idempotency fields."""
		if not self.flags.get("ext30_renewal_workflow"):
			if previous:
				self.renewed_from_deal = previous.get("renewed_from_deal") or None
				self.renewal_root_deal = previous.get("renewal_root_deal") or None
				self.renewal_cycle_no = cint(previous.get("renewal_cycle_no"))
				self.renewal_key = cstr(previous.get("renewal_key")).strip() or None
			else:
				self.renewed_from_deal = None
				self.renewal_root_deal = None
				self.renewal_cycle_no = 0
				self.renewal_key = None
		else:
			self.renewal_cycle_no = cint(self.get("renewal_cycle_no"))
			self.renewal_key = cstr(self.get("renewal_key")).strip() or None

		if not cint(self.get("is_recurring")):
			self.is_recurring = 0
			self.renewal_status = "Inactive"
			return

		self.is_recurring = 1
		interval = cstr(self.get("renewal_interval")).strip()
		if interval not in RENEWAL_INTERVALS:
			frappe.throw(_("Renewal Interval is required when recurring is enabled."), frappe.ValidationError)
		self.renewal_interval = interval

		if interval == "Custom Days":
			custom_days = cint(self.get("renewal_interval_days"))
			if custom_days < 1 or custom_days > 3650:
				frappe.throw(
					_("Custom Interval (Days) must be between 1 and 3650."),
					frappe.ValidationError,
				)
			self.renewal_interval_days = custom_days
		else:
			self.renewal_interval_days = cint(self.get("renewal_interval_days")) or 0

		raw_lead_days = self.get("renewal_lead_days")
		lead_days = 14 if raw_lead_days in (None, "") else cint(raw_lead_days)
		if lead_days < 0 or lead_days > 365:
			frappe.throw(
				_("Lead Days Before Due must be between 0 and 365."),
				frappe.ValidationError,
			)
		self.renewal_lead_days = lead_days

		target_stage = cstr(self.get("renewal_target_stage")).strip() or None
		if target_stage:
			stage_info = frappe.db.get_value(
				"DoubleT Deal Stage",
				target_stage,
				["stage_type", "enabled", "pipeline"],
				as_dict=True,
			)
			if not stage_info or not cint(stage_info.enabled) or stage_info.stage_type != "OPEN":
				frappe.throw(
					_("Target Stage for Next Cycle must be an enabled OPEN stage."),
					frappe.ValidationError,
				)
			if (
				self.get("pipeline")
				and stage_info.get("pipeline")
				and cstr(stage_info.get("pipeline")).strip() != cstr(self.get("pipeline")).strip()
			):
				frappe.throw(
					_("Target Stage for Next Cycle must belong to the Deal's Pipeline."),
					frappe.ValidationError,
				)
		self.renewal_target_stage = target_stage

		if not self.flags.get("ext30_renewal_workflow"):
			if (
				previous
				and cint(previous.get("is_recurring"))
				and previous.get("renewal_status") in {"Paused", "Completed"}
			):
				self.renewal_status = previous.get("renewal_status")
			elif self.get("renewal_status") not in {"Active", "Paused", "Completed"}:
				self.renewal_status = "Active"
		else:
			if self.get("renewal_status") not in {"Active", "Paused", "Completed"}:
				self.renewal_status = "Active"

		if not self.get("next_renewal_date") and stage_type == "WON":
			anchor = (
				getdate(self.won_on)
				if self.get("won_on")
				else (getdate(self.expected_close_date) if self.get("expected_close_date") else getdate(nowdate()))
			)
			self.next_renewal_date = add_renewal_interval(anchor, interval, self.renewal_interval_days)
