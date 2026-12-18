# B15 · Bulk Actions (`X-16`) & 360° Profile PDF/Excel Export (`X-17`) · 18/12/2026

- **Batch / Checklist IDs:** `B15` (`X-16`, `X-17`)
- **Branch:** `feat/b15-bulk-actions-export-pdf-excel`
- **Baseline:** `origin/main` (`5c50fe6`, sau PR #80 B14)
- **Site kiểm thử:** `doublet.localhost` (`crm-frappe-1`, `http://doublet.localhost:8000/doublet-crm`)
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **24/24 PASS**, Frontend **16/16 PASS**, Guest HTTP **403 4/4**, `yarn build` + `clear-cache` + `clear-website-cache` **PASS**; Manual Browser QA `NOT RUN`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`): truy vấn `history`, `permissions`, `report_tools`, `pdf`, `doublet_lead`, `doublet_deal`, `doublet_task`, `doublet_contact`, `doublet_company` → định vị `doublet_crm/permissions.py`, `doublet_crm/report_tools.py`, `doublet_crm/doublet_crm/doctype/doublet_quotation/quotation_pdf.py`, `doublet_crm/test_users_assignments.py`, `doublet_crm/test_history` / `doublet_lead` / `doublet_deal` / `doublet_task`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`): truy vấn `LeadsView`, `DealsView`, `Tasks`, `ContactDetailView`, `CompanyDetailView`, `useDoubleTLeads`, `useDoubleTDeals`, `DoubleTEntityDetail` → định vị `LeadsView.vue`, `DealsView.vue`, `Tasks.vue`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue`.
  - `FALLBACK` có giới hạn cho các file mới hơn snapshot (`doublet_crm/api/history.py`, `doublet_crm/api/scheduled_reports.py`, `doublet_crm/translations/vi.csv`), đã đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 1. Bảng Checklist ID & Evidence

| Checklist ID | Hạng mục | Trạng thái | Evidence & Chi tiết triển khai |
|---|---|---|---|
| `X-16` | Thao tác hàng loạt (Bulk Actions: Assign Owner, Update Status/Stage, Delete) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `doublet_crm/api/bulk_actions.py` (`get_bulk_action_options`, `execute_bulk_action`; whitelist `DoubleT Lead`, `DoubleT Deal`, `DoubleT Task`; giới hạn `100` bản ghi/lượt; savepoint từng phần `{doctype, action, total, succeeded, failed, succeeded_names, errors}`; `bulk_delete` chặn `Sales User` & `Guest` `HTTP 403`; kiểm tra owner active CRM role loại `Guest` & integration). Frontend: `BulkActionBar.vue`, `useBulkActions.js`, `utils/bulkActions.js`, `FrappeLeadsListView.vue`, `FrappeDealsListView.vue`, `LeadsView.vue`, `DealsView.vue`, `Tasks.vue`. `test_b15_bulk_export` + `b15BulkExport.test.mjs`: **PASS**. |
| `X-17` | Xuất hồ sơ & giao dịch tổng hợp 360° PDF / Excel (`.xlsx`) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `doublet_crm/api/profile_export.py` (`export_profile_xlsx`, `export_profile_pdf`; tái sử dụng `history.py` cho `DoubleT Contact` & `DoubleT Company`; Excel 5 sheet `Overview`, `Deals`, `Quotations`, `Orders`, `Activities` qua `openpyxl` + `_safe_cell` chống formula injection + ngày `dd/mm/yyyy`; PDF UTF-8 tiếng Việt qua `frappe.utils.pdf.get_pdf` kèm `dd/mm/yyyy HH:mm` & người xuất; RBAC chặt lọc giao dịch con & `Guest 403`). Frontend: `ProfileExportMenu.vue`, `utils/profileExport.js`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue`, `vi.csv` (+25 chuỗi). `test_b15_bulk_export` + `b15BulkExport.test.mjs`: **PASS**. |

---

## 2. Tổng hợp Lệnh Kiểm Thử Tự Động & Build

| Nhóm kiểm thử | Lệnh thực thi | Kết quả |
|---|---|---|
| Schema / Migration | Không thay đổi DocType schema (`doublet_crm/api/*` thuần API) | **NOT REQUIRED** |
| Backend Focused B15 | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_b15_bulk_export` | **PASS 5/5** |
| Backend Regression | `run-tests` cho `test_history` (**12/12**), `test_users_assignments` (**4/4**), `test_ui_boot` (**3/3**) | **PASS 19/19** (Tổng Backend **24/24 PASS**) |
| Frontend Focused + i18n + Regression | `node --test frontend/tests/b15BulkExport.test.mjs frontend/tests/translation.test.mjs frontend/tests/taskFilters.test.mjs frontend/tests/returningCustomer.test.mjs frontend/tests/permissions.test.mjs` | **PASS 16/16** |
| Live Guest HTTP 403 | `urllib.request` tới `get_bulk_action_options`, `execute_bulk_action`, `export_profile_xlsx`, `export_profile_pdf` (`Host: doublet.localhost`) | **PASS 4/4 (HTTP 403)** |
| Frontend Build & Cache | `yarn build` (2549 modules, 0 lỗi) + `bench --site doublet.localhost clear-cache` + `clear-website-cache` | **PASS** |
| Manual Browser QA | Chrome Zoom `100%` (Desktop & `360×800`) | **NOT RUN** |

---

## 3. Rà soát UI/UX & Quy chuẩn

- `BulkActionBar.vue` và modal thao tác hàng loạt sử dụng nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`, `z-50`), độ tương phản cao (nút primary `#111827` chữ trắng, nút Delete `#dc2626` chữ trắng), không dùng `window.confirm`/`window.alert`, ẩn nút **Delete** khi `!canDelete` (`Sales User`).
- `ProfileExportMenu.vue` dùng dropdown nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`, `z-50`), tải trực tiếp file `.xlsx` / `.pdf` qua `fetch` blob có trạng thái loading & toast lỗi rõ ràng.
- Ngày xuất và ngày tạo hiển thị đúng định dạng `dd/mm/yyyy` (`dd/mm/yyyy HH:mm`); bố cục flex-wrap co giãn an toàn ở `360×800`.
