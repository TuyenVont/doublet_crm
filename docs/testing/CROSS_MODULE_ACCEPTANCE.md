# Cross-module End-to-End Acceptance

[← Testing index](README.md) · [Business Flow Contract](../architecture/BUSINESS_FLOW_CONTRACT.md) · [Workflow Gaps](../tracking/WORKFLOW_GAPS.md)

Tất cả scenario dưới đây là test specification. Không scenario nào được coi PASS nếu thiếu commit/site/role/command hoặc browser evidence trên exact baseline.

## Customer identity and conversion

| ID | Scenario | Expected result |
| --- | --- | --- |
| ID-01 | Khách cá nhân mới: inbound đủ identity → Lead → convert | Một Lead, một Contact; một Deal nếu chọn tạo Deal, nếu không `converted_deal` rỗng. Conversation vẫn truy được cùng Message; converted links mở đúng hồ sơ. Automatic Lead đã có cho Zalo MOCK; full conversion E2E vẫn kiểm riêng. |
| ID-02 | Khách doanh nghiệp: Lead Company với Contact đại diện | Company/Contact/Deal đúng quan hệ; không tự chọn Contact khi nhiều ứng viên; mở lại giữ context. |
| ID-03 | Khách quay lại nhắn từ external identity đã map | Link hồ sơ hiện có; không tạo Lead/Contact trùng; lịch sử cũ và mới còn provenance. |
| ID-04 | Hai Contact/Lead cùng phone/external identity | Không auto-link; đưa ra xác nhận/queue; không lộ record bị hạn chế. |
| ID-05 | Convert hoặc inbound retry | Replay inbound không nhân đôi Message/Lead. Convert lần hai bị từ chối hoặc không tạo thêm record theo contract hiện hành; giữ đúng converted links. |
| ID-06 | Sales User không có quyền destination | Backend từ chối; không tạo record một phần; Inbox không lộ label/ID. |

### T01 evidence — baseline `f5caa6c9`, QA 2026-11-30

| ID | Kết quả trong phạm vi T01 | Bằng chứng |
| --- | --- | --- |
| ID-01 | PASS phần inbound → Lead; NOT RUN full conversion UI | Administrator/MOCK: browser Inbox → Lead `pvmr4654hf`; Lead `Zalo OA Customer`, source `Zalo OA`, status `NEW`. |
| ID-02 | NOT RUN | Company conversion ngoài phạm vi T01. |
| ID-03 | PASS | Focused tests giữ link hiện có và converted Contact projection; không tạo Lead mới. |
| ID-04 | PASS phần conflict guard | Focused test gắn đồng thời Lead/Contact, resolver đặt `Conflict`, không auto-link/tạo Lead; unified queue vẫn là gap. |
| ID-05 | PASS phần inbound concurrency/retry | Hai `bench execute` độc lập tạo 1 Conversation, 1 Lead, 2 Message; retry trả `duplicate: true`; OA khác được tách trong focused test. |
| ID-06 | PASS backend rollback; role browser NOT RUN | Permission mock từ chối Lead create và xác minh không tăng Conversation/Message/Lead; endpoint vẫn yêu cầu Administrator/System Manager. |

### B01 evidence — baseline tree `e3dfdcec`, QA 2026-12-01

| ID | Kết quả trong phạm vi B01 | Bằng chứng |
| --- | --- | --- |
| ID-01 | PASS backend/frontend focused; browser NOT RUN | Personal Contact-only và optional Deal PASS; converted Contact navigation có focused frontend test. Conversation continuity kế thừa T01 regression 7/7 + 13/13. |
| ID-02 | PASS backend focused; browser NOT RUN | Company + representative Contact + optional Deal, company attachment và mismatch rollback nằm trong 15/15 Lead conversion tests. |
| ID-03 | PASS regression phần durable Zalo identity; browser NOT RUN | T01 message/inbox suites PASS lại vì permission/conversion source liên quan thay đổi. |
| ID-04 | PASS exact duplicate/conflict guard; unified queue ngoài scope | Exact Contact email/phone và Company name buộc chọn hồ sơ hiện có; lỗi không lộ record ID. |
| ID-05 | PASS automated | Lead row lock/reconversion guard và T01 inbound retry/concurrency regression bảo toàn một customer chain. |
| ID-06 | PASS backend; browser role matrix NOT RUN | Create-permission failure rollback; Sales User own-scope/cross-user denial và Sales Manager conversion PASS. |

`NAV-01`, `NAV-02` và `HIST-03` có source/focused coverage nhưng persistence qua thao tác trình duyệt vẫn **NOT RUN — pending manual verification**. Thực hiện theo [B01 manual browser guide](B01_CUSTOMER_LIFECYCLE_MANUAL.md).

## Realtime and duplicate inbound

| ID | Scenario | Expected result |
| --- | --- | --- |
| RT-01 | MOCK inbound khi Inbox đang mở | TO-BE: list và active thread tự cập nhật; AS-IS cần Refresh và phải được báo là GAP. |
| RT-02 | Cùng event phát hai lần | Một Message; list/thread không render trùng. |
| RT-03 | Event tới trong lúc load older history | Merge theo stable ID, giữ thứ tự và scroll; không mất/trùng row. |
| RT-04 | Socket reconnect hoặc tab regain focus | Refetch permission-scoped delta/state; không append lại toàn bộ. |
| RT-05 | Thread được transfer khi Sales User đang mở | User cũ mất access sau refetch/event; nội dung nhạy cảm bị đóng, không tiếp tục nhận preview. |
| RT-06 | Zalo LIVE chưa cấu hình | MOCK realtime (nếu có) vẫn mang nhãn MOCK; không tuyên bố provider delivery. |

### RT-03 · Manual bổ sung trên QA

1. Phiên A là Administrator gửi MOCK, phiên B là Sales 1 đang mở cuộc trò chuyện MOCK có nút **Load older messages**. Dùng một hội thoại khác mà Sales 1 cũng đọc được cho lượt đổi hội thoại.
2. Làm chậm mạng ở phiên B, bấm **Load older messages** trong hội thoại A và đợi Network báo request lịch sử đang pending. Từ phiên A gửi một tin có dấu hiệu nhận biết và ID mới vào hội thoại A. Kỳ vọng trang lịch sử cũ về đầy đủ, tin mới xuất hiện đúng một lần và hội thoại A giữ nguyên.
3. Lặp với ID mới. Khi request của hội thoại A còn pending, chuyển phiên B sang hội thoại B. Kỳ vọng B giữ nguyên, không xuất hiện dòng của A. Mở lại A và kiểm đủ các tin đã gửi, mỗi tin một lần.

Ghi kết quả riêng cho hai lượt. Dùng dữ liệu MOCK trên QA.

## Context-aware navigation

| ID | Scenario | Expected result |
| --- | --- | --- |
| NAV-01 | Inbox → linked Lead/Contact → quay lại Inbox | Route đúng record; conversation query giữ ID; không copy Message. |
| NAV-02 | Lead conversion → mở Contact/Company/Deal | Link đúng converted fields và quyền; reload không mất. |
| NAV-03 | Contact/Company → Create Deal | TO-BE prefill đúng customer; nhiều Contact thì hỏi chọn; AS-IS chưa có verified entry point. |
| NAV-04 | Lead/Deal → Quotation | Customer/items/price context prefill; multiple Deals yêu cầu chọn; Save giữ source link/snapshot. |
| NAV-05 | Accepted Quotation → Order | Một Order; Draft/Sent/Rejected không tạo Order mới; concurrent retry trả cùng Order nếu có quyền đọc. Order đã có vẫn mở được khi source không còn Accepted hoặc caller không có quyền tạo Order mới. |
| NAV-06 | Customer record → Task/Note/Appointment | Exact Dynamic Link được prefill/persist; reload hiện trong đúng record, không record khác. |

## Sales lifecycle

| ID | Scenario | Expected result |
| --- | --- | --- |
| SALE-01 | Qualified Lead chưa convert tạo Quote | Hướng dẫn convert; không insert Quote/Deal ngầm. |
| SALE-02 | Converted Lead có một/nhiều Deal | Một Deal dùng trực tiếp; nhiều Deal hỏi chọn; restricted Deal không lộ. |
| SALE-03 | Deal Personal/Company tạo Quote | Customer consistency và Contact–Company validation; prices là current suggestion. |
| SALE-04 | Đổi Catalog price sau khi lưu Quote | Saved Quotation snapshot không đổi. |
| SALE-05 | Accepted Quote tạo Order | Order copy chính xác customer/items/totals. |
| SALE-06 | Hai request tạo Order đồng thời | Unique quotation + row lock để chỉ một Order. |
| SALE-07 | Thử Draft/Sent/Rejected | Không tạo Order mới khi chưa có Order liên kết; nếu đã có, trả đúng Order có quyền đọc. |

## Call context and follow-up

| ID | Scenario | Expected result |
| --- | --- | --- |
| CALL-01 | Unique phone match Lead/Contact | Call auto-link đúng allowed type; participant number vẫn giữ. |
| CALL-02 | Nhiều phone match hoặc Company-only | Không auto-link; handler chọn Lead/Contact. Company/Deal direct link là decision/GAP. |
| CALL-03 | Missed Call tạo callback hai lần | Một Task với `callback_call_log`; link customer và due date đúng. |
| CALL-04 | Relink Call có callback | Chỉ qua Contact Center; Task reference đổi cùng transaction/audit; denied user bị chặn. |
| CALL-05 | DEMO AI | Không queue/provider; review rồi lưu đúng một Note. |
| CALL-06 | LIVE AI | Private recording/config/provider và permission recheck; lỗi hiển thị riêng. |
| CALL-07 | Relink sau khi đã có Note | Note giữ provenance/source customer ban đầu; UI yêu cầu review trước khi ghi đè context. |

## Customer history continuity

| ID | Scenario | Expected result |
| --- | --- | --- |
| HIST-01 | Một customer có Chat/Email/Call/Task/Note/Appointment | Mỗi row truy tới source of truth; restricted source là unavailable/unknown, không phải zero. |
| HIST-02 | Hai Deal cùng Contact | Activity link Deal A không xuất hiện như activity Deal B; customer-level view phải ghi rõ scope. |
| HIST-03 | Lead converted | Conversation liên kết Lead vẫn hiện qua converted Contact/Company theo permission, không copy Message. |
| HIST-04 | Quotation/Order history | Customer view chỉ hiện readable records và đúng customer link; snapshot không bị reprice. |
| HIST-05 | Hai Sales User khác scope | Aggregate, list, detail, attachment và realtime event cùng population được phép. |

B16 đã cung cấp [contract exact Communication/thread và quyền](../features/contact-center/EMAIL_INBOX_CONTRACT.md) cho B03. HIST-01/02 có coverage backend với exact Lead/Contact/Deal scope và thread membership. HIST-05 có coverage API với Sales owner, Sales khác scope, Sales có quyền mailbox, Manager và Guest. Projection Email B03, browser matrix, attachment E2E và mailbox thật còn NOT RUN. [B16 review](../reviews/B16_REVIEW.md)

## Reports and Smart Insights

| ID | Scenario | Expected result |
| --- | --- | --- |
| REP-01 | Report aggregate → drill-down | Cùng permission-scoped dataset; link mở đúng Lead/Deal/Quote/Order/Call/Task/Appointment/Inbox. |
| REP-02 | Smart Insight source link | Mở exact source nếu còn quyền; stale/restricted alert không lộ. |
| REP-03 | Create follow-up hai lần/concurrently | Một active Task với supported reference và marker. |
| REP-04 | Unknown/restricted evidence | Không ép 0/healthy; REP-13 AI không được coi implemented từ evidence worktree ngoài baseline. |

## Evidence matrix cần ghi khi chạy

| Evidence | Bắt buộc |
| --- | --- |
| Baseline | Full commit SHA, branch và dirty-state note. |
| Backend | Command, site, role/user, PASS/FAIL counts. |
| Browser | Route, viewport, role, fixture IDs, screenshots/log nếu phù hợp. |
| Realtime | Hai sessions/users, reconnect/duplicate/load-more timing và permission transfer. |
| Integration | MOCK/DEMO hoặc LIVE ghi riêng; provider account/event/delivery evidence nếu LIVE. |
| Persistence | Reload/reopen query và exact source/destination IDs. |

## B21 signed webhook và Telegram

| Case | Acceptance |
| --- | --- |
| B21 AC-01 | Signature trên raw payload, schema v1, exact Lead link và status/source/owner/scoring. Test Connection chưa gửi Telegram. UI/API/log không trả auth secret. |
| B21 AC-02 | Hai replay cùng event và hai click Retry giữ cùng key/log. Hai claim đồng thời cho một kết quả gửi. Mất response sau gửi không tạo lần gửi mới. Kết quả provider mơ hồ giữ trạng thái đối soát. |
| B21 AC-03 | System Manager thao tác Settings/Test Connection/Logs/Retry; Sales User và Guest nhận 403 ở API quản trị. |
| B21 AC-04 | Import workflow trên n8n QA và gửi tới chat được phép; kiểm mock và LIVE riêng. Tuyền dùng contract cho scoring/action của B08b. |

[B21 evidence matrix](../reviews/B21_REVIEW.md) · [Contract và workflow](../integrations/B21_TELEGRAM_CONTRACT.md)
