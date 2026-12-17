import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api import notifications as api


class TestNotificationsAPI(FrappeTestCase):
    def setUp(self):
        self.previous_user = frappe.session.user
        frappe.set_user("Administrator")
        self.tag = frappe.generate_hash(length=8)
        self.sales1 = self._create_user("NotifSales1", ["Sales User"])
        self.sales2 = self._create_user("NotifSales2", ["Sales User"])

    def tearDown(self):
        frappe.set_user(self.previous_user)

    def _create_user(self, label, roles):
        user = frappe.get_doc({
            "doctype": "User",
            "email": f"{label}-{self.tag}-{frappe.generate_hash(length=4)}@example.com",
            "first_name": label,
            "send_welcome_email": 0,
        }).insert(ignore_permissions=True)
        user.add_roles(*roles)
        return user.name

    def _insert_notif(self, for_user, subject, *, email_content="Alert body", doc_type=None, doc_name=None, link=None, read=0):
        doc = frappe.get_doc({
            "doctype": "Notification Log",
            "for_user": for_user,
            "from_user": "Administrator",
            "subject": subject,
            "email_content": email_content,
            "type": "Alert",
            "document_type": doc_type,
            "document_name": doc_name,
            "link": link,
            "read": read,
        }).insert(ignore_permissions=True)
        return doc.name

    def test_guest_is_rejected_with_permission_error(self):
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            api.get_notifications()
        with self.assertRaises(frappe.PermissionError):
            api.mark_notification_read("NOTIF-DOES-NOT-EXIST")
        with self.assertRaises(frappe.PermissionError):
            api.mark_all_notifications_read()

    def test_user_isolation_mark_read_and_mark_all_read(self):
        n1_a = self._insert_notif(
            self.sales1,
            "[SLA Breached] Zalo OA conversation",
            email_content="<script>alert(1)</script><p>Needs reply</p>",
            doc_type="DoubleT Conversation",
            doc_name="conv-123",
            link="/doublet-crm/contact-center/inbox?conversation=conv-123",
        )
        n1_b = self._insert_notif(
            self.sales1,
            "Reminder: Follow up",
            doc_type="DoubleT Task",
            doc_name="task-1",
        )
        n2_a = self._insert_notif(
            self.sales2,
            "Private sales2 alert",
            doc_type="DoubleT Conversation",
            doc_name="conv-999",
        )

        # sales1 only sees own notifications, XSS script stripped, Zalo route resolved
        frappe.set_user(self.sales1)
        res1 = api.get_notifications()
        self.assertEqual(res1["unread_count"], 2)
        names1 = [item["name"] for item in res1["items"]]
        self.assertEqual(set(names1), {n1_a, n1_b})
        self.assertNotIn(n2_a, names1)

        zalo_item = next(item for item in res1["items"] if item["name"] == n1_a)
        self.assertEqual(zalo_item["channel"], "zalo")
        self.assertEqual(zalo_item["conversation"], "conv-123")
        self.assertEqual(zalo_item["link"], "/doublet-crm/contact-center/inbox?conversation=conv-123")
        self.assertNotIn("<script>", zalo_item["email_content_html"])
        self.assertIn("Needs reply", zalo_item["email_content"])

        # sales1 cannot mark sales2's notification as read
        with self.assertRaises(frappe.PermissionError):
            api.mark_notification_read(n2_a)

        # sales1 marks one read -> unread_count becomes 1, sales2 untouched
        marked = api.mark_notification_read(n1_a)
        self.assertEqual(marked["read"], 1)
        self.assertEqual(marked["unread_count"], 1)

        # sales1 marks all read -> unread_count becomes 0, sales2 still unread=1
        all_done = api.mark_all_notifications_read()
        self.assertEqual(all_done["unread_count"], 0)
        self.assertEqual(api.get_notifications()["unread_count"], 0)

        frappe.set_user(self.sales2)
        res2 = api.get_notifications()
        self.assertEqual(res2["unread_count"], 1)
        self.assertEqual([item["name"] for item in res2["items"]], [n2_a])
