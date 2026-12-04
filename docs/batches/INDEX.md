# DoubleT CRM — Batch Registry

Nguồn: [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), hai tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12 (đọc 01/12/2026). Đối chiếu repo `fc9c6db5c0c085751670df24de3e1200fe7ae215`. Đây là lớp điều phối đề xuất OPT-01, không thay Checklist hoặc tự xác nhận batch READY.

[Source policy](SOURCE_POLICY.md) · [Spec gaps](SPEC_GAPS.md) · [Feature index](../tracking/FEATURE_INDEX.md) · [Team rollout & command acceptance](TEAM_ROLLOUT.md)

Không tự đặt mã. B04b không xuất hiện trong bảng kế hoạch hiện tại; không ánh xạ mặc định sang B04. QA4 và B22 cùng một dòng kế hoạch; nếu cần tách phải chốt riêng.

| ID | Owner | Mốc | Điều kiện bắt đầu | Spec | Gate |
|---|---|---|---|---|---|
| QA0 | Tuyền + Thư | 30/11 | Main đúng SHA; QA riêng được phép | [Baseline QA](QA0_BASELINE_QA.md) | RESUME / VERIFY |
| B01 | Tuyền (Thư xác nhận rule) | 30/11–01/12 | Rule Zalo đã thống nhất theo tab batch; giữ branch/checkpoint hiện tại. | [Customer Lifecycle](B01_CUSTOMER_LIFECYCLE.md) | RESUME / VERIFY |
| B04 | Thư | 30/11–01/12 | QA0 smoke main; không sửa Inbox chung. | [Calls & Activities](B04_CALLS_ACTIVITIES.md) | RESUME / VERIFY |
| B02 | Tuyền | 02–03/12 | B01 merge; lấy main mới. | [Sales Workflow](B02_SALES_WORKFLOW.md) | WAIT_DEPENDENCY |
| B05 | Thư | 02/12 | B01 merge, B04 ổn; QA0 đạt theo scope. | [Chat realtime](B05_CHAT_REALTIME.md) | WAIT_DEPENDENCY |
| B03 | Tuyền + Thư | 03–04/12 | B01+B02+B04+B05 ổn; thống nhất contract và file ownership. | [Customer History](B03_CUSTOMER_HISTORY.md) | WAIT_DEPENDENCY |
| QA1 | Tuyền + Thư | 04/12 | Ưu tiên batch lõi chưa đạt. | [Core QA & demo buffer](QA1_CORE_QA_DEMO_BUFFER.md) | WAIT_DEPENDENCY |
| B06 | Tuyền | 04/12 | Lõi đạt; còn quota. | [Campaign & UTM](B06_CAMPAIGN_UTM.md) | BLOCKED_SPEC |
| QA2 | Tuyền | 05/12 | Main ổn; backup; isolated QA được phép. | [Standalone & migration rehearsal](QA2_STANDALONE_MIGRATION_REHEARSAL.md) | WAIT_DEPENDENCY |
| B07 | Tuyền | 05/12 | QA2 đạt; còn quota. | [Custom Fields & Tags](B07_CUSTOM_FIELDS_TAGS.md) | BLOCKED_SPEC |
| B16 | Thư | 04–05/12 | B03 ổn; có Email test được phép. | [Email Inbox & Quick Replies](B16_EMAIL_INBOX_QUICK_REPLIES.md) | BLOCKED_SPEC |
| B02b | Tuyền | 06–07/12 | B02 merge. | [Navigation & Sales regression](B02B_NAVIGATION_SALES_REGRESSION.md) | WAIT_DEPENDENCY |
| B17 | Thư | 05–06/12 | B05+B16 ổn. | [Queue, SLA & CSAT](B17_QUEUE_SLA_CSAT.md) | BLOCKED_SPEC |
| B18 | Thư | 06/12 | Sales và Contact Center data ổn. | [Reports & Smart Insights](B18_REPORTS_SMART_INSIGHTS.md) | WAIT_DEPENDENCY |
| B08 | Tuyền | 06/12 hoặc dời | B02b hết blocker; còn quota. | [Multi-pipeline & Stage Automation](B08_MULTI_PIPELINE_STAGE_AUTOMATION.md) | BLOCKED_SPEC |
| B05b | Thư | 07/12 | B05 merge; test sớm, phần queue sau B17. | [Realtime & Queue regression](B05B_REALTIME_QUEUE_REGRESSION.md) | WAIT_DEPENDENCY |
| B09 | Tuyền | 07/12 | B02b + B16 contract; phối hợp Thư. | [Appointment Reminder & Email Status](B09_APPOINTMENT_REMINDER_EMAIL_STATUS.md) | BLOCKED_SPEC |
| B10 | Tuyền | 08/12 | B18+B02b ổn; còn quota. | [Sales Target & Audit Log](B10_SALES_TARGET_AUDIT_LOG.md) | BLOCKED_SPEC |
| B11 | Tuyền | 08/12 | B01+B03 ổn; policy merge đã chốt. | [Duplicate Merge & Team Scope](B11_DUPLICATE_MERGE_TEAM_SCOPE.md) | BLOCKED_SPEC |
| B19 | Thư | 08/12 | B05b + OA test được phép. | [Zalo OA LIVE](B19_ZALO_OA_LIVE.md) | WAIT_DEPENDENCY |
| B12 | Tuyền | 09/12 | B01+B02 + WooCommerce test được phép. | [WooCommerce Customer & Order](B12_WOOCOMMERCE_CUSTOMER_ORDER.md) | RESUME / VERIFY |
| B20 | Thư | 09/12 | B04 + tổng đài test được phép. | [LIVE Telephony](B20_LIVE_TELEPHONY.md) | WAIT_DEPENDENCY |
| B13 | Tuyền | 09/12 | B18 + Chat ổn; AI test key được phép. | [AI Reporting & Deal/Chat Assistance](B13_AI_REPORTING_DEAL_CHAT_ASSISTANCE.md) | WAIT_DEPENDENCY |
| B14 | Tuyền | 10/12 | B18 đạt; phối hợp reports. | [Period comparison & report digest](B14_PERIOD_COMPARISON_REPORT_DIGEST.md) | BLOCKED_SPEC |
| B08b | Tuyền | 10/12 | B08/Task contract nếu phụ thuộc. | [Lead Scoring → Task](B08B_LEAD_SCORING_TASK.md) | WAIT_DEPENDENCY |
| B21 | Thư | 10/12 | B01 + n8n/Telegram test được phép. | [n8n, Telegram & Webhook monitoring](B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md) | WAIT_DEPENDENCY |
| B15 | Tuyền | 11/12 trước freeze | Bắt buộc đã đạt. | [Import/Export & Bulk Actions](B15_IMPORT_EXPORT_BULK_ACTIONS.md) | BLOCKED_SPEC |
| B18b | Thư | 11/12 trước freeze | B17+B18 ổn. | [CC Reports & Saved Views](B18B_CC_REPORTS_SAVED_VIEWS.md) | BLOCKED_SPEC |
| QA3 | Tuyền + Thư | 11/12 | Chốt scope demo; PR đã review. | [Code freeze & regression](QA3_CODE_FREEZE_REGRESSION.md) | WAIT_DEPENDENCY |
| QA4 + B22 | Tuyền + Thư | 12–14/12 | Sau freeze; không thêm feature. | [Final QA & UI blocker fixes](QA4_B22_FINAL_QA.md) | WAIT_DEPENDENCY |
| DOC | Tuyền + Thư | 13–15/12 | Evidence đã xác minh. | [Thesis & final demo](DOC_THESIS_FINAL_DEMO.md) | WAIT_DEPENDENCY |

Gate là điều kiện **đặc tả / dependency**, không phải tình trạng tiến độ. `WAIT_DEPENDENCY` không khẳng định dependency chưa hoàn tất ở thời điểm thực thi; phải xác minh runtime/checkpoint. `RESUME / VERIFY` không khẳng định branch hoặc local diff có mặt. `BLOCKED_SPEC` chỉ tiếp tục phần độc lập đã được duyệt; không tự sửa mapping.

Các bước QA và DOC vẫn được ghi để điều phối nhưng không biến thành batch coding tự động.
