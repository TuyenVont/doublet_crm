# QA1 · Core QA & demo buffer

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 05–10/12 xen kẽ; 10/12 liên thông (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 17; 47 (dự phòng) của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Ưu tiên batch lõi chưa đạt.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Sửa lỗi theo branch batch gốc; quay demo lõi đã đạt. Không thêm feature từ dòng 47 vào QA1.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không thêm feature; ưu tiên công việc QA/tài liệu theo plan.

## Required context

- ID nguyên văn theo kế hoạch: CRM-02, CRM-05, QA-03.
- ID tham chiếu/ứng viên: CRM-02, CRM-05, QA-03. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01, BF-02, BF-03, BF-04, BF-05.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — ID-01/02, NAV-02–05, HIST-03. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt dependency/spec → triển khai hoặc kiểm tra phần đúng scope theo thứ tự phụ thuộc → focused verification → handoff.

## Acceptance gate

1. Liệt kê blocker lõi và xử lý đúng batch/branch gốc.
2. Chạy focused regression cần thiết, không lặp evidence hợp lệ.
3. Có manual demo và video cho phần thực sự đạt.

## Blocker / quyết định / evidence đầu vào

Chờ; demo thủ công do người dùng thực hiện.

## Verification & handoff

Mốc 10/12: hồi quy liên thông CRM/WooCommerce/Email/Zalo/Calls/n8n/Telegram; ghi SHA, site, role, PASS/FAIL/NOT RUN/BLOCKED và phân biệt MOCK/LIVE. Không tự cấp phép chạy QA/site mutation từ mốc kế hoạch.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
