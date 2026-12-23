# GVHD-2312 Review & Verification Record

- **Batch:** `GVHD-2312` · Marketing Tracking (UTM / Cost / Lifecycle) + Direct Deal-to-Order & Auto Price List
- **Owner:** Tuyền
- **Branch:** `feat/gvhd-marketing-tracking-direct-order`
- **Baseline:** `origin/main` (`b48e84a`)
- **Ngày:** 23/12/2026
- **Trạng thái:** `HANDOFF / READY FOR REVIEW` (Manual Browser QA: `NOT RUN`)

---

## 1. Tóm tắt triển khai

### Phần A (P0 · Tracking Marketing, Chi phí Campaign & Hành trình KH)
- **`doublet_crm/marketing_attribution.py`:** chuẩn hóa UTM viết thường (`normalize_utm_value`), bảng suy luận mặc định theo `source` (`infer_utm_defaults`), `is_ui_request()` chặn cả `form_dict.cmd` lẫn REST API `/api/resource/DoubleT Lead` & `/api/resource/DoubleT Deal` khi thiếu `utm_source`/`utm_medium`, đồng thời tự động fallback an toàn cho webhook/inbound/n8n/import/test.
- **Schema additive:**
  - `DoubleT Campaign`: thêm `actual_cost`, `base_actual_cost` (`effective_cost = base_actual_cost if > 0 else base_budget`).
  - `DoubleT Order`: thêm `price_list`, 4 trường attribution bất biến (`source`, `campaign`, `utm_source`, `utm_medium`), `customer_segment_snapshot`, `journey_stage`.
  - `DoubleT Contact` & `DoubleT Company`: thêm `customer_segment` (`Retail` / `Wholesale`, mặc định `Retail`) và `lifecycle_stage` (read-only).
  - `DoubleT Pricing Settings`: thêm tùy chọn `retail_price_list`, `wholesale_price_list`.
- **Migration patch:** `doublet_crm/patches/backfill_marketing_attribution.py` (đã đăng ký `patches.txt`, idempotent).
- **Lifecycle engine:** tính `Acquisition` (đơn hợp lệ đầu tiên), `Development` (≥ +20% TB đơn trước, category mới, hoặc nâng hạng `Retail → Wholesale`), `Retention` (các đơn mua lại còn lại); đồng bộ tự động `lifecycle_stage` khi đổi trạng thái đơn.
- **API riêng cho Reports:** `doublet_crm/api/marketing.py` (`get_campaign_roi_report`, `get_utm_attribution_report`, `get_customer_journey_report`, `get_utm_suggestions`) + contract [MARKETING_ATTRIBUTION_CONTRACT.md](../features/reports/MARKETING_ATTRIBUTION_CONTRACT.md) — không sửa `reports.py` hay code Contact Center của Thư.
- **Mở rộng `doublet_crm/api/campaigns.py`:** hỗ trợ lưu `actual_cost`, trả `order_count`, `order_revenue`, `roas`, `roi_percent`.

### Phần B (P1 · Retail/Wholesale, Auto Price List & Direct Deal-to-Order)
- **`doublet_crm/pricing.py`:** mở rộng `resolve_price_list()` ưu tiên `manual → company → contact → segment (Retail/Wholesale) → default → none` + API `get_resolved_price_list`.
- **`doublet_crm/doublet_crm/doctype/doublet_order/doublet_order.py`:** bổ sung `get_deal_order_prefill(deal)` và `create_order_from_deal(deal, items=None, price_list=None, order_date=None, notes=None)` (chặn Deal `LOST`, kiểm quyền đọc Deal + tạo Order, kế thừa Customer/Price List/4 trường attribution); giữ nguyên luồng `Quotation → Order`.
- **`doublet_crm/woocommerce.py`:** gán snapshot `source`, `utm_source="woocommerce"`, `utm_medium="ecommerce"` khi tạo `DoubleT Order` từ WooCommerce.

### Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0)
- Shared: `frontend/src/utils/marketingAttribution.js`, `frontend/src/components/Marketing/UtmFieldsGroup.vue` (tái sử dụng trên `LeadCreateModal.vue`, `DealCreateModal.vue`, `DealCreateView.vue`, `CampaignAttributionSection.vue`).
- Campaigns: `CampaignModal.vue` (`actual_cost`), `CampaignsView.vue` (`Actual Cost`, `Order Revenue`, `ROAS` / `ROI`).
- Contact/Company: `DoubleTContactDataPanel.vue`, `DoubleTEntityDetail.vue` (`customer_segment` select `Retail`/`Wholesale` + `lifecycle_stage` read-only).
- Direct Deal → Order: `DealDetailView.vue` (nút **Create Order** có gate quyền & stage != `LOST`), `OrderForm.vue` (prefill từ `get_deal_order_prefill`, `Price List` auto-resolve & override lúc `Draft`, khối **Marketing & Journey**, nút **Back to Deal**).
- `doublet_crm/translations/vi.csv`: bổ sung 30 key tiếng Việt (0 missing keys).

---

## 2. Verification Matrix

| Hạng mục | Site / Runtime | Lệnh / Phạm vi | Kết quả |
| --- | --- | --- | --- |
| Python syntax | Local | `python -m py_compile` (14 files) | **PASS** |
| Backup DB | `baseline-qa-v2.localhost` | `bench --site baseline-qa-v2.localhost backup` (`20261223_122632`, `529.5KiB`) | **PASS** |
| Migrate | `baseline-qa-v2.localhost` | `bench --site baseline-qa-v2.localhost migrate` (`backfill_marketing_attribution` `0.151s`) | **PASS** |
| Patch Idempotency | `baseline-qa-v2.localhost` | 2 lần liên tiếp `bench execute doublet_crm.marketing_attribution.backfill_all_marketing_attribution` (cả 2 đều trả về `0` cho mọi key) | **PASS** |
| Backend Focused | `baseline-qa-v2.localhost` | `test_marketing_attribution` **6/6**, `test_direct_deal_order` **2/2**, `test_doublet_order` **21/21**, `test_pricing` **15/15** | **PASS (44/44)** |
| Backend Regression | `baseline-qa-v2.localhost` | `test_doublet_lead` **21/21**, `test_doublet_deal` **29/29**, `test_doublet_quotation` **27/27**, `test_woocommerce` **24/24** | **PASS (101/101)** |
| Frontend Focused + i18n | Local Node | `marketingAttribution.test.mjs`, `directDealOrder.test.mjs`, `translation.test.mjs`, `dealContext.test.mjs` | **PASS (18/18)** |
| Production Build | `crm-frappe-1` | `vite build --base=/assets/doublet_crm/frontend/` (`2,591 modules`, `1m 2s`) | **PASS** |
| Manual Browser QA | Chrome `100%` (`1440×900`, `1366×768`, `1024×768`, `390×844`) | Chưa chạy | **NOT RUN** |

---

## 4. Quick Polish — 3 UI Gaps (23/12/2026)

1. **`PriceListsView.vue` + `SegmentPriceListsModal.vue`:** bổ sung nút **Bảng giá theo phân khúc** (`Segment Price Lists`) cạnh `Currency & Exchange Rates` cho phép chọn & lưu `retail_price_list` và `wholesale_price_list` (lọc `is_active: 1`) qua API hẹp `doublet_crm.pricing.get_segment_price_list_settings` / `update_segment_price_list_settings` (`Guest`/`Sales User` bị chặn `HTTP 403`, chỉ `Admin` / `System Manager` / `Sales Manager` được sửa).
2. **`QuotationForm.vue`:** đồng bộ gọi `doublet_crm.pricing.get_resolved_price_list` khi đổi `customer_type`, `company` hoặc `contact` ở trạng thái `Draft` (khi chưa chọn tay `price_list`), hiển thị ghi chú nguồn áp dụng (`priceListSourceLabel`) đồng nhất với `OrderForm.vue`.
3. **`OrderForm.vue`:** hiển thị thêm nhãn **Chiến dịch** (`Campaign`) trong thanh `Marketing & Journey` khi `doc.campaign` có giá trị (chỉ lộ `campaign_name` khi caller có quyền đọc `DoubleT Campaign`, ngược lại hiển thị `Chiến dịch bị hạn chế quyền`).
4. **i18n:** bổ sung 8 key mới vào `doublet_crm/translations/vi.csv` (`translation.test.mjs` **5/5 PASS**, 0 missing keys).
5. **Verification sau Quick Polish:**
   - Backend (`baseline-qa-v2.localhost`): `test_pricing` **15/15 PASS**, `test_direct_deal_order` **3/3 PASS** (thêm `test_segment_price_list_settings_rbac`).
   - Frontend: `directDealOrder.test.mjs` **5/5 PASS**, `marketingAttribution.test.mjs` **4/4 PASS**, `translation.test.mjs` **5/5 PASS**, `quotation.test.mjs` **13/13 PASS**.
   - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2,592 modules`, `1m 7s`; symlink `frontend/node_modules` đã dọn sạch).

---

## 3. Hướng dẫn kiểm tra tay (Manual Guide)


1. **UTM bắt buộc trên UI Lead / Deal:** mở Create Lead / Create Deal → chọn `Source` (VD: `Facebook Ads`) → xác nhận tự gợi ý `facebook` / `cpc`; xóa trắng `UTM Source` rồi bấm lưu → phải báo lỗi `Bắt buộc nhập UTM Source và UTM Medium.`.
2. **Campaign Actual Cost & ROI/ROAS:** mở `/campaigns` → sửa 1 Campaign có Order `Confirmed`/`Completed`, nhập `Actual Cost` → kiểm tra cột `Order Revenue`, `ROAS`, `ROI` cập nhật đúng.
3. **Contact / Company `Retail` / `Wholesale`:** mở Contact hoặc Company → đổi `Customer Segment` sang `Wholesale` → tạo Order mới → kiểm tra `Price List` tự áp dụng bảng giá Wholesale (nếu cấu hình) hoặc ưu tiên Company → Contact → Default.
4. **Direct Deal → Order:** mở Deal (`OPEN`/`WON`, không phải `LOST`) → bấm **Tạo Đơn hàng** → kiểm tra `OrderForm` prefill đầy đủ khách hàng, `Price List`, sản phẩm quan tâm; lưu Order → xác nhận hiển thị **Marketing & Journey** (`source`, `utm_source`, `utm_medium`, `customer_segment`) và nút **Quay lại Cơ hội**.
5. **Lifecycle Stage:** Confirm đơn đầu (`Acquisition`) → tạo & Confirm đơn thứ 2 giá trị tương đương (`Retention`) → tạo & Confirm đơn thứ 3 giá trị ≥ +20% hoặc nhóm SP mới (`Development`) → mở lại Contact/Company kiểm tra `Lifecycle Stage` cập nhật thành `Development`.
