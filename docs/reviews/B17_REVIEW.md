# B17 · Contact Center Queue, SLA, Business Hours & CSAT (+ B19 Gate Check) · 17/12/2026

- **Batch / Checklist IDs:** `B17` (`EXT-21`, `CC-07`, `CC-05`, `CC-04`, `CC-08`) + Read-only Gate Check `B19` (`R2-01`, `EXT-19`)
- **Owner:** Thư | **Branch:** `feat/b17-cc-queue-sla-csat` | **Baseline:** `origin/main` (`f231117d8e51782bd1e4d904548ee42aadb2978a`)
- **Site kiểm thử:** `doublet.localhost` (`crm-frappe-1`)
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **56/56 PASS**, Frontend **26/26 PASS**, `bench migrate` **PASS**, `yarn build` + `clear-cache` **PASS**; Manual Browser QA `NOT RUN`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`): truy vấn `_response_metrics`, `conversation`, `zalo`, `email_inbox`, `contact_center`, `sla`, `csat`, `assign`, `settings` → định vị `doublet_crm/zalo_inbox.py`, `doublet_crm/zalo_oa.py`, `doublet_crm/permissions.py`, `doublet_conversation.py`, `test_zalo_inbox.py`, `reports.py`, `test_activity_reports.py`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`): truy vấn `ContactCenter`, `Zalo`, `EmailInbox`, `Conversation`, `Settings` → định vị `ZaloInbox.vue`, `ZaloConversationThread.vue`, `ZaloCustomerDetails.vue`, `AppSidebar.vue`, `router.js`.
  - `FALLBACK` có giới hạn cho các file B16/B16-Ext mới hơn snapshot (`email_inbox.py`, `email_inbound.py`, `ContactCenterInbox.vue`, `EmailInbox.vue`), đã đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 1. Bảng Checklist ID & Evidence

| Checklist ID | Hạng mục | Trạng thái | Evidence lệnh & Kết quả |
|---|---|---|---|
| `EXT-21` | Cấu hình ngưỡng SLA / First Response Time (FRT) & tính `on_track` / `warning` / `breached` | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `DoubleT Contact Center Settings` (`sla_enabled`, `frt_warning_minutes`, `frt_breach_minutes`) + `evaluate_sla` kế thừa `zalo_inbox._response_metrics` & `email_thread_sla_metrics`. `test_contact_center_b17::test_ext21_and_cc07_*` & `test_email_inbox_sla_metrics_and_sla_filter`: **PASS**. |
| `CC-07` | Badge cảnh báo quá hạn SLA, lọc nhanh Inbox & thông báo chống spam | **PASS** (Auto) / **NOT RUN** (Manual Browser) | Bộ lọc `sla_status` (`at_risk`, `breached`, `warning`, `on_track`) + `sla_summary` trên `zalo_inbox.list_conversations` & `email_inbox.list_threads`; cron `* * * * *` `dispatch_due_sla_alerts` khóa `for_update=True` + mốc `sla_alert_stage` (`{waiting_since}\|{stage}`) chống gửi lặp `Notification Log`. `test_contact_center_b17`: **PASS**. |
| `CC-05` | Cấu hình giờ làm việc (`Asia/Ho_Chi_Minh`) & tự động phản hồi ngoài giờ | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `evaluate_business_hours` tính khóa cửa sổ ngoài giờ liên tục (`until:{next_open_iso}`), gửi tối đa 1 phản hồi tự động cho cùng hội thoại trong cùng khung ngoài giờ trên cả Zalo OA (`is_auto_reply=1`, `is_simulated=1`) và Email (`Auto-Submitted: auto-replied`, tôn trọng `enable_outgoing`), bỏ qua bounce/auto-reply/outbound và giữ hội thoại ở `Needs reply`. `test_cc05_*`: **PASS**. |
| `CC-04` | Tự động phân công hội thoại theo hàng đợi (Round-Robin) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | Chỉ nhận `System User` đang `enabled=1` thuộc `Sales User`/`Sales Manager`, loại trừ `Administrator`, `Guest` và tài khoản integration (`WooCommerce Integration`, `Call Log API`); khóa hàng PK `FOR UPDATE` để xoay con trỏ `last_assigned_user` an toàn đồng thời, không ghi đè `assigned_to` hợp lệ sẵn có. `test_cc04_*` & `test_demo_accounts_rbac_*`: **PASS**. |
| `CC-08` | Ghi nhận & hiển thị đánh giá hài lòng khách hàng (CSAT 1–5 sao) sau khi đóng hội thoại | **PASS** (Auto) / **NOT RUN** (Manual Browser) | DocType `DoubleT Conversation CSAT` (`session_key` `unique=1` gắn phiên `resolved_at`, snapshot `assigned_agent` & `first_response_seconds` sẵn sàng cho `X-22`), chống ghi trùng cùng phiên, cho phép ghi phiên mới khi hội thoại Reopen → Resolve lần 2; hiển thị & form trên `ConversationCsatSection.vue`. `test_cc08_*`: **PASS**. |
| `R2-01` (B19) | Tiếp nhận và lưu tin nhắn Zalo OA LIVE | **BLOCKED** | Kiểm tra chỉ đọc `sites/doublet.localhost/site_config.json`, `sites/common_site_config.json`, biến môi trường container `crm-frappe-1` và DocTypes DB: chưa có `App ID / App Secret / OA Token` LIVE thật. Giữ nguyên evidence MOCK, không mở nhánh B19. |
| `EXT-19` (B19) | Conversation/Message dùng chung và Zalo OA LIVE adapter | **BLOCKED** | Thiếu bộ credential Zalo OA LIVE trên `doublet.localhost`; phần MOCK Conversation/Message dùng chung vẫn hoạt động ổn định (**15/15 PASS** `test_zalo_inbox`). |

---

## 2. Schema & Migration Impact

- **DocType mới (`DoubleT CRM` module):**
  1. `DoubleT Contact Center Settings` (`issingle=1`): cấu hình SLA/FRT, giờ làm việc + auto-reply ngoài giờ, hàng đợi Round-Robin và con trỏ `last_assigned_user`. DocPerm: `System Manager` & `Sales Manager` đọc/ghi; `Sales User` chỉ đọc.
  2. `DoubleT Contact Center Queue Member` (`istable=1`): danh sách nhân viên hàng đợi (`user`, `is_active`).
  3. `DoubleT Conversation CSAT` (`autoname="hash"`): lưu điểm CSAT `1..5`, `comment`, `rated_at`, `resolved_at`, `assigned_agent`, `first_response_seconds`, `lead`, `contact`, `channel`, `oa_id`, `session_key` (`unique=1`). Permission query & `has_permission` giới hạn `Sales User` trong phạm vi hội thoại/nhân viên được giao.
- **Trường additive (không phá vỡ contract cũ):**
  - `DoubleT Message.is_auto_reply` (`Check`, default `0`, `read_only=1`).
  - `DoubleT Conversation.sla_alert_stage` & `DoubleT Conversation.last_auto_reply_window` (`Data`, `hidden=1`, `read_only=1`, cập nhật qua `update_modified=False` để không làm stale optimistic `version`).
- **Migration command:**
  `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost migrate` → **PASS** (0 lỗi, không dùng `ALTER TABLE` thủ công).
- **Compatibility & Ranh giới phạm vi:**
  - 0 thay đổi vào `apps/frappe/`, không dùng `crm.api.*`.
  - 0 thay đổi vào các module CRM/Sales lõi của Tuyền (`Leads`, `Contacts`, `Companies`, `Deals`, `Products`, `Quotations`, `Orders`, `WooCommerce`, `n8n`) hay các file shell dùng chung (`AppSidebar.vue`, `router.js`).
  - Không tự triển khai 7 mã `BLOCKED_SPEC` (`X-03, X-08, X-10, X-16, X-17, X-21, X-22`).

---

## 3. Tổng hợp Lệnh Kiểm Thử Tự Động & Build

| Nhóm kiểm thử | Lệnh thực thi | Kết quả |
|---|---|---|
| Migrate Schema | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost migrate` | **PASS** |
| Backend Focused B17 | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_contact_center_b17` | **PASS 6/6** |
| Backend Regression (Zalo, Realtime, Email, Templates, Reports, Boot) | `run-tests` cho `test_zalo_inbox` (**15/15**), `test_zalo_realtime` (**3/3**), `test_email_inbox` (**16/16**), `test_message_templates` (**4/4**), `test_activity_reports` (**9/9**), `test_ui_boot` (**3/3**) | **PASS 50/50** (Tổng Backend **56/56 PASS**) |
| Frontend Focused + i18n + Regression | `node --test frontend/tests/contactCenterB17.test.mjs frontend/tests/translation.test.mjs frontend/tests/zaloThread.test.mjs frontend/tests/zaloIdentity.test.mjs frontend/tests/zaloRealtime.test.mjs frontend/tests/messageTemplates.test.mjs` | **PASS 26/26** |
| Frontend Build & Clear Cache | `docker exec -w /home/frappe/frappe-bench/apps/doublet_crm/frontend crm-frappe-1 yarn build && docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost clear-cache` | **PASS** (0 lỗi) |
| UI Compliance (`UI_DESIGN_STANDARD.md` v1.0) | Áp dụng `NAV-01/06`, `BTN-01..03`, `DLG-01/02`, `FORM-01..03`, `ERR-01`, `DATA-01/05`, `RES-01..03`, `A11Y-01/02` | Static/Unit/Build **PASS**; Browser visual **NOT RUN** |

---

## 4. Hướng dẫn Kiểm thử Tay (Desktop Chrome 100% & Mobile 360px)

1. **Cấu hình Queue, SLA & Giờ làm việc (`EXT-21`, `CC-05`, `CC-04`):**
   - Đăng nhập `calls-demo-manager@example.com` (hoặc `Administrator`) tại `http://doublet.localhost:8000/doublet-crm/contact-center/inbox`.
   - Bấm nút **Queue & SLA** trên thanh điều hướng Inbox → kiểm tra 3 tab:
     - **SLA & Alerts**: đặt Warning = `10` phút, Breach = `20` phút, bật thông báo SLA.
     - **Business Hours**: kiểm tra múi giờ `Asia/Ho_Chi_Minh`, chọn ngày làm việc `T2..T6`, khung giờ `08:30`–`17:30`, bật Auto-reply ngoài giờ.
     - **Auto-Assignment**: bật Round-Robin, thêm `calls-demo-sales1@example.com` và `calls-demo-sales2@example.com` → bấm **Save Settings**.
   - Đăng nhập `calls-demo-sales1@example.com` mở lại **Queue & SLA**: xác nhận hiển thị badge **View only**, toàn bộ input bị khóa và không có nút Save.
2. **Kiểm tra Badge/Bộ lọc SLA & Cảnh báo (`EXT-21`, `CC-07`):**
   - Tại Inbox (`Zalo OA` và `Email`), chọn dropdown lọc **SLA status** (`At risk`, `SLA Breached`, `SLA Warning`, `On track`) hoặc bấm trực tiếp chip đếm nhanh `Breached: N` / `Warning: N`.
   - Xác nhận hội thoại đang `Needs reply` hiển thị đúng badge màu ngữ nghĩa + thời gian còn lại/quá hạn; bấm **Check SLA Alerts Now** (với tài khoản Manager) xác nhận chỉ gửi thông báo mới một lần cho mỗi mốc vi phạm.
3. **Kiểm tra Tự động phân công & Auto-reply ngoài giờ (`CC-04`, `CC-05`):**
   - Gửi tin nhắn inbound Zalo MOCK ngoài khung giờ làm việc → xác nhận hội thoại mới tự gán luân phiên `sales1` → `sales2`, xuất hiện đúng 1 tin outbound gắn nhãn **Auto-reply**, và trạng thái hội thoại vẫn giữ **Needs reply** để nhân viên xử lý.
4. **Kiểm tra Đánh giá CSAT sau khi đóng (`CC-08`):**
   - Với hội thoại đang được giao, bấm **Accept** → phản hồi → **Resolve**.
   - Xác nhận khung **Record CSAT** xuất hiện dưới thanh thao tác; bấm **Record CSAT**, chọn `5 ★` + nhập nhận xét ngắn → **Save CSAT** → xác nhận hiển thị kết quả `★★★★★ (5/5)` trên chi tiết hội thoại + badge `★ 5/5` ở danh sách bên trái, và nút `Record CSAT` ẩn đi (chống ghi trùng cùng phiên).
5. **Responsive Mobile `360px` (DevTools `360×800`, zoom `100%`):**
   - Thu hẹp viewport về `360px`: kiểm tra thanh kênh (`Zalo OA`, `Email`, `Templates`, `Queue & SLA`), bộ lọc SLA, danh sách hội thoại, hộp thoại `Queue, SLA & Business Hours` và hộp thoại `Record CSAT` cuộn mượt, không tràn ngang và nút `Cancel / Save` luôn bấm được.
