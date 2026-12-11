# DoubleT CRM — Batch Registry

Nguồn lịch hiện hành: [Master Checklist — KẾ HOẠCH 05–10.12](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=5122026#gid=5122026), snapshot đối chiếu 05/12; [CHẠY THEO BATCH](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=30112026#gid=30112026) giữ ID/owner và các dòng lịch sử. Lịch KẾ HOẠCH 30.11–15.12 là lịch sử, không phải mốc hiện hành. Owner approval 05/12 được ghi trong [SPEC_GAPS](SPEC_GAPS.md). Baseline tài liệu `ea1832bed921cf22b18750c9bbba6fc8d75ea13a` không phải baseline runtime cố định. Registry là lớp điều phối, không tự xác nhận batch READY.

[Source policy](SOURCE_POLICY.md) · [Spec gaps](SPEC_GAPS.md) · [Feature index](../tracking/FEATURE_INDEX.md) · [Team rollout & command acceptance](TEAM_ROLLOUT.md)

Không tự đặt mã. B04b không xuất hiện trong bảng kế hoạch hiện tại; không ánh xạ mặc định sang B04. QA4 và B22 cùng một dòng kế hoạch; nếu cần tách phải chốt riêng.

| ID | Owner | Mốc | Điều kiện bắt đầu | Spec | Gate |
|---|---|---|---|---|---|
| QA0 | Tuyền + Thư | 30/11 | Main đúng SHA; QA riêng được phép | [Baseline QA](QA0_BASELINE_QA.md) | RESUME / VERIFY |
| B01 | Tuyền (Thư xác nhận rule) | 30/11–01/12 | Rule Zalo đã thống nhất theo tab batch; giữ branch/checkpoint hiện tại. | [Customer Lifecycle](B01_CUSTOMER_LIFECYCLE.md) | RESUME / VERIFY |
| B04 | Thư | 30/11–01/12 | QA0 smoke main; không sửa Inbox chung. | [Calls & Activities](B04_CALLS_ACTIVITIES.md) | RESUME / VERIFY |
| B02 | Tuyền | 02–03/12 | B01 merge; lấy main mới. | [Sales Workflow](B02_SALES_WORKFLOW.md) | WAIT_DEPENDENCY |
| B05 | Thư | 02/12 | B01 merge, B04 ổn; QA0 đạt theo scope. | [Chat realtime](B05_CHAT_REALTIME.md) | WAIT_DEPENDENCY |
| B03 | Tuyền + Thư | 05–06/12 | Tuyền Sales/Activity + tích hợp shared API, Thư Chat/Calls/Email; chốt contract và file/API list; Email projection sau B16 Inbox contract, không chờ B16 ACCEPTED. | [Customer History](B03_CUSTOMER_HISTORY.md) | WAIT_DEPENDENCY |
| QA1 | Tuyền + Thư | 05–10/12 xen kẽ; 10/12 liên thông | Ưu tiên batch lõi chưa đạt; QA/site có phép. | [Core QA & demo buffer](QA1_CORE_QA_DEMO_BUFFER.md) | WAIT_DEPENDENCY |
| B06 | Tuyền | Dự phòng trước freeze | Lõi/UI blocker đạt, còn quota; chốt mapping/policy. | [Campaign & UTM](B06_CAMPAIGN_UTM.md) | BLOCKED_SPEC |
| QA2 | Tuyền | 06/12 | Main ổn; backup; isolated QA được phép. | [Standalone & migration rehearsal](QA2_STANDALONE_MIGRATION_REHEARSAL.md) | WAIT_DEPENDENCY |
| B07 | Tuyền | Dự phòng trước freeze | QA2 đạt, lõi/UI blocker đạt; chốt mapping/policy. | [Custom Fields & Tags](B07_CUSTOM_FIELDS_TAGS.md) | BLOCKED_SPEC |
| B16 | Thư | 05–06/12 | Inbox/Incoming đã có [contract B03](../features/contact-center/EMAIL_INBOX_CONTRACT.md); Thư đã duyệt thiếu owner vào Needs Review. Còn mailbox QA và manual/review. EXT-22/CC-06 giữ gate riêng. | [Email Inbox & Quick Replies](B16_EMAIL_INBOX_QUICK_REPLIES.md) | BLOCKED_SPEC |
| B02b | Tuyền | 04/12 đang làm; 05/12 review/gate; 09–10/12 hồi quy | FIX R2-F01–04 đã duyệt sau B02 merge + đúng checkout/review; FINALIZE cần review/manual và Product QA migration được duyệt riêng. | [Navigation & Sales regression](B02B_NAVIGATION_SALES_REGRESSION.md) | WAIT_DEPENDENCY |
| B17 | Thư | Dự phòng trước freeze | B05+B16 liên quan, lõi/UI blocker đạt; chốt policy. | [Queue, SLA & CSAT](B17_QUEUE_SLA_CSAT.md) | BLOCKED_SPEC |
| B18 | Thư | 09/12 | Sales và Contact Center data ổn, role/report population được xác minh. | [Reports & Smart Insights](B18_REPORTS_SMART_INSIGHTS.md) | WAIT_DEPENDENCY |
| B08 | Tuyền | Dự phòng trước freeze | B02b hết blocker; chốt pipeline/stage policy. Không mặc định chặn B08b. | [Multi-pipeline & Stage Automation](B08_MULTI_PIPELINE_STAGE_AUTOMATION.md) | BLOCKED_SPEC |
| B05b | Thư | 08/12; UI hồi quy 09/12 | B05 merge; phần queue sau B17 nếu phụ thuộc. | [Realtime & Queue regression](B05B_REALTIME_QUEUE_REGRESSION.md) | WAIT_DEPENDENCY |
| B09 | Tuyền | Dự phòng trước freeze | B02b+B16 contract; chốt policy và lõi/UI blocker. | [Appointment Reminder & Email Status](B09_APPOINTMENT_REMINDER_EMAIL_STATUS.md) | BLOCKED_SPEC |
| B10 | Tuyền | Dự phòng trước freeze | B18+B02b ổn; chốt policy và lõi/UI blocker. | [Sales Target & Audit Log](B10_SALES_TARGET_AUDIT_LOG.md) | BLOCKED_SPEC |
| B11 | Tuyền | Dự phòng trước freeze | B01+B03 ổn; policy merge và lõi/UI blocker đạt. | [Duplicate Merge & Team Scope](B11_DUPLICATE_MERGE_TEAM_SCOPE.md) | BLOCKED_SPEC |
| B19 | Thư | 05/12 kiểm điều kiện; 08/12 LIVE có điều kiện | B05b scope cần thiết và OA/QA được phép. LIVE BLOCKED tại QA theo kiểm tra 07/12; giữ evidence MOCK riêng. | [Zalo OA LIVE](B19_ZALO_OA_LIVE.md) | WAIT_DEPENDENCY |
| B12 | Tuyền | 05/12 manual/smoke sau merge #47 | Main `ea1832b`; manual/role/QA smoke còn xác minh, không triển khai lại. | [WooCommerce Customer & Order](B12_WOOCOMMERCE_CUSTOMER_ORDER.md) | RESUME / VERIFY |
| B20 | Thư | 09/12 khảo sát; LIVE dự phòng (Future) | B04 + tổng đài/QA được phép; khảo sát không mở LIVE. | [LIVE Telephony](B20_LIVE_TELEPHONY.md) | WAIT_DEPENDENCY |
| B13 | Tuyền | Mở rộng dự phòng trước freeze; R3-04 mục tiêu 08/12 | B18+Chat và AI key được phép cho phần mở rộng; R3-04 checkpoint B21 đã duyệt, không phụ thuộc B13. | [AI Reporting & Deal/Chat Assistance](B13_AI_REPORTING_DEAL_CHAT_ASSISTANCE.md) | WAIT_DEPENDENCY |
| B14 | Tuyền | Dự phòng trước freeze | B18 đạt, lõi/UI blocker đạt; chốt policy. | [Period comparison & report digest](B14_PERIOD_COMPARISON_REPORT_DIGEST.md) | BLOCKED_SPEC |
| B08b | Tuyền | 07/12 phối hợp B21; 08/12 retest | Scoring MVP 0–100/ngưỡng mặc định 60 đã duyệt; Tuyền CRM scoring/Task + API; chốt trigger/Task/event contract. B08 không mặc định chặn. | [Lead Scoring → Task](B08B_LEAD_SCORING_TASK.md) | WAIT_DEPENDENCY |
| B21 | Thư | 07–08/12; 10/12 retest | Thư n8n/Telegram, Tuyền API CRM; R3-04 checkpoint AI đã duyệt. Chốt shared contract, QA endpoint/credential, AI provider/budget trước LIVE. | [n8n, Telegram & Webhook monitoring](B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md) | WAIT_DEPENDENCY |
| B15 | Tuyền | Dự phòng trước freeze | Lõi/UI blocker đạt; chốt bulk/permission policy. | [Import/Export & Bulk Actions](B15_IMPORT_EXPORT_BULK_ACTIONS.md) | BLOCKED_SPEC |
| B18b | Thư | Dự phòng trước freeze | B17+B18 ổn, lõi/UI blocker đạt; chốt policy. | [CC Reports & Saved Views](B18B_CC_REPORTS_SAVED_VIEWS.md) | BLOCKED_SPEC |
| QA3 | Tuyền + Thư | 11/12 | Chốt scope demo; PR đã review. | [Code freeze & regression](QA3_CODE_FREEZE_REGRESSION.md) | WAIT_DEPENDENCY |
| QA4 + B22 | Tuyền + Thư | 11–20/12 | Sau freeze; không thêm feature. | [Final QA & UI blocker fixes](QA4_B22_FINAL_QA.md) | WAIT_DEPENDENCY |
| DOC | Tuyền + Thư | 21–26/12; chuẩn bị sớm | Evidence đã xác minh. | [Thesis & final demo](DOC_THESIS_FINAL_DEMO.md) | WAIT_DEPENDENCY |

Gate là điều kiện **đặc tả / dependency**, không phải tình trạng tiến độ. `WAIT_DEPENDENCY` không khẳng định dependency chưa hoàn tất ở thời điểm thực thi; phải xác minh runtime/checkpoint. `RESUME / VERIFY` không khẳng định branch hoặc local diff có mặt. `BLOCKED_SPEC` chỉ tiếp tục phần độc lập đã được duyệt; không tự sửa mapping.

Các bước QA và DOC vẫn được ghi để điều phối nhưng không biến thành batch coding tự động.

## Điều phối 05–10/12 (tóm tắt bảng hiện hành ở trên)

| Mốc | Tuyền | Thư | Gate trước lệnh triển khai |
|---|---|---|---|
| 05/12 | Giữ B02b đang dở; B12 manual | B16 reply/inbox; xác định OA cho B19 | B02b review và migration riêng; B16 mailbox/policy; B19 OA được phép |
| 06/12 | B03 Sales/Activity; QA2 nếu được phép | B16 Inbox/thread | B03 chốt file ownership và shared API; QA2 isolated site/backup |
| 07/12 | B08b scoring/Task phối hợp B21 | B21 n8n/Telegram | Scoring, Task và event contract được duyệt; endpoint/QA được phép |
| 08/12 | R3-04 AI Agent checkpoint B21; chốt provider/QA | B05b, B19 nếu OA hợp lệ | Checkpoint đã duyệt; LIVE còn provider/key/budget/timeout; B19 LIVE có điều kiện |
| 09/12 | B02b hồi quy/role/responsive | UI B16/B05b/B04; B18; khảo sát B20 | Review, fixture, role và manual evidence; B20 chỉ khảo sát Future |
| 10/12 | QA1 CRM/Woo/n8n | QA1 Email/Zalo/Calls/n8n | QA được phép; phân biệt MOCK/LIVE và PASS/FAIL/NOT RUN |

11/12 QA3 code freeze; 11–20/12 QA4 + B22 cùng một dòng để regression/đo SM/sửa blocker; 21–26/12 DOC. B06/B07/B08/B09/B10/B11/B13 mở rộng/B14/B15/B17/B18b chỉ là dự phòng trước freeze khi đủ gate, không tự mở batch. Mốc mới là mục tiêu kế hoạch, không sửa gate hay xác nhận tiến độ runtime. Lệnh ngắn được định nghĩa trong [AGENTS.md](../../AGENTS.md); dùng `Trạng thái <ID>` trước khi chọn `Triển khai`/`Tiếp tục`/`Sửa` theo evidence đúng worktree.
