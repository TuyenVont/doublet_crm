# B18b · CC Reports & Saved Views

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 11/12 trước freeze (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 56.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B17+B18 ổn.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

CC reports, FRT/CSAT, Saved Views.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CC-08, EXT-21, EXT-29.
- ID tham chiếu/ứng viên: CC-08, EXT-21, REP-03; EXT-25 (ứng viên Saved Views). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md), [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-09.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — REP-01/04, HIST-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. CC report số hội thoại/FRT/CSAT theo nhân viên và kỳ khớp nguồn.
2. Unknown/missing không ép zero; scope theo role.
3. Saved Views lưu và mở lại filter cá nhân đúng quyền.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC: EXT-29 là stage automation, đề xuất EXT-25 cho Saved Views; chốt FRT/CSAT population và missing-data policy.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
