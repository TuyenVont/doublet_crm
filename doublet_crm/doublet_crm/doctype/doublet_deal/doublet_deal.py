import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr, flt, now_datetime

from doublet_crm.currency import convert_amount, get_base_currency, round_money, validate_currency_code
from doublet_crm.deal_probability import set_probability_configuration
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
		stage_type = frappe.db.get_value("DoubleT Deal Stage", self.stage, "stage_type")
		if stage_type not in {"OPEN", "WON", "LOST"}:
			frappe.throw(_("Select a valid Deal Stage."), frappe.ValidationError)

		previous = self.get_doc_before_save()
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

		if self.deal_type == "COMPANY" and contact and contact.company != self.company:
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

			if self.deal_type == "COMPANY" and contact_doc.company != self.company:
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
		"""Normalize UTM fields and keep Campaign link permission-scoped."""
		for fieldname in UTM_FIELDS:
			value = cstr(self.get(fieldname)).strip()
			self.set(fieldname, value or None)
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
