# B21 · n8n, Telegram & Webhook monitoring

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 10/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 55.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01 + n8n/Telegram test được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Webhook Lead, notification, execution log, retry.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: R3-01, R3-03, R3-05.
- ID tham chiếu/ứng viên: R3-01, R3-03, R3-05, R2-06. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-10](../workflows/WF_10_N8N_AUTOMATION.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — chưa có BF chuyên biệt được xác nhận; không tự tạo contract.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — —. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Webhook contract → event/dispatch → n8n/Telegram → log/retry/security.

## Acceptance gate

1. Lead event tạo webhook có idempotency và authentication.
2. n8n gửi Telegram test thành công theo config được phép.
3. Execution log ghi đúng attempt/status; retry an toàn và đúng quyền.
4. Secret không lộ, không gửi ra ngoài ngoài scope; manual test có evidence.

## Blocker / quyết định / evidence đầu vào

Chờ LIVE credentials/approval; security/retention/retry policy và allowed endpoints phải chốt. Không sửa Frappe core.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
