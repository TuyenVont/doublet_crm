# Review & Verification Record — B13-2 · n8n Workflow #2 (Follow-up, Aftercare Email & AI KPI Telegram)

- **Batch / Checklist:** `B13-2` · `NEW-02`, `REP-13`
- **Owner:** Tuyền | **Baseline:** `main` (`cdfe539`)
- **Trạng thái:** **PASS / FINALIZED** (13/12/2026 · LIVE E2E trên `doublet.localhost` + container `n8n` `2.35.3`)
- **Phạm vi:** Không sửa code app `.py`/`.vue`/`.js`, không dùng Browser Subagent, không lưu bất kỳ secret / token / Telegram `chat_id` thật nào vào repo.

---

## 1. Tài liệu & Workflow đã tạo

- Đặc tả tích hợp: [B13_2_FOLLOWUP_AI_KPI.md](../integrations/B13_2_FOLLOWUP_AI_KPI.md)
- Workflow JSON sạch secret: [workflow_doublet_followup_ai_kpi.json](../integrations/workflow_doublet_followup_ai_kpi.json)
  - Workflow ID trong `n8n`: `B132FollowUpKpi1` (`active = 1`)
  - Webhook Trigger URL: `http://localhost:5678/webhook/doublet-followup-ai-kpi`
  - Schedule Trigger: hằng ngày `08:30` (`Asia/Ho_Chi_Minh`)
  - Dual-trigger safety: nhánh `IF Is Webhook` rẽ `Respond Summary` (webhook) vs `Schedule Done` (cron)
  - Credentials sử dụng trên `n8n`: `DoubleT CRM Header Auth` (`pXPHjIuCX6On8409`), `Beeknoee API Header Auth` (`34XDTzVodbfu1MNJ`), `Telegram account` (`uRG5v0K9pxlxfmHh`)
  - Điều kiện site config bổ sung trên `doublet.localhost`: `doublet_email_inbox_accounts = {"DoubleT CRM": "Administrator"}` để API `doublet_crm.email_inbox.compose` cho phép mailbox `DoubleT CRM` gửi email chăm sóc.

---

## 2. Kết quả kiểm chứng LIVE E2E (`13/12/2026`)

Bộ fixture test tạm tạo trên `doublet.localhost`:
- Contact: `bcdg15hued` (`B13-2 Test Aftercare`, `23521756@gm.uit.edu.vn`)
- Deal: `bce162jlnl` (`B13-2 Stale Deal Test`, stage `Qualification`, `deal_owner="salesuser@gmail.com"`, `modified` lùi 4 ngày)
- Quotation: `QUO-00014` (`status="Sent"`, `valid_until=tomorrow`, gắn `deal=bce162jlnl`)
- Order: `ORD-00008` (`status="Completed"`, `order_date` lùi 8 ngày, gắn `contact=bcdg15hued`)

| Nhánh / Checklist | Kịch bản kiểm chứng | Trạng thái | Evidence (ID chứng từ thực tế) |
|---|---|---|---|
| **Nhánh 1 (`NEW-02`)** | Follow-up Deal > 3 ngày & Quotation `Sent` sắp hết hạn (`flow="followup"`) — Lần 1 tạo 2 Task đúng owner & ref; Lần 2 chống trùng 0 Task mới | **PASS** | Run 1 tạo `DoubleT Task` `bcolshnk69` (`[AUTO-FOLLOWUP-DEAL:bce162jlnl]`, `assigned_to=salesuser@gmail.com`, `reference_doctype=DoubleT Deal`) và `bco0mhhn93` (`[AUTO-FOLLOWUP-QUO:QUO-00014]`). Run 2: `skipped_duplicates=2`, `planned_tasks=0`, `created_tasks=[]` |
| **Nhánh 2 (`NEW-02`)** | Email chăm sóc sau mua 7 ngày (`flow="aftercare"`) qua `doublet_crm.email_inbox.compose` (`mailbox="DoubleT CRM"`) — Lần 1 gửi tới `23521756@gm.uit.edu.vn`; Lần 2 chống trùng 0 email mới | **PASS** | Run 1 tạo `Communication` `bd9ca4mtcn` (`sent_or_received=Sent`, subject chứa `[Aftercare ORD-00008]`) + `Email Queue` `bdhqb6lp4e` (`status=Sending`). Run 2: `skipped_duplicates=1`, `planned_emails=0`, `sent_emails=[]` |
| **Nhánh 3 (`REP-13`)** | Bản tin AI KPI Telegram (`flow="kpi"`, `send_telegram=true`) — Đối chiếu 100% với `doublet_crm.dashboard.get_overview`, không PII, AI Beeknoee `deepseek/deepseek-v4-flash-0731` qua guardrail (`guardrail_fallback=false`) | **PASS** | Run gốc (`15:57`): `kpi_match_100pct=true`, `telegram_message_id=35`. Run v2 tinh chỉnh giọng văn thuần Việt & mobile format (`16:07`, `temperature=0.45`, tách ngày động `cfg.today`): `guardrail_fallback=false`, `has_pii=false`, `telegram_sent=true`, `telegram_message_id=36` |
| **Dọn dẹp & Bảo mật** | Xóa 100% fixture + Task + Communication + Email Queue test tạm; quét secret (token / `chat_id` / API key) | **PASS** | `tasks=0, comms=0, docs=0` sau cleanup; 0 secret/token/`chat_id` trong repo & diff |
