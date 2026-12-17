"""Inbound Communication integration for explicitly enabled Contact Center mailboxes."""

import re
from email.header import decode_header, make_header
from email.utils import getaddresses
from hashlib import sha256

import frappe
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.utils import strip_html, validate_email_address

SOURCE = "Email"
LEAD = "DoubleT Lead"
CONTACT = "DoubleT Contact"
DEAL = "DoubleT Deal"
QUOTATION = "DoubleT Quotation"
RECORD_TYPES = {LEAD, CONTACT, DEAL, QUOTATION}
COMM = "Communication"
STATE = "custom_doublet_email_state"
THREAD = "custom_doublet_email_thread"
HEADERS = "custom_doublet_email_headers"
FINGERPRINT = "custom_doublet_email_fingerprint"
LINKED = "Linked"
REVIEW = "Needs Review"
ACTIVE_STATES = [LINKED, REVIEW]
MESSAGE_ID = re.compile(r"<([^<>\s]+)>")
REPLY_PREFIX = re.compile(r"^\s*(?:re|aw|sv)\s*:\s*", re.I)
AUTOMATIC_SENDER = re.compile(r"^(?:mailer-daemon|postmaster|(?:no|do[-_]?not)[-_]?reply)(?:[+_.-]|$)", re.I)
AUTOMATIC_SUBJECT = re.compile(
    r"^\s*(?:automatic reply\b|auto[- ]reply\b|out of office\b|undeliverable\b|"
    r"delivery status notification\b|mail delivery (?:failed|failure|subsystem)\b|returned mail\b)", re.I,
)


def mailboxes():
    configured = frappe.conf.get("doublet_email_inbox_accounts")
    return configured if isinstance(configured, dict) else {}


def addresses(value):
    return {
        address.lower()
        for _, address in getaddresses([value or ""])
        if validate_email_address(address) == address and address
    }


def sender_address(value):
    parsed = addresses(value)
    return next(iter(parsed)) if len(parsed) == 1 else None


def message_ids(value):
    try:
        decoded = str(make_header(decode_header(value or "")))
    except (LookupError, UnicodeError, ValueError):
        decoded = value or ""
    return list(dict.fromkeys(MESSAGE_ID.findall(decoded)))[-50:]


def header_metadata(message):
    auto = (message.get("Auto-Submitted") or "").strip().lower()
    precedence = (message.get("Precedence") or "").strip().lower()
    spam = " ".join((message.get("X-Spam-Flag", ""), message.get("X-Spam-Status", "")))
    mime_report = message.get_param("report-type", header="content-type")
    return {
        "in_reply_to": message_ids(message.get("In-Reply-To")),
        "references": message_ids(message.get("References")),
        "automatic": bool(
            (auto and auto.split(";")[0].strip() != "no")
            or precedence in {"auto_reply", "auto-reply", "bulk", "junk", "list"}
            or message.get("X-Autoreply")
            or message.get("X-Autorespond")
            or (message.get("Return-Path") or "").strip() == "<>"
            or mime_report in {"delivery-status", "disposition-notification"}
            or re.search(r"\byes\b", spam, re.I)
        ),
    }


class InboxInboundMail:
    """Use Frappe's IMAP/POP parsing and persist only the headers needed by CRM."""

    def __init__(self, mail):
        self.mail = mail

    def __getattr__(self, key):
        return getattr(self.mail, key)

    def process(self):
        mail = self.mail
        account = mail.email_account.name
        raw = mail.raw_message
        fingerprint = sha256(raw if isinstance(raw, bytes) else raw.encode()).hexdigest()
        # The Frappe pull commits each mail. Keep the account row locked through
        # that commit so simultaneous pulls cannot both insert the same delivery.
        frappe.db.get_value("Email Account", account, "name", for_update=True)
        filters = {"email_account": account, "sent_or_received": "Received", "communication_medium": "Email"}
        raw_ids = message_ids(mail.mail.get("Message-ID"))
        if len(raw_ids) == 1:
            mail.message_id = raw_ids[0]
        filters["message_id" if mail.message_id else FINGERPRINT] = mail.message_id or fingerprint
        existing = frappe.db.get_value(COMM, filters, "name", for_update=True)
        if existing:
            # A consistent read may have taken its snapshot before the first
            # pull committed. Read the canonical row under the same lock.
            doc = frappe.get_doc(COMM, existing, for_update=True)
            update = {"uid": mail.uid} if mail.uid else {}
            if not doc.bcc and (bcc := mail.mail.get("BCC")):
                update["bcc"] = bcc
            if update:
                doc.db_set(update, update_modified=False, notify=False)
            if not doc.get(STATE) and doc.get(FINGERPRINT):
                enqueue_inbound(doc)
            return doc

        previous = frappe.flags.get("doublet_inbound_email")
        metadata = header_metadata(mail.mail)
        from_headers = mail.mail.get_all("From") or []
        origin = getaddresses(from_headers)
        if len(origin) != 1 or not mail.from_email or sender_address(origin[0][1]) != mail.from_email.lower():
            metadata["unverified_sender"] = True
        frappe.flags.doublet_inbound_email = (account, fingerprint, metadata)
        try:
            return mail.process()
        finally:
            frappe.flags.doublet_inbound_email = previous


class InboxEmailAccount(EmailAccount):
    def get_inbound_mails(self):
        mails = super().get_inbound_mails()
        return [InboxInboundMail(mail) for mail in mails] if self.name in mailboxes() else mails


def capture_headers(doc, method=None):
    metadata = frappe.flags.get("doublet_inbound_email")
    if not metadata or not _is_inbound(doc) or doc.email_account != metadata[0]:
        return

    doc.set(FINGERPRINT, metadata[1])
    doc.set(HEADERS, frappe.as_json(metadata[2]))
    # Core infers the reference from untrusted headers/subjects. Start detached
    # for CRM and reattach in the worker after checking the sender and mailbox.
    if doc.reference_doctype in RECORD_TYPES | {COMM}:
        doc.reference_doctype = doc.reference_name = doc.reference_owner = None
    doc.in_reply_to = None


def protect_projection(doc, method=None):
    if doc.flags.get("doublet_email_reply") or (
        doc.is_new() and frappe.flags.get("doublet_inbound_email") and doc.flags.in_receive
    ):
        return
    previous = doc.get_doc_before_save() if not doc.is_new() else None
    for field in (FINGERPRINT, HEADERS, STATE, THREAD):
        doc.set(field, previous.get(field) if previous else None)
    if previous and previous.get(THREAD):
        for field in ("email_account", "sender", "recipients", "message_id", "in_reply_to",
                      "reference_doctype", "reference_name", "sent_or_received", "communication_medium"):
            if doc.get(field) != previous.get(field):
                frappe.throw("The routing of a Contact Center Email is managed by the Inbox.")


def _is_inbound(doc):
    return doc.communication_medium == "Email" and doc.sent_or_received == "Received"


def enqueue_inbound(doc, method=None):
    if _is_inbound(doc) and doc.get(FINGERPRINT) and doc.email_account in mailboxes():
        _enqueue_projection(doc.name)


def _enqueue_projection(name):
    frappe.enqueue(
        "doublet_crm.email_inbound.process_inbound", queue="short", enqueue_after_commit=True,
        job_id=f"doublet-email-inbound-{name}", deduplicate=True, name=name,
    )


def retry_pending():
    accounts = list(mailboxes())
    if not accounts:
        return
    # Only recover CRM deliveries captured by our MIME hook, never historical imports.
    names = frappe.get_all(COMM, filters={
        "email_account": ["in", accounts], "communication_medium": "Email", "sent_or_received": "Received",
        FINGERPRINT: ["is", "set"], STATE: ["is", "not set"], "reference_doctype": ["is", "not set"],
    }, pluck="name")
    for name in names:
        _enqueue_projection(name)


def headers(doc):
    return frappe.parse_json(doc.get(HEADERS) or "{}")


def reply_address(doc):
    if not headers(doc).get("unverified_sender"):
        return sender_address(doc.sender)


def _excluded(doc, sender):
    return (
        doc.email_status == "Spam"
        or headers(doc).get("automatic")
        or (sender and AUTOMATIC_SENDER.search(sender.split("@", 1)[0]))
        or AUTOMATIC_SUBJECT.search(doc.subject or "")
        or frappe.db.exists("Email Rule", {"email_id": doc.sender, "is_spam": 1})
    )


def _matches(doctype, email, fields):
    from pypika import CustomFunction

    lower = CustomFunction("LOWER", ["value"])
    trim = CustomFunction("TRIM", ["value"])

    record = frappe.qb.DocType(doctype)
    return (
        frappe.qb.from_(record).select(*(record[field] for field in fields))
        .where(lower(trim(record.email)) == email).for_update().run(as_dict=True)
    )


def _open_deals(doctype, name):
    link = "contact" if doctype == CONTACT else "source_lead"
    deal = frappe.qb.DocType(DEAL)
    stage = frappe.qb.DocType("DoubleT Deal Stage")
    return (
        frappe.qb.from_(deal).join(stage).on(deal.stage == stage.name).select(deal.name)
        .where((deal[link] == name) & (stage.stage_type == "OPEN")).limit(2).run(as_dict=True)
    )


def _identity(sender):
    contacts = _matches(CONTACT, sender, ["name"])
    leads = _matches(LEAD, sender, ["name", "converted_contact", "status"])
    if len(contacts) > 1 or len(leads) > 1:
        return None, True
    contact = contacts[0].name if contacts else None
    lead = leads[0] if leads else None
    if lead and contact and lead.converted_contact != contact:
        return None, True
    if lead and lead.converted_contact and lead.converted_contact != contact:
        return None, True
    if lead and lead.status in {"JUNK", "UNQUALIFIED"} and not contact:
        return None, True

    target = (CONTACT, contact) if contact else (LEAD, lead.name) if lead else None
    if target:
        deals = _open_deals(*target)
        if len(deals) == 1:
            return (DEAL, deals[0].name), False
    return target, False


def _reference(doc):
    if doc.reference_doctype in RECORD_TYPES and doc.reference_name:
        return doc.reference_doctype, doc.reference_name
    return None


def _same_correspondent(candidate, doc, sender, mailbox_email):
    if candidate.communication_medium != "Email":
        return False
    if candidate.sent_or_received == "Received":
        return candidate.email_account == doc.email_account and reply_address(candidate) == sender
    return (
        candidate.sent_or_received == "Sent"
        and candidate.email_account in (None, "", doc.email_account)
        and sender_address(candidate.sender) == mailbox_email
        and sender in addresses(candidate.recipients) | addresses(candidate.cc)
    )


def _explicit_parent(doc, sender, mailbox_email):
    metadata = headers(doc)
    ids = list(dict.fromkeys(metadata.get("in_reply_to", []) + list(reversed(metadata.get("references", [])))))
    candidates = []
    if doc.in_reply_to and doc.in_reply_to != doc.name:
        candidates.append(doc.in_reply_to)
    if ids:
        rows = frappe.get_all(
            COMM, filters={"message_id": ["in", ids], "name": ["!=", doc.name]},
            fields=["name", "message_id"], order_by="creation desc",
        )
        candidates.extend(row.name for key in ids for row in rows if row.message_id == key)
    for name in dict.fromkeys(candidates):
        candidate = frappe.get_doc(COMM, name)
        if candidate.email_status != "Spam" and candidate.get(STATE) not in {"Ignored", "Duplicate"} and _same_correspondent(
            candidate, doc, sender, mailbox_email,
        ):
            return candidate
    return None


def subject_key(subject):
    previous = subject or ""
    while (current := REPLY_PREFIX.sub("", previous, count=1)) != previous:
        previous = current
    return " ".join(previous.casefold().split())


def _subject_parent(doc, sender, target):
    if not target or not REPLY_PREFIX.match(doc.subject or ""):
        return None
    subject = subject_key(doc.subject)
    if not subject:
        return None
    rows = frappe.get_all(
        COMM,
        filters={
            "email_account": doc.email_account, "sent_or_received": "Received",
            "reference_doctype": target[0], "reference_name": target[1], STATE: LINKED,
        },
        fields=["name", "subject", "sender", THREAD],
        order_by="communication_date desc, creation desc",
    )
    matches = {
        row.get(THREAD): row.name for row in reversed(rows)
        if subject_key(row.subject) == subject and sender_address(row.sender) == sender
    }
    return frappe.get_doc(COMM, next(iter(matches.values()))) if len(matches) == 1 else None


def _fallback_owner(mailbox):
    for user in (mailboxes().get(mailbox), frappe.conf.get("doublet_email_inbox_default_owner")):
        if user and frappe.db.get_value("User", user, "enabled") and (
            user == "Administrator" or set(frappe.get_roles(user)) & {"Sales User", "Sales Manager", "System Manager"}
        ):
            return user


def _create_lead(doc, sender):
    owner = _fallback_owner(doc.email_account)
    if not owner:
        return None
    label = strip_html(doc.sender_full_name or "").strip()
    if not label or "@" in label:
        label = sender.split("@", 1)[0]
    lead = frappe.get_doc({
        "doctype": LEAD, "first_name": label[:140], "email": sender,
        "source": SOURCE, "lead_owner": owner, "status": "NEW",
    })
    # A configured mailbox, not an API caller, initiates this insert.
    lead.flags.allow_crm_owner_assignment = True
    lead.insert(ignore_permissions=True)
    if lead.owner != owner:
        lead.db_set("owner", owner, update_modified=False, notify=False)
    return LEAD, lead.name


def _set_projection(doc, state, target=None, root=None, parent=None):
    values = {STATE: state, THREAD: root}
    if target:
        values.update(
            reference_doctype=target[0], reference_name=target[1],
            reference_owner=frappe.db.get_value(*target, "owner", for_update=True), status="Linked",
        )
    if parent:
        values["in_reply_to"] = parent
    frappe.db.set_value(COMM, doc.name, values)


def _attach_ancestors(parent, target, inbox_doc, sender, mailbox_email):
    chain = [parent]
    visited = {parent.name, inbox_doc.name}
    while chain[-1].in_reply_to and chain[-1].in_reply_to not in visited and len(chain) < 50:
        ancestor = frappe.get_doc(COMM, chain[-1].in_reply_to)
        if (
            _reference(ancestor) != target or ancestor.email_status == "Spam"
            or ancestor.get(STATE) not in (None, "", LINKED)
            or not _same_correspondent(ancestor, inbox_doc, sender, mailbox_email)
        ):
            break
        visited.add(ancestor.name)
        chain.append(ancestor)
        if ancestor.get(THREAD):
            break
    root = chain[-1].get(THREAD) or chain[-1].name
    for doc in chain:
        if not doc.get(THREAD):
            _set_projection(doc, LINKED, root=root)
    return root


def process_inbound(name):
    # Use a transactional lock so a second worker sees the first worker's Lead
    # and Communication changes only after commit, including across mailboxes.
    if not frappe.db.get_value("DoubleT Lead Source", SOURCE, "name", for_update=True):
        frappe.throw("Email Lead Source is missing. Run the DoubleT CRM migration.")
    _process(frappe.get_doc(COMM, name, for_update=True), set())


def _process(doc, seen):
    if len(seen) >= 50 or doc.name in seen or not _is_inbound(doc) or doc.email_account not in mailboxes() or doc.get(STATE):
        return
    if doc.reference_doctype and doc.reference_doctype not in RECORD_TYPES:
        return

    seen.add(doc.name)
    sender = sender_address(doc.sender)
    if _excluded(doc, sender):
        _set_projection(doc, "Ignored")
        return
    if not sender or headers(doc).get("unverified_sender"):
        _set_projection(doc, REVIEW, root=doc.name)
        return
    if doc.message_id:
        canonical = frappe.db.get_value(
            COMM,
            {"email_account": doc.email_account, "communication_medium": "Email",
             "sent_or_received": "Received", "message_id": doc.message_id},
            "name", order_by="creation asc, name asc", for_update=True,
        )
        if canonical != doc.name:
            _set_projection(doc, "Duplicate")
            return

    mailbox_email = sender_address(frappe.db.get_value("Email Account", doc.email_account, "email_id"))
    parent = _explicit_parent(doc, sender, mailbox_email)
    if parent and parent.name in seen:
        parent = None
    if parent and _is_inbound(parent) and not parent.get(STATE):
        _process(parent, seen)
        parent.reload()
        if parent.get(STATE) not in ACTIVE_STATES:
            parent = None
    if parent and parent.get(STATE) == REVIEW:
        _set_projection(doc, REVIEW, root=parent.get(THREAD), parent=parent.name)
        from doublet_crm.api.contact_center import maybe_send_email_auto_reply

        maybe_send_email_auto_reply(doc, parent.get(THREAD), None)
        return
    target, ambiguous = _identity(sender)
    if ambiguous and not (_reference(doc) or (parent and _reference(parent))):
        _set_projection(doc, REVIEW, root=doc.name)
        from doublet_crm.api.contact_center import maybe_send_email_auto_reply

        maybe_send_email_auto_reply(doc, doc.name, None)
        return

    target = _reference(doc) or (parent and _reference(parent)) or target or _create_lead(doc, sender)
    if not target:
        _set_projection(doc, REVIEW, root=doc.name)
        from doublet_crm.api.contact_center import maybe_send_email_auto_reply

        maybe_send_email_auto_reply(doc, doc.name, None)
        return
    if parent and _reference(parent) != target:
        parent = None
    if not parent and not headers(doc).get("in_reply_to") and not headers(doc).get("references"):
        parent = _subject_parent(doc, sender, target)

    root = doc.name
    if parent:
        root = parent.get(THREAD) or _attach_ancestors(parent, target, doc, sender, mailbox_email)
    _set_projection(doc, LINKED, target=target, root=root, parent=parent.name if parent else None)
    from doublet_crm.api.contact_center import maybe_send_email_auto_reply

    maybe_send_email_auto_reply(doc, root, target)
