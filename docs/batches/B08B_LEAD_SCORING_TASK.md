# B08b · Lead Scoring → Task

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 07/12 phối hợp B21; 08/12 retest (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 30 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Scoring MVP đã duyệt 05/12; còn xác minh trigger/evidence, Task lifecycle/owner fallback, shared event/API contract và QA trước code. B08 pipeline không là dependency mặc định.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Tuyền sở hữu CRM scoring/Task và tích hợp API nghiệp vụ; Thư sở hữu n8n/Telegram ở B21. Owner duyệt MVP 05/12: điểm 0–100 gồm email hợp lệ 20, phone hợp lệ 20, nhu cầu rõ đã ghi nhận 30, tương tác inbound hợp lệ 30; ngưỡng mặc định 60 và cấu hình được. Task đúng business owner hợp lệ, không trùng; thiếu owner đưa review theo contract sẽ chốt. Đây là quyết định MVP của owner, không phải công thức BA. Scoring nội bộ không thay workflow n8n R3-02/SM-06.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: R3-02.
- ID tham chiếu/ứng viên: R3-02, ACT-01. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-08](../workflows/WF_08_ACTIVITY_REMINDER.md), [WF-10](../workflows/WF_10_N8N_AUTOMATION.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-06, REP-03. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Xác minh trigger, Task lifecycle/owner fallback, file/API list và shared event/API contract → CRM scoring/Task độc lập, B21 workflow độc lập theo gate riêng → Tuyền tích hợp API CRM, Thư workflow → retest/handoff.

## Acceptance gate

1. Input Lead hợp lệ cho điểm 0–100 đúng bốn thành phần 20/20/30/30; ngưỡng mặc định 60 có thể cấu hình, ca đạt/không đạt đúng.
2. Đạt ngưỡng tạo Task đúng owner/reference; không đạt không tạo.
3. Retry/cập nhật không tạo Task lặp.
4. Role, validation, log và workflow n8n QA có evidence sau tích hợp B21.

## Blocker / quyết định / evidence đầu vào

Weights/ngưỡng/ownership API đã duyệt. Còn trigger theo evidence, Task lifecycle, owner fallback cụ thể, file/API list, event schema/version/idempotency/auth/retention và QA; một Task follow-up đang mở cho Lead/rule là hướng đề xuất cần xác nhận trước code. Không hard-code credential hoặc mặc định B08 chặn.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử đối chiếu 05/12

Hướng phối hợp đã duyệt; điều kiện checkpoint triển khai vẫn cần owner xác nhận. Acceptance hiện hành ở mục phía trên.
