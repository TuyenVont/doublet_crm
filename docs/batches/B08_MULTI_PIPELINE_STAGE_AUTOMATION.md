# B08 · Multi-pipeline & Stage Automation

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** Dự phòng trước freeze; chỉ khi lõi/UI blocker và spec gate đạt
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 22 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B02b hết blocker; còn quota.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Nhiều pipeline và stage automation, tạo Task chống trùng.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: EXT-03, EXT-04.
- ID tham chiếu/ứng viên: EXT-18, EXT-29 (ứng viên đúng nghĩa). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-08](../workflows/WF_08_ACTIVITY_REMINDER.md), [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-06, REP-03. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. Chọn pipeline theo loại cơ hội, stage thuộc đúng pipeline.
2. Đổi stage theo rule được duyệt, tạo Task đúng reference/owner.
3. Retry không nhân đôi Task, lịch sử stage và quyền giữ đúng.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC: EXT-03/04 thuộc dữ liệu khách; đề xuất EXT-18/29; chốt pipeline/stage policy và idempotency trước triển khai.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
