# QA0 · Baseline QA

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 30/11 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 5, 42.
- **Điều kiện đặc tả:** `RESUME / VERIFY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Main đúng SHA; QA riêng được phép
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Kiểm môi trường và smoke Contact Center; giữ evidence nền, không triển khai feature.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không thêm feature; ưu tiên công việc QA/tài liệu theo plan.

## Required context

- ID nguyên văn theo kế hoạch: QA-01; R2-02; CC-02.
- ID tham chiếu/ứng viên: QA-01, R2-02, CC-02. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — ID-06, RT-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. Xác nhận SHA, site, source mount và backup.
2. Tái sử dụng evidence còn hợp lệ; báo các lỗi nền.
3. Manual smoke Contact Center theo role trên bản main.

## Blocker / quyết định / evidence đầu vào

Tuyền báo 304/304 và 16/16; Thư AC01 PASS, AC02–05 dở, còn kiểm đúng phiên Manager/Sales. RESUME; không suy ra PASS chung.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
