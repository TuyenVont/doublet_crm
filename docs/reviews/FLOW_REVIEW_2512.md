# Biên bản rà soát luồng tổng thể, kiểm hồi quy & chốt `main` (Mục 8 - P0)

## 1. Thông tin Baseline

- **Thời điểm rà soát:** 2026-12-26 (00:15 – 00:26 GMT+7)
- **Nhánh làm việc:** `docs/flow-review-2512` (tách sạch từ `origin/main`)
- **Commit SHA baseline (`origin/main`):** `3196258fb5045ac2d14d04f0c65723666833077b` (`3196258`)
- **Môi trường kiểm thử:**
  - Container: `crm-frappe-1` (Frappe `15.126.1` `version-15`, `doublet_crm 0.0.1`)
  - Site: `doublet.localhost` (standalone — chỉ cài `frappe` và `doublet_crm`, **không** cài `crm` app)
  - DB snapshot count trước/sau kiểm thử E2E: `DoubleT Lead: 12`, `DoubleT Deal: 15`, `DoubleT Contact: 17`, `DoubleT Company: 7`, `DoubleT Quotation: 7`, `DoubleT Order: 9`, `DoubleT Campaign: 4`, `DoubleT Price List: 2`, `DoubleT Product: 12`, `DoubleT Product Category: 4`, `DoubleT Deal Stage: 7` (**DIFF = `{}`**, sạch hoàn toàn).
- **Các hạng mục đã có mặt trên `main` (PR #91–#98):**
  - PR #91 (`b48e84a`): `style/doublet-tech-theme-blink` — giao diện DoubleT Tech theme
  - PR #92 (`5a3dc54`): `feat/gvhd-marketing-tracking-direct-order` — marketing attribution, campaign cost, lifecycle journey, segment price lists & direct deal-to-order
  - PR #93 (`e1c657a`): `feat/integrations-webhooks-portal` — SPA Webhooks Portal & smart UTM combobox
  - PR #94 (`af22aec`): `feat/marketing-roi-journey-report` — báo cáo Marketing ROI & Customer Journey kèm RBAC và CSV export
  - PR #95 (`5ca8b8d`): `feat/public-lead-form-utm` — form thu Lead công khai `/lead-form` (UTM, chống trùng, consent NĐ 13/2023/NĐ-CP)
  - PR #96 (`02c30ea`): `docs/research-enrichment-ticket` — tài liệu nghiên cứu Data Enrichment/Hygiene & Support Ticket
  - PR #97 (`e9a2573`): `feat/sample-datasets-fnb-ecommerce` — bộ dữ liệu mẫu F&B và E-commerce kèm test kiểm chứng import
  - PR #98 (`3196258`): `feat/raw-webhook-ingestion-sample` — mẫu tiếp nhận raw webhook payload & so sánh bảo mật

---

## 2. Phát hiện & vá lỗi P0 trong quá trình kiểm chứng E2E

| Mã | Mức độ | Mô tả nguyên nhân gốc | Bản vá tối thiểu |
|---|---|---|---|
| **P0-FLOW-01** | **P0 (chặn luồng `/lead-form` → Convert Deal)** | Khi Guest gửi `/lead-form`, `validate_crm_protected_fields` (`doublet_crm/permissions.py:402-403`) gán `lead_owner = "Guest"` do `user == "Guest"` và `requested_owner` rỗng. Khi nhân viên CRM gọi `convert_lead()`, `conversion_owner = lead.lead_owner or lead.owner` lấy `"Guest"`, dẫn tới `DoubleT Contact` bị chặn bởi rule `Primary Owner must be an active CRM System User.` | 1) `doublet_crm/permissions.py:402`: chỉ tự gán `doc.set(owner_field, user)` khi `user and user != "Guest"`.<br>2) `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.py:426`: bỏ qua giá trị `"Guest"` khi tính `conversion_owner` và fallback sang `frappe.session.user` (nhân viên đang thực hiện convert). |

---

## 3. Kết quả kiểm tra 1 — Luồng liên thông mới End-to-End (trên `doublet.localhost`)

| Bước | Input | Kỳ vọng | Thực tế | Trạng thái |
|---|---|---|---|---|
| **1A. Trang `/lead-form`** | Guest `GET /lead-form` (`Host: doublet.localhost`) | HTTP 200, tải trang form thu Lead | HTTP `200`, độ dài HTML `20827` bytes | **PASS** |
| **1B. Guest gửi Lead + UTM** | HTTP `POST /api/method/doublet_crm.api.public_lead_form.submit_public_lead?utm_source=facebook&utm_medium=cpc&utm_campaign=flow_check_2512&source=Website` (`consent=1`, `phone`, `email`) | Tạo đúng 1 `DoubleT Lead` với `source`, `utm_source`, `utm_medium`, `utm_campaign`; không lộ `name`/`lead_owner` cho Guest | HTTP `200`, `status: "created"`, không lộ ID nội bộ. DB: `source='Website'`, `utm_source='facebook'`, `utm_medium='cpc'`, `utm_campaign='flow_check_2512'` | **PASS** *(kèm cảnh báo decrypt `n8n` ở mục 5)* |
| **1C. Chống trùng Lead** | Gửi lặp HTTP `POST` lần 2 cùng `phone`/`email` | Trả `status: "duplicate"`, không tạo bản ghi trùng | HTTP `200`, `{"ok": true, "status": "duplicate", ...}`; count trong DB vẫn = `1` | **PASS** |
| **2. Rule bắt buộc UTM** | Mô phỏng UI REST `POST /api/resource/DoubleT Lead` thiếu `utm_source` hoặc thiếu `utm_medium` | Backend `ValidationError` chặn đúng thiết kế | Thiếu `utm_source`: blocked (`UTM Source and UTM Medium are required.`). Thiếu `utm_medium`: blocked (`UTM Source and UTM Medium are required.`) | **PASS** |
| **3. Convert Lead → Deal** | `convert_lead(..., create_company=1, create_deal=1)` trên Lead từ `/lead-form` đã gắn Campaign | Kế thừa `source`, `campaign`, `utm_source`, `utm_medium`; liên kết đúng `DoubleT Contact`/`DoubleT Company` | Sau bản vá **P0-FLOW-01**: tạo đủ `Contact`, `Company`, `Deal`; `Deal` kế thừa chính xác `source='Website'`, `campaign`, `utm_source='facebook'`, `utm_medium='cpc'` | **PASS** *(sau vá P0-FLOW-01)* |
| **4A. Direct Order từ Deal (Retail)** | `PERSONAL` Deal (`customer_segment='Retail'`) → `create_order_from_deal()` không qua Quotation | Tự áp bảng giá Retail, giữ nguyên nguồn/UTM/campaign | `price_list='FC Retail PL ...'`, `unit_price=950.0`, `total=1900.0`, `source='Website'`, `campaign` và `utm=facebook/cpc` giữ nguyên | **PASS** |
| **4B. Direct Order từ Deal (Wholesale)** | `COMPANY` Deal (`customer_segment='Wholesale'`) → `create_order_from_deal()` | Tự áp bảng giá Wholesale, giữ nguyên nguồn/UTM/campaign | `price_list='FC Wholesale PL ...'`, `unit_price=750.0`, `total=1500.0`, `source='Website'`, `campaign` và `utm=facebook/cpc` giữ nguyên | **PASS** |
| **4C. Luồng cũ Quotation Accepted → Order** | `DoubleT Quotation` (`Draft` → `Sent` → `Accepted`) → `create_order_from_quotation()` | Tạo Order liên kết Quotation, tổng tiền khớp, giữ attribution | Tạo `ORD-00019` liên kết `QUO-00023`, `total=1000.0`, `utm=zalo/chat` | **PASS** |
| **5A. Báo cáo Marketing ROI (Campaign có & không chi phí)** | `get_marketing_roi_journey(from_date='2026-12-01', to_date='2026-12-31')` | Doanh thu khớp Order mới (`3400.0`), chi phí `1000.0`, `roas=3.4`, `roi_percent=240.0`; chiến dịch chi phí `0` trả `None` (không `NaN`) | Paid camp: `effective_cost=1000.0`, `revenue=3400.0`, `roas=3.4`, `roi_percent=240.0`, `cpl=1000.0`, `cac=500.0`. Zero camp: `effective_cost=0.0`, `revenue=1000.0`, `roas=None`, `roi_percent=None` | **PASS** |
| **5B. Hành trình KH (Acquisition / Retention / Development)** | `customer_journey` trong `get_marketing_roi_journey` | Phân nhóm đủ 3 giai đoạn khớp dữ liệu Order | `summary`: `total_orders=7`, `acquisition_orders=3`, `retention_orders=1`, `development_orders=3`, `repeat_order_rate=57.14%` | **PASS** |
| **5C. RBAC 4 vai trò** | `Administrator`, `Sales Manager`, `Sales User` (khác owner), `Guest` (HTTP GET) | Admin & Manager xem toàn công ty; Sales User chỉ thấy dữ liệu của mình; Guest bị HTTP `403` | `Administrator`: `3400.0`; `Sales Manager`: `3400.0`; `Sales User` (khác owner): `lead/deal/order=0`, `revenue=0.0`; `Guest`: HTTP **`403`** | **PASS** |

---

## 4. Kết quả kiểm tra 2 — Hồi quy toàn hệ thống & Ranh giới kiến trúc

### 4.1. Backend tests (`bench --site doublet.localhost run-tests`)

| Nhóm | Module | Kết quả (PASS / Tổng) | Thời gian | Chế độ | Ghi chú |
|---|---|---|---|---|---|
| **Mới (23–25/12)** | `doublet_crm.test_marketing_attribution` | **6 / 6 PASS** | 3.785s | Automated | — |
| **Mới (23–25/12)** | `doublet_crm.test_marketing_roi_report` | **4 / 4 PASS** | 5.175s | Automated | Bao gồm RBAC Guest 403 & parity canonical API |
| **Mới (23–25/12)** | `doublet_crm.test_public_lead_form` | **4 / 4 PASS** | 0.691s | Automated | — |
| **Mới (23–25/12)** | `doublet_crm.test_sample_datasets` | **3 / 3 PASS** | 6.663s | Automated | Import dataset F&B & E-commerce |
| **Mới (23–25/12)** | `doublet_crm.test_raw_ingestion` | **4 / 4 PASS** | 0.454s | Automated | — |
| **Sales & Direct Order** | `doublet_lead.test_doublet_lead` | **21 / 21 PASS** | 3.801s | Automated | — |
| **Sales & Direct Order** | `doublet_deal.test_doublet_deal` | **29 / 29 PASS** | 11.147s | Automated | — |
| **Sales & Direct Order** | `doublet_order.test_doublet_order` | **21 / 21 PASS** | 0.036s | Automated | — |
| **Sales & Direct Order** | `doublet_crm.test_direct_deal_order` | **3 / 3 PASS** | 1.595s | Automated | — |
| **Sales & Direct Order** | `doublet_crm.test_pricing` | **14 / 15 PASS** (1 ERROR) | 23.401s | Automated | `test_non_draft_quote_preserves_totals_and_discount_snapshot`: site `doublet.localhost` bật rule duyệt chiết khấu chặn mức giảm 25/101 (~24.75%) khi test lưu trạng thái `Sent` |
| **Tích hợp & Lõi** | `doublet_crm.test_woocommerce` | **23 / 24 PASS** (1 ERROR) | 52.741s | Automated (MOCK) | `SAVEPOINT woocommerce_delivery does not exist` khi chạy trong test transaction trên site live |
| **Tích hợp & Lõi** | `doublet_crm.test_woocommerce_price_sync` | **4 / 5 PASS** (1 ERROR) | 4.368s | Automated (MOCK) | Guard bảo mật: `REST Transport Base URL must use HTTPS outside an approved QA site.` |
| **Tích hợp & Lõi** | `doublet_message.test_zalo_inbox` | **15 / 15 PASS** | 12.547s | Automated (MOCK) | Zalo OA LIVE: **NOT RUN / BLOCKED** (phụ thuộc tài khoản OA thật) |
| **Tích hợp & Lõi** | `doublet_lead.test_email_inbox` | **16 / 16 PASS** | 39.321s | Automated (MOCK) | — |
| **Tích hợp & Lõi** | `doublet_crm.test_contact_center_b17` | **6 / 6 PASS** | 11.408s | Automated (MOCK) | Queue, SLA, Auto-reply, CSAT |
| **Tích hợp & Lõi** | `doublet_crm.test_n8n` | **15 / 15 PASS** | 13.088s | Automated (MOCK) | — |
| **Tích hợp & Lõi** | `doublet_crm.test_duplicate_merge` | **5 / 5 PASS** | 13.450s | Automated | Data Hygiene / Duplicate Merge |
| **Tích hợp & Lõi** | `doublet_crm.test_history` | **12 / 12 PASS** | 8.560s | Automated | Customer History 360° |
| **Tích hợp & Lõi** | `doublet_crm.test_b10_audit_log` | **6 / 6 PASS** | 6.641s | Automated | Track changes 6 core DocTypes |
| **Tổng Backend** | **19 module** | **211 / 214 PASS** (3 ERROR môi trường/cấu hình) | — | — | **0 regression ở nhóm mới 23–25/12 & Sales core** |

### 4.2. Frontend Unit Tests, Production Build & Cache

| Hạng mục | Lệnh | Kết quả |
|---|---|---|
| Frontend unit tests | `node --test frontend/tests/*.test.mjs` | **272 / 272 PASS, 0 FAIL** (7.75s) |
| Production build | `yarn build` (trong `crm-frappe-1`) | **PASS — 0 lỗi** (`✓ built in 4m 7s`, `Done in 250.39s.`) |
| Cache clear | `bench --site doublet.localhost clear-cache` | **PASS** (exit code 0) |
| Browser manual UI | — | **NOT RUN** (ngoài phạm vi tự động hóa; dành cho bước chụp ảnh KLTN) |

### 4.3. Kiểm tra ranh giới kiến trúc DoubleT

| Hạng mục | Kết quả | Chi tiết |
|---|---|---|
| Standalone `crm.api` trong `doublet_crm/` (backend) | **PASS (0)** | Không có tham chiếu nào tới `crm.api` của Frappe CRM |
| `from crm` / `import crm` trong `doublet_crm/**/*.py` | **PASS (0)** | Không có import phụ thuộc vào app `crm` |
| Standalone `crm.api` trong `frontend/src/` | **WARN (17 vị trí)** | 17 lời gọi `crm.api.*` còn sót lại trong các file kế thừa template (ví dụ `WhatsAppArea.vue`, `WhatsAppBox.vue`, `Activities.vue`, `ViewControls.vue`, `Filter.vue`, `GroupBy.vue`, `SortBy.vue`, `AddChartModal.vue`, `EditValueModal.vue`, `DeleteLinkedDocModal.vue`, `MultiSelectEmailInput.vue`, `FilesUploaderArea.vue`, `useAttachments.js`, `organizations.js`). Các luồng DoubleT CRM chính không gọi vào các endpoint này nhưng nên dọn dần hoặc ghi nhận trong phần hạn chế kỹ thuật của KLTN. |
| Thay đổi trong `apps/frappe/` | **PASS (Sạch)** | `git -C apps/frappe status --short` trả rỗng (`FRAPPE_STATUS_OK`) |
| Độ sạch DB `doublet.localhost` | **PASS (Sạch)** | Toàn bộ bản ghi smoke test đã được dọn; **DB DIFF = `{}`** |

---

## 5. Tồn đọng / Lưu ý vận hành

1. **Cảnh báo giải mã `DoubleT n8n Settings.auth_secret` trên `doublet.localhost`:** Khi `submit_public_lead` kích hoạt hook liên quan `DoubleT n8n Settings`, Frappe trả `_server_messages` cảnh báo `Encryption key is invalid! Please check site_config.json` (dù API vẫn trả HTTP `200`, `status: "created"`). Cần cập nhật lại `auth_secret` hoặc kiểm tra `encryption_key` trước khi demo tích hợp n8n LIVE.
2. **3 lỗi môi trường/cấu hình trong bộ test hồi quy cũ:**
   - `test_pricing.test_non_draft_quote_preserves_totals_and_discount_snapshot`: site `doublet.localhost` đang bật rule duyệt chiết khấu chặn mức giảm ~24.75%. Nên tách test tự setup/restore threshold.
   - `test_woocommerce`: `SAVEPOINT woocommerce_delivery does not exist` (xảy ra khi chạy savepoint lồng trong test transaction MariaDB trên site live).
   - `test_woocommerce_price_sync`: guard HTTPS chặn URL HTTP ngoài QA allowlist (hành vi bảo mật đúng thiết kế).
3. **Kênh bên thứ ba LIVE (Zalo OA / WooCommerce live / n8n webhook live):** Các bài test ở trên chạy ở chế độ **MOCK/Unit**; Zalo OA LIVE được tách bạch là **NOT RUN / BLOCKED** do phụ thuộc tài khoản OA và webhook thật.
4. **17 tham chiếu `crm.api.*` còn sót ở template frontend cũ:** Không chặn chạy standalone trên `doublet.localhost` (do `crm` không được cài và các nhánh DoubleT CRM không gọi đến), nhưng cần ghi nhận minh bạch trong chương Hạn chế/Hướng phát triển của KLTN.
5. **Bản vá P0-FLOW-01 chưa commit:** Hai file đã sửa tối thiểu (`doublet_crm/permissions.py` và `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.py`) cần được review và merge vào `main` trước khi chốt bản cuối cùng.

---

## 6. Kết luận chốt `main`

- **Quyết định:** **GO (có điều kiện merge bản vá P0-FLOW-01)**
- **Lý do:**
  - Toàn bộ 5 chặng luồng liên thông mới End-to-End (`/lead-form` → Rule UTM → Convert Lead→Deal → Direct Order Retail/Wholesale & Quotation→Order → Marketing ROI & Journey + RBAC 4 vai trò) đều **PASS 100%** sau bản vá tối thiểu 2 dòng **P0-FLOW-01**.
  - **21/21** test mới (23–25/12), **74/74** test Lead/Deal/Order/Direct Order, **272/272** frontend unit test, và `yarn build` (0 lỗi) đều **PASS**.
  - Backend sạch 100% ranh giới kiến trúc (`0` tham chiếu `crm.api` / `import crm`), `apps/frappe/` nguyên vẹn, DB `doublet.localhost` sạch sau kiểm thử (`DIFF = {}`).
  - Đủ cơ sở kỹ thuật và số liệu thực nghiệm để chuyển sang lập dàn ý và viết Chương Kiểm thử của khóa luận tốt nghiệp sau khi merge bản vá **P0-FLOW-01** vào `main`.
