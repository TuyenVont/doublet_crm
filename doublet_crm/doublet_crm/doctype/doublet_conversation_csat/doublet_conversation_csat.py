import frappe
from frappe import _
from frappe.model.document import Document

CHANNELS = {"Zalo OA", "Email"}


class DoubleTConversationCSAT(Document):
    def validate(self):
        if self.channel not in CHANNELS:
            frappe.throw(_("Unsupported CSAT channel."), frappe.ValidationError)
        if not self.session_key or not str(self.session_key).strip():
            frappe.throw(_("CSAT session key is required."), frappe.ValidationError)
        if isinstance(self.rating, bool):
            frappe.throw(_("CSAT rating must be an integer between 1 and 5."), frappe.ValidationError)
        try:
            score = int(self.rating)
        except (TypeError, ValueError):
            frappe.throw(_("CSAT rating must be an integer between 1 and 5."), frappe.ValidationError)
        if score < 1 or score > 5 or str(self.rating).strip() != str(score):
            frappe.throw(_("CSAT rating must be between 1 and 5 stars."), frappe.ValidationError)
        self.rating = score
        comment = str(self.comment or "").strip()
        if len(comment) > 500:
            frappe.throw(_("CSAT comment cannot exceed 500 characters."), frappe.ValidationError)
        self.comment = comment or None
