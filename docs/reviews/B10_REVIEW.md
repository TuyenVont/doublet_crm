# B10 · Field Audit Log (`X-03`) · 18/12/2026

- **Batch / Checklist ID:** `B10` (`X-03`)
- **Branch:** `feat/b10-audit-log`
- **Baseline:** `origin/main` (`16a9144`, sau PR #83)
- **Site kiểm thử:** `doublet.localhost` (`crm-frappe-1`, `http://doublet.localhost:8000/doublet-crm`)
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **21/21 PASS**, Frontend **9/9 PASS**, Guest HTTP **403 2/2**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS**; Manual Browser QA `NOT RUN`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`): truy vấn `doublet_lead`, `doublet_deal`, `doublet_contact`, `doublet_company`, `doublet_quotation`, `doublet_order`, `permissions`, `openpyxl`, `xlsx`, `version` → định vị `doublet_crm/permissions.py`, `doublet_crm/report_tools.py`, `doublet_crm/stage_aging.py`, `doublet_crm/doublet_crm/doctype/doublet_*/`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`): truy vấn `DoubleTEntityDetail`, `DealDetailView`, `ContactDetailView`, `CompanyDetailView`, `QuotationForm`, `OrderForm`, `FrappeLead`, `LeadDetail` → định vị `router.js` và 6 màn hình chi tiết đang dùng thực tế (`FrappeLead.vue`, `DealDetailView.vue`, `ContactDetailView.vue`, `CompanyDetailView.vue` / `DoubleTEntityDetail.vue`, `QuotationForm.vue`, `OrderForm.vue`).
  - `FALLBACK` có giới hạn đối chiếu trực tiếp 6 file `.json` DocType, `hooks.py`, `frappe/core/doctype/version/version.py` và `doublet_crm/translations/vi.csv`. Không rebuild Graphify.

---

## 1. Bảng Checklist ID & Evidence

| Checklist ID | Hạng mục | Trạng thái | Evidence & Chi tiết triển khai |
|---|---|---|---|
| `X-03` | Field Audit Log — Lịch sử thay đổi trường dữ liệu (`Version`, `track_changes = 1`, 6 DocType lõi, UI & Export `.xlsx`) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | Bật `track_changes = 1` trên `DoubleT Contact` và `DoubleT Company` (hoàn thiện đủ 6 DocType cùng `DoubleT Lead`, `DoubleT Deal`, `DoubleT Quotation`, `DoubleT Order`); `doublet_crm/api/audit_log.py` (`ALLOWED_AUDIT_DOCTYPES`, `get_record_audit_log`, `export_record_audit_log_xlsx` dùng `openpyxl` + `_safe_cell` chống Excel formula injection, parse `changed`/`added`/`removed`/`row_changed`, mask `Password`/tên nhạy cảm/`permlevel` hạn chế, RBAC 4 vai trò + Guest `403`); `frontend/src/utils/auditLog.js`, `frontend/src/components/AuditLogPanel.vue` (tải lười theo tab, filter trường/người sửa, `dd/mm/yyyy HH:mm`, nền trắng đặc `#ffffff`), gắn tab **Audit Log** trên đủ 6 trang chi tiết (`FrappeLead.vue`, `DealDetailView.vue`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue` cho `CompanyDetailView.vue`, `QuotationForm.vue`, `OrderForm.vue`), `vi.csv` (+24 chuỗi). `test_b10_audit_log` (**6/6 PASS**) + `b10AuditLog.test.mjs` (**5/5 PASS**) + `translation.test.mjs` (**4/4 PASS**). |

---

## 2. Tổng hợp Lệnh Kiểm Thử Tự Động & Build

| Nhóm kiểm thử | Lệnh thực thi | Kết quả |
|---|---|---|
| Migrate Schema | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost migrate` | **PASS** |
| Backend Focused B10 | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_b10_audit_log` | **PASS 6/6** (`3.701s`) |
| Backend Regression | `run-tests` cho `doublet_crm.test_history` (**12/12**, `6.299s`) & `doublet_crm.test_ui_boot` (**3/3**, `0.002s`) | **PASS 15/15** (Tổng Backend **21/21 PASS**) |
| Frontend Focused + i18n | `node --test frontend/tests/b10AuditLog.test.mjs frontend/tests/translation.test.mjs` | **PASS 9/9** (`5/5` + `4/4`) |
| Live Guest HTTP 403 | `urllib.request` tới `get_record_audit_log` & `export_record_audit_log_xlsx` (`Host: doublet.localhost`) | **PASS 2/2 (HTTP 403)** |
| Frontend Build & Cache | `yarn build` (`2566 modules`, `1m 39s`) + `bench --site doublet.localhost clear-cache` + `clear-website-cache` | **PASS** (0 lỗi) |
| Manual Browser QA | Chrome Zoom `100%` (Desktop & `360×800`) | **NOT RUN** |

---

## 3. Rà soát Kiến trúc & Quy chuẩn UI/UX

- Tái sử dụng 100% Frappe core `Version` (`track_changes = 1`), không tạo DocType lịch sử mới, không sửa `apps/frappe/`, không dùng `crm.api.*` và không thay đổi business logic cũ của 6 DocType lõi.
- `AuditLogPanel.vue` dùng control nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`), nút tương phản cao (`#111827` nền tối chữ trắng cho `Export Excel (.xlsx)`, `#ffffff` viền xám chữ đậm cho `Refresh`/`Reset`), thời gian chuẩn `dd/mm/yyyy HH:mm`, responsive không tràn ngang ở `360×800`.
- Đã kiểm tra tĩnh Vue Composition API imports (`ref`, `computed`, `watch`, `onMounted`, `nextTick`, `reactive`, `onBeforeUnmount`, `defineComponent`, `h`) trên `AuditLogPanel.vue` và cả 6 màn hình chi tiết: **0 thiếu import**.
