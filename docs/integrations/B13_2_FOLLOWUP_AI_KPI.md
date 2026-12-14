# B13-2 · n8n Workflow #2: Follow-up Deal/Quotation, Email chăm sóc sau mua & Bản tin AI KPI Telegram

- **Batch / Checklist:** `B13-2` · `NEW-02`, `REP-13`
- **Owner:** Tuyền · **Baseline:** `main` (`cdfe539`)
- **Workflow JSON (sạch secret):** `docs/integrations/workflow_doublet_followup_ai_kpi.json` (`B132FollowUpKpi1`, `active = 1`)
- **Webhook Trigger URL:** `http://localhost:5678/webhook/doublet-followup-ai-kpi`
- **Schedule Trigger:** Hằng ngày lúc `08:30` (Asia/Ho_Chi_Minh, UTC+7)

---

## 1. Kiến trúc tổng thể (2 Trigger → 3 Nhánh → Guarded Webhook Response)

- **Trigger kép an toàn (`IF Is Webhook`):**
  - `Schedule Trigger` chạy định kỳ hằng ngày với ngưỡng mặc định (`deal_stale_days=3`, `quote_expiring_days=2`, `order_aftercare_days=7`, `dry_run=false`, `send_telegram=true`) và kết thúc tại `Schedule Done` (không lỗi thiếu `Respond to Webhook`).
  - `Webhook Trigger` (`POST /webhook/doublet-followup-ai-kpi`) hỗ trợ chạy theo từng nhánh (`flow`: `all` | `followup` | `aftercare` | `kpi`), lọc theo bản ghi test (`target_deal`, `target_quotation`, `target_order`), chỉnh ngưỡng ngày và bật/tắt `dry_run` / `send_telegram`.
- **Không sửa code app CRM:** Toàn bộ thao tác đọc/ghi đi qua REST/RPC API của DoubleT CRM tại `http://frappe:8000` với header `Host: doublet.localhost` và Credential `DoubleT CRM Header Auth` (`pXPHjIuCX6On8409`).

---

## 2. Chi tiết 3 nhánh nghiệp vụ & Chống trùng

1. **Nhánh 1 · Follow-up Deal quá hạn & Quotation `Sent` sắp hết hạn:**
   - Đọc Stage mở từ `DoubleT Deal Stage` (`stage_type="OPEN"`, `enabled=1`).
   - Đọc `DoubleT Deal` mở có `modified < now - 3 ngày`, gán `assigned_to = deal_owner || owner`.
   - Đọc `DoubleT Quotation` có `status="Sent"` và `valid_until` trong `[today, today + 2 ngày]`.
   - **Chống trùng Task mở:** Đọc `DoubleT Task` đang mở (`status in ["Backlog","Todo","In Progress"]`, `reference_doctype in ["DoubleT Deal","DoubleT Contact"]`). Task của Deal gắn `reference_doctype="DoubleT Deal"` với tag `[AUTO-FOLLOWUP-DEAL:<ID>]`; Task của Quotation gắn vào `DoubleT Deal` (nếu có `deal`) hoặc `DoubleT Contact` kèm tag `[AUTO-FOLLOWUP-QUO:<ID>]` để tuân thủ `ALLOWED_REFERENCES` và chống tạo trùng 100%.

2. **Nhánh 2 · Email chăm sóc sau mua (`Order` sau 7 ngày):**
   - Đọc `DoubleT Order` (`status in ["Confirmed","Completed"]`, `order_date <= today - 7 ngày`) kèm `DoubleT Contact.email`.
   - **Chống gửi trùng không sửa schema:** Kiểm tra `Communication` (`reference_doctype="DoubleT Contact"`, `sent_or_received="Sent"`, `subject like "%[Aftercare <ORD-ID>]%"`) kết hợp `request_id` UUID xác định sinh từ SHA-256 của `b13-2-aftercare:<ORD-ID>` khi gọi `doublet_crm.email_inbox.compose` (`mailbox="DoubleT CRM"`).

3. **Nhánh 3 · Bản tin AI KPI Telegram (`REP-13`):**
   - Đọc `doublet_crm.dashboard.get_overview` và `doublet_crm.reports.get_sales_performance`, **loại bỏ hoàn toàn** danh sách chi tiết/PII trước khi gọi LLM.
   - Gọi Beeknoee LLM (`https://platform.beeknoee.com/api/v1/chat/completions`, `deepseek/deepseek-v4-flash-0731`, `temperature: 0.45`, Credential `34XDTzVodbfu1MNJ`, `onError: continueErrorOutput`). Prompt yêu cầu AI đóng vai **Trợ lý Kinh doanh báo cáo nhanh cho Quản lý**, diễn đạt thuần Việt tự nhiên thành 3 ý (tình hình doanh số & nguồn khách nổi bật, điểm nghẽn Pipeline, 1–2 hành động ưu tiên), cấm lặp lại tên biến JSON tiếng Anh.
   - Guardrail tách ngày động theo `cfg.today` (`cfg.today.split('-').map(Number)`) kèm `[1, 2, 3, 7, 30]`, đối chiếu mọi con số AI viết ra với số liệu KPI thật từ CRM và lọc PII; xuất bản tin gọn trên mobile (`📊`, `💡`, `🎯`, plain text không Markdown/HTML) qua node `n8n-nodes-base.telegram` (Credential `uRG5v0K9pxlxfmHh`, biểu thức `={{ $json.telegram_chat_id || $env.DOUBLET_TELEGRAM_CHAT_ID || 'YOUR_TELEGRAM_CHAT_ID' }}`).

---

## 3. Bảo mật

- File JSON trong repo không chứa bất kỳ API key, token hay `chat_id` thật nào.
- Bản tin Telegram chỉ gửi số liệu tổng hợp (Leads, Open/Won Deals, Draft Quotations, Orders, Doanh số USD, cảnh báo), không gửi tên/SĐT/email khách hàng.
