import frappe
from frappe import _
from frappe.model.document import Document


class DoubleTWooCommerceResolution(Document):
    def validate(self):
        if not self.flags.allow_woocommerce_write:
            frappe.throw(_("WooCommerce identity resolutions are managed only by the resolution API."), frappe.PermissionError)
        previous = self.get_doc_before_save()
        if previous:
            frappe.throw(_("WooCommerce identity resolutions are immutable."), frappe.ValidationError)
