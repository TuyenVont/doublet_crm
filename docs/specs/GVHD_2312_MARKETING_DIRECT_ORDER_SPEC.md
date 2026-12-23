# GVHD-2312 · Marketing Tracking (UTM / Cost / Lifecycle) + Direct Deal-to-Order & Auto Price List

- **Batch / Luồng:** `GVHD-2312` · Marketing Tracking (UTM / Cost / Lifecycle) + Direct Deal-to-Order & Auto Price List
- **Owner:** Tuyền
- **Branch:** `feat/gvhd-marketing-tracking-direct-order`
- **Baseline:** `origin/main` (`b48e84a`)
- **Trạng thái đặc tả:** `PLAN_ONLY / READY FOR APPROVAL` (chế độ `DOCS-ONLY`; chờ Tuyền duyệt trước khi chạy `IMPLEMENT`)
- **Tài liệu tham chiếu:** `AGENTS.md`, `docs/CURRENT_TASK.md`, `docs/architecture/PERMISSION_MODEL.md`, `docs/architecture/UI_DESIGN_STANDARD.md` (v1.0), `docs/features/reports/MARKETING_ATTRIBUTION_CONTRACT.md`.

---

## 0. Tóm tắt khảo sát AS-IS & Graphify Evidence

- **Graphify:** `USED` + `FALLBACK` (chế độ chỉ đọc, không rebuild Graphify):
  - **Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** truy vấn các thực thể `doublet_campaign`, `doublet_lead`, `doublet_deal`, `doublet_order`, `doublet_quotation`, `doublet_contact`, `doublet_company`, `doublet_price_list`, `pricing.py`, `woocommerce`, `zalo_oa`, `email_inbound`, `n8n` → định vị `doublet_lead.py`, `doublet_deal.py`, `doublet_order.py`, `doublet_quotation.py`, `doublet_contact.py`, `doublet_company.py`, `doublet_price_list.py`, `pricing.py`, `zalo_oa.py`, cùng các bộ test tương ứng.
  - **Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** truy vấn `DealDetailView`, `OrderForm`, `QuotationForm`, `DealCreateView`, `LeadCreate`, `FrappeLead`, `ContactDetailView`, `CompanyDetailView`, `DoubleTEntityDetail` → định vị `DealDetailView.vue`, `OrderForm.vue`, `QuotationForm.vue`, `LeadCreateModal.vue`, `FrappeLead.vue`, `ContactDetailView.vue`, `CompanyDetailView.vue`, `DoubleTEntityDetail.vue`, `router.js`.
  - **Fallback có giới hạn (file mới hơn snapshot Graphify):** đối chiếu trực tiếp `doublet_campaign.json`, `doublet_campaign.py`, `doublet_crm/api/campaigns.py`, `doublet_lead.json`, `doublet_deal.json`, `doublet_order.json`, `doublet_order_item.json`, `doublet_quotation.json`, `doublet_contact.json`, `doublet_company.json`, `doublet_price_list.json`, `doublet_pricing_settings.json`, `doublet_product.json`, `doublet_crm/reports.py`, `doublet_crm/patches.txt`, `doublet_crm/woocommerce.py`, `doublet_crm/zalo_workflow.py`, `doublet_crm/email_inbound.py`, `doublet_crm/api/n8n.py`, `frontend/src/pages/DealCreateView.vue`, `frontend/src/components/Modals/DealCreateModal.vue`, `frontend/src/components/Modals/CampaignModal.vue`, `frontend/src/components/CampaignAttributionSection.vue`, `frontend/src/components/Contact/DoubleTContactDataPanel.vue`.

- **AS-IS chính cần lưu ý:**
  1. `DoubleT Lead` và `DoubleT Deal` **đã có** các trường `source`, `campaign`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`, nhưng đều không bắt buộc và chưa chuẩn hóa viết thường; trên UI (`LeadCreateModal.vue`, `DealCreateModal.vue`) đang ẩn trong `<details>` tùy chọn, còn `DealCreateView.vue` chưa hiển thị Campaign/UTM.
  2. `DoubleT Lead.convert_lead()` đã sao chép `source`, `campaign`, `utm_*` sang `DoubleT Deal`, nhưng `DoubleT Order` **chưa có** 4 trường attribution (`source`, `campaign`, `utm_source`, `utm_medium`) và chưa có snapshot bất biến.
  3. `DoubleT Campaign` đã có `budget`, `currency`, `exchange_rate`, `base_budget`, nhưng **chưa có** `actual_cost` / `base_actual_cost`; `api/campaigns.py` mới thống kê Lead/Deal, chưa tính ROI/ROAS theo doanh thu `DoubleT Order`.
  4. `DoubleT Order`, `DoubleT Contact`, `DoubleT Company` chưa có trường hành trình `journey_stage` / `lifecycle_stage` (`Acquisition / Retention / Development`).
  5. `DoubleT Contact` và `DoubleT Company` **đã có** trường `price_list` (`Link → DoubleT Price List`), và `pricing.py` đã có `resolve_price_list()` theo thứ tự `explicit → Company → Contact → Pricing Settings.default_price_list`, nhưng **chưa có** phân loại `Retail / Wholesale` (`customer_segment`), chưa có cấu hình Price List mặc định theo phân khúc, và `DoubleT Order` / `OrderForm.vue` chưa có trường `price_list` để tự ánh xạ hoặc cho Sales đổi tay.
  6. `DealDetailView.vue` hiện chỉ có luồng tạo `Quotation → Order`, chưa có nút **Tạo Đơn hàng** trực tiếp từ Deal và chưa có API `create_order_from_deal`.

---

## 1. Phạm vi & Ranh giới bắt buộc

- **Thuộc phạm vi `GVHD-2312` (Owner: Tuyền):**
  - **Phần A (P0):** Chuẩn hóa & bắt buộc `utm_source` / `utm_medium` trên UI Lead/Deal + fallback tự động cho webhook/luồng tự động + migration backfill; kế thừa & snapshot bất biến 4 trường (`source`, `campaign`, `utm_source`, `utm_medium`) qua `Lead → Deal → Order`; bổ sung `actual_cost` trên `DoubleT Campaign` & tính ROI/ROAS theo doanh thu Order; phân loại hành trình `Acquisition / Retention / Development` trên Order/Contact/Company; API Contract riêng tại `doublet_crm/api/marketing.py` + tài liệu [MARKETING_ATTRIBUTION_CONTRACT.md](../features/reports/MARKETING_ATTRIBUTION_CONTRACT.md).
  - **Phần B (P1):** Phân loại `Retail / Wholesale` trên Contact & Company; tự động ánh xạ `DoubleT Price List` theo thứ tự ưu tiên (vẫn cho Sales đổi tay trên Quotation/Order); tạo `DoubleT Order` trực tiếp từ `DoubleT Deal` (nút **Tạo Đơn hàng** trên `DealDetailView.vue` + API backend), giữ nguyên luồng `Quotation → Order`.
- **Ranh giới tuyệt đối (KHÔNG vi phạm):**
  - **KHÔNG** sửa `apps/frappe/`, **KHÔNG** dùng `crm.api.*`, **KHÔNG** tạo dependency vào Frappe CRM / ERPNext.
  - **KHÔNG** sửa `doublet_crm/reports.py`, UI Reports hay code Contact Center (`zalo_workflow.py`, `email_inbound.py`, `zalo_oa.py`, `api/contact_center.py`, các view Inbox/Reports của Thư).
  - Giữ nguyên 8 file dirty có sẵn ngoài scope trong worktree; không reset/restore/clean.

---

## 2. Schema, DocType & Migration Backfill

Tất cả thay đổi schema đều là **additive** (không xóa/đổi tên cột cũ, không đặt `reqd: 1` cứng trên cột mới/UTM trong JSON để tránh vỡ webhook và test cũ).

### 2.1 `DoubleT Campaign`
| Fieldname | Fieldtype | Cấu hình | Ghi chú |
| --- | --- | --- | --- |
| `actual_cost` | `Currency` | `default: "0"`, `precision: "2"`, label `"Actual Cost"` | Chi phí thực tế đã chi; không cho số âm (`< 0`). Giữ nguyên `budget` |
| `base_actual_cost` | `Currency` | `default: "0"`, `precision: "2"`, `read_only: 1`, label `"Base Actual Cost"` | Quy đổi theo cùng `exchange_rate` của Campaign trong `DoubleTCampaign.validate()` |

- **Quy tắc tính chi phí hiệu lực (`effective_cost`):**
  - `effective_cost = base_actual_cost if flt(base_actual_cost) > 0 else flt(base_budget)` (tính theo `base_currency` để cộng gộp đa tiền tệ chính xác).

### 2.2 `DoubleT Order`
| Fieldname | Fieldtype | Cấu hình | Ghi chú |
| --- | --- | --- | --- |
| `price_list` | `Link` | `options: "DoubleT Price List"`, label `"Price List"` | Tự ánh xạ khi tạo Draft, cho phép Sales đổi tay lúc Draft; khóa trong `LOCKED_FIELDS` sau khi rời Draft |
| `source` | `Link` | `options: "DoubleT Lead Source"`, `read_only: 1`, `no_copy: 1`, `search_index: 1` | Snapshot bất biến nguồn Lead/Deal/Kênh tại thời điểm tạo Order |
| `campaign` | `Link` | `options: "DoubleT Campaign"`, `read_only: 1`, `no_copy: 1`, `search_index: 1` | Snapshot bất biến chiến dịch |
| `utm_source` | `Data` | `length: 140`, `read_only: 1`, `no_copy: 1`, `search_index: 1` | Snapshot bất biến `utm_source` (chữ thường) |
| `utm_medium` | `Data` | `length: 140`, `read_only: 1`, `no_copy: 1`, `search_index: 1` | Snapshot bất biến `utm_medium` (chữ thường) |
| `customer_segment_snapshot` | `Select` | `options: "\nRetail\nWholesale"`, `read_only: 1`, `no_copy: 1` | Snapshot phân khúc khách hàng lúc chốt đơn (phục vụ nhận diện nâng hạng `Retail → Wholesale`) |
| `journey_stage` | `Select` | `options: "\nAcquisition\nRetention\nDevelopment"`, `read_only: 1`, `no_copy: 1`, `search_index: 1` | Phân loại hành trình của đơn hàng hợp lệ (`Confirmed` / `Completed`); `Draft`/`Cancelled` để rỗng |

- **Tính bất biến (Immutability) trên `DoubleTOrder.validate()`:**
  - Bộ 4 trường `ATTRIBUTION_FIELDS = ("source", "campaign", "utm_source", "utm_medium")` chỉ được thiết lập khi tạo mới (`not previous`). Sau khi Order đã lưu, mọi nỗ lực ghi đè từ client (trừ migration patch có cờ `flags.allow_attribution_backfill`) đều bị chặn bằng `frappe.ValidationError`.
  - Việc sửa `source`/`campaign`/`utm_*` trên `Lead` hoặc `Deal` sau khi Order đã tạo **không bao giờ** thay đổi snapshot trên `DoubleT Order`.

### 2.3 `DoubleT Contact` & `DoubleT Company`
| DocType | Fieldname | Fieldtype | Cấu hình | Ghi chú |
| --- | --- | --- | --- | --- |
| `DoubleT Contact` | `customer_segment` | `Select` | `options: "Retail\nWholesale"`, `default: "Retail"`, `in_list_view: 1`, `search_index: 1`, label `"Customer Segment"` | Phân loại khách lẻ / khách sỉ |
| `DoubleT Contact` | `lifecycle_stage` | `Select` | `options: "\nAcquisition\nRetention\nDevelopment"`, `read_only: 1`, `no_copy: 1`, `search_index: 1`, label `"Lifecycle Stage"` | Đồng bộ tự động từ `journey_stage` của đơn hợp lệ gần nhất |
| `DoubleT Company` | `customer_segment` | `Select` | `options: "Retail\nWholesale"`, `default: "Retail"`, `in_list_view: 1`, `search_index: 1`, label `"Customer Segment"` | Phân loại doanh nghiệp lẻ / sỉ |
| `DoubleT Company` | `lifecycle_stage` | `Select` | `options: "\nAcquisition\nRetention\nDevelopment"`, `read_only: 1`, `no_copy: 1`, `search_index: 1`, label `"Lifecycle Stage"` | Đồng bộ tự động từ `journey_stage` của đơn hợp lệ gần nhất |

### 2.4 `DoubleT Pricing Settings` (Additive, tùy chọn)
| Fieldname | Fieldtype | Cấu hình | Ghi chú |
| --- | --- | --- | --- |
| `retail_price_list` | `Link` | `options: "DoubleT Price List"`, label `"Default Retail Price List"` | Tùy chọn: bảng giá mặc định cho phân khúc `Retail` khi Company/Contact chưa gán riêng |
| `wholesale_price_list` | `Link` | `options: "DoubleT Price List"`, label `"Default Wholesale Price List"` | Tùy chọn: bảng giá mặc định cho phân khúc `Wholesale` khi Company/Contact chưa gán riêng |

### 2.5 Migration Patch (Idempotent)
Đăng ký `doublet_crm.patches.backfill_marketing_attribution` trong `[post_model_sync]` của `doublet_crm/patches.txt`:
1. **Backfill `customer_segment`:** Gán `"Retail"` cho mọi `DoubleT Contact` và `DoubleT Company` có `customer_segment` rỗng/NULL.
2. **Backfill `utm_source` & `utm_medium` trên `DoubleT Lead` và `DoubleT Deal`:**
   - Chuẩn hóa viết thường các giá trị đang có.
   - Với bản ghi còn trống 1 hoặc 2 trường: tự suy luận theo bảng ánh xạ `source` (mục 3.1), fallback `("direct", "direct")`.
3. **Backfill 4 trường Attribution & `customer_segment_snapshot` trên `DoubleT Order` cũ:**
   - Thứ tự suy luận: `order.deal` → `order.quotation → quotation.deal` → nếu `order_source == "WooCommerce"` gán `("WooCommerce", None, "woocommerce", "ecommerce")` → `contact.source` + suy luận UTM → `("direct", "direct")`.
   - Gán `customer_segment_snapshot` từ `Company.customer_segment` (nếu `COMPANY`) hoặc `Contact.customer_segment` (nếu `PERSONAL`), mặc định `"Retail"`.
4. **Backfill `journey_stage` (Order) & `lifecycle_stage` (Contact/Company):**
   - Duyệt toàn bộ `DoubleT Order` có `status IN ("Confirmed", "Completed")` theo thứ tự `order_date ASC, creation ASC, name ASC`, tính deterministic `journey_stage` và cập nhật `lifecycle_stage` mới nhất cho từng `Company`/`Contact`.
   - Patch phải chạy lại nhiều lần không sai lệch dữ liệu (idempotent) và ghi nhận kết quả bằng `frappe.db.set_value(..., update_modified=False)`.

---

## 3. Nghiệp vụ chi tiết & Quy tắc Backend

### 3.1 Chuẩn hóa UTM, Bắt buộc từ UI & Fallback tự động (`doublet_crm/marketing_attribution.py`)
- **Chuẩn hóa:** Mọi `utm_source`, `utm_medium` lưu xuống DB đều qua `normalize_utm_value(val)`: `cstr(val).strip().lower()`.
- **Bảng gợi ý & ánh xạ mặc định theo `source` (`DoubleT Lead Source`):**
  | Từ khóa khớp `source` (không phân biệt hoa/thường) | `utm_source` mặc định | `utm_medium` mặc định |
  | --- | --- | --- |
  | `facebook ads`, `fb ads` | `facebook` | `cpc` |
  | `facebook`, `fb` | `facebook` | `social` |
  | `google ads`, `adwords` | `google` | `cpc` |
  | `google` | `google` | `organic` |
  | `tiktok ads` | `tiktok` | `cpc` |
  | `tiktok` | `tiktok` | `social` |
  | `zalo`, `zalo oa` | `zalo` | `chat` |
  | `woocommerce`, `woo` | `woocommerce` | `ecommerce` |
  | `email` | `email` | `email` |
  | `ai chat`, `n8n`, `chatbot` | `ai_chat` | `chat` |
  | `website`, `web` | `website` | `organic` |
  | `referral`, `giới thiệu` | `referral` | `referral` |
  | Khác / rỗng | `direct` | `direct` |
- **Danh sách gợi ý Combobox trên UI:**
  - `utm_source`: `facebook`, `google`, `tiktok`, `zalo`, `woocommerce`, `website`, `email`, `ai_chat`, `referral`, `direct`, `offline`, `event`, `partner`.
  - `utm_medium`: `cpc`, `social`, `organic`, `ecommerce`, `chat`, `email`, `referral`, `direct`, `offline`, `banner`, `affiliate`.
- **Chính sách chặn ở Backend (không làm vỡ webhook / Contact Center / test cũ):**
  - Tạo hàm `apply_and_validate_utm(doc, *, previous=None)` gọi trong `DoubleTLead.validate()` và `DoubleTDeal.validate()`.
  - **Nhận diện request từ UI:**
    - `is_ui_request = bool(doc.flags.get("require_explicit_utm")) or (bool(getattr(frappe.local, "request", None)) and frappe.local.form_dict.get("cmd") in {"frappe.client.insert", "frappe.client.save", "frappe.client.set_value", "frappe.desk.form.save.savedocs"} and not frappe.flags.in_test and not frappe.flags.in_migrate and not frappe.flags.in_import and not doc.flags.get("allow_utm_fallback"))`.
    - Khi `is_ui_request` là `True`:
      - Nếu tạo mới (`doc.is_new()`) **HOẶC** thao tác sửa có chạm vào `utm_source` / `utm_medium`: bắt buộc cả `utm_source` và `utm_medium` không được rỗng; nếu trống → ném `frappe.ValidationError(_("UTM Source and UTM Medium are required."))`.
      - Nếu sửa các trường không liên quan trên bản ghi cũ (VD: kéo thả Kanban đổi `stage`, đổi `status`, bulk assign owner) mà dữ liệu cũ đã có/chưa có UTM: không chặn sai quy trình; nếu còn trống thì fallback nhẹ theo `source`.
  - **Luồng Webhook / Automation / Inbound / Import / Test (`is_ui_request == False`):**
    - Không sửa `zalo_workflow.py`, `email_inbound.py`, `n8n.py` của Thư. Khi các luồng đó gọi `frappe.get_doc({"doctype": "DoubleT Lead", ...}).insert()` mà không truyền `utm_source`/`utm_medium`, `DoubleTLead.validate()` tự động fallback theo bảng ánh xạ `source` (Zalo OA → `zalo/chat`, Email → `email/email`, WooCommerce → `woocommerce/ecommerce`, AI Chat/n8n → `ai_chat/chat`, khác → `direct/direct`).
    - Riêng `woocommerce.py` (nằm trong phạm vi Sales/Order của Tuyền): khi tạo `DoubleT Order` từ WooCommerce, tự điền snapshot `source="WooCommerce"`, `utm_source="woocommerce"`, `utm_medium="ecommerce"` nếu webhook payload chưa mang UTM.

### 3.2 Phân loại Hành trình `Acquisition / Retention / Development`
- **Định nghĩa đơn hợp lệ:** `DoubleT Order` có `status IN ("Confirmed", "Completed")` (khớp `BOOKED_ORDER_STATUSES` của `reports.py`).
- **Xác định thực thể khách hàng (Customer Key):**
  - Nếu `order.customer_type == "COMPANY"` và có `order.company` → nhóm lịch sử theo `company`.
  - Ngược lại (`PERSONAL` và có `order.contact`) → nhóm lịch sử theo `contact`.
- **Trình tự tính toán `compute_order_journey_stage(order)`:**
  1. Nếu `order.status not in {"Confirmed", "Completed"}` → trả về `None`.
  2. Truy vấn tất cả đơn hợp lệ **trước đó** của cùng Customer Key: điều kiện `name != order.name`, `status IN ("Confirmed", "Completed")`, và `(order_date < order.order_date OR (order_date = order.order_date AND creation < order.creation))`.
  3. Nếu `len(prior_orders) == 0` → **`Acquisition`**.
  4. Nếu `len(prior_orders) >= 1`, kiểm tra 3 điều kiện **`Development`** (chỉ cần đạt **1 trong 3**):
     - **(D1) Tăng giá trị đơn ≥ +20%:** `avg_prior = sum(prior.base_total) / len(prior_orders)`; nếu `avg_prior > 0` và `order.base_total >= avg_prior * 1.20` → **`Development`**.
     - **(D2) Mua nhóm sản phẩm (Category) mới:** Tập category của đơn hiện tại lấy từ `DoubleT Product.category` + child table `DoubleT Product Category Assignment` của các sản phẩm trong `order.items`. Nếu tồn tại ít nhất 1 category không nằm trong hợp các category của `prior_orders` → **`Development`**.
     - **(D3) Nâng hạng `Retail → Wholesale`:** `current_segment == "Wholesale"` và tất cả (hoặc đơn gần nhất trước đó) trong `prior_orders` có `customer_segment_snapshot == "Retail"` → **`Development`**.
  5. Còn lại (đơn mua lại từ lần thứ 2 không đạt D1/D2/D3) → **`Retention`**.
- **Đồng bộ `lifecycle_stage`:**
  - Trong `DoubleTOrder.on_update()` (khi `status` đổi sang `Confirmed` / `Completed` / `Cancelled`):
    - Cập nhật `journey_stage` trên Order hiện tại.
    - Cập nhật `lifecycle_stage` trên `DoubleT Company` (nếu `COMPANY`) hoặc `DoubleT Contact` (nếu `PERSONAL`) theo `journey_stage` của đơn hợp lệ gần nhất (`order_date DESC, creation DESC, name DESC`); nếu hủy hết đơn hợp lệ → reset về `None`.
    - Nếu `COMPANY` order có gắn kèm `contact` và `contact` chưa có đơn `PERSONAL` mới hơn, giữ tách biệt rõ ràng: `Company.lifecycle_stage` phản ánh hành trình Company, `Contact.lifecycle_stage` phản ánh hành trình các đơn của Contact đó.

### 3.3 Auto Price List Priority (`doublet_crm/pricing.py`)
Thứ tự ưu tiên mới trong `resolve_price_list(customer_type, contact=None, company=None, price_list=None)`:
1. **`price_list` tường minh** (Sales chọn tay trên Quotation/Order — luôn thắng để đảm bảo override chủ động).
2. **`Company.price_list`** (áp dụng khi `customer_type == "COMPANY"` và Company có gán Price List đang `is_active = 1`).
3. **`Contact.price_list`** (áp dụng khi Contact có gán Price List đang `is_active = 1`).
4. **Segment Price List trong `DoubleT Pricing Settings`** (tùy chọn): xác định `effective_segment = company.customer_segment if customer_type == "COMPANY" else contact.customer_segment` (`Retail` / `Wholesale`); nếu `Wholesale` và `settings.wholesale_price_list` active → dùng; nếu `Retail` và `settings.retail_price_list` active → dùng.
5. **`DoubleT Pricing Settings.default_price_list`** (nếu active).
6. **`None`** → fallback về `DoubleT Product.price`.

- **Tương thích ngược:** Khi `retail_price_list` và `wholesale_price_list` chưa cấu hình (rỗng), thứ tự thực tế chính xác là `Explicit → Company → Contact → default_price_list → Product.price`, giữ PASS 100% `test_pricing.py` cũ.
- **Bảo toàn snapshot:** Price List chỉ dùng để gợi ý đơn giá khi tạo/thêm dòng mới ở trạng thái `Draft`; không bao giờ tự định giá lại dòng đã lưu hay đơn sau `Draft`.

### 3.4 Tạo Order trực tiếp từ Deal (`doublet_order.py`)
Bổ sung 2 API whitelisted trong `doublet_crm/doublet_crm/doctype/doublet_order/doublet_order.py`:
1. **`get_deal_order_prefill(deal)`** (`GET`/`POST`):
   - Kiểm tra `readable_doc("DoubleT Deal", deal)` + `frappe.has_permission("DoubleT Order", "create", throw=True)`.
   - Chặn nếu Deal đang ở Stage loại `LOST` (`frappe.ValidationError`).
   - Trả về payload dựng sẵn cho `OrderForm.vue`: `deal`, `deal_title`, `customer_type` (`deal.deal_type`), `contact`, `company`, `currency`, `price_list` (đã resolve tự động), `price_list_source` (`company`/`contact`/`segment`/`default`/`none`), `source`, `campaign`, `utm_source`, `utm_medium`, `customer_segment`, và danh sách `items` dựng sẵn từ `deal.interested_products` (kèm đơn giá resolve theo `price_list` + `currency`).
2. **`create_order_from_deal(deal, items=None, price_list=None, order_date=None, notes=None)`** (`POST`):
   - Kiểm tra `readable_doc("DoubleT Deal", deal)` + `frappe.has_permission("DoubleT Order", "create", throw=True)`.
   - Chặn nếu Deal ở Stage `LOST`.
   - Nếu `items` không truyền vào → dùng `deal.interested_products` (nếu cũng rỗng → ném `ValidationError` yêu cầu có ít nhất 1 sản phẩm).
   - Resolve `price_list` theo ưu tiên (dùng `price_list` truyền vào hoặc tự động), resolve đơn giá cho từng item chưa có `unit_price` tường minh.
   - Kế thừa toàn bộ customer (`customer_type`, `contact`, `company`, `deal`), `currency`, `price_list`, 4 trường attribution (`source`, `campaign`, `utm_source`, `utm_medium`), `customer_segment_snapshot`.
   - Tạo `DoubleT Order` ở trạng thái `Draft` (`quotation = None`, `order_source = "Manual"`), trả về `order.name`.
- **Giữ nguyên luồng `Quotation → Order`:** `create_order_from_quotation()` giữ nguyên lock, unique `quotation`, kiểm tra khớp tổng tiền; chỉ bổ sung copy `price_list` từ `quotation.price_list` và 4 trường attribution từ `quotation.deal` (hoặc fallback từ Contact/direct).

---

## 4. API Contract Summary & RBAC Matrix

### 4.1 Endpoints mới & mở rộng
| Module | Endpoint | Method | Mục đích |
| --- | --- | --- | --- |
| `doublet_crm.api.marketing` | `get_campaign_roi_report` | `GET`/`POST` | Báo cáo Campaign Cost (`budget`, `actual_cost`, `effective_cost`), Revenue (Order Confirmed/Completed), Leads, Deals, Orders, ROI%, ROAS, CPL, CAC |
| `doublet_crm.api.marketing` | `get_utm_attribution_report` | `GET`/`POST` | Báo cáo quy kết theo `utm_source`, `utm_medium` hoặc cặp `utm_source / utm_medium` (Leads, Deals, Orders, Conversion Rate, Revenue) |
| `doublet_crm.api.marketing` | `get_customer_journey_report` | `GET`/`POST` | Báo cáo phân bổ `Acquisition / Retention / Development` theo số đơn, doanh thu, số khách hàng & tỷ trọng % |
| `doublet_crm.api.marketing` | `get_utm_suggestions` | `GET` | Trả danh sách gợi ý `utm_sources`, `utm_mediums`, `source_defaults` cho UI form |
| `doublet_crm.api.campaigns` | `save_campaign` / `get_campaign_stats` | `POST` / `GET` | Mở rộng nhận & trả `actual_cost`, `base_actual_cost`, `effective_cost`, `order_count`, `order_revenue`, `roi_percent`, `roas` |
| `doublet_crm.pricing` | `get_resolved_price_list` | `GET`/`POST` | Trả về `price_list`, `price_list_name`, `resolution_source`, `customer_segment` cho UI Quotation/Order |
| `doublet_crm.doublet_crm.doctype.doublet_order.doublet_order` | `get_deal_order_prefill` | `GET`/`POST` | Chuẩn bị dữ liệu prefill khi bấm **Tạo Đơn hàng** từ Deal |
| `doublet_crm.doublet_crm.doctype.doublet_order.doublet_order` | `create_order_from_deal` | `POST` | Tạo trực tiếp `DoubleT Order` (Draft) từ `DoubleT Deal` |

*(Chi tiết request/response JSON cho Thư nối lên UI Reports xem tại [MARKETING_ATTRIBUTION_CONTRACT.md](../features/reports/MARKETING_ATTRIBUTION_CONTRACT.md).)*

### 4.2 Ma trận phân quyền RBAC (4 vai trò + Guest)
| Chức năng / API | Administrator / System Manager | Sales Manager | Sales User | Guest |
| --- | --- | --- | --- | --- |
| `marketing.get_*_report` | Toàn bộ dữ liệu (hỗ trợ lọc Team/Region) | Toàn bộ dữ liệu (hỗ trợ lọc Team/Region) | Chỉ dữ liệu trong phạm vi quyền đọc (`frappe.get_list` + team scope nếu là Team Manager; không mở rộng vượt quyền) | `HTTP 403` |
| `marketing.get_utm_suggestions` | Được phép | Được phép | Được phép | `HTTP 403` |
| `campaigns.save_campaign` (`actual_cost`) | Create / Write / Delete | Create / Write / Delete | `HTTP 403` (chỉ Read) | `HTTP 403` |
| `pricing.get_resolved_price_list` | Được phép (kiểm quyền Contact/Company/Price List) | Được phép (kiểm quyền bản ghi liên kết) | Chỉ khi có quyền đọc Contact/Company & Price List | `HTTP 403` |
| `doublet_order.get_deal_order_prefill` & `create_order_from_deal` | Được phép | Được phép | Chỉ khi có quyền `read` trên Deal + `create` trên `DoubleT Order` + `read` trên Contact/Company/Product | `HTTP 403` |
| Sửa `customer_segment` trên Contact/Company | Write | Write | Write theo DocPerm/scope hiện hành | `HTTP 403` |
| Sửa `journey_stage` / `lifecycle_stage` / 4 trường attribution trên Order | Chỉ hệ thống tính (`read_only=1` + khóa ở `validate()`) | Chỉ hệ thống tính | Chỉ hệ thống tính | `HTTP 403` |

---

## 5. Thiết kế Frontend UI & Tuân thủ `UI_DESIGN_STANDARD.md` v1.0

Áp dụng các quy tắc: `NAV-02`, `NAV-04`, `BTN-01..03`, `FORM-01..05`, `LOOK-01..05`, `DATA-01..04`, `RES-01..03`, `A11Y-01..02`.

### 5.1 Shared Component: `UtmFieldsGroup.vue` (Reuse-first)
- Tạo 1 component dùng chung `frontend/src/components/Marketing/UtmFieldsGroup.vue` (và helper `frontend/src/utils/marketingAttribution.js`):
  - Hiển thị **2 trường bắt buộc** `UTM Source *` và `UTM Medium *` dùng input kết hợp `<datalist>` (hoặc dropdown gợi ý chuẩn hóa 1 ô nhập — tuân thủ `LOOK-01`, tự động `toLowerCase().trim()` khi blur/submit).
  - Theo dõi prop `source` (`DoubleT Lead Source`): khi người dùng chọn `source` và 2 ô UTM chưa bị sửa tay (hoặc đang trống), tự điền gợi ý tương ứng và hiện ghi chú nhỏ *"Tự gợi ý theo Nguồn"*.
  - 3 trường phụ (`UTM Campaign`, `UTM Content`, `UTM Term`) gom trong `<details>` gọn gàng.
- **Tái sử dụng tại 4 màn hình:**
  1. `LeadCreateModal.vue` (thay thế khối `<details>` UTM cũ; kiểm tra bắt buộc `utm_source` & `utm_medium` trước khi gọi `insert`).
  2. `DealCreateModal.vue` (thay thế khối UTM cũ; bắt buộc `utm_source` & `utm_medium`).
  3. `DealCreateView.vue` (bổ sung `Source`, `Campaign` và `UtmFieldsGroup.vue` ngay trong form tạo Deal — đồng nhất `NAV-02` / `FORM-02`).
  4. `CampaignAttributionSection.vue` (chế độ Edit trên `FrappeLead.vue` & `DealDetailView.vue`: dùng `UtmFieldsGroup.vue`, chặn lưu nếu bỏ trống `utm_source` / `utm_medium`).

### 5.2 `CampaignModal.vue` & `CampaignsView.vue`
- Thêm trường `Actual Cost` (`actual_cost`, `type="number"`, `min="0"`, theo `currency` của Campaign) ngay cạnh `Budget` trong `CampaignModal.vue`.
- Trên `CampaignsView.vue`: hiển thị cột/chỉ số `Actual Cost`, `Order Revenue`, `ROAS` (`3.5x` hoặc `—`) và `ROI` (`+250%` hoặc `—`).

### 5.3 `DoubleTContactDataPanel.vue`, `DoubleTContactInfoPanel.vue`, `DoubleTEntityDetail.vue`
- Bổ sung trường chọn **Phân khúc khách hàng** (`customer_segment`: `Retail` / `Wholesale`) có badge trực quan.
- Hiển thị badge read-only **Giai đoạn hành trình** (`lifecycle_stage`: `Acquisition` / `Retention` / `Development`, màu semantic theo `DATA-01`) nếu khách hàng đã có đơn hợp lệ.

### 5.4 `DealDetailView.vue` & `OrderForm.vue` & `QuotationForm.vue`
- **Nút "Tạo Đơn hàng" (`Create Order`) trên `DealDetailView.vue`:**
  - Vị trí: `#right-header` action bar (cạnh Stage/Refresh), tuân thủ `BTN-01..03` & `RES-03` (wrap tốt ở `1366×768` / `1024×768` / `390×844`).
  - Điều kiện hiển thị: caller có quyền `create` trên `DoubleT Order` VÀ Deal không ở stage `LOST`.
  - Hành vi: điều hướng tới `{ name: 'OrderCreate', query: { deal: dealId } }` (cùng form tạo Order — `NAV-02`).
- **`OrderForm.vue` (mở rộng):**
  - Khi mở `/orders/new?deal=<dealId>`: gọi `get_deal_order_prefill(deal)` → prefill sẵn `customer_type`, `contact`, `company`, `deal`, `currency`, `price_list`, 4 trường attribution (`source`, `campaign`, `utm_source`, `utm_medium`) và các dòng `interested_products` (nếu có).
  - Thêm mục chọn **Bảng giá** (`Price List` — giống `QuotationForm.vue`): tự động gọi `get_resolved_price_list()` khi đổi Company/Contact, hiển thị nguồn áp dụng (*"Tự động theo Công ty / Liên hệ / Phân khúc / Mặc định"*), vẫn cho Sales đổi tay lúc `Draft` và cập nhật lại đơn giá các dòng chưa bị sửa tay.
  - Hiển thị khối chỉ đọc **Marketing & Hành trình** (gồm `Source`, `Campaign`, `UTM Source`, `UTM Medium`, `Journey Stage` badge) trên Order Detail.
  - Nút **Quay lại Cơ hội** (`Back to Deal`) trên header khi Order có `deal` (`NAV-04`).
- **`QuotationForm.vue` (mở rộng nhẹ):**
  - Khi chọn/đổi Company hoặc Contact mà `doc.price_list` chưa bị chọn tay, gọi `get_resolved_price_list()` để hiển thị rõ bảng giá đang được tự động ánh xạ (bao gồm phân khúc `Retail / Wholesale`) và giữ nguyên khả năng đổi tay.

### 5.5 Contract điều hướng liên module (`CROSS_MODULE_ACCEPTANCE.md` — đồng bộ ở FINALIZE)
- **Source:** `DealDetailView.vue` (`/deals/:dealId`)
- **Trigger:** Nút **Tạo Đơn hàng** (`Create Order`, ẩn nếu thiếu quyền tạo Order hoặc Deal đang `LOST`)
- **Destination:** `OrderForm.vue` (`/orders/new?deal=:dealId`) → sau khi lưu chuyển `/orders/:orderId`
- **Context:** Prefill `deal`, `customer_type`, `contact`, `company`, `currency`, `price_list` (auto-resolved), `source`, `campaign`, `utm_source`, `utm_medium`, `items` (từ `interested_products` nếu có)
- **Validation:** Kiểm quyền đọc Deal + tạo Order + đọc Contact/Company/Product; chặn Deal `LOST`; giữ nguyên toàn bộ validation giá/chiết khấu của `DoubleTOrder`
- **Persistence:** Tạo `DoubleT Order` trạng thái `Draft` (`quotation = None`, `order_source = "Manual"`), snapshot bất biến 4 trường attribution & `customer_segment_snapshot`.

---

## 6. Danh sách Key dịch cần bổ sung vào `doublet_crm/translations/vi.csv`

*(Chỉ bổ sung các key chưa có trong `vi.csv` khi triển khai; kiểm chứng bằng `frontend/tests/translation.test.mjs`)*

| English Key | Vietnamese Translation |
| --- | --- |
| `Actual Cost` | `Chi phí thực tế` |
| `Base Actual Cost` | `Chi phí thực tế (Tiền tệ gốc)` |
| `Effective Cost` | `Chi phí hiệu lực` |
| `ROI` | `ROI` |
| `ROAS` | `ROAS` |
| `Order Revenue` | `Doanh thu đơn hàng` |
| `UTM Source and UTM Medium are required.` | `Bắt buộc nhập UTM Source và UTM Medium.` |
| `Auto-suggested from Source` | `Tự gợi ý theo Nguồn` |
| `Marketing & Journey` | `Marketing & Hành trình` |
| `Journey Stage` | `Giai đoạn hành trình` |
| `Lifecycle Stage` | `Vòng đời khách hàng` |
| `Acquisition` | `Khách hàng mới (Acquisition)` |
| `Retention` | `Duy trì (Retention)` |
| `Development` | `Phát triển (Development)` |
| `Customer Segment` | `Phân khúc khách hàng` |
| `Retail` | `Khách lẻ (Retail)` |
| `Wholesale` | `Khách sỉ (Wholesale)` |
| `Default Retail Price List` | `Bảng giá mặc định Khách lẻ` |
| `Default Wholesale Price List` | `Bảng giá mặc định Khách sỉ` |
| `Auto-resolved from Company` | `Tự động theo Công ty` |
| `Auto-resolved from Contact` | `Tự động theo Liên hệ` |
| `Auto-resolved from Segment` | `Tự động theo Phân khúc` |
| `Auto-resolved from Default Settings` | `Tự động theo Cấu hình mặc định` |
| `Manual override` | `Chọn thủ công` |
| `Create Order` | `Tạo Đơn hàng` |
| `Back to Deal` | `Quay lại Cơ hội` |
| `Cannot create an Order from a Lost Deal.` | `Không thể tạo Đơn hàng từ Cơ hội đã thất bại.` |
| `Attribution snapshot cannot be changed after Order creation.` | `Không thể thay đổi thông tin nguồn/UTM sau khi Đơn hàng đã tạo.` |
| `Marketing Attribution` | `Quy kết Marketing` |
| `Campaign ROI` | `Hiệu quả chiến dịch (ROI/ROAS)` |
| `Customer Journey` | `Hành trình khách hàng` |

---

## 7. Tiêu chí nghiệm thu (Acceptance Criteria) & Kế hoạch Focused Tests

### 7.1 Acceptance Criteria (5 tiêu chí)
1. **AC-01 (UTM Enforcement & Fallback):** UI tạo/sửa `Lead` và `Deal` bắt buộc `utm_source` & `utm_medium` (chuẩn hóa viết thường, tự gợi ý theo `source`); backend chặn request UI thiếu UTM nhưng tự động fallback đúng kênh cho webhook/luồng tự động (WooCommerce, Zalo, Email, AI Chat/n8n) và patch backfill dữ liệu cũ chạy idempotent.
2. **AC-02 (End-to-End Attribution Snapshot):** Bộ 4 trường `source`, `campaign`, `utm_source`, `utm_medium` kế thừa đầy đủ `Lead → Deal → Order` (cả qua `Quotation → Order` và `Deal → Order` trực tiếp) và bất biến sau khi Order được tạo.
3. **AC-03 (Campaign Actual Cost, ROI/ROAS & Lifecycle Journey):** `DoubleT Campaign` lưu `actual_cost` / `base_actual_cost`; `marketing.py` tính chính xác ROI/ROAS theo doanh thu Order `Confirmed`/`Completed` với `effective_cost = actual_cost if > 0 else budget` (chia 0 trả `None`); `journey_stage` (Order) và `lifecycle_stage` (Contact/Company) phân loại chính xác `Acquisition / Retention / Development` (≥ +20% TB trước, category mới, hoặc nâng hạng `Retail → Wholesale`).
4. **AC-04 (Retail/Wholesale, Auto Price List & Direct Deal-to-Order):** Contact/Company hỗ trợ `Retail` / `Wholesale` (mặc định `Retail`); `resolve_price_list` ưu tiên `Explicit → Company → Contact → Segment → Default`; nút **Tạo Đơn hàng** trên `DealDetailView.vue` + `create_order_from_deal` / `get_deal_order_prefill` hoạt động chính xác, không phá luồng `Quotation → Order`.
5. **AC-05 (RBAC, i18n & UI Compliance):** Đảm bảo ma trận quyền 4 mức (`Administrator`, `Sales Manager`, 2 `Sales User` khác owner, `Guest HTTP 403`); 0 missing keys trong `vi.csv`; tuân thủ `UI_DESIGN_STANDARD.md` v1.0 (`1440×900`, `1366×768`, `1024×768`, `390×844` ở Chrome 100%).

### 7.2 Kế hoạch Focused Tests (chạy ở bước `IMPLEMENT`)
- **Backend (`bench --site <approved-qa-site> run-tests`):**
  - Mới: `doublet_crm.test_marketing_attribution` (UTM UI block vs webhook fallback, backfill patch idempotency, 4-field snapshot immutability, Campaign `actual_cost`/ROI/ROAS, `Acquisition`/`Retention`/`Development` 3 nhánh + hủy đơn, RBAC 4 roles + Guest `403` cho `api/marketing.py`).
  - Mới / mở rộng: `doublet_crm.test_direct_deal_order` (hoặc mở rộng `test_doublet_order.py` + `test_pricing.py`): `Retail`/`Wholesale` segment, thứ tự ưu tiên Auto Price List + manual override, `get_deal_order_prefill` & `create_order_from_deal`, chặn Deal `LOST`, kiểm quyền `Sales User` đọc/tạo.
  - Regression bắt buộc: `doublet_crm.doublet_crm.doctype.doublet_lead.test_doublet_lead`, `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal`, `doublet_crm.doublet_crm.doctype.doublet_quotation.test_doublet_quotation`, `doublet_crm.doublet_crm.doctype.doublet_order.test_doublet_order`, `doublet_crm.test_pricing`, `doublet_crm.test_woocommerce`.
- **Frontend (`node --test`):**
  - Mới: `frontend/tests/marketingAttribution.test.mjs` (chuẩn hóa UTM, auto-suggest theo `source`, validation bắt buộc, cấu trúc `UtmFieldsGroup.vue`, `CampaignModal.vue` `actual_cost`).
  - Mới: `frontend/tests/directDealOrder.test.mjs` (nút `Create Order` trên `DealDetailView.vue`, prefill `OrderForm.vue`, `price_list` auto-resolve & override, `customer_segment` trên Contact/Company).
  - Regression: `frontend/tests/translation.test.mjs` (0 missing keys), `frontend/tests/dealContext.test.mjs`.
