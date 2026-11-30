import frappe


def execute():
    """Mark pre-T01 customer links as confirmed and leave unresolved identities pending."""
    if not frappe.db.has_column("DoubleT Conversation", "identity_status"):
        return

    table = "`tabDoubleT Conversation`"
    frappe.db.sql(
        f"""update {table}
        set identity_status = case
            when coalesce(lead, '') != '' and coalesce(contact, '') != '' then 'Conflict'
            when coalesce(lead, '') != '' or coalesce(contact, '') != '' then 'Confirmed'
            else 'Pending'
        end"""
    )
