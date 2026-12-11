# B16 · Contract Email Inbox và Email → Lead

[Email và báo giá](EMAIL.md) · [WF-03](../../workflows/WF_03_QUOTATION_EMAIL.md) · [BF-01](../../architecture/BUSINESS_FLOW_CONTRACT.md#bf-01--inbox--leadcontact-và-customer-record) · [B03 Customer History](../../batches/B03_CUSTOMER_HISTORY.md)

Phạm vi `CC-01` / `SCP-07`, tương thích với Quotation Email `R2-04`. Contract mô tả checkpoint Inbox/Incoming trên `feat/b16-email-inbox`. Template/Quick Reply dùng gate triển khai riêng.

## Bật Email Inbox trên site

1. Chạy `bench --site <site> migrate` để tạo bốn Custom Field nội bộ trên `Communication` và Lead Source `Email`.
2. Chọn Email Account dùng riêng cho CRM. Bật incoming và outgoing trên cùng account. Ở cả account và IMAP folder, đặt Append To là `Communication` để Frappe lưu thư gốc và B16 phụ trách nhận diện. Bật scheduler và worker `short`.
3. Thêm cấu hình site với **tên record** Email Account và User phụ trách, dùng giá trị phù hợp với site:

   ```json
   {
     "doublet_email_inbox_accounts": {
       "CRM Sales Inbox": "sales-owner@example.com"
     },
     "doublet_email_inbox_default_owner": "sales-manager@example.com"
   }
   ```

   Với khách mới, dùng owner hợp lệ của mailbox, tiếp đến owner mặc định cấp site. Nếu cả hai không hợp lệ, giữ Communication trong Needs Review. Thư duyệt rule này ngày 08/12. Khi cấu hình rỗng, Frappe vẫn pull theo cấu hình gốc. Gán Email Account vào User Emails cho Sales User cần xử lý hàng chờ hoặc soạn thư mới từ mailbox đó.

   Inbox → Email → Settings hiển thị cấu hình incoming/outgoing của các mailbox được phép. Người có quyền sửa Email Account có thể kiểm kết nối riêng từng chiều và mở Email Account của Frappe để cập nhật cấu hình. Kết quả SMTP xác nhận kết nối tại thời điểm kiểm. Delivery dùng Email Queue và bằng chứng ở mailbox đích.

## Luồng dữ liệu và nhận diện

- `Email Account` → Frappe `Communication` Received → hook enqueue sau commit → nhận diện và lưu tham chiếu CRM → projection Email Inbox / B03.
- IMAP/POP dùng Message-ID theo từng mailbox. Thư thiếu Message-ID dùng SHA-256 của MIME. Hai lần pull cùng mailbox khóa cùng hàng `Email Account` trong giao dịch lưu. Worker giữ khóa giao dịch trên Lead Source `Email` để các thư đồng thời có cùng người gửi dùng cùng Lead, kể cả khi nhận qua hai mailbox. `Communication` vẫn là nguồn dữ liệu duy nhất của nội dung, tệp đính kèm, thư đi và thư đến.
- Email trùng nhiều Lead/Contact độc lập vào `Needs Review`. Lead và Contact được liên kết bởi `converted_contact` được coi là cùng một khách. Với một Deal mở duy nhất của khách, thư độc lập liên kết Deal đó. Khi có nhiều Deal mở, dùng Contact/Lead đã xác định. Thư thuộc chuỗi có hồ sơ đã xác minh giữ tham chiếu của chuỗi, bao gồm Quotation cũ khi địa chỉ người gửi và mailbox khớp.
- Thư có dấu hiệu spam, bounce, thư tự động hoặc danh sách gửi hàng loạt giữ bản gốc Frappe với projection `Ignored`. Với chuỗi đang xử lý, ưu tiên `In-Reply-To`, tiếp đến `References`. Chỉ dùng Subject cho thư có tiền tố reply, cùng người gửi, mailbox, hồ sơ và đúng một chuỗi ứng viên. Thư đến sau có thể nối với thư đến trước kể cả khi worker xử lý ngược thứ tự.
- Lead/Contact/Deal/Quotation lưu liên kết chính xác trên `reference_doctype` và `reference_name`. Các Custom Field nội bộ `custom_doublet_email_{state,thread,headers,fingerprint}` phục vụ projection. `thread` là tên Communication gốc, các trạng thái Inbox đang hiển thị là `Linked` và `Needs Review`. Migration không quét lại thư lịch sử. Email lịch sử có thể được nối khi một thư mới tham chiếu đích danh cùng hồ sơ và người nhận/người gửi.
- Hàng `Needs Review` giữ liên kết hồ sơ trống và hiển thị tại filter cùng tên. Sales có quyền mailbox hoặc Manager có thể đọc và reply trong hàng chờ theo địa chỉ gửi gốc. Link record yêu cầu quyền hàng chờ và quyền đọc/ghi Lead hoặc Contact có email khớp người gửi. Cả thread chuyển scope trong một giao dịch. Khi From và địa chỉ Frappe dùng làm sender khác nhau, thư vào review và Inbox chặn reply/link qua địa chỉ chưa xác minh.

## API projection cho B03

Các endpoint có tiền tố `/api/method/doublet_crm.email_inbox.`. Frappe bọc kết quả trong `message`. Dùng cùng API khi mở Inbox hoặc nhúng Email trong màn hình chi tiết. B03 có thể dùng projection Lead, Contact, Deal hoặc Quotation. Với Company, chỉ tổng hợp các hồ sơ cụ thể mà B03 đã kiểm quyền và gọi riêng từng scope.

| Endpoint | Tham số | Kết quả |
| --- | --- | --- |
| `list_threads` GET hoặc POST | `search`, `status` (`Linked`, `Needs Review` hoặc rỗng), `read_status` (Read/Unread hoặc rỗng), `offset=0`, `reference_doctype` và `reference_name` nếu nhúng vào hồ sơ | `{items, next_offset}`. Mỗi item có `name` (thread ID), `channel`, `mailbox`, `subject`, `sender`, `sender_full_name`, `communication_date`, `identity_status`, `reference_doctype`, `reference_name`, `can_reply`. |
| `get_thread` GET hoặc POST | `thread`, `offset=0`; tiếp tục bằng `next_offset` | Các trường tóm tắt và `messages` theo thời gian trong từng trang. Trang đầu chứa thư mới nhất. Message gồm `name`, `sent_or_received`, `sender`, `sender_full_name`, `recipients`, `subject`, `communication_date`, `content`, `message_id`, `in_reply_to`, `reply_to`, `delivery_status`, `attachments`. |
| `reply` POST | `thread`, `communication` (thư Received thuộc chuỗi), `body` (plain text), `request_id` (UUID ổn định khi retry) | `{communication}`. Tạo một Communication Sent và một Email Queue, với In-Reply-To/References phù hợp. Retry cùng thread, cùng User và UUID trả lại Communication đã tạo. |
| `mailbox_settings` GET/POST | Không có tham số | Mailbox trong scope, cờ incoming/outgoing, awaiting password, số lần lỗi và quyền mở cấu hình. |
| `check_connection` POST | `mailbox` | Yêu cầu quyền sửa Email Account đã bật cho B16. Trả về Connected, Disabled hoặc Connection failed cho từng chiều. |
| `customer_address` GET/POST, `compose` POST | Cả hai nhận `reference_doctype`, `reference_name`. Compose nhận thêm `mailbox`, `recipient`, `subject`, `body`, `request_id`. | CRM lấy địa chỉ từ Lead/Contact được đọc và ghi. Compose kiểm lại địa chỉ người dùng đã xem, quyền mailbox và gửi qua Email Queue. Thread hiển thị ngay sau commit. |
| `set_read` POST | `thread`, `communication` (receipt_message), `read` (0/1) | Cập nhật _seen của người hiện tại trên thư nhận gần nhất hoặc thư đi khi chưa có thư nhận. GET detail trả về receipt_message và unread. |
| `link_record` POST | `thread`, `reference_doctype`, `reference_name` | Gắn thread Needs Review vào Lead/Contact đã xác minh. Kiểm quyền mailbox và hồ sơ đích. |

Worker phục hồi hằng giờ đưa Communication đã được MIME hook ghi fingerprint nhưng còn thiếu projection vào lại queue. Thư báo giá mới từ mailbox B16 xuất hiện trong Inbox ngay khi queued. API gửi/reply báo giá nhận thêm `request_id` tùy chọn. Client CRM giữ nguyên ID khi retry cùng lượt gửi. Cột fingerprint của thư đi báo giá lưu khóa request có tiền tố `request-`. Fingerprint thư đến vẫn là SHA-256 của MIME.

- Deep link dùng route `Inbox`, query `{ channel: 'email', thread: '<Communication gốc>' }`. URL tương ứng là `/doublet-crm/contact-center/inbox?channel=email&thread=…`.
- Backend kiểm lại quyền từng hồ sơ và chuỗi. Sales User cần read hồ sơ để xem và write để reply. Thư chưa gắn chỉ xuất hiện theo quyền mailbox đã nêu; Guest nhận 403. API từ chối reply dùng Communication nằm ngoài chuỗi. Reply dùng địa chỉ người gửi hợp lệ của thư gốc.
- Dùng `can_reply` từ chi tiết thread và `reply_to` của message để hiển thị nút Reply. Reader cần render `content` trong component email có bộ lọc HTML. Tệp đính kèm đi theo quyền File của Frappe. Giữ `Unknown` khi Email Queue và delivery status thiếu bằng chứng.
- API Quotation/Lead/Deal `get_record_emails` vẫn dùng được cho lịch sử cũ và workflow hiện tại. Projection B16 dùng exact reference để tránh gộp thư của hai Deal cùng khách.

Khi đọc một hồ sơ, gọi `list_threads` với cả hai trường scope. Dùng `get_thread` theo ID mỗi kết quả và tiếp tục phân trang bằng `next_offset`. Với Deal, dùng exact Deal scope. Với Contact/Company tổng hợp, chỉ thêm exact scope của hồ sơ liên quan đã xác minh bằng link CRM và kiểm quyền. Dedupe theo `name` của Communication, giữ link tới bản gốc. Chi tiết triển khai, kết quả QA và manual checklist nằm trong [B16 review](../../reviews/B16_REVIEW.md).
