"""Send an ID-free invalidation after Zalo conversation changes commit."""

import frappe
from frappe.realtime import get_user_room

from doublet_crm.permissions import CALL_MANAGER_ROLES
from doublet_crm.zalo_oa import CONVERSATION, MESSAGE, SOURCE

EVENT = "doublet_zalo_changed"


def schedule_refresh(conversation, previous_assignee=None):
    pending = getattr(frappe.local, "_doublet_zalo_refresh", None)
    if pending is None:
        pending = frappe.local._doublet_zalo_refresh = {}
        frappe.db.after_commit.add(_flush)
        frappe.db.after_rollback.add(_clear)
    previous = pending.setdefault(conversation, set())
    if previous_assignee:
        previous.add(previous_assignee)


def _clear():
    frappe.local._doublet_zalo_refresh = None


def _flush():
    pending = frappe.local._doublet_zalo_refresh
    _clear()
    managers = set(frappe.get_all(
        "Has Role",
        filters={"parenttype": "User", "role": ["in", sorted(CALL_MANAGER_ROLES)]},
        pluck="parent",
    )) | {"Administrator"}
    recipients = set()
    for name, previous in pending.items():
        try:
            conversation = frappe.get_doc(CONVERSATION, name)
        except frappe.DoesNotExistError:
            continue
        if conversation.source != SOURCE:
            continue
        recipients.update(previous)
        eligible = managers | {conversation.assigned_to}
        recipients.update(
            user for user in eligible - {None, "", "Guest"}
            if user not in recipients
            and frappe.has_permission(CONVERSATION, "read", doc=conversation, user=user)
            and frappe.has_permission(MESSAGE, "read", user=user)
        )
    if not recipients:
        return
    for user in frappe.get_all(
        "User",
        filters={"name": ["in", sorted(recipients)], "enabled": 1, "user_type": "System User"},
        pluck="name",
    ):
        # Former assignees need the same signal to discard a thread they can no
        # longer fetch. An empty payload also covers a transfer racing delivery.
        frappe.publish_realtime(EVENT, message={}, room=get_user_room(user))
