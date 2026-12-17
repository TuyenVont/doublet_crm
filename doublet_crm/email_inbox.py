"""Permission-scoped Contact Center Email Inbox and reply API."""

import re
from hashlib import sha256
from html import escape
from uuid import UUID

import frappe
from frappe import _
from frappe.email.doctype.email_queue.email_queue import QueueBuilder
from frappe.utils import cint, now_datetime
from frappe.utils.html_utils import sanitize_html

from doublet_crm.doublet_crm.doctype.doublet_quotation.quotation_email import (
    _attachments,
    _display_status,
    _queue_for_communication,
    _send_email_queue,
)
from doublet_crm.email_inbound import (
    ACTIVE_STATES, COMM, CONTACT, HEADERS, LEAD, LINKED, RECORD_TYPES, REVIEW, STATE, THREAD,
    _reference, _set_projection, headers, mailboxes, reply_address, sender_address, SOURCE,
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


def _summary(doc, receipt, principal, queue_accounts, sla_metrics=None):
    return {
        "name": doc.get(THREAD), "channel": "Email", "mailbox": doc.email_account,
        "subject": doc.subject, "sender": doc.sender, "sender_full_name": doc.sender_full_name,
        "communication_date": doc.communication_date, "identity_status": doc.get(STATE),
        "reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
        "can_reply": bool(receipt.sent_or_received == "Received" and reply_address(receipt)
                          and _allowed(receipt, principal, queue_accounts, "write")
                          and frappe.db.get_value("Email Account", doc.email_account, "enable_outgoing")),
        **(sla_metrics or {}),
    }


def _root(thread, principal, queue_accounts, for_update=False):
    if not thread or not frappe.db.exists(COMM, thread):
        _deny()
    doc = frappe.get_doc(COMM, thread, for_update=for_update)
    if doc.get(THREAD) != thread or not _allowed(doc, principal, queue_accounts):
        _deny()
    return doc


def _thread_filters():
    return {
        "communication_medium": "Email", "sent_or_received": ["in", ["Received", "Sent"]],
        "email_account": ["in", sorted(mailboxes())], STATE: ["in", ACTIVE_STATES], THREAD: ["is", "set"],
    }


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def list_threads(search: str = "", status: str = "", offset: int = 0,
                 reference_doctype: str = "", reference_name: str = "", read_status: str = "",
                 sla_status: str = ""):
    from doublet_crm.api import contact_center

    principal = _principal()
    queues = _queue_accounts(*principal)
    offset = max(0, cint(offset))
    sla_filter = contact_center.validate_sla_filter(sla_status)
    filters = _thread_filters()
    if reference_doctype or reference_name:
        if reference_doctype not in RECORD_TYPES or not reference_name:
            frappe.throw(_("Select a valid CRM record."))
        frappe.get_doc(reference_doctype, reference_name).check_permission("read")
        filters.update(reference_doctype=reference_doctype, reference_name=reference_name)
    if status in ACTIVE_STATES:
        filters[STATE] = status
    if not mailboxes():
        return {"items": [], "next_offset": None, "sla_summary": {"on_track": 0, "warning": 0, "breached": 0, "at_risk": 0}}

    search = (search or "").strip()[:140]
    or_filters = {}
    if search:
        search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        or_filters = {field: ["like", f"%{search}%"] for field in ("sender", "sender_full_name", "subject", "recipients")}

    # The grouping query only finds candidates. Check record/queue rights on
    # both the representative inbound message and the root before projecting.
    groups = frappe.get_all(
        COMM, filters=filters, or_filters=or_filters,
        fields=[THREAD, "max(communication_date) as last_activity"],
        group_by=THREAD, order_by=f"last_activity desc, {THREAD} desc",
    )
    now = now_datetime()
    cc_settings = contact_center.get_runtime_settings()
    visible = []
    sla_rows = []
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
        receipt = _receipt_message(thread, doc)
        unread = _unread(receipt, principal[0])
        if (read_status == "Unread" and not unread) or (read_status == "Read" and unread):
            continue
        sla_metrics = contact_center.email_thread_sla_metrics(
            thread, doc.email_account, now=now, settings=cc_settings,
        )
        sla_rows.append(sla_metrics)
        if sla_filter and not contact_center.matches_sla_filter(sla_metrics, sla_filter):
            continue
        if skip:
            skip -= 1
            continue
        if len(visible) <= PAGE_SIZE:
            visible.append({**_summary(doc, receipt, principal, queues, sla_metrics), "unread": unread})
    return {
        "items": visible[:PAGE_SIZE],
        "next_offset": offset + PAGE_SIZE if len(visible) > PAGE_SIZE else None,
        "sla_summary": contact_center.summarize_sla_rows(sla_rows),
    }


def _receipt_message(thread, latest):
    if latest.sent_or_received == "Received":
        return latest
    name = frappe.db.get_value(
        COMM, {THREAD: thread, STATE: latest.get(STATE), "sent_or_received": "Received",
               "email_account": latest.email_account, "reference_doctype": latest.reference_doctype or ["is", "not set"],
               "reference_name": latest.reference_name or ["is", "not set"]}, "name",
        order_by="communication_date desc, creation desc, name desc",
    )
    return frappe.get_doc(COMM, name) if name and name != latest.name else latest


def _unread(doc, user):
    return user not in frappe.parse_json(doc.get("_seen") or "[]")


@frappe.whitelist(methods=["POST"])
def set_read(thread: str, communication: str, read: int):
    principal = _principal()
    queues = _queue_accounts(*principal)
    root = _root(thread, principal, queues)
    doc = frappe.get_doc(COMM, communication, for_update=True)
    if (doc.get(THREAD) != thread or _reference(doc) != _reference(root)
            or doc.email_account not in mailboxes() or not _allowed(doc, principal, queues)):
        _deny()
    seen = frappe.parse_json(doc.get("_seen") or "[]")
    user = principal[0]
    if cint(read) and user not in seen:
        seen.append(user)
    elif not cint(read) and user in seen:
        seen.remove(user)
    else:
        return
    frappe.db.set_value(COMM, doc.name, "_seen", frappe.as_json(seen), update_modified=False)


def _message(doc):
    is_internal_note = doc.communication_type == "Comment"
    queue = _queue_for_communication(doc.name) if doc.sent_or_received == "Sent" and not is_internal_note else None
    meta = headers(doc) if doc.sent_or_received == "Sent" and not is_internal_note else {}
    return {
        "name": doc.name, "sent_or_received": doc.sent_or_received,
        "sender": doc.sender, "sender_full_name": doc.sender_full_name,
        "recipients": doc.recipients, "subject": doc.subject,
        "communication_date": doc.communication_date or doc.creation,
        "content": sanitize_html(doc.content or escape(doc.text_content or "").replace("\n", "<br>"), always_sanitize=True),
        "reply_to": reply_address(doc) if doc.sent_or_received == "Received" and not is_internal_note else None,
        "message_id": doc.message_id, "in_reply_to": doc.in_reply_to,
        "delivery_status": _display_status(doc, queue) if doc.sent_or_received == "Sent" and not is_internal_note else None,
        "is_auto_reply": bool(isinstance(meta, dict) and meta.get("auto_reply")),
        "is_internal_note": is_internal_note,
        "attachments": _attachments(doc.name),
    }


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def get_thread(thread: str, offset: int = 0):
    principal = _principal()
    queues = _queue_accounts(*principal)
    root = _root(thread, principal, queues)
    scoped = frappe.get_all(
        COMM, filters={**_thread_filters(), THREAD: thread}, pluck="name",
        order_by="communication_date desc, creation desc, name desc", limit=1,
    )
    if not scoped:
        _deny()
    latest = frappe.get_doc(COMM, scoped[0])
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

    from doublet_crm.api import contact_center

    receipt = _receipt_message(thread, latest)
    sla_metrics = contact_center.email_thread_sla_metrics(thread, latest.email_account)
    return {
        **_summary(latest, receipt, principal, queues, sla_metrics),
        "messages": [_message(doc) for doc in reversed(visible[:MESSAGE_SIZE])],
        "next_offset": offset + MESSAGE_SIZE if len(visible) > MESSAGE_SIZE else None,
        "receipt_message": receipt.name, "unread": _unread(receipt, principal[0]),
        "can_link": root.get(STATE) == REVIEW and root.email_account in queues,
        "can_note": True,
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

    recipient = reply_address(original)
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
    return _queue_message(account, recipient, subject, body, message_id, target, thread, original, references)


def _request_message_id(request_id, user, scope, operation):
    try:
        token = UUID(request_id).hex
    except (ValueError, TypeError, AttributeError):
        frappe.throw(_("Invalid email request ID."))
    key = sha256(f"{user}/{scope}/{token}".encode()).hexdigest()
    return f"doublet-{operation}-{key}@{frappe.local.site}"


def _queue_message(account, recipient, subject, body, message_id, target, thread=None, original=None, references=None):
    references = references or []
    content = escape(body).replace("\n", "<br>")
    doc = frappe.get_doc({
        "doctype": COMM, "communication_type": "Communication", "communication_medium": "Email",
        "sent_or_received": "Sent", "sender": account.email_id, "recipients": recipient,
        "subject": subject, "content": content, "email_account": account.name,
        "reference_doctype": target[0] if target else None, "reference_name": target[1] if target else None,
        "in_reply_to": original.name if original else None, "message_id": message_id, THREAD: thread,
        STATE: LINKED if target else REVIEW, HEADERS: frappe.as_json({"references": references}),
    })
    doc.flags.doublet_email_reply = True
    doc.flags.skip_add_signature = True
    doc.insert(ignore_permissions=True)
    if not thread:
        doc.db_set(THREAD, doc.name, update_modified=False)
    queue = ThreadQueueBuilder(
        account, references, recipients=[recipient], sender=account.email_id, reply_to=account.email_id,
        subject=subject, message=content, communication=doc.name, message_id=message_id,
        in_reply_to=original.name if original and original.message_id else None, add_unsubscribe_link=0,
        reference_doctype=doc.reference_doctype, reference_name=doc.reference_name,
    ).process()
    if not queue:
        frappe.throw(_("The email could not be queued."))
    frappe.enqueue(
        _send_email_queue, queue="short", enqueue_after_commit=True, email_queue=queue.name,
        job_id=f"doublet-inbox-reply-{queue.name}", deduplicate=True,
    )
    return {"communication": doc.name}


@frappe.whitelist(methods=["GET", "POST"])
def mailbox_settings():
    principal = _principal()
    allowed = _queue_accounts(*principal)
    accounts = frappe.get_all(
        "Email Account", filters={"name": ["in", sorted(allowed)]},
        fields=["name", "email_id", "enable_incoming", "enable_outgoing", "awaiting_password", "no_failed", "append_to"],
        order_by="name",
    ) if allowed else []
    return {
        "accounts": accounts,
        "can_configure": bool(frappe.has_permission("Email Account", "write")),
    }


def _customer(doctype, name):
    if doctype not in {LEAD, CONTACT} or not name or not frappe.db.exists(doctype, name):
        _deny()
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    doc.check_permission("write")
    doc.apply_fieldlevel_read_permissions()
    return doc


@frappe.whitelist(methods=["GET", "POST"])
def customer_address(reference_doctype: str, reference_name: str):
    _principal()
    record = _customer(reference_doctype, reference_name)
    return sender_address(record.get("email"))


@frappe.whitelist(methods=["POST"])
def compose(mailbox: str, reference_doctype: str, reference_name: str, recipient: str,
            subject: str, body: str, request_id: str):
    user, manager = _principal()
    if mailbox not in _queue_accounts(user, manager):
        _deny()
    record = _customer(reference_doctype, reference_name)
    # Concurrent sends with the same request must see the first committed queue entry.
    account = frappe.get_doc("Email Account", mailbox, for_update=True)
    message_id = _request_message_id(request_id, user, mailbox, "compose")
    previous = frappe.db.get_value(COMM, {"message_id": message_id, "owner": user}, "name", for_update=True)
    if previous:
        sent = frappe.get_doc(COMM, previous, for_update=True)
        expected_content = escape((body or "").strip()).replace("\n", "<br>")
        if (_reference(sent) != (record.doctype, record.name) or sent.recipients != recipient
                or sent.subject != (subject or "").strip() or sent.content != expected_content):
            frappe.throw(_("This request already queued a different message. Start a new email."))
        return {"communication": previous}
    if not account.enable_outgoing or not sender_address(account.email_id):
        frappe.throw(_("Enable outgoing mail for this Inbox Email Account."), frappe.OutgoingEmailError)
    if not recipient or recipient != sender_address(record.get("email")):
        frappe.throw(_("Verify the current email address of the selected customer."))
    subject = (subject or "").strip()
    body = (body or "").strip()
    if not subject or len(subject) > 140 or "\r" in subject or "\n" in subject or not body or len(body) > 10000:
        frappe.throw(_("Enter a single-line subject (up to 140 characters) and a message (up to 10,000 characters)."))
    return _queue_message(account, recipient, subject, body, message_id, (record.doctype, record.name))


@frappe.whitelist(methods=["POST"])
def link_record(thread: str, reference_doctype: str, reference_name: str):
    principal = _principal()
    queues = _queue_accounts(*principal)
    # Serialize with inbound processing, then with replies and other review actions.
    frappe.db.get_value("DoubleT Lead Source", SOURCE, "name", for_update=True)
    root = _root(thread, principal, queues, for_update=True)
    if root.email_account not in queues:
        _deny()
    record = _customer(reference_doctype, reference_name)
    target = (record.doctype, record.name)
    if root.get(STATE) == LINKED and _reference(root) == target:
        return
    if root.get(STATE) != REVIEW or _reference(root):
        frappe.throw(_("This thread has already been linked. Refresh the Inbox."))
    sender = reply_address(root)
    if not sender or sender != sender_address(record.get("email")):
        frappe.throw(_("Select a Lead or Contact whose email matches the original sender."))
    names = frappe.get_all(
        COMM, filters={THREAD: thread, STATE: REVIEW, "email_account": root.email_account,
                       "communication_medium": "Email"}, pluck="name",
    )
    for name in names:
        doc = frappe.get_doc(COMM, name, for_update=True)
        if _reference(doc) or not _allowed(doc, principal, queues, "write"):
            _deny()
        _set_projection(doc, LINKED, target=target, root=thread)


@frappe.whitelist(methods=["POST"])
def check_connection(mailbox: str):
    _principal()
    if mailbox not in mailboxes():
        _deny()
    account = frappe.get_doc("Email Account", mailbox)
    account.check_permission("write")
    account.flags.validate_imap_pop_connection = True
    account.flags.validate_smtp_connection = True
    result = {"incoming": "Disabled", "outgoing": "Disabled"}
    if account.enable_incoming:
        try:
            server = account.get_incoming_server()
            if not account.use_imap:
                server.logout()
            result["incoming"] = "Connected"
        except Exception:
            frappe.clear_messages()
            result["incoming"] = "Connection failed"
    if account.enable_outgoing:
        try:
            smtp = account.get_smtp_server()
            smtp.session
            smtp.quit()
            result["outgoing"] = "Connected"
        except Exception:
            frappe.clear_messages()
            result["outgoing"] = "Connection failed"
    return result
