# OPT-01 — Spec gaps & ID reconciliation

Kiểm kê gốc theo hai tab kế hoạch ngày 01/12/2026 và FEATURE_INDEX tại `fc9c6db5c0c085751670df24de3e1200fe7ae215`; quyết định owner 05/12 bổ sung bên dưới. Giữ ID kế hoạch lịch sử, chỉ cập nhật mapping đã được duyệt. Mốc hiện hành theo [Registry](INDEX.md).

| Batch | ID kế hoạch | ID liên quan / mapping (trạng thái theo từng dòng) | Gate còn mở |
|---|---|---|---|
| B06 | NEW-01 | — | BLOCKED_SPEC: NEW-01 thực tế là revision Quotation; chưa xác nhận feature ID và model/attribution contract cho Campaign/UTM. Không triển khai trước quyết định. |
| B07 | EXT-02 | EXT-28 (phần Custom Fields; đề xuất đối chiếu) | BLOCKED_SPEC: EXT-02 là vai trò Contact trong Deal; EXT-28 khớp custom field. Tags cần chốt data ownership và acceptance; không dùng EXT-02 sai scope. |
| B16 | EXT-24; CC-01, R2-04 | CC-01, R2-04; EXT-22 Email Template, CC-06 Quick Reply (mapping APPROVED 05/12) | EXT-24 giữ Website Lead. Inbox/Incoming checkpoint độc lập và email identity đã duyệt; [Shared contract](../features/contact-center/EMAIL_INBOX_CONTRACT.md) đã bàn giao; 08/12 Thư duyệt thiếu owner vào Needs Review. Mailbox QA và template deployment còn gate. Không mở toàn batch chỉ từ mapping. |
| B17 | CC-04, CC-07; EXT-20, CC-02, CC-05, CC-06 | CC-04, CC-02, CC-05, EXT-20; CC-07, CC-08, EXT-21 (đối chiếu SLA/CSAT) | BLOCKED_SPEC phần @mention chưa có ID/contract được xác nhận; CC-06 là Quick Reply, không phải CSAT; SLA/CSAT candidate CC-07/08. Chốt rule assignment và SLA trước mở rộng. |
| B08 | EXT-03, EXT-04 | EXT-18, EXT-29 (ứng viên đúng nghĩa) | BLOCKED_SPEC: EXT-03/04 thuộc dữ liệu khách; đề xuất EXT-18/29; chốt pipeline/stage policy và idempotency trước triển khai. |
| B09 | EXT-12, EXT-25 | EXT-11, R2-04 (liên quan; đề xuất đối chiếu) | BLOCKED_SPEC: EXT-12 là hàng đợi việc, EXT-25 là Saved Views; reminder và email open/delivery status cần contract nguồn bằng chứng, không suy ra đã mở từ sent. |
| B10 | NEW-02, NEW-03 | REP-02, EXT-13 (nguồn KPI liên quan; không thay ID) | BLOCKED_SPEC: NEW-02/03 là follow-up và hàng chờ hội thoại; chưa xác nhận ID cho Sales Target/Audit Log, kỳ, KPI và quyền; ưu tiên Frappe Version sau chốt. |
| B11 | EXT-22, EXT-23 | EXT-04, EXT-27 (ứng viên đúng nghĩa) | BLOCKED_SPEC: EXT-22/23 là Email Template/Lead assignment. Chốt merge primary/link handling/rollback, team/region role trước chạy. |
| B12 | R2-05 (WooCommerce) | R2-05, R2-06 (liên quan product/event; không tự đặt ID đơn/khách) | APPROVED 03/12/2026: giữ R2-05 và tham chiếu R2-06; customer/order là scope B12 đã có trong kế hoạch. Sáu quyết định MVP về identity, event/order, money/SKU, quyền và QA đã được duyệt; LIVE local vẫn cần manual evidence, không còn là spec blocker. |
| B14 | EXT-16, EXT-17, EXT-18 | REP-05, EXT-32 (ứng viên đúng nghĩa) | BLOCKED_SPEC: EXT-16/17/18 thuộc pipeline; REP-05/EXT-32 khớp so sánh và Lost Reason; digest cần ID/contract kỳ, timezone và người nhận. |
| B15 | EXT-26, EXT-30, EXT-34 | EXT-26 (Import/Export); các phần khác chưa xác nhận ID | BLOCKED_SPEC: EXT-30 là Deal định kỳ, EXT-34 là Task overdue counter; chốt bulk operations, format/template và permission scope; ưu tiên defer nếu freeze. |
| B18b | CC-08, EXT-21, EXT-29 | CC-08, EXT-21, REP-03; EXT-25 (ứng viên Saved Views) | BLOCKED_SPEC: EXT-29 là stage automation, đề xuất EXT-25 cho Saved Views; chốt FRT/CSAT population và missing-data policy. |

## Điểm cần lưu ý khác

- B04b không tồn tại trong tab CHẠY THEO BATCH. B04 là Calls & Activities. Không tự coi 4b là B04.
- B19: R2-03 không bao phủ toàn bộ LIVE; phải đọc R2-01/02/06 và provider contract; LIVE BLOCKED trên QA vì thiếu credential/OA được phép. [B19](B19_ZALO_OA_LIVE.md)
- QA4 + B22: EXT-01 trong dòng bug buffer không có nghĩa triển khai nhiều Company trên Contact sau freeze.
- B01: giữ năm findings review mở cho đến khi có diff và evidence mới. Báo cáo B01 automated PASS không thay manual/browser verification.
- B03: customer vs Deal scope và người tích hợp API Tuyền đã duyệt; còn file/API list, quyền/test contract và Email History baseline. B04: Sales lưu Notes và Company/Deal link cần chốt. B13: budget, model/timeout, dữ liệu gửi AI cần chốt cho phần mở rộng. B08b: scoring MVP đã duyệt, trigger/Task lifecycle/owner fallback còn pending. B20/B21: provider/security/credentials cần có phép.

## Tiêu chí đóng gap

Người phụ trách xác nhận mapping ID và policy trong Master Checklist/feature spec; ghi căn cứ. Chỉ mở phần batch bị chặn sau khi hợp đồng nghiệp vụ và acceptance tương ứng đủ rõ. Không dùng file này như lệnh sửa code.

## Đối chiếu quyết định 05/12 (snapshot brief; chưa phải runtime acceptance)

| Batch | Hướng đã duyệt / evidence được báo cáo | Còn mở và điều kiện đóng |
|---|---|---|
| B02b | Lookup phân trang server, guided Deal/Quotation/Order, UI chung; Round 2 local handoff trên `feat/b02b-ui-ux` tại `ea1832b`, chưa merge | R2-F01–04, review Round 3, fixture/role/browser, Email History baseline, Product Category backup/migrate QA riêng; chỉ đóng bằng review và manual cùng revision |
| B12 | Policy MVP 03/12 giữ nguyên; PR #47 merge main `ea1832b`; R08 handoff báo backend 75/75, frontend 19/19, migrate/build QA PASS | Smoke main và manual wizard/catalog/identity/order/retry; merge không là acceptance |
| B03 | Contact/Company lịch sử tổng thể đúng quyền; Deal riêng; Tuyền Sales/Activity + tích hợp API chung, Thư Chat/Calls/Email (APPROVED 05/12) | Xác minh file/API list, shared contract/quyền/test và Email History baseline, role/E2E; không sửa file chung song song |
| B16 | Inbox/Incoming độc lập và email chuẩn hóa đáng tin cậy: mới tạo Lead, cũ link, mơ hồ review (APPROVED 05/12); EXT-22/CC-06 mapping đã duyệt, EXT-24 Website Lead | Shared contract đã bàn giao. Fallback thiếu owner vào Needs Review đã duyệt 08/12. Cần mailbox QA, template deployment và phân loại nguyên nhân QUO-00002; toàn batch chưa READY. |
| B08b + B21 | CRM scoring/Task/API Tuyền: 0–100 (20/20/30/30), ngưỡng mặc định 60 cấu hình; n8n/Telegram Thư (APPROVED 05/12) | Trigger, Task lifecycle/owner fallback, event schema/version/auth/retry/retention, file/API list và endpoint/credential QA còn pending; không thay n8n bằng scoring nội bộ |
| R3-04 / B21 | Checkpoint AI Agent tối thiểu B21, Tuyền nghiệp vụ AI/Thư workflow, duyệt trước gửi (APPROVED 05/12); B13 mở rộng riêng | Provider/model/key, budget/timeout, data/retention và LIVE QA còn pending; thiếu key chỉ mock/error, không mở B13 thay R3-04 |
| B19/B20 | B19 OA LIVE có điều kiện; B20 FusionPBX thuộc Future | OA/tổng đài và QA được phép; thiếu thì ghi BLOCKED/MOCK, không tuyên bố LIVE |

Các dòng trên giữ nguyên ID và gate của registry. Evidence handoff chưa được kiểm lại ở checkout tài liệu; owner đối chiếu revision và review record trước khi đóng từng gap.

## Ranh giới checkpoint đã duyệt 05/12 — chi tiết gate còn pending

| Giao nhau | Phần độc lập đã duyệt, sau gate riêng | Tích hợp sau; chi tiết còn thiếu |
|---|---|---|
| B03/B16 | B03 Sales/Activity và B16 Inbox/Incoming có thể chạy độc lập sau shared contract và gate riêng; Tuyền tích hợp API chung, Thư Chat/Calls/Email | Inbox contract/API đã bàn giao. B03 còn tích hợp và manual role test; B16 còn review fallback và mailbox QA. Template/Quick Reply mapping đã duyệt nhưng deployment gate còn mở; không chờ toàn B03/B16 ACCEPTED. |
| B08b/B21 | Tuyền CRM scoring/Task/API theo MVP 0–100/ngưỡng 60; Thư webhook/n8n/Telegram; checkpoint độc lập sau shared contract | Xác minh trigger, Task lifecycle/owner fallback, event schema/auth/retry/retention, endpoint/credential QA và file/API list; kết nối/retest sau. B08 không là dependency mặc định. |
| R3-04 | Checkpoint trong B21: Tuyền nghiệp vụ AI, Thư workflow n8n; B13 reporting/Deal/Chat mở rộng riêng | Provider/model/key, budget/timeout, dữ liệu/retention và LIVE QA phải chốt; không đổi ID. Thiếu key chỉ mock/error. |

Chỉ đóng gap mapping EXT-22/CC-06 và quyết định scope/owner/scoring/checkpoint nêu trên. Không đóng gap implementation, runtime, mailbox, credential, migration hoặc acceptance. Sheets tab CHẠY THEO BATCH còn điều kiện B16 lịch sử “B03 ổn; có Email test”; cần đồng bộ Sheets sau review, không sửa Sheets trong task docs này.
