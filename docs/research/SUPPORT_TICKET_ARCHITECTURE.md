# Kiến trúc Mở rộng Phân hệ Hỗ trợ Sau bán (Support Ticket) cho DoubleT CRM

---

## 1. Mục tiêu Nghiệp vụ: Tách luồng Hỗ trợ Sau bán khỏi Luồng Bán hàng

Trong giai đoạn vận hành hiện tại của **DoubleT CRM**, hành trình trước và trong bán hàng đã được chuẩn hóa xuyên suốt qua chuỗi thực thể: `DoubleT Lead` → `DoubleT Deal` → `DoubleT Quotation` → `DoubleT Order`, kết hợp cùng trung tâm tương tác đa kênh **Contact Center** (`DoubleT Conversation` cho Zalo OA, `Communication` cho Email Inbox và `DoubleT Call Log` cho tổng đài).

Tuy nhiên, khi doanh nghiệp chuyển sang phục vụ tệp khách hàng mua lặp lại (`Retention` / `Development`), các yêu cầu **hỗ trợ sau bán hàng** (bảo hành sản phẩm, đổi trả đơn hàng, hướng dẫn kỹ thuật, khiếu nại giao hàng) phát sinh ngày càng nhiều. Nếu tiếp tục dùng tạm các thực thể hiện có để theo dõi hỗ trợ sau bán sẽ dẫn tới ba xung đột nghiệp vụ nghiêm trọng:

1. **Làm nhiễu số liệu Pipeline & Báo cáo Doanh số nếu dùng `DoubleT Deal`:** Deal đại diện cho cơ hội doanh thu có xác suất thắng/thua. Việc tạo Deal 0 đồng để theo dõi ca bảo hành làm sai lệch chỉ số *Win Rate*, *Average Deal Value* và cảnh báo *Smart Insights*.
2. **Thiếu vòng đời sự cố xuyên phiên nếu chỉ dựa vào `DoubleT Conversation.handling_status`:** Trạng thái `Waiting` / `In Progress` / `Resolved` trên `DoubleT Conversation` được thiết kế cho **từng phiên phản hồi tin nhắn** (tối ưu thời gian phản hồi đầu tiên — FRT). Trong khi đó, một sự cố kỹ thuật hoặc đổi trả hàng (`DoubleT Order`) có thể kéo dài nhiều ngày, đi qua cả Zalo OA, Email lẫn cuộc gọi điện thoại và cần chuyển giao giữa nhiều bộ phận trước khi đóng ca thực sự.
3. **Thiếu cam kết SLA giải quyết sự cố (Resolution SLA) nếu dùng `DoubleT Task`:** Task là công việc nội bộ đơn lẻ, chỉ có `due_date` tĩnh, không gắn được mức ưu tiên theo cam kết dịch vụ, không tự động tạm dừng đồng hồ SLA khi chờ khách hàng cung cấp thêm bằng chứng (*Waiting on Customer*), và không gắn trực tiếp với khảo sát mức độ hài lòng CSAT sau xử lý.

Vì vậy, việc thiết kế mô-đun mở rộng **`DoubleT Support Ticket`** (Phase 2) nhằm mục tiêu: **tách bạch hoàn toàn luồng Hỗ trợ sau bán khỏi luồng Bán hàng**, nhưng vẫn **tái sử dụng 100% định danh khách hàng (`DoubleT Contact` / `DoubleT Company`), động cơ SLA & giờ làm việc B17 của Contact Center và dòng thời gian Hồ sơ 360° (`doublet_crm/api/history.py`)** mà không tạo nguồn dữ liệu khách hàng song song.

---

## 2. Thiết kế Mô hình Dữ liệu `DoubleT Support Ticket`

### 2.1. Đặc tả cấu trúc trường (DocType Schema)

DocType mới **`DoubleT Support Ticket`** thuộc module `DoubleT CRM`, sử dụng quy tắc đặt mã có ý nghĩa nghiệp vụ (`format:TKT-{YYYY}-{#####}`) để khách hàng và nhân viên dễ tra cứu khi trao đổi qua điện thoại, Zalo hoặc Email.

| Tên trường (`fieldname`) | Kiểu dữ liệu (`fieldtype`) | Tham chiếu / Tùy chọn (`options`) | Bắt buộc | Mô tả & Quy tắc nghiệp vụ |
|---|---|---|---|---|
| `subject` | `Data` (140) | — | Có | Tiêu đề tóm tắt yêu cầu hỗ trợ hoặc sự cố của khách hàng. |
| `contact` | `Link` | `DoubleT Contact` | Có | Khách hàng cá nhân hoặc người liên hệ gửi yêu cầu (nguồn sự thật định danh). |
| `company` | `Link` | `DoubleT Company` | Không | Doanh nghiệp liên quan; tự động điền mặc định từ `contact.company` nếu có và cho phép chọn lại trong danh sách `DoubleT Contact Company` của Contact. |
| `related_order` | `Link` | `DoubleT Order` | Không | Đơn hàng phát sinh yêu cầu bảo hành/khiếu nại; lookup chỉ lọc các đơn thuộc cùng `contact` hoặc `company`. |
| `channel` | `Select` | `Zalo OA`\n`Email`\n`Phone Call`\n`Web Form`\n`Manual` | Có | Kênh tiếp nhận ban đầu của Ticket (mặc định `Manual` khi tạo trực tiếp). |
| `source_conversation` | `Link` | `DoubleT Conversation` | Không | Liên kết tới hội thoại Zalo OA gốc khi tạo Ticket 1-click từ Zalo Inbox. |
| `source_reference_doctype` | `Select` | `\nCommunication\nDoubleT Call Log` | Không | Loại bản ghi tương tác gốc khi Ticket được khởi tạo từ luồng Email hoặc Nhật ký cuộc gọi. |
| `source_reference_name` | `Dynamic Link` | `source_reference_doctype` | Không | Mã bản ghi `Communication` (root thread) hoặc `DoubleT Call Log` tương ứng. |
| `category` | `Select` | `Warranty`\n`Delivery / Order Issue`\n`Technical Support`\n`Billing`\n`General Inquiry` | Không | Nhóm phân loại nghiệp vụ hỗ trợ phục vụ thống kê nguyên nhân gốc rễ. |
| `priority` | `Select` | `Low`\n`Medium`\n`High`\n`Urgent` | Có | Mức độ ưu tiên (mặc định `Medium`), quyết định khung thời gian cam kết `sla_due_at`. |
| `status` | `Select` | `Open`\n`In Progress`\n`Waiting on Customer`\n`Resolved`\n`Closed` | Có | Trạng thái vòng đời xử lý Ticket (mặc định `Open`). |
| `assigned_to` | `Link` | `User` | Không | Nhân sự phụ trách chính; hỗ trợ gán thủ công hoặc chia tự động Round-Robin từ hàng đợi B17. |
| `sla_due_at` | `Datetime` | — | Không | Thời hạn cam kết hoàn tất xử lý (*Resolution SLA*), tự động tính theo `priority` và lịch làm việc `DoubleT Contact Center Settings`. |
| `sla_status` | `Select` | `on_track`\n`warning`\n`breached` | Không | Trạng thái tuân thủ SLA hiện tại (`read_only = 1`), đồng bộ chuẩn mã trạng thái với B17. |
| `sla_paused_at` | `Datetime` | — | Không | Thời điểm bắt đầu tạm dừng đếm SLA khi chuyển sang `Waiting on Customer` (`read_only = 1`). |
| `first_responded_at` | `Datetime` | — | Không | Thời điểm nhân viên phản hồi hoặc chuyển `In Progress` lần đầu (`read_only = 1`). |
| `resolved_at` | `Datetime` | — | Không | Thời điểm chuyển trạng thái `Resolved` (`read_only = 1`). |
| `resolution_note` | `Small Text` | — | Phải có khi `Resolved`/`Closed` | Biên bản nguyên nhân và kết quả xử lý; bắt buộc nhập trước khi chuyển Ticket sang `Resolved` hoặc `Closed`. |

### 2.2. Máy trạng thái vòng đời Ticket (Ticket Lifecycle State Machine)

```mermaid
stateDiagram-v2
    [*] --> Open: Tạo Ticket (1-click / Manual)
    Open --> In_Progress: Nhân viên tiếp nhận / Phản hồi đầu tiên
    In_Progress --> Waiting_on_Customer: Cần khách bổ sung thông tin (Tạm dừng SLA)
    Waiting_on_Customer --> In_Progress: Khách phản hồi qua Zalo / Email (Tiếp tục tính SLA)
    Open --> Resolved: Xử lý ngay + Nhập resolution_note
    In_Progress --> Resolved: Hoàn tất xử lý + Nhập resolution_note
    Resolved --> In_Progress: Khách phản hồi chưa đạt (Reopen)
    Resolved --> Closed: Khách xác nhận hài lòng / Tự đóng sau N ngày
    Closed --> [*]
```

- **Quy tắc bất biến khi đóng ca:** Backend `validate()` bắt buộc `resolution_note` khác rỗng khi `status IN ("Resolved", "Closed")`. Khi Ticket đã `Closed`, toàn bộ trường nghiệp vụ khóa chỉ đọc (`read_only`); nếu khách hàng khiếu nại lại sau khi đã đóng hoàn toàn, hệ thống khuyến nghị tạo Ticket nối tiếp tham chiếu cùng `related_order` để giữ minh bạch chỉ số *First Contact Resolution*.

---

## 3. Luồng Tích hợp với Contact Center (B17) & Hồ sơ Khách hàng 360° (`history.py`)

### 3.1. Tạo Ticket 1-Click từ Contact Center & Kế thừa Động cơ SLA B17

Thay vì xây dựng bộ cấu hình giờ làm việc và thông báo mới, `DoubleT Support Ticket` tái sử dụng trực tiếp các dịch vụ lõi trong `doublet_crm/api/contact_center.py` và cấu hình đơn bản `DoubleT Contact Center Settings`:

```mermaid
flowchart LR
    subgraph CC["Contact Center (Điểm vào 1-Click)"]
        Zalo["Zalo OA Inbox<br/>(DoubleT Conversation)"]
        Mail["Email Inbox<br/>(Communication Thread)"]
        Call["Call History<br/>(DoubleT Call Log)"]
    end

    subgraph TicketCore["Mô-đun DoubleT Support Ticket"]
        API["create_ticket_from_interaction()"]
        TKT["DoubleT Support Ticket<br/>(subject, contact, related_order,<br/>priority, status, sla_due_at)"]
    end

    subgraph B17["Hạ tầng Contact Center B17 tái sử dụng"]
        BH["DoubleT Contact Center Settings<br/>(working_days, work_start/end, TZ)"]
        RR["Round-Robin Queue<br/>(list_eligible_queue_users)"]
        AL["SLA Scheduler & Notification Log<br/>(on_track / warning / breached)"]
        CSAT["Khảo sát hậu xử lý<br/>(DoubleT Conversation CSAT)"]
    end

    subgraph H360["Hồ sơ Khách hàng 360°"]
        Hist["doublet_crm/api/history.py<br/>(Contact / Company Timeline)"]
        Hygiene["doublet_crm/api/duplicate_merge.py<br/>(Soft-Merge Reparenting)"]
    end

    Zalo -->|"Prefill contact + source_conversation"| API
    Mail -->|"Prefill contact + Communication thread"| API
    Call -->|"Prefill contact + Call Log"| API
    API --> TKT
    BH -->|"Tính sla_due_at theo giờ làm việc"| TKT
    RR -->|"Tự chia assigned_to"| TKT
    TKT --> AL
    TKT -->|"Khi status = Resolved"| CSAT
    TKT -->|"Chiếu channel = ticket"| Hist
    Hygiene -->|"Reparent contact/company khi gộp"| TKT
```

1. **Khởi tạo 1-Click giữ nguyên ngữ cảnh (`create_ticket_from_interaction`):**
   - Tại thanh thao tác hội thoại Zalo (`ZaloConversationActions.vue`), luồng Email (`EmailInbox.vue`) hoặc chi tiết cuộc gọi (`CallLogDetails.vue`), nút **Create Support Ticket** mở hộp thoại gọn với dữ liệu đã điền sẵn:
     - `contact`: lấy trực tiếp từ `DoubleT Conversation.contact` (nếu hội thoại mới chỉ gắn `DoubleT Lead` hoặc đang `Pending` định danh, giao diện yêu cầu xác nhận/chuyển đổi sang `DoubleT Contact` trước hoặc tạo nhanh Contact để giữ chuẩn dữ liệu khách hàng đã mua).
     - `company`: tự suy ra từ `contact.company`.
     - `related_order`: gợi ý danh sách `DoubleT Order` ở trạng thái `Confirmed` / `Completed` gần nhất của khách hàng đó.
     - `channel` & liên kết nguồn: tự động gán `channel = "Zalo OA"` + `source_conversation = conv.name` (hoặc `Communication` / `DoubleT Call Log` tương ứng) và trích dòng tin nhắn/tiêu đề email gần nhất làm gợi ý `subject`.
2. **Kế thừa lịch làm việc, cảnh báo SLA & CSAT từ B17:**
   - **Tính `sla_due_at` theo giờ hành chính:** Tái sử dụng cấu hình `business_hours_timezone` (`Asia/Ho_Chi_Minh`), `working_days`, `work_start_time`–`work_end_time` từ `get_runtime_settings()` trong `contact_center.py`. Khung thời gian giải quyết theo `priority` được quy định rõ (ví dụ đề xuất cấu hình: `Urgent` = 2 giờ làm việc, `High` = 4 giờ, `Medium` = 8 giờ, `Low` = 24 giờ). Khi Ticket chuyển sang `Waiting on Customer`, hệ thống ghi `sla_paused_at`; khi khách nhắn lại trên `source_conversation` (Zalo/Email), hook tin nhắn đến tự động cộng bù khoảng thời gian tạm dừng vào `sla_due_at` và đưa Ticket về `In Progress`.
   - **Cảnh báo quá hạn chống spam:** Tác vụ định kỳ (`scheduler_events`) đánh giá ngưỡng cảnh báo `warning` (khi đã tiêu thụ $\ge 75\%$ quỹ thời gian) và `breached` (khi vượt `sla_due_at`), nâng bậc theo thứ tự `SLA_STAGE_RANK` (`on_track` → `warning` → `breached`) để chỉ bắn `Notification Log` đúng một lần cho mỗi mốc chuyển bậc tới `assigned_to` và Manager.
   - **Chia ca tự động & CSAT:** Hỗ trợ tùy chọn tự động gán `assigned_to` xoay vòng (*Round-Robin*) từ danh sách nhân sự trực ca hợp lệ (`list_eligible_queue_users`), và kích hoạt luồng thu thập đánh giá hài lòng CSAT ngay khi Ticket gắn với Zalo/Email chuyển sang trạng thái `Resolved`.

### 3.2. Tích hợp vào Hồ sơ Khách hàng 360° (`doublet_crm/api/history.py`) & Data Hygiene

Kiến trúc Hồ sơ 360° hiện tại trong `doublet_crm/api/history.py` tổng hợp dữ liệu theo phạm vi khách hàng (`_collect_customer_scopes`) cho ba thực thể gốc `SUPPORTED_HISTORY_DOCTYPES = {"DoubleT Contact", "DoubleT Company", "DoubleT Deal"}` và hợp nhất các kênh `sales`, `task`, `note`, `appointment`, `call`, `zalo`, `email` vào một dòng thời gian chung có kiểm soát quyền (`restricted_channels`). Mô-đun `DoubleT Support Ticket` gắn kết mượt mà vào kiến trúc này qua 3 điểm nối tối thiểu:

1. **Mở rộng `_collect_customer_scopes(doc)` trong `history.py`:**
   - Thêm cờ quyền `"tickets": frappe.has_permission("DoubleT Support Ticket", "read")` vào từ điển `permissions`.
   - Khi xem hồ sơ **`DoubleT Contact`**: gọi `_safe_get_list("DoubleT Support Ticket", filters={"contact": docname}, ...)` để lấy danh sách Ticket và số lượng Ticket đang mở (`open_ticket_count`).
   - Khi xem hồ sơ **`DoubleT Company`**: gọi `_safe_get_list` với `or_filters=[{"company": docname}, {"contact": ["in", contact_names]}]` (tương tự cách `history.py` đang gom `DoubleT Order` và `DoubleT Deal` của công ty và các liên hệ trực thuộc).
   - Khi xem hồ sơ **`DoubleT Deal`** (hoặc `DoubleT Order`): hiển thị các Ticket có `related_order` thuộc danh sách đơn hàng phát sinh từ Deal đó, giúp nhân viên kinh doanh khi chăm sóc tái ký (*Renewal / Upsell*) nhận biết ngay đơn hàng trước đây có đang gặp sự cố bảo hành hay không.
2. **Bổ sung kênh lọc `"ticket"` trên Timeline 360°:**
   - Khi `want_all or want == "ticket"`, mỗi Ticket được chiếu thành một phần tử timeline chuẩn hóa:
     - `id`: `"ticket:DoubleT Support Ticket:<name>"`
     - `channel`: `"ticket"`
     - `source_doctype`: `"DoubleT Support Ticket"`, `source_name`: `t["name"]`
     - `title`: `f"{t['name']} · {t['subject']}"`
     - `subtitle`: `f"{t['priority']} · {t['channel']}" + (f" · {t['related_order']}" if t.get("related_order") else "")`
     - `status`: `t["status"]`, `timestamp`: `t.get("resolved_at") or t.get("modified") or t.get("creation")`, `actor`: `t.get("assigned_to") or ""`
   - Nếu người dùng hiện tại không có quyền đọc `DoubleT Support Ticket`, hệ thống ghi `"ticket"` vào `restricted_channels` và hạ cờ `complete = False` — tuân thủ tuyệt đối nguyên tắc không rò rỉ dữ liệu ngoài quyền và không trả số `0` giả.
   - Đồng thời cho phép `DoubleT Task`, `DoubleT Note` và `Communication` đính kèm trực tiếp vào `reference_doctype = "DoubleT Support Ticket"` để lưu trao đổi xử lý nội bộ ngay trong hồ sơ Ticket.
3. **Bảo toàn lịch sử Ticket khi Soft-Merge hồ sơ trùng (`duplicate_merge.py`):**
   - Đăng ký bổ sung `("tickets", "DoubleT Support Ticket", {"contact": duplicate_name})` vào `_impact_counts` và `_reparent_direct("DoubleT Support Ticket", "contact", old_id, new_id)` (cùng trường `company` khi gộp `DoubleT Company`) trong `_reparent_all`. Nhờ vậy, khi gộp hai Contact/Company trùng lặp, toàn bộ lịch sử hỗ trợ sau bán được chuyển nguyên vẹn về hồ sơ chính.

---

## 4. Phân quyền (RBAC) & Lộ trình Triển khai Phase 2

### 4.1. Ma trận Phân quyền (RBAC)

Backend Frappe là ranh giới bảo mật duy nhất (`DocPerm` kết hợp `permission_query_conditions` và `has_permission` trong `doublet_crm/permissions.py`), tuyệt đối không dựa vào ẩn nút ở giao diện:

| Vai trò (Role) | Quyền tạo & cập nhật (`Create` / `Write`) | Phạm vi đọc (`Read` / `Report` / Timeline 360°) | Quyền quản trị (`Assign` / `Reopen Closed` / `Delete` / `Export`) |
|---|---|---|---|
| **System Manager** | Toàn quyền trên mọi Ticket. | Toàn công ty. | Cấu hình SLA, gán lại nhân sự, mở lại Ticket đã `Closed`, xóa Ticket nháp, xuất báo cáo. |
| **Support Manager / Sales Manager** | Tạo mới, cập nhật mọi Ticket, duyệt đóng/mở lại ca phức tạp. | Toàn công ty (hoặc theo phạm vi Team/Region `EXT-27` khi bật). | Điều phối hàng đợi (`assigned_to`), xem báo cáo SLA & CSAT theo nhân viên, xuất CSV/Excel. |
| **Support Agent** *(Role mới Phase 2)* | Tạo Ticket mới; cập nhật trạng thái và `resolution_note` trên Ticket được giao (`assigned_to = user`) hoặc Ticket chưa có người nhận trong hàng đợi để tự tiếp nhận (*Claim*). | Xem Ticket được giao cho mình, Ticket do mình tạo, hoặc Ticket thuộc nhóm hỗ trợ trực ca. | Không được xóa Ticket, không sửa `sla_due_at`, không xuất dữ liệu hàng loạt ngoài quyền. |
| **Sales User** | Được tạo Ticket hộ khách hàng từ Contact Center / Order mình phụ trách (chuyển giao cho đội Support). | **Đọc chéo có kiểm soát trên Hồ sơ 360°:** Xem được trạng thái & tiêu đề Ticket gắn với `DoubleT Contact` / `DoubleT Company` mà Sales User đó là chủ sở hữu (`contact_owner` / `company_owner`) để nắm tình hình sự cố trước khi gọi bán thêm (*Upsell*); không xem được Ticket của khách hàng ngoài phạm vi. | Chỉ đọc tiến độ; không tự ý chuyển `Resolved`/`Closed` các Ticket do đội Support đang xử lý, không có quyền `Delete`/`Export`. |
| **Guest** | Không có quyền trực tiếp trên DocType (`HTTP 403`). *(Nếu mở cổng gửi yêu cầu bảo hành công khai ở bước sau, chỉ đi qua wrapper `allow_guest=True` một chiều tương tự `submit_public_lead`, không trả dữ liệu nội bộ).* | Bị chặn hoàn toàn (`HTTP 403`). | Bị chặn hoàn toàn (`HTTP 403`). |

### 4.2. Lộ trình Triển khai Phase 2 (3 Giai đoạn tăng trưởng an toàn)

Để đảm bảo không gây gián đoạn các phân hệ Bán hàng, Báo cáo và Contact Center đang vận hành ổn định, lộ trình triển khai Phase 2 được chia thành 3 gói công việc độc lập, kiểm thử tuần tự:

1. **Giai đoạn 2.1 — Nền tảng Dữ liệu, RBAC & Liên kết 360° (Core Ticket & 360° Projection):**
   - Khai báo DocType `DoubleT Support Ticket`, vai trò `Support Agent` / `Support Manager` và hook kiểm tra quyền trong `permissions.py`.
   - Xây dựng màn hình danh sách (`SupportTicketsView.vue` — bộ lọc trạng thái, ưu tiên, SLA) và chi tiết Ticket (`SupportTicketDetailView.vue` — tuân thủ `UI_DESIGN_STANDARD.md`).
   - Nối kênh `"ticket"` vào `doublet_crm/api/history.py` (hiển thị trên trang chi tiết Contact/Company/Order) và bổ sung reparenting vào `duplicate_merge.py`.
2. **Giai đoạn 2.2 — Tích hợp 1-Click Contact Center & Động cơ SLA B17:**
   - Bổ sung hành động **Create Support Ticket** ngay trong Zalo OA Inbox, Email Inbox và Call Log kèm cơ chế prefill tự động `contact`, `company`, `related_order`, `source_conversation`.
   - Kết nối bộ tính `sla_due_at` theo lịch làm việc `DoubleT Contact Center Settings`, tự động tạm dừng/tiếp tục SLA khi chuyển trạng thái `Waiting on Customer` ↔ `In Progress`, chia ca Round-Robin và cảnh báo SLA quá hạn qua `Notification Log`.
3. **Giai đoạn 2.3 — Khảo sát CSAT Sau hỗ trợ & Báo cáo Chất lượng Dịch vụ:**
   - Kích hoạt gửi khảo sát CSAT tự động qua Zalo OA / Email khi Ticket chuyển sang `Resolved`.
   - Bổ sung bảng phân tích **Support SLA & Resolution Analytics** vào cụm `ReportsPage.vue` (tỷ lệ giải quyết đúng hạn theo `priority`, thời gian xử lý trung bình MTTR, thống kê sự cố theo `category` / sản phẩm trong `related_order`, và xuất CSV/Excel theo chuẩn phân quyền `report_tools.py`).
