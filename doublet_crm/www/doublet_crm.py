import frappe
from frappe.translate import get_messages_for_boot

from doublet_crm.currency import get_boot_currency_context

no_cache = 1


def get_whatsapp_feature_state():
    if not frappe.db.exists("DocType", "WhatsApp Settings"):
        return {"whatsapp_installed": False, "whatsapp_enabled": False}

    default_outgoing = frappe.get_cached_value(
        "WhatsApp Settings", "WhatsApp Settings", "default_outgoing_account"
    )
    enabled = bool(
        default_outgoing
        and frappe.get_cached_value("WhatsApp Account", default_outgoing, "status") == "Active"
    )
    return {"whatsapp_installed": True, "whatsapp_enabled": enabled}


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/doublet-crm"
        raise frappe.Redirect

    context.no_cache = 1
    context.boot = get_boot()
    return context


def _can_read_optional_doctype(doctype):
    return bool(frappe.db.exists("DocType", doctype, cache=True) and frappe.has_permission(doctype, "read"))


def get_doublet_crm_settings():
    timestamp_format = frappe.conf.get(
        "doublet_crm_timeline_timestamp_format", "Relative"
    )
    if timestamp_format not in {"Relative", "Exact"}:
        timestamp_format = "Relative"

    sort_order = frappe.conf.get(
        "doublet_crm_timeline_sort_order", "Oldest First"
    )
    if sort_order not in {"Oldest First", "Newest First"}:
        sort_order = "Oldest First"

    brand_logo = (
        frappe.conf.get("doublet_crm_brand_logo")
        or frappe.db.get_single_value("Website Settings", "app_logo", cache=True)
        or frappe.db.get_single_value("Navbar Settings", "app_logo", cache=True)
    )
    favicon = (
        frappe.conf.get("doublet_crm_favicon")
        or frappe.db.get_single_value("Website Settings", "favicon", cache=True)
        or "/assets/frappe/images/frappe-favicon.svg"
    )

    return {
        "brand_name": frappe.conf.get(
            "doublet_crm_brand_name", "DoubleT CRM"
        ),
        "brand_logo": brand_logo,
        "favicon": favicon,
        "crm_timeline_timestamp_format": timestamp_format,
        "crm_timeline_sort_order": sort_order,
        "frappe_crm_installed": "crm" in frappe.get_installed_apps(),
        "can_read_crm_form_scripts": _can_read_optional_doctype("CRM Form Script"),
        "can_read_crm_view_settings": _can_read_optional_doctype("CRM View Settings"),
        **get_whatsapp_feature_state(),
    }


def get_boot():
    currency_ctx = get_boot_currency_context()
    return frappe._dict(
        {
            "frappe_version": frappe.__version__,
            "site_name": frappe.local.site,
            "socketio_port": frappe.conf.get("socketio_port"),
            "user": frappe.session.user,
            "lang": getattr(frappe.local, "lang", None) or frappe.db.get_default("lang") or "en",
            "csrf_token": frappe.sessions.get_csrf_token(),
            "translated_messages": get_messages_for_boot(),
            "currency": currency_ctx,
            "exchange_rates": currency_ctx["exchange_rates"],
            "doublet_crm_settings": get_doublet_crm_settings(),
        }
    )
