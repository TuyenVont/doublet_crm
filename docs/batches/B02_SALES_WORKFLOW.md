# B02 · Sales Workflow

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 02–03/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 11–15.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01 merge; lấy main mới.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Contact/Company → Deal → Quotation → Order; catalog, Price List, chiết khấu, PDF/Email, snapshot, quyền, chống trùng.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CRM-09/04; SALE-04/11; SALE-01–03,05–07,10; ORD-02/03/05; QA-01.
- ID tham chiếu/ứng viên: CRM-09, CRM-04, SALE-01, SALE-02, SALE-03, SALE-04, SALE-05, SALE-06, SALE-07, SALE-10, SALE-11, ORD-02, ORD-03, ORD-05, QA-01. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-03, BF-04, BF-05.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-03–05, SALE-01–07. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Customer → Deal → Quotation/pricing/PDF/email → Order → focused regression → handoff.

## Acceptance gate

1. Tạo Deal từ Contact/Company giữ customer context, chọn người đại diện khi cần.
2. Tạo Quote từ Deal giữ Deal/customer, product, price, discount và snapshot đúng.
3. PDF/Email đúng thread/quyền; không đổi lifecycle ngoài contract.
4. Accepted Quote tạo đúng một Order, retry mở đúng Order; status không hợp lệ không tạo mới.
5. Manual E2E cá nhân/doanh nghiệp và role, không lỗi chặn.

## Blocker / quyết định / evidence đầu vào

Chờ B01; không mở rộng sang B02b regression hoặc thiết kế mới ngoài scope.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
