# Nghiên cứu Quản trị Chất lượng Dữ liệu (Data Hygiene) & Định hướng Làm giàu Dữ liệu (Data Enrichment) trong DoubleT CRM

---

## 1. Tổng quan bài toán Chất lượng Dữ liệu (Data Quality) trong CRM Đa kênh

Trong mô hình CRM hiện đại phục vụ doanh nghiệp vừa và nhỏ (SMEs), dữ liệu khách hàng không còn được nhập thủ công từ một điểm duy nhất mà chảy liên tục theo thời gian thực từ nhiều kênh tương tác độc lập. Tại **DoubleT CRM**, hồ sơ khách hàng (`DoubleT Lead`, `DoubleT Contact`, `DoubleT Company`) được hình thành và cập nhật từ bốn luồng thu thập chính:

1. **Web Form công khai (`/lead-form`):** Khách hàng tiềm năng tự điền Họ tên, Số điện thoại, Email, Tên công ty kèm tham số chiến dịch (`utm_source`, `utm_medium`, `utm_campaign`).
2. **Zalo Official Account (`DoubleT Conversation`):** Webhook sự kiện đẩy tin nhắn vào hệ thống chỉ mang theo định danh kỹ thuật của nền tảng (`oa_id`, `external_user_id`) và tên hiển thị Zalo, thường chưa có ngay Số điện thoại hoặc Email chuẩn.
3. **Email đa hộp thư (`Communication`):** Luồng thư đến từ nhiều địa chỉ gửi khác nhau, chữ ký tự do, hoặc một luồng trao đổi (thread) có nhiều người cùng tham gia (CC/Reply) chưa khớp duy nhất với một hồ sơ trong CRM.
4. **Thương mại điện tử WooCommerce (`DoubleT WooCommerce Order` / `DoubleT WooCommerce Log`):** Khách đặt hàng trực tuyến có thể nhập biến thể định dạng số điện thoại (`+84...` so với `0...`), dùng email cá nhân khác với email công ty đã lưu trong CRM, hoặc trùng email giữa nhiều bản ghi `DoubleT Contact`.

Sự phân mảnh của bốn kênh đầu vào trên tạo ra **ba thách thức cốt lõi về chất lượng dữ liệu (Data Quality)**:

- **Xung đột & Mơ hồ định danh (Identity Ambiguity & Conflict):** Bản ghi tương tác phát sinh nhưng chưa đủ căn cứ gắn tự động vào hồ sơ gốc, hoặc khớp đồng thời với nhiều hồ sơ (ví dụ một hội thoại Zalo vừa khớp một `DoubleT Lead` vừa khớp một `DoubleT Contact`, hoặc đơn hàng WooCommerce có email trùng nhiều liên hệ). Nếu hệ thống tự động gán mù quáng (*blind auto-linking*), lịch sử giao dịch sẽ bị gắn nhầm chủ thể.
- **Trùng lặp bản ghi xuyên kênh (Cross-channel Duplication):** Cùng một khách hàng tương tác qua Zalo rồi điền Web Form hoặc mua trên WooCommerce dễ sinh ra nhiều hồ sơ rời rạc. Hệ quả trực tiếp là làm sai lệch báo cáo phễu chuyển đổi Marketing (ROI/ROAS), phân mảnh bức tranh Khách hàng 360°, và khiến hai nhân viên Sales cùng chăm sóc chồng chéo một khách hàng.
- **Hồ sơ thiếu chiều sâu thông tin B2B (Sparse Customer Profile):** Để tối ưu tỷ lệ chuyển đổi trên thiết bị di động, biểu mẫu thu Lead chỉ yêu cầu các trường tối thiểu (Họ tên, SĐT). Nhân viên kinh doanh phải mất nhiều thời gian tra cứu thủ công thông tin pháp nhân, mã số thuế, quy mô và lĩnh vực hoạt động trước khi phân loại phân khúc (`Retail` / `Wholesale`) và lập báo giá.

Để giải quyết triệt để bài toán này, DoubleT CRM xây dựng sẵn phân hệ **Data Hygiene** theo triết lý *"Kiểm soát định danh tập trung — Gộp mềm không mất mát dữ liệu — Phân quyền phê duyệt chặt chẽ"*, đồng thời thiết kế kiến trúc mở hướng tới **Data Enrichment** bất đồng bộ.

---

## 2. Hiện trạng phân hệ Data Hygiene trong DoubleT CRM

Phân hệ Data Hygiene đã được triển khai hoàn chỉnh trên giao diện SPA tại `frontend/src/pages/DataHygieneView.vue` (đường dẫn `/data-hygiene`) và tầng dịch vụ backend tại `doublet_crm/api/duplicate_merge.py`. Toàn bộ quy trình làm sạch dữ liệu được tổ chức thành 3 không gian làm việc thống nhất:

```mermaid
flowchart LR
    subgraph Channels["Nguồn dữ liệu Đa kênh"]
        Z["Zalo OA<br/>(DoubleT Conversation)"]
        E["Inbound Email<br/>(Communication)"]
        W["WooCommerce Webhook<br/>(DoubleT WooCommerce Log)"]
        CRM["Hồ sơ CRM<br/>(Lead / Contact / Company)"]
    end

    subgraph Hygiene["Phân hệ Data Hygiene (/data-hygiene)"]
        NR["Tab 1: Needs Review<br/>Hàng chờ xác thực định danh"]
        DD["Tab 2: Duplicate Detection<br/>Quét trùng Definite & Probable"]
        MR["Tab 3: Merge Requests<br/>Phê duyệt & Soft-Merge"]
    end

    subgraph Audit["Bảo toàn & Kiểm toán"]
        RP["Lossless Reparenting<br/>(Deals, Orders, Chats, Tasks...)"]
        SM["Soft-Merge Marker<br/>(merged_into, merged_at)"]
        ML["Audit Snapshot<br/>(DoubleT Duplicate Merge Log)"]
    end

    Z --> NR
    E --> NR
    W --> NR
    CRM --> DD
    DD -->|"Compare & Merge / Keep Separate"| MR
    MR -->|"Manager Approve"| RP --> SM --> ML
```

### 2.1. Hàng chờ xác thực định danh đa kênh (Unified Needs Review)

Thay vì buộc nhân viên phải mở rời rạc từng màn hình cấu hình kênh để tìm lỗi khớp khách hàng, Tab **Needs Review** gọi API `get_unified_needs_review` tổng hợp thời gian thực các tương tác chưa định danh rõ ràng kèm bộ đếm KPI tổng và theo từng kênh (`Total Needs Review`, `Zalo OA`, `Email`, `WooCommerce`), bộ lọc kênh, tìm kiếm từ khóa và nút **Open & Resolve** điều hướng sâu (*deep-link*) về đúng ngữ cảnh xử lý:

- **Kênh Zalo OA (`_zalo_needs_review_items`):** Truy vấn qua `frappe.get_list` (tôn trọng quyền hội thoại) các `DoubleT Conversation` có `identity_status` thuộc `Pending` hoặc `Conflict`, hoặc chưa gắn `lead`/`contact`. Hệ thống phân biệt rõ lý do chờ gắn khách mới với trường hợp xung đột gắn đồng thời cả Lead lẫn Contact, điều hướng thẳng tới `/contact-center/inbox?conversation=<id>`.
- **Kênh Email (`_email_needs_review_items`):** Gom nhóm theo luồng hội thoại (`thread`) trên `Communication` có trạng thái định danh `Needs Review` thuộc các hộp thư mà người dùng hiện tại được phép truy cập (`email_inbox._queue_accounts`), điều hướng tới `/contact-center/inbox?channel=email&thread=<id>`.
- **Kênh WooCommerce (`_woocommerce_needs_review_items`):** Lọc các bản ghi `DoubleT WooCommerce Log` có `status = "Needs Review"` và `error_code = "identity_review"` chưa được giải quyết trong `DoubleT WooCommerce Resolution`, còn hiệu lực thử lại (`retry_expires_at`, `retry_deadline`) và còn lưu `retry_payload` mã hóa. Đặc biệt, kênh này được bảo vệ theo RBAC: chỉ `System Manager` mới xem và truy cập được danh sách log tích hợp (`/settings/integrations/woocommerce?log=<id>`); đối với `Sales User` và `Sales Manager`, thẻ KPI hiển thị trạng thái `Restricted` nhằm không làm lộ payload hệ thống.

### 2.2. Phát hiện trùng lặp đa tiêu chí (Multi-criteria Duplicate Detection)

Tab **Duplicates** (`scan_duplicates` và `get_record_duplicates`) hỗ trợ quét trùng trên ba thực thể cốt lõi: `DoubleT Contact`, `DoubleT Company` và `DoubleT Lead` (chỉ quét các bản ghi đang hoạt động có `ifnull(merged_into, '') = ''`, giới hạn an toàn `MAX_SCAN_RECORDS = 500` bản ghi cập nhật gần nhất).

1. **Chuẩn hóa khóa so khớp phù hợp đặc thù Việt Nam:**
   - `normalize_email`: Cắt khoảng trắng, chuyển chữ thường, kiểm tra cấu trúc `local@domain`.
   - `normalize_phone`: Loại bỏ toàn bộ ký tự phi chữ số (dấu cách, dấu gạch, dấu ngoặc) và tự động quy đổi đầu số quốc tế Việt Nam `84xxxxxxxxx` (11 chữ số) về chuẩn nội địa `0xxxxxxxxx` (tối thiểu 8 chữ số).
   - `normalize_tax_id`: Xóa khoảng trắng và dấu gạch nối trong Mã số thuế (ví dụ MST chi nhánh `0312345678-001`), chuyển in hoa.
   - `normalize_name`: Thu gọn khoảng trắng thừa và chuẩn hóa chữ thường cho tên cá nhân/doanh nghiệp.
2. **Thuật toán Hash Bucketing tránh quét vét cạn $O(N^2)$:** Các bản ghi được băm vào các nhóm khóa có tiền tố (`e:` email, `p:` điện thoại, `t:` mã số thuế, `cn:` tên công ty, `n:` họ tên). Hệ thống chỉ so sánh từng cặp bên trong các bucket có từ 2 phần tử trở lên và sinh khóa cặp chuẩn hóa bất biến `_pair_key` (`<EntityType>:<min_id>:<max_id>`).
3. **Phân tầng mức độ tin cậy (`match_confidence`):**
   - **`Definite` (Trùng chắc chắn):** Trùng Email chuẩn hóa, trùng Số điện thoại chuẩn hóa, hoặc trùng Mã số thuế (`tax_id` đối với `DoubleT Company`).
   - **`Probable` (Nghi ngờ trùng):** Trùng `company_name` chuẩn hóa (đối với `DoubleT Company`), trùng Họ tên kèm cùng Công ty (hoặc cùng rỗng Công ty đối với `DoubleT Contact`), hoặc trùng đồng thời Họ tên và `company_name` (đối với `DoubleT Lead`).
4. **Cơ chế loại trừ cặp hợp lệ (`Keep Separate`):** Trong thực tế B2B, hai nhân viên cùng công ty có thể dùng chung số điện thoại tổng đài. Người dùng có quyền đọc cả hai hồ sơ có thể bấm **Keep Separate** (`dismiss_duplicate_pair`), nhập lý do bắt buộc ($\le 500$ ký tự) để lưu trạng thái `Dismissed` vào `DoubleT Duplicate Merge Request` kèm bản ghi kiểm toán `Kept Separate`, giúp các lần quét sau tự động bỏ qua cặp này.

### 2.3. Quy trình Phê duyệt, Phân quyền RBAC & Động cơ Soft-Merge Kiểm toán

Khác với nhiều công cụ gộp xóa cứng dễ gây mất dữ liệu không thể khôi phục, DoubleT CRM cài đặt cơ chế **Approval-gated Transactional Soft-Merge** thông qua hai DocType chuyên trách là `DoubleT Duplicate Merge Request` và `DoubleT Duplicate Merge Log`:

- **Chốt chặn toàn vẹn nghiệp vụ trước khi gộp (`_validate_merge_pair`):**
  - Cảnh báo (`warnings`) khi gộp hai `DoubleT Contact` đang thuộc hai `DoubleT Company` khác nhau.
  - Chặn cứng (`blocking_errors`) nếu hai `DoubleT Contact` đang liên kết tới hai `external_customer_id` khác nhau trên cùng một kết nối WooCommerce (`DoubleT WooCommerce Customer`), hoặc khi gộp hai `DoubleT Lead` đều đã chuyển đổi (`CONVERTED`), hoặc khi chọn bản ghi chính là Lead chưa chuyển đổi trong khi bản ghi phụ đã chuyển đổi (yêu cầu đảo chiều Primary để giữ nguyên liên kết chuyển đổi).
- **So sánh trường trực quan & Phân quyền RBAC 2 cấp (`preview_merge`, `create_merge_request`):**
  - **Sales User:** Chỉ được quét và đề xuất gộp trên các bản ghi mình có quyền đọc (`_can_read_pair`). Khi mở hộp thoại `MergeComparisonModal`, Sales User được chọn giữ giá trị từng trường nằm trong danh sách cho phép (`MERGE_FIELD_ALLOWLIST`), nhưng **bị ẩn và cấm ghi đè trường chủ sở hữu** (`contact_owner`, `company_owner`, `lead_owner`). Yêu cầu được tạo ở trạng thái `Pending` và tự động gửi `Notification Log` tới toàn bộ quản lý đang hoạt động. Sales User chỉ thấy yêu cầu do chính mình tạo (`merge_request_permission_query`) và chỉ có quyền hủy (`cancel_merge_request`) khi còn `Pending`.
  - **Sales Manager / System Manager:** Có quyền xem toàn bộ yêu cầu gộp, phê duyệt kèm thực thi (`approve_merge_request`), từ chối kèm lý do (`reject_merge_request`, tự động thông báo lại cho người đề xuất), hoặc phê duyệt và gộp ngay trong một bước (`auto_approve_and_execute = 1`).
- **Thực thi Soft-Merge an toàn giao dịch (`_execute_merge_locked`):**
  1. **Khóa bi quan chống tranh chấp (Deadlock-free Row Locking):** Khóa `SELECT ... FOR UPDATE` hai bản ghi theo thứ tự từ điển của ID, đồng thời khởi tạo điểm lưu giao dịch `SAVEPOINT doublet_duplicate_merge`. Nếu bất kỳ bước con nào lỗi, toàn bộ thay đổi được `ROLLBACK TO SAVEPOINT` và ghi trạng thái `Failed` kèm thông điệp lỗi để Manager có thể `execute_merge` lại.
  2. **Chuyển dịch toàn bộ liên kết con không mất mát (`_reparent_all`):** Tự động cập nhật khóa ngoại từ bản ghi trùng sang bản ghi chính trên toàn bộ hệ sinh thái: `DoubleT Deal`, `DoubleT Deal Contact` (hợp nhất vai trò trùng và bảo toàn cờ `is_primary`), bảng con đa công ty `DoubleT Contact Company` (đảm bảo bất biến tối đa một công ty chính `is_primary = 1`), `DoubleT Quotation`, `DoubleT Order`, `DoubleT Lead`, `DoubleT Conversation` (kèm ghi sự kiện lịch sử `Link Customer` trong `zalo_workflow`), `DoubleT Conversation CSAT`, các bảng WooCommerce, Lead Assignment/n8n Logs, cùng toàn bộ liên kết động (`DoubleT Task`, `DoubleT Note`, `DoubleT Appointment`, `DoubleT Call Log`, `Communication`, `Comment`, `File`).
  3. **Đánh dấu mềm (Soft-Merge) & Lưu vết Snapshot (`DoubleT Duplicate Merge Log`):** Bản ghi trùng không bị xóa vật lý khỏi cơ sở dữ liệu mà được gán `merged_into = primary_doc.name` và `merged_at = now_datetime()` (riêng `DoubleT Lead` chưa convert được chuyển trạng thái sang `JUNK`). Đồng thời hệ thống lưu trọn vẹn ảnh chụp trước/sau gộp (`before_snapshot_json`, `after_snapshot_json`) và thống kê số lượng bản ghi con đã chuyển (`reparent_counts_json`) phục vụ kiểm toán.

---

## 3. Đối chiếu chi tiết với HubSpot, Salesforce và Bitrix24

Bảng dưới đây đối chiếu trực tiếp năng lực quản trị chất lượng dữ liệu hiện có của **DoubleT CRM** với ba nền tảng CRM tiêu biểu trên thị trường quốc tế và Việt Nam:

| Tiêu chí đối chiếu | HubSpot CRM | Salesforce Sales Cloud | Bitrix24 CRM | DoubleT CRM (Hiện trạng) |
|---|---|---|---|---|
| **1. Cơ chế phát hiện trùng lặp** | Khớp chính xác Email/Domain ở gói cơ bản; quét AI/ML định kỳ theo tên, SĐT ở gói Operations Hub trả phí. | Cấu hình *Matching Rules* (Exact / Fuzzy) & *Duplicate Rules* cảnh báo hoặc chặn ngay lúc lưu bản ghi. | Quét thủ công hoặc theo lịch dựa trên Họ tên, SĐT, Email, MST/Tên công ty theo từng người dùng. | Hash bucketing thời gian thực phân 2 tầng **`Definite`** (Email, SĐT chuẩn hóa `+84`→`0`, MST) và **`Probable`** (Tên + Công ty) trên Lead, Contact, Company. |
| **2. Hàng chờ xử lý định danh đa kênh** | Không có hàng chờ định danh hợp nhất; hội thoại lạ tự tạo Contact mới trong Conversations Inbox. | Xử lý rời rạc theo từng connector (Email-to-Case, Messaging Session) và yêu cầu cấu hình Flow phức tạp. | Open Channels tự tạo Lead/Contact mới hoặc ghép theo SĐT; ít cơ chế hàng chờ duyệt xung đột. | **Có Tab `Unified Needs Review` riêng:** gom tập trung hội thoại Zalo OA (`Pending`/`Conflict`), Email (`Needs Review`) và WooCommerce (`identity_review`) kèm deep-link. |
| **3. Chiến lược Gộp: Auto-Merge vs Approval / Soft-Merge** | Gộp trực tiếp bởi người có quyền Edit; xóa/ẩn bản ghi phụ (khó khôi phục sau khi gộp). | Gộp trực tiếp (tối đa 3 bản ghi/lần); bản ghi phụ bị chuyển vào Recycle Bin rồi xóa vĩnh viễn sau 15 ngày. | Hỗ trợ cả *Auto-Merge* khi khớp hoàn toàn và gộp thủ công chọn trường; bản ghi phụ bị xóa vật lý. | **Approval-gated Soft-Merge:** Sales User đề xuất → Manager duyệt; khóa `FOR UPDATE` + `SAVEPOINT`; giữ bản ghi phụ với `merged_into`/`merged_at` (không xóa cứng). |
| **4. Bảo toàn liên kết & Truy vết kiểm toán (Audit)** | Chuyển timeline sang bản ghi chính; lịch sử audit trường trước khi gộp hạn chế ở gói thấp. | Reparent các đối tượng con chuẩn; không lưu sẵn snapshot JSON đối chiếu trước/sau mặc định. | Chuyển Deal/Activity sang hồ sơ chính; nhật ký sự kiện ở mức cơ bản, không lưu snapshot chi tiết. | **Lossless Reparenting 15+ bảng liên kết** (kể cả child table đa công ty, Zalo chat event, WooCommerce) + lưu `before/after_snapshot_json` & `reparent_counts_json`. |
| **5. Phân quyền (RBAC) trong làm sạch dữ liệu** | Quyền *Merge* gắn theo Object Edit permission; khó tách riêng vai trò "Người đề xuất" và "Người phê duyệt". | Phân quyền rất chi tiết qua Profile/Permission Set (Delete trên bản ghi phụ để được phép Merge). | Phân quyền theo Role CRM (Read/Update/Delete); nhân viên có quyền xóa là có thể gộp trực tiếp. | **Tách bạch 2 tầng rõ ràng:** Sales User chỉ đề xuất trong phạm vi đọc và không được đổi Owner; chỉ Sales/System Manager được duyệt gộp; WooCommerce Log giới hạn cho System Manager. |
| **6. Hỗ trợ đặc thù dữ liệu Việt Nam** | Không tích hợp sẵn Zalo OA gốc; chuẩn hóa SĐT `+84`/`0` cần workflow chuẩn hóa riêng. | Không hỗ trợ Zalo OA bản địa; kiểm tra MST Việt Nam phải tự phát triển Apex/Validation. | Có hệ sinh thái đối tác Zalo tại VN nhưng chuẩn hóa MST và đối soát xung đột đa kênh còn hạn chế. | **Thiết kế bản địa hóa:** Chuẩn hóa sẵn đầu số `84`→`0`, chuẩn hóa MST (`tax_id`), tích hợp gốc Zalo OA, Email và WooCommerce. |
| **7. Mức độ phù hợp với SMEs Việt Nam** | Giao diện trực quan nhưng chi phí tăng rất nhanh khi mở khóa tính năng Data Quality nâng cao. | Rất mạnh cho tập đoàn lớn nhưng chi phí bản quyền và chi phí tư vấn triển khai vượt khả năng đa số SMEs. | Phổ biến ở SMEs nhờ nhiều tính năng đóng gói sẵn, song giao diện dày đặc và Auto-Merge dễ gộp nhầm nếu dữ liệu bẩn. | **Rất phù hợp:** Triển khai gọn nhẹ trên nền tảng mã nguồn mở Frappe, quy trình duyệt gộp vừa đủ chặt để chống mất dữ liệu mà không rườm rà cho đội ngũ 5–50 nhân sự. |

---

## 4. Phân tích định hướng Data Enrichment (Làm giàu dữ liệu tự động)

Nếu **Data Hygiene** đóng vai trò *"làm sạch và hợp nhất"* dữ liệu nội sinh, thì **Data Enrichment** là bước phát triển kế tiếp giúp *"bổ sung chiều sâu ngữ cảnh"* cho hồ sơ khách hàng mà không buộc khách phải điền biểu mẫu dài. Đối với lộ trình phát triển tiếp theo của DoubleT CRM, kiến trúc Data Enrichment được đề xuất theo bốn trụ cột kỹ thuật và pháp lý dưới đây:

### 4.1. Hai nguồn làm giàu dữ liệu trọng tâm cho doanh nghiệp Việt Nam

1. **Làm giàu từ Email & Website Domain (Clearbit / Apollo.io / Hunter.io):**
   - *Đầu vào:* Trường `email` trên `DoubleT Lead` / `DoubleT Contact` hoặc `website` trên `DoubleT Company`.
   - *Bộ lọc tiền xử lý:* Hệ thống duy trì danh sách loại trừ các tên miền email cá nhân phổ biến (`gmail.com`, `yahoo.com`, `icloud.com`, `outlook.com`, ...) để không gọi API lãng phí khi làm giàu thông tin doanh nghiệp.
   - *Dữ liệu thu nhận:* Với tên miền doanh nghiệp (ví dụ `ban@abc-tech.vn`), API trả về Tên thương hiệu công ty, Lĩnh vực hoạt động (`industry`), Quy mô nhân sự (`size`), Địa chỉ trụ sở, liên kết LinkedIn/Website, và Chức danh công việc (`job_title`) gợi ý của người liên hệ.
2. **Làm giàu pháp nhân nội địa từ Mã số thuế — MST (`tax_id`):**
   - *Đầu vào:* Trường `tax_id` trên `DoubleT Company` (hoặc MST khách hàng cung cấp khi yêu cầu xuất hóa đơn VAT ở bước Báo giá / Đơn hàng).
   - *Nguồn dữ liệu:* Tích hợp **VietQR Business Lookup API** hoặc dịch vụ tra cứu từ **Cổng thông tin Quốc gia về Đăng ký Doanh nghiệp** (và đối chiếu trạng thái hoạt động MST với cơ quan thuế).
   - *Dữ liệu thu nhận:* Tên pháp lý chính xác bằng tiếng Việt của doanh nghiệp (`company_name`), Địa chỉ đăng ký kinh doanh chuẩn (`address`) phục vụ xuất chứng từ/báo giá, Người đại diện pháp luật và Trạng thái hoạt động (cảnh báo ngay nếu MST ở trạng thái *"Ngừng hoạt động"* hoặc *"Không hoạt động tại địa chỉ đã đăng ký"*).

### 4.2. Kiến trúc tích hợp Bất đồng bộ (Async `frappe.enqueue` & n8n Webhook)

Việc gọi API bên thứ ba tuyệt đối **không được chạy đồng bộ (synchronous)** trong luồng `validate` hoặc `before_insert` của `DoubleT Lead` / `DoubleT Company`, nhằm tránh làm chậm thời gian phản hồi form công khai hoặc gây lỗi lưu bản ghi khi nhà cung cấp ngoài bị nghẽn mạng.

```mermaid
sequenceDiagram
    participant U as Khách hàng / Sales
    participant CRM as DoubleT CRM (Frappe)
    participant Q as Redis Queue (frappe.enqueue)
    participant N8N as n8n Workflow / Provider API
    participant DB as MariaDB (Lead / Contact / Company)

    U->>CRM: Tạo mới Lead/Company hoặc bấm "Enrich Profile"
    CRM->>DB: Lưu bản ghi gốc ngay lập tức (< 100ms)
    CRM->>Q: frappe.enqueue("enrich_crm_profile", queue="short")
    Q->>N8N: Gửi payload tối thiểu (domain hoặc tax_id) + HMAC Secret
    N8N-->>Q: Trả JSON chuẩn hóa (company_name, address, industry, size...)
    Q->>DB: Cập nhật theo quy tắc "Fill-blanks Only" + ghi Enrichment Audit Log
```

- **Hai chế độ kết nối linh hoạt:**
  - *Chế độ Direct Queue (`frappe.enqueue`):* Phù hợp với API tra cứu MST nội địa đơn giản (VietQR). Tác vụ nền chạy trên worker `short`, có cơ chế `timeout=10s`, retry có giới hạn (*exponential backoff*) và lưu bộ nhớ đệm Redis (`frappe.cache()`) theo khóa `enrich:tax_id:<mst>` hoặc `enrich:domain:<domain>` trong 7–30 ngày để tiết kiệm chi phí truy vấn lặp.
  - *Chế độ n8n Orchestration (tận dụng hạ tầng `DoubleT n8n Settings` sẵn có):* Frappe chỉ bắn một sự kiện webhook ký HMAC sang n8n. Trên n8n, quản trị viên dễ dàng cấu hình chuỗi *Waterfall Enrichment* (ví dụ: thử VietQR trước → nếu thiếu thông tin ngành nghề thì gọi tiếp Apollo.io/Hunter → chuẩn hóa JSON → gọi callback cập nhật về DoubleT CRM) mà không phải sửa mã nguồn Python khi đổi nhà cung cấp API.
- **Nguyên tắc cập nhật không phá hủy ("Fill-blanks or Suggest"):**
  - Tác vụ nền chỉ tự động điền vào các trường **đang trống** trên hồ sơ; nếu nhân viên Sales đã nhập sẵn dữ liệu khác với kết quả API, hệ thống lưu vào vùng gợi ý (*Enrichment Suggestion*) để người phụ trách xác nhận thủ công, nhất quán với triết lý an toàn dữ liệu của phân hệ Data Hygiene.

### 4.3. Tuân thủ Nghị định 13/2023/NĐ-CP về Bảo vệ Dữ liệu Cá nhân

Khi kết nối dữ liệu CRM với dịch vụ làm giàu bên ngoài tại Việt Nam, hệ thống bắt buộc tuân thủ các nguyên tắc của **Nghị định 13/2023/NĐ-CP**:

1. **Căn cứ sự đồng ý rõ ràng (Consent-gated Processing):** Đối với dữ liệu thu thập từ Web Form công khai (`/lead-form`) hoặc các kênh số, tác vụ làm giàu thông tin cá nhân chỉ được kích hoạt khi hồ sơ đã có xác nhận đồng ý xử lý dữ liệu hợp lệ. Đối với tra cứu MST doanh nghiệp, chỉ xử lý thông tin pháp nhân công khai theo quy định đăng ký kinh doanh.
2. **Tối thiểu hóa dữ liệu truyền ra ngoài (Data Minimization):** Payload gửi tới Clearbit/Apollo/n8n chỉ chứa **khóa tra cứu tối thiểu** (ví dụ: chỉ gửi tên miền `abc-tech.vn` hoặc `tax_id`, tuyệt đối không đính kèm Số điện thoại cá nhân, nội dung ghi chú tư vấn, giá trị đơn hàng hay lịch sử hội thoại Zalo của khách hàng).
3. **Minh bạch nguồn gốc & Lưu vết kiểm toán:** Mỗi trường dữ liệu được bổ sung tự động cần ghi nhận rõ siêu dữ liệu nguồn (`enrichment_source`, `enriched_at`, tác nhân hệ thống) trong nhật ký kiểm toán để phân biệt rạch ròi giữa dữ liệu do khách hàng tự cung cấp và dữ liệu suy luận từ bên thứ ba.
4. **Bảo vệ thông tin xác thực & Quyền chủ thể dữ liệu:** API Key / Webhook Secret của nhà cung cấp Enrichment phải được mã hóa qua trường `Password` của Frappe (`__Auth`), chỉ `System Manager` được cấu hình. Khi chủ thể dữ liệu yêu cầu chỉnh sửa, hạn chế xử lý hoặc xóa dữ liệu theo quyền tại Nghị định 13/2023/NĐ-CP, hệ thống cho phép tắt cờ Enrichment trên hồ sơ và xóa sạch bộ nhớ đệm liên quan.
