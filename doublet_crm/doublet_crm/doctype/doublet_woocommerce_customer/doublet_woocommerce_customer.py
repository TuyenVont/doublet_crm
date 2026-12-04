from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document


def customer_identity_name(connection, external_customer_id):
    return sha256(f"{connection}\x1f{external_customer_id}".encode()).hexdigest()


class DoubleTWooCommerceCustomer(Document):
    def autoname(self):
        self.name = customer_identity_name(self.connection, self.external_customer_id)

    def validate(self):
        if frappe.session.user != "Administrator" and not self.flags.allow_woocommerce_write:
            frappe.throw(_("WooCommerce customer mappings are managed only by verified webhook processing."), frappe.PermissionError)
        if self.name != customer_identity_name(self.connection, self.external_customer_id):
            frappe.throw(_("WooCommerce customer identity cannot be changed."), frappe.ValidationError)
        previous = self.get_doc_before_save()
        if previous and any(
            self.get(field) != previous.get(field)
            for field in ("connection", "external_customer_id", "contact")
        ):
            frappe.throw(_("WooCommerce customer mapping is immutable."), frappe.ValidationError)
