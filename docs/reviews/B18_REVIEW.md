# B18 · Review & DB Reconciliation Record — Dashboard, 6 nhóm Reports & Smart Insights

- **Batch:** `B18` (`FR-24`, `FR-25`, `FR-26`, `FR-27`, `FR-28`, `SM-05`)
- **Owner:** Thư
- **Branch / Baseline:** `fix/b18-reports-polish` @ `d01c4bc8f660c0622bfb6d7346e87518fa2cde9d` (`origin/main`)
- **Runtime QA Site:** `http://doublet.localhost:8000/doublet-crm` (container `crm-frappe-1`, timezone `Asia/Ho_Chi_Minh`)
- **Scope Boundary:** Chỉ trong phạm vi Reports, Dashboard & Smart Insights (`dashboard.py`, `reports.py`, `report_tools.py`, `SmartInsightsReport.vue`, `ActivityContactCenterReport.vue`, `CustomerJourneyReport.vue`, `Dashboard.vue`, tests liên quan). **Không mở rộng sang `B18b` (Saved Views / CSAT Reports)**; không chạm module Leads/Contacts/Companies/Deals/Quotations/Orders/WooCommerce/n8n; không commit/push/merge.
- **Graphify:** `FALLBACK` — `graphify` CLI không cài trên host/container (`graphify-out/graph.json` và `frontend/graphify-out/graph.json` có sẵn nhưng không có binary truy vấn); đã định vị trực tiếp theo paths trong Batch MD, `FEATURE_INDEX.md` và prompt. Không rebuild `graphify-out/`.

---

## 1. Lỗi phát hiện khi đối chiếu trực tiếp & Root-cause Fixes đã xử lý

| # | Vấn đề phát hiện trên `doublet.localhost` | Root cause | Khắc phục | Trạng thái |
|---|---|---|---|---|
| 1 | `export_report("pipeline-analytics")` crash `AttributeError: 'NoneType' object has no attribute 'startswith'` (Admin & Manager) | `doublet_crm/report_tools.py:345` gọi `row.get("probability_source", "").startswith(...)`; khi Deal không có probability, key tồn tại với giá trị `None` nên `.get(..., "")` vẫn trả `None`. | Đổi thành `(row.get("probability_source") or "").startswith("DoubleT Deal.")` + thêm unit test. | `VERIFIED_FIXED` |
| 2 | `Customer Journey` (API + UI + CSV) hiển thị hash ID (`3201pec9hk`, `ka792ntpsb`) thay vì tên Lead (`Google Play`, `Minh Anh`) | `doublet_crm/reports.py:643` query field `lead_name` không tồn tại trên `DoubleT Lead` (thực tế dùng `first_name`/`last_name`), và `DERIVED_FIELDS["DoubleT Lead"]` trong `report_tools.py` chưa có `lead_name`. | Query `first_name`, `last_name` trong `_journey_leads`, thêm `_lead_display_name(lead)` (vẫn giữ tương thích mock `lead_name` trong unit test), bổ sung `lead_name` vào `DERIVED_FIELDS["DoubleT Lead"]`. | `VERIFIED_FIXED` |
| 3 | `Guest` không bị chặn HTTP `403` trên `dashboard.get_overview` và `reports.get_activity_contact_center` | Hai endpoint thiếu guard `if frappe.session.user == "Guest": frappe.throw(..., frappe.PermissionError)` (khiến `get_overview` còn ghi `Error Log` khi `build_smart_insights` từ chối Guest). | Thêm guard `Guest` → HTTP `403 PermissionError` cho cả 2 endpoint + test + verify HTTP `403` trực tiếp trên `127.0.0.1:8000`. | `VERIFIED_FIXED` |
| 4 | `SmartInsightsReport.vue` bỏ qua `?severity=critical` khi mở từ thẻ **Critical Alerts** của Dashboard & `today` lệch UTC | `SmartInsightsReport.vue` không đọc `route.query` (cả khi mount và khi `<KeepAlive>` đổi query); `new Date().toISOString().slice(0, 10)` lấy ngày UTC thay vì local calendar date. | Đồng bộ `route.query.severity`/`alert_type`/`salesperson` + `watch`, dùng `formatInputDate(new Date())`, chỉnh `whitespace-nowrap` ở cột Action và `min-w-0` filter. | `VERIFIED_FIXED` (UI visual chờ Thư kiểm Chrome) |
| 5 | `ActivityContactCenterReport.vue` lệch `+7 giờ` mốc thời gian | `displayDateTime` nối `+ 'Z'` vào timestamp local `Asia/Ho_Chi_Minh` của Frappe. | Bỏ `+ 'Z'` để khớp `Dashboard.vue` và giờ site `Asia/Ho_Chi_Minh`. | `VERIFIED_FIXED` (UI visual chờ Thư kiểm Chrome) |
| 6 | Polish responsive `360px` cho Dashboard & Customer Journey funnel | `CustomerJourneyReport.vue` các cột funnel dùng `flex-1` trong `min-w-max` dễ hẹp; `Dashboard.vue` thiếu `flex-wrap` ở header Upcoming Activities, `min-w-0` ở card và `tabular-nums`. | Thêm `w-20 sm:w-28` cho cột funnel, `flex-wrap`/`min-w-0`/`tabular-nums` cho `Dashboard.vue`. | `VERIFIED_FIXED` |
| 7 | **Round 2 (Browser #1):** `Dashboard.vue` hiển thị nguyên văn chuỗi `{0}` ở `Upcoming Activities` & `Quotations to follow up` | `Dashboard.vue` gọi `<EmptyState :title="..." />` không truyền prop bắt buộc `name` và `description` (`EmptyState.vue` fallback `"It appears that there are currently no {0} available..."` + CSS `position: absolute` làm tràn card). | Thay bằng `DashboardEmpty` tĩnh ngay trong `Dashboard.vue` với mô tả tự nhiên (`"No upcoming activities scheduled yet."`, `"All valid sent and draft quotations are up to date."`, ...) và bổ sung nút điều hướng `Tasks`, `Appointments`, `Quotations`. | `VERIFIED_FIXED` |
| 8 | **Round 2 (Browser #2):** Bấm `Export CSV` ở `Smart Insights` báo đỏ `"Unsupported report filter: severity"` | `REPORTS["smart-insights"]["filters"]` trong `doublet_crm/report_tools.py` thiếu `"severity"` (và alias `"owner"`). | Bổ sung `"severity"` và `"owner"` (chuẩn hóa sang `"salesperson"`) vào allowlist filter của `smart-insights`, đồng thời bổ sung `"next_step"` vào `DERIVED_FIELDS` để xuất cột `next_step` ra CSV đúng quyền RBAC & chống formula injection. | `VERIFIED_FIXED` |
| 9 | **Round 2 (Browser #3):** Bấm `Create follow-up` ở `QA Company Deal` (`Unassigned`) thiếu phản hồi/trạng thái & bảng `Current alerts` thiếu cột `Next Step` | `smart_insights.py` chưa có trường `next_step` và chưa đánh dấu `follow_up.created/existing_task` từ các Task `[Smart Insight:...]` đang mở; `SmartInsightsReport.vue` chưa hiện toast, chưa khóa nút sang `Follow-up created`, chưa có link `Open Task` và khi lỗi lại gán vào `error` làm ẩn cả bảng. | Thêm `_next_step()` theo từng `alert_type` (hiển thị cột **Next Step** trên UI + CSV); tự động fallback gán `frappe.session.user` khi `owner` trống/`Unassigned`; nhận diện sẵn Task follow-up đang mở (`rsn5ftv11v`); thêm `toast.success`/`toast.error`, banner `Open Task (<id>)`, khóa nút `Follow-up created` ngay sau khi tạo và hiển thị banner quyền rõ ràng khi role không có `DoubleT Task.create`. | `VERIFIED_FIXED` |

---

## 2. Bảng đối chiếu chéo số liệu DB thực tế (`doublet.localhost`) theo 3 Role — Khớp 100% (`SM-05`)

- **Dữ liệu gốc trong MariaDB `doublet.localhost` tại thời điểm đo (`2026-12-13`):**
  - `DoubleT Lead`: **8** (`2026-11-22`..`2026-12-13`; Email: 3 thuộc `Administrator`, Zalo OA: 3, không source: 2; chưa convert Deal).
  - `DoubleT Deal`: **3** (`2026-09-27`; 1 `Won` = `100,000 USD` (`d8ue714li5`), 2 `New` (`OPEN`) = `200,000 USD` (`ge9v1vearu`, `h4nqto92al`), `deal_owner=None`, `expected_close_date=None`, `probability_configured=0`, `stage_entered_on=None`).
  - `DoubleT Deal Stage`: **3** (`New` OPEN, `Won` WON, `Lost` LOST).
  - `DoubleT Quotation`: **0** | `DoubleT Order`: **0** | `DoubleT Appointment`: **0**.
  - `DoubleT Call Log`: **12** (`2026-10-29`..`2026-12-01`; tổng duration `708s`, missed `3`; trong 30 ngày: `4` cuộc, missed `2`, duration `12s`; trong đó `k3b9pnu9t3` có `assigned_to=calls-demo-sales1@example.com`, `agent=Administrator`).
  - `DoubleT Task`: **3** (`1bulf45mpg` Done; `k3e02loejk` In Progress, `due_date=2026-12-01` quá hạn 12 ngày, `assigned_to=calls-demo-sales1@example.com`; `rsn5ftv11v` Todo, `due_date=2026-12-14`, `reference_docname=h4nqto92al`).
  - `Communication` (Email CRM): **5** (`4` Received, `1` Sent; `2026-12-10`..`2026-12-13`).
  - `DoubleT Conversation`: **5** | `DoubleT Message`: **21** (tất cả `is_simulated=1`).

| Nhóm / Báo cáo | KPI / Số liệu kiểm tra | `Administrator` (Admin) | `calls-demo-manager@example.com` (Sales Manager) | `calls-demo-sales1@example.com` (Sales User) | Đối chiếu DB (`frappe.get_list`) |
|---|---|---|---|---|---|
| **1. Dashboard Overview** (`REP-01`, `REP-14`) | Leads / Open Deals / Won Deals / Draft Quotes / Booked Orders / Booked Sales / Upcoming Appts / Critical Alerts | `8 / 2 / 1 / 0 / 0 / $0 / 0 / 3` | `8 / 2 / 1 / 0 / 0 / $0 / 0 / 3` | `1 / 0 / 0 / 0 / 0 / $0 / 0 / 1` | **Khớp 100%** (Sales1 chỉ đọc được 1 Lead `ka792ntpsb` và 1 Task `k3e02loejk`) |
| **2. Sales Performance** (`REP-02`, `EXT-13`, 365d) | Orders / Booked Sales / Won Deals / Won Value / Lost / Win Rate | `0 / $0 / 1 / $100,000 / 0 / 100%` | `0 / $0 / 1 / $100,000 / 0 / 100%` | `0 / $0 / 0 / $0 / 0 / 0%` | **Khớp 100%** (`d8ue714li5` Won `2026-09-27` nằm trong 365d, ngoài 30d) |
| **3. Pipeline Analytics** (`REP-07`, `EXT-32`, 365d / 30d) | Created Deals / Total Value / Open Pipeline / Lost Reasons / Overdue / Stale (`30d`) | `3 / $300,000 / $200,000 / 0 / 0 / 2` (30d created: `0`, stale: `2`) | `3 / $300,000 / $200,000 / 0 / 0 / 2` (30d created: `0`, stale: `2`) | `0 / $0 / $0 / 0 / 0 / 0` | **Khớp 100%** (2 Open Deals chưa sửa 77 ngày) |
| **4. Monthly Sales Forecast** (`EXT-15`) | Open Deals / In-Period / Missing Close Date / Weighted | `2 / 0 / 2 / Unknown (None)` | `2 / 0 / 2 / Unknown (None)` | `0 / 0 / 0 / Unknown (None)` | **Khớp 100%** (không ép Unknown thành `0`) |
| **5. Stage Aging** (`EXT-33`) | Known / Unknown / Avg Days | `0 / 2 / Unknown` | `0 / 2 / Unknown` | `0 / 0 / Unknown` | **Khớp 100%** (`stage_entered_on` & `Version` transition đều trống → giữ `Unknown`) |
| **6. Customer Journey & Funnel** (`REP-06`, `EXT-14`, 30d) | Cohort Leads / Deal / Won / Quote / Order / `lead_name` sample | `8 / 0 / 0 / 0 / 0` (`Google Play`, `Minh Thư`, ...) | `8 / 0 / 0 / 0 / 0` (`Google Play`, `Minh Thư`, ...) | `1 / 0 / 0 / 0 / 0` (`Minh Anh`) | **Khớp 100%** (đã sửa hiển thị đúng tên Lead thay vì hash ID; lọc `source=Email` & `salesperson=Administrator` trả `3` Leads khớp DB) |
| **7. Quotation & Order** (`REP-08`) | Quotations / Accepted / Orders / Booked Sales | `0 / 0 / 0 / $0` | `0 / 0 / 0 / $0` | `0 / 0 / 0 / $0` | **Khớp 100%** (DB hiện có 0 Quotation, 0 Order) |
| **8. Activity & CC — Call Logs** (`REP-03`) | Total / Missed / Duration (`365d`; `30d`) | `12 / 3 / 708s` (`30d`: `4 / 2 / 12s`) | `12 / 3 / 708s` (`30d`: `4 / 2 / 12s`) | `1 / 1 / 0s` (`30d`: `1 / 1 / 0s`) | **Khớp 100%** (Sales1 thấy đúng `k3b9pnu9t3`) |
| **9. Activity & CC — Tasks, Appts & Reminders** (`REP-03`) | Tasks (Done / Pend / Overdue) / Appts / Reminders | `3 (1 / 2 / 1) / 0 / (0, 0)` | `2 (1 / 1 / 1) / 0 / (0, 0)` | `1 (0 / 1 / 1) / 0 / (0, 0)` | **Khớp 100%** (`frappe.get_list` Task scope từng role) |
| **10. Activity & CC — Email & Zalo OA** (`REP-03`) | Email (In / Out) / Zalo (Conv / Msg / Sim) | `(4 / 1) / (5 / 21 / 21)` | `(0 / 0) / (5 / 21 / 21)` | `(0 / 0) / (2 / 13 / 13)` | **Khớp 100%** (Manager không có role `Inbox User` nên Frappe `Communication` permission query trả `0` Email) |
| **11. Smart Insights & Deal Health** (`REP-09`, `REP-10`) | Alerts (Total / Critical / Warning) / Health Deals (`Category`) | `3 / 3 / 0` (`ge9v1vearu`, `h4nqto92al` stale 77d; `k3e02loejk` overdue 12d) / `2` (`Insufficient Evidence`) | `3 / 3 / 0` / `2` (`Insufficient Evidence`) | `1 / 1 / 0` (`k3e02loejk`) / `0` | **Khớp 100%**; Manager/Sales1 bị chặn `create_follow_up_task` đúng theo quyền `DoubleT Task.create = 0`; Admin tạo `rsn5ftv11v` (`Follow up: QA Company Deal`) trên `h4nqto92al` thành công |
| **12. Export CSV & Saved Filters** (`REP-12`) | CSV rows (`sales / pipeline / journey / qo / activity / insights`) & Saved Filters CRUD | `1 / 17 / 10 / 1 / 46 / 5` · Saved CRUD `PASS` | `1 / 16 / 10 / 1 / 12 / 1` · Saved CRUD `PASS` | `1 / 7 / 2 / 1 / 1 / 1` · Saved CRUD `PASS` | **Khớp 100%** theo DocPerm `export` từng role (Manager có `export=0` ở `DoubleT Deal Stage` nên `smart-insights` CSV bỏ qua alert gắn Deal Stage; Sales1 chỉ có `export=1` ở Lead/Deal); UTF-8 BOM + chống formula injection đầy đủ |

> **Kiểm tra Guest (`HTTP 403`):** Gửi HTTP GET trực tiếp tới `http://127.0.0.1:8000/api/method/...` (`Host: doublet.localhost`) không session cho cả **9/9** endpoints (`dashboard.get_overview`, 5 endpoints `reports.*`, `smart_insights.get_smart_insights`, `report_tools.export_report`, `report_tools.get_saved_filters`) → tất cả trả **HTTP 403**.

---

## 3. Kết quả kiểm thử tự động & Build sau lần sửa cuối

| Hạng mục | Lệnh chạy | Kết quả |
|---|---|---|
| Backend Dashboard | `docker exec crm-frappe-1 bash -lc 'cd /home/frappe/frappe-bench && bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_dashboard'` | **PASS 7/7** |
| Backend Activity & CC | `... --module doublet_crm.test_activity_reports` | **PASS 9/9** |
| Backend Smart Insights & Export | `... --module doublet_crm.test_smart_insights` | **PASS 30/30** (gồm test CSV filter `severity`/`owner` + `next_step` & `create_follow_up_task` fallback `Unassigned` → `session.user`) |
| Backend Sales/Pipeline/Journey/QO | `... --module doublet_crm.test_reports` | **PASS 56/56** |
| Frontend Reports & Dashboard | `bash scripts/agent/verify.sh frontend tests/reportsHub.test.mjs tests/salesPerformanceReport.test.mjs tests/pipelineAnalytics.test.mjs tests/customerJourneyReport.test.mjs tests/quotationOrderReport.test.mjs tests/activityContactCenterReport.test.mjs tests/smartInsights.test.mjs` | **PASS 39/39** (gồm kiểm tra không còn `EmptyState` `{0}`, có cột `Next Step`, `Follow-up created`, `Open Task` & `toast`) |
| Production Build & Cache | `yarn build` trong `/home/frappe/frappe-bench/apps/doublet_crm/frontend` + `bench --site doublet.localhost clear-cache` | **PASS** |
| DB Reconciliation & HTTP 403 | Script đối chiếu trực tiếp 3 role + 9 endpoints Guest HTTP 403 + CSV `smart-insights` (`severity=critical`, cột `next_step`) + `create_follow_up_task` cho Deal `Unassigned` + Saved Filters round-trip trên `doublet.localhost` | **PASS 100%** |
| Manual Browser QA (Chrome 100% & 360px) | Thư kiểm tra trực tiếp trên `http://doublet.localhost:8000/doublet-crm` (Dashboard, 6 tab Reports, biểu đồ, drill-down, CSV, responsive 360px) | **NOT RUN** (chờ Thư nghiệm thu tay trước commit/push) |

---

## 4. Trạng thái 18 dòng Checklist Reports & Phạm vi B18 (Không mở rộng B18b)

| Checklist ID | Tên hạng mục | Kết quả kỹ thuật (Backend / API / DB / Frontend Tests) | Ghi chú nghiệm thu |
|---|---|---|---|
| `REP-01` | Dashboard tổng quan nhanh | **PASS** (100% DB match + Guest 403) | Chờ Thư kiểm tra nhanh Chrome 100% & 360px |
| `REP-02` | Sales Performance theo nhân viên/kỳ | **PASS** (56/56 + 100% DB match) | DB demo có 0 Order, 1 Won Deal (`2026-09-27`) |
| `REP-03` | Activity & Contact Center Reports | **PASS** (9/9 + 100% DB match + fix timezone `+Z` + Guest 403) | Giữ rõ giới hạn attribution Email/Zalo theo spec |
| `REP-04` | Reports Hub 6 nhóm báo cáo | **PASS** (39/39 frontend + 6 routes live) | Chờ Thư kiểm tra giao diện 6 tab |
| `REP-05` | Bộ lọc thời gian, nhân viên, so sánh kỳ | **PASS** (date/owner/source/channel/compare + saved filters) | Team filter undisclosed unsupported đúng spec |
| `REP-06` | Customer Journey: Lead → Order | **PASS** (đã fix `lead_name` từ `first_name`/`last_name`) | Chờ Thư kiểm tra drill-down & funnel trên trình duyệt |
| `REP-07` | Pipeline Analytics | **PASS** (100% DB match 30d/365d + risk drill-down) | Chờ Thư kiểm tra biểu đồ & bảng |
| `REP-08` | Quotation & Order Analytics | **PASS** (unit tests + API/DB match `0/0`) | DB demo chưa có Quotation/Order mẫu |
| `REP-09` | Smart Insights: cảnh báo có lý do & thao tác | **PASS** (3/3/1 alerts theo 3 role + fix `?severity=critical`) | Chờ Thư kiểm click từ Dashboard → Critical Alerts |
| `REP-10` | Deal Health Score minh bạch | **PASS** (`Insufficient Evidence` không ép 0/Healthy) | 2 Open Deals giữ `Insufficient Evidence` (1/4 factor) |
| `REP-11` | Biểu đồ trực quan, drill-down, trạng thái rỗng | **PASS** (39/39 frontend + fix width cột funnel) | Chờ Thư kiểm tra Chrome 100% & 360px |
| `REP-12` | Export CSV & Saved Filters cá nhân | **PASS** (28/28 + fix crash `pipeline-analytics` CSV + `lead_name` CSV) | Tôn trọng DocPerm `export` từng role |
| `REP-14` | Dashboard trung tâm điều hành | **PASS** (Needs Attention + Upcoming Activities + fix `flex-wrap`/`tabular-nums`) | Khớp Smart Insights engine dùng chung |
| `EXT-13` | Won Deal Value theo kỳ | **PASS** (`$100,000` cho `d8ue714li5` trong 365d) | Đã đối chiếu DB |
| `EXT-14` | Funnel theo nhóm Lead cùng kỳ | **PASS** (8/8 Admin & Manager, 1/1 Sales1, lọc `source`) | Đã sửa hiển thị tên Lead thực |
| `EXT-15` | Dự báo doanh thu theo Expected Close Date | **PASS** (unknown giữ nguyên, không ép 0; CSV đã fix) | Deal demo chưa cấu hình probability |
| `EXT-32` | Lost Reason Analytics | **PASS** (unit tests + DB match `0` Lost Deal) | Đã đối chiếu DB |
| `EXT-33` | Deal đứng lâu ở một stage (Stage Aging) | **PASS** (`stage_entered_on`/Version trống → `Unknown` minh bạch) | Không dùng `modified` giả lập aging |

- **Xác nhận phạm vi:** Không triển khai `B18b` (`CC-08` CSAT Reports / `EXT-25` Saved Views cho Leads/Deals) và không triển khai `REP-13` AI Reporting.
