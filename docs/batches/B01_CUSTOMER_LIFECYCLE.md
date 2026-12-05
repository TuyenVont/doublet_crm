# B01 · Customer Lifecycle

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền (Thư xác nhận rule)
- **Mốc dự kiến:** 30/11–01/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 6–10, 41.
- **Điều kiện đặc tả:** `RESUME / VERIFY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Rule Zalo đã thống nhất theo tab batch; giữ branch/checkpoint hiện tại.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Chat → nhận diện → Lead → Contact/Company/Deal tùy chọn; CRM core, chống trùng, permission và history continuity; sửa findings review còn mở.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không LIVE/realtime, Call Logs, Quotation/Order, unified timeline toàn bộ module, merge đa nguồn hoặc Contact–Company nhiều-nhiều.

## Required context

- ID nguyên văn theo kế hoạch: CRM-06, R2-03; CRM-02, CRM-05; CRM-01/03/04/07.
- ID tham chiếu/ứng viên: CRM-01, CRM-02, CRM-03, CRM-04, CRM-05, CRM-06, CRM-07, R2-03. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md), [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01, BF-02.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — ID-01–06, NAV-01/02, HIST-03. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Xác minh checkpoint → sửa findings còn mở → conversion/continuity → permissions → focused regression → handoff.

## Acceptance gate

1. Inbound MOCK khách mới/cũ/conflict/retry đúng identity contract.
2. Personal/Company conversion và optional Deal; links, provenance và history giữ sau reload.
3. Owner/assignment/share và rollback đúng quyền; không tạo master trùng khi concurrent conversion trong scope.
4. Sửa findings đã xác minh; focused regression và manual role/browser theo hướng dẫn.
5. Review, manual acceptance và merge được xác nhận trước bàn giao B02/B05.

## Blocker / quyết định / evidence đầu vào

RESUME; T01 PR #40 đã merge. Báo cáo B01 automated PASS nhưng review 5 findings chưa có evidence đóng; manual NOT RUN. Không cấp quyền toàn bộ chỉ để mở Lead; không tự chốt policy còn mâu thuẫn.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
