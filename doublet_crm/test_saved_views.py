import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.saved_views import (
	delete_saved_view,
	list_saved_views,
	save_saved_view,
	set_default_saved_view,
)
from doublet_crm.doublet_crm.doctype.doublet_saved_view.doublet_saved_view import slugify_view_name


class TestSavedViews(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.unique = frappe.generate_hash(length=8).lower()
		self.sales_manager = self._make_user(f"sv-mgr-{self.unique}@example.com", "Sales Manager")
		self.sales_user_1 = self._make_user(f"sv-s1-{self.unique}@example.com", "Sales User")
		self.sales_user_2 = self._make_user(f"sv-s2-{self.unique}@example.com", "Sales User")

	def tearDown(self):
		frappe.set_user("Administrator")

	def _make_user(self, email: str, role: str) -> str:
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": email.split("@")[0],
					"enabled": 1,
					"send_welcome_email": 0,
				}
			).insert(ignore_permissions=True)
			user.add_roles(role)
		return email

	def test_guest_blocked(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_saved_views("DoubleT Lead")
		with self.assertRaises(frappe.PermissionError):
			save_saved_view("DoubleT Lead", "Guest View")

	def test_vietnamese_slug_no_collision_and_default_priority(self):
		self.assertNotEqual(slugify_view_name("Khách mới"), slugify_view_name("Khách cũ"))
		self.assertNotEqual(slugify_view_name("Khách mới"), slugify_view_name("Khach moi"))

		frappe.set_user(self.sales_manager)
		shared = save_saved_view(
			doctype_name="DoubleT Lead",
			view_name=f"Khách cũ {self.unique}",
			filters={"status": "New", "unknown_field": "ignored"},
			scope="Shared",
			is_default=1,
		)
		self.assertEqual(shared["filters"], {"status": "New"})

		frappe.set_user(self.sales_user_1)
		# Sales User cannot create Shared view
		with self.assertRaises(frappe.PermissionError):
			save_saved_view("DoubleT Lead", f"Shared Attempt {self.unique}", scope="Shared")

		# Sales User creates Personal default view with Vietnamese name
		personal_1 = save_saved_view(
			doctype_name="DoubleT Lead",
			view_name=f"Khách mới {self.unique}",
			filters={"tag": "VIP"},
			scope="Personal",
			is_default=1,
		)
		personal_2 = save_saved_view(
			doctype_name="DoubleT Lead",
			view_name=f"Khách cũ {self.unique}",
			filters={"status": "Qualified"},
			scope="Personal",
			is_default=0,
		)
		self.assertNotEqual(personal_1["view_key"], personal_2["view_key"])

		# Prioritizes Personal default over Shared default
		listed = list_saved_views("DoubleT Lead")
		self.assertEqual(listed["default_view"]["name"], personal_1["name"])

		# Switch default to personal_2
		set_default_saved_view(personal_2["name"])
		listed_after = list_saved_views("DoubleT Lead")
		self.assertEqual(listed_after["default_view"]["name"], personal_2["name"])

		# Sales User 2 cannot edit or delete Sales User 1's Personal view
		frappe.set_user(self.sales_user_2)
		with self.assertRaises(frappe.PermissionError):
			save_saved_view("DoubleT Lead", "Hijack", name=personal_1["name"])
		with self.assertRaises(frappe.PermissionError):
			delete_saved_view(personal_1["name"])
		# Sales User 2 sees Shared default when they have no Personal default
		listed_s2 = list_saved_views("DoubleT Lead")
		self.assertEqual(listed_s2["default_view"]["name"], shared["name"])
