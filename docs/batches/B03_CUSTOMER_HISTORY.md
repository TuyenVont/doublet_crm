# B03 · Customer History

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền + Thư
- **Mốc dự kiến:** 05–06/12 (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 16, 46 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B01+B02+B04+B05 liên quan; Tuyền tích hợp shared API, cùng Thư xác minh file/API list và quyền trước code. Email projection sau B16 Inbox contract; không đợi toàn B16 ACCEPTED cho Sales/Activity độc lập.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Contact/Company là lịch sử tổng thể đúng quyền; Deal chỉ dữ liệu thuộc Deal. Owner duyệt 05/12: Tuyền Sales/Activity và tích hợp shared API; Thư Chat/Calls/Email. Projection từ source records, không copy. Chat/Calls merge #46 là evidence lịch sử, chỉ hồi quy phần tích hợp thay đổi.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CRM-05, EXT-31; R2-02, R2-03.
- ID tham chiếu/ứng viên: CRM-05, EXT-31, R2-02, R2-03, ACT-02. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md), [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-04](../workflows/WF_04_ZALO_CARE.md), [WF-05](../workflows/WF_05_MISSED_CALL_CALLBACK.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — HIST-01–05, NAV-06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Tuyền/Thư xác minh file/API list, shared contract, quyền/test contract → Sales/Activity projection và B16 Inbox/Incoming độc lập theo gate riêng → Email projection tích hợp sau contract → permission regression. Không chạy lại Chat/Calls đã merge nếu không có thay đổi ảnh hưởng.

## Acceptance gate

1. Contact/Company hiện Deal/Quotation/Order/Activity đúng quyền và mở đúng nguồn.
2. Chat/Calls/Email trước và sau conversion liên tục, không trùng; regression Chat/Calls #46 chỉ khi ảnh hưởng.
3. Hai Deal cùng Lead không lẫn lịch sử; Deal chỉ hiện dữ liệu của Deal đó.
4. History list/detail/attachment cùng permission population; thiếu dữ liệu không thành zero.
5. Email History projection và E2E/role theo shared contract đã chốt; chưa đạt khi baseline Email History chưa phân loại.

## Blocker / quyết định / evidence đầu vào

Hướng history scope và người tích hợp API (Tuyền) đã duyệt. Còn xác minh file/API list, quyền/test contract và Email History baseline; B16 mailbox/rule owner cụ thể là gate riêng, không tạo vòng chờ toàn batch.

## Handoff Email từ B16

Tuyền dùng projection `list_threads` với exact `reference_doctype` và `reference_name`, sau đó mở `get_thread` hoặc deep link Inbox bằng thread ID. Deal chỉ gọi scope của Deal. Khi Contact/Company tổng hợp nhiều hồ sơ được phép, giữ nguồn và quyền của mỗi scope, dedupe theo Communication. Việc nhúng Email và kiểm role/browser trên B03 còn pending. [Contract API Email](../features/contact-center/EMAIL_INBOX_CONTRACT.md#api-projection-cho-b03)

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử đối chiếu 05/12

Chat/Calls đã merge #46; handoff báo manual 6/6 và backend 4/4, owner miễn review độc lập bản sửa cuối, không ghi REVIEW PASS. Không thay checkpoint của các worktree nghiệp vụ.
