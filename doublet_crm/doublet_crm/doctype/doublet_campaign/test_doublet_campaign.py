import frappe
from frappe.tests.utils import FrappeTestCase

from doublet_crm.api.campaigns import delete_campaign, get_campaign_stats, save_campaign
from doublet_crm.doublet_crm.doctype.doublet_campaign.doublet_campaign import normalize_campaign_code
from doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead import convert_lead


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


class TestDoubleTCampaign(FrappeTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.suffix = frappe.generate_hash(length=6).lower()
		self.sales_manager = _ensure_user(f"b06-sm-{self.suffix}@example.com", ["Sales Manager"])
		self.sales_a = _ensure_user(f"b06-sa-{self.suffix}@example.com", ["Sales User"])
		self.sales_b = _ensure_user(f"b06-sb-{self.suffix}@example.com", ["Sales User"])

		self.open_stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B06 Open {self.suffix}",
				"stage_type": "OPEN",
				"enabled": 1,
				"sort_order": 91,
			}
		).insert(ignore_permissions=True)
		self.won_stage = frappe.get_doc(
			{
				"doctype": "DoubleT Deal Stage",
				"stage_name": f"B06 Won {self.suffix}",
				"stage_type": "WON",
				"enabled": 1,
				"sort_order": 92,
			}
		).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_campaign_crud_slug_and_validations(self):
		self.assertEqual(normalize_campaign_code("Chiến dịch Hè 2026!"), "chien-dich-he-2026")

		created = save_campaign(
			campaign_name=f"Chiến dịch Hè {self.suffix}",
			status="Active",
			start_date="2026-06-01",
			end_date="2026-06-30",
			budget=1500.5,
			currency="USD",
			description="  Summer promo  ",
		)
		self.assertEqual(created["campaign_code"], f"chien-dich-he-{self.suffix}")
		self.assertEqual(created["status"], "Active")
		self.assertEqual(created["budget"], 1500.5)
		self.assertEqual(created["description"], "Summer promo")

		# Duplicate code rejected
		with self.assertRaises(frappe.ValidationError):
			save_campaign(
				campaign_name=f"Duplicate {self.suffix}",
				campaign_code=created["campaign_code"],
			)

		# End date < start date rejected
		with self.assertRaises(frappe.ValidationError):
			save_campaign(
				campaign_name=f"Invalid Dates {self.suffix}",
				start_date="2026-07-10",
				end_date="2026-07-01",
			)

		# Negative budget rejected
		with self.assertRaises(frappe.ValidationError):
			save_campaign(
				campaign_name=f"Negative Budget {self.suffix}",
				budget=-10,
			)

		# Invalid status rejected
		with self.assertRaises(frappe.ValidationError):
			save_campaign(
				campaign_name=f"Bad Status {self.suffix}",
				status="Archived",
			)

		# Update and delete
		updated = save_campaign(
			name=created["name"],
			campaign_name=f"Updated {self.suffix}",
			campaign_code=f"updated-{self.suffix}",
			status="Paused",
			budget=2000,
		)
		self.assertEqual(updated["status"], "Paused")
		self.assertEqual(updated["campaign_code"], f"updated-{self.suffix}")

		deleted = delete_campaign(created["name"])
		self.assertEqual(deleted["deleted"], created["name"])

	def test_permission_matrix_for_campaign_endpoints(self):
		# Sales Manager can create/update/delete
		frappe.set_user(self.sales_manager)
		camp = save_campaign(
			campaign_name=f"SM Campaign {self.suffix}",
			status="Active",
		)
		self.assertTrue(camp["name"])

		# Sales User can read stats, cannot create/write/delete
		frappe.set_user(self.sales_a)
		stats = get_campaign_stats()
		self.assertFalse(stats["permissions"]["create"])
		self.assertFalse(stats["permissions"]["write"])
		self.assertFalse(stats["permissions"]["delete"])
		self.assertTrue(any(row["name"] == camp["name"] for row in stats["campaigns"]))

		with self.assertRaises(frappe.PermissionError):
			save_campaign(campaign_name=f"Blocked Create {self.suffix}")

		with self.assertRaises(frappe.PermissionError):
			save_campaign(name=camp["name"], campaign_name="Blocked Edit")

		with self.assertRaises(frappe.PermissionError):
			delete_campaign(camp["name"])

		# Guest gets 403 PermissionError on all endpoints
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_campaign_stats()
		with self.assertRaises(frappe.PermissionError):
			save_campaign(campaign_name=f"Guest Campaign {self.suffix}")
		with self.assertRaises(frappe.PermissionError):
			delete_campaign(camp["name"])

		# Sales Manager cleans up
		frappe.set_user(self.sales_manager)
		delete_campaign(camp["name"])

	def test_lead_to_deal_conversion_inherits_campaign_and_utm(self):
		camp = save_campaign(
			campaign_name=f"FB Ads {self.suffix}",
			status="Active",
		)
		lead = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "An",
				"last_name": "Nguyen",
				"email": f"lead-utm-{self.suffix}@example.com",
				"phone": f"090{self.suffix[:6]}",
				"lead_owner": self.sales_a,
				"campaign": camp["name"],
				"utm_source": "  facebook ",
				"utm_medium": " cpc ",
				"utm_campaign": " summer-2026 ",
				"utm_content": " video-1 ",
				"utm_term": " crm vietnam ",
			}
		).insert(ignore_permissions=True)

		self.assertEqual(lead.utm_source, "facebook")
		self.assertEqual(lead.utm_term, "crm vietnam")

		res = convert_lead(
			lead_name=lead.name,
			create_deal=1,
			deal_title=f"UTM Deal {self.suffix}",
			stage=self.open_stage.name,
			amount=500,
		)
		deal = frappe.get_doc("DoubleT Deal", res["deal"])
		self.assertEqual(deal.campaign, camp["name"])
		self.assertEqual(deal.utm_source, "facebook")
		self.assertEqual(deal.utm_medium, "cpc")
		self.assertEqual(deal.utm_campaign, "summer-2026")
		self.assertEqual(deal.utm_content, "video-1")
		self.assertEqual(deal.utm_term, "crm vietnam")

		# Writable user can update Campaign/UTM on Deal post-conversion
		deal.utm_content = "updated-banner"
		deal.save()
		deal.reload()
		self.assertEqual(deal.utm_content, "updated-banner")

	def test_campaign_stats_respect_sales_user_permission_scope(self):
		camp = save_campaign(
			campaign_name=f"Scoped Stats {self.suffix}",
			status="Active",
		)

		# Lead & Deal owned by sales_a
		lead_a = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "SalesA",
				"lead_owner": self.sales_a,
				"campaign": camp["name"],
				"utm_source": "google",
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Lead", lead_a.name, "owner", self.sales_a, update_modified=False)

		contact_a = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": "ContactA",
				"contact_owner": self.sales_a,
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Contact", contact_a.name, "owner", self.sales_a, update_modified=False)

		deal_a = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal A {self.suffix}",
				"deal_type": "PERSONAL",
				"contact": contact_a.name,
				"stage": self.won_stage.name,
				"amount": 300,
				"deal_owner": self.sales_a,
				"campaign": camp["name"],
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Deal", deal_a.name, "owner", self.sales_a, update_modified=False)

		# Lead & Deal owned by sales_b
		lead_b = frappe.get_doc(
			{
				"doctype": "DoubleT Lead",
				"first_name": "SalesB",
				"lead_owner": self.sales_b,
				"campaign": camp["name"],
				"utm_source": "zalo",
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Lead", lead_b.name, "owner", self.sales_b, update_modified=False)

		contact_b = frappe.get_doc(
			{
				"doctype": "DoubleT Contact",
				"first_name": "ContactB",
				"contact_owner": self.sales_b,
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Contact", contact_b.name, "owner", self.sales_b, update_modified=False)

		deal_b = frappe.get_doc(
			{
				"doctype": "DoubleT Deal",
				"deal_title": f"Deal B {self.suffix}",
				"deal_type": "PERSONAL",
				"contact": contact_b.name,
				"stage": self.open_stage.name,
				"amount": 700,
				"deal_owner": self.sales_b,
				"campaign": camp["name"],
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("DoubleT Deal", deal_b.name, "owner", self.sales_b, update_modified=False)

		# Sales Manager sees combined totals
		frappe.set_user(self.sales_manager)
		sm_stats = get_campaign_stats(search=camp["campaign_code"])
		self.assertEqual(len(sm_stats["campaigns"]), 1)
		sm_row = sm_stats["campaigns"][0]
		self.assertEqual(sm_row["lead_count"], 2)
		self.assertEqual(sm_row["deal_count"], 2)
		self.assertEqual(sm_row["won_deal_count"], 1)
		self.assertEqual(sm_row["total_deal_value"], 1000.0)
		self.assertEqual(sm_row["won_deal_value"], 300.0)

		# Sales A sees only Sales A's Lead/Deal
		frappe.set_user(self.sales_a)
		sa_stats = get_campaign_stats(search=camp["campaign_code"])
		sa_row = sa_stats["campaigns"][0]
		self.assertEqual(sa_row["lead_count"], 1)
		self.assertEqual(sa_row["deal_count"], 1)
		self.assertEqual(sa_row["won_deal_count"], 1)
		self.assertEqual(sa_row["total_deal_value"], 300.0)
		self.assertEqual(sa_row["won_deal_value"], 300.0)

		# Sales B sees only Sales B's Lead/Deal
		frappe.set_user(self.sales_b)
		sb_stats = get_campaign_stats(search=camp["campaign_code"])
		sb_row = sb_stats["campaigns"][0]
		self.assertEqual(sb_row["lead_count"], 1)
		self.assertEqual(sb_row["deal_count"], 1)
		self.assertEqual(sb_row["won_deal_count"], 0)
		self.assertEqual(sb_row["total_deal_value"], 700.0)
		self.assertEqual(sb_row["won_deal_value"], 0.0)

	def test_http_api_allows_get_and_post_for_authenticated_and_blocks_guest(self):
		import frappe.api
		from frappe.utils import set_request

		frappe.set_user("Administrator")
		for method in ("GET", "POST"):
			set_request(
				method=method,
				path="/api/method/doublet_crm.api.campaigns.get_campaign_stats",
			)
			response = frappe.api.handle(frappe.local.request)
			self.assertEqual(response.status_code, 200)
			payload = response.get_json().get("message")
			self.assertTrue(payload["permissions"]["create"])

		frappe.set_user("Guest")
		for method in ("GET", "POST"):
			set_request(
				method=method,
				path="/api/method/doublet_crm.api.campaigns.get_campaign_stats",
			)
			with self.assertRaises(frappe.PermissionError):
				frappe.api.handle(frappe.local.request)
