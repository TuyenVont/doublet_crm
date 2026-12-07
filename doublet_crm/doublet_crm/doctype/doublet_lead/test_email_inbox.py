from email import message_from_string
from email.message import EmailMessage
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.email.receive import InboundMail
from frappe.tests.utils import FrappeTestCase

from doublet_crm import email_inbound as inbound
from doublet_crm import email_inbox as api


class TestEmailInbox(FrappeTestCase):
    def setUp(self):
        self.tag = frappe.generate_hash(length=10)
        self.mailbox_address = f"inbox-{self.tag}@example.com"
        self.customer = f"customer-{self.tag}@example.net"
        self.account = frappe.get_doc({
            "doctype": "Email Account", "name": f"B16-{self.tag}", "email_account_name": f"B16-{self.tag}",
            "email_id": self.mailbox_address, "enable_incoming": 1, "enable_outgoing": 1, "use_imap": 1,
            "append_to": "Communication", "smtp_server": "localhost",
        }).db_insert()
        self.account = frappe.get_doc("Email Account", f"B16-{self.tag}")
        self.addCleanup(frappe.set_user, "Administrator")
        self.config = patch.dict(frappe.conf, {"doublet_email_inbox_accounts": {self.account.name: "Administrator"}})
        self.config.start()
        self.addCleanup(self.config.stop)
        self.jobs = self.enterContext(patch("frappe.enqueue"))

    def inbound(self, sender=None, subject="Price question", message_id=None, parent=None, references=None, extra=None):
        message = EmailMessage()
        message["From"] = f"Example Buyer <{sender or self.customer}>"
        message["To"] = self.mailbox_address
        message["Subject"] = subject
        if message_id is not False:
            message["Message-ID"] = f"<{message_id or uuid4().hex + '@example.net'}>"
        if parent:
            message["In-Reply-To"] = f"<{parent}>"
        if references:
            message["References"] = " ".join(f"<{value}>" for value in references)
        for key, value in (extra or {}).items():
            message[key] = value
        message.set_content("Please send the price.")
        return inbound.InboxInboundMail(InboundMail(message.as_bytes(), self.account, uid="101")).process()

    def associate(self, doc):
        inbound.process_inbound(doc.name)
        return doc.reload()

    def create_record(self, doctype, owner=None):
        values = {"first_name": "Example Buyer", "email": self.customer}
        if owner:
            values["lead_owner" if doctype == inbound.LEAD else "contact_owner"] = owner
        return frappe.get_doc({"doctype": doctype, **values}).insert()

    def create_user(self, role, label, queue=False):
        user = frappe.get_doc({
            "doctype": "User", "email": f"{label}-{self.tag}@example.com", "first_name": label,
            "send_welcome_email": 0, "roles": [{"role": role}],
        })
        if queue:
            user.append("user_emails", {"email_account": self.account.name})
        return user.insert(ignore_permissions=True).name

    def test_new_sender_creates_one_lead_and_enqueues_after_commit(self):
        doc = self.inbound(sender=self.customer.upper())
        job = self.jobs.call_args
        self.assertEqual(job.args[0], "doublet_crm.email_inbound.process_inbound")
        self.assertTrue(job.kwargs["enqueue_after_commit"])
        self.assertEqual(job.kwargs["name"], doc.name)

        self.associate(doc)
        lead = frappe.get_doc(inbound.LEAD, doc.reference_name)
        self.assertEqual((lead.email, lead.source, lead.lead_owner), (self.customer, "Email", "Administrator"))
        self.assertEqual(doc.get(inbound.STATE), inbound.LINKED)
        self.assertEqual(api.list_threads(search=self.customer)["items"][0]["name"], doc.name)

    def test_existing_lead_contact_and_open_deal_keep_exact_reference(self):
        lead = self.create_record(inbound.LEAD)
        first = self.associate(self.inbound())
        self.assertEqual((first.reference_doctype, first.reference_name), (inbound.LEAD, lead.name))

        contact = self.create_record(inbound.CONTACT)
        frappe.db.set_value(inbound.LEAD, lead.name, {"converted_contact": contact.name, "status": "CONVERTED"})
        second = self.associate(self.inbound())
        self.assertEqual((second.reference_doctype, second.reference_name), (inbound.CONTACT, contact.name))

        stage = frappe.get_doc({
            "doctype": "DoubleT Deal Stage", "stage_name": f"Open {self.tag}", "stage_type": "OPEN", "sort_order": 10,
        }).insert()
        deal = frappe.get_doc({
            "doctype": inbound.DEAL, "deal_title": f"Deal {self.tag}", "stage": stage.name,
            "contact": contact.name, "deal_type": "PERSONAL", "source_lead": lead.name,
        }).insert()
        third = self.associate(self.inbound())
        self.assertEqual((third.reference_doctype, third.reference_name), (inbound.DEAL, deal.name))
        self.assertEqual(api.list_threads(reference_doctype=inbound.CONTACT, reference_name=contact.name)["items"][0]["name"], second.name)

    def test_repeated_delivery_and_worker_retry_keep_one_communication_and_lead(self):
        message_id = f"{self.tag}@example.net"
        original = self.inbound(message_id=message_id)
        copied = self.inbound(message_id=message_id)
        self.assertEqual(original.name, copied.name)
        self.associate(original)
        self.associate(original)
        other_message = self.associate(self.inbound())
        self.assertEqual(original.reference_name, other_message.reference_name)
        self.assertEqual(frappe.db.count(inbound.LEAD, {"email": self.customer}), 1)
        self.assertEqual(frappe.db.count(inbound.COMM, {"message_id": message_id}), 1)

        no_id = self.inbound(message_id=False)
        self.assertEqual(self.inbound(message_id=False).name, no_id.name)

    def test_automatic_bounce_and_spam_are_ignored(self):
        cases = [
            {"extra": {"Auto-Submitted": "auto-replied"}},
            {"extra": {"Return-Path": "<>"}},
            {"extra": {"X-Spam-Status": "Yes, score=10"}},
            {"subject": "Undeliverable: Price question"},
        ]
        for case in cases:
            with self.subTest(case=case):
                doc = self.associate(self.inbound(**case))
                self.assertEqual(doc.get(inbound.STATE), "Ignored")
                self.assertFalse(doc.reference_name)
        self.assertFalse(frappe.db.exists(inbound.LEAD, {"email": self.customer}))
        self.assertEqual(api.list_threads(search=self.customer)["items"], [])

    def test_unrelated_contact_and_lead_are_sent_to_review(self):
        self.create_record(inbound.LEAD)
        self.create_record(inbound.CONTACT)
        doc = self.associate(self.inbound())
        self.assertEqual(doc.get(inbound.STATE), inbound.REVIEW)
        self.assertFalse(doc.reference_doctype)
        self.assertFalse(doc.reference_name)
        self.assertEqual(api.list_threads(status=inbound.REVIEW)["items"][0]["name"], doc.name)

    def test_sales_owner_queue_member_manager_and_guest(self):
        owner = self.create_user("Sales User", "owner")
        outsider = self.create_user("Sales User", "outside")
        queue_member = self.create_user("Sales User", "queue", queue=True)
        manager = self.create_user("Sales Manager", "manager")
        self.create_record(inbound.LEAD, owner)
        linked = self.associate(self.inbound())
        self.create_record(inbound.CONTACT, owner)
        review = self.associate(self.inbound())
        for user, can_linked, can_review in [
            (owner, True, False), (outsider, False, False), (queue_member, False, True), (manager, True, True),
        ]:
            with self.subTest(user=user):
                frappe.set_user(user)
                result = api.list_threads(search=self.customer)
                self.assertEqual({item["name"] for item in result["items"]}, {
                    name for name, allowed in [(linked.name, can_linked), (review.name, can_review)] if allowed
                })
                for doc, allowed in [(linked, can_linked), (review, can_review)]:
                    if allowed:
                        self.assertTrue(api.get_thread(doc.name)["can_reply"])
                        sent = api.reply(doc.name, doc.name, "Reply", str(uuid4()))
                        self.assertEqual(frappe.db.get_value(inbound.COMM, sent["communication"], "owner"), user)
                    else:
                        with self.assertRaises(frappe.PermissionError):
                            api.get_thread(doc.name)
                        with self.assertRaises(frappe.PermissionError):
                            api.reply(doc.name, doc.name, "Reply", str(uuid4()))

        frappe.set_user("Guest")
        for method, arguments in [
            (api.list_threads, ()), (api.get_thread, (linked.name,)),
            (api.reply, (linked.name, linked.name, "No", str(uuid4()))),
        ]:
            with self.assertRaises(frappe.PermissionError):
                method(*arguments)

    def test_references_in_reply_to_subject_and_reply_mime_headers(self):
        original = self.inbound()
        by_reference = self.inbound(subject="Re: Price question", references=[original.message_id])
        # The child's job can reach the queue before the parent's.
        self.associate(by_reference)
        original.reload()
        direct = self.associate(self.inbound(subject="Re: Price question", parent=by_reference.message_id))
        by_subject = self.associate(self.inbound(subject="Re: Price question"))
        for message in (by_reference, direct, by_subject):
            self.assertEqual(message.get(inbound.THREAD), original.name)

        spoofed = self.associate(self.inbound(sender=f"other-{self.tag}@example.net", parent=original.message_id))
        self.assertNotEqual(spoofed.get(inbound.THREAD), original.name)
        self.assertNotEqual(spoofed.reference_name, original.reference_name)
        with self.assertRaises(frappe.PermissionError):
            api.reply(original.name, spoofed.name, "Cross-thread", str(uuid4()))

        token = str(uuid4())
        result = api.reply(original.name, by_reference.name, "Thanks", token)
        self.assertEqual(result, api.reply(original.name, by_reference.name, "Thanks", token))
        queued = frappe.db.get_value("Email Queue", {"communication": result["communication"]}, "message")
        mime = message_from_string(queued)
        self.assertEqual(mime["In-Reply-To"], f"<{by_reference.message_id}>")
        self.assertEqual(mime["References"], f"<{original.message_id}> <{by_reference.message_id}>")
        self.assertEqual(mime["Reply-To"], self.mailbox_address)
        thread = api.get_thread(original.name)
        self.assertEqual(len(thread["messages"]), 5)
        self.assertIn(result["communication"], {item["name"] for item in thread["messages"]})

    def test_minimal_header_and_subject_rules(self):
        message = EmailMessage()
        message["Auto-Submitted"] = "no"
        message["References"] = "<one@example.net> <two@example.net> <one@example.net>"
        self.assertEqual(inbound.header_metadata(message), {
            "automatic": False, "in_reply_to": [], "references": ["one@example.net", "two@example.net"],
        })
        self.assertEqual(inbound.subject_key(" Re: AW: PRICE   Inquiry "), "price inquiry")
