# CUM1C_REVIEW — Cụm 1C (`X-02`, `EXT-01`, `EXT-28`)

- **Batch / Luồng:** `Cụm 1C · Sales Target, Contact–Company N–N & Custom Fields/Tags UI` (`X-02`, `EXT-01`, `EXT-28`)
- **Owner:** Tuyền | **Branch:** `feat/cum1c-target-nn-custom-fields`
- **Baseline:** `origin/main` (`d247b84`)
- **Trạng thái:** `FINALIZED / ACCEPTED` (Scoped diff `/tmp/cum1c-target-nn-custom-fields-review.diff` **ACCEPTED** + đã vá 1 P1 & 2 P2; Backend **170/170 PASS** trước vá + re-test sau vá: `test_sales_targets` **2/2**, `test_contact_companies` **4/4**, `test_doublet_lead` **21/21** **PASS**; Frontend **13/13 PASS** sau vá + `vite build` **PASS** trên `baseline-qa-v2.localhost`; Manual Browser QA **NOT RUN** — **approved deferral** sang QA1/QA4 trên `main`)
- **Đặc tả:** [CUM1C_SPEC.md](../specs/CUM1C_SPEC.md)
- **Scoped diff:** `/tmp/cum1c-target-nn-custom-fields-review.diff`

---

## 1. Tóm tắt triển khai theo phạm vi đã duyệt

1. **`X-02` Sales Target (tách khỏi `X-03`):**
   - Tạo DocType `DoubleT Sales Target` (`target_key` unique, `period_start`/`period_end` tự tính cho `Monthly`/`Quarterly`/`Yearly`, 2 KPI tách riêng `Won Deal Value` mặc định và `Booked Sales`).
   - `doublet_crm/api/sales_targets.py` + `hooks.py`: `sales_target_permission_query`, `sales_target_has_permission`, `get_sales_targets`, `save_sales_target`, `delete_sales_target`, `get_sales_target_progress` (đối chiếu trực tiếp từ `doublet_crm/reports.py`, trả `actual=None` khi thiếu quyền Deal/Order, RBAC 4 vai trò + Guest `403`).
   - Frontend: `frontend/src/utils/salesTargets.js`, `SalesTargetsView.vue` (`/sales-targets`), `SalesTargetModal.vue`, mục **Sales Targets** trên `AppSidebar.vue` và liên kết tại `SalesPerformanceReport.vue`.

2. **`EXT-01` Contact–Company N–N:**
   - Tạo Child Table `DoubleT Contact Company` và thêm trường `companies` vào `DoubleT Contact` (giữ `company` làm Primary Company Mirror).
   - `DoubleTContact.validate()`: dùng `get_doc_before_save()` đồng bộ 2 chiều `company` ↔ `companies` không xung đột, tối đa 1 `is_primary=1` đang active; helper `contact_belongs_to_company()`.
   - Patch idempotent `doublet_crm.patches.backfill_contact_companies` trong `patches.txt`.
   - `doublet_crm/api/contact_companies.py`: `get_contact_companies`, `save_contact_companies`, `get_company_contacts` (phân trang server, permission-scoped).
   - Cập nhật đồng bộ 6 điểm backend: `doublet_deal.py`, `doublet_quotation.py` (giữ nguyên snapshot sau `Draft`), `pricing.py`, `sales_completion.py`, `doublet_lead.py` (convert Lead `COMPANY` tự động thêm Company mới vào `contact.companies` khi có quyền `write`), `duplicate_merge.py` (hợp nhất Contact/Company dedupe `DoubleT Contact Company`, đảm bảo tối đa 1 `is_primary=1` và đồng bộ `DoubleT Contact.company`).
   - Frontend: `frontend/src/utils/contactCompanies.js`, `ContactCompaniesSection.vue` trên `DoubleTContactInfoPanel.vue`, `get_company_contacts` trên `DoubleTEntityDetail.vue` & `DealCreateView.vue`.

3. **`EXT-28` Custom Fields & Tags UI:**
   - Tái sử dụng Frappe Core `Custom Field` (`custom_*`, allowlist 9 kiểu an toàn, `permlevel` `0`/`1`/`2`, gọi `frappe.clear_cache(doctype=dt)` ngay sau CRUD) và Frappe `Tag`/`Tag Link` (không tạo DocType song song).
   - `doublet_crm/api/custom_fields.py` & `doublet_crm/api/tags.py`: RBAC chặt chẽ (`Administrator`/`System Manager` quản trị schema, đọc/ghi theo `permlevel`, `list_available_tags` không rò rỉ tag từ record ngoài quyền, `get_tagged_docnames` khớp chính xác theo `Tag Link`).
   - Frontend: `frontend/src/utils/customFields.js`, `CustomFieldsSettingsView.vue` (`/settings/custom-fields`), `CustomFieldModal.vue`, `CustomFieldsSection.vue`, `RecordTagsSection.vue`, `TagFilterSelect.vue` tích hợp trên 4 Detail & 4 List Views (`LeadsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `DealsView.vue`).
   - Bản địa hóa: bổ sung 86 chuỗi tiếng Việt vào `doublet_crm/translations/vi.csv`.

---

## 2. Verification Matrix

| Hạng mục | Lệnh / Phạm vi | Site / Môi trường | Kết quả |
|---|---|---|---|
| QA Backup & Migrate | `bench --site baseline-qa-v2.localhost backup && bench --site baseline-qa-v2.localhost migrate` (gồm patch `backfill_contact_companies`) | `baseline-qa-v2.localhost` (`crm-frappe-1`, backup `20261218_100109`) | **PASS** |
| Backend Focused (`X-02`, `EXT-01`, `EXT-28`) | `test_sales_targets` (2/2), `test_contact_companies` (4/4, gồm case P2), `test_custom_fields_tags` (2/2) | `baseline-qa-v2.localhost` (`PYTHONPATH=/workspace/worktrees/cum1c-target-nn-custom-fields`) | **PASS 8/8** |
| Backend Regression | `test_reports` (56/56), `test_doublet_deal` (29/29), `test_doublet_deal_contacts` (4/4), `test_doublet_quotation` (27/27), `test_doublet_order` (21/21), `test_doublet_lead` (21/21, chạy lại sau vá P2), `test_duplicate_merge` (5/5) | `baseline-qa-v2.localhost` | **PASS 163/163** |
| **Tổng Backend** | Focused + Regression | `baseline-qa-v2.localhost` | **PASS 171/171** |
| Frontend Tests | `node --test frontend/tests/salesTargets.test.mjs frontend/tests/contactCompanies.test.mjs frontend/tests/customFieldsTags.test.mjs frontend/tests/translation.test.mjs` (sau vá P1/P2: 13/13) + `dealContacts.test.mjs` & `salesPerformanceReport.test.mjs` (11/11) | Local Node test runner | **PASS 24/24** |
| Production Build | `vite build --base=/assets/doublet_crm/frontend/` (chạy lại sau vá P1/P2; đã gỡ symlink `node_modules`) | `crm-frappe-1` | **PASS** |
| Manual Browser QA | Chrome `100%` (`1440×900`, `1366×768`) & `390×844` across 4 roles | — | **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`) |

---

## 3. Graphify & UI Design Standard Evidence

- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` có giới hạn đối chiếu trực tiếp các file mới hơn snapshot (`deal_contacts.py`, `duplicate_merge.py`, `sales_completion.py`, `doublet_lead.py`, `permissions.py`, `DealCreateView.vue`, `DoubleTEntityDetail.vue`). Không rebuild Graphify.
- **UI Design Standard v1.0:** áp dụng `NAV-01..06`, `BTN-01..03`, `DLG-01..03`, `FORM-01..05`, `LOOK-01..08`, `LIST-01..04`, `DETAIL-01..02`, `ERR-01`, `DATA-01..03`, `RES-01..03`, `A11Y-01..02`. Build PASS không thay Manual Browser QA.

---

## 4. Hướng dẫn Manual Browser QA (cho người dùng)

1. **`X-02` Sales Targets (`/sales-targets`):**
   - Đăng nhập `Sales Manager`: tạo chỉ tiêu `Won Deal Value` cho `Sales User`, mở **Details** kiểm tra drill-down Deal Won khớp `Sales Performance`, sửa/xóa chỉ tiêu.
   - Đăng nhập `Sales User`: xác nhận chỉ thấy chỉ tiêu của bản thân và không có nút **New Target** / **Edit** / **Delete**.
   - Kiểm tra Chrome zoom `100%` (`1440×900`, `1366×768`) và `390×844`.
2. **`EXT-01` Contact–Company N–N:**
   - Mở một `Contact`, gắn thêm Company thứ 2 trong khối **Companies**, thử **Set Primary** / **Deactivate**, kiểm tra tab **Contacts** trên Company thứ 2 hiển thị Contact đó.
   - Tạo Deal mới chọn Company thứ 2 và Contact đại diện này → lưu thành công.
3. **`EXT-28` Custom Fields & Tags:**
   - Đăng nhập `System Manager` / `Administrator`: vào `/settings/custom-fields`, tạo 1 Custom Field `custom_*` (`Select` hoặc `Data`) cho `DoubleT Lead` hoặc `DoubleT Deal` với `permlevel=0` và 1 field `permlevel=2`.
   - Mở hồ sơ Lead/Deal: nhập/lưu field `permlevel=0`, gắn Tag mới, kiểm tra lọc Tag ở List View chỉ khớp chính xác Tag đã chọn (không khớp tiền tố). Đăng nhập `Sales User` xác nhận không thấy/không sửa được field `permlevel=2` và không mở được `/settings/custom-fields`.

---

## 5. Phần loại trừ khỏi Scoped Diff

- Generated assets: `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`
- Graphify caches: `graphify-out/**`, `frontend/graphify-out/**`
- Pre-existing dirty files ngoài scope Cụm 1C: `doublet_crm/doublet_crm/doctype/doublet_task/__init__.py`, `frontend/src/components/ListViews/DealsListView.vue`, `frontend/src/components/UserDropdown.vue`, `frontend/src/components/ViewBreadcrumbs.vue`, `frontend/src/pages/CompanyDetailView.vue`, `frontend/src/utils/index.js`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`
