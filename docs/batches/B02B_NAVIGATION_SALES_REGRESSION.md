# B02b · Navigation & Sales regression

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 06–07/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 21, 23.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B02 merge.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Điều hướng hai chiều, Company pagination; regression expiry, duyệt giảm giá, variant, Order permission, lịch hẹn. Chỉ fix lỗi thật.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CRM-09, CRM-10; SALE-08–09, EXT-05–09,11, ORD-04–07.
- ID tham chiếu/ứng viên: CRM-09, CRM-10, SALE-08, SALE-09, EXT-05, EXT-06, EXT-07, EXT-08, EXT-09, EXT-11, ORD-04, ORD-05, ORD-06, ORD-07. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-08](../workflows/WF_08_ACTIVITY_REMINDER.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-03, BF-04, BF-05, BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-03–06, SALE-01–07. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Navigation/Company → sales regression → Order/appointment role regression.

## Acceptance gate

1. Navigation giữ đúng nguồn và Company list/detail không lỗi phân trang.
2. Quotation expiry/approval và product variants theo spec đã duyệt.
3. Order và appointment đúng quyền/link, không regression.
4. Manual Sales/Manager và evidence PASS/FAIL/NOT RUN.

## Blocker / quyết định / evidence đầu vào

Chờ B02; không tự phát triển feature mới nếu source chưa có; báo GAP.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
