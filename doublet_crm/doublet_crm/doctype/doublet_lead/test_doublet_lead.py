import frappe
from frappe import share
from frappe.tests.utils import FrappeTestCase
from unittest.mock import patch

from doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead import (
	convert_lead,
	get_converted_source_leads,
	resolve_company_default,
)


class TestDoubleTLeadConversion(FrappeTestCase):
	def setUp(self):
		unique = frappe.generate_hash(length=10)
		self.first_name = f"Conversion-{unique}"
		self.company_name = f"Company-{unique}"
		self.deal_title = f"Deal-{unique}"
		self.source = frappe.get_doc({
			"doctype": "DoubleT Lead Source",
			"source_name": f"Source-{unique}",
		}).insert()
		self.lead = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": self.first_name,
			"last_name": "Customer",
			"email": f"{unique}@example.com",
			"phone": f"09{unique}",
			"company_name": self.company_name,
			"source": self.source.name,
			"notes": "Conversion test note",
		}).insert()

	def make_stage(self):
		return frappe.get_doc({
			"doctype": "DoubleT Deal Stage",
			"stage_name": f"Open-{frappe.generate_hash(length=10)}",
			"sort_order": 1,
			"stage_type": "OPEN",
			"enabled": 1,
		}).insert()

	def make_user(self, role):
		return frappe.get_doc({
			"doctype": "User",
			"email": f"conversion-{role.replace(' ', '-').lower()}-{frappe.generate_hash(length=8)}@example.invalid",
			"first_name": "Conversion User",
			"enabled": 1,
			"send_welcome_email": 0,
			"roles": [{"role": role}],
		}).insert()

	def test_contact_only_conversion(self):
		result = convert_lead(self.lead.name)
		lead = frappe.get_doc("DoubleT Lead", self.lead.name)
		contact = frappe.get_doc("DoubleT Contact", result["contact"])

		self.assertEqual(lead.status, "CONVERTED")
		self.assertEqual(lead.converted_contact, contact.name)
		self.assertTrue(lead.converted_on)
		self.assertFalse(lead.converted_company)
		self.assertFalse(lead.converted_deal)
		self.assertIsNone(result["company"])
		self.assertIsNone(result["deal"])
		self.assertEqual(contact.first_name, self.lead.first_name)
		self.assertEqual(contact.last_name, self.lead.last_name)
		self.assertEqual(contact.email, self.lead.email)
		self.assertEqual(contact.phone, self.lead.phone)
		self.assertEqual(contact.source, self.source.name)
		self.assertEqual(contact.notes, self.lead.notes)

	def test_multiple_converted_leads_are_permission_scoped_for_one_contact(self):
		result = convert_lead(self.lead.name)
		contact = result["contact"]
		second = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": f"Second-{frappe.generate_hash(length=10)}",
			"source": self.source.name,
		}).insert()
		convert_lead(second.name, existing_contact=contact)

		self.assertEqual(
			{row.name for row in get_converted_source_leads(contact)},
			{self.lead.name, second.name},
		)

		reader = self.make_user("Sales User")
		share.add("DoubleT Contact", contact, reader.name, read=1, notify=0)
		share.add("DoubleT Lead", self.lead.name, reader.name, read=1, notify=0)
		try:
			frappe.set_user(reader.name)
			self.assertEqual(
				[row.name for row in get_converted_source_leads(contact)],
				[self.lead.name],
			)
		finally:
			frappe.set_user("Administrator")

	def test_contact_source_leads_returns_all_and_filters_each_lead_by_permission(self):
		first_owner = self.make_user("Sales User")
		second_owner = self.make_user("Sales User")
		self.lead.lead_owner = first_owner.name
		self.lead.save()
		first_result = convert_lead(self.lead.name)
		second = frappe.get_doc({
			"doctype": "DoubleT Lead",
			"first_name": f"Second-{frappe.generate_hash(length=10)}",
			"lead_owner": second_owner.name,
		}).insert()
		convert_lead(second.name, existing_contact=first_result["contact"])

		self.assertEqual(
			{row["name"] for row in get_converted_source_leads(first_result["contact"])},
			{self.lead.name, second.name},
		)
		try:
			frappe.set_user(first_owner.name)
			self.assertEqual(
				[row["name"] for row in get_converted_source_leads(first_result["contact"])],
				[self.lead.name],
			)
		finally:
			frappe.set_user("Administrator")

	def test_contact_and_company_conversion(self):
		result = convert_lead(self.lead.name, create_company=1, company_name=self.company_name)
		lead = frappe.get_doc("DoubleT Lead", self.lead.name)
		contact = frappe.get_doc("DoubleT Contact", result["contact"])
		company = frappe.get_doc("DoubleT Company", result["company"])

		self.assertEqual(company.company_name, self.company_name)
		self.assertEqual(contact.company, company.name)
		self.assertEqual(lead.converted_company, company.name)
		self.assertFalse(lead.converted_deal)

	def test_contact_company_and_deal_conversion(self):
		stage = self.make_stage()
		result = convert_lead(
			self.lead.name,
			create_company=1,
			company_name=self.company_name,
			create_deal=1,
			deal_title=self.deal_title,
			stage=stage.name,
			amount=125,
		)
		lead = frappe.get_doc("DoubleT Lead", self.lead.name)
		contact = frappe.get_doc("DoubleT Contact", result["contact"])
		deal = frappe.get_doc("DoubleT Deal", result["deal"])

		self.assertEqual(lead.converted_deal, deal.name)
		self.assertEqual(deal.source_lead, self.lead.name)
		self.assertEqual(deal.contact, contact.name)
		self.assertEqual(deal.company, result["company"])
		self.assertEqual(deal.deal_type, "COMPANY")
		self.assertEqual(deal.stage, stage.name)
		self.assertEqual(deal.amount, 125)

	def test_existing_contact_is_attached_to_selected_company(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Existing-{frappe.generate_hash(length=10)}",
		}).insert()
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Existing-{frappe.generate_hash(length=10)}",
		}).insert()

		result = convert_lead(
			self.lead.name,
			existing_contact=contact.name,
			existing_company=company.name,
		)

		contact.reload()
		self.assertEqual(contact.company, company.name)
		self.assertEqual(result["contact"], contact.name)
		self.assertEqual(result["company"], company.name)

	def test_existing_contact_company_mismatch_rolls_back(self):
		first_company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"First-{frappe.generate_hash(length=10)}",
		}).insert()
		second_company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Second-{frappe.generate_hash(length=10)}",
		}).insert()
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Existing-{frappe.generate_hash(length=10)}",
			"company": first_company.name,
		}).insert()

		result = convert_lead(
			self.lead.name,
			existing_contact=contact.name,
			existing_company=second_company.name,
		)

		self.lead.reload()
		contact.reload()
		self.assertEqual(self.lead.status, "CONVERTED")
		self.assertEqual(self.lead.converted_contact, contact.name)
		self.assertEqual(result["company"], second_company.name)
		self.assertEqual(contact.company, first_company.name)
		self.assertEqual({row.company for row in contact.companies}, {first_company.name, second_company.name})

	def test_company_contact_cannot_be_converted_as_personal(self):
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Existing-{frappe.generate_hash(length=10)}",
		}).insert()
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Existing-{frappe.generate_hash(length=10)}",
			"company": company.name,
		}).insert()

		with self.assertRaisesRegex(frappe.ValidationError, "belongs to a Company"):
			convert_lead(self.lead.name, existing_contact=contact.name)

		self.lead.reload()
		self.assertEqual(self.lead.status, "NEW")

	def test_duplicate_contact_requires_explicit_selection(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Existing-{frappe.generate_hash(length=10)}",
			"email": self.lead.email,
		}).insert()

		with self.assertRaisesRegex(frappe.ValidationError, "Select the existing Contact explicitly"):
			convert_lead(self.lead.name)

		self.lead.reload()
		self.assertEqual(self.lead.status, "NEW")
		self.assertEqual(frappe.db.count("DoubleT Contact", {"email": self.lead.email}), 1)
		self.assertTrue(frappe.db.exists("DoubleT Contact", contact.name))

	def test_duplicate_company_name_requires_explicit_selection(self):
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": self.company_name,
		}).insert()

		with self.assertRaisesRegex(frappe.ValidationError, "Select the existing Company explicitly"):
			convert_lead(
				self.lead.name,
				create_company=1,
				company_name=self.company_name,
			)

		self.lead.reload()
		self.assertEqual(self.lead.status, "NEW")
		self.assertEqual(frappe.db.count("DoubleT Company", {"company_name": self.company_name}), 1)
		self.assertTrue(frappe.db.exists("DoubleT Company", company.name))

	def test_company_default_requires_one_globally_unique_readable_match(self):
		self.assertEqual(
			resolve_company_default("Missing Company"),
			{"status": "missing", "company": None},
		)
		unique = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Unique-{frappe.generate_hash(length=10)}",
		}).insert()
		self.assertEqual(
			resolve_company_default(unique.company_name),
			{"status": "unique", "company": unique.name},
		)

		duplicate_name = f"Duplicate-{frappe.generate_hash(length=10)}"
		for _ in range(2):
			frappe.get_doc({
				"doctype": "DoubleT Company",
				"company_name": duplicate_name,
			}).insert()
		self.assertEqual(
			resolve_company_default(duplicate_name),
			{"status": "unresolved", "company": None},
		)

		owner = self.make_user("Sales User")
		restricted = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Restricted-{frappe.generate_hash(length=10)}",
			"company_owner": owner.name,
		}).insert()
		other = self.make_user("Sales User")
		try:
			frappe.set_user(other.name)
			self.assertEqual(
				resolve_company_default(restricted.company_name),
				{"status": "unresolved", "company": None},
			)
		finally:
			frappe.set_user("Administrator")

	def test_denied_contact_create_rolls_back_conversion(self):
		permission = "doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead._require_create_permission"
		with patch(permission, side_effect=frappe.PermissionError("Not permitted")):
			with self.assertRaises(frappe.PermissionError):
				convert_lead(self.lead.name)

		self.lead.reload()
		self.assertEqual(self.lead.status, "NEW")
		self.assertFalse(self.lead.converted_contact)
		self.assertFalse(frappe.db.exists("DoubleT Contact", {"email": self.lead.email}))

	def test_sales_user_converts_owned_company_lead_and_other_sales_user_is_denied(self):
		owner = self.make_user("Sales User")
		other = self.make_user("Sales User")
		stage = self.make_stage()
		self.lead.lead_owner = owner.name
		self.lead.save()

		try:
			frappe.set_user(owner.name)
			result = convert_lead(
				self.lead.name,
				create_company=1,
				company_name=self.company_name,
				create_deal=1,
				deal_title=self.deal_title,
				stage=stage.name,
			)
			self.assertTrue(frappe.has_permission("DoubleT Lead", "write", self.lead.name))
			self.assertTrue(frappe.has_permission("DoubleT Contact", "write", result["contact"]))
			self.assertTrue(frappe.has_permission("DoubleT Company", "write", result["company"]))
			self.assertTrue(frappe.has_permission("DoubleT Deal", "write", result["deal"]))

			frappe.set_user(other.name)
			for doctype, name in (
				("DoubleT Lead", self.lead.name),
				("DoubleT Contact", result["contact"]),
				("DoubleT Company", result["company"]),
				("DoubleT Deal", result["deal"]),
			):
				self.assertFalse(frappe.has_permission(doctype, "read", name))
				self.assertFalse(frappe.has_permission(doctype, "write", name))
				self.assertFalse(frappe.has_permission(doctype, "email", name))
				self.assertFalse(frappe.has_permission(doctype, "export", name))
			self.assertNotIn(
				self.lead.name,
				frappe.get_list("DoubleT Lead", pluck="name", page_length=0),
			)
		finally:
			frappe.set_user("Administrator")

	def test_sales_user_cannot_change_owner_or_conversion_links_directly(self):
		owner = self.make_user("Sales User")
		other = self.make_user("Sales User")
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Protected-{frappe.generate_hash(length=10)}",
		}).insert()
		self.lead.lead_owner = other.name
		self.lead.save()
		share.add("DoubleT Lead", self.lead.name, owner.name, read=1, write=1, notify=0)

		try:
			frappe.set_user(owner.name)
			lead = frappe.get_doc("DoubleT Lead", self.lead.name)
			lead.lead_owner = owner.name
			with self.assertRaisesRegex(frappe.PermissionError, "CRM owner"):
				lead.save()

			lead.reload()
			lead.converted_contact = contact.name
			with self.assertRaisesRegex(frappe.PermissionError, "Convert Lead"):
				lead.save()
		finally:
			frappe.set_user("Administrator")

	def test_new_lead_cannot_insert_system_managed_conversion_fields(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": f"Protected-{frappe.generate_hash(length=10)}",
		}).insert()
		company = frappe.get_doc({
			"doctype": "DoubleT Company",
			"company_name": f"Protected-{frappe.generate_hash(length=10)}",
		}).insert()
		stage = self.make_stage()
		deal = frappe.get_doc({
			"doctype": "DoubleT Deal",
			"deal_title": f"Protected-{frappe.generate_hash(length=10)}",
			"deal_type": "PERSONAL",
			"contact": contact.name,
			"stage": stage.name,
		}).insert()
		for fieldname, value in (
			("converted_on", "2026-12-02 00:00:00"),
			("converted_contact", contact.name),
			("converted_company", company.name),
			("converted_deal", deal.name),
		):
			with self.subTest(fieldname=fieldname):
				doc = frappe.get_doc({
					"doctype": "DoubleT Lead",
					"first_name": f"Protected-{frappe.generate_hash(length=10)}",
					fieldname: value,
				})
				with self.assertRaisesRegex(frappe.PermissionError, "Convert Lead"):
					doc.insert()

	def test_conversion_uses_commit_scoped_identity_locking_reads(self):
		with patch.object(frappe.db, "sql", wraps=frappe.db.sql) as sql:
			convert_lead(self.lead.name)

		queries = [str(call.args[0]).lower() for call in sql.call_args_list if call.args]
		self.assertTrue(any("tabdoctype" in query and "for update" in query for query in queries))
		self.assertTrue(any("tabdoublet contact" in query and "for update" in query for query in queries))

	def test_sales_manager_can_convert_any_readable_lead(self):
		manager = self.make_user("Sales Manager")
		try:
			frappe.set_user(manager.name)
			result = convert_lead(self.lead.name)
			self.assertTrue(result["contact"])
			self.assertTrue(frappe.has_permission("DoubleT Lead", "write", self.lead.name))
		finally:
			frappe.set_user("Administrator")

	def test_deal_can_be_created_without_company(self):
		stage = self.make_stage()
		result = convert_lead(
			self.lead.name,
			create_deal=1,
			deal_title=self.deal_title,
			stage=stage.name,
		)
		lead = frappe.get_doc("DoubleT Lead", self.lead.name)
		deal = frappe.get_doc("DoubleT Deal", result["deal"])

		self.assertEqual(deal.source_lead, self.lead.name)
		self.assertEqual(deal.contact, result["contact"])
		self.assertFalse(deal.company)
		self.assertEqual(deal.deal_type, "PERSONAL")
		self.assertEqual(deal.amount, 0)
		self.assertFalse(lead.converted_company)
		self.assertEqual(lead.converted_deal, deal.name)

	def test_reconversion_is_rejected(self):
		convert_lead(self.lead.name)
		with self.assertRaisesRegex(frappe.ValidationError, "already been converted"):
			convert_lead(self.lead.name)

		self.assertEqual(frappe.db.count("DoubleT Contact", {"first_name": self.first_name}), 1)

	def test_existing_converted_contact_is_rejected(self):
		contact = frappe.get_doc({
			"doctype": "DoubleT Contact",
			"first_name": self.first_name,
		}).insert()
		frappe.db.set_value("DoubleT Lead", self.lead.name, "converted_contact", contact.name)

		with self.assertRaisesRegex(frappe.ValidationError, "already been converted"):
			convert_lead(self.lead.name)

		self.assertEqual(frappe.db.get_value("DoubleT Lead", self.lead.name, "status"), "NEW")
		self.assertEqual(frappe.db.count("DoubleT Contact", {"first_name": self.first_name}), 1)

	def test_invalid_deal_rolls_back_all_conversion_records(self):
		stage = self.make_stage()
		with self.assertRaises(frappe.ValidationError):
			convert_lead(
				self.lead.name,
				create_company=1,
				company_name=self.company_name,
				create_deal=1,
				deal_title=self.deal_title,
				stage=stage.name,
				amount=-1,
			)

		lead = frappe.get_doc("DoubleT Lead", self.lead.name)
		self.assertEqual(lead.status, "NEW")
		self.assertFalse(lead.converted_on)
		self.assertFalse(lead.converted_contact)
		self.assertFalse(lead.converted_company)
		self.assertFalse(lead.converted_deal)
		self.assertFalse(frappe.db.exists("DoubleT Contact", {"first_name": self.first_name}))
		self.assertFalse(frappe.db.exists("DoubleT Company", {"company_name": self.company_name}))
		self.assertFalse(frappe.db.exists("DoubleT Deal", {"deal_title": self.deal_title}))
