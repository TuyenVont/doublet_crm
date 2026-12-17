"""Contact Center B17 APIs and domain services:
- EXT-21: Configurable SLA / First Response Time (FRT) thresholds & metrics
- CC-07: Overdue SLA filters & anti-spam alert notifications
- CC-05: Business hours schedule & out-of-hours auto-reply (Zalo OA & Email)
- CC-04: Concurrency-safe Round-Robin conversation auto-assignment
- CC-08: Post-resolution Customer Satisfaction (CSAT) rating
"""

from datetime import datetime, time, timedelta
from html import escape
import json
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, get_system_timezone, now_datetime

from doublet_crm.doublet_crm.doctype.doublet_contact_center_settings.doublet_contact_center_settings import (
    INTEGRATION_ROLES,
    WEEKDAYS,
    is_eligible_queue_user,
    normalize_working_days,
    parse_hhmm,
)
from doublet_crm.permissions import CALL_MANAGER_ROLES, can_manage_calls
from doublet_crm.zalo_oa import CONTACT, CONVERSATION, LEAD, MESSAGE, SOURCE, _required_text, external_key
from doublet_crm.zalo_realtime import schedule_refresh

SETTINGS_DOCTYPE = "DoubleT Contact Center Settings"
CSAT_DOCTYPE = "DoubleT Conversation CSAT"

SLA_ON_TRACK = "on_track"
SLA_WARNING = "warning"
SLA_BREACHED = "breached"
SLA_FILTERS = {"", "All", SLA_ON_TRACK, SLA_WARNING, SLA_BREACHED, "at_risk"}
SLA_STAGE_RANK = {SLA_ON_TRACK: 0, SLA_WARNING: 1, SLA_BREACHED: 2}

DEFAULT_SETTINGS = {
    "sla_enabled": 1,
    "enable_sla_notifications": 1,
    "frt_warning_minutes": 15,
    "frt_breach_minutes": 30,
    "business_hours_timezone": "Asia/Ho_Chi_Minh",
    "working_days": "Mon,Tue,Wed,Thu,Fri",
    "work_start_time": "08:30",
    "work_end_time": "17:30",
    "enable_auto_reply": 0,
    "auto_reply_message": (
        "Cảm ơn bạn đã liên hệ DoubleT. Hiện đang ngoài giờ làm việc, "
        "chúng tôi đã ghi nhận tin nhắn và sẽ phản hồi ngay trong ca làm việc tiếp theo."
    ),
    "enable_auto_assignment": 0,
}


def _require_cc_user():
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw(_("Authentication required."), frappe.PermissionError)
    manager = can_manage_calls(user)
    if not manager and "Sales User" not in frappe.get_roles(user):
        frappe.throw(_("You do not have access to Contact Center."), frappe.PermissionError)
    return user, manager


def _require_cc_manager():
    user, manager = _require_cc_user()
    if not manager:
        frappe.throw(_("Only a Contact Center manager can update these settings."), frappe.PermissionError)
    return user


def get_runtime_settings():
    """Return normalized Contact Center settings dict safely even before first save."""
    data = dict(DEFAULT_SETTINGS)
    queue_members = []
    last_assigned_user = None
    if frappe.db.exists("DocType", SETTINGS_DOCTYPE):
        doc = frappe.get_single(SETTINGS_DOCTYPE)
        for key, default_val in DEFAULT_SETTINGS.items():
            raw = doc.get(key)
            if isinstance(default_val, int):
                data[key] = cint(default_val if raw in (None, "") else raw)
            else:
                data[key] = default_val if raw is None else str(raw)
        if data["frt_warning_minutes"] < 1:
            data["frt_warning_minutes"] = DEFAULT_SETTINGS["frt_warning_minutes"]
        if data["frt_breach_minutes"] <= data["frt_warning_minutes"]:
            data["frt_breach_minutes"] = max(DEFAULT_SETTINGS["frt_breach_minutes"], data["frt_warning_minutes"] + 15)
        last_assigned_user = doc.get("last_assigned_user") or None
        for row in doc.get("queue_members") or []:
            if row.user:
                queue_members.append({
                    "user": row.user,
                    "is_active": cint(row.is_active),
                })
    data["queue_members"] = queue_members
    data["last_assigned_user"] = last_assigned_user
    return data


def list_eligible_queue_users():
    """Active System Users with Sales User/Sales Manager, excluding system & integration accounts."""
    candidates = set(frappe.get_all(
        "Has Role",
        filters={"parenttype": "User", "role": ["in", ["Sales User", "Sales Manager"]]},
        pluck="parent",
        distinct=True,
    ))
    if not candidates:
        return []
    users = frappe.get_all(
        "User",
        filters={"name": ["in", sorted(candidates)], "enabled": 1, "user_type": "System User"},
        fields=["name", "full_name"],
        order_by="full_name asc, name asc",
        page_length=0,
    )
    return [
        {"name": row.name, "full_name": row.full_name or row.name}
        for row in users
        if is_eligible_queue_user(row.name)
    ]


@frappe.whitelist()
def get_settings():
    user, manager = _require_cc_user()
    settings = get_runtime_settings()
    bh = evaluate_business_hours(now_datetime(), settings)
    eligible = list_eligible_queue_users() if manager else []
    by_name = {u["name"]: u["full_name"] for u in eligible}
    members = []
    for item in settings["queue_members"]:
        if not manager and item["user"] != user:
            continue
        full_name = by_name.get(item["user"]) or frappe.db.get_value("User", item["user"], "full_name") or item["user"]
        members.append({
            "user": item["user"],
            "full_name": full_name,
            "is_active": cint(item["is_active"]),
            "is_eligible": is_eligible_queue_user(item["user"]),
        })
    active_queue_count = sum(
        1 for item in settings["queue_members"]
        if cint(item["is_active"]) and is_eligible_queue_user(item["user"])
    )
    result = {
        "can_manage": manager,
        "sla_enabled": cint(settings["sla_enabled"]),
        "enable_sla_notifications": cint(settings["enable_sla_notifications"]),
        "frt_warning_minutes": cint(settings["frt_warning_minutes"]),
        "frt_breach_minutes": cint(settings["frt_breach_minutes"]),
        "business_hours_timezone": settings["business_hours_timezone"],
        "working_days": settings["working_days"],
        "working_days_list": [d for d in settings["working_days"].split(",") if d],
        "work_start_time": settings["work_start_time"],
        "work_end_time": settings["work_end_time"],
        "enable_auto_reply": cint(settings["enable_auto_reply"]),
        "auto_reply_message": settings["auto_reply_message"],
        "in_business_hours": bh["in_business_hours"],
        "enable_auto_assignment": cint(settings["enable_auto_assignment"]),
        "active_queue_count": active_queue_count,
        "queue_members": members,
    }
    if manager:
        result["eligible_agents"] = eligible
        result["last_assigned_user"] = settings["last_assigned_user"]
    return result


@frappe.whitelist(methods=["POST"])
def save_settings(settings=None, **kwargs):
    _require_cc_manager()
    payload = frappe.parse_json(settings) if isinstance(settings, str) else (settings if isinstance(settings, dict) else kwargs)
    if not isinstance(payload, dict):
        frappe.throw(_("Invalid settings payload."), frappe.ValidationError)

    doc = frappe.get_single(SETTINGS_DOCTYPE)
    bool_fields = ("sla_enabled", "enable_sla_notifications", "enable_auto_reply", "enable_auto_assignment")
    for field in bool_fields:
        if field in payload:
            doc.set(field, 1 if cint(payload[field]) else 0)
    for field in ("frt_warning_minutes", "frt_breach_minutes"):
        if field in payload:
            if isinstance(payload[field], bool):
                frappe.throw(_("{0} must be a positive integer.").format(field), frappe.ValidationError)
            try:
                doc.set(field, int(payload[field]))
            except (TypeError, ValueError):
                frappe.throw(_("{0} must be a positive integer.").format(field), frappe.ValidationError)
    for field in ("business_hours_timezone", "work_start_time", "work_end_time", "auto_reply_message"):
        if field in payload:
            doc.set(field, "" if payload[field] is None else str(payload[field]))
    if "working_days" in payload:
        doc.working_days = normalize_working_days(payload["working_days"])
    elif "working_days_list" in payload:
        doc.working_days = normalize_working_days(payload["working_days_list"])

    if "queue_members" in payload:
        raw_members = payload["queue_members"]
        if isinstance(raw_members, str):
            raw_members = frappe.parse_json(raw_members)
        if not isinstance(raw_members, list):
            frappe.throw(_("Queue members must be a list."), frappe.ValidationError)
        doc.set("queue_members", [])
        for entry in raw_members:
            if isinstance(entry, str):
                doc.append("queue_members", {"user": entry, "is_active": 1})
            elif isinstance(entry, dict):
                doc.append("queue_members", {
                    "user": entry.get("user"),
                    "is_active": 1 if cint(entry.get("is_active", 1)) else 0,
                })
            else:
                frappe.throw(_("Invalid queue member entry."), frappe.ValidationError)

    doc.save(ignore_permissions=True)
    return get_settings()


# ---------------------------------------------------------------------------
# EXT-21 & CC-07: SLA / FRT calculation, filters & anti-spam notifications
# ---------------------------------------------------------------------------

def evaluate_sla(waiting_seconds, reply_status, handling_status=None, settings=None):
    cfg = settings or get_runtime_settings()
    enabled = bool(cint(cfg.get("sla_enabled", 1)))
    warning_min = max(1, cint(cfg.get("frt_warning_minutes", 15)))
    breach_min = max(warning_min + 1, cint(cfg.get("frt_breach_minutes", 30)))

    base = {
        "sla_enabled": enabled,
        "sla_warning_minutes": warning_min,
        "sla_breach_minutes": breach_min,
        "sla_status": None,
        "sla_remaining_seconds": None,
        "sla_overdue_seconds": None,
    }
    if (
        not enabled
        or reply_status != "Needs reply"
        or handling_status == "Resolved"
        or waiting_seconds is None
    ):
        return base

    wait = max(0, int(waiting_seconds))
    warning_sec = warning_min * 60
    breach_sec = breach_min * 60
    if wait >= breach_sec:
        sla_status = SLA_BREACHED
    elif wait >= warning_sec:
        sla_status = SLA_WARNING
    else:
        sla_status = SLA_ON_TRACK

    return {
        **base,
        "sla_status": sla_status,
        "sla_remaining_seconds": max(0, breach_sec - wait),
        "sla_overdue_seconds": max(0, wait - breach_sec),
    }


def validate_sla_filter(value):
    normalized = str(value or "").strip()
    if normalized not in SLA_FILTERS:
        frappe.throw(_("Unsupported SLA filter."), frappe.ValidationError)
    return "" if normalized == "All" else normalized


def matches_sla_filter(row, sla_filter):
    if not sla_filter:
        return True
    status = row.get("sla_status")
    if sla_filter == "at_risk":
        return status in (SLA_WARNING, SLA_BREACHED)
    return status == sla_filter


def summarize_sla_rows(rows):
    summary = {SLA_ON_TRACK: 0, SLA_WARNING: 0, SLA_BREACHED: 0, "at_risk": 0}
    for row in rows:
        st = row.get("sla_status")
        if st in summary:
            summary[st] += 1
    summary["at_risk"] = summary[SLA_WARNING] + summary[SLA_BREACHED]
    return summary


def email_thread_sla_metrics(thread_id, email_account, now=None, settings=None):
    """Compute human reply_status, waiting_seconds, FRT and SLA status for an Email thread."""
    from doublet_crm.email_inbound import ACTIVE_STATES, COMM, HEADERS, STATE, THREAD

    current = get_datetime(now or now_datetime())
    rows = frappe.get_all(
        COMM,
        filters={
            THREAD: thread_id,
            STATE: ["in", ACTIVE_STATES],
            "communication_medium": "Email",
            "sent_or_received": ["in", ["Received", "Sent"]],
        },
        fields=["name", "sent_or_received", "communication_type", "communication_date", "creation", "email_account", HEADERS],
        order_by="communication_date asc, creation asc, name asc",
        page_length=0,
    )
    filtered = [
        row for row in rows
        if row.get("communication_type") != "Comment"
        and (row.email_account == email_account or (row.sent_or_received == "Sent" and not row.email_account))
    ]
    pending = False
    pending_since = None
    first_response = None
    first_closed = False

    def elapsed(start_dt, end_dt):
        if not start_dt or not end_dt:
            return None
        s = get_datetime(start_dt)
        e = get_datetime(end_dt)
        return int((e - s).total_seconds()) if e >= s else None

    for row in filtered:
        ts = row.communication_date or row.creation
        if row.sent_or_received == "Received":
            if not pending:
                pending_since = ts
            pending = True
        elif row.sent_or_received == "Sent":
            meta = frappe.parse_json(row.get(HEADERS) or "{}")
            if isinstance(meta, dict) and meta.get("auto_reply"):
                continue
            if pending and not first_closed:
                first_response = elapsed(pending_since, ts)
                first_closed = True
            pending = False
            pending_since = None

    reply_status = ("Needs reply" if pending else "Replied") if filtered else None
    waiting_seconds = elapsed(pending_since, current) if pending else None
    sla = evaluate_sla(waiting_seconds, reply_status, handling_status="Waiting", settings=settings)
    return {
        "reply_status": reply_status,
        "waiting_since": pending_since,
        "waiting_seconds": waiting_seconds,
        "first_response_seconds": first_response,
        **sla,
    }


def _sla_alert_recipients(conversation_doc):
    managers = set(frappe.get_all(
        "Has Role",
        filters={"parenttype": "User", "role": ["in", sorted(CALL_MANAGER_ROLES)]},
        pluck="parent",
    )) | {"Administrator"}
    candidates = managers | ({conversation_doc.assigned_to} if conversation_doc.assigned_to else set())
    enabled_users = set(frappe.get_all(
        "User",
        filters={"name": ["in", sorted(candidates - {None, "", "Guest"})], "enabled": 1, "user_type": "System User"},
        pluck="name",
    ))
    return sorted(
        user for user in enabled_users
        if frappe.has_permission(CONVERSATION, "read", doc=conversation_doc, user=user)
    )


def dispatch_due_sla_alerts(now=None):
    """Create at most one Notification Log per conversation waiting cycle & SLA milestone."""
    from doublet_crm.zalo_inbox import _response_metrics
    from doublet_crm import zalo_workflow as workflow

    settings = get_runtime_settings()
    if not cint(settings.get("sla_enabled")) or not cint(settings.get("enable_sla_notifications")):
        return []

    current = get_datetime(now or now_datetime())
    candidates = frappe.get_all(
        CONVERSATION,
        filters={"source": SOURCE, "handling_status": ["!=", workflow.RESOLVED]},
        pluck="name",
        order_by="creation asc, name asc",
        page_length=0,
    )
    dispatched = []
    for name in candidates:
        doc = frappe.get_doc(CONVERSATION, name, for_update=True)
        if workflow.status(doc) == workflow.RESOLVED:
            continue
        messages = frappe.get_all(
            MESSAGE,
            filters={"conversation": doc.name, "source": SOURCE, "oa_id": doc.oa_id},
            fields=["name", "direction", "sent_at", "creation", "is_auto_reply"],
            page_length=0,
        )
        metrics, _latest = _response_metrics(messages, current)
        sla = evaluate_sla(metrics["waiting_seconds"], metrics["reply_status"], workflow.status(doc), settings)
        stage = sla["sla_status"]
        waiting_since = metrics["waiting_since"]
        if stage not in (SLA_WARNING, SLA_BREACHED) or not waiting_since:
            continue

        waiting_key = get_datetime(waiting_since).isoformat(sep=" ")
        stored = str(doc.get("sla_alert_stage") or "")
        stored_waiting, sep, stored_stage = stored.rpartition("|")
        if sep and stored_waiting == waiting_key and SLA_STAGE_RANK.get(stored_stage, 0) >= SLA_STAGE_RANK[stage]:
            continue

        wait_min = max(1, int((metrics["waiting_seconds"] or 0) // 60))
        if stage == SLA_BREACHED:
            subject = _("[SLA Breached] Zalo OA conversation waiting {0}m (limit {1}m)").format(
                wait_min, sla["sla_breach_minutes"],
            )
        else:
            subject = _("[SLA Warning] Zalo OA conversation waiting {0}m (breach at {1}m)").format(
                wait_min, sla["sla_breach_minutes"],
            )
        recipients = _sla_alert_recipients(doc)
        link = f"/doublet-crm/contact-center/inbox?conversation={doc.name}"
        for recipient in recipients:
            frappe.get_doc({
                "doctype": "Notification Log",
                "subject": subject,
                "email_content": _("Customer conversation on OA {0} needs a first/next response.").format(doc.oa_id),
                "for_user": recipient,
                "type": "Alert",
                "document_type": CONVERSATION,
                "document_name": doc.name,
                "from_user": "Administrator",
                "link": link,
            }).insert(ignore_permissions=True)

        frappe.db.set_value(
            CONVERSATION,
            doc.name,
            "sla_alert_stage",
            f"{waiting_key}|{stage}",
            update_modified=False,
        )
        schedule_refresh(doc.name)
        dispatched.append({"conversation": doc.name, "sla_status": stage, "recipients": recipients})
    return dispatched


@frappe.whitelist(methods=["POST"])
def check_sla_alerts():
    _require_cc_manager()
    alerts = dispatch_due_sla_alerts()
    return {"dispatched": alerts, "count": len(alerts)}


# ---------------------------------------------------------------------------
# CC-05: Business hours evaluation & out-of-hours auto-reply (Zalo OA & Email)
# ---------------------------------------------------------------------------

def _to_business_tz(dt, tz_name):
    value = get_datetime(dt or now_datetime())
    try:
        target_tz = ZoneInfo(tz_name or "Asia/Ho_Chi_Minh")
    except (ZoneInfoNotFoundError, ValueError):
        target_tz = ZoneInfo("Asia/Ho_Chi_Minh")
    if value.tzinfo is None:
        try:
            sys_tz = ZoneInfo(get_system_timezone())
        except (ZoneInfoNotFoundError, ValueError):
            sys_tz = target_tz
        value = value.replace(tzinfo=sys_tz)
    return value.astimezone(target_tz)


def evaluate_business_hours(dt=None, settings=None):
    """Check whether dt falls in configured working hours and compute contiguous off-hours window key."""
    cfg = settings or get_runtime_settings()
    tz_name = cfg.get("business_hours_timezone") or "Asia/Ho_Chi_Minh"
    local_dt = _to_business_tz(dt, tz_name)
    working_days = {
        item.strip()
        for item in str(cfg.get("working_days") or "").split(",")
        if item.strip() in WEEKDAYS
    }
    _start_str, start_min = parse_hhmm(cfg.get("work_start_time") or "08:30", _("Work Start Time"))
    _end_str, end_min = parse_hhmm(cfg.get("work_end_time") or "17:30", _("Work End Time"), allow_end_of_day=True)

    weekday_code = WEEKDAYS[local_dt.weekday()]
    current_min = local_dt.hour * 60 + local_dt.minute + (local_dt.second / 60.0)
    if weekday_code in working_days and start_min <= current_min < end_min:
        return {
            "in_business_hours": True,
            "window_key": None,
            "local_time": local_dt.isoformat(),
        }

    if not working_days:
        window_key = f"closed:{local_dt.strftime('%Y-%m-%d')}"
    else:
        start_time_obj = time(start_min // 60, start_min % 60)
        next_open = None
        for offset in range(0, 8):
            candidate_date = (local_dt + timedelta(days=offset)).date()
            if WEEKDAYS[candidate_date.weekday()] not in working_days:
                continue
            candidate_dt = datetime.combine(candidate_date, start_time_obj, tzinfo=local_dt.tzinfo)
            if candidate_dt > local_dt:
                next_open = candidate_dt
                break
        window_key = (
            f"until:{next_open.strftime('%Y-%m-%dT%H:%M%z')}"
            if next_open
            else f"closed:{local_dt.strftime('%Y-%m-%d')}"
        )

    return {
        "in_business_hours": False,
        "window_key": window_key,
        "local_time": local_dt.isoformat(),
    }


def maybe_send_zalo_auto_reply(conversation_doc, inbound_sent_at, *, is_simulated=1):
    """Send at most one out-of-hours auto-reply per conversation per off-hours window."""
    settings = get_runtime_settings()
    if not cint(settings.get("enable_auto_reply")):
        return None
    reply_text = str(settings.get("auto_reply_message") or "").strip()
    if not reply_text:
        return None

    bh = evaluate_business_hours(inbound_sent_at, settings)
    window_key = bh["window_key"]
    if bh["in_business_hours"] or not window_key:
        return None

    if conversation_doc.get("last_auto_reply_window") == window_key:
        return None

    ext_msg_id = "auto-reply-" + external_key(conversation_doc.name, window_key)[:40]
    msg_name = external_key(SOURCE, conversation_doc.oa_id, ext_msg_id)
    if frappe.db.exists(MESSAGE, msg_name):
        frappe.db.set_value(
            CONVERSATION, conversation_doc.name, "last_auto_reply_window", window_key, update_modified=False,
        )
        conversation_doc.last_auto_reply_window = window_key
        return None

    msg = frappe.get_doc({
        "doctype": MESSAGE,
        "conversation": conversation_doc.name,
        "source": SOURCE,
        "oa_id": conversation_doc.oa_id,
        "external_message_id": ext_msg_id,
        "direction": "outbound",
        "content": reply_text,
        "sent_at": inbound_sent_at,
        "is_simulated": 1 if cint(is_simulated) else 0,
        "is_auto_reply": 1,
    })
    msg.insert(ignore_permissions=True, ignore_if_duplicate=True)
    frappe.db.set_value(
        CONVERSATION, conversation_doc.name, "last_auto_reply_window", window_key, update_modified=False,
    )
    conversation_doc.last_auto_reply_window = window_key

    frappe.get_doc({
        "doctype": "DoubleT Conversation Event",
        "conversation": conversation_doc.name,
        "action": "Auto-replied (Out of hours)",
        "actor": "Administrator",
        "occurred_at": now_datetime(),
        "reason": _("Automatic out-of-hours response sent ({0}).").format(settings["business_hours_timezone"]),
        "request_id": f"auto-reply-{window_key}",
        "request_hash": external_key("auto-reply", conversation_doc.name, window_key),
    }).insert(ignore_permissions=True, ignore_if_duplicate=True)
    schedule_refresh(conversation_doc.name)
    return msg.name


def maybe_send_email_auto_reply(inbound_doc, thread_id, target=None):
    """Send/record at most one out-of-hours Email auto-reply per thread per off-hours window.
    Caller guarantees inbound_doc is a non-excluded, non-bounce, non-auto-submitted inbound email.
    """
    from html import escape
    import re
    from doublet_crm.doublet_crm.doctype.doublet_quotation.quotation_email import _send_email_queue
    from doublet_crm.email_inbound import COMM, HEADERS, LINKED, REVIEW, STATE, THREAD, headers, reply_address, sender_address
    from doublet_crm.email_inbox import ThreadQueueBuilder

    if inbound_doc.communication_medium != "Email" or inbound_doc.sent_or_received != "Received":
        return None
    recipient = reply_address(inbound_doc)
    if not recipient or not thread_id:
        return None

    settings = get_runtime_settings()
    if not cint(settings.get("enable_auto_reply")):
        return None
    reply_text = str(settings.get("auto_reply_message") or "").strip()
    if not reply_text:
        return None

    bh = evaluate_business_hours(inbound_doc.communication_date or inbound_doc.creation or now_datetime(), settings)
    window_key = bh["window_key"]
    if bh["in_business_hours"] or not window_key:
        return None

    site = getattr(frappe.local, "site", None) or "doublet.localhost"
    message_id = f"doublet-auto-reply-{external_key(thread_id, window_key)}@{site}"
    if frappe.db.get_value(COMM, {"message_id": message_id}, "name", for_update=True):
        return None

    account = frappe.get_doc("Email Account", inbound_doc.email_account)
    mailbox_sender = sender_address(account.email_id) or account.email_id
    live_outgoing = bool(account.enable_outgoing and sender_address(account.email_id))

    subject = re.sub(r"[\r\n]+", " ", inbound_doc.subject or _("(No subject)")).strip()
    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"
    subject = subject[:140]

    meta = headers(inbound_doc)
    references = meta.get("references") or meta.get("in_reply_to") or []
    references = list(dict.fromkeys(references + ([inbound_doc.message_id] if inbound_doc.message_id else [])))[-50:]
    references = [value for value in references if re.fullmatch(r"[^<>\s]+", value)]

    content = escape(reply_text).replace("\n", "<br>")
    comm = frappe.get_doc({
        "doctype": COMM,
        "communication_type": "Communication",
        "communication_medium": "Email",
        "sent_or_received": "Sent",
        "sender": mailbox_sender,
        "recipients": recipient,
        "subject": subject,
        "content": content,
        "email_account": account.name,
        "reference_doctype": target[0] if target else None,
        "reference_name": target[1] if target else None,
        "in_reply_to": inbound_doc.name,
        "message_id": message_id,
        THREAD: thread_id,
        STATE: LINKED if target else REVIEW,
        HEADERS: frappe.as_json({
            "references": references,
            "auto_reply": True,
            "window_key": window_key,
            "simulated": not live_outgoing,
        }),
    })
    comm.flags.doublet_email_reply = True
    comm.flags.skip_add_signature = True
    comm.insert(ignore_permissions=True)

    if live_outgoing:
        class AutoReplyQueueBuilder(ThreadQueueBuilder):
            def prepare_email_content(self):
                mail = super().prepare_email_content()
                mail.set_header("Auto-Submitted", "auto-replied")
                mail.set_header("X-Autoreply", "yes")
                return mail

        queue = AutoReplyQueueBuilder(
            account,
            references,
            recipients=[recipient],
            sender=account.email_id,
            reply_to=account.email_id,
            subject=subject,
            message=content,
            communication=comm.name,
            message_id=message_id,
            in_reply_to=inbound_doc.name if inbound_doc.message_id else None,
            add_unsubscribe_link=0,
            reference_doctype=comm.reference_doctype,
            reference_name=comm.reference_name,
        ).process()
        if queue:
            frappe.enqueue(
                _send_email_queue,
                queue="short",
                enqueue_after_commit=True,
                email_queue=queue.name,
                job_id=f"doublet-inbox-autoreply-{queue.name}",
                deduplicate=True,
            )
    return comm.name


# ---------------------------------------------------------------------------
# CC-04: Concurrency-safe Round-Robin auto-assignment
# ---------------------------------------------------------------------------

def _has_valid_existing_assignee(user):
    user = str(user or "").strip()
    if not user or user == "Guest":
        return False
    info = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
    if not info or not cint(info.enabled) or info.user_type != "System User":
        return False
    if user == "Administrator":
        return True
    return bool(set(frappe.get_roles(user)) & {"Sales User", "Sales Manager", "System Manager"})


def _lock_queue_pointer_and_pick_next():
    """Serialize Round-Robin pointer reads & updates across concurrent workers via InnoDB row lock."""
    frappe.db.sql("SELECT name FROM `tabDocType` WHERE name = %s FOR UPDATE", (SETTINGS_DOCTYPE,))
    singles = dict(
        frappe.db.sql(
            "SELECT field, value FROM `tabSingles` WHERE doctype = %s AND field IN ('enable_auto_assignment', 'last_assigned_user')",
            (SETTINGS_DOCTYPE,),
        )
    )
    if not cint(singles.get("enable_auto_assignment")):
        return None

    member_rows = frappe.db.sql(
        """
        SELECT user FROM `tabDoubleT Contact Center Queue Member`
        WHERE parenttype = %s AND parent = %s AND COALESCE(is_active, 0) = 1
        ORDER BY idx ASC, name ASC
        """,
        (SETTINGS_DOCTYPE, SETTINGS_DOCTYPE),
        as_dict=True,
    )
    eligible = []
    for row in member_rows:
        if row.user not in eligible and is_eligible_queue_user(row.user):
            eligible.append(row.user)
    if not eligible:
        return None

    last_user = (singles.get("last_assigned_user") or "").strip()
    if last_user in eligible:
        next_index = (eligible.index(last_user) + 1) % len(eligible)
    else:
        next_index = 0
    chosen = eligible[next_index]
    frappe.db.set_single_value(SETTINGS_DOCTYPE, "last_assigned_user", chosen, update_modified=False)
    return chosen


def auto_assign_zalo_conversation(conversation_doc):
    """Assign an unassigned conversation via Round-Robin without overwriting valid assignees."""
    from doublet_crm import zalo_workflow as workflow

    if _has_valid_existing_assignee(conversation_doc.assigned_to):
        return None

    chosen = _lock_queue_pointer_and_pick_next()
    if not chosen:
        return None

    previous = conversation_doc.assigned_to
    conversation_doc.assigned_to = chosen
    if workflow.status(conversation_doc) != workflow.IN_PROGRESS:
        conversation_doc.handling_status = workflow.WAITING
    workflow._save_event(
        conversation_doc,
        "Auto-assigned",
        reason=_("Round-Robin queue auto-assignment."),
        previous_assignee=previous,
    )
    return chosen


# ---------------------------------------------------------------------------
# CC-08: Post-resolution Customer Satisfaction (CSAT)
# ---------------------------------------------------------------------------

def csat_session_key(conversation_doc):
    resolved_marker = (
        get_datetime(conversation_doc.resolved_at).isoformat(sep=" ")
        if conversation_doc.get("resolved_at")
        else "resolved"
    )
    return external_key("csat", conversation_doc.source, conversation_doc.name, resolved_marker)


def _serialize_csat(row):
    if not row:
        return None
    return {
        "name": row.get("name"),
        "channel": row.get("channel"),
        "conversation": row.get("conversation"),
        "rating": cint(row.get("rating")),
        "comment": row.get("comment") or "",
        "rated_at": row.get("rated_at"),
        "resolved_at": row.get("resolved_at"),
        "assigned_agent": row.get("assigned_agent"),
        "first_response_seconds": row.get("first_response_seconds"),
        "recorded_by": row.get("recorded_by"),
    }


def csat_projection_for_conversations(docs):
    """Batch-fetch CSAT state for a list of DoubleT Conversation documents."""
    from doublet_crm import zalo_workflow as workflow

    if not docs or not frappe.db.exists("DocType", CSAT_DOCTYPE):
        return {}
    names = [doc.name for doc in docs]
    rows = frappe.get_all(
        CSAT_DOCTYPE,
        filters={"conversation": ["in", names]},
        fields=[
            "name", "channel", "conversation", "session_key", "rating", "comment",
            "rated_at", "resolved_at", "assigned_agent", "first_response_seconds", "recorded_by",
        ],
        order_by="rated_at desc, creation desc, name desc",
        page_length=0,
    )
    by_session = {}
    latest_by_conv = {}
    for row in rows:
        by_session[row.session_key] = row
        latest_by_conv.setdefault(row.conversation, row)

    projection = {}
    for doc in docs:
        is_resolved = workflow.status(doc) == workflow.RESOLVED
        session_row = by_session.get(csat_session_key(doc)) if is_resolved else None
        display_row = session_row or latest_by_conv.get(doc.name)
        projection[doc.name] = {
            "csat": _serialize_csat(display_row),
            "csat_current_session": bool(session_row) if is_resolved else False,
            "csat_rating": cint(display_row.rating) if display_row else None,
            "can_record_csat": bool(is_resolved and not session_row and workflow.can_access(doc.assigned_to)),
        }
    return projection


def csat_permission_query(user=None, doctype=None):
    user = user or frappe.session.user
    if not user or user == "Guest":
        return "1=0"
    if can_manage_calls(user):
        return ""
    if "Sales User" in frappe.get_roles(user):
        escaped = frappe.db.escape(user)
        return (
            f"(`tabDoubleT Conversation CSAT`.assigned_agent = {escaped} "
            "or exists (select 1 from `tabDoubleT Conversation` as conv "
            "where conv.name = `tabDoubleT Conversation CSAT`.conversation "
            f"and conv.assigned_to = {escaped}))"
        )
    return "1=0"


def csat_has_permission(doc, user=None, ptype=None, debug=False):
    user = user or frappe.session.user
    if not user or user == "Guest":
        return False
    if can_manage_calls(user):
        return True
    if ptype in ("read", "select") and "Sales User" in frappe.get_roles(user):
        if doc.assigned_agent == user:
            return True
        if doc.conversation:
            assignee = frappe.db.get_value(CONVERSATION, doc.conversation, "assigned_to")
            return assignee == user
    return False


@frappe.whitelist(methods=["POST"])
def record_csat(conversation=None, rating=None, comment=None):
    from doublet_crm.zalo_inbox import _response_metrics
    from doublet_crm import zalo_workflow as workflow

    user, _is_mgr = _require_cc_user()
    doc = workflow.get_conversation(conversation, for_update=True)
    if workflow.status(doc) != workflow.RESOLVED:
        frappe.throw(_("CSAT can only be recorded after the conversation is resolved."), frappe.ValidationError)

    if isinstance(rating, bool):
        frappe.throw(_("CSAT rating must be an integer between 1 and 5."), frappe.ValidationError)
    try:
        score = int(rating)
    except (TypeError, ValueError):
        frappe.throw(_("CSAT rating must be an integer between 1 and 5."), frappe.ValidationError)
    if score < 1 or score > 5 or str(rating).strip() != str(score):
        frappe.throw(_("CSAT rating must be between 1 and 5 stars."), frappe.ValidationError)

    clean_comment = str(comment or "").strip()
    if len(clean_comment) > 500:
        frappe.throw(_("CSAT comment cannot exceed 500 characters."), frappe.ValidationError)

    skey = csat_session_key(doc)
    if frappe.db.exists(CSAT_DOCTYPE, {"session_key": skey}):
        frappe.throw(_("CSAT has already been recorded for this support session."), frappe.ValidationError)

    messages = frappe.get_all(
        MESSAGE,
        filters={"conversation": doc.name, "source": SOURCE, "oa_id": doc.oa_id},
        fields=["name", "direction", "sent_at", "creation", "is_auto_reply"],
        page_length=0,
    )
    metrics, _latest = _response_metrics(messages, now_datetime())
    cust_type, cust_name = workflow.customer(doc)

    csat_doc = frappe.get_doc({
        "doctype": CSAT_DOCTYPE,
        "channel": "Zalo OA",
        "conversation": doc.name,
        "oa_id": doc.oa_id,
        "session_key": skey,
        "rating": score,
        "comment": clean_comment or None,
        "rated_at": now_datetime(),
        "resolved_at": doc.resolved_at,
        "assigned_agent": doc.assigned_to,
        "first_response_seconds": metrics.get("first_response_seconds"),
        "lead": cust_name if cust_type == LEAD else None,
        "contact": cust_name if cust_type == CONTACT else None,
        "recorded_by": user,
    })
    try:
        csat_doc.insert(ignore_permissions=True)
    except (frappe.DuplicateEntryError, frappe.UniqueValidationError):
        frappe.throw(_("CSAT has already been recorded for this support session."), frappe.ValidationError)

    reason_summary = f"{score}/5 ★" + (f" — {clean_comment}" if clean_comment else "")
    frappe.get_doc({
        "doctype": "DoubleT Conversation Event",
        "conversation": doc.name,
        "action": "CSAT recorded",
        "actor": user,
        "occurred_at": csat_doc.rated_at,
        "reason": reason_summary,
        "request_id": f"csat-{skey[:32]}",
        "request_hash": external_key("csat-event", skey, score, clean_comment),
    }).insert(ignore_permissions=True, ignore_if_duplicate=True)
    schedule_refresh(doc.name)
    return _serialize_csat(csat_doc)


@frappe.whitelist()
def get_csat(conversation=None):
    from doublet_crm import zalo_workflow as workflow

    _require_cc_user()
    doc = workflow.get_conversation(conversation)
    proj = csat_projection_for_conversations([doc]).get(doc.name) or {
        "csat": None,
        "csat_current_session": False,
        "csat_rating": None,
        "can_record_csat": False,
    }
    return proj


# ---------------------------------------------------------------------------
# X-21: Internal Notes & @mention Notifications (Zalo OA & Email)
# ---------------------------------------------------------------------------

MENTION_RE = re.compile(r"(?<![A-Za-z0-9._%+-])@([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|Administrator)\b", re.IGNORECASE)


def _mentionable_user_rows():
    candidates = set(frappe.get_all(
        "Has Role",
        filters={"parenttype": "User", "role": ["in", ["Sales User", "Sales Manager", "Administrator"]]},
        pluck="parent",
        distinct=True,
    )) | {"Administrator"}
    candidates.discard("Guest")
    if not candidates:
        return []
    users = frappe.get_all(
        "User",
        filters={"name": ["in", sorted(candidates)], "enabled": 1, "user_type": "System User"},
        fields=["name", "full_name"],
        order_by="full_name asc, name asc",
        page_length=0,
    )
    if not users:
        return []
    integration_users = set(frappe.get_all(
        "Has Role",
        filters={"parenttype": "User", "parent": ["in", [u.name for u in users]], "role": ["in", sorted(INTEGRATION_ROLES)]},
        pluck="parent",
    ))
    return [
        {"name": u.name, "full_name": u.full_name or u.name}
        for u in users
        if u.name not in integration_users and u.name != "Guest"
    ]


@frappe.whitelist()
def list_mentionable_users():
    _require_cc_user()
    return _mentionable_user_rows()


def _extract_mentioned_users(content, actor):
    eligible = _mentionable_user_rows()
    by_lower = {row["name"].lower(): row["name"] for row in eligible}
    mentioned = []
    seen = set()
    for match in MENTION_RE.finditer(content or ""):
        token = match.group(1).lower()
        canonical = by_lower.get(token)
        if canonical and canonical != actor and canonical not in seen:
            seen.add(canonical)
            mentioned.append(canonical)
    return mentioned


def _dispatch_mention_notifications(recipients, actor, doc_type, doc_name, link, content):
    if not recipients:
        return []
    actor_name = frappe.db.get_value("User", actor, "full_name") or actor
    subject = _("{0} mentioned you in an internal note").format(actor_name)
    preview = " ".join(str(content or "").split())[:200]
    notified = []
    for recipient in recipients:
        if recipient == actor:
            continue
        # Anti-spam: avoid duplicate mention notification for the same note content & target.
        if frappe.db.exists("Notification Log", {
            "for_user": recipient,
            "from_user": actor,
            "type": "Mention",
            "document_type": doc_type,
            "document_name": doc_name,
            "subject": subject,
            "email_content": preview,
        }):
            continue
        frappe.get_doc({
            "doctype": "Notification Log",
            "subject": subject,
            "email_content": preview,
            "for_user": recipient,
            "from_user": actor,
            "type": "Mention",
            "document_type": doc_type,
            "document_name": doc_name,
            "link": link,
        }).insert(ignore_permissions=True)
        notified.append(recipient)
    return notified


@frappe.whitelist(methods=["POST"])
def save_internal_note(channel=None, target_id=None, content=None, request_id=None):
    user, _is_mgr = _require_cc_user()
    ch = str(channel or "").strip().lower()
    if ch not in {"zalo", "email"}:
        frappe.throw(_("Channel must be zalo or email."), frappe.ValidationError)
    clean_content = _required_text(content, _("Internal note"), 10000)
    req_id = (
        _required_text(request_id, _("Request ID"), 140).strip()
        if request_id is not None else frappe.generate_hash(length=32)
    )
    mentioned = _extract_mentioned_users(clean_content, user)

    if ch == "zalo":
        from doublet_crm import zalo_workflow as workflow

        doc = workflow.get_conversation(target_id, for_update=True)
        note_ext_id = "internal-note-" + external_key(doc.name, req_id)
        msg_name = external_key(SOURCE, doc.oa_id, note_ext_id)
        if frappe.db.exists(MESSAGE, msg_name):
            existing = frappe.get_doc(MESSAGE, msg_name, for_update=True)
            if (
                existing.conversation != doc.name
                or not cint(existing.get("is_internal_note"))
                or existing.owner != user
                or existing.content != clean_content
            ):
                frappe.throw(_("This request ID was already used for another internal note."), frappe.ValidationError)
            return {
                "name": existing.name,
                "direction": existing.direction,
                "content": existing.content,
                "sent_at": existing.sent_at,
                "is_simulated": 0,
                "is_auto_reply": 0,
                "is_internal_note": 1,
                "mentioned_users": frappe.parse_json(existing.get("mentioned_users") or "[]") or [],
                "owner": existing.owner,
                "author_name": frappe.db.get_value("User", existing.owner, "full_name") or existing.owner,
            }

        msg = frappe.get_doc({
            "doctype": MESSAGE,
            "conversation": doc.name,
            "source": SOURCE,
            "oa_id": doc.oa_id,
            "external_message_id": note_ext_id,
            "direction": "outbound",
            "content": clean_content,
            "sent_at": now_datetime(),
            "is_simulated": 0,
            "is_auto_reply": 0,
            "is_internal_note": 1,
            "mentioned_users": json.dumps(mentioned),
        })
        msg.insert(ignore_permissions=True, ignore_if_duplicate=True)
        _dispatch_mention_notifications(
            mentioned,
            user,
            CONVERSATION,
            doc.name,
            f"/doublet-crm/contact-center/inbox?conversation={doc.name}",
            clean_content,
        )
        schedule_refresh(doc.name)
        return {
            "name": msg.name,
            "direction": msg.direction,
            "content": msg.content,
            "sent_at": msg.sent_at,
            "is_simulated": 0,
            "is_auto_reply": 0,
            "is_internal_note": 1,
            "mentioned_users": mentioned,
            "owner": msg.owner,
            "author_name": frappe.db.get_value("User", msg.owner, "full_name") or msg.owner,
        }

    from doublet_crm import email_inbox
    from doublet_crm.email_inbound import COMM, STATE, THREAD

    principal = email_inbox._principal()
    queues = email_inbox._queue_accounts(*principal)
    root = email_inbox._root(_required_text(target_id, _("Email thread"), 140), principal, queues, for_update=True)
    message_id = f"<internal-note-{external_key(root.name, req_id)}@doublet.local>"
    existing_name = frappe.db.get_value(
        COMM,
        {"message_id": message_id, THREAD: root.name, "communication_type": "Comment"},
        "name",
    )
    if existing_name:
        existing = frappe.get_doc(COMM, existing_name, for_update=True)
        if existing.owner != user:
            frappe.throw(_("This request ID was already used for another internal note."), frappe.ValidationError)
        return email_inbox._message(existing)

    full_name = frappe.db.get_value("User", user, "full_name") or user
    note_doc = frappe.get_doc({
        "doctype": COMM,
        "communication_type": "Comment",
        "comment_type": "Comment",
        "communication_medium": "Email",
        "sent_or_received": "",
        "subject": _("Internal Note"),
        "content": escape(clean_content).replace("\n", "<br>"),
        "sender": user,
        "sender_full_name": full_name,
        "email_account": root.email_account,
        "reference_doctype": root.reference_doctype,
        "reference_name": root.reference_name,
        "communication_date": now_datetime(),
        "message_id": message_id,
        STATE: root.get(STATE),
        THREAD: root.name,
    })
    note_doc.insert(ignore_permissions=True)
    _dispatch_mention_notifications(
        mentioned,
        user,
        COMM,
        root.name,
        f"/doublet-crm/contact-center/inbox?channel=email&thread={root.name}",
        clean_content,
    )
    return email_inbox._message(note_doc)
