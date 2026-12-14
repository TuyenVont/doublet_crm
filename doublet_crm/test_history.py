import unittest
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime, nowdate

from doublet_crm.api import history


class FakeDoc(SimpleNamespace):
	def get(self, key, default=None):
		return getattr(self, key, default)

	def as_dict(self):
		return dict(self.__dict__)

	def apply_fieldlevel_read_permissions(self):
		return None


def _reject(msg, exc=None, **kwargs):
	raise (exc or frappe.ValidationError)(msg)


class TestCustomerHistoryPermissionsAndScope(unittest.TestCase):
	def setUp(self):
		patch.object(frappe, "throw", side_effect=_reject).start()
		self.addCleanup(patch.stopall)

	def test_guest_is_rejected_with_403(self):
		with patch.object(frappe, "session", SimpleNamespace(user="Guest")):
			with self.assertRaises(frappe.PermissionError):
				history.get_customer_history("DoubleT Contact", "CON-001")
			with self.assertRaises(frappe.PermissionError):
				history.get_customer_timeline("DoubleT Contact", "CON-001")

	def test_non_crm_role_is_rejected_with_403(self):
		with (
			patch.object(frappe, "session", SimpleNamespace(user="outside@example.com")),
			patch.object(frappe, "get_roles", return_value=["Website User"]),
		):
			with self.assertRaises(frappe.PermissionError):
				history.get_customer_history("DoubleT Deal", "DEAL-001")

	def test_unsupported_doctype_is_rejected(self):
		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
		):
			with self.assertRaises(frappe.ValidationError):
				history.get_customer_history("User", "Administrator")

	def test_unreadable_target_record_is_rejected_with_403(self):
		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales2@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", return_value=False),
		):
			with self.assertRaises(frappe.PermissionError):
				history.get_customer_history("DoubleT Contact", "CON-OTHER")

	def test_deal_history_isolates_same_customer_deals_and_masks_restricted_links(self):
		deal_a = FakeDoc(
			doctype="DoubleT Deal",
			name="DEAL-A",
			deal_title="Deal A",
			contact="CON-001",
			company=None,
			source_lead="LEAD-001",
		)

		def fake_has_perm(doctype, ptype="read", doc=None):
			if doctype == "DoubleT Deal" and doc == "DEAL-A":
				return True
			if doctype == "DoubleT Lead":
				return False  # restricted source lead
			if doctype == "DoubleT Quotation":
				return False  # restricted quotations
			return True

		def fake_get_list(doctype, filters=None, or_filters=None, fields=None, order_by=None, limit_page_length=None):
			if doctype == "DoubleT Order":
				# Ensure Deal A only queries DEAL-A, never DEAL-B
				self.assertEqual(or_filters, [{"deal": "DEAL-A"}])
				return [{"name": "ORD-A1", "status": "Draft", "deal": "DEAL-A", "total": 100}]
			return []

		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales1@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", side_effect=fake_has_perm),
			patch.object(
				frappe,
				"get_doc",
				side_effect=lambda dt, dn: deal_a
				if (dt, dn) == ("DoubleT Deal", "DEAL-A")
				else FakeDoc(doctype=dt, name=dn, first_name="Alice", last_name="Nguyen"),
			),
			patch.object(frappe, "get_list", side_effect=fake_get_list),
		):
			res = history.get_customer_history("DoubleT Deal", "DEAL-A")

		self.assertFalse(res["complete"])
		self.assertEqual(res["linked_source_lead"], {"restricted": True})
		self.assertIsNone(res["counts"]["quotations"])  # unknown != 0
		self.assertEqual(len(res["orders"]), 1)
		self.assertEqual(res["orders"][0]["name"], "ORD-A1")

	def test_deal_timeline_never_queries_source_lead_or_contact_scopes(self):
		deal_a = FakeDoc(
			doctype="DoubleT Deal",
			name="DEAL-A",
			deal_title="Deal A",
			contact="CON-001",
			company="COMP-001",
			source_lead="LEAD-001",
		)
		queried_email_scopes = []
		queried_zalo_scopes = []

		def fake_list_threads(reference_doctype="", reference_name="", **kwargs):
			queried_email_scopes.append((reference_doctype, reference_name))
			return {"items": [{"name": "COMM-1", "subject": "Quote A", "communication_date": "2026-12-09 10:00:00"}]}

		def fake_zalo(ref_dt, ref_dn):
			queried_zalo_scopes.append((ref_dt, ref_dn))
			return []

		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales1@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", return_value=True),
			patch.object(
				frappe,
				"get_doc",
				side_effect=lambda dt, dn: deal_a if (dt, dn) == ("DoubleT Deal", "DEAL-A") else FakeDoc(doctype=dt, name=dn),
			),
			patch.object(frappe, "get_list", return_value=[]),
			patch("doublet_crm.email_inbox.list_threads", side_effect=fake_list_threads),
			patch("doublet_crm.zalo_inbox.list_record_conversations", side_effect=fake_zalo),
		):
			timeline = history.get_customer_timeline("DoubleT Deal", "DEAL-A")

		self.assertEqual(queried_email_scopes, [("DoubleT Deal", "DEAL-A")])
		self.assertEqual(queried_zalo_scopes, [("DoubleT Deal", "DEAL-A")])
		self.assertEqual(len(timeline["items"]), 1)
		self.assertEqual(timeline["items"][0]["channel"], "email")

	def test_contact_timeline_aggregates_and_dedupes_email_threads(self):
		contact = FakeDoc(doctype="DoubleT Contact", name="CON-001", first_name="Lan", last_name="Tran")

		def fake_get_list(doctype, filters=None, or_filters=None, fields=None, order_by=None, limit_page_length=None):
			if doctype == "DoubleT Lead":
				return [{"name": "LEAD-001", "first_name": "Lan", "last_name": "Tran", "status": "CONVERTED", "source": "Email", "converted_on": "2026-12-01 09:00:00"}]
			if doctype == "DoubleT Deal":
				return [{"name": "DEAL-001", "deal_title": "Lan Deal", "stage": "Proposal", "amount": 500, "creation": "2026-12-02 10:00:00"}]
			return []

		def fake_list_threads(reference_doctype="", reference_name="", **kwargs):
			# Same root thread COMM-SHARED appears under both Lead and Contact -> must dedupe!
			return {"items": [{"name": "COMM-SHARED", "subject": "Re: Pricing", "communication_date": "2026-12-03 11:00:00", "sender": "lan@example.com"}]}

		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales1@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", return_value=True),
			patch.object(frappe, "get_doc", return_value=contact),
			patch.object(frappe, "get_list", side_effect=fake_get_list),
			patch("doublet_crm.email_inbox.list_threads", side_effect=fake_list_threads),
			patch("doublet_crm.zalo_inbox.list_record_conversations", return_value=[]),
		):
			timeline = history.get_customer_timeline("DoubleT Contact", "CON-001")

		email_items = [item for item in timeline["items"] if item["channel"] == "email"]
		self.assertEqual(len(email_items), 1)
		self.assertEqual(email_items[0]["source_name"], "COMM-SHARED")
		sales_items = [item for item in timeline["items"] if item["channel"] == "sales"]
		self.assertEqual(len(sales_items), 2)

	def test_email_per_scope_error_handling_continues_and_separates_permission_vs_exception(self):
		contact = FakeDoc(doctype="DoubleT Contact", name="CON-001", first_name="Lan", last_name="Tran")

		def fake_get_list(doctype, filters=None, or_filters=None, fields=None, order_by=None, limit_page_length=None):
			if doctype == "DoubleT Lead":
				return [{"name": "LEAD-001", "first_name": "Lan", "last_name": "Tran", "status": "CONVERTED", "source": "Email"}]
			if doctype == "DoubleT Deal":
				return [{"name": "DEAL-001", "deal_title": "Lan Deal", "stage": "Proposal", "amount": 500}]
			return []

		def perm_then_ok(reference_doctype="", reference_name="", **kwargs):
			if reference_doctype == "DoubleT Contact":
				raise frappe.PermissionError("denied on contact mailbox")
			if reference_doctype == "DoubleT Deal":
				return {"items": [{"name": "COMM-DEAL-OK", "subject": "Deal Mail", "communication_date": "2026-12-04 10:00:00"}]}
			return {"items": []}

		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales1@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", return_value=True),
			patch.object(frappe, "get_doc", return_value=contact),
			patch.object(frappe, "get_list", side_effect=fake_get_list),
			patch("doublet_crm.email_inbox.list_threads", side_effect=perm_then_ok),
			patch("doublet_crm.zalo_inbox.list_record_conversations", return_value=[]),
		):
			res_perm = history.get_customer_timeline("DoubleT Contact", "CON-001")

		self.assertFalse(res_perm["complete"])
		self.assertIn("email", res_perm["restricted_channels"])
		self.assertEqual([i["source_name"] for i in res_perm["items"] if i["channel"] == "email"], ["COMM-DEAL-OK"])

		def boom_then_ok(reference_doctype="", reference_name="", **kwargs):
			if reference_doctype == "DoubleT Contact":
				raise RuntimeError("unexpected mail failure")
			if reference_doctype == "DoubleT Deal":
				return {"items": [{"name": "COMM-AFTER-BOOM", "subject": "Recovered", "communication_date": "2026-12-05 10:00:00"}]}
			return {"items": []}

		with (
			patch.object(frappe, "session", SimpleNamespace(user="sales1@example.com")),
			patch.object(frappe, "get_roles", return_value=["Sales User"]),
			patch.object(frappe, "db", SimpleNamespace(exists=lambda dt, dn: True)),
			patch.object(frappe, "has_permission", return_value=True),
			patch.object(frappe, "get_doc", return_value=contact),
			patch.object(frappe, "get_list", side_effect=fake_get_list),
			patch.object(frappe, "log_error") as mock_log_error,
			patch("doublet_crm.email_inbox.list_threads", side_effect=boom_then_ok),
			patch("doublet_crm.zalo_inbox.list_record_conversations", return_value=[]),
		):
			res_boom = history.get_customer_timeline("DoubleT Contact", "CON-001")

		mock_log_error.assert_called_once()
		self.assertFalse(res_boom["complete"])
		self.assertNotIn("email", res_boom["restricted_channels"])
		self.assertEqual([i["source_name"] for i in res_boom["items"] if i["channel"] == "email"], ["COMM-AFTER-BOOM"])


class TestCustomerHistoryMariaDBIntegration(FrappeTestCase):
	"""Real MariaDB integration tests verifying SQL columns, Deal A/B isolation, and permissions.py."""

	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")
		self.addCleanup(frappe.db.rollback)

		self.tag = frappe.generate_hash(length=8)
		self.sales_manager = self._make_user(f"b03-mgr-{self.tag}@example.invalid", "B03 Manager", ["Sales Manager"])
		self.sales_1 = self._make_user(f"b03-s1-{self.tag}@example.invalid", "B03 SalesOne", ["Sales User"])
		self.sales_2 = self._make_user(f"b03-s2-{self.tag}@example.invalid", "B03 SalesTwo", ["Sales User"])

		self.stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B03 Open {self.tag}",
				"stage_type": "OPEN",
				"sort_order": 990,
				"enabled": 1,
			}
		).insert()

		self.category = frappe.get_doc(
			{
				"doctype": "DoubleT Product Category",
				"category_name": f"B03 Cat {self.tag}",
			}
		).insert()

		self.product = frappe.get_doc(
			{
				"doctype": "DoubleT Product",
				"product_name": f"B03 Service {self.tag}",
				"sku": f"B03-SKU-{self.tag}",
				"product_kind": "Standard",
				"category": self.category.name,
				"price": 150,
				"active": 1,
			}
		).insert()

		# Customer graph owned by sales_1
		frappe.set_user(self.sales_1.name)
		self.company = frappe.get_doc(
			{
				"doctype": "DoubleT Company",
				"company_name": f"B03 Co {self.tag}",
				"company_owner": self.sales_1.name,
			}
		).insert()

		self.contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": "Minh",
				"last_name": f"B03 {self.tag}",
				"email": f"minh-{self.tag}@example.invalid",
				"company": self.company.name,
				"contact_owner": self.sales_1.name,
			}
		).insert()

		frappe.set_user("Administrator")
		self.lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "Minh",
				"last_name": f"Lead {self.tag}",
				"email": f"minh-{self.tag}@example.invalid",
				"status": "NEW",
				"lead_owner": self.sales_1.name,
			}
		).insert()
		frappe.db.set_value(
			"DoubleT Lead",
			self.lead.name,
			{
				"status": "CONVERTED",
				"converted_contact": self.contact.name,
				"converted_company": self.company.name,
				"converted_on": now_datetime(),
			},
			update_modified=False,
		)

		frappe.set_user(self.sales_1.name)
		self.deal_a = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal A {self.tag}",
				"deal_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"source_lead": self.lead.name,
				"stage": self.stage.name,
				"amount": 300,
				"deal_owner": self.sales_1.name,
			}
		).insert()

		self.deal_b = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal B {self.tag}",
				"deal_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"source_lead": self.lead.name,
				"stage": self.stage.name,
				"amount": 600,
				"deal_owner": self.sales_1.name,
			}
		).insert()

		today = nowdate()
		valid_until = add_days(today, 14)
		self.quote_a = frappe.get_doc(
			{
				"doctype": "DoubleT Quotation",
				"deal": self.deal_a.name,
				"customer_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"quotation_date": today,
				"valid_until": valid_until,
				"status": "Draft",
				"items": [{"product": self.product.name, "quantity": 2, "unit_price": 150}],
			}
		).insert()

		self.quote_b = frappe.get_doc(
			{
				"doctype": "DoubleT Quotation",
				"deal": self.deal_b.name,
				"customer_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"quotation_date": today,
				"valid_until": valid_until,
				"status": "Draft",
				"items": [{"product": self.product.name, "quantity": 4, "unit_price": 150}],
			}
		).insert()

		self.order_a = frappe.get_doc(
			{
				"doctype": "DoubleT Order",
				"deal": self.deal_a.name,
				"customer_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"order_date": today,
				"currency": "USD",
				"status": "Draft",
				"order_source": "Manual",
				"items": [{"product": self.product.name, "quantity": 2, "unit_price": 150}],
			}
		).insert()

		self.order_b = frappe.get_doc(
			{
				"doctype": "DoubleT Order",
				"deal": self.deal_b.name,
				"customer_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"order_date": today,
				"currency": "USD",
				"status": "Draft",
				"order_source": "Manual",
				"items": [{"product": self.product.name, "quantity": 4, "unit_price": 150}],
			}
		).insert()

		# Activities on Deal A, Deal B, Contact, and Lead
		frappe.set_user("Administrator")
		self.task_a = frappe.get_doc(
			{
				"doctype": "DoubleT Task",
				"title": f"Task Deal A {self.tag}",
				"status": "Todo",
				"assigned_to": self.sales_1.name,
				"reference_doctype": "DoubleT Deal",
				"reference_docname": self.deal_a.name,
			}
		).insert()

		self.task_b = frappe.get_doc(
			{
				"doctype": "DoubleT Task",
				"title": f"Task Deal B {self.tag}",
				"status": "Todo",
				"assigned_to": self.sales_1.name,
				"reference_doctype": "DoubleT Deal",
				"reference_docname": self.deal_b.name,
			}
		).insert()

		self.task_lead = frappe.get_doc(
			{
				"doctype": "DoubleT Task",
				"title": f"Task Source Lead {self.tag}",
				"status": "Todo",
				"assigned_to": self.sales_1.name,
				"reference_doctype": "DoubleT Lead",
				"reference_docname": self.lead.name,
			}
		).insert()

		self.note_a = frappe.get_doc(
			{
				"doctype": "DoubleT Note",
				"title": f"Note Deal A {self.tag}",
				"content": "Deal A internal note",
				"reference_doctype": "DoubleT Deal",
				"reference_name": self.deal_a.name,
			}
		).insert()

		self.note_b = frappe.get_doc(
			{
				"doctype": "DoubleT Note",
				"title": f"Note Deal B {self.tag}",
				"content": "Deal B internal note",
				"reference_doctype": "DoubleT Deal",
				"reference_name": self.deal_b.name,
			}
		).insert()

		self.appt_a = frappe.get_doc(
			{
				"doctype": "DoubleT Appointment",
				"title": f"Appt Deal A {self.tag}",
				"starts_on": "2026-12-14 10:00:00",
				"ends_on": "2026-12-14 11:00:00",
				"assigned_to": self.sales_1.name,
				"status": "Scheduled",
				"reference_doctype": "DoubleT Deal",
				"reference_docname": self.deal_a.name,
			}
		).insert()

		self.appt_b = frappe.get_doc(
			{
				"doctype": "DoubleT Appointment",
				"title": f"Appt Deal B {self.tag}",
				"starts_on": "2026-12-14 14:00:00",
				"ends_on": "2026-12-14 15:00:00",
				"assigned_to": self.sales_1.name,
				"status": "Scheduled",
				"reference_doctype": "DoubleT Deal",
				"reference_docname": self.deal_b.name,
			}
		).insert()

		self.appt_contact = frappe.get_doc(
			{
				"doctype": "DoubleT Appointment",
				"title": f"Appt Contact {self.tag}",
				"starts_on": "2026-12-15 10:00:00",
				"ends_on": "2026-12-15 11:00:00",
				"assigned_to": self.sales_1.name,
				"status": "Scheduled",
				"reference_doctype": "DoubleT Contact",
				"reference_docname": self.contact.name,
			}
		).insert()

		# Set task/note owners to sales_1 so Sales User 1 has ordinary task/note read access
		for dt, doc in (
			("DoubleT Task", self.task_a),
			("DoubleT Task", self.task_b),
			("DoubleT Task", self.task_lead),
			("DoubleT Note", self.note_a),
			("DoubleT Note", self.note_b),
			("DoubleT Appointment", self.appt_contact),
		):
			frappe.db.set_value(dt, doc.name, "owner", self.sales_1.name, update_modified=False)

		self.call_s1 = frappe.get_doc(
			{
				"doctype": "DoubleT Call Log",
				"agent": self.sales_1.name,
				"call_type": "Outgoing",
				"status": "Completed",
				"duration": 45,
				"start_time": "2026-12-09 09:00:00",
				"from_number": "101",
				"to_number": "0900000001",
				"reference_doctype": "DoubleT Lead",
				"reference_name": self.lead.name,
			}
		).insert()

		# Share task_a with sales_1 so ordinary task share permission in permissions.py is also exercised
		frappe.share.add("DoubleT Task", self.task_a.name, self.sales_1.name, read=1)

		self.call_s2 = frappe.get_doc(
			{
				"doctype": "DoubleT Call Log",
				"agent": self.sales_2.name,
				"call_type": "Incoming",
				"status": "Completed",
				"duration": 30,
				"start_time": "2026-12-09 10:00:00",
				"from_number": "0900000002",
				"to_number": "102",
				"reference_doctype": "DoubleT Contact",
				"reference_name": self.contact.name,
			}
		).insert()

		# Deal C on same Company/Contact but owned by sales_2
		self.deal_c_s2 = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal C Sales2 {self.tag}",
				"deal_type": "COMPANY",
				"company": self.company.name,
				"contact": self.contact.name,
				"stage": self.stage.name,
				"amount": 900,
				"deal_owner": self.sales_2.name,
			}
		).insert()
		frappe.db.set_value("DoubleT Deal", self.deal_c_s2.name, "owner", self.sales_2.name, update_modified=False)

	def _make_user(self, email: str, first_name: str, roles: list[str]):
		return frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": r} for r in roles],
			}
		).insert()

	def test_mariadb_deal_a_is_strictly_isolated_from_deal_b_and_customer_records(self):
		# Verify as Administrator (who can read every Task/Note/Appointment/Quote/Order) that Deal A never mixes Deal B
		frappe.set_user("Administrator")
		summary = history.get_customer_history("DoubleT Deal", self.deal_a.name)

		self.assertEqual([q["name"] for q in summary["quotations"]], [self.quote_a.name])
		self.assertEqual([o["name"] for o in summary["orders"]], [self.order_a.name])
		self.assertEqual(summary["linked_source_lead"]["name"], self.lead.name)
		self.assertEqual(summary["linked_contact"]["name"], self.contact.name)
		self.assertEqual(summary["linked_company"]["name"], self.company.name)

		timeline = history.get_customer_timeline("DoubleT Deal", self.deal_a.name)
		source_names = {item["source_name"] for item in timeline["items"]}

		self.assertIn(self.quote_a.name, source_names)
		self.assertIn(self.order_a.name, source_names)
		self.assertIn(self.task_a.name, source_names)
		self.assertIn(self.note_a.name, source_names)
		self.assertIn(self.appt_a.name, source_names)

		# Must NOT leak Deal B, Source Lead, or Contact activities into Deal A
		for forbidden in (
			self.quote_b.name,
			self.order_b.name,
			self.task_b.name,
			self.note_b.name,
			self.appt_b.name,
			self.task_lead.name,
			self.appt_contact.name,
			self.call_s1.name,
			self.call_s2.name,
		):
			self.assertNotIn(forbidden, source_names)

		# Also verify as Sales User 1: sees own quote_a, order_a, appt_a, shared task_a, and no Deal B records
		frappe.set_user(self.sales_1.name)
		s1_tl = history.get_customer_timeline("DoubleT Deal", self.deal_a.name)
		s1_names = {item["source_name"] for item in s1_tl["items"]}
		for expected_s1 in (self.quote_a.name, self.order_a.name, self.appt_a.name, self.task_a.name):
			self.assertIn(expected_s1, s1_names)
		self.assertNotIn(self.appt_b.name, s1_names)
		self.assertNotIn(self.quote_b.name, s1_names)

	def test_mariadb_contact_and_company_aggregate_full_graph_for_manager_and_admin(self):
		# Administrator sees all ordinary Tasks, Notes, Appointments, Calls, and Sales records
		frappe.set_user("Administrator")
		admin_tl = history.get_customer_timeline("DoubleT Contact", self.contact.name)
		admin_tl_names = {item["source_name"] for item in admin_tl["items"]}
		for expected in (
			self.lead.name,
			self.deal_a.name,
			self.deal_b.name,
			self.deal_c_s2.name,
			self.quote_a.name,
			self.order_a.name,
			self.task_a.name,
			self.task_b.name,
			self.task_lead.name,
			self.note_a.name,
			self.appt_a.name,
			self.appt_contact.name,
			self.call_s1.name,
			self.call_s2.name,
		):
			self.assertIn(expected, admin_tl_names)

		# Sales Manager aggregates full CRM/Sales/Appointment/Call graph across Sales User 1 & Sales User 2
		frappe.set_user(self.sales_manager.name)
		contact_hist = history.get_customer_history("DoubleT Contact", self.contact.name)
		self.assertTrue(contact_hist["complete"])
		self.assertEqual({l["name"] for l in contact_hist["source_leads"]}, {self.lead.name})
		self.assertEqual(
			{d["name"] for d in contact_hist["deals"]},
			{self.deal_a.name, self.deal_b.name, self.deal_c_s2.name},
		)
		self.assertEqual({q["name"] for q in contact_hist["quotations"]}, {self.quote_a.name, self.quote_b.name})
		self.assertEqual({o["name"] for o in contact_hist["orders"]}, {self.order_a.name, self.order_b.name})

		mgr_tl = history.get_customer_timeline("DoubleT Contact", self.contact.name)
		mgr_tl_names = {item["source_name"] for item in mgr_tl["items"]}
		for expected_mgr in (
			self.lead.name,
			self.deal_a.name,
			self.deal_b.name,
			self.deal_c_s2.name,
			self.quote_a.name,
			self.order_a.name,
			self.appt_contact.name,
			self.call_s1.name,
			self.call_s2.name,
		):
			self.assertIn(expected_mgr, mgr_tl_names)

		company_hist = history.get_customer_history("DoubleT Company", self.company.name)
		self.assertEqual([c["name"] for c in company_hist["contacts"]], [self.contact.name])
		self.assertEqual(
			{d["name"] for d in company_hist["deals"]},
			{self.deal_a.name, self.deal_b.name, self.deal_c_s2.name},
		)

	def test_mariadb_real_role_permissions_enforce_row_scoping_and_403(self):
		# 1. Guest -> 403
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			history.get_customer_history("DoubleT Contact", self.contact.name)

		# 2. Sales User 1 cannot open Sales User 2's Deal C directly -> 403
		frappe.set_user(self.sales_1.name)
		with self.assertRaises(frappe.PermissionError):
			history.get_customer_history("DoubleT Deal", self.deal_c_s2.name)
		with self.assertRaises(frappe.PermissionError):
			history.get_customer_timeline("DoubleT Deal", self.deal_c_s2.name)

		# 3. Sales User 1 viewing Contact/Company only sees own Deals (A, B) and own Call Log (call_s1), not Deal C or call_s2
		s1_company_hist = history.get_customer_history("DoubleT Company", self.company.name)
		self.assertEqual({d["name"] for d in s1_company_hist["deals"]}, {self.deal_a.name, self.deal_b.name})

		s1_contact_tl = history.get_customer_timeline("DoubleT Contact", self.contact.name)
		s1_tl_names = {item["source_name"] for item in s1_contact_tl["items"]}
		self.assertIn(self.call_s1.name, s1_tl_names)
		self.assertNotIn(self.call_s2.name, s1_tl_names)
		self.assertNotIn(self.deal_c_s2.name, s1_tl_names)

		# 4. Restricted source_lead on Deal A masks lead identity without leaking name/label
		frappe.set_user("Administrator")
		restricted_lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "Secret",
				"last_name": f"Owner2 {self.tag}",
				"status": "NEW",
				"lead_owner": self.sales_2.name,
			}
		).insert()
		frappe.db.set_value("DoubleT Lead", restricted_lead.name, "owner", self.sales_2.name, update_modified=False)
		frappe.db.set_value("DoubleT Deal", self.deal_a.name, "source_lead", restricted_lead.name, update_modified=False)

		frappe.set_user(self.sales_1.name)
		masked_deal_hist = history.get_customer_history("DoubleT Deal", self.deal_a.name)
		self.assertFalse(masked_deal_hist["complete"])
		self.assertEqual(masked_deal_hist["linked_source_lead"], {"restricted": True})
		self.assertEqual(masked_deal_hist["source_leads"], [])

	def test_returning_customer_status_orders_won_deals_and_permissions(self):
		frappe.set_user("Administrator")
		contact = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": f"Return {self.tag}",
				"contact_owner": self.sales_1.name,
			}
		).insert()
		won_stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"Won-{self.tag}",
				"stage_type": "WON",
				"sort_order": 98,
				"enabled": 1,
			}
		).insert()
		product = frappe.get_doc(
			{
				"doctype": "DoubleT Product",
				"product_name": f"Prod {self.tag}",
				"sku": f"SKU-{self.tag}",
				"price": 100,
				"is_active": 1,
			}
		).insert()

		def make_order(status="Draft"):
			order = frappe.get_doc(
				{
					"doctype": "DoubleT Order",
					"customer_type": "PERSONAL",
					"contact": contact.name,
					"status": "Draft",
					"order_date": "2026-12-14",
					"items": [{"product": product.name, "quantity": 1, "unit_price": 100}],
				}
			).insert()
			if status != "Draft":
				order.status = status
				order.save()
			return order

		# 1 valid + 1 Cancelled Order -> False
		make_order("Draft")
		make_order("Cancelled")
		status_one = history.get_returning_customer_status(contact.name)
		self.assertFalse(status_one["is_returning"])
		self.assertEqual(status_one["order_count"], 1)
		self.assertEqual(status_one["won_deal_count"], 0)
		self.assertTrue(status_one["complete"])

		# 1 valid Order + 1 Won Deal -> False (each < 2)
		frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Won Deal 1 {self.tag}",
				"deal_type": "PERSONAL",
				"contact": contact.name,
				"stage": won_stage.name,
			}
		).insert()
		status_split = history.get_returning_customer_status(contact.name)
		self.assertFalse(status_split["is_returning"])
		self.assertEqual(status_split["order_count"], 1)
		self.assertEqual(status_split["won_deal_count"], 1)

		# 2nd Won Deal -> True
		frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Won Deal 2 {self.tag}",
				"deal_type": "PERSONAL",
				"contact": contact.name,
				"stage": won_stage.name,
			}
		).insert()
		status_won = history.get_returning_customer_status(contact.name)
		self.assertTrue(status_won["is_returning"])
		self.assertEqual(status_won["won_deal_count"], 2)

		# Sales User 1 only sees own Deals (0) -> False, while 2nd valid Order makes order_count=2
		make_order("Confirmed")
		frappe.set_user(self.sales_1.name)
		s1_status = history.get_returning_customer_status(contact.name)
		self.assertEqual(s1_status["won_deal_count"], 0)
		self.assertEqual(s1_status["order_count"], 2)
		self.assertTrue(s1_status["is_returning"])

		# Guest -> 403
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			history.get_returning_customer_status(contact.name)
