# B18b · Contact Center Internal Notes (`@mention`) & FRT/SLA/CSAT Report

- **Batch:** `B18b` (`X-21`, `X-22`)
- **Baseline:** `origin/main` (`a6885a5`, sau PR #78 B17)
- **Mục tiêu:** Gỡ `BLOCKED_SPEC` cho `X-21` và `X-22`, triển khai trọn vẹn ghi chú nội bộ + `@mention` trong Contact Center Inbox (Zalo OA & Email) và báo cáo FRT / SLA / CSAT.

---

## 1. `X-21` · Ghi chú nội bộ & `@mention` trong Chat Contact Center

### 1.1 Lưu trữ & An toàn tuyệt đối (Anti-Leak & FRT Isolation)
- **Zalo OA (`DoubleT Message`):**
  - Bổ sung 2 field additive trên `DoubleT Message`:
    - `is_internal_note` (`Check`, default `0`, `read_only=1`)
    - `mentioned_users` (`Small Text`, `read_only=1`, lưu JSON list user ID hợp lệ được nhắc)
  - Ghi chú nội bộ dùng `direction="outbound"`, `is_internal_note=1`, `is_simulated=0` — **không bao giờ** gọi Zalo OA adapter hay gửi ra khách hàng.
  - `_response_metrics` (và mọi tính toán FRT / `reply_status` / `Needs reply`) **bỏ qua** bản ghi có `is_internal_note=1` (tương tự `is_auto_reply=1`).
- **Email (`Communication`):**
  - Lưu ghi chú nội bộ dưới dạng `Communication` với `communication_type="Comment"`, `comment_type="Comment"`, `communication_medium="Email"`, `custom_doublet_email_thread=thread`, `custom_doublet_inbox_state=root.get(STATE)`, `reference_doctype/reference_name/email_account` theo root của thread, `sent_or_received=""` (không qua `QueueBuilder`/SMTP, không gửi email ra ngoài).
  - `email_thread_sla_metrics` và `_thread_filters` chỉ xét `sent_or_received in ["Received", "Sent"]` (và bỏ qua `communication_type == "Comment"`), nên ghi chú nội bộ **không** ảnh hưởng FRT / `Needs reply` / SLA.

### 1.2 API & `@mention` Notification (`doublet_crm.api.contact_center`)
- `list_mentionable_users()`:
  - Chỉ `System User` đang `enabled=1`, có role `Sales User`, `Sales Manager` hoặc `Administrator` (loại trừ `Guest` và tài khoản integration như `WooCommerce Integration`, `Call Log API`).
  - Trả về `[{ name, full_name }]`. Guest bị chặn `HTTP 403`.
- `save_internal_note(channel, target_id, content, request_id=None)`:
  - `channel` thuộc `{"zalo", "email"}`.
  - `Guest` chặn `HTTP 403`. `Sales User` / `Sales Manager` / `Administrator` chỉ thao tác trên hội thoại/thread trong phạm vi quyền đọc/truy cập hợp lệ.
  - Trích xuất `@mention` từ `content` theo định dạng `@<user_id>` (khớp chính xác danh sách user hợp lệ từ `list_mentionable_users()`, hỗ trợ email và `Administrator`), loại bỏ chính tác giả (`frappe.session.user`) và khử trùng lặp.
  - Idempotent theo `request_id`: replay cùng `request_id` + cùng tác giả + cùng nội dung trả về note đã lưu, không tạo thông báo trùng.
  - Tạo `Notification Log` (`type="Mention"`, `from_user=actor`, `for_user=recipient`, `document_type="DoubleT Conversation"` hoặc `"Communication"`, `document_name=conversation_or_thread_id`, `link` điều hướng thẳng về `/doublet-crm/contact-center/inbox?...`) với cơ chế chống spam trùng.
  - Bấm thông báo trong `NotificationsPanel.vue` điều hướng thẳng về đúng hội thoại Zalo OA hoặc Email thread (tái sử dụng `doublet_crm.api.notifications._resolve_navigation`).

### 1.3 Giao diện `ZaloInbox.vue` / `ZaloConversationThread.vue` & `EmailInbox.vue`
- Chuyển đổi chế độ soạn thảo rõ ràng giữa **Reply to customer** (*Trả lời khách*) và **Internal note** (*Ghi chú nội bộ*); khi ở chế độ Internal note, khung soạn thảo có nền vàng nhạt (`bg-amber-50`) + badge `Internal note`.
- Autocomplete `@mention` khi gõ `@` (hỗ trợ bàn phím ↑/↓/Enter/Tab/Esc, an toàn IME `!isComposing`).
- Bộ lọc nhanh trong luồng chat: `All` / `Customer messages` / `Internal notes`.

---

## 2. `X-22` · Báo cáo FRT / SLA / CSAT Contact Center

### 2.1 Backend API (`doublet_crm.reports` & `doublet_crm.report_tools`)
- Endpoint `doublet_crm.reports.get_contact_center_frt_csat(start_date=None, end_date=None, from_date=None, to_date=None, channel=None, owner=None)`:
  - Hỗ trợ cả `from_date`/`to_date` và `start_date`/`end_date` (validate qua `_validated_range`).
  - `channel`: `""` / `"All"` (tất cả), `"Zalo OA"`, `"Email"`.
  - `owner`: lọc theo nhân viên phụ trách (Admin/Sales Manager xem toàn đội hoặc lọc theo nhân viên; `Sales User` bị giới hạn chỉ xem số liệu hội thoại của chính mình; `Guest` chặn `HTTP 403`).
- **Chỉ số chuẩn:**
  - `total_conversations`: tổng số hội thoại Zalo OA + Email thread trong khoảng ngày & phạm vi quyền.
  - `avg_frt_minutes`, `median_frt_minutes`: tính từ `first_response_seconds / 60.0` (loại trừ `is_auto_reply` và `is_internal_note`; `None` nếu chưa có phản hồi).
  - `sla_compliance_rate`: `%` hội thoại không bị `breached` trên tổng hội thoại có đánh giá SLA (`on_track + warning + breached`), `None` nếu mẫu = 0.
  - `sla_counts`: `{ on_track, warning, breached }`.
  - `avg_csat`: điểm CSAT trung bình (`1–5★`), `None` nếu chưa có đánh giá.
  - `csat_distribution`: phân bố `{ "1": n1, "2": n2, "3": n3, "4": n4, "5": n5 }`.
  - `csat_response_rate`: `%` (`csat_count / total_conversations * 100`), `None` nếu `total_conversations == 0`.
  - `agent_breakdown`: bảng hiệu suất theo nhân viên (`owner`, `label`, `conversation_count`, `avg_frt_minutes`, `sla_compliance_rate`, `avg_csat`, `csat_count`).
- **Export CSV (`report_tools.py`):**
  - Đăng ký `"contact-center-frt-csat"` trong `report_tools.REPORTS`, dùng chung `export_report` (UTF-8 BOM `\ufeff` + `_safe_cell` chống CSV injection `=`, `+`, `-`, `@`).

### 2.2 Giao diện (`frontend/src/components/Reports/ContactCenterFrtCsatReport.vue`)
- Tích hợp vào `ReportsPage.vue`, `utils/reports.js`, `router.js` tại `/doublet-crm/reports/contact-center-frt-csat`.
- Bộ lọc: Khoảng ngày, Kênh (`All / Zalo OA / Email`), Nhân viên phụ trách (ẩn/khóa đúng RBAC), nút Export CSV + Saved Filters (`ReportsFilters.vue`).
- Hiển thị KPI cards (Tổng hội thoại, FRT TB & Trung vị, Tỷ lệ đạt SLA, CSAT TB & Tỷ lệ phản hồi), phân bố SLA (`On track / Warning / Breached`), phân bố sao CSAT (1–5★), và bảng breakdown theo nhân viên.
