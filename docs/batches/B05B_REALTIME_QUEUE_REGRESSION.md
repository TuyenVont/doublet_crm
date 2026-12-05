# B05b · Realtime & Queue regression

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 08/12; UI hồi quy 09/12 (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 52 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B05 merge; test sớm, phần queue sau B17.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Chỉ sửa regression quyền queue, reconnect, chống mất/trùng.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CC-03, EXT-27, R2-06.
- ID tham chiếu/ứng viên: CC-03, EXT-27, R2-06. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-RT-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — RT-02–05, HIST-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Reconnect/dedupe → quyền queue/transfer theo dependency → regression.

## Acceptance gate

1. Vai trò chỉ thấy queue/thread được phép.
2. Disconnect/reconnect không mất/trùng message.
3. Transfer/revoke ngừng nhận dữ liệu; manual hai phiên.

## Blocker / quyết định / evidence đầu vào

Chờ dependency tương ứng; không làm lại B05 hoặc tự mở rộng queue policy.

## Verification & handoff

Mốc 08–09/12: Thư kiểm reconnect/quyền, queue/status, transfer và UI chat ở viewport hẹp. Chỉ đánh PASS các ca có evidence hai phiên/role; phối hợp Tuyền nếu đụng lookup/dialog chung.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
