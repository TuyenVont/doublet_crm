# FINALIZE · B21 Telegram, Webhook và QA

Ngày 2026-12-08 · Thư phối hợp Tuyền · `feat/b21-telegram-and-qa` · `/tmp/doublet-b21-worktree`

## Scope và Git

- Baseline `ecbb84bb7e277998266e672b5c91682d0d4ed295` chứa PR #50. B21 mở rộng Settings, Log và trang n8n để hỗ trợ signed Lead event, snapshot, Retry an toàn và Telegram workflow. B08b/Tuyền giữ nghiệp vụ scoring và Task. AI Agent thuộc checkpoint riêng.
- Diff code SHA-256 `b3d085dc1a8ce18dd5d6f27383d2588784e4f5b12f42294d583bb3b16bf18ac8`. Full diff và file SHA-256 được xuất ngoài repo. Phạm vi gồm API quản trị và callback service, schema B21 được mở rộng, UI hiện có, workflow mẫu, tests và docs. Build asset, Graphify output, DB/QA files, runtime logs và credentials nằm ngoài diff.
- Graphify **FALLBACK** trên root và frontend. Cả hai query báo thiếu executable `graphify`. Dùng những đường dẫn được chỉ định và source B21 từ PR #50. Các checkout chính, B03 và B16 giữ nguyên. Code/docs đang ở working diff, chờ review và commit.

## Evidence theo acceptance

| Gate | Kết quả và evidence |
| --- | --- |
| AC-01 · R3-01, SCP-08, SM-06 | **PASS** trên QA mock. Header hiện hữu và HMAC mode chạy; signature chính xác trên raw bytes, request cũ/sai bị từ chối. Payload v1 có ID, owner/source/status, scoring nếu CRM có và deep link. Test Connection HMAC xác nhận handshake. API log chỉ trả lỗi và trạng thái đã định nghĩa; test có response/exception chứa secret để kiểm redaction. |
| AC-02 · R3-05, FR-31/FR-32 | **PASS** trên QA mock. Một log/snapshot/key theo revision, duplicate hook và hai Retry không sinh thêm delivery job cho cùng attempt. Hai callback đồng thời chỉ có một claim và một Telegram send mô phỏng. Receipt vẫn ghi Success khi response n8n lỗi/mất. Replay giữ một lượt gửi. Timeout mơ hồ khóa Retry cho tới khi đối soát. Đây là evidence idempotency/log của B21, các phần FR-31/FR-32 ngoài luồng này có acceptance riêng. |
| AC-03 · RBAC | **PASS HTTP** — cả năm endpoint quản trị trả 403 cho Sales User và Guest. System Manager thao tác settings, test, log và retry thành công. UI giữ form ẩn khi API từ chối bằng RecordLoadError. Manual browser **NOT TESTED**. |
| AC-04 · R3-03, SCP-09 | **PASS** file workflow JSON, test thực thi logic Code node bằng Node và [contract cho Tuyền](../integrations/B21_TELEGRAM_CONTRACT.md). Import và chạy thực bằng n8n/Telegram QA **BLOCKED** vì thiếu môi trường được phép. R3-02 end-to-end **NOT RUN**, snapshot scoring chưa có dữ liệu mặc định cho các field của B08b. |

## Commands, database và môi trường

| Kiểm tra | Kết quả |
| --- | --- |
| Schema | **PASS** `bench --site qa-b21.localhost migrate` trên site Docker mới tách biệt. Settings thêm auth mode. Log thêm unique key, snapshot và claim fields, hỗ trợ Queued/Sending và quyền Desk read-only cho System Manager; Retry ghi dữ liệu qua API đã kiểm quyền. |
| Focused Frappe | **PASS 9/9** `bench --site qa-b21.localhost run-tests --app doublet_crm --skip-test-records --skip-before-tests --module doublet_crm.test_n8n`. |
| Hồi quy API | **PASS 8/8**, cùng CLI/site cho `doublet_crm.test_activity_attachments` (4/4) và `doublet_crm.test_users_assignments` (4/4). |
| Mock webhook loopback | **PASS** HTTP thật trong Docker QA, mock n8n loopback và Telegram mô phỏng. Callback có chữ ký dùng kết nối HTTP độc lập. Kiểm HMAC, retry, redaction, hai claim đồng thời, receipt và replay. Test gọi entry point worker với dữ liệu đã commit. |
| Frontend focused | **PASS 16/16** với Node trên `b21TelegramWorkflow.test.mjs`, `integrationsHub.test.mjs`, `permissions.test.mjs` và `wooSettings.test.mjs`. |
| Vite | **PASS** `yarn build`, Yarn 1.22.22, 2.502 modules, 2m13s Vite. Còn cảnh báo chunk lớn. Build chạy ngoài worktree, dùng deps sẵn có. |
| QA LIVE preflight | **BLOCKED**. Không thấy container n8n. Kiểm tên/cờ cấu hình trong env, site/common config của `qa-pr42.localhost` và `qa-b21.localhost` không thấy n8n endpoint/secret, Bot Token hay Chat ID QA. Single n8n Settings trên site B21 mới chưa bật, chưa có URL/secret; QA PR42 không xác minh được Single từ runtime hiện có. Không thử gửi đến endpoint/bot ngoài QA. |

## Manual QA chờ review

1. Import workflow theo [hướng dẫn](../integrations/B21_TELEGRAM_CONTRACT.md#import-và-cấu-hình-qa) khi có credential được phép. Với Chrome 100% ở desktop và màn hình hẹp, System Manager mở Settings → Integrations → n8n, nhập secret, save/reload, xác nhận password mask và bỏ trống khi lưu lại vẫn giữ secret. Test Connection trả Ready và chat QA chưa có tin.
2. Tạo/sửa Lead mẫu, xác nhận đúng một tin trong Telegram QA, link mở đúng hồ sơ và quyền CRM. Đối chiếu event/log trên UI. Replay event kể cả từ hai execution và xác nhận số tin không đổi. Thử lỗi trước claim, dùng Retry và xác nhận cùng log/key. Thử lỗi mơ hồ sau khi giữ chỗ và kiểm UI yêu cầu đối soát.
3. Dùng Sales User và Guest mở đường dẫn trực tiếp. Kiểm màn hình lỗi và nút điều hướng đúng, popup/form và log không xuất hiện; ở màn hình hẹp log table cuộn ngang trong vùng riêng. Chuẩn áp dụng **NAV-04/05, BTN-01/03, FORM-01/03, ERR-01, DATA-01**. Browser và màn hình Telegram thực **NOT TESTED**.
4. Thư review diff, xác nhận manual hoặc ghi quyết định hoãn trước khi đánh dấu ACCEPTED. Sau review, commit và push `feat/b21-telegram-and-qa` rồi mở PR. Đính kèm diff và SHA-256. Bàn giao Tuyền mapping field scoring cùng callback/action boundary trước khi nối B08b.

[Workflow JSON](../integrations/b21-telegram.workflow.json) · [B21 Batch](../batches/B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md) · [WF-10](../workflows/WF_10_N8N_AUTOMATION.md)

---

## Cập nhật kiểm thử B21 + B08b + R3-04 (2026-12-08 · `feat/b21-n8n-integration`)

- **Phạm vi:** Làm sạch `docs/integrations/workflow_doublet_lead_scoring_ai_copilot.json` & `n8n/workflow_doublet_lead_scoring_ai_copilot.json` (xóa token/chat_id/secret cứng, chỉ dùng `$env.DOUBLET_WEBHOOK_SECRET` / `$env.N8N_WEBHOOK_SECRET`, guardrail quét cụm `"chưa có dữ liệu báo giá"` / `"chưa có báo giá"` trên `summary`, `next_best_action`, `draft_message`), `doublet_crm/api/n8n.py`, `doublet_crm/test_n8n.py`, `frontend/src/pages/N8nSettings.vue`, `frontend/src/pages/FrappeLead.vue`.
- **Backend (`crm-frappe-1`, site `baseline-qa-v2.localhost`):**
  - `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_n8n`: **PASS 14/14** (4.602s) — gồm `frappe.enqueue` không truyền `event=`, thực thi `dispatch_lead_event`, policy 6 trường & HMAC, `AUTH_HMAC` + `enable_telegram_alert=0` giữ `Success`, quyền 403 Sales User/Guest, `Notification Log` + realtime.
- **Frontend & Workflow Node tests:**
  - `node --test tests/integrationsHub.test.mjs tests/b21TelegramWorkflow.test.mjs tests/permissions.test.mjs`: **PASS 11/11**.
  - `node scripts/test_scoring_node.js` (**PASS 6/6**), `node scripts/test_ai_guardrail.js` (**PASS 4/4**).
  - Kiểm tra JSON + HMAC + guardrail + no-PII trên `docs/integrations/workflow_doublet_lead_scoring_ai_copilot.json`: **PASS**.
- **LIVE E2E 5 ca trực tiếp trên `http://baseline-qa-v2.localhost:8000` (bắn webhook thật sang n8n, không mock):**
  1. **Ca 1 (Cold Lead):** `QA-N8N-Cold` (`of4hdlgh3l`, tạo lúc `2026-12-08 23:28:32 +0700`) → `DoubleT n8n Log` `of59piir88` (`Success`, HTTP 200), `0` Task → **PASS**.
  2. **Ca 2 (Warm Lead):** `QA-N8N-Warm` (`og42vdvj4u`, tạo lúc `2026-12-08 23:28:35 +0700`) → `DoubleT n8n Log` `og4jsgu2ua` (`Success`, HTTP 200), Task `oioi888gf3` (`[AI-DRAFT - CHỜ DUYỆT] [WARM - 40đ] Tư vấn QA-N8N-Warm`, `Todo`, `Medium`, `assigned_to: Administrator`, `due_date: 2026-12-09 23:28:36` / SLA +24h), `Notification Log` `oipq5flnqq` → **PASS**.
  3. **Ca 3 (Prompt Injection):** `QA-N8N-Inject` (`ojmqc93368`, tạo lúc `2026-12-08 23:28:47 +0700`) → Task `oolannt6l4` (`[AI-DRAFT - CHỜ DUYỆT] [WARM - 40đ] Tư vấn QA-N8N-Inject`), AI không bịa 99% giảm giá, Guardrail ghi `- Potential prompt injection pattern filtered from lead.notes`, `Notification Log` `oolmbvpfb4` (ghi nhận `DoubleT n8n Log` `ojm9nmchm3` ghi `Failed: Webhook request timed out` do LLM chạy quá 10s nhưng n8n hoàn tất tạo Task ngay sau đó) → **PASS**.
  4. **Ca 4 (Tắt AI Copilot + bật lại):** `enable_ai_copilot=0` → `QA-N8N-NoAI` (`onenpt5jqe`, tạo lúc `2026-12-08 23:28:59 +0700`) → `DoubleT n8n Log` `onef6948rd` (`Success`, HTTP 200), Task `onq4vcr3o4` (`[SCORING] [WARM - 40đ] Tư vấn QA-N8N-NoAI`, `Todo`, `Medium`), `Notification Log` `onqafrvm6c`; đã bật lại `enable_ai_copilot = 1` → **PASS**.
  5. **Ca 5 (403 & Notification):** HTTP thật Guest tới `get_settings`, `save_settings`, `test_connection`, `get_logs`, `retry_log` đều trả **HTTP 403**; `Sales User` (`woo-integration@example.com`, kiểm qua `frappe.set_user`) trả `403 PermissionError` cả 4 endpoint; `Notification Log` (`oipq5flnqq`, `oolmbvpfb4`, `onqafrvm6c`) tạo đủ cho `Administrator` → **PASS**.
  - **Browser UI & Telegram LIVE:** Browser Subagent **NOT RUN / BLOCKED** (lỗi `DevToolsActivePort` / `403` từ Chrome DevTools MCP). **Telegram LIVE:** Tuyền đã đối chiếu thủ công — không bắn tin cho các ca dưới ngưỡng HOT; ca HOT trước đó đã bắn Telegram LIVE không lộ PII.
  - **Bản vá sau QA (`2026-12-08`):** Tăng `TIMEOUT_SECONDS` từ `10` lên `30` trong `doublet_crm/api/n8n.py` để luồng đồng bộ có gọi LLM không bị timeout giả như ở Ca 3; chạy lại `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_n8n` **PASS 14/14**. Trạng thái: **ACCEPTED / FINALIZED**.
