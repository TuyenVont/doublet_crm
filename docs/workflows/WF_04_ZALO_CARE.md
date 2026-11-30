# WF-04 — Tiếp nhận và chăm sóc qua Zalo OA

[← Danh sách workflow](README.md) · [Feature 1](../features/contact-center/INBOX.md) · [Feature 2](../features/crm/IDENTITY_DUPLICATES.md)

- **Scenario/Actors:** authenticated MOCK inbound caller, Sales Manager/System Manager, assigned Sales User.
- **Preconditions/Input/Output:** synthetic OA/user/message IDs and timezone-aware timestamp; output deterministic Conversation/Message, workflow Event và automatic/reused Lead/Contact link khi identity hợp lệ.
- **Modules/permissions:** M09/M02; Manager assign/transfer/link/create Lead, Sales chỉ thấy assigned thread và phải Accept trước reply; record read required.
- **Exceptions/result:** inbound replay cùng identity trả duplicate; cùng message ID nhưng khác sender/direction bị từ chối, còn content/timestamp đổi trên cùng identity chưa được so sánh. Workflow request ID với action payload khác bị từ chối; stale version bị từ chối; transfer/relink cần reason; inbound mới hơn `resolved_at` reopen Waiting. Shared Inbox/record history remains one source.
- **Realtime AS-IS/GAP:** inbound không tự xuất hiện; không có Zalo publish/subscription/poll. Target permission-safe event + refetch/merge được định nghĩa ở [BF-RT-01](../architecture/BUSINESS_FLOW_CONTRACT.md#bf-rt-01--inbound-chat--inboxthread-realtime).
- **Identity AS-IS:** T01 dùng `source + oa_id + external_user_id` làm durable identity trên Conversation. Link hiện có được tái sử dụng; identity mới tạo Lead `Zalo OA/NEW`; conflict hoặc thiếu identity không tự gắn. Manual relink ghi Confirmed/audit.
- **Status:** MOCK identity workflow implemented; T01 focused backend 20/20 PASS, frontend focused 1/1 PASS, concurrency và browser Inbox → Lead PASS trên `baseline-qa-v2.localhost`. Realtime target và LIVE webhook/outbound chưa implemented/verified.

```mermaid
sequenceDiagram
  participant OA as Zalo MOCK
  participant I as Inbound API
  participant Q as Inbox Queue
  actor M as Manager
  actor S as Sales assignee
  OA->>I: message(external ids)
  I->>Q: lock/upsert Conversation + Message + identity
  Note over I,Q: AS-IS requires refresh/local reload
  M->>Q: assign/transfer + confirm/relink customer when needed
  S->>Q: accept, MOCK reply, resolve
  OA->>I: newer inbound
  I->>Q: reopen to Waiting
```
