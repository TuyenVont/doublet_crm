"""Unified Needs Review queue, multi-criteria duplicate detection, and approval-gated merge."""

import json
import re
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import cint, cstr, now_datetime

from doublet_crm import email_inbox, email_inbound, woocommerce, zalo_workflow
from doublet_crm.permissions import CRM_MANAGER_ROLES

MERGE_REQUEST = "DoubleT Duplicate Merge Request"
MERGE_LOG = "DoubleT Duplicate Merge Log"
SUPPORTED_ENTITIES = ("DoubleT Contact", "DoubleT Company", "DoubleT Lead")
PAGE_SIZE = 30
MAX_SCAN_RECORDS = 500

ENTITY_OWNER_FIELDS = {
    "DoubleT Contact": "contact_owner",
    "DoubleT Company": "company_owner",
    "DoubleT Lead": "lead_owner",
}

ENTITY_LIST_FIELDS = {
    "DoubleT Contact": [
        "name", "first_name", "last_name", "email", "phone", "company",
        "job_title", "contact_owner", "owner", "merged_into", "modified",
    ],
    "DoubleT Company": [
        "name", "company_name", "tax_id", "email", "phone", "website",
        "industry", "company_owner", "owner", "merged_into", "modified",
    ],
    "DoubleT Lead": [
        "name", "first_name", "last_name", "email", "phone", "company_name",
        "status", "lead_owner", "owner", "converted_contact", "converted_company",
        "converted_deal", "merged_into", "modified",
    ],
}

MERGE_FIELD_ALLOWLIST = {
    "DoubleT Contact": [
        "first_name", "last_name", "phone", "email", "birthday", "address",
        "source", "company", "price_list", "job_title", "notes", "contact_owner",
    ],
    "DoubleT Company": [
        "company_name", "tax_id", "phone", "email", "website", "address",
        "industry", "size", "price_list", "company_owner",
    ],
    "DoubleT Lead": [
        "first_name", "last_name", "phone", "email", "company_name", "source",
        "campaign", "utm_source", "utm_medium", "utm_campaign", "utm_content",
        "utm_term", "notes", "lead_owner",
    ],
}


def _user():
    return frappe.session.user or "Guest"


def _roles(user=None):
    user = user or _user()
    if user == "Guest":
        return set()
    return set(frappe.get_roles(user))


def _is_system_manager(user=None):
    user = user or _user()
    return user == "Administrator" or "System Manager" in _roles(user)


def _is_manager(user=None):
    user = user or _user()
    return user == "Administrator" or bool(CRM_MANAGER_ROLES & _roles(user))


def _require_crm_user():
    user = _user()
    roles = _roles(user)
    if user == "Guest" or not (_is_manager(user) or "Sales User" in roles):
        frappe.throw(_("You do not have permission to access Data Hygiene."), frappe.PermissionError)
    return user


def _require_manager():
    user = _require_crm_user()
    if not _is_manager(user):
        frappe.throw(_("Only Sales Manager or System Manager can perform this action."), frappe.PermissionError)
    return user


def _validate_entity_type(entity_type):
    if entity_type not in SUPPORTED_ENTITIES:
        frappe.throw(_("Unsupported entity type for duplicate merge."), frappe.ValidationError)
    return entity_type


def _pair_key(entity_type, record_a, record_b):
    a, b = sorted([str(record_a), str(record_b)])
    return f"{entity_type}:{a}:{b}"


def _record_label(entity_type, doc_or_dict):
    if entity_type == "DoubleT Company":
        return (doc_or_dict.get("company_name") or doc_or_dict.get("name") or "").strip()
    full = " ".join(
        part for part in (
            (doc_or_dict.get("first_name") or "").strip(),
            (doc_or_dict.get("last_name") or "").strip(),
        ) if part
    )
    return full or (doc_or_dict.get("name") or "").strip()


def normalize_email(value):
    email = str(value or "").strip().lower()
    if not email or "@" not in email:
        return None
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return None
    return email


def normalize_phone(value):
    digits = re.sub(r"\D+", "", str(value or ""))
    if not digits:
        return None
    if digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    if len(digits) < 8:
        return None
    return digits


def normalize_tax_id(value):
    cleaned = re.sub(r"[\s\-]+", "", str(value or "").strip().upper())
    return cleaned if len(cleaned) >= 6 else None


def normalize_name(value):
    cleaned = re.sub(r"\s+", " ", str(value or "").strip().lower())
    return cleaned or None


# ---------------------------------------------------------------------------
# Record-level permission hooks for DoubleT Duplicate Merge Request
# ---------------------------------------------------------------------------

def merge_request_permission_query(user=None, doctype=None):
    user = user or _user()
    if _is_manager(user):
        return ""
    if "Sales User" in _roles(user):
        escaped = frappe.db.escape(user, percent=False)
        return f"`tabDoubleT Duplicate Merge Request`.`requested_by` = {escaped}"
    return "1=0"


def merge_request_has_permission(doc, user=None, ptype=None, debug=False):
    user = user or _user()
    if _is_manager(user):
        return None
    if "Sales User" not in _roles(user):
        return False
    if ptype == "create":
        return True
    if ptype in ("read", "select"):
        if doc.requested_by == user:
            return True
        return bool(
            doc.entity_type in SUPPORTED_ENTITIES
            and frappe.has_permission(doc.entity_type, "read", doc=doc.primary_record, user=user)
            and frappe.has_permission(doc.entity_type, "read", doc=doc.duplicate_record, user=user)
        )
    return False


def _can_read_pair(entity_type, record_a, record_b, user=None):
    user = user or _user()
    if _is_manager(user):
        return frappe.db.exists(entity_type, record_a) and frappe.db.exists(entity_type, record_b)
    return bool(
        frappe.db.exists(entity_type, record_a)
        and frappe.db.exists(entity_type, record_b)
        and frappe.has_permission(entity_type, "read", doc=record_a, user=user)
        and frappe.has_permission(entity_type, "read", doc=record_b, user=user)
    )


def _create_merge_log(req, action, note=None, before_snapshot=None, after_snapshot=None, reparent_counts=None):
    frappe.get_doc({
        "doctype": MERGE_LOG,
        "merge_request": req.name,
        "action": action,
        "entity_type": req.entity_type,
        "primary_record": req.primary_record,
        "duplicate_record": req.duplicate_record,
        "actor": _user(),
        "occurred_at": now_datetime(),
        "note": (note or "")[:500] or None,
        "before_snapshot_json": frappe.as_json(before_snapshot) if before_snapshot is not None else None,
        "after_snapshot_json": frappe.as_json(after_snapshot) if after_snapshot is not None else None,
        "reparent_counts_json": frappe.as_json(reparent_counts) if reparent_counts is not None else None,
    }).insert(ignore_permissions=True)


def _notify_users(users, subject, document_type=None, document_name=None):
    actor = _user()
    for recipient in sorted(set(users)):
        if not recipient or recipient in ("Administrator", "Guest", actor):
            continue
        try:
            frappe.get_doc({
                "doctype": "Notification Log",
                "for_user": recipient,
                "from_user": actor,
                "type": "Alert",
                "subject": subject[:140],
                "document_type": document_type,
                "document_name": document_name,
            }).insert(ignore_permissions=True)
        except Exception:
            frappe.clear_messages()


def _active_manager_users():
    role_users = set(frappe.get_all(
        "Has Role",
        filters={"role": ["in", list(CRM_MANAGER_ROLES)], "parenttype": "User"},
        pluck="parent",
    ))
    if not role_users:
        return []
    return frappe.get_all(
        "User",
        filters={"name": ["in", list(role_users)], "enabled": 1, "user_type": "System User"},
        pluck="name",
    )


# ---------------------------------------------------------------------------
# NEW-03: Unified Multi-Channel Needs Review Queue
# ---------------------------------------------------------------------------

def _zalo_needs_review_items(user):
    rows = frappe.get_list(
        "DoubleT Conversation",
        or_filters={
            "identity_status": ["in", ["Pending", "Conflict", ""]],
            "lead": ["is", "not set"],
            "contact": ["is", "not set"],
        },
        fields=[
            "name", "source", "oa_id", "external_user_id", "lead", "contact",
            "identity_status", "handling_status", "assigned_to", "modified", "creation",
        ],
        order_by="modified desc",
        limit_page_length=200,
    )
    items = []
    for row in rows:
        id_status = row.get("identity_status") or "Pending"
        if id_status not in ("Pending", "Conflict") and (row.get("lead") or row.get("contact")):
            continue
        reason = (
            _("Conversation has both Lead and Contact links; human confirmation required.")
            if id_status == "Conflict"
            else _("Unlinked Zalo OA conversation waiting for customer identity.")
        )
        items.append({
            "channel": "zalo",
            "item_id": row.name,
            "title": _("Zalo OA · {0}").format(row.external_user_id or row.name),
            "subtitle": " · ".join(part for part in (row.oa_id, row.assigned_to or _("Unassigned")) if part),
            "status_badge": id_status,
            "reason": reason,
            "occurred_at": str(row.modified or row.creation or ""),
            "can_resolve_inline": False,
            "deep_link": f"/contact-center/inbox?conversation={row.name}",
            "meta": {
                "conversation": row.name,
                "oa_id": row.oa_id,
                "external_user_id": row.external_user_id,
                "handling_status": row.handling_status,
                "assigned_to": row.assigned_to,
            },
        })
    return items


def _email_needs_review_items(user):
    mailboxes = email_inbound.mailboxes()
    if not mailboxes:
        return []
    principal = (user, _is_manager(user))
    queues = email_inbox._queue_accounts(*principal)
    groups = frappe.get_all(
        email_inbound.COMM,
        filters={
            "communication_medium": "Email",
            "sent_or_received": ["in", ["Received", "Sent"]],
            "email_account": ["in", sorted(mailboxes)],
            email_inbound.STATE: email_inbound.REVIEW,
            email_inbound.THREAD: ["is", "set"],
        },
        fields=[email_inbound.THREAD, "max(communication_date) as last_activity"],
        group_by=email_inbound.THREAD,
        order_by=f"last_activity desc, {email_inbound.THREAD} desc",
        limit_page_length=200,
    )
    items = []
    for group in groups:
        thread = group.get(email_inbound.THREAD)
        if not thread or not frappe.db.exists(email_inbound.COMM, thread):
            continue
        root = frappe.get_doc(email_inbound.COMM, thread)
        if root.get(email_inbound.THREAD) != thread or not email_inbox._allowed(root, principal, queues):
            continue
        items.append({
            "channel": "email",
            "item_id": thread,
            "title": root.subject or _("(No subject)"),
            "subtitle": " · ".join(part for part in (root.sender, root.email_account) if part),
            "status_badge": "Needs Review",
            "reason": _("Inbound email could not be uniquely matched to a Lead or Contact."),
            "occurred_at": str(group.get("last_activity") or root.communication_date or ""),
            "can_resolve_inline": False,
            "deep_link": f"/contact-center/inbox?channel=email&thread={thread}",
            "meta": {
                "thread": thread,
                "mailbox": root.email_account,
                "sender": root.sender,
            },
        })
    return items


def _woocommerce_needs_review_items():
    logs = frappe.get_all(
        woocommerce.LOG,
        filters={"status": "Needs Review", "error_code": "identity_review"},
        fields=[
            "name", "connection", "delivery_id", "topic", "external_order_id",
            "error_message", "last_attempt_at", "retry_expires_at", "retry_deadline",
        ],
        order_by="last_attempt_at desc",
        limit_page_length=200,
    )
    now = now_datetime()
    items = []
    for row in logs:
        if frappe.db.exists(woocommerce.RESOLUTION, {"log": row.name}):
            continue
        if not row.retry_expires_at or not row.retry_deadline:
            continue
        if now > min(frappe.utils.get_datetime(row.retry_expires_at), frappe.utils.get_datetime(row.retry_deadline)):
            continue
        doc = frappe.get_doc(woocommerce.LOG, row.name)
        if not doc.get_password("retry_payload", raise_exception=False):
            continue
        items.append({
            "channel": "woocommerce",
            "item_id": row.name,
            "title": _("WooCommerce Order #{0}").format(row.external_order_id or row.delivery_id),
            "subtitle": " · ".join(part for part in (row.connection, row.topic) if part),
            "status_badge": "Needs Review",
            "reason": row.error_message or _("Customer email matches multiple Contacts or needs review."),
            "occurred_at": str(row.last_attempt_at or ""),
            "can_resolve_inline": False,
            "deep_link": f"/settings/integrations/woocommerce?log={row.name}",
            "meta": {
                "log": row.name,
                "connection": row.connection,
                "external_order_id": row.external_order_id,
            },
        })
    return items


@frappe.whitelist(methods=["GET", "POST"])
def get_unified_needs_review(channel: str = "", search: str = "", offset: int = 0, limit: int = PAGE_SIZE):
    user = _require_crm_user()
    channel = (channel or "").strip().lower()
    if channel and channel not in ("zalo", "email", "woocommerce"):
        frappe.throw(_("Invalid channel filter."), frappe.ValidationError)

    woo_access = _is_system_manager(user)
    zalo_items = _zalo_needs_review_items(user)
    email_items = _email_needs_review_items(user)
    woo_items = _woocommerce_needs_review_items() if woo_access else []

    counts = {
        "zalo": len(zalo_items),
        "email": len(email_items),
        "woocommerce": len(woo_items) if woo_access else None,
        "total": len(zalo_items) + len(email_items) + len(woo_items),
    }
    channel_access = {
        "zalo": True,
        "email": True,
        "woocommerce": woo_access,
    }

    if channel == "zalo":
        combined = zalo_items
    elif channel == "email":
        combined = email_items
    elif channel == "woocommerce":
        combined = woo_items if woo_access else []
    else:
        combined = zalo_items + email_items + woo_items

    query = (search or "").strip().lower()
    if query:
        combined = [
            item for item in combined
            if query in (item.get("title") or "").lower()
            or query in (item.get("subtitle") or "").lower()
            or query in (item.get("reason") or "").lower()
            or query in (item.get("item_id") or "").lower()
        ]

    combined.sort(key=lambda item: item.get("occurred_at") or "", reverse=True)
    offset = max(0, cint(offset))
    limit = min(100, max(1, cint(limit) or PAGE_SIZE))
    page = combined[offset:offset + limit]
    next_offset = offset + limit if len(combined) > offset + limit else None

    return {
        "items": page,
        "counts": counts,
        "channel_access": channel_access,
        "next_offset": next_offset,
    }


# ---------------------------------------------------------------------------
# CRM-06: Multi-criteria Duplicate Detection & Keep Separate
# ---------------------------------------------------------------------------

def _pair_match_info(entity_type, rec_a, rec_b):
    reasons = []
    confidence = None

    email_a = normalize_email(rec_a.get("email"))
    email_b = normalize_email(rec_b.get("email"))
    if email_a and email_a == email_b:
        reasons.append("email")
        confidence = "Definite"

    phone_a = normalize_phone(rec_a.get("phone"))
    phone_b = normalize_phone(rec_b.get("phone"))
    if phone_a and phone_a == phone_b:
        reasons.append("phone")
        confidence = "Definite"

    if entity_type == "DoubleT Company":
        tax_a = normalize_tax_id(rec_a.get("tax_id"))
        tax_b = normalize_tax_id(rec_b.get("tax_id"))
        if tax_a and tax_a == tax_b:
            reasons.append("tax_id")
            confidence = "Definite"
        name_a = normalize_name(rec_a.get("company_name"))
        name_b = normalize_name(rec_b.get("company_name"))
        if name_a and name_a == name_b:
            reasons.append("company_name")
            confidence = confidence or "Probable"
    elif entity_type == "DoubleT Contact":
        name_a = normalize_name(_record_label(entity_type, rec_a))
        name_b = normalize_name(_record_label(entity_type, rec_b))
        comp_a = (rec_a.get("company") or "").strip()
        comp_b = (rec_b.get("company") or "").strip()
        if name_a and name_a == name_b and (comp_a == comp_b):
            reasons.append("name_company" if comp_a else "name")
            confidence = confidence or "Probable"
    elif entity_type == "DoubleT Lead":
        name_a = normalize_name(_record_label(entity_type, rec_a))
        name_b = normalize_name(_record_label(entity_type, rec_b))
        comp_a = normalize_name(rec_a.get("company_name"))
        comp_b = normalize_name(rec_b.get("company_name"))
        if name_a and name_a == name_b and comp_a and comp_a == comp_b:
            reasons.append("name_company")
            confidence = confidence or "Probable"

    return confidence, reasons


def _fetch_active_records(entity_type):
    rows = frappe.get_list(
        entity_type,
        filters=[["ifnull(merged_into, '')", "=", ""]],
        fields=ENTITY_LIST_FIELDS[entity_type],
        order_by="modified desc",
        limit_page_length=MAX_SCAN_RECORDS,
    )
    return rows


def _existing_pair_states(entity_type):
    rows = frappe.get_all(
        MERGE_REQUEST,
        filters={"entity_type": entity_type, "status": ["in", ["Pending", "Approved", "Dismissed", "Merged"]]},
        fields=["name", "pair_key", "status"],
    )
    dismissed = set()
    pending = {}
    for row in rows:
        if row.status in ("Dismissed", "Merged"):
            dismissed.add(row.pair_key)
        elif row.status in ("Pending", "Approved"):
            pending[row.pair_key] = row.name
    return dismissed, pending


def _serialize_record_summary(entity_type, row):
    return {
        "name": row.name,
        "label": _record_label(entity_type, row),
        "email": row.get("email") or "",
        "phone": row.get("phone") or "",
        "company": row.get("company") or row.get("company_name") or "",
        "tax_id": row.get("tax_id") or "",
        "status": row.get("status") or "",
        "owner_user": row.get(ENTITY_OWNER_FIELDS[entity_type]) or row.get("owner") or "",
        "modified": str(row.get("modified") or ""),
    }


@frappe.whitelist(methods=["GET", "POST"])
def scan_duplicates(entity_type: str = "DoubleT Contact", confidence: str = "", search: str = "", limit: int = 50):
    _require_crm_user()
    _validate_entity_type(entity_type)
    confidence_filter = (confidence or "").strip()
    if confidence_filter and confidence_filter not in ("Definite", "Probable"):
        frappe.throw(_("Invalid confidence filter."), frappe.ValidationError)

    records = _fetch_active_records(entity_type)
    dismissed, pending = _existing_pair_states(entity_type)

    # Bucket records by normalized keys to avoid O(N^2) when scanning up to 500 records
    buckets = defaultdict(list)
    for idx, rec in enumerate(records):
        for val, prefix in (
            (normalize_email(rec.get("email")), "e"),
            (normalize_phone(rec.get("phone")), "p"),
            (normalize_tax_id(rec.get("tax_id")), "t") if entity_type == "DoubleT Company" else (None, "t"),
            (normalize_name(rec.get("company_name")), "cn") if entity_type == "DoubleT Company" else (normalize_name(_record_label(entity_type, rec)), "n"),
        ):
            if val:
                buckets[f"{prefix}:{val}"].append(idx)

    seen_pairs = set()
    pairs = []
    query = (search or "").strip().lower()
    for indices in buckets.values():
        if len(indices) < 2:
            continue
        for i in range(len(indices)):
            for j in range(i + 1, len(indices)):
                rec_a = records[indices[i]]
                rec_b = records[indices[j]]
                pkey = _pair_key(entity_type, rec_a.name, rec_b.name)
                if pkey in seen_pairs or pkey in dismissed:
                    continue
                seen_pairs.add(pkey)
                conf, reasons = _pair_match_info(entity_type, rec_a, rec_b)
                if not conf:
                    continue
                if confidence_filter and conf != confidence_filter:
                    continue
                sum_a = _serialize_record_summary(entity_type, rec_a)
                sum_b = _serialize_record_summary(entity_type, rec_b)
                if query:
                    hay = " ".join([
                        sum_a["label"], sum_a["email"], sum_a["phone"], sum_a["company"], sum_a["tax_id"],
                        sum_b["label"], sum_b["email"], sum_b["phone"], sum_b["company"], sum_b["tax_id"],
                    ]).lower()
                    if query not in hay:
                        continue
                pairs.append({
                    "pair_key": pkey,
                    "entity_type": entity_type,
                    "match_confidence": conf,
                    "match_reasons": reasons,
                    "pending_request_name": pending.get(pkey),
                    "primary_candidate": sum_a,
                    "duplicate_candidate": sum_b,
                })

    pairs.sort(key=lambda item: (0 if item["match_confidence"] == "Definite" else 1, item["primary_candidate"]["modified"]), reverse=False)
    limit = min(100, max(1, cint(limit) or 50))
    return {"items": pairs[:limit], "total": len(pairs)}


@frappe.whitelist(methods=["GET", "POST"])
def get_record_duplicates(entity_type: str, name: str):
    _require_crm_user()
    _validate_entity_type(entity_type)
    target = frappe.get_doc(entity_type, name)
    target.check_permission("read")
    if target.get("merged_into"):
        return {"items": [], "merged_into": target.get("merged_into")}

    records = _fetch_active_records(entity_type)
    dismissed, pending = _existing_pair_states(entity_type)
    items = []
    for rec in records:
        if rec.name == target.name:
            continue
        pkey = _pair_key(entity_type, target.name, rec.name)
        if pkey in dismissed:
            continue
        conf, reasons = _pair_match_info(entity_type, target.as_dict(), rec)
        if not conf:
            continue
        items.append({
            "pair_key": pkey,
            "entity_type": entity_type,
            "match_confidence": conf,
            "match_reasons": reasons,
            "pending_request_name": pending.get(pkey),
            "record": _serialize_record_summary(entity_type, rec),
        })
    return {"items": items, "merged_into": None}


@frappe.whitelist(methods=["POST"])
def dismiss_duplicate_pair(entity_type: str, record_a: str, record_b: str, reason: str):
    user = _require_crm_user()
    _validate_entity_type(entity_type)
    if not record_a or not record_b or record_a == record_b:
        frappe.throw(_("Select two distinct records."), frappe.ValidationError)
    reason = str(reason or "").strip()
    if not reason or len(reason) > 500:
        frappe.throw(_("A reason of at most 500 characters is required."), frappe.ValidationError)
    if not _can_read_pair(entity_type, record_a, record_b, user):
        frappe.throw(_("You do not have permission to access both records."), frappe.PermissionError)

    pkey = _pair_key(entity_type, record_a, record_b)
    existing = frappe.db.get_value(MERGE_REQUEST, {"pair_key": pkey, "status": "Dismissed"}, "name")
    if existing:
        return {"name": existing, "status": "Dismissed"}

    doc_a = frappe.get_doc(entity_type, record_a)
    doc_b = frappe.get_doc(entity_type, record_b)
    conf, reasons = _pair_match_info(entity_type, doc_a.as_dict(), doc_b.as_dict())
    req = frappe.get_doc({
        "doctype": MERGE_REQUEST,
        "request_type": "Keep Separate",
        "entity_type": entity_type,
        "primary_record": doc_a.name,
        "duplicate_record": doc_b.name,
        "primary_label": _record_label(entity_type, doc_a),
        "duplicate_label": _record_label(entity_type, doc_b),
        "pair_key": pkey,
        "match_confidence": conf or "Manual",
        "match_reasons": ", ".join(reasons) if reasons else "manual",
        "status": "Dismissed",
        "reason": reason,
        "requested_by": user,
        "requested_at": now_datetime(),
        "reviewed_by": user,
        "reviewed_at": now_datetime(),
    })
    req.insert(ignore_permissions=True)
    _create_merge_log(req, "Kept Separate", note=reason)
    return {"name": req.name, "status": req.status}


# ---------------------------------------------------------------------------
# EXT-04: Merge Preview, Approval Workflow & Lossless Reparenting Engine
# ---------------------------------------------------------------------------

def _impact_counts(entity_type, duplicate_name):
    counts = {}
    if entity_type == "DoubleT Contact":
        queries = [
            ("deals", "DoubleT Deal", {"contact": duplicate_name}),
            ("deal_contacts", "DoubleT Deal Contact", {"contact": duplicate_name}),
            ("quotations", "DoubleT Quotation", {"contact": duplicate_name}),
            ("orders", "DoubleT Order", {"contact": duplicate_name}),
            ("leads", "DoubleT Lead", {"converted_contact": duplicate_name}),
            ("conversations", "DoubleT Conversation", {"contact": duplicate_name}),
            ("woo_orders", "DoubleT WooCommerce Order", {"contact": duplicate_name}),
        ]
    elif entity_type == "DoubleT Company":
        queries = [
            ("contacts", "DoubleT Contact", {"company": duplicate_name}),
            ("deals", "DoubleT Deal", {"company": duplicate_name}),
            ("quotations", "DoubleT Quotation", {"company": duplicate_name}),
            ("orders", "DoubleT Order", {"company": duplicate_name}),
            ("leads", "DoubleT Lead", {"converted_company": duplicate_name}),
        ]
    else:
        queries = [
            ("deals", "DoubleT Deal", {"source_lead": duplicate_name}),
            ("conversations", "DoubleT Conversation", {"lead": duplicate_name}),
            ("assignment_logs", "DoubleT Lead Assignment Log", {"lead": duplicate_name}),
            ("n8n_logs", "DoubleT n8n Log", {"lead_name": duplicate_name}),
        ]

    for key, dt, filters in queries:
        counts[key] = frappe.db.count(dt, filters)

    counts["tasks"] = frappe.db.count("DoubleT Task", {"reference_doctype": entity_type, "reference_docname": duplicate_name})
    counts["notes"] = frappe.db.count("DoubleT Note", {"reference_doctype": entity_type, "reference_name": duplicate_name})
    counts["appointments"] = frappe.db.count("DoubleT Appointment", {"reference_doctype": entity_type, "reference_docname": duplicate_name})
    counts["calls"] = frappe.db.count("DoubleT Call Log", {"reference_doctype": entity_type, "reference_name": duplicate_name})
    counts["communications"] = frappe.db.count("Communication", {"reference_doctype": entity_type, "reference_name": duplicate_name})
    counts["files"] = frappe.db.count("File", {"attached_to_doctype": entity_type, "attached_to_name": duplicate_name})
    return counts


def _validate_merge_pair(entity_type, primary_doc, dup_doc):
    warnings = []
    blocking_errors = []

    if primary_doc.name == dup_doc.name:
        blocking_errors.append(_("Primary and duplicate records must be different."))
    if primary_doc.get("merged_into"):
        blocking_errors.append(_("Primary record has already been merged into {0}.").format(primary_doc.get("merged_into")))
    if dup_doc.get("merged_into"):
        blocking_errors.append(_("Duplicate record has already been merged into {0}.").format(dup_doc.get("merged_into")))

    if entity_type == "DoubleT Contact":
        if primary_doc.company and dup_doc.company and primary_doc.company != dup_doc.company:
            warnings.append(_("The two Contacts belong to different Companies ({0} vs {1}).").format(primary_doc.company, dup_doc.company))
        primary_woo = {
            r.connection: str(r.external_customer_id)
            for r in frappe.get_all("DoubleT WooCommerce Customer", filters={"contact": primary_doc.name}, fields=["connection", "external_customer_id"])
        }
        dup_woo = frappe.get_all("DoubleT WooCommerce Customer", filters={"contact": dup_doc.name}, fields=["connection", "external_customer_id"])
        for row in dup_woo:
            if row.connection in primary_woo and primary_woo[row.connection] != str(row.external_customer_id):
                blocking_errors.append(_("Both Contacts are linked to different WooCommerce customer IDs on connection {0}.").format(row.connection))

    elif entity_type == "DoubleT Lead":
        p_conv = bool(primary_doc.get("status") == "CONVERTED" or primary_doc.get("converted_contact") or primary_doc.get("converted_company"))
        d_conv = bool(dup_doc.get("status") == "CONVERTED" or dup_doc.get("converted_contact") or dup_doc.get("converted_company"))
        if p_conv and d_conv:
            blocking_errors.append(_("Both Leads are already converted. Merge their converted Contact/Company records instead."))
        elif d_conv and not p_conv:
            blocking_errors.append(_("A converted Lead cannot be merged into an unconverted Lead. Swap Primary so the converted Lead is kept."))

    return warnings, blocking_errors


@frappe.whitelist(methods=["GET", "POST"])
def preview_merge(entity_type: str, primary_record: str, duplicate_record: str):
    user = _require_crm_user()
    _validate_entity_type(entity_type)
    if not _can_read_pair(entity_type, primary_record, duplicate_record, user):
        frappe.throw(_("You do not have permission to access both records."), frappe.PermissionError)

    primary_doc = frappe.get_doc(entity_type, primary_record)
    dup_doc = frappe.get_doc(entity_type, duplicate_record)
    meta = frappe.get_meta(entity_type)
    manager = _is_manager(user)
    owner_field = ENTITY_OWNER_FIELDS[entity_type]

    fields = []
    for fname in MERGE_FIELD_ALLOWLIST[entity_type]:
        if fname == owner_field and not manager:
            continue
        df = meta.get_field(fname)
        p_val = primary_doc.get(fname)
        d_val = dup_doc.get(fname)
        fields.append({
            "fieldname": fname,
            "label": _(df.label) if df else fname,
            "fieldtype": df.fieldtype if df else "Data",
            "primary_value": p_val,
            "duplicate_value": d_val,
            "default_choice": "primary" if (p_val not in (None, "")) else ("duplicate" if d_val not in (None, "") else "primary"),
        })

    warnings, blocking_errors = _validate_merge_pair(entity_type, primary_doc, dup_doc)
    return {
        "entity_type": entity_type,
        "primary": _serialize_record_summary(entity_type, primary_doc),
        "duplicate": _serialize_record_summary(entity_type, dup_doc),
        "fields": fields,
        "impact_counts": _impact_counts(entity_type, dup_doc.name),
        "warnings": warnings,
        "blocking_errors": blocking_errors,
        "can_auto_approve": manager,
    }


def _parse_overrides(raw_overrides):
    if not raw_overrides:
        return {}
    if isinstance(raw_overrides, str):
        try:
            parsed = json.loads(raw_overrides)
        except (TypeError, json.JSONDecodeError):
            frappe.throw(_("Invalid field overrides format."), frappe.ValidationError)
    elif isinstance(raw_overrides, dict):
        parsed = raw_overrides
    else:
        frappe.throw(_("Invalid field overrides format."), frappe.ValidationError)
    if not isinstance(parsed, dict):
        frappe.throw(_("Invalid field overrides format."), frappe.ValidationError)
    return parsed


@frappe.whitelist(methods=["POST"])
def create_merge_request(
    entity_type: str,
    primary_record: str,
    duplicate_record: str,
    reason: str,
    field_overrides=None,
    auto_approve_and_execute: int = 0,
):
    user = _require_crm_user()
    _validate_entity_type(entity_type)
    manager = _is_manager(user)
    if cint(auto_approve_and_execute) and not manager:
        frappe.throw(_("Only Sales Manager or System Manager can approve and execute a merge directly."), frappe.PermissionError)

    reason = str(reason or "").strip()
    if not reason or len(reason) > 500:
        frappe.throw(_("A merge reason of at most 500 characters is required."), frappe.ValidationError)

    if not _can_read_pair(entity_type, primary_record, duplicate_record, user):
        frappe.throw(_("You do not have permission to access both records."), frappe.PermissionError)

    primary_doc = frappe.get_doc(entity_type, primary_record)
    dup_doc = frappe.get_doc(entity_type, duplicate_record)
    warnings, blocking_errors = _validate_merge_pair(entity_type, primary_doc, dup_doc)
    if blocking_errors:
        frappe.throw(blocking_errors[0], frappe.ValidationError)

    overrides = _parse_overrides(field_overrides)
    allowed = set(MERGE_FIELD_ALLOWLIST[entity_type])
    owner_field = ENTITY_OWNER_FIELDS[entity_type]
    if not manager:
        allowed.discard(owner_field)
    cleaned_overrides = {}
    for key, choice in overrides.items():
        if key not in allowed:
            frappe.throw(_("Field {0} is not allowed in merge overrides.").format(key), frappe.ValidationError)
        if choice in ("primary", "duplicate"):
            cleaned_overrides[key] = choice

    pkey = _pair_key(entity_type, primary_record, duplicate_record)
    existing = frappe.db.get_value(MERGE_REQUEST, {"pair_key": pkey, "status": ["in", ["Pending", "Approved"]]}, "name")
    if existing:
        frappe.throw(_("An active merge request ({0}) already exists for this pair.").format(existing), frappe.ValidationError)

    conf, reasons = _pair_match_info(entity_type, primary_doc.as_dict(), dup_doc.as_dict())
    req = frappe.get_doc({
        "doctype": MERGE_REQUEST,
        "request_type": "Merge",
        "entity_type": entity_type,
        "primary_record": primary_doc.name,
        "duplicate_record": dup_doc.name,
        "primary_label": _record_label(entity_type, primary_doc),
        "duplicate_label": _record_label(entity_type, dup_doc),
        "pair_key": pkey,
        "match_confidence": conf or "Manual",
        "match_reasons": ", ".join(reasons) if reasons else "manual",
        "status": "Pending",
        "field_overrides_json": frappe.as_json(cleaned_overrides),
        "reason": reason,
        "requested_by": user,
        "requested_at": now_datetime(),
    })
    req.insert(ignore_permissions=True)
    _create_merge_log(req, "Requested", note=reason)

    if cint(auto_approve_and_execute):
        return approve_merge_request(req.name, review_note=reason, execute_now=1)

    _notify_users(
        _active_manager_users(),
        _("Merge approval requested: {0} → {1}").format(req.duplicate_label, req.primary_label),
        MERGE_REQUEST,
        req.name,
    )
    return {"name": req.name, "status": req.status}


@frappe.whitelist(methods=["GET", "POST"])
def list_merge_requests(status: str = "", entity_type: str = "", offset: int = 0, limit: int = PAGE_SIZE):
    _require_crm_user()
    filters = {}
    if status:
        filters["status"] = status
    if entity_type:
        _validate_entity_type(entity_type)
        filters["entity_type"] = entity_type
    offset = max(0, cint(offset))
    limit = min(100, max(1, cint(limit) or PAGE_SIZE))

    rows = frappe.get_list(
        MERGE_REQUEST,
        filters=filters,
        fields=[
            "name", "request_type", "entity_type", "primary_record", "duplicate_record",
            "primary_label", "duplicate_label", "match_confidence", "match_reasons",
            "status", "reason", "requested_by", "requested_at", "reviewed_by",
            "reviewed_at", "review_note", "executed_by", "executed_at", "error_message",
        ],
        order_by="modified desc",
        limit_start=offset,
        limit_page_length=limit + 1,
    )
    return {
        "items": rows[:limit],
        "next_offset": offset + limit if len(rows) > limit else None,
        "can_approve": _is_manager(),
    }


@frappe.whitelist(methods=["GET", "POST"])
def get_merge_request(name: str):
    _require_crm_user()
    req = frappe.get_doc(MERGE_REQUEST, name)
    req.check_permission("read")
    logs = frappe.get_all(
        MERGE_LOG,
        filters={"merge_request": req.name},
        fields=["name", "action", "actor", "occurred_at", "note", "reparent_counts_json"],
        order_by="occurred_at desc, creation desc",
    )
    return {
        "request": req.as_dict(),
        "logs": logs,
        "can_approve": _is_manager(),
    }


@frappe.whitelist(methods=["POST"])
def approve_merge_request(name: str, review_note: str = "", execute_now: int = 1):
    user = _require_manager()
    req = frappe.get_doc(MERGE_REQUEST, name, for_update=True)
    if req.status != "Pending":
        frappe.throw(_("Only Pending merge requests can be approved."), frappe.ValidationError)
    req.status = "Approved"
    req.reviewed_by = user
    req.reviewed_at = now_datetime()
    req.review_note = str(review_note or "").strip()[:500] or None
    req.save(ignore_permissions=True)
    _create_merge_log(req, "Approved", note=req.review_note)

    if cint(execute_now):
        return _execute_merge_locked(req)
    return {"name": req.name, "status": req.status}


@frappe.whitelist(methods=["POST"])
def reject_merge_request(name: str, review_note: str):
    user = _require_manager()
    note = str(review_note or "").strip()
    if not note or len(note) > 500:
        frappe.throw(_("A rejection reason of at most 500 characters is required."), frappe.ValidationError)
    req = frappe.get_doc(MERGE_REQUEST, name, for_update=True)
    if req.status != "Pending":
        frappe.throw(_("Only Pending merge requests can be rejected."), frappe.ValidationError)
    req.status = "Rejected"
    req.reviewed_by = user
    req.reviewed_at = now_datetime()
    req.review_note = note
    req.save(ignore_permissions=True)
    _create_merge_log(req, "Rejected", note=note)
    _notify_users(
        [req.requested_by],
        _("Merge request rejected: {0} → {1}").format(req.duplicate_label, req.primary_label),
        MERGE_REQUEST,
        req.name,
    )
    return {"name": req.name, "status": req.status}


@frappe.whitelist(methods=["POST"])
def cancel_merge_request(name: str):
    user = _require_crm_user()
    req = frappe.get_doc(MERGE_REQUEST, name, for_update=True)
    if req.status != "Pending":
        frappe.throw(_("Only Pending merge requests can be cancelled."), frappe.ValidationError)
    if req.requested_by != user and not _is_manager(user):
        frappe.throw(_("You can only cancel your own merge request."), frappe.PermissionError)
    req.status = "Cancelled"
    req.save(ignore_permissions=True)
    _create_merge_log(req, "Cancelled")
    return {"name": req.name, "status": req.status}


@frappe.whitelist(methods=["POST"])
def execute_merge(name: str):
    _require_manager()
    req = frappe.get_doc(MERGE_REQUEST, name, for_update=True)
    if req.status == "Merged":
        return {
            "name": req.name,
            "status": "Merged",
            "execution_summary": frappe.parse_json(req.execution_summary_json or "{}"),
        }
    if req.status not in ("Approved", "Failed"):
        frappe.throw(_("Merge request must be Approved before execution."), frappe.ValidationError)
    return _execute_merge_locked(req)


def _snapshot(entity_type, doc):
    return {field: doc.get(field) for field in MERGE_FIELD_ALLOWLIST[entity_type]}


def _reparent_direct(doctype, fieldname, old_val, new_val):
    names = frappe.get_all(doctype, filters={fieldname: old_val}, pluck="name")
    for name in names:
        frappe.db.set_value(doctype, name, fieldname, new_val, update_modified=False)
    return len(names)


def _reparent_dynamic(doctype, type_field, name_field, entity_type, old_val, new_val):
    names = frappe.get_all(doctype, filters={type_field: entity_type, name_field: old_val}, pluck="name")
    for name in names:
        frappe.db.set_value(doctype, name, name_field, new_val, update_modified=False)
    return len(names)


def _reparent_deal_contacts(old_contact, new_contact):
    rows = frappe.get_all(
        "DoubleT Deal Contact",
        filters={"contact": old_contact},
        fields=["name", "parent", "role", "is_primary", "notes"],
    )
    moved = 0
    for row in rows:
        existing = frappe.db.get_value(
            "DoubleT Deal Contact",
            {"parent": row.parent, "contact": new_contact, "role": row.role},
            ["name", "is_primary", "notes"],
            as_dict=True,
        )
        if existing:
            updates = {}
            if row.is_primary and not existing.is_primary:
                updates["is_primary"] = 1
            if row.notes and not existing.notes:
                updates["notes"] = row.notes
            if updates:
                frappe.db.set_value("DoubleT Deal Contact", existing.name, updates, update_modified=False)
            frappe.db.delete("DoubleT Deal Contact", {"name": row.name})
        else:
            frappe.db.set_value("DoubleT Deal Contact", row.name, "contact", new_contact, update_modified=False)
        moved += 1
    return moved


def _merge_contact_companies(primary_doc, dup_doc):
    existing = {cstr(r.get("company")).strip() for r in (primary_doc.get("companies") or []) if cstr(r.get("company")).strip()}
    has_primary = any(cint(r.get("is_primary")) and cint(r.get("is_active", 1)) for r in (primary_doc.get("companies") or []))
    added = 0
    for row in (dup_doc.get("companies") or []):
        comp = cstr(row.get("company")).strip()
        if not comp or comp in existing:
            continue
        is_primary = 1 if (not has_primary and cint(row.get("is_primary")) and cint(row.get("is_active", 1))) else 0
        if is_primary:
            has_primary = True
        primary_doc.append(
            "companies",
            {
                "company": comp,
                "role_title": cstr(row.get("role_title")).strip() or None,
                "is_primary": is_primary,
                "is_active": 1 if cint(row.get("is_active", 1)) else 0,
                "notes": cstr(row.get("notes")).strip() or None,
            },
        )
        existing.add(comp)
        added += 1
    if added:
        primary_doc.flags.allow_merge_reparent = True
        primary_doc.flags.allow_crm_owner_assignment = True
        primary_doc.save(ignore_permissions=True)
    return added


def _reparent_company_contact_links(old_company, new_company):
    affected_parents = set(
        frappe.get_all(
            "DoubleT Contact Company",
            filters={"parenttype": "DoubleT Contact", "company": old_company},
            pluck="parent",
        )
    )
    affected_parents.update(
        frappe.get_all(
            "DoubleT Contact",
            filters={"company": old_company},
            pluck="name",
        )
    )
    moved = 0
    for contact_name in sorted(affected_parents):
        contact_doc = frappe.get_doc("DoubleT Contact", contact_name, for_update=True)
        rows = list(contact_doc.get("companies") or [])
        old_row = next((r for r in rows if cstr(r.get("company")).strip() == old_company), None)
        new_row = next((r for r in rows if cstr(r.get("company")).strip() == new_company), None)

        if old_row and new_row:
            if cint(old_row.get("is_primary")) and not cint(new_row.get("is_primary")):
                new_row.is_primary = 1
            if cint(old_row.get("is_active", 1)) and not cint(new_row.get("is_active", 1)):
                new_row.is_active = 1
            if not cstr(new_row.get("role_title")).strip() and cstr(old_row.get("role_title")).strip():
                new_row.role_title = old_row.role_title
            if not cstr(new_row.get("notes")).strip() and cstr(old_row.get("notes")).strip():
                new_row.notes = old_row.notes
            contact_doc.remove(old_row)
            moved += 1
        elif old_row:
            old_row.company = new_company
            moved += 1
        elif cstr(contact_doc.get("company")).strip() == old_company:
            contact_doc.company = new_company
            moved += 1

        # Guarantee at most 1 is_primary=1 and sync contact.company
        primary_seen = False
        for row in contact_doc.get("companies") or []:
            if cint(row.get("is_primary")) and cint(row.get("is_active", 1)):
                if not primary_seen:
                    primary_seen = True
                else:
                    row.is_primary = 0
            else:
                row.is_primary = 0

        contact_doc.flags.allow_merge_reparent = True
        contact_doc.flags.allow_crm_owner_assignment = True
        contact_doc.save(ignore_permissions=True)
    return moved


def _reparent_conversations(field, old_val, new_val):
    names = frappe.get_all("DoubleT Conversation", filters={field: old_val}, pluck="name")
    for name in names:
        conv = frappe.get_doc("DoubleT Conversation", name, for_update=True)
        prev = (
            "DoubleT Contact" if conv.contact else ("DoubleT Lead" if conv.lead else None),
            conv.contact or conv.lead,
        )
        conv.set(field, new_val)
        curr = (
            "DoubleT Contact" if conv.contact else ("DoubleT Lead" if conv.lead else None),
            conv.contact or conv.lead,
        )
        zalo_workflow._save_event(
            conv,
            "Link Customer",
            reason=f"Merged {old_val} into {new_val}",
            previous_customer=prev,
            linked_customer=curr,
        )
        frappe.db.set_value("DoubleT Conversation", name, field, new_val, update_modified=False)
    return len(names)


def _reparent_all(entity_type, primary_doc, dup_doc):
    counts = {}
    old_id = dup_doc.name
    new_id = primary_doc.name

    if entity_type == "DoubleT Contact":
        counts["contact_companies"] = _merge_contact_companies(primary_doc, dup_doc)
        counts["deals"] = _reparent_direct("DoubleT Deal", "contact", old_id, new_id)
        counts["deal_contacts"] = _reparent_deal_contacts(old_id, new_id)
        counts["quotations"] = _reparent_direct("DoubleT Quotation", "contact", old_id, new_id)
        counts["orders"] = _reparent_direct("DoubleT Order", "contact", old_id, new_id)
        counts["leads"] = _reparent_direct("DoubleT Lead", "converted_contact", old_id, new_id)
        counts["conversations"] = _reparent_conversations("contact", old_id, new_id)
        counts["conversation_csat"] = _reparent_direct("DoubleT Conversation CSAT", "contact", old_id, new_id)
        counts["woo_customers"] = _reparent_direct("DoubleT WooCommerce Customer", "contact", old_id, new_id)
        counts["woo_orders"] = _reparent_direct("DoubleT WooCommerce Order", "contact", old_id, new_id)
        counts["woo_logs"] = _reparent_direct("DoubleT WooCommerce Log", "contact", old_id, new_id)
        counts["woo_resolutions"] = (
            _reparent_direct("DoubleT WooCommerce Resolution", "selected_contact", old_id, new_id)
            + _reparent_direct("DoubleT WooCommerce Resolution", "candidate_contact", old_id, new_id)
        )
    elif entity_type == "DoubleT Company":
        counts["contacts"] = _reparent_company_contact_links(old_id, new_id)
        counts["deals"] = _reparent_direct("DoubleT Deal", "company", old_id, new_id)
        counts["quotations"] = _reparent_direct("DoubleT Quotation", "company", old_id, new_id)
        counts["orders"] = _reparent_direct("DoubleT Order", "company", old_id, new_id)
        counts["leads"] = _reparent_direct("DoubleT Lead", "converted_company", old_id, new_id)
    elif entity_type == "DoubleT Lead":
        counts["deals"] = _reparent_direct("DoubleT Deal", "source_lead", old_id, new_id)
        counts["conversations"] = _reparent_conversations("lead", old_id, new_id)
        counts["conversation_csat"] = _reparent_direct("DoubleT Conversation CSAT", "lead", old_id, new_id)
        counts["assignment_logs"] = _reparent_direct("DoubleT Lead Assignment Log", "lead", old_id, new_id)
        counts["n8n_logs"] = _reparent_direct("DoubleT n8n Log", "lead_name", old_id, new_id)

    counts["tasks"] = _reparent_dynamic("DoubleT Task", "reference_doctype", "reference_docname", entity_type, old_id, new_id)
    counts["notes"] = _reparent_dynamic("DoubleT Note", "reference_doctype", "reference_name", entity_type, old_id, new_id)
    counts["appointments"] = _reparent_dynamic("DoubleT Appointment", "reference_doctype", "reference_docname", entity_type, old_id, new_id)
    counts["calls"] = _reparent_dynamic("DoubleT Call Log", "reference_doctype", "reference_name", entity_type, old_id, new_id)
    counts["communications"] = _reparent_dynamic("Communication", "reference_doctype", "reference_name", entity_type, old_id, new_id)
    counts["comments"] = _reparent_dynamic("Comment", "reference_doctype", "reference_name", entity_type, old_id, new_id)
    counts["files"] = _reparent_dynamic("File", "attached_to_doctype", "attached_to_name", entity_type, old_id, new_id)
    return counts


def _execute_merge_locked(req):
    entity_type = req.entity_type
    ordered_names = sorted([req.primary_record, req.duplicate_record])
    locked_docs = {name: frappe.get_doc(entity_type, name, for_update=True) for name in ordered_names}
    primary_doc = locked_docs[req.primary_record]
    dup_doc = locked_docs[req.duplicate_record]

    _warnings, blocking_errors = _validate_merge_pair(entity_type, primary_doc, dup_doc)
    if blocking_errors:
        req.status = "Failed"
        req.error_message = blocking_errors[0][:500]
        req.save(ignore_permissions=True)
        _create_merge_log(req, "Failed", note=req.error_message)
        return {"name": req.name, "status": "Failed", "error_message": req.error_message}

    before_snapshot = {
        "primary": _snapshot(entity_type, primary_doc),
        "duplicate": _snapshot(entity_type, dup_doc),
    }

    savepoint = "doublet_duplicate_merge"
    frappe.db.savepoint(savepoint)
    try:
        overrides = _parse_overrides(req.field_overrides_json)
        allowed = set(MERGE_FIELD_ALLOWLIST[entity_type])
        changed = False
        for fname, choice in overrides.items():
            if fname in allowed and choice == "duplicate":
                primary_doc.set(fname, dup_doc.get(fname))
                changed = True
        if changed:
            primary_doc.flags.allow_crm_owner_assignment = True
            primary_doc.save(ignore_permissions=True)

        reparent_counts = _reparent_all(entity_type, primary_doc, dup_doc)

        dup_updates = {"merged_into": primary_doc.name, "merged_at": now_datetime()}
        if entity_type == "DoubleT Lead" and dup_doc.status != "CONVERTED":
            dup_updates["status"] = "JUNK"
        frappe.db.set_value(entity_type, dup_doc.name, dup_updates, update_modified=True)

        after_snapshot = _snapshot(entity_type, primary_doc)
        req.status = "Merged"
        req.executed_by = _user()
        req.executed_at = now_datetime()
        req.execution_summary_json = frappe.as_json(reparent_counts)
        req.error_message = None
        req.save(ignore_permissions=True)
        _create_merge_log(
            req,
            "Merged",
            note=req.review_note or req.reason,
            before_snapshot=before_snapshot,
            after_snapshot=after_snapshot,
            reparent_counts=reparent_counts,
        )
        frappe.db.release_savepoint(savepoint)
    except Exception as exc:
        frappe.db.rollback(save_point=savepoint)
        frappe.db.release_savepoint(savepoint)
        req.status = "Failed"
        req.error_message = str(exc)[:500]
        req.save(ignore_permissions=True)
        _create_merge_log(req, "Failed", note=req.error_message, before_snapshot=before_snapshot)
        return {"name": req.name, "status": "Failed", "error_message": req.error_message}

    _notify_users(
        [req.requested_by],
        _("Merge completed: {0} → {1}").format(req.duplicate_label, req.primary_label),
        entity_type,
        primary_doc.name,
    )
    return {
        "name": req.name,
        "status": "Merged",
        "primary_record": primary_doc.name,
        "duplicate_record": dup_doc.name,
        "execution_summary": reparent_counts,
    }
