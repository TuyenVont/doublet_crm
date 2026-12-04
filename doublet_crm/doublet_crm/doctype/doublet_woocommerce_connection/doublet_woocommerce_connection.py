from secrets import token_hex
from urllib.parse import urlsplit, urlunsplit

import frappe
from frappe import _
from frappe.model.document import Document


def normalize_store_url(value):
    value = (value or "").strip()
    if not value or len(value) > 500:
        frappe.throw(_("Store URL is required and cannot exceed 500 characters."), frappe.ValidationError)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        frappe.throw(_("Store URL is invalid."), frappe.ValidationError)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        frappe.throw(_("Store URL must be an absolute HTTP or HTTPS URL."), frappe.ValidationError)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        frappe.throw(_("Store URL cannot contain credentials, a query, or a fragment."), frappe.ValidationError)
    hostname = parsed.hostname.lower().rstrip(".")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    default_port = (parsed.scheme.lower() == "http" and port == 80) or (
        parsed.scheme.lower() == "https" and port == 443
    )
    netloc = hostname if port is None or default_port else f"{hostname}:{port}"
    path = parsed.path.rstrip("/")
    return urlunsplit((parsed.scheme.lower(), netloc, path, "", ""))


def normalize_delivery_base_url(value):
    value = (value or "").strip()
    if not value:
        return None
    if len(value) > 500:
        frappe.throw(_("Delivery Base URL cannot exceed 500 characters."), frappe.ValidationError)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        frappe.throw(_("Delivery Base URL is invalid."), frappe.ValidationError)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        frappe.throw(_("Delivery Base URL must be an absolute HTTP or HTTPS origin."), frappe.ValidationError)
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in {"", "/"}:
        frappe.throw(_("Delivery Base URL must be an origin without credentials, path, query, or fragment."), frappe.ValidationError)
    site = getattr(frappe.local, "site", "") or ""
    approved_qa = site.startswith(("qa-", "baseline-qa-", "test-"))
    if parsed.scheme == "http" and not approved_qa:
        frappe.throw(_("Delivery Base URL must use HTTPS outside an approved QA site."), frappe.ValidationError)
    hostname = parsed.hostname.lower().rstrip(".")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    default_port = (parsed.scheme == "http" and port == 80) or (parsed.scheme == "https" and port == 443)
    netloc = hostname if port is None or default_port else f"{hostname}:{port}"
    return urlunsplit((parsed.scheme, netloc, "", "", ""))


def normalize_rest_base_url(value):
    """Validate a transport origin without turning it into a general URL fetcher."""
    value = (value or "").strip()
    if not value:
        return None
    if len(value) > 500:
        frappe.throw(_("REST Transport Base URL cannot exceed 500 characters."), frappe.ValidationError)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        frappe.throw(_("REST Transport Base URL is invalid."), frappe.ValidationError)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        frappe.throw(_("REST Transport Base URL must be an absolute HTTP or HTTPS origin."), frappe.ValidationError)
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in {"", "/"}:
        frappe.throw(_("REST Transport Base URL must be an origin without credentials, path, query, or fragment."), frappe.ValidationError)
    site = getattr(frappe.local, "site", "") or ""
    approved_qa = site.startswith(("qa-", "baseline-qa-", "test-"))
    if parsed.scheme == "http" and not approved_qa:
        frappe.throw(_("REST Transport Base URL must use HTTPS outside an approved QA site."), frappe.ValidationError)
    hostname = parsed.hostname.lower().rstrip(".")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    default_port = (parsed.scheme == "http" and port == 80) or (parsed.scheme == "https" and port == 443)
    netloc = hostname if port is None or default_port else f"{hostname}:{port}"
    return urlunsplit((parsed.scheme, netloc, "", "", ""))


class DoubleTWooCommerceConnection(Document):
    def before_naming(self):
        # Override both a submitted connection_key and a submitted document name.
        self.connection_key = token_hex(16)
        self.name = self.connection_key

    def autoname(self):
        # Never accept a caller-controlled identity namespace, including through
        # generic Frappe create APIs.
        self.connection_key = self.connection_key or token_hex(16)
        self.name = self.connection_key

    @staticmethod
    def _is_masked_password(value):
        return isinstance(value, str) and value and not value.strip("*")

    def has_webhook_secret(self):
        value = self.get("webhook_secret")
        if value and not self._is_masked_password(value):
            return True
        if self.is_new():
            return False
        return bool(self.get_password("webhook_secret", raise_exception=False))

    def validate(self):
        self.connection_name = (self.connection_name or "").strip()
        if not self.connection_name or len(self.connection_name) > 140:
            frappe.throw(_("Connection Name is required and cannot exceed 140 characters."), frappe.ValidationError)
        self.store_url = normalize_store_url(self.store_url)
        self.delivery_base_url = normalize_delivery_base_url(self.delivery_base_url)
        self.rest_base_url = normalize_rest_base_url(self.rest_base_url)
        site = getattr(frappe.local, "site", "") or ""
        if self.rest_base_url and not site.startswith(("qa-", "baseline-qa-", "test-")):
            if urlsplit(self.rest_base_url).hostname != urlsplit(self.store_url).hostname:
                frappe.throw(_("REST transport host must match Store URL outside an approved QA site."), frappe.ValidationError)
        previous = self.get_doc_before_save()
        if not previous and any(self.get(field) for field in ("webhook_verified_at", "last_delivery_at", "last_delivery_status", "last_delivery_error", "rest_probe_at", "rest_probe_status", "rest_probe_error")):
            frappe.throw(_("Delivery and REST evidence cannot be supplied on creation."), frappe.PermissionError)
        if previous:
            if previous.connection_key != self.connection_key or self.connection_key != self.name:
                frappe.throw(_("Connection identity cannot be changed."), frappe.ValidationError)
            if previous.store_url != self.store_url:
                frappe.throw(
                    _("Store URL is immutable. Disable this connection and create a new one for another store."),
                    frappe.ValidationError,
                )
        elif self.connection_key != self.name:
            frappe.throw(_("Connection identity is invalid."), frappe.ValidationError)

        password = self.get("webhook_secret")
        if password and not self._is_masked_password(password) and not 16 <= len(password) <= 255:
            frappe.throw(_("Webhook Secret must contain 16 to 255 characters."), frappe.ValidationError)
        if self.enabled and not self.has_webhook_secret():
            frappe.throw(_("Configure a Webhook Secret before enabling this connection."), frappe.ValidationError)
        if self.enabled:
            self.validate_runtime_users()
        evidence_reset = previous and (
            previous.delivery_base_url != self.delivery_base_url
            or (previous.enabled and not self.enabled)
            or (password and not self._is_masked_password(password))
        )
        if evidence_reset:
            self.webhook_verified_at = None
            self.last_delivery_at = None
            self.last_delivery_status = None
            self.last_delivery_error = None
        if previous and any(
            self.get(field) != previous.get(field)
            for field in ("last_delivery_at", "last_delivery_status", "last_delivery_error", "webhook_verified_at")
        ) and not evidence_reset and not self.flags.allow_delivery_evidence_write:
            frappe.throw(_("Delivery verification evidence is managed only by verified webhook processing."), frappe.PermissionError)

        if previous and any(self.get(field) != previous.get(field) for field in
                            ("rest_probe_at", "rest_probe_status", "rest_probe_error")):
            frappe.throw(_("REST probe evidence is server managed."), frappe.PermissionError)
        rest_key = self.get("rest_consumer_key")
        rest_secret = self.get("rest_consumer_secret")
        if previous and (previous.rest_base_url != self.rest_base_url or
                         any(value and not self._is_masked_password(value) for value in (rest_key, rest_secret))):
            self.rest_probe_at = None
            self.rest_probe_status = None
            self.rest_probe_error = None
        for value, label in ((rest_key, _("REST Consumer Key")), (rest_secret, _("REST Consumer Secret"))):
            if value and not self._is_masked_password(value) and not 8 <= len(value) <= 255:
                frappe.throw(_("{0} must contain 8 to 255 characters.").format(label), frappe.ValidationError)

    def has_rest_credentials(self):
        return bool(
            self.get_password("rest_consumer_key", raise_exception=False)
            and self.get_password("rest_consumer_secret", raise_exception=False)
        )

    def validate_runtime_users(self):
        self._validate_user(self.default_owner, _("Default CRM Owner"))
        self._validate_user(self.execution_user, _("Integration Execution User"))
        if self.execution_user in {"Administrator", "Guest"}:
            frappe.throw(_("Execution User must be a dedicated non-Administrator account."), frappe.ValidationError)
        roles = set(frappe.get_roles(self.execution_user))
        if "WooCommerce Integration" not in roles or not roles.intersection({"Sales User", "Sales Manager"}):
            frappe.throw(
                _("Execution User requires WooCommerce Integration and Sales User or Sales Manager roles."),
                frappe.ValidationError,
            )

    @staticmethod
    def _validate_user(user, label):
        if not user:
            frappe.throw(_("{0} is required before enabling this connection.").format(label), frappe.ValidationError)
        enabled, user_type = frappe.db.get_value("User", user, ["enabled", "user_type"]) or (0, None)
        if not enabled or user_type != "System User":
            frappe.throw(_("{0} must be an active System User.").format(label), frappe.ValidationError)

    def on_trash(self):
        frappe.throw(
            _("WooCommerce connections cannot be deleted because their identity namespace is durable. Disable the connection instead."),
            frappe.ValidationError,
        )
