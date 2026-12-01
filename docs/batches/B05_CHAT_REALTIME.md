# B05 · Chat realtime

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 02/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 45.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01 merge, B04 ổn; QA0 đạt theo scope.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Socket.IO/DNS, realtime MOCK, fallback, dedupe và reconnect; không LIVE.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không OA LIVE.

## Required context

- ID nguyên văn theo kế hoạch: R2-02, R2-06.
- ID tham chiếu/ứng viên: R2-02, R2-06, EXT-19, CC-03. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-RT-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — RT-01–06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Event contract → after-commit/refetch → client dedupe/reconnect → transfer permissions → focused tests.

## Acceptance gate

1. Inbound cập nhật Inbox/thread mà không reload.
2. Event trùng và load older history không mất/trùng tin.
3. Reconnect/focus refetch theo quyền; transfer không rò preview.
4. Manual hai phiên, phân biệt MOCK và LIVE.

## Blocker / quyết định / evidence đầu vào

Chờ dependency; branch đề xuất feat/chat-realtime, cần xác minh. Contract event/permissions chưa được phép tự nới.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
