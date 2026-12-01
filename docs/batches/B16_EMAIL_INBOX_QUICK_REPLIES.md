# B16 · Email Inbox & Quick Replies

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 04–05/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 47, 48.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B03 ổn; có Email test được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Email Inbox trước, Email Template/Quick Reply sau; dùng Communication, đúng thread, quyền và hồ sơ.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: EXT-24; CC-01, R2-04.
- ID tham chiếu/ứng viên: CC-01, R2-04; EXT-22, CC-06 (ứng viên đúng nghĩa). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — HIST-01, HIST-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Email Inbox/thread trước → template/quick reply sau khi chốt ID và policy.

## Acceptance gate

1. Email nhận/gửi/reply đúng chuỗi Communication và hồ sơ.
2. Template/Quick Reply chọn đúng nội dung, không tạo nguồn dữ liệu song song.
3. Role và thread/recipient validation đúng; manual test bằng mailbox được phép.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC cho template/quick reply: EXT-24 là website lead, đề xuất EXT-22/CC-06; Email Inbox có thể tách checkpoint độc lập khi phạm vi được xác nhận. Chưa có test email được phép.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
