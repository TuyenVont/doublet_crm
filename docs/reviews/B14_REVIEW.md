# B14 · Period Comparison (MoM / QoQ) & Scheduled Email Reports · 18/12/2026

- **Batch / Checklist IDs:** `B14` (`X-08`, `X-10`)
- **Branch:** `feat/b14-reports-mom-qoq-scheduled-email`
- **Baseline:** `origin/main` (`e379bbb`, sau PR #78 B17 & PR #79 B18b)
- **Site kiểm thử:** `doublet.localhost` (`crm-frappe-1`, `http://doublet.localhost:8000/doublet-crm`)
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **75/75 PASS**, Frontend **27/27 PASS**, Guest HTTP **403 4/4**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS**; Manual Browser QA `NOT RUN`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`): truy vấn `reports.py`, `report_tools`, `dashboard.py`, `hooks.py`, `sendmail`, `scheduler` → định vị `doublet_crm/reports.py`, `doublet_crm/report_tools.py`, `doublet_crm/test_reports.py`, `doublet_crm/test_activity_reports.py`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`): truy vấn `ReportsPage`, `ReportsFilters`, `reportFilters`, `utils/reports`, `router.js` → định vị `frontend/src/components/Reports/ReportsFilters.vue`, `frontend/src/utils/reportFilters.js`, `frontend/src/router.js`.
  - `FALLBACK` có giới hạn cho các file B16/B17/B18b mới hơn snapshot (`ContactCenterFrtCsatReport.vue`, `doublet_crm/api/templates.py`, `doublet_crm/translations/vi.csv`), đã đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 1. Bảng Checklist ID & Evidence

| Checklist ID | Hạng mục | Trạng thái | Evidence & Chi tiết triển khai |
|---|---|---|---|
| `X-08` | So sánh kỳ nâng cao MoM / QoQ / Previous Period & Export CSV | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `doublet_crm/reports.py` (`get_period_comparison`, xử lý chuẩn tháng 28/29/30/31, quý, kỳ liền trước, công thức `delta`/`pct_change`, `previous == 0` trả `pct_change=None` + `trend_label="new"/"flat"`), `doublet_crm/report_tools.py` (`period-comparison` UTF-8 BOM + `_safe_cell` chống CSV injection), `PeriodComparisonReport.vue`, `periodComparison.js`, `utils/reports.js`, `router.js`, `ReportsPage.vue`. `test_reports_b14` + `reportsB14.test.mjs`: **PASS**. |
| `X-10` | Gửi báo cáo định kỳ qua Email (`DoubleT Scheduled Report`) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | DocType `DoubleT Scheduled Report` (`parse_and_validate_recipients`, `send_hour` 0–23, `day_of_month` 1–28), `doublet_crm/api/scheduled_reports.py` (CRUD + `toggle_scheduled_report` + `send_test_now` HTML digest + CSV/PDF qua `get_pdf` + `frappe.sendmail` tôn trọng Email Account outgoing B16, bắt lỗi SMTP an toàn không crash 500), `hooks.py` (`hourly` scheduler + idempotency `last_period_key` chống gửi lặp + kiểm tra owner còn quyền Manager/Admin), `ScheduledReportsPanel.vue` (modal `bg-white` `#ffffff` `z-50`, `dd/mm/yyyy HH:mm`, ẩn thao tác với `Sales User`), `vi.csv` (+76 chuỗi). `test_reports_b14` + `reportsB14.test.mjs`: **PASS**. |

---

## 2. Tổng hợp Lệnh Kiểm Thử Tự Động & Build

| Nhóm kiểm thử | Lệnh thực thi | Kết quả |
|---|---|---|
| Migrate Schema | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost migrate` | **PASS** |
| Backend Focused B14 | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_reports_b14` | **PASS 3/3** |
| Backend Regression | `run-tests` cho `test_reports` (**56/56**), `test_activity_reports` (**9/9**), `test_contact_center_b18b` (**4/4**), `test_ui_boot` (**3/3**) | **PASS 72/72** (Tổng Backend **75/75 PASS**) |
| Frontend Focused + Hub + i18n + Regression | `node --test frontend/tests/reportsB14.test.mjs frontend/tests/reportsHub.test.mjs frontend/tests/translation.test.mjs frontend/tests/internalNotesB18b.test.mjs frontend/tests/salesPerformanceReport.test.mjs` | **PASS 27/27** |
| Live Guest HTTP 403 | `urllib.request` tới `get_period_comparison`, `list_scheduled_reports`, `save_scheduled_report`, `send_test_now` (`Host: doublet.localhost`) | **PASS 4/4 (HTTP 403)** |
| Frontend Build & Cache | `yarn build` (2544 modules, 1m 50s) + `bench --site doublet.localhost clear-cache` + `clear-website-cache` | **PASS** (0 lỗi) |
| Manual Browser QA | Chrome Zoom `100%` (Desktop & `360×800`) | **NOT RUN** |

---

## 3. Rà soát UI/UX & Quy chuẩn PR #79

- `ReportsFilters.vue` giữ nguyên `dd/mm/yyyy` (`formatDisplayDate` / `parseDisplayDate`) và `lg:items-start` căn thẳng hàng với bộ lọc nhân viên.
- `ScheduledReportsPanel.vue` dùng modal nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`, `z-50`), không dùng `window.confirm`/`window.alert`, hiển thị `dd/mm/yyyy HH:mm`, responsive card `< md` / table `md+` không tràn ngang ở `360×800`.
- `Sales User` chỉ xem dữ liệu thuộc phạm vi của mình ở `X-08` và nhận thông báo phân quyền rõ ràng ở `X-10` (chặn `HTTP 403` từ backend ở mọi API quản trị lịch).
