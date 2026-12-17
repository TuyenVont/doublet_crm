# B14 · Period Comparison (MoM / QoQ) & Scheduled Email Reports

- **Batch:** `B14` (`X-08`, `X-10`)
- **Baseline:** `origin/main` (`e379bbb`, đã gồm PR #78 B17 & PR #79 B18b)
- **Mục tiêu:** Gỡ `BLOCKED_SPEC` cho `X-08` và `X-10`, triển khai trọn vẹn báo cáo so sánh kỳ nâng cao (MoM / QoQ / Previous Period) và hệ thống lập lịch gửi báo cáo định kỳ qua Email (Digest + CSV/PDF).

---

## 1. `X-08` · So sánh kỳ nâng cao (MoM / QoQ / Previous Period)

### 1.1 Chế độ so sánh & xử lý ngày lịch (`doublet_crm.reports`)
- Endpoint `doublet_crm.reports.get_period_comparison(mode="mom", start_date=None, end_date=None, salesperson=None, owner=None, from_date=None, to_date=None)`:
  - Hỗ trợ 3 chế độ `mode`:
    - `mom`: Tháng hiện tại vs Tháng trước. Nếu `start_date`/`end_date` không truyền, lấy tháng dương lịch hiện tại (`01..cuối tháng`). Nếu truyền, dịch lùi đúng 1 tháng lịch (kẹp ngày theo số ngày thực tế `28/29/30/31` của tháng trước; trường hợp cả tháng `01..ngày cuối tháng` thì kỳ trước cũng lấy trọn `01..ngày cuối tháng` của tháng trước).
    - `qoq`: Quý hiện tại vs Quý trước. Nếu `start_date`/`end_date` không truyền, lấy quý dương lịch hiện tại (`01..cuối quý`). Nếu truyền trọn quý thì đối chiếu trọn quý trước; nếu truyền khoảng con trong quý thì dịch lùi đúng 3 tháng lịch (kẹp ngày 28/29/30/31).
    - `previous_period`: Kỳ liền trước có cùng độ dài ngày (`_previous_period`). Nếu không truyền ngày, mặc định 30 ngày gần nhất kết thúc hôm nay.
  - Validate khoảng ngày qua `_validated_range` (`start <= end`, tối đa `366` ngày).

### 1.2 Chỉ số so sánh, công thức & xử lý biên
- Các chỉ số cốt lõi:
  1. `won_deal_value`: Doanh thu Won Deals (`DoubleT Deal` theo `won_on`)
  2. `booked_sales`: Doanh thu Booked Orders (`DoubleT Order` trạng thái `Confirmed`/`Completed` theo `order_date`)
  3. `new_leads`: Số Lead mới (`DoubleT Lead` theo `creation`)
  4. `won_deals`: Số Deal Won (`DoubleT Deal` theo `won_on`)
  5. `lead_conversion_rate`: Tỷ lệ chuyển đổi Lead → Deal (%) trên tập Lead tạo trong kỳ (`converted_leads / new_leads * 100`, `0.0` nếu `new_leads == 0`)
  6. `win_rate`: Tỷ lệ thắng Deal (%) (`won / (won + lost) * 100`, `0.0` nếu `won + lost == 0`)
  7. `average_order_value`: Giá trị trung bình đơn hàng (AOV = `booked_sales / order_count`, `0.0` nếu `order_count == 0`)
  8. `average_deal_value`: Giá trị trung bình Deal Won (`won_deal_value / won_deals`, `0.0` nếu `won_deals == 0`)
- Công thức chuẩn:
  - `delta = round(current - previous, 2)` (với count là số nguyên)
  - Khi `previous != 0`: `pct_change = round(((current - previous) / previous) * 100, 2)`; `trend_label` = `"up"` (`delta > 0`), `"down"` (`delta < 0`), `"flat"` (`delta == 0`).
  - Khi `previous == 0`: `pct_change = None`; `trend_label` = `"new"` nếu `current > 0`, `"flat"` nếu `current == 0`. Không chia cho 0, không phát sinh `NaN`/`Infinity`.
  - Khi thiếu quyền đọc DocType nguồn của chỉ số: `current = previous = delta = pct_change = None`, `trend_label = "unavailable"`.

### 1.3 Export CSV & RBAC
- Đăng ký `"period-comparison"` trong `doublet_crm/report_tools.py` (`REPORTS`), xuất CSV UTF-8 BOM (`\ufeff`) + chống CSV injection (`_safe_cell`), lọc chỉ số theo quyền `read` + `export` của từng DocType nguồn.
- **RBAC:** `Guest` chặn `HTTP 403`. `Administrator` / `Sales Manager` xem toàn đội hoặc lọc theo `salesperson`/`owner`. `Sales User` chỉ xem số liệu thuộc phạm vi của chính mình; cố tình truyền `salesperson`/`owner` khác bản thân bị chặn `HTTP 403`.

### 1.4 Giao diện (`X-08`)
- Thêm tab/màn hình **Period Comparison (MoM / QoQ)** tại `/doublet-crm/reports/period-comparison` (`PeriodComparisonReport.vue`, `utils/reports.js`, `router.js`, `ReportsPage.vue`).
- Giữ nguyên chuẩn PR #79: `dd/mm/yyyy` (`formatDisplayDate` / `parseDisplayDate`), `ReportsFilters.vue` (`lg:items-start`), badge tăng xanh / giảm đỏ / `New` / `N/A`, bảng so sánh chi tiết + Export CSV, responsive `360×800`.

---

## 2. `X-10` · Gửi báo cáo định kỳ qua Email (`DoubleT Scheduled Report`)

### 2.1 Schema DocType `DoubleT Scheduled Report`
- Module: `DoubleT CRM`, `autoname: hash`, `title_field: report_title`.
- Fields: `report_title` (Data, reqd), `report_type` (`Sales Performance`, `Pipeline Analytics`, `Period Comparison (MoM/QoQ)`, `Contact Center FRT & CSAT`), `frequency` (`Daily`, `Weekly`, `Monthly`), `send_hour` (Int `0–23`), `day_of_week` (`Monday..Sunday`), `day_of_month` (Int `1–28`), `attachment_format` (`CSV`, `PDF`), `recipients` (Small Text, validate danh sách email hợp lệ phân tách dấu phẩy/xuống dòng), `enabled` (Check), `last_sent_at` (Datetime, read_only), `last_period_key` (Data, read_only), `last_run_status` (`Never`, `Sent`, `Skipped`, `Failed`, read_only), `last_error` (Small Text, read_only).
- DocPerm: `System Manager` và `Sales Manager` toàn quyền; `Sales User` và `Guest` không có quyền (`HTTP 403`).

### 2.2 API, Email Digest, Scheduler & Idempotency (`doublet_crm/api/scheduled_reports.py`)
- Endpoints whitelisted (`_require_manager` — chặn `Sales User` & `Guest` `HTTP 403`):
  - `list_scheduled_reports()`
  - `save_scheduled_report(data)` (tạo/sửa)
  - `toggle_scheduled_report(name, enabled)`
  - `delete_scheduled_report(name)`
  - `send_test_now(name)`
- Sinh nội dung:
  - HTML email digest gọn (tóm tắt KPI chính + khoảng ngày `dd/mm/yyyy` + thông báo quyền).
  - File đính kèm CSV (tái sử dụng `report_tools.export_report`, UTF-8 BOM + chống CSV injection) hoặc PDF (`frappe.utils.pdf.get_pdf` hỗ trợ UTF-8 tiếng Việt).
  - Gửi qua `frappe.sendmail` tôn trọng Email Account outgoing B16 (`enable_outgoing=1`). Nếu chưa bật SMTP hoặc gửi lỗi: bắt exception gọn, cập nhật `last_run_status = "Failed"` + `last_error`, không crash `500`.
- Scheduler (`hooks.py` `scheduler_events["hourly"]` → `doublet_crm.api.scheduled_reports.process_due_scheduled_reports`):
  - Khóa dòng `for_update=True`, chạy theo quyền thực tế của `schedule.owner` (nếu owner bị tắt hoặc không còn là Manager/Admin thì đánh dấu `Skipped` và không gửi).
  - `period_key`:
    - `Daily`: `daily:YYYY-MM-DD`
    - `Weekly`: `weekly:YYYY-Www` (ISO week)
    - `Monthly`: `monthly:YYYY-MM`
  - Nếu `last_period_key == period_key` → bỏ qua, đảm bảo không gửi trùng trong cùng kỳ.

### 2.3 Giao diện (`X-10`)
- Panel **Scheduled Reports** (`ScheduledReportsPanel.vue`) tích hợp trong `ReportsPage.vue` (hiển thị danh sách lịch, trạng thái `Last run / Last sent` theo `dd/mm/yyyy HH:mm`, modal tạo/sửa nền trắng đặc `bg-white` + `style="background-color: #ffffff;"` `z-50`, bật/tắt, xóa, **Send Test Now**).
- `Sales User` chỉ thấy thông báo phân quyền rõ ràng, không thấy nút quản trị hay danh sách email người nhận.
- Dịch đầy đủ tiếng Việt trong `doublet_crm/translations/vi.csv`.
