# B03 · Customer History

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 03–04/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 16, 46.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01+B02+B04+B05 ổn; thống nhất contract và file ownership.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Tuyền sales history; Thư Chat/Calls; tích hợp projection và activity theo quyền; không copy source records.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CRM-05, EXT-31; R2-02, R2-03.
- ID tham chiếu/ứng viên: CRM-05, EXT-31, R2-02, R2-03, ACT-02. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md), [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-04](../workflows/WF_04_ZALO_CARE.md), [WF-05](../workflows/WF_05_MISSED_CALL_CALLBACK.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — HIST-01–05, NAV-06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt file ownership/contract → Sales projection và Chat/Calls projection riêng → tích hợp → permission regression.

## Acceptance gate

1. Customer view hiện đúng Deal/Quote/Order/Activities readable.
2. Chat/Call trước và sau conversion cùng dữ liệu nguồn.
3. Deal A không trộn với Deal B; scope hiển thị rõ.
4. History/list/detail/attachment cùng permission population; unknown không phải zero.

## Blocker / quyết định / evidence đầu vào

Chờ dependency và chốt history scope; phân công file trước khi code.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
