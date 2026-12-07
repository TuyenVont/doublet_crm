# WF-10 — CRM Event → Webhook → n8n → Action → Execution Log

[← Danh sách workflow](README.md) · [Feature 1](../features/integration/WEBHOOK_N8N.md) · [Feature 2](../features/automation/DEAL_AUTOMATION.md)

- **Scenario/Actors:** CRM publisher, signed webhook, n8n, target action API, administrator.
- **Preconditions/Input/Output:** event schema/version, endpoint secret, idempotency key and retry policy; output action result/execution log.
- **Modules/permissions:** M12 with target module; no broad integration Administrator token.
- **Exceptions/result:** timeout, signature fail, duplicate, action failure or feedback loop must be observable and replayable safely.
- **Status:** Target architecture; workflow exports/log platform not present in baseline.

```mermaid
sequenceDiagram
  participant CRM
  participant H as Webhook dispatcher
  participant N as n8n
  participant API as DoubleT action API
  participant L as Execution Log
  CRM->>H: event + idempotency key
  H->>N: signed request
  N->>API: scoped action
  API-->>N: result
  N-->>H: completion/failure
  H->>L: attempt, result, retry state
```

## Scope ưu tiên 05/12 — target, chưa phải workflow LIVE

B08b/Tuyền sở hữu scoring/Task và API CRM; owner duyệt 0–100 (email 20, phone 20, nhu cầu 30, inbound 30), ngưỡng mặc định 60 cấu hình được. B21/Thư sở hữu workflow n8n/Telegram, signed webhook, scoped action API, log/retry và loop guard. Ba luồng ưu tiên: Lead scoring → tạo/giao Task → Telegram. Chốt shared event/API contract và file/API list trước; checkpoint độc lập theo gate riêng, tích hợp/retest sau. Trigger, Task lifecycle/owner fallback, event schema/version/idempotency/auth, retry/retention, endpoint/credential QA còn cần xác minh; không hard-code credential. Evidence phân biệt MOCK/LIVE và ca lỗi/lặp. Owner đã duyệt checkpoint R3-04 AI Agent trong B21 (Tuyền nghiệp vụ AI, Thư workflow), B13 reporting mở rộng riêng; gợi ý từ CRM context tối thiểu đúng quyền, nhân viên duyệt trước gửi. Provider/model/key, budget, timeout, dữ liệu gửi/retention và LIVE QA còn pending; thiếu key chỉ mock/error. Không dùng AI Reporting nội bộ thay thế.

## B21 Lead event → Telegram

| Source | Trigger | Destination | Context | Validation | Persistence |
| --- | --- | --- | --- | --- | --- |
| DoubleT Lead | Create hoặc update có thay đổi; enqueue sau commit | n8n Webhook | Schema v1, Lead ID, revision, nguồn/trạng thái, owner, điểm nếu có và CRM deep link | Secret header tương thích hoặc HMAC-SHA256 trên raw body, key duy nhất theo revision | Một DoubleT n8n Log chứa snapshot bất biến cho mỗi event. |
| n8n | Xác thực event và claim thành công | Telegram QA bot/chat | Bản tin text và deep link | Callback có HMAC, khóa dòng log trước gửi, không retry tự động khi chưa rõ delivery | Callback xác nhận hoặc giải phóng claim với cùng token. Retry dùng cùng log/key/snapshot. |

[Contract, callback và chỉ dẫn import](../integrations/B21_TELEGRAM_CONTRACT.md) · [B21 mock/live evidence](../reviews/B21_REVIEW.md)
