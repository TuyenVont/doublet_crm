from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document


def order_identity_name(connection, external_order_id):
    return sha256(f"{connection}\x1f{external_order_id}".encode()).hexdigest()


class DoubleTWooCommerceOrder(Document):
    def autoname(self):
        self.name = order_identity_name(self.connection, self.external_order_id)

    def validate(self):
        if frappe.session.user != "Administrator" and not self.flags.allow_woocommerce_write:
            frappe.throw(_("WooCommerce order mappings are managed only by verified webhook processing."), frappe.PermissionError)
        if self.name != order_identity_name(self.connection, self.external_order_id):
            frappe.throw(_("WooCommerce order identity cannot be changed."), frappe.ValidationError)
        previous = self.get_doc_before_save()
        if previous and any(
            self.get(field) != previous.get(field)
            for field in ("connection", "external_order_id", "contact", "order")
        ):
            frappe.throw(_("WooCommerce order mapping is immutable."), frappe.ValidationError)
