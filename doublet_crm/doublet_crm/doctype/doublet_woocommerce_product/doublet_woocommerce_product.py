from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document


def product_identity_name(connection, external_product_id, external_variation_id=0):
    return sha256(f"{connection}\x1f{external_product_id}\x1f{external_variation_id or 0}".encode()).hexdigest()


class DoubleTWooCommerceProduct(Document):
    def autoname(self):
        self.external_variation_id = str(self.external_variation_id or 0)
        self.name = product_identity_name(self.connection, self.external_product_id, self.external_variation_id)

    def validate(self):
        if not self.flags.allow_woocommerce_write:
            frappe.throw(_("WooCommerce product mappings are managed only by catalog sync."), frappe.PermissionError)
        expected = product_identity_name(self.connection, self.external_product_id, self.external_variation_id)
        if self.name != expected:
            frappe.throw(_("WooCommerce product identity cannot be changed."), frappe.ValidationError)
        previous = self.get_doc_before_save()
        if previous and any(self.get(field) != previous.get(field) for field in ("connection", "external_product_id", "external_variation_id", "product")):
            frappe.throw(_("WooCommerce product mapping is immutable."), frappe.ValidationError)
