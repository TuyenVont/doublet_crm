# B21 · n8n, Telegram & Webhook monitoring

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 07–08/12; 10/12 retest (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 55 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01 liên quan; checkpoint n8n/Telegram và R3-04 AI trong B21 đã duyệt. Cần shared event/API contract, endpoint/credential QA được phép và AI provider/budget/timeout/retention trước LIVE; không đợi toàn B08b ACCEPTED.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Owner duyệt 05/12: Thư sở hữu n8n/Telegram workflow, Tuyền sở hữu API nghiệp vụ CRM và scoring/Task B08b. Signed Lead webhook, scoped API, event schema/version, idempotency, notification, execution log, retry/loop guard và secret. R3-04 là checkpoint AI Agent tối thiểu trong B21 (Tuyền nghiệp vụ AI, Thư workflow), không phụ thuộc B13 mở rộng; CRM context tối thiểu đúng quyền, nhân viên duyệt trước gửi. BA SCP-13 R3 ưu tiên thấp/optional, không chặn lõi nếu thiếu key.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: R3-01, R3-03, R3-05.
- ID tham chiếu/ứng viên: R3-01, R3-03, R3-05, R2-06. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-10](../workflows/WF_10_N8N_AUTOMATION.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — chưa có BF chuyên biệt được xác nhận; không tự tạo contract.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — —. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Tuyền/Thư xác minh file/API list, shared event/API contract, QA endpoint → webhook/n8n/Telegram độc lập → Tuyền tích hợp API CRM với B08b → log/retry/security/retest. R3-04 checkpoint riêng: chốt provider/model/key/budget/timeout/retention trước LIVE; thiếu key chỉ mock/error có nhãn rõ.

## Acceptance gate

1. Lead event đúng schema/version, authentication và idempotency.
2. Workflow scoring/Task/Telegram chạy ca QA được phép sau tích hợp B08b.
3. Execution log ghi attempt/status; retry không lặp/loop.
4. API quyền tối thiểu, secret không lộ và dữ liệu không ra ngoài scope.
5. Có evidence workflow và ca lỗi/lặp, phân biệt MOCK/LIVE; R3-04 nếu chạy phải gợi ý đúng context, được nhân viên duyệt trước gửi, provider failure có log, không lộ secret.

## Blocker / quyết định / evidence đầu vào

Ownership đã duyệt: Tuyền API CRM, Thư workflow. Còn event schema/trigger/version, idempotency/signed auth/scope, retry/retention, endpoint/credential/QA được phép. R3-04 còn provider/model/key, budget/timeout, data/retention; thiếu key chỉ mock/error, không AI LIVE. Không sửa Frappe core hoặc chờ toàn B08b ACCEPTED.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử đối chiếu 05/12

Hướng ba luồng ưu tiên đã duyệt; acceptance hiện hành ở mục phía trên. Xem [WF-10](../workflows/WF_10_N8N_AUTOMATION.md).

## Checkpoint Telegram và QA — 2026-12-08

B21 mở rộng hạ tầng PR #50 với HMAC-SHA256, snapshot và key duy nhất theo revision, CRM callback có chữ ký để giữ chỗ/xác nhận Telegram, và Retry có guard. File workflow đã có để import. R3-02/scoring và Task của Tuyền dùng cùng Lead ID/key theo contract riêng. R3-04 vẫn thuộc checkpoint khác.

**Runtime n8n → Telegram LIVE: BLOCKED.** QA chưa có endpoint n8n, Bot Token hoặc Chat ID được phép. Bằng chứng automation và HTTP loopback dùng Telegram mô phỏng, trình bày riêng với import/runtime/manual. [Contract và workflow](../integrations/B21_TELEGRAM_CONTRACT.md) · [B21 FINALIZE evidence](../reviews/B21_REVIEW.md)
