from __future__ import annotations

import base64
import csv
import io
import json
import math
from pathlib import Path

import frappe
from frappe.core.doctype.data_import.importer import (
	ImportFile,
	build_fields_dict_for_column_matching,
)
from frappe.tests.utils import FrappeTestCase
from frappe.utils import cint, cstr, flt

from doublet_crm.api.data_transfer import IMPORT_COLUMNS, validate_import_file
from doublet_crm.api.duplicate_merge import normalize_email, normalize_phone
from doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead import convert_lead
from doublet_crm.pricing import resolve_product_price
from doublet_crm.report_tools import export_report
from doublet_crm.reports import get_marketing_roi_journey

REPO_ROOT = Path(__file__).resolve().parents[1]
DATASETS_DIR = REPO_ROOT / "docs" / "datasets"

EXPECTED_CSV_FILES = (
	"01_campaigns.csv",
	"02_products_pricelists.csv",
	"03_companies_contacts.csv",
	"04_leads.csv",
	"05_deals.csv",
	"06_orders.csv",
)


class TestSampleDatasets(FrappeTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.rollback()
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.flags.in_import = False
		frappe.set_user("Administrator")
		frappe.db.rollback()
		super().tearDown()

	@staticmethod
	def _read_utf8_bom_csv(path: Path) -> tuple[list[str], list[dict[str, str]], bytes]:
		raw = path.read_bytes()
		if not raw.startswith(b"\xef\xbb\xbf"):
			raise AssertionError(f"{path} is missing UTF-8 BOM (EF BB BF).")
		text = raw.decode("utf-8-sig")
		reader = csv.DictReader(io.StringIO(text))
		headers = list(reader.fieldnames or [])
		rows = [{k: (v or "").strip() for k, v in row.items()} for row in reader]
		return headers, rows, raw

	def _ensure_master_prereqs(self, dataset_dir: Path, rows_by_file: dict[str, list[dict[str, str]]]):
		# Ensure Lead Sources used in CSVs exist
		sources = set()
		for fname in ("03_companies_contacts.csv", "04_leads.csv", "05_deals.csv", "06_orders.csv"):
			for row in rows_by_file[fname]:
				src = cstr(row.get("source")).strip()
				if src:
					sources.add(src)
		for src in sorted(sources):
			if not frappe.db.exists("DoubleT Lead Source", src):
				frappe.get_doc({"doctype": "DoubleT Lead Source", "source_name": src}).insert()

		# Ensure Product Categories exist
		for row in rows_by_file["02_products_pricelists.csv"]:
			cat = cstr(row.get("category")).strip()
			if cat and not frappe.db.exists("DoubleT Product Category", cat):
				frappe.get_doc({"doctype": "DoubleT Product Category", "category_name": cat}).insert()

		# Ensure Deal Stages exist on default pipeline
		from doublet_crm.patches.backfill_default_pipeline import ensure_default_pipeline

		default_pipeline = ensure_default_pipeline()
		stage_types = {
			"Won": ("WON", 90),
			"LOST": ("LOST", 100),
		}
		for row in rows_by_file["05_deals.csv"]:
			stg = cstr(row.get("stage")).strip()
			if stg and not frappe.db.exists("DoubleT Deal Stage", stg):
				stype, order_idx = stage_types.get(stg, ("OPEN", 20))
				frappe.get_doc(
					{
						"doctype": "DoubleT Deal Stage",
						"stage_name": stg,
						"pipeline": default_pipeline,
						"stage_type": stype,
						"sort_order": order_idx,
						"enabled": 1,
					}
				).insert()

		# Ensure Retail & Wholesale Price Lists exist
		for pl_name, is_def in (("Retail", 1), ("Wholesale", 0)):
			if not frappe.db.exists("DoubleT Price List", pl_name):
				has_default = bool(frappe.db.exists("DoubleT Price List", {"is_default": 1}))
				frappe.get_doc(
					{
						"doctype": "DoubleT Price List",
						"price_list_name": pl_name,
						"currency": "VND",
						"is_active": 1,
						"is_default": 0 if has_default else is_def,
					}
				).insert()

	def _assert_frappe_import_file_clean(self, doctype: str, csv_path: Path):
		imp_file = ImportFile(doctype, str(csv_path), import_type="Insert New Records", console=True)
		blocking_warnings = [w for w in imp_file.get_warnings() if w.get("type") != "info"]
		self.assertEqual(
			blocking_warnings,
			[],
			f"Unexpected Frappe Data Import warnings for {doctype} ({csv_path.name}): {blocking_warnings}",
		)

	def _import_dataset(self, folder_name: str) -> dict:
		dataset_dir = DATASETS_DIR / folder_name
		manifest = json.loads((dataset_dir / f"dataset_{folder_name}.json").read_text(encoding="utf-8"))

		rows_by_file: dict[str, list[dict[str, str]]] = {}
		raw_by_file: dict[str, bytes] = {}
		for fname in EXPECTED_CSV_FILES:
			_headers, rows, raw = self._read_utf8_bom_csv(dataset_dir / fname)
			rows_by_file[fname] = rows
			raw_by_file[fname] = raw

		self._ensure_master_prereqs(dataset_dir, rows_by_file)

		# Step 1: Campaigns (01_campaigns.csv)
		self._assert_frappe_import_file_clean("DoubleT Campaign", dataset_dir / "01_campaigns.csv")
		frappe.flags.in_import = True
		try:
			for row in rows_by_file["01_campaigns.csv"]:
				doc = frappe.get_doc(
					{
						"doctype": "DoubleT Campaign",
						"name": row["name"],
						"campaign_name": row["campaign_name"],
						"campaign_code": row["campaign_code"],
						"status": row["status"],
						"start_date": row["start_date"],
						"end_date": row["end_date"],
						"currency": row["currency"],
						"budget": flt(row["budget"]),
						"actual_cost": flt(row["actual_cost"]),
						"description": row["description"],
					}
				)
				doc.insert()
				self.assertEqual(doc.name, row["name"])

			# Step 2: Products & Retail/Wholesale Price Lists (02_products_pricelists.csv)
			self._assert_frappe_import_file_clean("DoubleT Product", dataset_dir / "02_products_pricelists.csv")
			retail_pl = frappe.get_doc("DoubleT Price List", "Retail")
			wholesale_pl = frappe.get_doc("DoubleT Price List", "Wholesale")
			existing_retail = {r.product: r for r in retail_pl.items}
			existing_wholesale = {r.product: r for r in wholesale_pl.items}

			for row in rows_by_file["02_products_pricelists.csv"]:
				prod = frappe.get_doc(
					{
						"doctype": "DoubleT Product",
						"sku": row["sku"],
						"product_name": row["product_name"],
						"product_kind": row["product_kind"],
						"category": row["category"],
						"currency": row["currency"],
						"price": flt(row["price"]),
						"is_active": cint(row["is_active"]),
						"description": row["description"],
					}
				)
				prod.insert()
				self.assertEqual(prod.name, row["sku"])

				if prod.name in existing_retail:
					existing_retail[prod.name].price = flt(row["retail_price"])
				else:
					retail_pl.append("items", {"product": prod.name, "price": flt(row["retail_price"])})

				if prod.name in existing_wholesale:
					existing_wholesale[prod.name].price = flt(row["wholesale_price"])
				else:
					wholesale_pl.append("items", {"product": prod.name, "price": flt(row["wholesale_price"])})

			retail_pl.save()
			wholesale_pl.save()

			# Step 3: Companies & Contacts (03_companies_contacts.csv)
			for row in rows_by_file["03_companies_contacts.csv"]:
				if row["company"] and row["company_name"]:
					comp = frappe.get_doc(
						{
							"doctype": "DoubleT Company",
							"name": row["company"],
							"company_name": row["company_name"],
							"tax_id": row["tax_id"],
							"phone": row["phone"],
							"email": row["email"],
							"website": row["website"],
							"address": row["address"],
							"industry": row["industry"],
							"size": row["size"],
							"company_owner": row["contact_owner"],
							"customer_segment": row["customer_segment"],
							"price_list": row["price_list"],
						}
					)
					comp.insert()
					self.assertEqual(comp.name, row["company"])
					self.assertEqual(comp.customer_segment, "Wholesale")

			# Validate Contact CSV directly through DoubleT CRM's DataImportModal backend validator
			contact_b64 = base64.b64encode(raw_by_file["03_companies_contacts.csv"]).decode("ascii")
			contact_val = validate_import_file("DoubleT Contact", contact_b64, "03_companies_contacts.csv")
			self.assertEqual(contact_val["error_rows"], 0, f"Contact CSV validation errors: {contact_val['errors']}")
			self.assertEqual(contact_val["duplicate_rows"], 0, f"Contact CSV duplicates: {contact_val['errors']}")
			self.assertEqual(contact_val["valid_rows"], len(rows_by_file["03_companies_contacts.csv"]))
			self._assert_frappe_import_file_clean("DoubleT Contact", dataset_dir / "03_companies_contacts.csv")

			for row in rows_by_file["03_companies_contacts.csv"]:
				cont = frappe.get_doc(
					{
						"doctype": "DoubleT Contact",
						"name": row["name"],
						"first_name": row["first_name"],
						"last_name": row["last_name"],
						"email": row["email"],
						"phone": row["phone"],
						"company": row["company"] or None,
						"job_title": row["job_title"],
						"source": row["source"],
						"contact_owner": row["contact_owner"],
						"customer_segment": row["customer_segment"],
						"price_list": row["price_list"],
						"address": row["address"],
						"notes": row["notes"],
					}
				)
				cont.insert()
				self.assertEqual(cont.name, row["name"])
				self.assertIn(cont.customer_segment, ("Retail", "Wholesale"))

			# Step 4: Leads (04_leads.csv) — validate through DataImportModal validator + mandatory UI UTM guard
			lead_b64 = base64.b64encode(raw_by_file["04_leads.csv"]).decode("ascii")
			lead_val = validate_import_file("DoubleT Lead", lead_b64, "04_leads.csv")
			self.assertEqual(lead_val["error_rows"], 0, f"Lead CSV validation errors: {lead_val['errors']}")
			self.assertEqual(lead_val["duplicate_rows"], 0, f"Lead CSV duplicates: {lead_val['errors']}")
			self.assertEqual(lead_val["valid_rows"], len(rows_by_file["04_leads.csv"]))
			self._assert_frappe_import_file_clean("DoubleT Lead", dataset_dir / "04_leads.csv")

			for row in rows_by_file["04_leads.csv"]:
				lead = frappe.get_doc(
					{
						"doctype": "DoubleT Lead",
						"name": row["name"],
						"first_name": row["first_name"],
						"last_name": row["last_name"],
						"email": row["email"],
						"phone": row["phone"],
						"company_name": row["company_name"],
						"source": row["source"],
						"campaign": row["campaign"],
						"utm_source": row["utm_source"],
						"utm_medium": row["utm_medium"],
						"utm_campaign": row["utm_campaign"],
						"utm_content": row["utm_content"],
						"utm_term": row["utm_term"],
						"status": row["status"],
						"lead_owner": row["lead_owner"],
						"notes": row["notes"],
					}
				)
				lead.flags.require_explicit_utm = True
				lead.insert()
				self.assertEqual(lead.name, row["name"])
				self.assertTrue(lead.utm_source and lead.utm_medium)
		finally:
			frappe.flags.in_import = False

		# Convert designated QUALIFIED leads via official convert_lead() business workflow
		for conv in manifest["lead_conversions"]:
			res = convert_lead(
				lead_name=conv["lead"],
				existing_contact=conv["existing_contact"],
				existing_company=conv["existing_company"] or None,
				create_company=0,
				create_deal=0,
			)
			self.assertEqual(res["contact"], conv["existing_contact"])
			self.assertEqual(frappe.db.get_value("DoubleT Lead", conv["lead"], "status"), "CONVERTED")

		# Step 5: Deals (05_deals.csv) — enforce UI mandatory UTM + Frappe Data Import check
		self._assert_frappe_import_file_clean("DoubleT Deal", dataset_dir / "05_deals.csv")
		frappe.flags.in_import = True
		try:
			for row in rows_by_file["05_deals.csv"]:
				deal = frappe.get_doc(
					{
						"doctype": "DoubleT Deal",
						"name": row["name"],
						"deal_title": row["deal_title"],
						"deal_type": row["deal_type"],
						"contact": row["contact"] or None,
						"company": row["company"] or None,
						"source_lead": row["source_lead"] or None,
						"currency": row["currency"],
						"amount": flt(row["amount"]),
						"stage": row["stage"],
						"expected_close_date": row["expected_close_date"],
						"deal_owner": row["deal_owner"],
						"source": row["source"],
						"campaign": row["campaign"],
						"utm_source": row["utm_source"],
						"utm_medium": row["utm_medium"],
						"utm_campaign": row["utm_campaign"],
						"lost_reason": row["lost_reason"] or None,
						"interested_products": [
							{
								"product": row["interested_products.product"],
								"quantity": flt(row["interested_products.quantity"]),
							}
						],
					}
				)
				deal.flags.require_explicit_utm = True
				deal.insert()
				self.assertEqual(deal.name, row["name"])
				self.assertTrue(deal.utm_source and deal.utm_medium)
		finally:
			frappe.flags.in_import = False

		# Step 6: Orders (06_orders.csv) — verify Price List pricing, Draft -> Confirmed/Completed transition & Journey Stage
		self._assert_frappe_import_file_clean("DoubleT Order", dataset_dir / "06_orders.csv")
		for row in rows_by_file["06_orders.csv"]:
			product_doc = frappe.get_doc("DoubleT Product", row["items.product"])
			resolved = resolve_product_price(
				product_doc,
				row["customer_type"],
				contact=row["contact"] or None,
				company=row["company"] or None,
				price_list=row["price_list"],
				target_currency=row["currency"],
				as_of_date=row["order_date"],
			)
			self.assertEqual(
				flt(resolved["price"]),
				flt(row["items.unit_price"]),
				f"Order item price mismatch for {row['items.product']} under {row['price_list']}",
			)

			order = frappe.get_doc(
				{
					"doctype": "DoubleT Order",
					"status": "Draft",
					"order_date": row["order_date"],
					"customer_type": row["customer_type"],
					"contact": row["contact"] or None,
					"company": row["company"] or None,
					"deal": row["deal"] or None,
					"price_list": row["price_list"],
					"currency": row["currency"],
					"order_source": row["order_source"],
					"source": row["source"],
					"campaign": row["campaign"],
					"utm_source": row["utm_source"],
					"utm_medium": row["utm_medium"],
					"notes": row["notes"],
					"items": [
						{
							"product": row["items.product"],
							"quantity": flt(row["items.quantity"]),
							"unit_price": flt(row["items.unit_price"]),
							"discount_type": row["items.discount_type"],
							"discount_percent": flt(row["items.discount_percent"]),
							"discount_amount": flt(row["items.discount_amount"]),
						}
					],
				}
			)
			order.insert()
			target_status = row["status"]
			if target_status == "Completed":
				order.status = "Confirmed"
				order.save()
				order.status = "Completed"
				order.save()
			else:
				order.status = target_status
				order.save()
			order.reload()
			self.assertIn(order.journey_stage, ("Acquisition", "Retention", "Development"))
			self.assertEqual(
				order.customer_segment_snapshot,
				"Wholesale" if row["price_list"] == "Wholesale" else "Retail",
			)

		return manifest

	def _assert_report_matches_expected(self, manifest: dict):
		exp = manifest["expected_metrics"]
		win = exp["report_window"]
		res = get_marketing_roi_journey(start_date=win["start_date"], end_date=win["end_date"])
		self.assertTrue(res["canonical_api_used"])

		# Check no NaN / Infinity anywhere in JSON serialization
		serialized = json.dumps(res, allow_nan=False)
		self.assertNotIn("NaN", serialized)
		self.assertNotIn("Infinity", serialized)

		# 1. Per-campaign ROI & aggregate over dataset's 4 campaigns
		camp_rows_by_id = {r["campaign"]: r for r in res["campaign_roi"]["rows"]}
		dataset_budget = dataset_actual = dataset_effective = dataset_rev = 0.0
		dataset_leads = dataset_deals = dataset_won = dataset_orders = 0

		for camp_id, c_exp in exp["campaigns"].items():
			self.assertIn(camp_id, camp_rows_by_id)
			row = camp_rows_by_id[camp_id]
			self.assertEqual(row["budget"], c_exp["budget"])
			self.assertEqual(row["actual_cost"], c_exp["actual_cost"])
			self.assertEqual(row["effective_cost"], c_exp["effective_cost"])
			self.assertEqual(row["cost_source"], c_exp["cost_source"])
			self.assertEqual(row["lead_count"], c_exp["lead_count"])
			self.assertEqual(row["deal_count"], c_exp["deal_count"])
			self.assertEqual(row["won_deal_count"], c_exp["won_deal_count"])
			self.assertEqual(row["order_count"], c_exp["order_count"])
			self.assertEqual(row["revenue"], c_exp["revenue"])
			if c_exp["roas"] is None:
				self.assertIsNone(row["roas"])
				self.assertIsNone(row["roi_percent"])
				self.assertIsNone(row["cpl"])
				self.assertIsNone(row["cac"])
			else:
				self.assertFalse(math.isnan(row["roas"]))
				self.assertEqual(row["roas"], c_exp["roas"])
				self.assertEqual(row["roi_percent"], c_exp["roi_percent"])

			dataset_budget += row["budget"]
			dataset_actual += row["actual_cost"]
			dataset_effective += row["effective_cost"]
			dataset_rev += row["revenue"]
			dataset_leads += row["lead_count"]
			dataset_deals += row["deal_count"]
			dataset_won += row["won_deal_count"]
			dataset_orders += row["order_count"]

		tot = exp["totals"]
		self.assertEqual(dataset_budget, tot["total_budget"])
		self.assertEqual(dataset_actual, tot["total_actual_cost"])
		self.assertEqual(dataset_effective, tot["total_effective_cost"])
		self.assertEqual(dataset_leads, tot["total_leads"])
		self.assertEqual(dataset_deals, tot["total_deals"])
		self.assertEqual(dataset_won, tot["won_deals"])
		self.assertEqual(dataset_orders, tot["total_orders"])
		self.assertEqual(dataset_rev, tot["total_revenue"])
		self.assertEqual(round(dataset_rev / dataset_effective, 2), tot["overall_roas"])
		self.assertEqual(round(((dataset_rev - dataset_effective) / dataset_effective) * 100.0, 2), tot["overall_roi_percent"])

		# 2. UTM Attribution (source_medium)
		utm_summary = res["utm_attribution"]["summary"]
		self.assertEqual(utm_summary["total_leads"], tot["total_leads"])
		self.assertEqual(utm_summary["total_deals"], tot["total_deals"])
		self.assertEqual(utm_summary["total_orders"], tot["total_orders"])
		self.assertEqual(utm_summary["total_revenue"], tot["total_revenue"])

		utm_rows = {r["key"]: r for r in res["utm_attribution"]["rows"]}
		for utm_key, u_exp in exp["utm_source_medium"].items():
			self.assertIn(utm_key, utm_rows)
			urow = utm_rows[utm_key]
			self.assertEqual(urow["lead_count"], u_exp["lead_count"])
			self.assertEqual(urow["deal_count"], u_exp["deal_count"])
			self.assertEqual(urow["order_count"], u_exp["order_count"])
			self.assertEqual(urow["revenue"], u_exp["revenue"])

		# 3. Customer Journey (Acquisition / Retention / Development & Retail / Wholesale)
		cj = res["customer_journey"]
		self.assertEqual(cj["summary"]["total_orders"], tot["total_orders"])
		self.assertEqual(cj["summary"]["total_revenue"], tot["total_revenue"])
		self.assertEqual(cj["summary"]["acquisition_orders"], exp["journey_stages"]["Acquisition"]["order_count"])
		self.assertEqual(cj["summary"]["retention_orders"], exp["journey_stages"]["Retention"]["order_count"])
		self.assertEqual(cj["summary"]["development_orders"], exp["journey_stages"]["Development"]["order_count"])
		self.assertEqual(cj["summary"]["repeat_order_rate"], exp["journey_stages"]["repeat_order_rate"])

		stages_by_name = {s["journey_stage"]: s for s in cj["stages"]}
		for stg_name in ("Acquisition", "Retention", "Development"):
			s_exp = exp["journey_stages"][stg_name]
			s_act = stages_by_name[stg_name]
			self.assertEqual(s_act["order_count"], s_exp["order_count"])
			self.assertEqual(s_act["unique_customers"], s_exp["unique_customers"])
			self.assertEqual(s_act["revenue"], s_exp["revenue"])
			self.assertEqual(s_act["order_share_percent"], s_exp["order_share_percent"])

		segs_by_name = {s["customer_segment"]: s for s in cj["by_segment"]}
		for seg_name in ("Retail", "Wholesale"):
			seg_exp = exp["segments"][seg_name]
			seg_act = segs_by_name[seg_name]
			self.assertEqual(seg_act["order_count"], seg_exp["order_count"])
			self.assertEqual(seg_act["revenue"], seg_exp["revenue"])
			self.assertEqual(seg_act["acquisition_orders"], seg_exp["acquisition_orders"])
			self.assertEqual(seg_act["retention_orders"], seg_exp["retention_orders"])
			self.assertEqual(seg_act["development_orders"], seg_exp["development_orders"])

		# 4. CSV Report Export check (BOM + zero-cost N/A + no NaN)
		csv_export = export_report(
			"marketing-roi",
			{"start_date": win["start_date"], "end_date": win["end_date"]},
		)
		self.assertTrue(csv_export["content"].startswith("\ufeff"))
		self.assertNotIn("NaN", csv_export["content"])
		self.assertNotIn("Infinity", csv_export["content"])
		return csv_export["content"]

	def test_import_fnb_dataset(self):
		manifest = self._import_dataset("fnb")
		exported_csv = self._assert_report_matches_expected(manifest)

		# Confirm zero-cost campaign CAMP-FNB-04 renders N/A in CSV export
		exported_rows = list(csv.DictReader(io.StringIO(exported_csv.lstrip("\ufeff"))))
		zero_row = next(
			r for r in exported_rows if r["section"] == "campaign_roi" and r["campaign"] == "CAMP-FNB-04"
		)
		self.assertEqual(zero_row["roas"], "N/A")
		self.assertEqual(zero_row["roi_percent"], "N/A")

		# Confirm full lead status diversity including CONVERTED
		lead_statuses = set(
			frappe.get_all(
				"DoubleT Lead",
				filters={"name": ["like", "LEAD-FNB-%"]},
				pluck="status",
			)
		)
		self.assertTrue({"NEW", "CONTACTED", "QUALIFIED", "CONVERTED"}.issubset(lead_statuses))

	def test_import_ecommerce_dataset(self):
		manifest = self._import_dataset("ecommerce")
		self._assert_report_matches_expected(manifest)

		# Confirm repeat buyer CONT-ECM-01 reached Development lifecycle_stage after 3rd order
		self.assertEqual(
			frappe.db.get_value("DoubleT Contact", "CONT-ECM-01", "lifecycle_stage"),
			"Development",
		)
		self.assertEqual(
			frappe.db.get_value("DoubleT Contact", "CONT-ECM-02", "lifecycle_stage"),
			"Retention",
		)

	def test_csv_and_json_consistency(self):
		frappe_maps = {
			dt: build_fields_dict_for_column_matching(dt)
			for dt in (
				"DoubleT Campaign",
				"DoubleT Product",
				"DoubleT Price List",
				"DoubleT Company",
				"DoubleT Contact",
				"DoubleT Lead",
				"DoubleT Deal",
				"DoubleT Order",
			)
		}

		global_phones: set[str] = set()
		global_emails: set[str] = set()
		global_skus: set[str] = set()
		global_campaign_codes: set[str] = set()

		json_key_map = {
			"01_campaigns.csv": "campaigns",
			"02_products_pricelists.csv": "products",
			"03_companies_contacts.csv": "companies_contacts",
			"04_leads.csv": "leads",
			"05_deals.csv": "deals",
			"06_orders.csv": "orders",
		}

		for folder in ("fnb", "ecommerce"):
			dataset_dir = DATASETS_DIR / folder
			self.assertTrue(dataset_dir.is_dir(), f"Missing dataset folder: {dataset_dir}")
			json_path = dataset_dir / f"dataset_{folder}.json"
			readme_path = dataset_dir / "README.md"
			self.assertTrue(json_path.is_file(), f"Missing JSON file: {json_path}")
			self.assertTrue(readme_path.is_file(), f"Missing README.md: {readme_path}")

			manifest = json.loads(json_path.read_text(encoding="utf-8"))
			readme_text = readme_path.read_text(encoding="utf-8")

			# Check README documents key expected metrics
			tot = manifest["expected_metrics"]["totals"]
			self.assertIn(f"{int(tot['total_effective_cost']):,}", readme_text)
			self.assertIn(f"{int(tot['total_revenue']):,}", readme_text)
			self.assertIn(f"{tot['overall_roas']:.2f}x", readme_text)

			for csv_name in EXPECTED_CSV_FILES:
				csv_path = dataset_dir / csv_name
				self.assertTrue(csv_path.is_file(), f"Missing CSV file: {csv_path}")
				headers, rows, _raw = self._read_utf8_bom_csv(csv_path)
				self.assertGreater(len(rows), 0, f"{csv_path} has no rows")

				# Check 1-to-1 parity with JSON manifest
				json_rows = manifest[json_key_map[csv_name]]
				self.assertEqual(len(rows), len(json_rows), f"Row count mismatch in {csv_path}")
				for csv_row, json_row in zip(rows, json_rows):
					for h in headers:
						self.assertEqual(
							cstr(csv_row[h]),
							cstr(json_row.get(h, "")),
							f"Value mismatch in {csv_path} field '{h}'",
						)

				# Check exact template header compliance
				if csv_name == "01_campaigns.csv":
					for h in headers:
						self.assertIn(h, frappe_maps["DoubleT Campaign"], f"Unmapped Campaign header: {h}")
					for r in rows:
						self.assertNotIn(r["campaign_code"], global_campaign_codes)
						global_campaign_codes.add(r["campaign_code"])

				elif csv_name == "02_products_pricelists.csv":
					for h in headers:
						if h not in ("retail_price", "wholesale_price"):
							self.assertIn(h, frappe_maps["DoubleT Product"], f"Unmapped Product header: {h}")
					self.assertEqual(len(manifest["price_lists"]["Retail"]), len(rows))
					self.assertEqual(len(manifest["price_lists"]["Wholesale"]), len(rows))
					for r in rows:
						self.assertNotIn(r["sku"], global_skus)
						global_skus.add(r["sku"])
						self.assertGreater(flt(r["retail_price"]), flt(r["wholesale_price"]))

				elif csv_name == "03_companies_contacts.csv":
					self.assertTrue(
						set(IMPORT_COLUMNS["DoubleT Contact"]).issubset(set(headers)),
						f"Missing DataImportModal Contact columns in {csv_path}",
					)
					for h in headers:
						self.assertTrue(
							h in frappe_maps["DoubleT Contact"] or h in frappe_maps["DoubleT Company"],
							f"Unmapped Company/Contact header: {h}",
						)
					for r in rows:
						self.assertIn(r["customer_segment"], ("Retail", "Wholesale"))
						self.assertIn(r["price_list"], ("Retail", "Wholesale"))
						ph = normalize_phone(r["phone"])
						em = normalize_email(r["email"])
						self.assertTrue(ph and em)
						self.assertNotIn(ph, global_phones)
						self.assertNotIn(em, global_emails)
						global_phones.add(ph)
						global_emails.add(em)

				elif csv_name == "04_leads.csv":
					self.assertTrue(
						set(IMPORT_COLUMNS["DoubleT Lead"]).issubset(set(headers)),
						f"Missing DataImportModal Lead columns in {csv_path}",
					)
					for h in headers:
						self.assertIn(h, frappe_maps["DoubleT Lead"], f"Unmapped Lead header: {h}")
					for r in rows:
						self.assertTrue(r["utm_source"] and r["utm_source"] == r["utm_source"].lower())
						self.assertTrue(r["utm_medium"] and r["utm_medium"] == r["utm_medium"].lower())
						self.assertTrue(r["source"] and r["campaign"])
						ph = normalize_phone(r["phone"])
						em = normalize_email(r["email"])
						self.assertTrue(ph and em)
						self.assertNotIn(ph, global_phones)
						self.assertNotIn(em, global_emails)
						global_phones.add(ph)
						global_emails.add(em)

				elif csv_name == "05_deals.csv":
					for h in headers:
						self.assertIn(h, frappe_maps["DoubleT Deal"], f"Unmapped Deal header: {h}")
					for r in rows:
						self.assertTrue(r["utm_source"] and r["utm_source"] == r["utm_source"].lower())
						self.assertTrue(r["utm_medium"] and r["utm_medium"] == r["utm_medium"].lower())
						self.assertTrue(r["source"] and r["campaign"])

				elif csv_name == "06_orders.csv":
					for h in headers:
						self.assertIn(h, frappe_maps["DoubleT Order"], f"Unmapped Order header: {h}")
					for r in rows:
						self.assertTrue(r["utm_source"] and r["utm_source"] == r["utm_source"].lower())
						self.assertTrue(r["utm_medium"] and r["utm_medium"] == r["utm_medium"].lower())
						self.assertIn(r["price_list"], ("Retail", "Wholesale"))
						self.assertIn(r["status"], ("Confirmed", "Completed"))
