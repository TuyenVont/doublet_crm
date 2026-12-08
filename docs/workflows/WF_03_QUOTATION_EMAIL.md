# WF-03 — Gửi/nhận Email và báo giá PDF

[← Danh sách workflow](README.md) · [Feature 1](../features/sales/QUOTATION.md) · [Feature 2](../features/contact-center/EMAIL.md)

- **Scenario/Actors:** Sales gửi PDF; mail worker/provider giao thư; inbound mail tạo Communication; Sales reply đúng thread.
- **Preconditions/Input/Output:** Quotation readable/writeable, approval hợp lệ, Email Account cấu hình; output private PDF/File, Communication, Email Queue.
- **Modules/permissions:** M06/M09/Frappe Email; read/write Quotation và attachment.
- **Exceptions/result:** missing recipient/account, queue/provider failure, duplicate click, inbound sai reference. Một click hợp lệ tạo đúng một delivery job/Communication theo contract.
- **History continuity:** Communication giữ exact Quotation/Deal/Lead reference; không merge email giữa hai Deal cùng customer. Xem [Customer history continuity](../architecture/BUSINESS_FLOW_CONTRACT.md#customer-history-continuity).
- **Status:** Source and historical test/live evidence exist; baseline live delivery/browser acceptance pending.

```mermaid
sequenceDiagram
  actor Sales
  participant Q as Quotation API
  participant C as Communication/Email Queue
  participant W as Worker/Mail server
  Sales->>Q: Send approved Quotation
  Q->>Q: validate permission + snapshot
  Q->>C: create mail + PDF attachment
  C->>W: queued delivery
  W-->>C: Sent/Failed
  W-->>C: inbound reply as Communication
  C-->>Sales: Emails tab/thread
```

## Email Inbox và projection B03

1. Mailbox CRM được phép nhận thư vào Frappe Communication. Hook sau commit đưa xử lý nhận diện vào worker `short`.
2. Worker lọc mail tự động, kiểm Message-ID và thread headers, rồi gắn exact CRM record, tạo một Lead nguồn Email hoặc đưa vào Needs Review.
3. Sales mở Inbox → Email hoặc màn hình chi tiết gọi projection exact record. API kiểm quyền hồ sơ hoặc hàng chờ. Reply nhận User, thread và Communication Received đúng scope, tạo Email Queue giữ header chuỗi.
4. QA mailbox thật cần kiểm một lần pull lại, QUO-00002, và hành vi Gmail/Outlook. Kết quả fixture về MIME/queue có trong [B16 review](../reviews/B16_REVIEW.md).

[Contract, mailbox và fallback owner](../features/contact-center/EMAIL_INBOX_CONTRACT.md) · [HIST-01/02/05](../testing/CROSS_MODULE_ACCEPTANCE.md#customer-history-continuity)

<a id="wf-04"></a>
