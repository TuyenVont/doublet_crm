import frappe
from frappe import _
from frappe.model.document import Document


class DoubleTWooCommerceLog(Document):
    def validate(self):
        if frappe.session.user != "Administrator" and not self.flags.allow_woocommerce_write:
            frappe.throw(_("WooCommerce delivery logs are managed only by verified webhook processing."), frappe.PermissionError)
