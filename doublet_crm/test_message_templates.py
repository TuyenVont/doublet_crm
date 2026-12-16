import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.templates import (
	delete_email_template,
	delete_quick_reply,
	list_email_templates,
	list_quick_replies,
	render_email_template,
	render_quick_reply,
	save_email_template,
	save_quick_reply,
)


def _ensure_user(email, roles):
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
			}
		)
		user.insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	user.roles = []
	for role in roles:
		user.append("roles", {"role": role})
	user.save(ignore_permissions=True)
	return email


class TestMessageTemplates(FrappeTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.suffix = frappe.generate_hash(length=6).lower()
		self.sales_manager = _ensure_user(f"b16ext-sm-{self.suffix}@example.com", ["Sales Manager"])
		self.sales_a = _ensure_user(f"b16ext-sa-{self.suffix}@example.com", ["Sales User"])
		self.sales_b = _ensure_user(f"b16ext-sb-{self.suffix}@example.com", ["Sales User"])

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_quick_reply_empty_shortcut_normalized_to_none_and_validated(self):
		frappe.set_user(self.sales_manager)
		first = save_quick_reply(
			{
				"title": f"Greeting A {self.suffix}",
				"shortcut": "",
				"channel": "All",
				"category": "Greeting",
				"content": "Xin chao {{customer_name}}",
			}
		)
		second = save_quick_reply(
			{
				"title": f"Greeting B {self.suffix}",
				"shortcut": "   ",
				"channel": "Zalo OA",
				"category": "Greeting",
				"content": "Chao anh/chi {{customer_name}}",
			}
		)
		self.assertEqual(first["shortcut"], "")
		self.assertEqual(second["shortcut"], "")
		self.assertIsNone(frappe.db.get_value("DoubleT Quick Reply", first["name"], "shortcut"))
		self.assertIsNone(frappe.db.get_value("DoubleT Quick Reply", second["name"], "shortcut"))

		with self.assertRaises(frappe.ValidationError):
			save_quick_reply(
				{
					"title": f"Bad Shortcut {self.suffix}",
					"shortcut": "invalid space!",
					"content": "Hello",
				}
			)

		save_quick_reply(
			{
				"title": f"Price Reply {self.suffix}",
				"shortcut": f"/BaoGia-{self.suffix}",
				"channel": "Zalo OA",
				"content": "Gia du kien la...",
			}
		)
		with self.assertRaises(frappe.ValidationError):
			save_quick_reply(
				{
					"title": f"Dup Shortcut {self.suffix}",
					"shortcut": f"baogia-{self.suffix}",
					"channel": "Email",
					"content": "Duplicate shortcut",
				}
			)

	def test_rbac_manager_sales_user_and_guest(self):
		frappe.set_user(self.sales_manager)
		tpl = save_email_template(
			{
				"template_name": f"Quote Followup {self.suffix}",
				"category": "Follow-up",
				"subject": "Nhac bao gia {{quotation_name}}",
				"body": "Chao {{customer_name}}, tong gia tri {{quotation_total}}.",
				"is_active": 1,
			}
		)
		inactive_tpl = save_email_template(
			{
				"template_name": f"Inactive Quote {self.suffix}",
				"category": "Quotation",
				"subject": "An",
				"body": "Khong duoc dung",
				"is_active": 0,
			}
		)
		inactive_qr = save_quick_reply(
			{
				"title": f"Inactive QR {self.suffix}",
				"shortcut": f"off-{self.suffix}",
				"channel": "All",
				"content": "Tam tat",
				"is_active": 0,
			}
		)

		frappe.set_user(self.sales_a)
		listed_tpl = list_email_templates(active_only=0)
		tpl_names = {row["name"] for row in listed_tpl["items"]}
		self.assertIn(tpl["name"], tpl_names)
		self.assertNotIn(inactive_tpl["name"], tpl_names)
		self.assertFalse(listed_tpl["can_manage"])

		listed_qr = list_quick_replies(active_only=0)
		qr_names = {row["name"] for row in listed_qr["items"]}
		self.assertNotIn(inactive_qr["name"], qr_names)

		with self.assertRaises(frappe.PermissionError):
			render_email_template(inactive_tpl["name"])
		with self.assertRaises(frappe.PermissionError):
			render_quick_reply(inactive_qr["name"])
		with self.assertRaises(frappe.PermissionError):
			save_email_template({"template_name": "Hack", "subject": "S", "body": "B"})
		with self.assertRaises(frappe.PermissionError):
			delete_email_template(tpl["name"])
		with self.assertRaises(frappe.PermissionError):
			save_quick_reply({"title": "Hack", "content": "C"})
		with self.assertRaises(frappe.PermissionError):
			delete_quick_reply(inactive_qr["name"])

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			list_email_templates()
		with self.assertRaises(frappe.PermissionError):
			list_quick_replies()
		with self.assertRaises(frappe.PermissionError):
			render_email_template(tpl["name"])

	def test_safe_placeholder_rendering_and_permission_scoping(self):
		frappe.set_user("Administrator")
		company = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"Cong Ty B16 {self.suffix}",
				"email": f"company-{self.suffix}@example.com",
				"company_owner": self.sales_b,
			}
		).insert(ignore_permissions=True)
		contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": "Lan",
				"last_name": "Nguyen",
				"email": f"lan-{self.suffix}@example.com",
				"company": company.name,
				"contact_owner": self.sales_a,
			}
		).insert(ignore_permissions=True)
		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "Minh",
				"last_name": "Tran",
				"email": f"minh-{self.suffix}@example.com",
				"company": f"Cong Ty Lead {self.suffix}",
				"lead_owner": self.sales_b,
			}
		).insert(ignore_permissions=True)
		stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B16 Stage {self.suffix}",
				"stage_type": "OPEN",
				"enabled": 1,
				"sort_order": 95,
			}
		).insert(ignore_permissions=True)
		deal = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal B16 {self.suffix}",
				"deal_type": "COMPANY",
				"contact": contact.name,
				"company": company.name,
				"stage": stage.name,
				"deal_owner": self.sales_a,
			}
		).insert(ignore_permissions=True)
		product = frappe.get_doc(
			{
				"doctype": "DoubleT Product",
				"product_name": f"CRM License {self.suffix}",
				"product_code": f"SKU-{self.suffix}",
				"is_active": 1,
				"standard_rate": 1250.5,
				"currency": "USD",
			}
		).insert(ignore_permissions=True)
		quotation = frappe.get_doc(
			{
				"doctype": "DoubleT Quotation",
				"deal": deal.name,
				"customer_type": "COMPANY",
				"contact": contact.name,
				"company": company.name,
				"currency": "USD",
				"quotation_date": "2026-12-16",
				"valid_until": "2026-12-31",
				"owner": self.sales_a,
			}
		)
		quotation.append(
			"items",
			{
				"product": product.name,
				"quantity": 1,
				"unit_price": 1250.5,
			},
		)
		quotation.insert(ignore_permissions=True)

		frappe.set_user(self.sales_manager)
		tpl = save_email_template(
			{
				"template_name": f"SSTI Safe Quote {self.suffix}",
				"category": "Quotation",
				"subject": "Bao gia {{quotation_name}} - {{ 7*7 }}",
				"body": (
					"Kinh gui {{customer_name}} ({{company_name}}),\n"
					"Tong: {{quotation_total}} | Han: {{quotation_valid_until}}\n"
					"Thieu: {{lead_name}} | Raw: {{ frappe.db.sql('select 1') }}\n"
					"NV: {{agent_name}}"
				),
				"is_active": 1,
			}
		)

		frappe.set_user(self.sales_a)
		rendered = render_email_template(tpl["name"], "DoubleT Quotation", quotation.name)
		self.assertIn(quotation.name, rendered["subject"])
		self.assertIn("{{ 7*7 }}", rendered["subject"])
		self.assertIn("Lan Nguyen", rendered["body"])
		self.assertTrue("1,250.50" in rendered["body"] or "1.250,50" in rendered["body"])
		self.assertIn("{{ frappe.db.sql('select 1') }}", rendered["body"])
		self.assertIn("{{lead_name}}", rendered["body"])
		# Company belongs to sales_b so sales_a cannot read company_name.
		self.assertIn("{{company_name}}", rendered["body"])
		self.assertNotIn(company.company_name, rendered["body"])
		self.assertEqual(rendered["missing_placeholders"], ["company_name", "lead_name"])

		# Sales A cannot render against Sales B's Lead.
		with self.assertRaises(frappe.PermissionError):
			render_email_template(tpl["name"], "DoubleT Lead", lead.name)

	def test_quick_reply_channel_filtering_and_render(self):
		frappe.set_user(self.sales_manager)
		qr_all = save_quick_reply(
			{
				"title": f"All Channel {self.suffix}",
				"shortcut": f"all-{self.suffix}",
				"channel": "All",
				"content": "Cam on {{customer_name}}",
			}
		)
		qr_zalo = save_quick_reply(
			{
				"title": f"Zalo Only {self.suffix}",
				"shortcut": f"zalo-{self.suffix}",
				"channel": "Zalo OA",
				"content": "Zalo {{customer_name}}",
			}
		)
		qr_email = save_quick_reply(
			{
				"title": f"Email Only {self.suffix}",
				"shortcut": f"mail-{self.suffix}",
				"channel": "Email",
				"content": "Email {{customer_name}}",
			}
		)

		frappe.set_user(self.sales_a)
		zalo_list = {row["name"] for row in list_quick_replies(channel="Zalo OA")["items"]}
		self.assertIn(qr_all["name"], zalo_list)
		self.assertIn(qr_zalo["name"], zalo_list)
		self.assertNotIn(qr_email["name"], zalo_list)

		email_list = {row["name"] for row in list_quick_replies(channel="Email")["items"]}
		self.assertIn(qr_all["name"], email_list)
		self.assertIn(qr_email["name"], email_list)
		self.assertNotIn(qr_zalo["name"], email_list)

		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "Hoa",
				"last_name": "Le",
				"email": f"hoa-{self.suffix}@example.com",
				"lead_owner": self.sales_a,
			}
		).insert(ignore_permissions=True)
		rendered = render_quick_reply(qr_zalo["name"], "DoubleT Lead", lead.name)
		self.assertEqual(rendered["content"], "Zalo Hoa Le")
		self.assertEqual(rendered["missing_placeholders"], [])
