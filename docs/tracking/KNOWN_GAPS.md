# Known Gaps

[← Documentation Index](../INDEX.md) · [Feature Status](FEATURE_STATUS.md) · [Dependency Map](../architecture/DEPENDENCY_MAP.md) · [Workflow Gaps](WORKFLOW_GAPS.md)

| Gap | Source finding | Required completion/evidence |
| --- | --- | --- |
| Identity mapping/duplicate | Zalo T01 (PR #40), WooCommerce (PR #47), Email inbound (PR #51/#58) có identity matching & Needs Review theo từng kênh; email/phone nội bộ mới chỉ cảnh báo | Approved multi-source match rules, unified ambiguous queue và merge workflow (`EXT-04`). |
| Contact↔many Company | Single `Contact.company` | Explicit relationship/role model; preserve primary company (deferred post-freeze). |
| Email Contact Center Inbox | PR #51/#58 (`26097c4`) đã có Email Inbox (`All`/`Linked`/`Needs Review`), compose/reply/link, `SCP-07 LIVE` PASS, `QUO-00001` gửi PDF PASS | Đối chiếu `QUO-00001` reply trên DB, xác nhận UI nút Test Connection (`EmailActionDialog.vue`), hoàn tất `FINALIZE` B16; `EXT-22`/`CC-06` giữ `BLOCKED`. |
| Zalo LIVE | MOCK only (`B19` kiểm tra 07/12 `LIVE BLOCKED` thiếu App ID/Secret/OA token) | Provider credentials, signature, token renewal, outbound status and live test. |
| Conversation lifecycle acceptance | B05 PR #45 (`FINALIZED · ACCEPTED`, Manual 8/8 + F04 2/2 PASS), B03 PR #46 (`H01–H06` PASS) và T01 hoàn tất MOCK lifecycle | Còn OA LIVE (`B19`), full queue/SLA acceptance (`B17`) và browser role matrix đồng bộ trên `main`. |
| Contact Center SLA | Có first-response/waiting metrics và Needs reply; chưa có threshold config/filter/cảnh báo quá SLA | Chốt SLA theo channel/team, timezone/unknown semantics và acceptance (`B17` `BLOCKED_SPEC`). |
| Contact Center channel/team scope | Assignee/manager record scope có (B05 PR #45); chưa có cấu hình channel/team membership | Mô hình cấu hình, quyền quản trị và regression cross-team (`B17` `BLOCKED_SPEC`). |
| Multi-channel integration log | Có log/idempotency từng kênh: Zalo Conversation Event, WooCommerce Log/Resolution (PR #47/#59), n8n Log/Unique Key/Retry (PR #52/#53); inbound Zalo cùng ID chưa so content/timestamp | Chốt payload-conflict policy, execution log đa kênh hợp nhất, DLQ/replay cho Email/Zalo. |
| PBX/SIP | Generic Call ingestion/internal queue only (`B04` PR #43 & `B03` PR #46 `FINALIZED` phạm vi nội bộ/DEMO) | Vendor adapter and real inbound/outbound/recording tests (`B20` Future `SCP-12`). |
| Call customer context | Call reference allowlist chỉ Lead/Contact; không có customer type, participant role, Company/Deal context | Chốt model và migration/API/UI/permission; không mở Dynamic Link cho mọi DocType. |
| WooCommerce | PR #47 (`ea1832b`) + PR #59 (`bc3dae2`) đã merge: webhook/REST catalog/media/order sync, 75/75 backend, 19/19 frontend, E2E `ORD-00002` trên `doublet.localhost` PASS | Hoàn tất `B12_REVIEW.md` và manual smoke đầy đủ 5 nhóm (`Link/Keep Separate` UI, secret rotation, repeat catalog/image). |
| Webhook/n8n/Telegram | PR #50, #52, #53, #55 đã merge: HMAC, Scoring + AI Copilot + Telegram alert (`B21_REVIEW.md` 08/12 `ACCEPTED / FINALIZED`, `test_n8n` 14/14, LIVE E2E 5 ca PASS) | Migrate & manual browser kiểm tra `workflow_url` của PR #55 (`N8nSettings.vue`), kiểm import standalone `b21-telegram.workflow.json` nếu tách luồng. |
| AI Business Insights | `R3-04` AI Sales Copilot trong n8n đã merge (PR #53 `6707e36`); `REP-13` AI diễn giải báo cáo (`B13` mở rộng) vẫn chỉ có evidence worktree lịch sử ngoài `main` | Merge-reviewed source cho `REP-13`, migration, live provider/budget và grounded KPI acceptance. |
| Record-level CRM permission | PR #42 (`permissions.py` owner/business-owner/share), PR #60 (`DoubleT Campaign` read-only Sales User), B04/B03/B16 role checks đã có | Chốt/test UI role matrix toàn CRM/Sales/Reports trên `main`, Custom DocPerm và team hierarchy (`EXT-27`, `B11`). |
| Standalone install | `pyproject` has no Frappe CRM/ERPNext dependency, but inherited `crm.*`/`crm.fcrm.*`/optional ERPNext references remain in frontend | Clean site with only Frappe + DoubleT (`QA2`); remove/gate runtime-breaking inherited calls. |
| Localization | translation boot exists, UI mixed English/Vietnamese | Confirm language scope and browser/PDF verification (`QA4 + B22`). |
| Team/report attribution | no Deal team schema; Email/Zalo employee attribution incomplete | Keep unknown/unavailable explicit or add approved model. |

## Gaps đã giải quyết trên main (tới PR #60)

- **Customer 360 & Customer Quote/Order history:** Đã giải quyết qua B03 PR #54 (`ec9e686`, `B03_REVIEW.md` 09/12 `FINALIZED / ACCEPTED`: `history.py`, `CustomerHistoryOverview.vue`, `CustomerTimelinePanel.vue`, `RecordEmailInbox.vue`, cô lập Deal A/B, Manual Browser desktop & `360×844` PASS) và `ContactOrders.vue` (B12 PR #47).
- **Chat realtime (MOCK):** Đã giải quyết qua B05 PR #45 (`4c9dd23`, `B05_REVIEW.md` 03/12 `FINALIZED · ACCEPTED`: after-commit Socket.IO, dedupe, reconnect/fallback, transfer/revoke, Manual 8/8 + F04 2/2 PASS); phần OA LIVE giữ tách ở `B19`.
- **Campaign & UTM Tracking (`X-01`):** Đã giải quyết qua B06 PR #60 (`6b1d3af`, `B06_REVIEW.md` 10/12 `FINALIZED`: backend 55/55, frontend 19/19, Manual Chrome 100% & `390px` PASS 4/4).

Chi tiết ưu tiên, checklist mapping và proposed IDs nằm tại [WORKFLOW_GAPS](WORKFLOW_GAPS.md).

## Checklist IDs chưa có implementation contract phù hợp

Các ID gồm `EXT-24`, `EXT-29`, `EXT-02`–`EXT-04`, `EXT-17`, `EXT-18`, `EXT-30`, `EXT-34`, `CC-04`, `CC-05`, `CC-07`–`CC-09`, `NEW-01` và phần automatic của `NEW-02` (cộng `EXT-22`, `CC-06` đang `BLOCKED`/hoãn theo `B16_REVIEW.md`). Source reference trong checklist ở các mục này chỉ là điểm tích hợp dự kiến, không phải bằng chứng triển khai. `NEW-03` đã có hàng chờ riêng từng kênh (Zalo/Email/WooCommerce), nhưng unified multi-channel queue vẫn là gap.

## Nội dung chưa thể xác minh trên main (`26097c4`)

- Full regression, browser role matrix và manual Chrome `100%` / `360px` cho bản hợp nhất sau PR #55–#60 (đặc biệt B02b Round 3/3b `NOT RUN`, PR #55 `workflow_url` migrate/browser, B12 5 nhóm manual smoke).
- `R2-04 LIVE` reply `QUO-00001` đối chiếu DB (`B16_REVIEW.md` đang FAIL).
- Custom DocPerm và dữ liệu site thực tế ngoài source default.
- Zalo OA LIVE (`B19`), PBX/SIP LIVE (`B20`), AI Reports (`REP-13` / `B13` mở rộng).
- Clean installation chỉ có Frappe + DoubleT CRM (`QA2`).
