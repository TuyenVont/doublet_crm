import frappe


LEAD_SOURCE = "WooCommerce"


def execute():
    """Seed the Contact source used by verified WooCommerce orders."""
    doctype = "DoubleT Lead Source"
    if not frappe.db.exists(doctype, LEAD_SOURCE):
        frappe.get_doc({"doctype": doctype, "source_name": LEAD_SOURCE}).insert()
