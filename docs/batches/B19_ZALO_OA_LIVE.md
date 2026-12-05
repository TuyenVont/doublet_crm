# B19 · Zalo OA LIVE

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 05/12 kiểm điều kiện; 08/12 LIVE có điều kiện (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 53 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B05b + OA test được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Webhook nhận/gửi thật, xác thực, token refresh và provider delivery.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: Zalo LIVE (R2-03).
- ID tham chiếu/ứng viên: R2-01, R2-02, R2-03, R2-06, EXT-19. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01, BF-RT-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — RT-01–06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Provider contract/auth → inbound → outbound delivery/token refresh → dedupe/permission.

## Acceptance gate

1. Webhook xác thực đúng; replay không nhân đôi Message/Lead.
2. Tin nhắn thật hiện đúng OA/thread, gửi và nhận provider-confirmed.
3. Token refresh và lỗi provider được ghi nhận, secret không lộ.
4. Manual LIVE có evidence; MOCK không được gọi LIVE.

## Blocker / quyết định / evidence đầu vào

Chờ LIVE credentials/approval và provider contract; R2-03 chỉ auto Lead, không đại diện toàn bộ LIVE.

## Verification & handoff

Mốc 08/12 có điều kiện: chỉ thử OA LIVE khi B05b scope cần thiết đạt, có OA/tài khoản và môi trường được phép. Thiếu điều kiện thì BLOCKED; giữ evidence MOCK riêng, không nâng LIVE.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
