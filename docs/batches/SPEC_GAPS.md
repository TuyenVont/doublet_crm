# OPT-01 — Spec gaps & ID reconciliation

Kiểm kê theo hai tab kế hoạch ngày 01/12/2026 và FEATURE_INDEX tại `fc9c6db5c0c085751670df24de3e1200fe7ae215`. Mục tiêu: giữ nguyên yêu cầu người dùng, chỉ đề xuất ánh xạ đúng; không tự thay ID hoặc tự duyệt policy.

| Batch | ID kế hoạch | ID liên quan / ứng viên (chưa duyệt) | Blocker |
|---|---|---|---|
| B06 | NEW-01 | — | BLOCKED_SPEC: NEW-01 thực tế là revision Quotation; chưa xác nhận feature ID và model/attribution contract cho Campaign/UTM. Không triển khai trước quyết định. |
| B07 | EXT-02 | EXT-28 (phần Custom Fields; đề xuất đối chiếu) | BLOCKED_SPEC: EXT-02 là vai trò Contact trong Deal; EXT-28 khớp custom field. Tags cần chốt data ownership và acceptance; không dùng EXT-02 sai scope. |
| B16 | EXT-24; CC-01, R2-04 | CC-01, R2-04; EXT-22, CC-06 (ứng viên đúng nghĩa) | BLOCKED_SPEC cho template/quick reply: EXT-24 là website lead, đề xuất EXT-22/CC-06; Email Inbox có thể tách checkpoint độc lập khi phạm vi được xác nhận. Chưa có test email được phép. |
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
- B19: R2-03 không bao phủ toàn bộ LIVE; phải đọc R2-01/02/06 và provider contract; LIVE chưa được chứng minh.
- QA4 + B22: EXT-01 trong dòng bug buffer không có nghĩa triển khai nhiều Company trên Contact sau freeze.
- B01: giữ năm findings review mở cho đến khi có diff và evidence mới. Báo cáo B01 automated PASS không thay manual/browser verification.
- B03: cần chốt file ownership và customer vs Deal history scope. B04: Sales lưu Notes và Company/Deal link cần chốt. B13: budget, model/timeout, dữ liệu gửi AI cần chốt. B08b: scoring policy cần chốt. B20/B21: provider/security/credentials cần có phép.

## Tiêu chí đóng gap

Người phụ trách xác nhận mapping ID và policy trong Master Checklist/feature spec; ghi căn cứ. Chỉ mở phần batch bị chặn sau khi hợp đồng nghiệp vụ và acceptance tương ứng đủ rõ. Không dùng file này như lệnh sửa code.
