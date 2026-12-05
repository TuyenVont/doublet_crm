# DOC · Thesis & final demo

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 21–26/12; có thể chuẩn bị sớm (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 34, 36, 59, 60, 62 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Evidence đã xác minh.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Khóa luận, bảng test, demo, hướng dẫn cài; phân biệt MOCK/LIVE. Không cần coding agent.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không thêm feature; ưu tiên công việc QA/tài liệu theo plan.

## Required context

- ID nguyên văn theo kế hoạch: QA-03, QA-04.
- ID tham chiếu/ứng viên: QA-03, QA-04. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — chưa có BF chuyên biệt được xác nhận; không tự tạo contract.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — —. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Tập hợp evidence đã xác minh → phân biệt AS-IS/TO-BE và MOCK/LIVE → viết báo cáo/sơ đồ/hướng dẫn → review demo và handoff. Không tự chạy QA/site mutation.

## Acceptance gate

1. Bản nháp sơ đồ, kiến trúc, triển khai và minh chứng có nguồn.
2. Chương kiểm thử có PASS/FAIL/NOT RUN và số đo.
3. Video demo thật, hướng dẫn cài và checklist cuối đúng phạm vi.

## Blocker / quyết định / evidence đầu vào

Chờ evidence; tài liệu không được biến target thành implementation.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
