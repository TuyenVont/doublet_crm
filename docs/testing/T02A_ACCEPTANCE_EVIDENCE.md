# T02a — Bằng chứng nghiệm thu QA cô lập

- Chủ nhiệm Thư. Branch `fix/call-customer-context`, baseline `f5caa6c9ee97c165d915961e6cd6fff9bb5c93dc`.
- Checklist `CALL-01`, `CALL-02`, `CC-10`, `R2-02`, `CC-02`. Kết quả dưới đây thuộc lượt QA ngày 30/11/2026 với diff T02a.
- Báo cáo này khôi phục các kết quả đã ghi nhận trước khi checkpoint và báo cáo cũ trong worktree `/tmp/doublet-call-customer-context` không còn truy cập được. Các con số được giữ theo kết quả lịch sử. Bản ghi chi tiết và full diff T02a cũ không có trong lần khôi phục này.

| Phạm vi lịch sử | Kết quả | Bằng chứng đã ghi nhận |
| --- | --- | --- |
| Frappe runtime, QA cô lập | PASS | 50/50 test qua bốn suite `test_contact_center_calls`, `test_doublet_call_log`, `test_callback_task_permissions`, `test_doublet_call_ai_summary`. |
| Frontend, QA cô lập | PASS | 11/11 test frontend. |
| Chrome, QA cô lập | PASS | 6/6 nhóm browser ở phạm vi QA, bao gồm luồng Calls, Call Logs và Inbox MOCK. |
| AC01 Customer context | PASS | QA kiểm gọi khớp Lead, khớp Contact, trùng số và không khớp. Nhãn `Linked record type` thuộc diff Vue T02a đã được review. |
| AC02 Callback Task | PASS | QA kiểm lấy lại cùng Task ID từ cuộc gọi nhỡ và các luồng giao/xử lý Callback Task. |
| AC03 AI Call Assistant | PASS | QA dùng hai WAV DEMO, kiểm Transcript, Summary, Customer Needs, Next Steps và lưu Note của Administrator trên hồ sơ nguồn. |
| AC04 Permission enforcement | PASS | Administrator lưu Note thành công. Sales Manager và Sales User bị từ chối theo DocPerm hiện hành. |
| AC04 Nghiệp vụ lưu Note bằng Sales | NOT RUN | Cần Tuyền xác nhận quyền nghiệp vụ. Giữ DocPerm hiện hành. |
| AC05 Focused regression | PASS | Các suite và nhóm browser QA ở trên. |
| T02a trên site chính `:8000` | NOT RUN | Diff T02a chưa merge/deploy. [QA0 trên main](../batches/QA0_BASELINE_QA.md) theo dõi release `fc9c6db` riêng. |
| Company-only | NOT RUN | Ngoài nghiệm thu T02a. |
| LIVE | NOT RUN | QA dùng MOCK/DEMO. |
| Full regression 304 tests | NOT RUN | Lượt QA dùng focused suites ở trên. |

Các kịch bản dùng chung được ghi trong [Contact Center acceptance](CONTACT_CENTER_ACCEPTANCE.md) và [cross-module acceptance](CROSS_MODULE_ACCEPTANCE.md).

<a id="t02a-source-recovery"></a>
## Khả năng khôi phục source — 01/12/2026

| Hạng mục | Kết quả | Đối chiếu cục bộ |
| --- | --- | --- |
| Branch và baseline | PASS | `refs/heads/fix/call-customer-context` và Git object `f5caa6c9ee97c165d915961e6cd6fff9bb5c93dc` còn tồn tại. Có thể lấy lại checkout sạch của baseline ở một thư mục riêng. |
| Khôi phục working changes T02a | NOT RUN | Thư mục `/tmp/doublet-call-customer-context` vắng. Git vẫn giữ metadata worktree; index cũ khớp baseline. Reflog của branch chỉ ghi lúc tạo nhánh. Stash hiện có và ba commit unreachable đều thuộc lượt khác. Đối chiếu lịch sử file và blob unreachable chưa tìm thấy Vue có nhãn `Linked record type`. |
| Kiểm khả năng áp dụng final patch T02a | NOT RUN | Chưa tìm thấy `doublet-t02a-runtime.patch` hoặc final patch T02a tương ứng trong các thư mục workspace, tệp đính kèm và thư mục người dùng đã kiểm tra. Bind mount bench của QA T02a không còn thư mục app. `qa0-contact-center-fc9c6db.patch` chỉ chứa tài liệu QA0 và báo cáo T02a tái lập. |

Để xác nhận khôi phục đúng bộ thay đổi, cần final patch gốc hoặc bản sao source T02a. Khi có, đối chiếu `git apply --check` trên checkout riêng tại `f5caa6c`, rồi kiểm full diff và nhãn Vue đã review. Lượt QA0 chỉ đọc Git, index và mount; không thay branch hoặc metadata worktree T02a.

<a id="b04-recovery"></a>
## B04 T02a Recovery — 02/12/2026

Owner Thư. Branch `fix/call-customer-context`, baseline GitHub main `9efacf4ec4b656d659ec5756b17149807849b92b` (PR #41), worktree `~/frappe-crm/doublet-t02a-recovery`. Phạm vi `CALL-01`, `CALL-02`, `CC-10`. GitHub main được xác minh qua `git ls-remote`. B04 tái lập đổi nhãn đã review vì chưa tìm thấy final patch gốc T02a.

| Xác minh trên baseline mới và diff B04 | Kết quả | Bằng chứng |
| --- | --- | --- |
| Shared UI source, Calls và Call Logs | PASS | Cả hai child route vào `CallLogDetails.vue`. So byte với baseline xác nhận đúng một thay thế `Customer type` → `Linked record type`, giữ `DoubleT Lead`/`DoubleT Contact` và điều kiện `log.can_link`. Blob Git của component `36ce053b6e3a1599b32cebe4abb4241668cf3e25`. |
| Focused frontend | PASS 9/9 | Node 22.23.5, ba suite `activityContactCenterReport`, `activityPermissions`, `permissions`. Lệnh `node --test --experimental-test-isolation=none frontend/tests/{activityContactCenterReport,activityPermissions,permissions}.test.mjs`. |
| Production frontend build | PASS | Bản sao QA riêng, Yarn 1.22.22 `install --frozen-lockfile --non-interactive`, `npm run build` (Vite 5.4.21). Chunk `CallLogDetails-DgEyBKJ4.js` có nhãn mới, SHA-256 `f4698225c51a2c527b39c015f6bbc286a3b3b9202afe57ce34da2756d1de44a8`. Có cảnh báo peer dependency và kích thước chunk. |
| Preview QA HTTP | PASS | `127.0.0.1:18084` phục vụ đúng chunk đã hash, trả HTTP 200 tại bốn đường dẫn Calls/Call Logs × Lead/Contact. API MOCK chỉ đọc trả đúng fixture Lead/Contact và `can_link=true`. Windows loopback HTTP 200. |
| Browser manual | PASS 4/4 | Thư xác nhận Linked record type và hai lựa chọn Lead/Contact ở cả bốn lượt Calls/Call Logs trên preview với fixture tổng hợp. |
| Frappe runtime, role matrix, LIVE | NOT RUN | Lượt B04 này xác minh thay đổi nhãn frontend. Evidence T02a ngày 30/11 và QA0 ở trên giữ theo revision/site của từng lượt. |

Browser manual ở preview `http://127.0.0.1:18084`: vào `/doublet-crm/contact-center/calls` và `/doublet-crm/call-logs`. Trên mỗi trang, mở lần lượt B04 DEMO Lead và B04 DEMO Contact. Trong **Related customer**, xác nhận **Linked record type** và dropdown có đúng **Lead**, **Contact**. Chỉ mở dropdown, giữ fixture chỉ đọc.

Thư xác nhận browser manual và duyệt diff một dòng ngày 02/12/2026. Scope nghiệp vụ, schema và các file quyền giữ theo main. Bản backend chính và build phục vụ site chính vẫn theo evidence QA0. [Review B04](../reviews/B04_REVIEW.md).
