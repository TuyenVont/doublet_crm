# B13 · AI Reporting & Deal/Chat Assistance

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** B13 mở rộng dự phòng trước freeze; R3-04 n8n AI mục tiêu chốt 08/12 (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 28 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B13 mở rộng cần B18 + Chat ổn và AI key được phép. R3-04 checkpoint B21 đã duyệt 05/12, không phụ thuộc B13; không mở B13 để thay thế.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

AI diễn giải báo cáo và gợi ý tư vấn Deal/Chat trong B13 mở rộng, timeout và budget theo cấu hình. R3-04 đã được owner duyệt là checkpoint B21 riêng: Tuyền nghiệp vụ AI, Thư workflow n8n, nhân viên duyệt trước gửi. Provider/model/key/budget/timeout/data/retention vẫn chờ chốt trước LIVE.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: REP-13, R3-04.
- ID tham chiếu/ứng viên: REP-13, R3-04. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-09.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — REP-02/04. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt scope B13 mở rộng, provider/key/budget/dữ liệu và quyền → triển khai B13 chỉ khi đủ gate → focused verification → handoff. R3-04 theo B21 riêng.

## Acceptance gate

1. AI báo cáo chỉ dựa trên số liệu đã kiểm chứng và caller scope.
2. Gợi ý/tóm tắt đúng Deal/Chat và để người dùng review trước gửi.
3. Budget/timeout/error/log theo cấu hình được duyệt, không lộ secret hoặc dữ liệu ngoài quyền.
4. R3-04 thuộc acceptance checkpoint B21 (n8n context, human approval, provider failure/evidence); không dùng nó để đánh PASS B13 mở rộng.

## Blocker / quyết định / evidence đầu vào

Chờ AI key/approval cho B13 mở rộng; chốt budget/ngày, model, timeout, dữ liệu gửi/retention. Checkpoint R3-04 B21 đã duyệt scope nhưng chưa có LIVE authorization; không tự gửi phản hồi hoặc đổi ID.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử đối chiếu R3-04 — checkpoint nay đã duyệt trong B21

Mốc thảo luận 08/12. Call AI Summary/AI Reporting nội bộ không thay AI Agent n8n. Owner duyệt checkpoint B21 ngày 05/12; chi tiết provider/QA vẫn pending, không tạo ID mới.
