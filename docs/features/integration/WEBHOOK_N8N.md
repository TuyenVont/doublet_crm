# Webhook & n8n Integration Platform

[← integration index](README.md) · [Documentation Index](../../INDEX.md) · [Feature Status](../../tracking/FEATURE_STATUS.md)

## Feature IDs

<a id="feature-r2-06"></a>
- `R2-06` — Nguồn dữ liệu, sự kiện lặp và lịch sử đồng bộ
<a id="feature-r3-01"></a>
- `R3-01` — Workflow n8n chạy trên DoubleT
<a id="feature-r3-05"></a>
- `R3-05` — Custom app cấu hình và giám sát Webhook

## Mục đích nghiệp vụ

Nguồn dữ liệu, sự kiện lặp và lịch sử đồng bộ; Workflow n8n chạy trên DoubleT; Custom app cấu hình và giám sát Webhook. Mục này được quản lý cùng nhau vì dùng chung entity, lifecycle hoặc integration boundary.

## Chức năng chi tiết

| ID | Tính năng/việc | Hạng mục | Ưu tiên | Căn cứ và hiện trạng | Nguồn yêu cầu |
| --- | --- | --- | --- | --- | --- |
| R2-06 | Nguồn dữ liệu, sự kiện lặp và lịch sử đồng bộ | R2 · Tích hợp chung | P0 | Zalo MOCK có deterministic Conversation/Message identity, Conversation Event, `request_id` + request hash cho thao tác và duplicate handling. Đây là audit/idempotency cục bộ của kênh; chưa có execution log đa kênh, retry/DLQ chung. | BA FR-31–32 · Tài liệu Webhook |
| R3-01 | Workflow n8n chạy trên DoubleT | R3 · n8n | P0 | B21 có versioned Lead event, HMAC và workflow JSON. Runtime n8n thật đang BLOCKED. | BA SCP-08, SM-06 · CHECKLIST #29–30 |
| R3-05 | Custom app cấu hình và giám sát Webhook | R3 · Webhook | P1 | Tài liệu kỹ thuật mô tả app riêng gồm cấu hình, retry, log/monitoring, quản trị và test. Mức bắt buộc của toàn bộ app cần đối chiếu phạm vi BA/đề cương. | Tài liệu Webhook · BA QD-02/QD-06 |

## Data Model

Target/source IDs, signed request/event envelope, idempotency key và execution/audit record; business entity vẫn là source of truth.

Xem [Data Model](../../architecture/DATA_MODEL.md) và [Data Ownership](../../architecture/DATA_OWNERSHIP.md).

## Business Rules

Với Zalo MOCK, Conversation dùng identity `source + oa_id + external_user_id`; Message dùng `source + oa_id + external_message_id`. Workflow action dùng `conversation + request_id` và request hash: retry cùng payload trả duplicate, còn cùng request ID với action payload khác bị từ chối. Mock reply cũng từ chối cùng request ID với nội dung khác. Inbound duplicate chỉ đối chiếu Conversation/direction; cùng sender + message ID nhưng content/timestamp khác vẫn được coi là duplicate và là gap cần chốt trước LIVE. Contract này được quản lý chi tiết tại [Contact Center Inbox](../contact-center/INBOX.md#business-rules).

Execution log đa kênh, signed webhook, retry/DLQ và monitoring vẫn là target của platform n8n/Webhook, không được suy ra từ Conversation Event.

**R3-01/R3-05 target/gate 05/12:** [B21](../../batches/B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md)/Thư sở hữu n8n/Telegram, B08b/Tuyền sở hữu CRM scoring/Task và tích hợp API CRM; checkpoint R3-04 AI trong B21 đã duyệt. Workflow scoring/Task/Telegram cần signed event, scoped API, idempotency, log/retry/loop guard theo [WF-10](../../workflows/WF_10_N8N_AUTOMATION.md). Event schema/version, endpoint/credential QA, retention và file/API list còn chờ xác minh; không suy ra LIVE từ Zalo MOCK hoặc checklist #29–30.

## Workflow và State Transitions

Authenticate/verify → deduplicate → map identity → upsert/action → log/retry/DLQ.

Chi tiết end-to-end nằm ở mục Related Workflows; state không được suy ra từ nhãn UI nếu controller/schema quy định khác.

## Permissions

Least-privilege integration principal, protected secrets, signature và action-level backend checks.

Contract chung: [Permission Model](../../architecture/PERMISSION_MODEL.md).

## Source Mapping

| ID | Source reference | Bằng chứng mới trong checklist |
| --- | --- | --- |
| R2-06 | `doublet_crm/zalo_workflow.py`; `doublet_crm/zalo_oa.py`; `DoubleT Conversation Event`; `test_zalo_inbox.py` | Source verified cho event/idempotency Zalo MOCK; test exists nhưng không chạy lại. Chưa có sync log đa kênh. |
| R3-01 | `api/n8n.py`, Lead hooks và workflow JSON | Signed webhook/schema v1 và replay được kiểm với mock loopback. [B21 review](../../reviews/B21_REVIEW.md) |
| R3-05 | DoubleT n8n Settings/Log, `N8nSettings.vue` | System Manager, log, Retry giữ key, redaction và role 403 có evidence trên QA cô lập. Field tùy chọn `workflow_url` (`Data`, `http://`/`https://`) cho phép lưu link canvas n8n để mở nhanh từ `N8nSettings.vue`. [B21 review](../../reviews/B21_REVIEW.md) |

## Upstream Dependencies

- External provider và integration configuration.
- [Deal Automation](../automation/DEAL_AUTOMATION.md)
- [External Channels](EXTERNAL_CHANNELS.md)

## Downstream Impact

- Customer/Lead/Order, notification và automation.
- Thay đổi schema/state/permission phải kiểm các consumer trong [Dependency Map](../../architecture/DEPENDENCY_MAP.md).

## Related Workflows

- [WF 10 N8N AUTOMATION](../../workflows/WF_10_N8N_AUTOMATION.md)

## Implementation Status

| ID | Checklist assessment | Checklist progress | Baseline/source finding |
| --- | --- | --- | --- |
| R2-06 | Có một phần | Cần làm | Có audit/idempotency cho Conversation actions và inbound/message identity; thiếu integration execution log, error trace/replay/retry chung đa kênh. |
| R3-01 | Có workflow JSON B21 | Chờ review và runtime LIVE | [Contract](../../integrations/B21_TELEGRAM_CONTRACT.md) |
| R3-05 | Có checkpoint log/retry B21 | Chờ review/manual | [B21 review](../../reviews/B21_REVIEW.md) |

## Acceptance Criteria

1. Backend permission đúng theo role, record và field; không dựa vào frontend gating.
2. Happy path, validation/negative path và duplicate/retry path liên quan có bằng chứng trên exact baseline.
3. Dữ liệu liên kết/snapshot và downstream projection nhất quán.
4. Bằng chứng ghi rõ commit, site, role và loại kiểm tra.

| ID | Tiêu chí riêng theo checklist |
| --- | --- |
| R2-06 | Có ID nguồn, kết quả xử lý mỗi sự kiện, replay có kiểm soát và log dễ truy khi lỗi. Đối chiếu tài liệu webhook theo phạm vi được chốt. |
| R3-01 | Tìm flow cũ, nối site đích, chạy một sự kiện đã chốt. Lưu trigger, đầu vào, đầu ra và kết quả khi nhận lại sự kiện. |
| R3-05 | Xác nhận với nhóm/giảng viên phần nào phải trình diễn. Trước mắt truy vết một luồng event → n8n có log lỗi và quyền cấu hình. |

## Known Limitations

- **R2-06:** `DoubleT Conversation Event` không phải integration log đa kênh; nó chỉ audit workflow của một Conversation. Inbound duplicate chưa so sánh content/timestamp khi identity giữ nguyên. Chưa có signed dispatch, provider result, retry schedule, DLQ hoặc replay console chung.
- **R3-01:** QA chưa có n8n/Telegram được phép thử thật. [Workflow và giới hạn runtime](../../integrations/B21_TELEGRAM_CONTRACT.md)
- **R3-05:** Tài liệu kỹ thuật mô tả app riêng gồm cấu hình, retry, log/monitoring, quản trị và test. Mức bắt buộc của toàn bộ app cần đối chiếu phạm vi BA/đề cương.

Không tự nâng trạng thái checklist hoặc acceptance khi chưa có bằng chứng tương ứng.
