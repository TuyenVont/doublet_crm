# B16 · Email Inbox & Quick Replies

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 05–06/12 Inbox/Incoming (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 47, 48 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử. Điều kiện cũ của Sheets cần đồng bộ riêng.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Checkpoint Inbox/Incoming độc lập đã được owner duyệt 05/12; cần shared contract, rule owner/fallback cụ thể và mailbox QA được phép trước code. Email projection B03 tích hợp sau; không chờ toàn B03 ACCEPTED. Template/Quick Reply còn gate triển khai riêng dù mapping đã duyệt.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Email Inbox/Incoming trước: Communication đúng thread/hồ sơ và quyền. Owner duyệt identity 05/12: email chuẩn hóa có căn cứ đáng tin cậy; một hồ sơ hợp lệ/được phép thì link, nhiều hồ sơ hoặc thiếu căn cứ thì review, khách mới đủ điều kiện tạo một Lead nguồn Email. Không suy từ tên/domain; spam/bounce/auto-reply không tự tạo/gắn. Email projection B03 sau shared contract. EXT-22 Email Template và CC-06 Quick Reply đã duyệt mapping, triển khai sau gate riêng; EXT-24 vẫn Website Lead.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: EXT-24; CC-01, R2-04.
- ID tham chiếu: CC-01, R2-04; mapping EXT-22 Email Template và CC-06 Quick Reply được owner duyệt 05/12; EXT-24 thuộc Website Lead, giữ nguyên ID lịch sử trong kế hoạch. Các mapping khác chưa duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md).
- Workflow: [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — HIST-01, HIST-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Xác minh shared contract, rule owner/fallback và mailbox QA → Inbox/Incoming + thread/dedupe → Email projection B03 → template/quick reply khi gate triển khai đủ.

## Acceptance gate

1. Reply QUO-00002 xuất hiện đúng một lần trong Communication, đúng thread/hồ sơ; root cause thiếu reply QA được phân loại.
2. Khách mới đủ định danh tạo một Lead, khách cũ link đúng; retry/concurrent không tạo trùng.
3. Ambiguous/spam/bounce/auto-reply không tự tạo hoặc gắn sai.
4. Role, recipient, mailbox QA và thread đúng; Email projection B03 sau contract không mất lịch sử.
5. Template/Quick Reply chọn đúng nội dung, không tạo nguồn song song, chỉ khi mapping/policy được duyệt.

## Blocker / quyết định / evidence đầu vào

Mapping EXT-22/CC-06 và checkpoint Inbox/Incoming đã duyệt, nhưng gate `BLOCKED_SPEC` toàn batch còn vì rule owner/fallback chi tiết, shared contract, mailbox QA và phần template/quick reply chưa đủ điều kiện triển khai. Đề xuất fallback cần xác nhận trước code: hồ sơ cũ ưu tiên người phụ trách hợp lệ; Lead mới dùng default Sales owner cấu hình được; thiếu owner thì review, không auto-grant. Reply QUO-00002 tới Gmail nhưng chưa vào Communication QA, root cause chưa biết. Sheets tab CHẠY THEO BATCH còn ghi lịch sử “B03 ổn; có Email test”; cần owner đồng bộ điều kiện checkpoint mới ở Sheets riêng, task này không sửa Sheets.

## Checkpoint Inbox/Incoming — 2026-12-07

Worktree B16 đã đồng bộ `ecbb84b` và có shared contract cho B03. Trạng thái checkpoint là triển khai xong, chờ owner review và manual. Thư cần xác nhận fallback Administrator so với phương án 05/12 khi thiếu owner. Cần mailbox thử được phép cho E2E và kiểm lại QUO-00002. Phần Template/Quick Reply tiếp tục theo gate riêng. [Contract Email Inbox](../features/contact-center/EMAIL_INBOX_CONTRACT.md) · [Kết quả và checklist manual](../reviews/B16_REVIEW.md)

## Checkpoint hoàn thiện — 08/12/2026

Thư duyệt fallback thiếu cả hai owner vào Needs Review. Bản bàn giao trên `34c1909` bổ sung gửi chủ động, phân giải thread, read/unread, cấu hình và kiểm kết nối, recovery sau commit và đường Email của Quotation. Gate LIVE, browser, review và policy Template/Quick Reply còn mở. [Evidence và hướng dẫn manual](../reviews/B16_REVIEW.md)

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử đối chiếu 05/12

Reply QUO-00002 đã tới Gmail nhưng chưa vào Communication QA theo evidence 03/12; root cause chưa biết. Các nhóm acceptance hiện hành nằm ở mục phía trên.
