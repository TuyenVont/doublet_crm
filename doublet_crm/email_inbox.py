"""Permission-scoped Contact Center Email Inbox and reply API."""

import re
from html import escape
from uuid import UUID

import frappe
from frappe import _
from frappe.email.doctype.email_queue.email_queue import QueueBuilder
from frappe.utils import cint
from frappe.utils.html_utils import sanitize_html

from doublet_crm.doublet_crm.doctype.doublet_quotation.quotation_email import (
    _attachments,
    _display_status,
    _queue_for_communication,
    _send_email_queue,
)
from doublet_crm.email_inbound import (
    ACTIVE_STATES, COMM, HEADERS, LINKED, RECORD_TYPES, REVIEW, STATE, THREAD,
    _reference, headers, mailboxes, sender_address,
)
from doublet_crm.permissions import CRM_MANAGER_ROLES

PAGE_SIZE = 30
MESSAGE_SIZE = 50


def _principal():
    user = frappe.session.user
    roles = set(frappe.get_roles(user)) if user != "Guest" else set()
    manager = user == "Administrator" or bool(roles & CRM_MANAGER_ROLES)
    if not manager and "Sales User" not in roles:
        _deny()
    return user, manager


def _deny():
    frappe.throw(_("You do not have access to this Email Inbox or thread."), frappe.PermissionError)


def _queue_accounts(user, manager):
    if manager:
        return set(mailboxes())
    return set(frappe.get_all("User Email", filters={"parent": user, "parenttype": "User"},
                              pluck="email_account")) & set(mailboxes())


def _allowed(doc, principal, queue_accounts, permission="read"):
    if doc.communication_medium != "Email" or doc.get(STATE) not in ACTIVE_STATES:
        return False
    target = _reference(doc)
    if target:
        record = frappe.get_doc(*target) if frappe.db.exists(*target) else None
        return bool(record and record.has_permission("read", user=principal[0]) and (
            permission == "read" or record.has_permission(permission, user=principal[0])
        ))
    return doc.get(STATE) == REVIEW and doc.email_account in queue_accounts


def _summary(doc, last_activity, principal, queue_accounts):
    return {
        "name": doc.get(THREAD), "channel": "Email", "mailbox": doc.email_account,
        "subject": doc.subject, "sender": doc.sender, "sender_full_name": doc.sender_full_name,
        "communication_date": last_activity, "identity_status": doc.get(STATE),
        "reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
        "can_reply": _allowed(doc, principal, queue_accounts, "write"),
    }


def _root(thread, principal, queue_accounts, for_update=False):
    if not thread or not frappe.db.exists(COMM, thread):
        _deny()
    doc = frappe.get_doc(COMM, thread, for_update=for_update)
    if doc.get(THREAD) != thread or not _allowed(doc, principal, queue_accounts):
        _deny()
    return doc


def _incoming_filters():
    return {
        "communication_medium": "Email", "sent_or_received": "Received",
        "email_account": ["in", sorted(mailboxes())], STATE: ["in", ACTIVE_STATES], THREAD: ["is", "set"],
    }


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def list_threads(search: str = "", status: str = "", offset: int = 0,
                 reference_doctype: str = "", reference_name: str = ""):
    principal = _principal()
    queues = _queue_accounts(*principal)
    offset = max(0, cint(offset))
    filters = _incoming_filters()
    if reference_doctype or reference_name:
        if reference_doctype not in RECORD_TYPES or not reference_name:
            frappe.throw(_("Select a valid CRM record."))
        frappe.get_doc(reference_doctype, reference_name).check_permission("read")
        filters.update(reference_doctype=reference_doctype, reference_name=reference_name)
    if status in ACTIVE_STATES:
        filters[STATE] = status
    if not mailboxes():
        return {"items": [], "next_offset": None}

    search = (search or "").strip()[:140]
    or_filters = {}
    if search:
        search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        or_filters = {field: ["like", f"%{search}%"] for field in ("sender", "sender_full_name", "subject")}

    # The grouping query only finds candidates. Check record/queue rights on
    # both the representative inbound message and the root before projecting.
    groups = frappe.get_all(
        COMM, filters=filters, or_filters=or_filters,
        fields=[THREAD, "max(communication_date) as last_activity"],
        group_by=THREAD, order_by=f"last_activity desc, {THREAD} desc",
    )
    visible = []
    skip = offset
    for group in groups:
        thread = group.get(THREAD)
        root = frappe.get_doc(COMM, thread) if frappe.db.exists(COMM, thread) else None
        if not root or root.get(THREAD) != thread or not _allowed(root, principal, queues):
            continue
        latest = frappe.get_all(
            COMM, filters={**filters, THREAD: thread}, pluck="name", limit=1,
            order_by="communication_date desc, creation desc, name desc",
        )
        if not latest:
            continue
        doc = frappe.get_doc(COMM, latest[0])
        if _reference(root) != _reference(doc) or not _allowed(doc, principal, queues):
            continue
        if skip:
            skip -= 1
            continue
        visible.append(_summary(doc, group.last_activity, principal, queues))
        if len(visible) > PAGE_SIZE:
            break
    return {
        "items": visible[:PAGE_SIZE],
        "next_offset": offset + PAGE_SIZE if len(visible) > PAGE_SIZE else None,
    }


def _message(doc):
    queue = _queue_for_communication(doc.name) if doc.sent_or_received == "Sent" else None
    return {
        "name": doc.name, "sent_or_received": doc.sent_or_received,
        "sender": doc.sender, "sender_full_name": doc.sender_full_name,
        "recipients": doc.recipients, "subject": doc.subject,
        "communication_date": doc.communication_date or doc.creation,
        "content": sanitize_html(doc.content or escape(doc.text_content or "").replace("\n", "<br>"), always_sanitize=True),
        "reply_to": sender_address(doc.sender) if doc.sent_or_received == "Received" else None,
        "message_id": doc.message_id, "in_reply_to": doc.in_reply_to,
        "delivery_status": _display_status(doc, queue) if doc.sent_or_received == "Sent" else None,
        "attachments": _attachments(doc.name),
    }


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def get_thread(thread: str, offset: int = 0):
    principal = _principal()
    queues = _queue_accounts(*principal)
    root = _root(thread, principal, queues)
    inbound = frappe.get_all(
        COMM, filters={**_incoming_filters(), THREAD: thread}, pluck="name",
        order_by="communication_date desc, creation desc, name desc", limit=1,
    )
    if not inbound:
        _deny()
    latest = frappe.get_doc(COMM, inbound[0])
    if _reference(root) != _reference(latest) or not _allowed(latest, principal, queues):
        _deny()

    offset = max(0, cint(offset))
    skip = offset
    candidates = frappe.get_all(
        COMM, filters={THREAD: thread, STATE: ["in", ACTIVE_STATES], "communication_medium": "Email"},
        pluck="name", order_by="communication_date desc, creation desc, name desc",
    )
    visible = []
    for name in candidates:
        doc = frappe.get_doc(COMM, name)
        if _reference(doc) != _reference(root) or not _allowed(doc, principal, queues):
            continue
        if doc.email_account != latest.email_account and not (
            doc.sent_or_received == "Sent" and not doc.email_account
        ):
            continue
        if skip:
            skip -= 1
            continue
        visible.append(doc)
        if len(visible) > MESSAGE_SIZE:
            break

    can_reply = (
        _allowed(latest, principal, queues, "write") and sender_address(latest.sender)
        and frappe.db.get_value("Email Account", latest.email_account, "enable_outgoing")
    )
    return {
        **_summary(latest, latest.communication_date, principal, queues),
        "messages": [_message(doc) for doc in reversed(visible[:MESSAGE_SIZE])],
        "next_offset": offset + MESSAGE_SIZE if len(visible) > MESSAGE_SIZE else None,
        "can_reply": bool(can_reply),
    }


class ThreadQueueBuilder(QueueBuilder):
    def __init__(self, account, references, **kwargs):
        super().__init__(**kwargs)
        self.account = account
        self.references = references

    def get_outgoing_email_account(self):
        return self.account

    def prepare_email_content(self):
        mail = super().prepare_email_content()
        if self.references:
            mail.set_header("References", " ".join(f"<{value}>" for value in self.references))
        return mail


@frappe.whitelist(allow_guest=True, methods=["POST"])
def reply(thread: str, communication: str, body: str, request_id: str):
    principal = _principal()
    queues = _queue_accounts(*principal)
    root = _root(thread, principal, queues, for_update=True)
    if not frappe.db.exists(COMM, communication):
        _deny()
    original = frappe.get_doc(COMM, communication)
    if (
        original.get(THREAD) != thread or original.sent_or_received != "Received"
        or original.email_account not in mailboxes() or _reference(root) != _reference(original)
        or not _allowed(original, principal, queues, "write")
    ):
        _deny()

    try:
        token = UUID(request_id).hex
    except (ValueError, TypeError, AttributeError):
        frappe.throw(_("Invalid reply request ID."))
    message_id = f"doublet-email-{token}@{frappe.local.site}"
    existing = frappe.db.get_value(
        COMM, {"message_id": message_id, THREAD: thread, "owner": principal[0]}, "name", for_update=True,
    )
    if existing:
        return {"communication": existing}

    recipient = sender_address(original.sender)
    body = (body or "").strip()
    if not recipient or not body or len(body) > 10000:
        frappe.throw(_("A valid sender and a message of up to 10,000 characters are required."))
    account = frappe.get_doc("Email Account", original.email_account)
    if not account.enable_outgoing or not sender_address(account.email_id):
        frappe.throw(_("Enable outgoing mail for this Inbox Email Account."), frappe.OutgoingEmailError)

    target = _reference(original)
    subject = re.sub(r"[\r\n]+", " ", original.subject or _("(No subject)")).strip()
    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"
    subject = subject[:140]
    metadata = headers(original)
    references = metadata.get("references") or metadata.get("in_reply_to") or []
    references = list(dict.fromkeys(references + ([original.message_id] if original.message_id else [])))[-50:]
    references = [value for value in references if re.fullmatch(r"[^<>\s]+", value)]
    content = escape(body).replace("\n", "<br>")
    doc = frappe.get_doc({
        "doctype": COMM, "communication_type": "Communication", "communication_medium": "Email",
        "sent_or_received": "Sent", "sender": account.email_id, "recipients": recipient,
        "subject": subject, "content": content, "email_account": account.name,
        "reference_doctype": target[0] if target else None, "reference_name": target[1] if target else None,
        "in_reply_to": original.name, "message_id": message_id, THREAD: thread,
        STATE: LINKED if target else REVIEW, HEADERS: frappe.as_json({"references": references}),
    })
    doc.flags.doublet_email_reply = True
    doc.flags.skip_add_signature = True
    doc.insert(ignore_permissions=True)
    queue = ThreadQueueBuilder(
        account, references, recipients=[recipient], sender=account.email_id, reply_to=account.email_id,
        subject=subject, message=content, communication=doc.name, message_id=message_id,
        in_reply_to=original.name if original.message_id else None, add_unsubscribe_link=0,
        reference_doctype=doc.reference_doctype, reference_name=doc.reference_name,
    ).process()
    if not queue:
        frappe.throw(_("The reply could not be queued."))
    frappe.enqueue(
        _send_email_queue, queue="short", enqueue_after_commit=True, email_queue=queue.name,
        job_id=f"doublet-inbox-reply-{queue.name}", deduplicate=True,
    )
    return {"communication": doc.name}
