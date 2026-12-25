import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.public_lead_form import submit_public_lead


class TestPublicLeadForm(FrappeTestCase):
	def setUp(self):
		self.suffix = frappe.generate_hash(length=6)
		self.phone = f"09{int(self.suffix, 16) % 100000000:08d}"
		self.email = f"public_{self.suffix}@example.com"
		self.created_leads = []

	def tearDown(self):
		frappe.set_user("Administrator")
		for name in self.created_leads:
			if frappe.db.exists("DoubleT Lead", name):
				frappe.delete_doc("DoubleT Lead", name, ignore_permissions=True, force=True)

	def _track(self, phone=None, email=None):
		rows = frappe.get_all(
			"DoubleT Lead",
			filters={"phone": phone} if phone else {"email": email},
			pluck="name",
		)
		self.created_leads.extend(r for r in rows if r not in self.created_leads)
		return rows

	def test_guest_submit_creates_lead_with_utm_and_consent(self):
		frappe.set_user("Guest")
		res = submit_public_lead(
			full_name=f"Nguyễn Văn Test {self.suffix}",
			phone=f"+84 {self.phone[1:]}",
			email=self.email.upper(),
			company_name="Công ty Demo KLTN",
			notes="Cần tư vấn gói CRM doanh nghiệp",
			consent="1",
			utm_source="FaceBook",
			utm_medium="CPC",
			utm_campaign="Demo_KLTN",
			utm_content="banner_top",
			utm_term="crm vietnam",
			source="website",
		)
		self.assertTrue(res["ok"])
		self.assertEqual(res["status"], "created")
		# Must NOT leak internal Lead ID or owner to Guest
		self.assertNotIn("name", res)
		self.assertNotIn("lead_owner", res)

		frappe.set_user("Administrator")
		names = self._track(phone=self.phone)
		self.assertEqual(len(names), 1)
		doc = frappe.get_doc("DoubleT Lead", names[0])
		self.assertEqual(doc.phone, self.phone)
		self.assertEqual(doc.email, self.email)
		self.assertEqual(doc.company_name, "Công ty Demo KLTN")
		self.assertEqual(doc.utm_source, "facebook")
		self.assertEqual(doc.utm_medium, "cpc")
		self.assertEqual(doc.utm_campaign, "demo_kltn")
		self.assertEqual(doc.utm_content, "banner_top")
		self.assertEqual(doc.utm_term, "crm vietnam")
		self.assertEqual(doc.status, "NEW")
		self.assertIn("NĐ 13/2023/NĐ-CP", doc.notes)
		if frappe.db.exists("DoubleT Lead Source", "Website"):
			self.assertEqual(doc.source, "Website")

	def test_guest_submit_validation_errors(self):
		frappe.set_user("Guest")
		# Missing full name
		with self.assertRaises(frappe.ValidationError):
			submit_public_lead(full_name="", phone=self.phone, consent="1")
		# Missing phone
		with self.assertRaises(frappe.ValidationError):
			submit_public_lead(full_name="Trần Thị B", phone="", consent="1")
		# Invalid phone
		with self.assertRaises(frappe.ValidationError):
			submit_public_lead(full_name="Trần Thị B", phone="123", consent="1")
		# Invalid email
		with self.assertRaises(frappe.ValidationError):
			submit_public_lead(full_name="Trần Thị B", phone=self.phone, email="not-an-email", consent="1")
		# Missing NĐ 13/2023 consent
		with self.assertRaises(frappe.ValidationError):
			submit_public_lead(full_name="Trần Thị B", phone=self.phone, consent="0")

	def test_duplicate_control_and_no_data_leak(self):
		frappe.set_user("Guest")
		first = submit_public_lead(
			full_name="Lê Minh C",
			phone=self.phone,
			email=self.email,
			consent="1",
		)
		self.assertEqual(first["status"], "created")

		# Repeat submit with +84 formatted same phone
		dup_phone = submit_public_lead(
			full_name="Người Khác",
			phone=f"+84{self.phone[1:]}",
			email="other@example.com",
			consent="1",
		)
		self.assertTrue(dup_phone["ok"])
		self.assertEqual(dup_phone["status"], "duplicate")
		self.assertNotIn("name", dup_phone)
		self.assertNotIn("Lê Minh C", dup_phone["message"])

		# Repeat submit with same email
		dup_email = submit_public_lead(
			full_name="Người Khác 2",
			phone="0999888777",
			email=self.email.upper(),
			consent="1",
		)
		self.assertTrue(dup_email["ok"])
		self.assertEqual(dup_email["status"], "duplicate")

		frappe.set_user("Administrator")
		names = self._track(phone=self.phone)
		self.assertEqual(len(names), 1)
		# Verify default UTM fallback when URL params are absent
		doc = frappe.get_doc("DoubleT Lead", names[0])
		self.assertEqual(doc.utm_source, "direct")
		self.assertEqual(doc.utm_medium, "web_form")

	def test_honeypot_ignores_bot_submission(self):
		frappe.set_user("Guest")
		res = submit_public_lead(
			full_name="Spam Bot",
			phone=self.phone,
			consent="1",
			website_url="https://spam.example.com",
		)
		self.assertTrue(res["ok"])
		self.assertEqual(res["status"], "received")

		frappe.set_user("Administrator")
		self.assertEqual(len(self._track(phone=self.phone)), 0)
