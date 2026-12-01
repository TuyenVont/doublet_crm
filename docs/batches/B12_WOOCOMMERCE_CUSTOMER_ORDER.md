# B12 · WooCommerce Customer & Order

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 09/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 27.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01+B02 + WooCommerce test được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Webhook khách/đơn, xác thực, mapping, dedupe.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: R2-05 (WooCommerce).
- ID tham chiếu/ứng viên: R2-05, R2-06 (liên quan product/event; chưa đủ ID đơn/khách). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-07](../workflows/WF_07_WOOCOMMERCE_SYNC.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01, BF-05.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — ID-04/05, SALE-05/06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt mapping → auth/event → customer/order transaction → dedupe/retry.

## Acceptance gate

1. Webhook test tạo/ghép đúng Contact và Order theo contract duyệt.
2. Event replay không tạo trùng và payload lỗi không tạo record một phần.
3. Product/SKU/price snapshot đúng nguồn; audit lỗi và quyền.
4. Manual WooCommerce LIVE/QA có phép và evidence.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC: R2-05 hiện là Product/SKU/Variant sync; chốt customer/order mapping, event ownership và ID; LIVE cần quyền.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
