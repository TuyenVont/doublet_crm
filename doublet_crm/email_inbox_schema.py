"""Install the B16 projection and seed the inbound Lead source."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from doublet_crm.email_inbound import COMM, FINGERPRINT, HEADERS, SOURCE, STATE, THREAD


def sync():
    fields = {
        COMM: [
            {"fieldname": STATE, "label": "DoubleT Email State", "fieldtype": "Data"},
            {"fieldname": THREAD, "label": "DoubleT Email Thread", "fieldtype": "Data", "search_index": 1},
            {"fieldname": HEADERS, "label": "DoubleT Email Headers", "fieldtype": "Long Text"},
            {"fieldname": FINGERPRINT, "label": "DoubleT Email Fingerprint", "fieldtype": "Data", "search_index": 1},
        ],
    }
    for field in fields[COMM]:
        field.update(hidden=1, read_only=1, no_copy=1, insert_after="message_id")
    create_custom_fields(fields, ignore_validate=True)
    if not frappe.db.exists("DoubleT Lead Source", SOURCE):
        frappe.get_doc({"doctype": "DoubleT Lead Source", "source_name": SOURCE}).insert(ignore_permissions=True)
