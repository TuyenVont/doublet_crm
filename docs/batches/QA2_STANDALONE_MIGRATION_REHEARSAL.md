# QA2 · Standalone & migration rehearsal

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 06/12 (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 19 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Main ổn; backup; isolated QA được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Cài sạch Frappe + DoubleT, upgrade DB cũ và rehearsal migration; fix blocker trong scope.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không thêm feature; ưu tiên công việc QA/tài liệu theo plan.

## Required context

- ID nguyên văn theo kế hoạch: CRM-08, QA-02.
- ID tham chiếu/ứng viên: CRM-08, QA-02. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-02, BF-03, BF-04, BF-05.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-02–05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. Cài sạch chỉ Frappe + DoubleT, seed dữ liệu bắt buộc.
2. Backup/upgrade/rollback rehearsal trên QA được phép.
3. Manual Lead → Order chạy, ghi SHA/site/command và minh chứng.

## Blocker / quyết định / evidence đầu vào

Chờ; không cài hoặc mutate site nếu chưa được phép; không sửa Frappe core.

## Verification & handoff

Mốc 06/12: chỉ rehearsal cài sạch/migration/backup trên isolated QA có phép, đúng source và plan rollback; không dùng QA2 để hợp thức hóa migration Product Category B02b khi chưa có approval riêng.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
