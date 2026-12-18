# QA-01 & QA-04 · Báo Cáo Hồi Quy E2E, Ma Trận 4 Vai Trò & Đo Lường FR/SM (Phần Thư)

- **Đợt bàn giao:** Chốt bàn giao Bước 2 — `QA-01` (Hồi quy E2E & Ma trận phân quyền 4 mức) + `QA-04` (Bảng 32 FR & Đo chỉ số `SM-01`, `SM-02`, `SM-03`, `SM-05`)
- **Owner:** Thư | **Phối hợp tổng hợp cuối:** Tuyền
- **Branch:** `docs/qa1-qa4-thu-handover`
- **BASE_SHA (`origin/main` sau PR #88):** `50d85f66ac14b0d6de2beaa49eb674073d4ec53b`
- **Môi trường kiểm chứng:** Container `crm-frappe-1`, site `doublet.localhost` (`http://doublet.localhost:8000/doublet-crm`, timezone `Asia/Ho_Chi_Minh`)
- **Ngày thực hiện:** 18/12/2026 (giờ hệ thống site `2026-12-19 00:00 +0700`)
- **Graphify:** `NOT REQUIRED` (nhiệm vụ `VERIFY + MEASURE + DOCS-ONLY` không sửa code tính năng; toàn bộ đường dẫn test/API đã xác minh trực tiếp trên `BASE_SHA` và tái sử dụng bản đồ định vị từ `CURRENT_TASK.md` / `R2_06_ZALO_EMAIL_LOG_RETRY.md`). Không rebuild Graphify.
- **Tài khoản kiểm chứng RBAC:**
  1. `Administrator` (System Manager / Admin)
  2. `calls-demo-manager@example.com` (Sales Manager)
  3. `calls-demo-sales1@example.com` (Sales User 1)
  4. `calls-demo-sales2@example.com` (Sales User 2)
  5. `Guest` (HTTP ẩn danh — kiểm tra trực tiếp `http://127.0.0.1:8000/api/method/...` với header `Host: doublet.localhost`)

---

## 1. Tóm Tắt Điều Hành & Tách Bạch Chế Độ Kiểm Chứng

| Hạng mục | Phạm vi kiểm chứng trên `50d85f66` | Kết quả | Phân loại |
|---|---|---|---|
| **Backend Suite (Automated)** | 23 test modules (`test_contact_center_b17`, `test_contact_center_b18b`, `test_zalo_realtime`, `test_message_templates`, `test_notifications`, `test_dashboard`, `test_activity_reports`, `test_smart_insights`, `test_reports_b14`, `test_b15_bulk_export`, `test_b10_audit_log`, `test_history`, `test_ui_boot`, `test_users_assignments`, `test_n8n`, 4 suites Calls/Callback, `test_email_inbox`, `test_quotation_email`, `test_zalo_inbox`, `test_reports`) | **21/23 modules PASS 100%** (với `auto_reply=0` cho Email/Quotation); `test_reports` **54/56** (2 lỗi pre-existing của Tuyền sau PR #86/#87); `test_zalo_inbox` **14/15** khi `auto_reply=0` (1 lỗi cross-module `EXT-01` của Tuyền khi Sales User convert tạo Company mới) | `AUTOMATED / MOCK` |
| **Frontend Suite (Automated)** | Toàn bộ `frontend/tests/*.test.mjs` (`bash scripts/agent/verify.sh frontend-all`, 54 files, 247 tests) | **243/247 PASS** (51/54 files PASS; 4 fail ở 3 file test assertion regex cũ thuộc phạm vi CRM/Reports: `customerLifecycle.test.mjs`, `dealContext.test.mjs`, `pipelineAnalytics.test.mjs`) | `AUTOMATED` |
| **Production Build & HTTP** | `yarn build` (`2,586` modules) + đối chiếu SHA-256 `www/doublet_crm.html` & HTTP `/doublet-crm` | **PASS** (`2m 29s`, 0 lỗi; SHA-256 `4167909d...0ad6ae`; `HTTP 301 → 200`) | `AUTOMATED / LIVE LOCAL` |
| **Ma trận RBAC 4 mức + Guest 403** | 30 endpoints HTTP Guest `403` + 35 lượt gọi API cho Admin / Manager / Sales1 / Sales2 | **Guest HTTP 403: 30/30 PASS** · **RBAC 4 vai trò: PASS 100%** theo scope | `AUTOMATED / RUNTIME` |
| **Đối chiếu `SM-05` (DB vs API)** | So sánh trực tiếp `frappe.get_list` MariaDB với Dashboard + 8 Reports theo 4 tài khoản | **100% khớp** toàn bộ chỉ số & phân quyền (Unknown không bị ép thành 0) | `MEASURED (DB+API)` |
| **Đo `SM-01`, `SM-02`, `SM-03`** | Trích xuất số liệu thật trên DB QA `doublet.localhost` + tách rõ phần Tuyền ghép thêm | **PASS phần Thư** (`Email 5/5`, `Zalo MOCK 7/7`, `Dedupe 28/28`) | `MEASURED + CHỜ TUYỀN GHÉP` |
| **Manual Browser QA** | Chrome Zoom `100%` (Desktop & `360×800`) | **NOT RUN** trong lượt docs-only này (đã có evidence B03/B04/B05b/B16 trước đó) | `MANUAL (NOT RUN)` |
| **Zalo OA LIVE (`R2-01`, `EXT-19`)** | Kết nối webhook/credential OA thật | **BLOCKED** (thiếu App ID / App Secret / OA Token thật) | `BLOCKED` |
| **FusionPBX / SIP (`CC-09`)** | Tổng đài PBX/SIP thật | **Future Scope** (chỉ giữ tài liệu, ngoài scope MVP) | `FUTURE SCOPE` |

---

## 2. Phần A (`QA-01`) — Kết Quả Hồi Quy Automated & Build Trên `BASE_SHA` (`50d85f66`)

### 2.1. Backend Automated Test Suite (`crm-frappe-1`, `doublet.localhost`)

> **Ghi chú cấu hình site QA `doublet.localhost` (`DoubleT Contact Center Settings`):**
> Trên `doublet.localhost`, cấu hình demo B17 đang bật sẵn `enable_auto_reply = 1`, `enable_auto_assignment = 1`, `enable_sla_notifications = 1`, `sla_enabled = 1`, `working_days = "Sat,Sun"`, `work_start_time = "08:30"`, `work_end_time = "17:30"`.
> Khi chạy vào thời điểm test ngoài giờ (`~00:00` thứ Bảy theo `Asia/Ho_Chi_Minh`), 3 test suite cũ giả định chưa bật auto-reply (`test_email_inbox`, `test_quotation_email`, `test_zalo_inbox`) nhận thêm tin nhắn/phân công tự động từ cấu hình site. Để kiểm chứng công bằng cả 2 trạng thái, suite được chạy **dưới cấu hình QA hiện hành (`=1`)** và **dưới cấu hình mặc định (`=0`)**, sau đó **đã khôi phục nguyên trạng `enable_auto_reply = 1` & `enable_auto_assignment = 1`** (đã xác nhận lại bằng `frappe.db.get_singles_dict`).

| # | Module Backend | Số test | Kết quả (`QA =1`) | Kết quả (`Clean =0`) | Chế độ | Ghi chú |
|---|---|---:|---|---|---|
| 1 | `doublet_crm.test_contact_center_b17` | 6 | **PASS 6/6** (`4.885s`) | — | `MOCK` | SLA/FRT, Business Hours, Auto-reply, Round-Robin, CSAT |
| 2 | `doublet_crm.test_contact_center_b18b` | 4 | **PASS 4/4** (`2.666s`) | — | `MOCK` | Internal Notes `@mention`, anti-leak, FRT/SLA/CSAT report |
| 3 | `...doublet_message.test_zalo_realtime` | 3 | **PASS 3/3** (`0.001s`) | — | `MOCK` | WebSocket `doublet_zalo_changed` after-commit & no-PII |
| 4 | `doublet_crm.test_message_templates` | 4 | **PASS 4/4** (`4.259s`) | — | `CODE/DB` | `EXT-22` Email Template & `CC-06` Quick Reply |
| 5 | `doublet_crm.test_notifications` | 2 | **PASS 2/2** (`1.505s`) | — | `CODE/DB` | `Notification Log` & badge chưa đọc |
| 6 | `doublet_crm.test_dashboard` | 8 | **PASS 8/8** (`1.718s`) | — | `CODE/DB` | Dashboard KPIs, Needs Attention, Upcoming Activities |
| 7 | `doublet_crm.test_activity_reports` | 9 | **PASS 9/9** (`0.019s`) | — | `CODE/DB` | Activity & Contact Center report + channel parity |
| 8 | `doublet_crm.test_smart_insights` | 31 | **PASS 31/31** (`0.124s`) | — | `CODE/DB` | Smart Insights, Deal Health Score, Follow-up Task, CSV |
| 9 | `doublet_crm.test_reports_b14` | 3 | **PASS 3/3** (`4.928s`) | — | `MOCK` | MoM/QoQ (`X-08`), Scheduled Reports (`X-10`), log redaction (`R2-06`) |
| 10 | `doublet_crm.test_b15_bulk_export` | 5 | **PASS 5/5** (`7.245s`) | — | `CODE/DB` | Bulk Actions (`X-16`) & 360° Profile Export `.xlsx`/`.pdf` (`X-17`) |
| 11 | `doublet_crm.test_b10_audit_log` | 6 | **PASS 6/6** (`4.037s`) | — | `CODE/DB` | Field Audit Log `Version` trên 6 DocType & Export `.xlsx` (`X-03`) |
| 12 | `doublet_crm.test_history` | 12 | **PASS 12/12** (`4.640s`) | — | `DB` | Customer 360° MariaDB integration, Deal isolation (`B03`) |
| 13 | `doublet_crm.test_ui_boot` | 3 | **PASS 3/3** (`0.001s`) | — | `CODE` | SPA boot & asset manifest |
| 14 | `doublet_crm.test_users_assignments` | 4 | **PASS 4/4** (`0.453s`) | — | `DB` | Active CRM user & integration exclusion |
| 15 | `doublet_crm.test_n8n` | 15 | **PASS 15/15** (`4.040s`) | — | `MOCK` | Signed HMAC, scoring policy, log, retry, Telegram (`B21`) |
| 16 | `...doublet_call_log.test_contact_center_calls` | 22 | **PASS 22/22** (`4.972s`) | — | `MOCK/DB` | Calls queue, assign/transfer/resolve, callback uniqueness |
| 17 | `...doublet_call_log.test_doublet_call_log` | 9 | **PASS 9/9** (`2.993s`) | — | `MOCK/DB` | Call Log phone matching & provenance |
| 18 | `...doublet_task.test_callback_task_permissions` | 4 | **PASS 4/4** (`3.519s`) | — | `DB` | Callback Task permission & relink (`CC-10`) |
| 19 | `...doublet_call_ai_summary.test_doublet_call_ai_summary` | 17 | **PASS 17/17** (`2.936s`) | — | `DEMO/MOCK` | AI Call Summary DEMO/LIVE separation & unique Note (`CALL-02`) |
| 20 | `...doublet_lead.test_email_inbox` | 16 | 13/16 (3 fail do `auto_reply=1`) | **PASS 16/16** (`4.933s`) | `MOCK/DB` | Lệch +1 outbound auto-reply khi bật cờ B17 |
| 21 | `...doublet_quotation.test_quotation_email` | 10 | 9/10 (1 fail do `auto_reply=1`) | **PASS 10/10** (`3.019s`) | `MOCK/DB` | Lệch `vqrcqr9bqd` (tin auto-reply) khi bật cờ B17 |
| 22 | `...doublet_message.test_zalo_inbox` | 15 | 2/15 (9 fail, 4 error do B17) | **14/15 (1 error `EXT-01`)** | `MOCK/DB` | **Finding #3 cho Tuyền:** lỗi `PermissionError` trong `DoubleTContact.validate()` |
| 23 | `doublet_crm.test_reports` | 56 | **54/56 (1 fail, 1 error)** | — | `UNIT/MOCK` | **Finding #1 & #2 cho Tuyền:** pre-existing sau PR #86/#87 |

### 2.2. Frontend Automated Test Suite (`frontend/tests/*.test.mjs`)

- **Lệnh thực thi:** `bash scripts/agent/verify.sh frontend-all`
- **Tổng hợp:** **243/247 PASS** trên **54 file test** (**51/54 file PASS 100%**).
- **Toàn bộ các file thuộc phạm vi Thư đều PASS 100%**, bao gồm:
  - `translation.test.mjs`, `contactCenterB17.test.mjs`, `internalNotesB18b.test.mjs`, `reportsB14.test.mjs`, `reportsHub.test.mjs`, `b15BulkExport.test.mjs`, `b10AuditLog.test.mjs`, `salesPerformanceReport.test.mjs`, `customerJourneyReport.test.mjs`, `quotationOrderReport.test.mjs`, `activityContactCenterReport.test.mjs`, `smartInsights.test.mjs`, `messageTemplates.test.mjs`, `notifications.test.mjs`, `zaloIdentity.test.mjs`, `zaloRealtime.test.mjs`, `zaloRealtimeRetry.test.mjs`, `zaloThread.test.mjs`, `activityPermissions.test.mjs`, `b21TelegramWorkflow.test.mjs`, `integrationsHub.test.mjs`, `currency.test.mjs`.
- **4 test case FAIL (pre-existing stale assertions ngoài lượt PR #88, ghi nhận cho Tuyền ở Mục 5):**
  1. `frontend/tests/pipelineAnalytics.test.mjs:45` (`Pipeline Analytics replaces only its Reports placeholder`)
  2. `frontend/tests/customerLifecycle.test.mjs:92` (`Contact defaults to Activity unless a Zalo context or deep link is present`)
  3. `frontend/tests/customerLifecycle.test.mjs:101` (`record Zalo tab reuses Inbox actions and Accept bypasses the dialog`)
  4. `frontend/tests/dealContext.test.mjs:105` (`Contact and Company details expose permission-gated Create Deal modals and preserve /new routes`)
- *(Lưu ý phụ: `frontend/tests/dealsResource.test.mjs` PASS 1/1 khi chạy lẻ lẫn chạy gộp, nhưng in `console.error` trong `fetchStages` vì mock chỉ nhận `/api/method/frappe.client.get_list` trong khi PR #86 đã chuyển sang gọi `/api/method/doublet_crm.api.pipelines.list_pipelines`.)*

### 2.3. Production Build & Trạng Thái Site `doublet.localhost`

- **Build command:** `docker exec -w /home/frappe/frappe-bench/apps/doublet_crm/frontend crm-frappe-1 yarn build`
  - **Kết quả:** **PASS** — `✓ 2586 modules transformed.`, `✓ built in 2m 29s` (`Done in 152.78s`).
  - `doublet_crm/www/doublet_crm.html` và `doublet_crm/public/frontend/index.html` khớp nhau 100% (SHA-256: `4167909d765aaee5f17f05ec84110fd934f20cdf622f4f8cb5cf634f0e0ad6ae`).
- **HTTP Response:**
  - `GET http://127.0.0.1:8000/doublet-crm` (`Host: doublet.localhost`) → `HTTP 301` → follow redirect `HTTP 200` (`/login?redirect-to=/doublet-crm`).

---

## 3. Phần A (`QA-01`) — Ma Trận Phân Quyền 4 Mức + Guest HTTP 403 (`doublet.localhost`)

> **Phương pháp kiểm chứng:**
> - **Guest HTTP 403:** Gửi request HTTP thật (`urllib.request`) tới `http://127.0.0.1:8000/api/method/...` (`Host: doublet.localhost`) không session → **30/30 endpoints trả HTTP 403**.
> - **3 vai trò + chéo 2 Sales User:** Thực thi qua Python API với `frappe.set_user(...)` trên DB thật `doublet.localhost` và `frappe.db.rollback()` sau mỗi lượt để giữ nguyên dữ liệu demo.
> - **Bản ghi đối chứng:** Zalo Sales1 `13de43d3...` (`demo-minh-anh`), Zalo Sales2 `2faa447d...` (`b17-khach2-4ac1`), Zalo Resolved+CSAT `eb2c2f9e...`, Email thread Admin `jp5ie7pqu5`, Lead Admin `3201pec9hk`, Lead Sales1 `ka792ntpsb`, Contact Admin `b26v7ereap`.

| Endpoint / Luồng | `Administrator` | `Sales Manager` (`calls-demo-manager`) | `Sales User 1` (`calls-demo-sales1`) | `Sales User 2` (`calls-demo-sales2`) | `Guest` (HTTP 403) | Kết luận |
|---|---|---|---|---|---|---|
| **Zalo Inbox: `zalo_inbox.list_conversations`** | PASS (`25` hội thoại) | PASS (`25` hội thoại) | PASS (`3` hội thoại được giao) | PASS (`1` hội thoại được giao) | **HTTP 403** | **PASS** |
| **Zalo Inbox: `zalo_inbox.get_conversation_info` (của Sales1 vs Sales2)** | PASS cả 2 | PASS cả 2 | Own `PASS` / Sales2 `403` | Sales1 `403` / Own `PASS` | *(bị chặn ở Inbox)* | **PASS** |
| **Zalo Workflow: `zalo_workflow.list_assignees`** | PASS (`10` users) | PASS (`10` users) | `403 PermissionError` | `403 PermissionError` | **HTTP 403** | **PASS** |
| **Zalo Workflow: `update_conversation(Assign)`** | PASS (`assigned_to` cập nhật) | PASS (`assigned_to` cập nhật) | `403 PermissionError` | `403 PermissionError` | *(POST bị chặn)* | **PASS** |
| **Email Inbox: `email_inbox.list_threads`** | PASS (`4` threads) | PASS (`4` threads) | PASS (`0` threads ngoài scope) | PASS (`0` threads ngoài scope) | **HTTP 403** | **PASS** |
| **Email Inbox: `email_inbox.get_thread` (`jp5ie7pqu5`)** | PASS (`2` messages) | PASS (`2` messages) | `403 PermissionError` | `403 PermissionError` | *(bị chặn ở Inbox)* | **PASS** |
| **Email Inbox: `email_inbox.mailbox_settings`** | PASS (`1` mailbox) | PASS (`1` mailbox) | PASS (`0` mailbox được gán) | PASS (`0` mailbox được gán) | **HTTP 403** | **PASS** |
| **Email Inbox: `email_inbox.link_record` (`jp5ie7pqu5`)** | PASS (đã link → `ValidationError`) | PASS (đã link → `ValidationError`) | `403 PermissionError` | `403 PermissionError` | *(POST bị chặn)* | **PASS** |
| **B17 Settings: `contact_center.get_settings`** | PASS (`can_manage=True`) | PASS (`can_manage=True`) | PASS (`can_manage=False`, chỉ đọc) | PASS (`can_manage=False`, chỉ đọc) | **HTTP 403** | **PASS** |
| **B17 Settings: `contact_center.save_settings` & `check_sla_alerts`** | PASS | PASS | `403 PermissionError` | `403 PermissionError` | **HTTP 403** | **PASS** |
| **B17 CSAT: `contact_center.get_csat` (`eb2c2f9e` thuộc Sales1)** | PASS (`rating=5`) | PASS (`rating=5`) | PASS (`rating=5`) | `403 PermissionError` | **HTTP 403** | **PASS** |
| **B18b `@mention`: `contact_center.list_mentionable_users`** | PASS (`7` users) | PASS (`7` users) | PASS (`7` users) | PASS (`7` users) | **HTTP 403** | **PASS** |
| **B18b Note: `save_internal_note` (Sales1 vs Sales2)** | PASS cả 2 | PASS cả 2 | Own `PASS` / Sales2 `403` | Sales1 `403` / Own `PASS` | **HTTP 403** | **PASS** |
| **Calls: `contact_center_calls.get_calls`** | PASS (`12` rows) | PASS (`12` rows) | PASS (`1` row được giao) | PASS (`0` rows) | **HTTP 403** | **PASS** |
| **Calls: `contact_center_calls.assign_call`** | PASS | PASS | `403 PermissionError` | `403 PermissionError` | *(POST bị chặn)* | **PASS** |
| **Dashboard: `dashboard.get_overview`** | PASS (`leads=10, open=2, won=1`) | PASS (`leads=10, open=2, won=1`) | PASS (`leads=2, open=0, won=0`) | PASS (`leads=1, open=0, won=0`) | **HTTP 403** | **PASS** |
| **8 Reports (`SalesPerf`, `PeriodComp MoM`, `Pipeline`, `Journey`, `QO`, `ActivityCC`, `FRT/CSAT`, `SmartInsights`)** | PASS (toàn bộ scope) | PASS (Email `0` do thiếu `Inbox User`) | PASS (đúng tập own-scope) | PASS (đúng tập own-scope) | **HTTP 403 (8/8)** | **PASS** |
| **Export CSV: `report_tools.export_report("sales-performance")`** | PASS (`2` dòng CSV) | PASS (`2` dòng CSV) | PASS (`2` dòng CSV scoped) | PASS (`2` dòng CSV scoped) | **HTTP 403** | **PASS** |
| **B14 Scheduled Reports: `list_scheduled_reports` & `save_scheduled_report`** | PASS (`3` lịch) | PASS (`3` lịch) | `403 PermissionError` | `403 PermissionError` | **HTTP 403 (2/2)** | **PASS** |
| **B15 Bulk Actions: `get_bulk_action_options("DoubleT Lead")`** | PASS (`assign=True, del=True`) | PASS (`assign=True, del=True`) | PASS (`assign=False, del=False`) | PASS (`assign=False, del=False`) | **HTTP 403** | **PASS** |
| **B15 Bulk Actions: `execute_bulk_action(assign_owner)`** | PASS (`succeeded=1` trên `ka792ntpsb`) | PASS (`succeeded=1`) | `403 PermissionError` | `403 PermissionError` | **HTTP 403** | **PASS** |
| **B15 Bulk Actions: `execute_bulk_action(bulk_delete)`** | PASS (`succeeded=0` trên test rollback) | PASS | `403 PermissionError` | `403 PermissionError` | **HTTP 403** | **PASS** |
| **B15 Export 360°: `export_profile_xlsx` & `export_profile_pdf` (`b26v7ereap`)** | PASS (`.xlsx` & `.pdf`) | PASS (`.xlsx` & `.pdf`) | `403 PermissionError` (ngoài scope) | `403 PermissionError` (ngoài scope) | **HTTP 403 (2/2)** | **PASS** |
| **B10 Audit Log: `get_record_audit_log` & `export_record_audit_log_xlsx`** | PASS cả 2 Lead | PASS cả 2 Lead | Admin Lead `403` / Own Lead `PASS` | Admin & Sales1 Lead `403` | **HTTP 403 (2/2)** | **PASS** |

---

## 4. Phần B (`QA-04`) — Bảng 32 Functional Requirements (FR) & Đo Chỉ Số Thành Công (SM)

### 4.1. Bảng Đối Chiếu 32 FR (Cập nhật trên `BASE_SHA` `50d85f66`)

> **Quy ước trạng thái:** `PASS (Auto)` = đã kiểm chứng tự động + runtime API/DB trên `BASE_SHA`; `PASS (Code + Review)` = có review record/acceptance trên nhánh gốc nhưng chưa có full runtime E2E/Manual Browser trên `50d85f66` hoặc thuộc phạm vi Tuyền tổng hợp cuối; `BLOCKED` = bị chặn bởi thiếu credential/tài khoản LIVE ngoài môi trường QA.

| Mã FR | Mô tả nghiệp vụ (theo BA) | Phạm vi | Chế độ | Trạng thái | Bằng chứng (`BASE_SHA`, Test, Review Doc) |
|---|---|---|---|---|---|
| **FR-01** | Tạo/cập nhật/tìm kiếm Lead, Contact, Company (Cá nhân & Doanh nghiệp) | Tuyền | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** | [B01_REVIEW.md](B01_REVIEW.md), [B02B_REVIEW.md](B02B_REVIEW.md), [CUM1C_REVIEW.md](CUM1C_REVIEW.md) |
| **FR-02** | Giao diện hồ sơ 360° Contact/Company & danh sách quan hệ (`N-N`, `Deal Contacts`) | Tuyền | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** | `test_history` **12/12 PASS**, [B03_REVIEW.md](B03_REVIEW.md), [B07_REVIEW.md](B07_REVIEW.md), [CUM1C_REVIEW.md](CUM1C_REVIEW.md) |
| **FR-03** | Lịch sử tương tác đa kênh (Chat Zalo OA, Email, Calls, Task/Note/Appt) trên hồ sơ | **Chung** | `MOCK/DB` | **PASS (Auto)** *(Manual pending)* | `test_history` **12/12**, `test_contact_center_calls` **22/22**, [B03_REVIEW.md](B03_REVIEW.md), [B16_REVIEW.md](B16_REVIEW.md), [B05B_REVIEW.md](B05B_REVIEW.md) |
| **FR-04** | Chuyển đổi Lead → Contact / Company / Deal giữ liên kết & quyền | Tuyền | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** *(có 1 finding)* | [B01_REVIEW.md](B01_REVIEW.md); phát hiện lỗi cross-module `EXT-01` khi Sales User convert tạo Company mới trong `test_zalo_inbox` |
| **FR-05** | Quản lý Deal/Pipeline, Quotation (snapshot/PDF/Email) & Order | Tuyền *(Thư phần Email)* | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** *(Email Quote PASS)* | `test_quotation_email` **10/10** (`auto_reply=0`), [B02_REVIEW.md](B02_REVIEW.md), [EXT18_REVIEW.md](EXT18_REVIEW.md) |
| **FR-06** | Quản lý Activity (Task/Triage, Missed Call Callback, Note, Appointment, Reminder) | **Chung** | `MOCK/DB` | **PASS (Auto)** *(phần Thư Calls/Callback)* | `test_contact_center_calls` **22/22**, `test_callback_task_permissions` **4/4**, `test_doublet_call_ai_summary` **17/17**, [B04_REVIEW.md](B04_REVIEW.md), [CUM2A_REVIEW.md](CUM2A_REVIEW.md) |
| **FR-07** | Tiếp nhận & lưu tin nhắn/email inbound (`Zalo OA MOCK` / `Email`) | **Thư** | `MOCK / LIVE` | **Email PASS / Zalo MOCK PASS / Zalo LIVE BLOCKED** | `test_email_inbox` **16/16** (`auto_reply=0`), [B16_REVIEW.md](B16_REVIEW.md) (Email LIVE `jp5ie7pqu5`), `test_contact_center_b17` **6/6**; Zalo LIVE `BLOCKED` ([B19](../batches/B19_ZALO_OA_LIVE.md)) |
| **FR-08** | Inbox hợp nhất, thread, reply, Email Templates (`EXT-22`) & Quick Replies (`CC-06`) | **Thư** | `MOCK / LIVE` | **PASS (Auto)** *(Zalo LIVE BLOCKED)* | `test_zalo_realtime` **3/3**, `test_message_templates` **4/4**, `test_quotation_email` **10/10** (`auto_reply=0`), [B16_EXT_REVIEW.md](B16_EXT_REVIEW.md), [B05B_REVIEW.md](B05B_REVIEW.md) |
| **FR-09** | Phân công, bàn giao (`Assign`/`Transfer`), trạng thái hội thoại & Queue Round-Robin (`CC-04`) | **Thư** | `MOCK/DB` | **PASS (Auto)** | `test_contact_center_b17` **6/6**, `test_zalo_inbox` **14/15** (`auto_reply=0`), RBAC `list_assignees`/`update_conversation` PASS |
| **FR-10** | Giờ làm việc, auto-reply ngoài giờ (`CC-05`) & Internal Notes `@mention` (`X-21`) | **Thư** | `MOCK/DB` | **PASS (Auto)** | `test_contact_center_b17` **6/6**, `test_contact_center_b18b` **4/4**, RBAC `save_internal_note` PASS 4 vai trò |
| **FR-11** | Tạo/liên kết Lead hoặc Contact từ hội thoại Zalo/Email & chống trùng danh tính | **Thư** *(phối hợp B01)* | `MOCK / LIVE` | **PASS (Auto MOCK)** *(Zalo LIVE BLOCKED)* | `test_email_inbox` **16/16**, `test_zalo_inbox` **14/15**, `email_inbox.link_record` RBAC PASS |
| **FR-12** | Đo FRT, cảnh báo ngưỡng SLA (`EXT-21`, `CC-07`) & đánh giá CSAT (`CC-08`) | **Thư** | `MOCK/DB` | **PASS (Auto)** | `test_contact_center_b17` **6/6**, `test_contact_center_b18b` **4/4**, `get_csat` RBAC PASS |
| **FR-13** | Kết nối & cấu hình WooCommerce (`Verified`, secret masking, rotation) | Tuyền | `LIVE LOCAL` | **CHỜ TUYỀN TỔNG HỢP** | [B12_REVIEW.md](B12_REVIEW.md) (`SM-04` 9/9) |
| **FR-14** | Đồng bộ Catalog sản phẩm/SKU/Variant/ảnh & giá WooCommerce | Tuyền | `LIVE LOCAL` | **CHỜ TUYỀN TỔNG HỢP** | [B12_REVIEW.md](B12_REVIEW.md) |
| **FR-15** | Đồng bộ khách hàng WooCommerce & hàng chờ đối chiếu trùng | Tuyền | `LIVE LOCAL` | **CHỜ TUYỀN TỔNG HỢP** | [B12_REVIEW.md](B12_REVIEW.md) |
| **FR-16** | Đồng bộ đơn hàng WooCommerce, giữ snapshot giá & `order.updated` | Tuyền | `LIVE LOCAL` | **CHỜ TUYỀN TỔNG HỢP** | [B12_REVIEW.md](B12_REVIEW.md) |
| **FR-17** | Chuẩn hóa Email/SĐT (`+84`↔`0`)/MST & phát hiện hồ sơ trùng | Tuyền | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** | [B11_MERGE_REVIEW.md](B11_MERGE_REVIEW.md) |
| **FR-18** | Hàng chờ đối chiếu thống nhất (`Needs Review` Zalo / Email / WooCommerce) | **Chung** | `CODE/DB` | **PASS phần Email/Zalo** *(Tổng hợp Tuyền)* | `test_email_inbox` **16/16**, [B11_MERGE_REVIEW.md](B11_MERGE_REVIEW.md) |
| **FR-19** | Giữ đúng thread Email, liên kết Quotation (`R2-04`) không trộn giữa 2 Deal | **Thư** | `MOCK / LIVE` | **PASS (Auto)** | `test_quotation_email` **10/10** (`auto_reply=0`), `test_history` **12/12**, [B16_REVIEW.md](B16_REVIEW.md) |
| **FR-20** | Bảo toàn liên kết & lịch sử khi Link / Keep Separate / Merge | **Chung** | `CODE/DB` | **PASS phần Email/Zalo** *(Merge Tuyền)* | `test_history` **12/12**, [B11_MERGE_REVIEW.md](B11_MERGE_REVIEW.md) |
| **FR-21** | Quy trình phê duyệt gộp trùng (`Request → Approve/Execute Merge` & Soft-Merge) | Tuyền | `CODE/DB` | **CHỜ TUYỀN TỔNG HỢP** | [B11_MERGE_REVIEW.md](B11_MERGE_REVIEW.md) |
| **FR-22** | Không rò rỉ dữ liệu hồ sơ trùng ngoài phạm vi quyền | **Chung** | `CODE/DB` | **PASS (Auto)** | RBAC matrix & [B02B_REVIEW.md](B02B_REVIEW.md), [B11_MERGE_REVIEW.md](B11_MERGE_REVIEW.md) |
| **FR-23** | Chống race condition / idempotency khi tạo/link/merge đồng thời | **Chung** | `MOCK/DB` | **PASS (Auto)** | `for_update=True` & savepoint trong `zalo_oa.py`, `email_inbound.py`, `quotation_email.py`, [R2_06_ZALO_EMAIL_LOG_RETRY.md](R2_06_ZALO_EMAIL_LOG_RETRY.md) |
| **FR-24** | Dashboard tổng quan điều hành (`REP-01`, `REP-14` KPIs, Needs Attention) | **Thư** | `CODE/DB` | **PASS (Auto)** | `test_dashboard` **8/8**, `SM-05` DB parity **100%**, Guest 403 |
| **FR-25** | Sales Performance, Pipeline Analytics, Forecast, Stage Aging, MoM/QoQ (`X-08`) | **Thư** | `CODE/DB` | **PASS phần đo DB** *(2 test unit PR #86/#87 fail)* | `test_reports_b14` **3/3**, `SM-05` DB parity **100%**; `test_reports` 54/56 (xem Finding #1 & #2) |
| **FR-26** | Activity & Contact Center Reports + FRT/SLA/CSAT Report (`REP-03`, `X-22`) | **Thư** | `CODE/DB` | **PASS (Auto)** | `test_activity_reports` **9/9**, `test_contact_center_b18b` **4/4**, `SM-05` DB parity **100%** |
| **FR-27** | Customer Journey Funnel & Quotation/Order Analytics (`REP-06`, `EXT-14`, `REP-08`) | **Thư** | `CODE/DB` | **PASS (Auto)** | `test_reports` (Journey & QO tests PASS), `SM-05` DB parity **100%** |
| **FR-28** | Smart Insights, Deal Health, Drill-down, Export CSV, Saved Filters, Scheduled Email (`X-10`) | **Thư** | `CODE/DB` | **PASS (Auto)** | `test_smart_insights` **31/31**, `test_reports_b14` **3/3**, `SM-05` & RBAC PASS |
| **FR-29** | Phân quyền 4 vai trò (`Admin`/`Manager`/`Sales`/`Guest 403`), Bulk (`X-16`), Export 360° (`X-17`), Team Scope (`EXT-27`) | **Chung** | `CODE/DB` | **PASS phần Thư** *(Team Scope chờ Tuyền migrate)* | RBAC 30/30 Guest 403 + 4-tier matrix PASS; `test_b15_bulk_export` **5/5**; `DoubleT Team*` tables chưa migrate trên `doublet.localhost` |
| **FR-30** | Source Provenance (`source`, `oa_id`, `campaign`, `source_call_log`, `Version`) & snapshot | **Chung** | `CODE/DB` | **PASS phần Thư** *(Sales/Woo Tuyền)* | `DoubleT Conversation`, `Communication`, `DoubleT Call Log`, `Version` (82 rows), `DoubleT Note.source_call_log` |
| **FR-31** | Webhook/Integration Idempotency, Execution Log & Retry an toàn (`R2-06`, `B21`) | **Chung** | `MOCK` | **PASS (Auto)** | `test_n8n` **15/15**, `test_reports_b14` **3/3**, [R2_06_ZALO_EMAIL_LOG_RETRY.md](R2_06_ZALO_EMAIL_LOG_RETRY.md), [B21_REVIEW.md](B21_REVIEW.md) |
| **FR-32** | Field Audit Log (`X-03` 6 DocType, mask field nhạy cảm, `.xlsx`) & Audit Events | **Chung** | `CODE/DB` | **PASS (Auto)** | `test_b10_audit_log` **6/6**, `b10AuditLog.test.mjs` **5/5**, `DoubleT Conversation Event` (16 rows), `Version` (82 rows) |

---

### 4.2. Đo Lường Thực Tế Chỉ Số Thành Công (`SM-05`, `SM-01`, `SM-02`, `SM-03`) Trên `doublet.localhost` (`50d85f66`)

#### A. `SM-05` — Độ chính xác báo cáo & truy vết theo DB thực tế (Đối chiếu API vs MariaDB theo 4 tài khoản)

- **Dữ liệu gốc MariaDB `doublet.localhost` tại thời điểm đo (`50d85f66`, `2026-12-19 00:00 +0700`):**
  - `DoubleT Lead`: **10** | `DoubleT Contact`: **1** | `DoubleT Company`: **1** | `DoubleT Deal`: **3** (`2` Open = `200,000 VND`, `1` Won = `100,000 VND`) | `DoubleT Quotation`: **0** | `DoubleT Order`: **0** | `DoubleT Task`: **3** | `DoubleT Note`: **2** | `DoubleT Appointment`: **0** | `DoubleT Call Log`: **12** (`3` Missed, `708s`) | `Communication (Email)`: **5** (`4` Received, `1` Sent) | `DoubleT Conversation (Zalo)`: **25** (gồm 7 hội thoại demo + 18 hội thoại fixture test `b18b-*`) | `DoubleT Message`: **55** (`36` simulated, `19` real/note) | `DoubleT Conversation CSAT`: **1** (`5 ★`) | `DoubleT Scheduled Report`: **3**.

| Nhóm Dashboard / Report | Chỉ số đối chiếu | `Administrator` (API / DB) | `Sales Manager` (API / DB) | `Sales User 1` (API / DB) | `Sales User 2` (API / DB) | Khớp (Đạt / Tổng) |
|---|---|---|---|---|---|---|
| **1. Dashboard Overview** (`REP-01`, `REP-14`) | Leads / Open Deals / Won Deals / Draft Quotes / Booked Orders / Booked Sales / Appts / Critical Alerts | `10 / 2 / 1 / 0 / 0 / 0.0 / 0 / 3` vs `10 / 2 / 1 / 0 / 0 / 0.0 / 0 / 3` | `10 / 2 / 1 / 0 / 0 / 0.0 / 0 / 3` vs `10 / 2 / 1 / 0 / 0 / 0.0 / 0 / 3` | `2 / 0 / 0 / 0 / 0 / 0.0 / 0 / 1` vs `2 / 0 / 0 / 0 / 0 / 0.0 / 0 / 1` | `1 / 0 / 0 / 0 / 0 / 0.0 / 0 / 0` vs `1 / 0 / 0 / 0 / 0 / 0.0 / 0 / 0` | **32 / 32 (100%)** |
| **2. Sales Performance** (`REP-02`, `EXT-13`, `2026`) | Orders / Booked Sales / Won Deals / Won Value / Lost / Win Rate | `0 / 0.0 / 1 / 100,000 / 0 / 100%` | `0 / 0.0 / 1 / 100,000 / 0 / 100%` | `0 / 0.0 / 0 / 0.0 / 0 / 0%` | `0 / 0.0 / 0 / 0.0 / 0 / 0%` | **24 / 24 (100%)** |
| **3. Pipeline Analytics** (`REP-07`, `EXT-32`, `2026`) | Created Deals / Total Value / Open Pipeline / Lost / Overdue / Stale (`30d`) | `3 / 300,000 / 200,000 / 0 / 0 / 2` | `3 / 300,000 / 200,000 / 0 / 0 / 2` | `0 / 0.0 / 0.0 / 0 / 0 / 0` | `0 / 0.0 / 0.0 / 0 / 0 / 0` | **24 / 24 (100%)** |
| **4. Forecast & Stage Aging** (`EXT-15`, `EXT-33`) | Open Deals / Missing Close Date / Weighted / Aging Known / Unknown | `2 / 2 / None / 0 / 2` | `2 / 2 / None / 0 / 2` | `0 / 0 / None / 0 / 0` | `0 / 0 / None / 0 / 0` | **20 / 20 (100%)** |
| **5. Customer Journey** (`REP-06`, `EXT-14`, `2026`) | Leads / Deals / Won / Quotes / Orders | `10 / 0 / 0 / 0 / 0` | `10 / 0 / 0 / 0 / 0` | `2 / 0 / 0 / 0 / 0` | `1 / 0 / 0 / 0 / 0` | **20 / 20 (100%)** |
| **6. Quotation & Order** (`REP-08`, `2026`) | Quotations / Accepted / Orders / Booked Sales | `0 / 0 / 0 / 0.0` | `0 / 0 / 0 / 0.0` | `0 / 0 / 0 / 0.0` | `0 / 0 / 0 / 0.0` | **16 / 16 (100%)** |
| **7. Activity & CC** (`REP-03`, `2026`) | Calls (`Total/Missed/Dur`) / Tasks (`Total/Done/Pend/Over`) / Email (`In/Out`) / Zalo (`Conv/Msg`) | `(12/3/708s) / (3/1/2/2) / (4/1) / (25/55)` | `(12/3/708s) / (2/1/1/1) / (0/0) / (25/55)` | `(1/1/0s) / (1/0/1/1) / (0/0) / (3/17)` | `(0/0/0s) / (0/0/0/0) / (0/0) / (1/3)` | **44 / 44 (100%)** |
| **8. FRT / SLA / CSAT** (`X-22`, `2026`) | Total Conversations (`Zalo + Email threads`) / CSAT Count / Avg CSAT | `29 (25+4) / 1 / 5.0` | `29 (25+4) / 1 / 5.0` | `3 (3+0) / 1 / 5.0` | `1 (1+0) / 0 / None` | **12 / 12 (100%)** |
| **9. Smart Insights** (`REP-09`, `REP-10`) | Alerts (`Total / Critical / Warning`) | `4 / 3 / 1` | `3 / 3 / 0` | `1 / 1 / 0` | `0 / 0 / 0` | **12 / 12 (100%)** |
| **10. Period Comparison MoM** (`X-08`, `12/2026 vs 11/2026`) | New Leads (`Current / Previous / Delta`) | `5 / 5 / 0.0` | `5 / 5 / 0.0` | `1 / 1 / 0.0` | `1 / 0 / +1.0 (new)` | **12 / 12 (100%)** |
| **Tổng hợp `SM-05` (phần Báo cáo & DB)** | **Tổng tất cả cặp chỉ số đối chiếu trên 4 tài khoản** | — | — | — | — | **`216 / 216 = 100%`** |

*(Ghi chú bổ sung về `SM-05` theo `SYSTEM_OVERVIEW.md`: ngoài độ chính xác báo cáo 216/216 = 100%, phạm vi truy vết E2E `Interaction → Lead → Deal → Order` cần Tuyền ghép thêm dữ liệu CRM chuyển đổi `Lead → Contact → Deal → Quotation → Order` do DB `doublet.localhost` hiện có `0` Lead đã convert, `0` Quotation, `0` Order.)*

#### B. `SM-01`, `SM-02`, `SM-03` — Số liệu thực đo trên `doublet.localhost` & phần chờ Tuyền ghép

| Chỉ số BA | Định nghĩa theo BA (`SYSTEM_OVERVIEW.md`) | Kết quả thực đo phần Thư trên `doublet.localhost` (`50d85f66`) | Tử số / Mẫu số | Phần Tuyền cần ghép thêm cho KLTN |
|---|---|---|---|---|
| **`SM-01`** | Tập trung thông tin khách hàng thuộc scope vào hồ sơ CRM truy xuất thống nhất (BO-01) | • `DoubleT Contact` `b26v7ereap` (`Nguyễn Văn An`): `get_customer_history` + `get_customer_timeline` truy xuất đủ `2` Deals, `4` timeline items (`complete=True`).<br>• `DoubleT Company` `fo0jrjbf75` (`DoubleT QA Company`): truy xuất đủ `1` Deal, `1` timeline item (`complete=True`).<br>• `DoubleT Deal` (`h4nqto92al`, `d8ue714li5`, `ge9v1vearu`): `3/3` trả `complete=True`, cô lập từng Deal.<br>• Email Leads (`4sfkgiepe0` v.v.): `5/5` Email Communications truy xuất trực tiếp trên hồ sơ Lead (`email_inbox.list_threads`).<br>• Zalo Leads (`ka792ntpsb` v.v.): `6/6` hội thoại demo đã gắn Lead truy xuất trực tiếp trên hồ sơ Lead (`zalo_inbox.list_record_conversations`).<br>• Call Logs: `4/12` bản ghi đã gắn `DoubleT Lead`/`DoubleT Contact` (`8/12` là seed chưa gắn hồ sơ). | **14 / 14** hồ sơ/luồng đã gắn danh tính truy xuất đầy đủ (`100%`) | Ghép thêm kết quả kiểm chứng chuyển đổi `Lead → Contact → Company → Deal → Quotation → Order` (`B01`/`B02b`/`B12`) khi DB demo có đủ bản ghi Quotation/Order/Merged Contact. |
| **`SM-02`** | Đồng bộ đúng dữ liệu kênh ngoài vào CRM không mất mát / không trùng lặp (BO-02) | • **Email (`CC-01`, `R2-04`):** `5/5` Email Communications trên DB có `message_id` duy nhất (`5/5 = 100%`, không trùng lặp); `test_email_inbox` **16/16 PASS** (`auto_reply=0`) & `test_quotation_email` **10/10 PASS** (`auto_reply=0`).<br>• **Zalo OA MOCK (`R2-01..02`):** `7/7` hội thoại demo có `28/28` tin nhắn với `external_message_id` duy nhất (`100%`, `cnt == uniq_ext`); `test_zalo_realtime` **3/3 PASS**.<br>• **Zalo OA LIVE (`R2-01`, `EXT-19`):** **BLOCKED** (thiếu OA credential LIVE). | • Email/Zalo MOCK DB: **33 / 33** bản ghi (`100%`)<br>• Automated Email/Zalo (`auto_reply=0`): **43 / 44** (`97.7%`; + `test_n8n` **15/15** = **58 / 59**) | Ghép cùng số liệu WooCommerce sync (`SM-04`: `9/9 = 100%` trong [B12_REVIEW.md](B12_REVIEW.md)) và kết quả `SM-06` n8n/workflow LIVE nếu chạy thêm ca E2E mới. |
| **`SM-03`** | Liên kết / khớp đúng dữ liệu kênh ngoài với khách hàng hiện có hoặc tạo mới chính xác, không mất định danh (BO-02) | • **Email (`CC-01`):** `5/5` (`100%`) Email Communications trên DB có `custom_doublet_email_state = "Linked"` và trỏ đúng `DoubleT Lead`.<br>• **Zalo OA MOCK (`R2-03`):** trong `7` hội thoại demo, `6/6` hội thoại đã định danh (`Confirmed`/`Auto Linked`) khớp đúng `1` Lead (`100%`); `1` hội thoại (`qa0-demo-permission`) giữ `Pending` đúng kịch bản test `Unidentified Customer`.<br>• **Automated:** `test_email_inbox` **16/16**, `test_zalo_inbox` **14/15** (`auto_reply=0` — ca lỗi duy nhất thuộc `EXT-01` khi Sales convert tạo Company mới). | • Email DB: **5 / 5** (`100%`)<br>• Zalo MOCK DB: **6 / 6** (`100%`) | Ghép thêm kết quả khớp trùng & duyệt gộp (`B11` `EXT-04`: `test_duplicate_merge` + `B12` WooCommerce Link/Keep Separate) để hoàn tất `SM-03` toàn hệ thống. |

---

## 5. Open Findings / Handoff Cho Tuyền (Ghi Nhận Trung Thực — Không Tự Sửa Chéo)

Toàn bộ các lỗi dưới đây đều là **pre-existing** thuộc phạm vi module/test của Tuyền (sau PR #83, #86, #87) trên `BASE_SHA` `50d85f66`, chưa được sửa để giữ đúng ranh giới docs-only của lượt bàn giao này:

1. **Finding #1 (`test_reports.py:131`, `367` — PR #87 `EXT-27`):**
   - **Hiện tượng:** `TestSalesPerformanceReport.test_api_keeps_order_and_outcome_drilldowns_permission_scoped` FAIL (`AssertionError: True is not false`).
   - **Root cause:** PR #87 thay đổi `_team_filter_capability()` trong `doublet_crm/reports.py:26-34` để trả `supported = True` cho Administrator / Sales Manager / Team Manager, nhưng unit test `test_reports.py:131` (và `:367`) vẫn assert `self.assertFalse(result["capabilities"]["team_filter"]["supported"])`.
2. **Finding #2 (`test_reports.py:347, 358` — PR #86 `EXT-18` Multi-Pipeline):**
   - **Hiện tượng:** `TestPipelineAnalyticsReport.test_api_risk_and_lost_drilldowns_match_aggregates` ERROR (`StopIteration`).
   - **Root cause:** `test_reports.py:347` mock `frappe.has_permission` với `side_effect = [True, True]` (chỉ dự phòng 2 lần gọi cho `DoubleT Deal` và `DoubleT Deal Stage`), trong khi `reports.py:654` (`_pipeline_map()`) gọi thêm `frappe.get_list("DoubleT Pipeline")` → phát sinh lần gọi thứ 3 vào `frappe.has_permission("DoubleT Pipeline")` làm cạn `side_effect`.
3. **Finding #3 (`doublet_contact.py:117` × `doublet_lead.py:467` — PR #83 `EXT-01` Contact–Company N–N):**
   - **Hiện tượng:** `test_zalo_inbox.TestZaloInbox.test_converted_history_permission_matrix_survives_transfer_without_leakage` ERROR (`frappe.exceptions.PermissionError: You do not have permission to use this Company.`).
   - **Root cause:** Khi một Sales User được giao `DoubleT Conversation` (không phải `lead_owner`) gọi `convert_lead(..., create_company=1)`, `doublet_lead.py:445-448` tạo `DoubleT Company` với `company_owner = business_owner`, sau đó dòng `:467-481` tạo `DoubleT Contact` (có `company = company.name`) khi `DoubleT Lead.converted_company` chưa được ghi xuống DB. `DoubleTContact.validate()` tại `doublet_contact.py:117` kiểm `frappe.has_permission("DoubleT Company", "read", comp)` theo `frappe.session.user` (Sales User) mà chưa nhận `allow_bypass_perm` từ luồng `convert_lead` → chặn quyền ngay trong lúc convert.
4. **Finding #4 (4 lỗi pre-existing trong `frontend/tests/*.test.mjs`):**
   - `frontend/tests/pipelineAnalytics.test.mjs:45`: regex `/'sales-performance', 'pipeline-analytics'/` lỗi thời vì B14 đã chèn `'period-comparison'` vào giữa.
   - `frontend/tests/customerLifecycle.test.mjs:92`: kỳ vọng `/\? 'zalo oa'\s*:\s*'activity'/`, nhưng B03 đã đổi tab mặc định Contact sang `'Overview'`.
   - `frontend/tests/customerLifecycle.test.mjs:101`: kỳ vọng `/@changed="refreshConversation"/`, nhưng `ZaloRecordChat.vue` gọi `@changed="retry"`.
   - `frontend/tests/dealContext.test.mjs:105`: kỳ vọng `/filters: \{ company \}/` trong `DealCreateView.vue`, nhưng Cụm 1C (`EXT-01`) đã nâng cấp sang `doublet_crm.api.contact_companies.get_company_contacts`.
   - *(Ghi chú thêm: `frontend/tests/dealsResource.test.mjs` cần bổ sung mock `/api/method/doublet_crm.api.pipelines.list_pipelines` để hết log `Failed to fetch pipelines` trong `stderr`.)*
5. **Finding #5 (Schema PR #87 chưa migrate trên `doublet.localhost`):**
   - Các DocType `DoubleT Region`, `DoubleT Team`, `DoubleT Team Member`, `DoubleT Team Scope Settings` (PR #87) chưa có bảng trên site QA `doublet.localhost` (`permissions.py` fallback an toàn nhờ `table_exists`). Cần Tuyền chạy `bench --site doublet.localhost migrate` và test `test_team_scope` khi làm lượt QA phần Tuyền.

---

## 6. Mức Độ Đáp Ứng `UI_DESIGN_STANDARD.md` & Hạng Mục Còn Mở

- **Đã xác nhận bằng automated tests & production build:** `UX-02` Việt hóa (`translation.test.mjs` 0 missing keys, `dd/mm/yyyy` / `dd/mm/yyyy HH:mm`), `CurrencySettingsModal.vue`, `BulkActionBar.vue`, `ProfileExportMenu.vue`, `AuditLogPanel.vue`, `ScheduledReportsPanel.vue` dùng nền trắng đặc `#ffffff` / `z-50` và responsive breakpoints.
- **Chưa chạy trong lượt docs-only này (`NOT RUN`):** Manual Browser Chrome Zoom `100%` (Desktop & `360×800`) cho các màn hình mới sau merge (`B10`, `B14`, `B15`, `B17`, `B18b`, `UX-02`) và phần CRM/Sales/WooCommerce của Tuyền.
- **Giữ nguyên ranh giới:** `R2-01` & `EXT-19` Zalo OA LIVE = `BLOCKED`; `CC-09` FusionPBX/SIP = `Future Scope`.
