# B14 · Period comparison & report digest

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** Dự phòng trước freeze; chỉ khi lõi/UI blocker và spec gate đạt
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 29 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B18 đạt; phối hợp reports.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

So sánh kỳ, lý do thua, digest email.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: EXT-16, EXT-17, EXT-18.
- ID tham chiếu/ứng viên: REP-05, EXT-32 (ứng viên đúng nghĩa). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-09.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — REP-01/04. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. So sánh kỳ và Lost Reason đúng dữ liệu/filters.
2. Digest gửi theo lịch và recipients được duyệt, không lặp.
3. Aggregate/export và email chỉ chứa dữ liệu đúng quyền.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC: EXT-16/17/18 thuộc pipeline; REP-05/EXT-32 khớp so sánh và Lost Reason; digest cần ID/contract kỳ, timezone và người nhận.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
