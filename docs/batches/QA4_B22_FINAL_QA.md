# QA4 + B22 · Final QA & UI blocker fixes

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 11–20/12 sau freeze (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 33, 35, 57, 58, 61 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử. Acceptance FR/SM theo tab ĐỐI CHIẾU BA · NGHIỆM THU.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Sau freeze; không thêm feature.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Regression và đo SM sau freeze, fix blocker trên branch gốc, UI 360px/Việt hóa lỗi chặn, role/E2E cuối; Việt hóa mở rộng hoãn hoặc trước freeze. Giữ QA4 + B22 cùng một dòng, không mở feature mới.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không thêm feature; ưu tiên công việc QA/tài liệu theo plan.

## Required context

- ID nguyên văn theo kế hoạch: EXT-01; QA-01/04; UX-01/02.
- ID tham chiếu/ứng viên: QA-01, QA-04, UX-01, UX-02. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-04](../workflows/WF_04_ZALO_CARE.md), [WF-05](../workflows/WF_05_MISSED_CALL_CALLBACK.md), [WF-06](../workflows/WF_06_CALL_AI_NOTE.md), [WF-07](../workflows/WF_07_WOOCOMMERCE_SYNC.md), [WF-08](../workflows/WF_08_ACTIVITY_REMINDER.md), [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md), [WF-10](../workflows/WF_10_N8N_AUTOMATION.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — chưa có BF chuyên biệt được xác nhận; không tự tạo contract.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — Các scenario phù hợp từng blocker; RT-01–06, CALL-01–07, HIST-01–05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Freeze scope → blocker triage → fix trên branch gốc → focused regression → manual final evidence.

## Acceptance gate

1. Lỗi chặn trong scope release đã sửa và regression có evidence.
2. Manual 360px/modal/bảng tiền và tiếng Việt màn hình ưu tiên.
3. Manual role/E2E CRM/CC và kênh LIVE được phép; phần hoãn ghi riêng.
4. Rà 32 FR và đo 6 SM theo tab [ĐỐI CHIẾU BA · NGHIỆM THU](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=5122027#gid=5122027); ghi tử số/mẫu số từng SM và PASS/FAIL/NOT RUN. SM-06 là 100% valid test cases workflow automation theo BA: ghi số case hợp lệ đạt / tổng case hợp lệ, không báo PASS/100% nếu chưa chạy. Giữ QA-04 evidence riêng.

## Blocker / quyết định / evidence đầu vào

Chờ freeze; EXT-01 là nhiều Company/Contact, không phải bug buffer. Giữ mã nhóm QA4 + B22 theo sheet, không tách scope tự động.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
