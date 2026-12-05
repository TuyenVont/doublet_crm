# Known Gaps

[← Documentation Index](../INDEX.md) · [Feature Status](FEATURE_STATUS.md) · [Dependency Map](../architecture/DEPENDENCY_MAP.md) · [Workflow Gaps](WORKFLOW_GAPS.md)

| Gap | Source finding | Required completion/evidence |
| --- | --- | --- |
| Customer 360 | Record Activities exist; no unified all-channel customer page | One permission-scoped view with Lead/Deal/Quote/Order/Email/Zalo/Call completeness states. |
| Identity mapping/duplicate | T01 có durable Zalo MOCK tuple, auto Lead, Conflict/Confirmed state và audit; email/phone mới chỉ cảnh báo | Approved multi-source match rules, unified ambiguous queue và merge workflow. |
| Contact↔many Company | Single `Contact.company` | Explicit relationship/role model; preserve primary company. |
| Customer Quote/Order history | Deal quote tab; customer-wide history incomplete | Contact/Company tabs with authorized filter/link. |
| Email Contact Center Inbox | Communication tabs exist; Inbox is Zalo-only | All/linked/unlinked queue, reply/create/link Lead. |
| Zalo LIVE | MOCK only | Provider credentials, signature, token renewal, outbound status and live test. |
| Chat realtime | Frappe socket exists globally, nhưng Zalo không publish/subscribe/poll; refresh thủ công/local | Permission-safe after-commit event, scoped refetch, reconnect/focus fallback và merge-dedupe acceptance. |
| Conversation lifecycle acceptance | T01 đã chạy focused identity tests, migration, build, concurrency và Administrator browser MOCK trên f5caa6c9 | Còn Sales User role browser matrix, lifecycle/transfer matrix đầy đủ và OA LIVE. |
| Contact Center SLA | Có first-response/waiting metrics và Needs reply; chưa có threshold config/filter/cảnh báo quá SLA | Chốt SLA theo channel/team, timezone/unknown semantics và acceptance. |
| Contact Center channel/team scope | Assignee/manager record scope có; chưa có cấu hình channel/team membership | Mô hình cấu hình, quyền quản trị và regression cross-team. |
| Multi-channel integration log | Conversation Event audit Zalo actions; inbound same-identity duplicate chưa so content/timestamp; không có execution log chung | Chốt payload-conflict policy, signed event, provider result, retry/DLQ/replay và monitoring cho từng integration. |
| PBX/SIP | Generic Call ingestion/internal queue only | Vendor adapter and real inbound/outbound/recording tests. |
| Call customer context | Call reference allowlist chỉ Lead/Contact; không có customer type, participant role, Company/Deal context | Chốt model và migration/API/UI/permission; không mở Dynamic Link cho mọi DocType. |
| WooCommerce | No verified integration code | Direction, identity/SKU conflict, retry/log and provider test. |
| Webhook/n8n/Telegram | No platform/workflow export | Signed dispatch, action scope, execution log and replay. |
| AI Business Insights | REP-13 unmerged historical evidence only | Merge-reviewed source, migration, live provider and grounded KPI acceptance. |
| Record-level CRM permission | Hooks only for Calls/Conversation/Task/Appointment | Decide/enforce Lead/Deal/Contact/Company owner/team scope; test Custom DocPerm. |
| Standalone install | `pyproject` has no Frappe CRM/ERPNext dependency, but inherited `crm.*`/`crm.fcrm.*`/optional ERPNext references remain in frontend | Clean site with only Frappe + DoubleT; remove/gate runtime-breaking inherited calls. |
| Localization | translation boot exists, UI mixed English/Vietnamese | Confirm language scope and browser/PDF verification. |
| Team/report attribution | no Deal team schema; Email/Zalo employee attribution incomplete | Keep unknown/unavailable explicit or add approved model. |

Owner duyệt 05/12: B16 Inbox/Incoming checkpoint độc lập và email identity dựa trên địa chỉ chuẩn hóa, đáng tin cậy; Email projection B03 tích hợp sau shared contract. Rule owner fallback cụ thể và mailbox QA vẫn pending. Không dùng Zalo identity tuple làm email match. Xem [B16](../batches/B16_EMAIL_INBOX_QUICK_REPLIES.md) và [SPEC_GAPS](../batches/SPEC_GAPS.md). B08b scoring MVP và R3-04 checkpoint B21 đã duyệt về scope; event contract, credential/QA và runtime evidence vẫn thiếu. Các AS-IS trong bảng không tự thay đổi.

Chi tiết ưu tiên, checklist mapping và proposed IDs nằm tại [WORKFLOW_GAPS](WORKFLOW_GAPS.md).

## Checklist IDs chưa có implementation contract phù hợp

Các ID gồm `R2-05`, `R3-01`–`R3-05`, `EXT-24`, `EXT-29`, `EXT-02`–`EXT-04`, `EXT-17`, `EXT-18`, `EXT-30`, `EXT-34`, `EXT-22`, `CC-01`, `CC-04`–`CC-09`, `NEW-01` và phần automatic của `NEW-02`. Source reference trong checklist ở các mục này chỉ là điểm tích hợp dự kiến, không phải bằng chứng triển khai. `NEW-03` không còn trong nhóm này vì Zalo Create/Link Lead/Contact đã có một phần source; unified multi-channel queue vẫn là gap.

## Nội dung chưa thể xác minh trong task tài liệu

- Runtime test/build/migration/browser trên exact baseline.
- Custom DocPerm và dữ liệu site thực tế ngoài source default.
- Live SMTP delivery, Zalo OA, PBX/SIP, WooCommerce, n8n, Telegram và AI provider.
- Clean installation chỉ có Frappe + DoubleT CRM.
