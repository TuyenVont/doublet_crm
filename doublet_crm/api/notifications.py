"""Permission-scoped in-app Notification Log API for DoubleT CRM."""

import frappe
from frappe import _
from frappe.utils import cint, strip_html
from frappe.utils.html_utils import sanitize_html

DOCTYPE = "Notification Log"
DEFAULT_LIMIT = 30
MAX_LIMIT = 50

RECORD_ROUTE_PREFIX = {
    "DoubleT Lead": "/doublet-crm/leads/",
    "DoubleT Deal": "/doublet-crm/deals/",
    "DoubleT Contact": "/doublet-crm/contacts/",
    "DoubleT Company": "/doublet-crm/companies/",
    "DoubleT Quotation": "/doublet-crm/quotations/",
    "DoubleT Order": "/doublet-crm/orders/",
    "DoubleT Appointment": "/doublet-crm/appointments/",
}


def _require_user():
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw(_("Authentication required."), frappe.PermissionError)
    return user


def _safe_link(raw_link):
    link = str(raw_link or "").strip()
    if link.startswith("/doublet-crm"):
        return link
    return ""


def _resolve_navigation(row):
    doc_type = row.get("document_type") or ""
    doc_name = row.get("document_name") or ""
    link = _safe_link(row.get("link"))
    channel = None
    conversation = None
    thread = None

    if doc_type == "DoubleT Conversation" and doc_name:
        channel = "zalo"
        conversation = doc_name
        link = f"/doublet-crm/contact-center/inbox?conversation={doc_name}"
    elif doc_type == "Communication" and doc_name:
        channel = "email"
        thread_id = frappe.db.get_value("Communication", doc_name, "custom_doublet_email_thread") or doc_name
        thread = thread_id
        link = f"/doublet-crm/contact-center/inbox?channel=email&thread={thread_id}"
    elif doc_type == "DoubleT Task":
        link = link or "/doublet-crm/tasks"
    elif doc_type in RECORD_ROUTE_PREFIX and doc_name:
        link = f"{RECORD_ROUTE_PREFIX[doc_type]}{doc_name}"

    return {
        "channel": channel,
        "conversation": conversation,
        "thread": thread,
        "link": link or None,
    }


def _serialize_notification(row):
    subject_html = sanitize_html(str(row.get("subject") or ""), always_sanitize=True)
    subject_text = strip_html(subject_html).strip()
    content_html = sanitize_html(str(row.get("email_content") or ""), always_sanitize=True)
    content_text = strip_html(content_html).strip()
    nav = _resolve_navigation(row)
    return {
        "name": row.get("name"),
        "subject": subject_text,
        "subject_html": subject_html,
        "email_content": content_text,
        "email_content_html": content_html,
        "document_type": row.get("document_type") or None,
        "document_name": row.get("document_name") or None,
        "type": row.get("type") or "Alert",
        "from_user": row.get("from_user") or None,
        "read": cint(row.get("read")),
        "creation": str(row.get("creation")) if row.get("creation") else None,
        **nav,
    }


@frappe.whitelist()
def get_notifications(limit=DEFAULT_LIMIT):
    user = _require_user()
    page_len = min(MAX_LIMIT, max(1, cint(limit) or DEFAULT_LIMIT))
    rows = frappe.get_all(
        DOCTYPE,
        filters={"for_user": user},
        fields=[
            "name",
            "subject",
            "email_content",
            "document_type",
            "document_name",
            "read",
            "type",
            "from_user",
            "link",
            "creation",
        ],
        order_by="creation desc, name desc",
        limit_page_length=page_len,
    )
    unread_count = cint(frappe.db.count(DOCTYPE, {"for_user": user, "read": 0}))
    return {
        "items": [_serialize_notification(row) for row in rows],
        "unread_count": unread_count,
    }


@frappe.whitelist(methods=["POST"])
def mark_notification_read(name=None):
    user = _require_user()
    notif_name = str(name or "").strip()
    if not notif_name:
        frappe.throw(_("Notification name is required."), frappe.ValidationError)

    row = frappe.db.get_value(DOCTYPE, notif_name, ["name", "for_user", "read"], as_dict=True)
    if not row or row.for_user != user:
        frappe.throw(_("You do not have permission to access this notification."), frappe.PermissionError)

    if not cint(row.read):
        frappe.db.set_value(DOCTYPE, notif_name, "read", 1, update_modified=False)

    unread_count = cint(frappe.db.count(DOCTYPE, {"for_user": user, "read": 0}))
    return {"name": notif_name, "read": 1, "unread_count": unread_count}


@frappe.whitelist(methods=["POST"])
def mark_all_notifications_read():
    user = _require_user()
    frappe.db.sql(
        "UPDATE `tabNotification Log` SET `read` = 1 WHERE `for_user` = %s AND COALESCE(`read`, 0) = 0",
        (user,),
    )
    return {"unread_count": 0}
