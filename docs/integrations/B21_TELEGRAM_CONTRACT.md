# B21 · Signed Lead webhook, Telegram và contract cho Tuyền

[B21](../batches/B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md) · [WF-10](../workflows/WF_10_N8N_AUTOMATION.md) · [Workflow JSON](b21-telegram.workflow.json) · [Kết quả QA](../reviews/B21_REVIEW.md)

## Event từ CRM

`DoubleT Lead` → hook sau insert/update → lưu snapshot trong `DoubleT n8n Log` cùng giao dịch với Lead → enqueue `short` sau commit → ký và POST tới endpoint n8n. Update có thay đổi thông tin Lead hoặc đầu vào/kết quả scoring mới tạo sự kiện. Sự kiện lặp của cùng revision dùng một log. Retry giữ snapshot, key và link gốc.

Mẫu payload với dữ liệu giả:

```json
{
  "schema_version": 1,
  "source": "doublet_crm",
  "event": "lead.updated",
  "occurred_at": "2026-12-08 09:00:00.000000",
  "idempotency_key": "<64 lowercase hex characters>",
  "lead_name": "LEAD-EXAMPLE",
  "lead": {
    "name": "LEAD-EXAMPLE",
    "display_name": "QA Lead",
    "company_name": "Example Company",
    "source": "Email",
    "status": "NEW",
    "owner": "sales-owner@example.invalid",
    "url": "https://crm.example.invalid/doublet-crm/leads/LEAD-EXAMPLE",
    "scoring": { "score": null, "threshold": null, "qualified": null }
  }
}
```

- `lead_name` giữ tương thích PR #50. `lead.name` là CRM ID để ghép R3-02. `occurred_at` là timestamp snapshot của Frappe. `lead.url` dùng base URL của site, cần cấu hình `host_name` đúng nếu chạy phía sau proxy.
- `lead.scoring` đọc các trường `lead_score`, `lead_score_threshold` và `lead_score_qualified` nếu có. Các giá trị chưa có dùng `null`; trường Check có thể đến dưới dạng `0/1`. CRM tiếp tục sở hữu điểm, ngưỡng và quyết định qualified. Nếu tên field thực tế khác, Tuyền và Thư cần thống nhất mapping trước khi ghép. Payload không mang email/phone khách hay ghi chú. Workflow Telegram hiển thị tên Lead, status, nguồn, điểm khi có và deep link.
- Tuyền có thể lấy context qua API CRM đã kiểm quyền khi thực hiện scoring/Task, dùng `lead_name` và chuyển `idempotency_key` tới action đã chốt. B21 hiện cung cấp callback Telegram bên dưới. Endpoint ghi điểm và tạo/giao Task do B08b sở hữu. API cụ thể bổ sung khi handoff B08b sẵn sàng.
- `policy` (additive, cùng body được ký HMAC): `warm_threshold`, `hot_threshold`, `warm_sla_hours`, `hot_sla_hours`, `enable_ai_copilot`, `enable_telegram_alert`. CRM sở hữu, n8n đọc từ `body.policy` với fallback 40/70/24/4/true/false. Telegram chỉ mang mã Lead, hạng điểm và link CRM, không PII. Job nền dùng `dispatch_lead_event(lead_name, event=None, event_name=None, **kwargs)`; `frappe.enqueue` phải truyền `event_name`, không truyền `event=` top-level.
- Key là SHA-256 của site, event, Lead ID và revision tách bằng dòng mới. Với create, revision là `creation`; với update, revision là `modified`. DB có unique index trên key.

### Xác thực

| Mode trong Settings | CRM gửi | Sử dụng |
| --- | --- | --- |
| Shared secret header | Custom Header đã chọn chứa secret, `Idempotency-Key` chứa key của JSON | Tương thích receiver cũ. Receiver cũ chịu trách nhiệm kiểm secret và dedupe trước side effect. |
| HMAC-SHA256 | `X-DoubleT-Timestamp` là Unix seconds, `X-DoubleT-Signature = sha256=<hex>`, `Idempotency-Key` khớp JSON | Workflow Telegram B21. HMAC-SHA256 với secret trên bytes `timestamp + "." + raw_body`. Dùng so sánh constant-time, cửa sổ 300 giây, giữ raw bytes để xác thực. |

`Test Connection` gửi `event: "test"`, cùng signature trong mode HMAC. Workflow trả `{"status":"ready"}` và kết thúc trước Telegram. CRM không theo redirect và ghi mã HTTP, trạng thái đã định nghĩa cùng lỗi chung. Settings chỉ trả cờ `auth_secret_configured`, nhập lại secret bằng password field; bỏ trống giữ secret cũ.

## Callback và Retry

Endpoint service `POST /api/method/doublet_crm.api.n8n_callbacks.notification` nhận JSON gồm `operation`, `idempotency_key`, `claim_token` (32 hex thường do n8n tạo). Ký hai header timestamp/signature như trên, với chuỗi đầu vào `"callback." + timestamp + "." + raw_body`. Phản hồi bọc trong `message.status`. Endpoint chỉ tác động notification state của log đã có. Chữ ký sai, quá hạn hoặc token sai trả 403. Các API quản trị cũ dưới `doublet_crm.api.n8n.*` yêu cầu System Manager.

| Operation | Khi gọi | Result và quy tắc |
| --- | --- | --- |
| `claim` | Sau xác thực, trước khi gọi Telegram | `claimed` cho đúng một yêu cầu giữ chỗ. Các lần lặp nhận `pending` hoặc `already_sent` và kết thúc trước Telegram. |
| `sent` | Telegram trả thành công và có `message_id` | `sent`, log ghi xác nhận delivery kể cả khi kết nối trả kết quả về CRM sau đó bị mất. Lặp receipt với cùng claim token an toàn. |
| `release` | Telegram từ chối rõ ràng và đủ căn cứ xác nhận chưa gửi | `released`, cho phép CRM Retry. Giữ claim khi kết quả mơ hồ gồm timeout hoặc lỗi thiếu bằng chứng. |

`Retry` dùng cùng log và key, tăng retry count một lần, chuyển `Queued` và worker chuyển `Sending`. Nút xuất hiện cho log mới đã fail và chưa giữ chỗ, hoặc Queued/Sending bị kẹt quá 5 phút. Log PR #50 thiếu key/snapshot chỉ hiện lịch sử. Nếu kết quả Telegram mơ hồ, đối soát bot/chat trước khi cho phép gửi lại. Một claim chưa được xác nhận sẽ không tự hết hạn. Quy tắc này ưu tiên tránh gửi lần hai khi hệ thống chưa biết Telegram đã nhận hay chưa.

## Import và cấu hình QA

1. Trên site QA được phép, drain các job PR #50 đang chờ rồi chạy `bench --site <qa-site> migrate`. Bảo đảm worker `short` chạy và URL CRM mà n8n truy cập được trỏ đúng site QA.
2. Import [workflow JSON](b21-telegram.workflow.json) vào n8n trong trạng thái inactive. Bật raw body trên Webhook node, giữ chế độ Respond to Webhook và cho phép module `crypto` trong Code node. Với task runner riêng, cấu hình module trên runner. Runtime được phê duyệt cần cấp quyền đọc đúng các biến dành cho workflow này. [Raw Webhook body](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/) · [Binary buffer](https://docs.n8n.io/build/code-in-n8n/cookbook/code-node/get-the-binary-data-buffer.md) · [Module Code node](https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/configuration-examples/enable-modules-in-code-node.md)
3. Từ secret store của n8n QA, cung cấp `DOUBLET_N8N_HMAC_SECRET`, `DOUBLET_N8N_CALLBACK_URL` trỏ tới endpoint service bên trên, và `DOUBLET_TELEGRAM_CHAT_ID` của chat thử. Chọn Telegram credential đã được phê duyệt trong node **Send Telegram Notification**. Bot Token chỉ lưu trong Telegram credential. Template tắt lưu execution payload và retry tự động ở Telegram node. [Telegram Bot API](https://core.telegram.org/bots/api#making-requests)
4. Kích hoạt workflow đã cấu hình. Trong **Settings → Integrations → n8n**, dùng production Webhook URL của QA, mode **HMAC-SHA256**, cùng secret, chọn trigger và **Test Connection**. HTTP 200/`ready` chỉ xác nhận webhook handshake. Chạy checklist riêng để xác nhận Telegram.

QA này chỉ có mock loopback. Trạng thái runtime thật và hướng dẫn manual nằm trong [B21 review](../reviews/B21_REVIEW.md).
