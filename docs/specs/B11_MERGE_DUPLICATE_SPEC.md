# B11 · Unified Needs Review & Duplicate Merge with Approval

- **Batch / Luồng:** `Cụm 1B · Unified Needs Review & Duplicate Merge with Approval` (`CRM-06`, `NEW-03`, `EXT-04`)
- **Owner:** Tuyền | **Branch:** `feat/b11-unified-needs-review-merge`
- **Baseline:** `origin/main` (`b0ba92e`)
- **Trạng thái đặc tả:** `PLAN_ONLY` (Đề xuất mở khóa `BLOCKED_SPEC` cho `CRM-06`, `NEW-03`, `EXT-04` — chờ duyệt trước khi triển khai)
- **Tài liệu tham chiếu:**
  - [B11 Batch Scope](../batches/B11_DUPLICATE_MERGE_TEAM_SCOPE.md)
  - [Customer Identity & Duplicate Handling](../features/crm/IDENTITY_DUPLICATES.md)
  - [Permission Model](../architecture/PERMISSION_MODEL.md)
  - [Business Flow Contract](../architecture/BUSINESS_FLOW_CONTRACT.md) (`BF-01`, `BF-02`, Customer History Continuity)
  - [UI Design Standard v1.0](../architecture/UI_DESIGN_STANDARD.md)

---

## 1. Mục tiêu, Phạm vi & Đối chiếu AS-IS / TO-BE / GAP

### 1.1 Phạm vi Cụm 1B (In Scope)
1. **`NEW-03` — Hàng chờ `Needs Review` hợp nhất đa kênh (Zalo OA / Email / WooCommerce):** gom toàn bộ bản ghi/hội thoại/đơn hàng chưa định danh hoặc xung đột định danh từ 3 kênh về một màn hình quản trị thống nhất, tôn trọng tuyệt đối phạm vi quyền từng kênh và tái sử dụng trực tiếp API xử lý gốc của từng kênh.
2. **`CRM-06` — Phát hiện hồ sơ trùng đa tiêu chí & quyết định giữ riêng:** chuẩn hóa Email, Số điện thoại, Mã số thuế (`tax_id`) và Tên công ty để phát hiện cặp trùng chắc chắn (`definite`) và nghi vấn (`probable`) trên `DoubleT Contact`, `DoubleT Company`, `DoubleT Lead`; hỗ trợ đánh dấu **Giữ riêng (`Keep Separate`)** có lý do và audit log.
3. **`EXT-04` — Gộp hồ sơ trùng có người duyệt (`Request → Approve/Reject → Execute Merge`):** chọn hồ sơ chính (`primary_record`), chọn giá trị từng trường cần giữ lại (`field_overrides`), gửi yêu cầu duyệt lên `Sales Manager`/`System Manager`, thực thi gộp an toàn trong DB savepoint + row lock bảo toàn 100% liên kết/lịch sử giao dịch & tương tác, ghi nhật ký bất biến.

### 1.2 Ngoài phạm vi (Out of Scope)
- **Team / Region Scope (`EXT-27`):** phân quyền theo nhóm/khu vực trên CRM master không nằm trong Cụm 1B; giữ nguyên permission hooks hiện hành tại `doublet_crm/permissions.py`.
- **Zalo OA LIVE (`B19`):** không thay đổi cơ chế Zalo MOCK / webhook LIVE.
- **Tự động gộp không cần người duyệt:** hệ thống tuyệt đối không tự động merge hồ sơ khi phát hiện trùng; mọi thao tác gộp đều phải qua phê duyệt rõ ràng.
- **Không sao chép tin nhắn/lịch sử:** tuân thủ Nguyên tắc 4 của `BUSINESS_FLOW_CONTRACT.md` — không nhân bản `DoubleT Message`, `Communication`, `DoubleT Call Log`; chỉ chuyển con trỏ liên kết (reparent) về hồ sơ chính.

### 1.3 Đối chiếu AS-IS / TO-BE / GAP
| Hạng mục | AS-IS (Baseline `b0ba92e`) | TO-BE (Cụm 1B) | GAP cần triển khai |
|---|---|---|---|
| `NEW-03` Hàng chờ đa kênh | Zalo (`DoubleT Conversation.identity_status` = `Pending`/`Conflict`), Email (`Communication.doublet_email_state` = `Needs Review`), WooCommerce (`DoubleT WooCommerce Log.status` = `Needs Review` & `error_code = identity_review`) nằm rải rác ở 3 màn hình riêng. | 1 màn hình Unified Needs Review gom cả 3 kênh, lọc theo kênh/tìm kiếm, hiển thị số lượng theo quyền, cho phép xử lý hoặc mở deep link ngay. | Backend aggregator API permission-scoped + UI Unified Queue. |
| `CRM-06` Phát hiện trùng | Chỉ có cảnh báo trùng cơ bản trên `DoubleTContactDataPanel.vue`; chưa quét trùng Company/Lead, chưa phân mức `definite`/`probable`, chưa lưu quyết định `Keep Separate`. | Quét trùng chuẩn hóa cho Contact/Company/Lead, phân mức `definite`/`probable`, loại trừ bản ghi đã gộp hoặc đã `Keep Separate`, lưu audit. | Detection engine chuẩn hóa + DocType lưu cặp loại trừ/log + UI Duplicates. |
| `EXT-04` Gộp hồ sơ có duyệt | Chưa có DocType yêu cầu gộp, chưa có quy trình duyệt, chưa có engine chuyển liên kết & audit log. | Quy trình `Request → Approve/Reject → Execute Merge`, so sánh từng trường, bảo toàn 100% liên kết (Deal, Quotation, Order, Conversation, WooCommerce, Activity, Communication, File), soft-merge bản ghi trùng, rollback an toàn khi lỗi. | 2 DocType mới + 2 trường additive soft-merge + Merge Engine + UI Approval & Side-by-side Merge. |

---

## 2. Thiết kế Schema & DocType

### 2.1 Chính sách lưu trữ bản ghi sau khi gộp (Soft-Merge Policy)
Để bảo toàn tuyệt đối dấu vết kiểm toán (audit trail), các log lịch sử (`DoubleT Conversation Event`, `DoubleT WooCommerce Log`, `DoubleT Lead Assignment Log`, `DoubleT n8n Log`) và tránh vỡ bookmark/URL cũ:
- **Không hard-delete** `duplicate_record`.
- Bổ sung **2 trường additive (`read_only=1`, `no_copy=1`)** vào 3 DocType lõi `DoubleT Contact`, `DoubleT Company`, `DoubleT Lead`:
  - `merged_into`: `Data` (lưu `name` của `primary_record` cùng DocType, `search_index=1`, `read_only=1`, `no_copy=1`) — dùng `Data` thay vì self-Link để tránh Frappe circular link constraint khi thao tác DB.
  - `merged_at`: `Datetime` (`read_only=1`, `no_copy=1`).
- Khi hoàn tất gộp:
  - Gán `duplicate_record.merged_into = primary_record` và `duplicate_record.merged_at = now_datetime()`.
  - Với `DoubleT Lead` chưa `CONVERTED`: đồng thời đặt `status = "JUNK"`.
  - Mọi truy vấn quét trùng (`scan_duplicates`, `get_record_duplicates`) tự động loại bỏ bản ghi có `merged_into` khác rỗng.
  - Nếu người dùng mở trực tiếp URL của bản ghi đã gộp: UI hiển thị banner cảnh báo *"Hồ sơ này đã được gộp vào [Tên hồ sơ chính]"* kèm nút chuyển thẳng sang hồ sơ chính và khóa chỉnh sửa (`read-only`).

### 2.2 DocType mới 1: `DoubleT Duplicate Merge Request`
- **Module:** `DoubleT CRM` | **Autoname:** `hash` | **Title Field:** `primary_label`
- **Mục đích:** Quản lý vòng đời yêu cầu duyệt gộp (`Pending` → `Approved` → `Merged` / `Rejected` / `Cancelled` / `Failed`) và đánh dấu cặp `Keep Separate` (hoặc tách action rõ ràng qua `request_type`).

| Fieldname | Fieldtype | Options / Constraints | Mô tả |
|---|---|---|---|
| `request_type` | `Select` | `Merge\nKeep Separate` (default `Merge`, `reqd=1`) | Loại quyết định: yêu cầu gộp hay đánh dấu giữ riêng |
| `entity_type` | `Select` | `DoubleT Contact\nDoubleT Company\nDoubleT Lead` (`reqd=1`, `search_index=1`) | Loại hồ sơ |
| `primary_record` | `Dynamic Link` | `options=entity_type`, `reqd=1`, `search_index=1` | ID hồ sơ chính giữ lại |
| `duplicate_record` | `Dynamic Link` | `options=entity_type`, `reqd=1`, `search_index=1` | ID hồ sơ trùng bị gộp |
| `primary_label` | `Data` | `read_only=1` | Tên hiển thị snapshot của hồ sơ chính |
| `duplicate_label` | `Data` | `read_only=1` | Tên hiển thị snapshot của hồ sơ trùng |
| `pair_key` | `Data` | `read_only=1`, `search_index=1` | Khóa chuẩn hóa `{entity_type}:{min(a,b)}:{max(a,b)}` chống tạo trùng yêu cầu `Pending` |
| `match_confidence` | `Select` | `Definite\nProbable\nManual` (default `Manual`) | Mức độ trùng khớp khi phát hiện |
| `match_reasons` | `Small Text` | `read_only=1` | Lý do khớp (VD: `email`, `phone`, `tax_id`) |
| `status` | `Select` | `Pending\nApproved\nMerged\nRejected\nCancelled\nFailed\nDismissed` (`reqd=1`, `search_index=1`) | Trạng thái xử lý (`Dismissed` dùng cho `Keep Separate`) |
| `field_overrides_json` | `Long Text` | JSON object `{fieldname: "primary" \| "duplicate" \| custom_value}` | Cấu hình trường dữ liệu giữ lại trên hồ sơ chính |
| `reason` | `Small Text` | `reqd=1` (tối đa 500 ký tự) | Lý do đề xuất gộp / giữ riêng |
| `requested_by` | `Link` | `User`, `read_only=1` | Người gửi yêu cầu |
| `requested_at` | `Datetime` | `read_only=1` | Thời điểm gửi yêu cầu |
| `reviewed_by` | `Link` | `User`, `read_only=1` | Người phê duyệt / từ chối |
| `reviewed_at` | `Datetime` | `read_only=1` | Thời điểm duyệt / từ chối |
| `review_note` | `Small Text` | Bắt buộc khi `Rejected` (tối đa 500 ký tự) | Ghi chú phê duyệt / lý do từ chối |
| `executed_by` | `Link` | `User`, `read_only=1` | Người thực thi gộp |
| `executed_at` | `Datetime` | `read_only=1` | Thời điểm hoàn tất gộp |
| `execution_summary_json` | `Long Text` | `read_only=1` | JSON thống kê số liên kết đã chuyển theo từng DocType |
| `error_message` | `Small Text` | `read_only=1` | Lỗi chi tiết nếu `status = Failed` (đã rollback) |

- **DocPerm `DoubleT Duplicate Merge Request`:**
  - `System Manager`: `read`, `write`, `create`, `delete`
  - `Sales Manager`: `read`, `write`, `create`
  - `Sales User`: `read`, `create` (record-level hook chỉ cho xem yêu cầu do mình tạo hoặc yêu cầu mà mình có quyền `read` trên cả 2 hồ sơ; không cho tự sửa `status`/`reviewed_by`)
  - `Guest`: không có quyền (`HTTP 403`)

### 2.3 DocType mới 2: `DoubleT Duplicate Merge Log`
- **Module:** `DoubleT CRM` | **Autoname:** `hash` | **Bất biến (Immutable Audit Log)**
- **Mục đích:** Ghi vết đầy đủ mọi quyết định và kết quả thực thi gộp/giữ riêng/rollback phục vụ kiểm toán.

| Fieldname | Fieldtype | Options / Constraints | Mô tả |
|---|---|---|---|
| `merge_request` | `Link` | `DoubleT Duplicate Merge Request`, `reqd=1`, `search_index=1` | Yêu cầu nguồn |
| `action` | `Select` | `Requested\nApproved\nRejected\nCancelled\nMerged\nFailed\nKept Separate` (`reqd=1`) | Hành động audit |
| `entity_type` | `Data` | `reqd=1`, `read_only=1` | Loại hồ sơ |
| `primary_record` | `Data` | `reqd=1`, `read_only=1` | Hồ sơ chính |
| `duplicate_record` | `Data` | `reqd=1`, `read_only=1` | Hồ sơ trùng |
| `actor` | `Link` | `User`, `reqd=1`, `read_only=1` | Người thực hiện |
| `occurred_at` | `Datetime` | `reqd=1`, `read_only=1` | Thời điểm xảy ra |
| `note` | `Small Text` | `read_only=1` | Lý do / ghi chú |
| `before_snapshot_json` | `Long Text` | `read_only=1` | Snapshot trường chính của `primary` & `duplicate` trước khi gộp (đã lọc trường nhạy cảm/password) |
| `after_snapshot_json` | `Long Text` | `read_only=1` | Snapshot `primary` sau khi gộp |
| `reparent_counts_json` | `Long Text` | `read_only=1` | Số bản ghi liên kết đã chuyển theo từng DocType |

- **DocPerm `DoubleT Duplicate Merge Log`:**
  - `System Manager`, `Sales Manager`: `read` (tạo tự động qua backend `ignore_permissions=True`; chặn `write`/`delete` từ UI/API).
  - `Sales User`: `read` thông qua API kiểm quyền theo `merge_request` liên quan.
  - `Guest`: `HTTP 403`.

---

## 3. Thiết kế API Backend

Tập trung vào module `doublet_crm/api/duplicate_merge.py` (hoặc tách nhẹ `needs_review.py` + `duplicate_merge.py` cùng dùng chung helper quyền & chuẩn hóa). Mọi endpoint đều kiểm tra `_require_authenticated_crm_user()` đầu hàm — **`Guest` luôn trả `HTTP 403`**.

### 3.1 Hàng chờ `Needs Review` đa kênh (`NEW-03`)

#### `GET/POST doublet_crm.api.duplicate_merge.get_unified_needs_review(channel="", search="", offset=0, limit=30)`
Gom các mục chưa định danh / xung đột định danh từ 3 nguồn thật (không tạo bảng song song):
1. **Zalo OA (`channel="zalo"`):**
   - Nguồn: `DoubleT Conversation` có `identity_status in ("Pending", "Conflict")` HOẶC `(lead is None and contact is None)`.
   - Phân quyền: lọc bằng `zalo_workflow.conversation_query(user)` + `can_access(assigned_to, user)`. `Sales User` chỉ thấy hội thoại được giao; `Sales Manager`/`System Manager`/`Administrator` thấy toàn hàng đợi.
   - Deep link: `/contact-center/inbox?conversation=<name>`.
2. **Email (`channel="email"`):**
   - Nguồn: `Communication` có `doublet_email_state == "Needs Review"` và `doublet_email_thread` được set (gom theo thread gốc).
   - Phân quyền: tái sử dụng `_principal()`, `_queue_accounts()`, `_allowed()` của `doublet_crm/email_inbox.py`. `Sales User` chỉ thấy mailbox mình được gán trong `User Email`.
   - Deep link: `/contact-center/inbox?channel=email&thread=<thread_name>`.
3. **WooCommerce (`channel="woocommerce"`):**
   - Nguồn: `DoubleT WooCommerce Log` có `status == "Needs Review"` và `error_code == "identity_review"` chưa có `DoubleT WooCommerce Resolution` và `retry_payload` chưa hết hạn.
   - Phân quyền: chỉ hiển thị với `Administrator` / `System Manager` (khớp `_require_system_manager()` của `woocommerce.py`). Với `Sales Manager` / `Sales User`, trả `channel_access.woocommerce = False`, `counts.woocommerce = None` (không coi unknown/restricted là `0`).
   - Deep link: `/settings/integrations/woocommerce?log=<log_name>`.

- **Payload trả về:**
  ```json
  {
    "items": [
      {
        "channel": "zalo | email | woocommerce",
        "item_id": "...",
        "title": "Tên hiển thị / Tiêu đề / Mã đơn Woo",
        "subtitle": "Email / SĐT / External ID / Mailbox",
        "status_badge": "Conflict | Pending | Needs Review",
        "reason": "Mô tả nguyên nhân cần rà soát",
        "occurred_at": "2026-12-18 10:30:00",
        "can_resolve_inline": true,
        "deep_link": "/contact-center/inbox?...",
        "meta": {}
      }
    ],
    "counts": { "zalo": 2, "email": 1, "woocommerce": null, "total": 3 },
    "channel_access": { "zalo": true, "email": true, "woocommerce": false },
    "next_offset": null
  }
  ```
- **Xử lý từ hàng chờ:** UI gọi trực tiếp API chuẩn đã có lock & audit của từng kênh:
  - Zalo: `doublet_crm.zalo_inbox.link_customer` / `create_lead` (hoặc mở deep link).
  - Email: `doublet_crm.email_inbox.link_record`.
  - WooCommerce: `doublet_crm.woocommerce.get_identity_review` → `save_identity_resolution` → `retry_log`.

### 3.2 Phát hiện hồ sơ trùng & Giữ riêng (`CRM-06`)

#### Quy tắc chuẩn hóa định danh
- **`normalize_email(val)`:** `str(val or "").strip().lower()`; bỏ qua nếu rỗng hoặc không hợp lệ.
- **`normalize_phone(val)`:** giữ chữ số, quy đổi đầu `+84` / `84` (độ dài 11 số) về `0xxxxxxxxx` (độ dài 10 số) để bắt trùng `0901234567` ↔ `+84 901 234 567`; bỏ qua nếu `< 8` chữ số.
- **`normalize_tax_id(val)`:** bỏ khoảng trắng, dấu gạch ngang, uppercase; bỏ qua nếu `< 6` ký tự.
- **`normalize_name(val)`:** `re.sub(r"\s+", " ", str(val or "").strip().lower())`.

#### Quy tắc phân loại mức độ trùng
| Entity | `Definite` (Trùng chắc chắn) | `Probable` (Nghi vấn trùng) |
|---|---|---|
| `DoubleT Contact` | Khớp `email` chuẩn hóa HOẶC khớp `phone` chuẩn hóa | Khớp `first_name + last_name` chuẩn hóa (không rỗng) cùng `company` (nếu có) |
| `DoubleT Company` | Khớp `tax_id` chuẩn hóa HOẶC khớp `email` chuẩn hóa HOẶC khớp `phone` chuẩn hóa | Khớp `company_name` chuẩn hóa |
| `DoubleT Lead` | Khớp `email` chuẩn hóa HOẶC khớp `phone` chuẩn hóa | Khớp `first_name + last_name` chuẩn hóa cùng `company_name` chuẩn hóa |

#### Endpoints phát hiện trùng
1. **`GET/POST doublet_crm.api.duplicate_merge.scan_duplicates(entity_type="DoubleT Contact", confidence="", search="", limit=50)`:**
   - Validate `entity_type` thuộc allowlist 3 DocType.
   - Đọc tập bản ghi **permission-scoped** qua `frappe.get_list(entity_type, filters={"merged_into": ["in", ["", None]]}, ...)` (cap hợp lý để tránh full-table scan vượt ngưỡng).
   - Loại trừ các cặp đã có `DoubleT Duplicate Merge Request` ở trạng thái `Dismissed` (`Keep Separate`) hoặc `Merged`.
   - Gắn cờ `pending_request_name` nếu cặp đó đang có yêu cầu `Pending`.
   - Trả về danh sách các cặp trùng kèm `match_confidence`, `match_reasons`, thông tin tóm tắt của 2 hồ sơ (không lộ field ngoài quyền).
2. **`GET/POST doublet_crm.api.duplicate_merge.get_record_duplicates(entity_type, name)`:**
   - Kiểm tra `read` trên `(entity_type, name)`.
   - Trả về danh sách hồ sơ trùng permission-scoped của riêng hồ sơ đó (dùng để nâng cấp cảnh báo trùng trên `DoubleTContactDataPanel.vue`, `CompanyDetailView.vue`, `FrappeLead.vue` kèm nút **Đề xuất gộp**).
3. **`POST doublet_crm.api.duplicate_merge.dismiss_duplicate_pair(entity_type, record_a, record_b, reason)`:**
   - Chỉ cho phép khi caller có quyền `read` cả 2 hồ sơ và `reason` không rỗng (≤ 500 ký tự).
   - Tạo `DoubleT Duplicate Merge Request` với `request_type = "Keep Separate"`, `status = "Dismissed"` + ghi `DoubleT Duplicate Merge Log` (`action = "Kept Separate"`).

### 3.3 Quy trình `Request → Approve/Reject → Execute Merge` (`EXT-04`)

```mermaid
stateDiagram-v2
    [*] --> Pending: create_merge_request (Sales User / Manager)
    Pending --> Approved: approve_merge_request (Manager / Admin)
    Pending --> Rejected: reject_merge_request (Manager / Admin + review_note)
    Pending --> Cancelled: cancel_merge_request (Requester / Manager)
    Approved --> Merged: execute_merge (Savepoint + Row Lock + Reparent + Soft-Merge)
    Approved --> Failed: execute_merge lỗi (Rollback Savepoint + Log lỗi)
    Failed --> Approved: Retry sau khi khắc phục xung đột (Manager / Admin)
```

#### Endpoints quy trình gộp
1. **`GET/POST doublet_crm.api.duplicate_merge.preview_merge(entity_type, primary_record, duplicate_record)`:**
   - Kiểm tra quyền `read` trên cả 2 bản ghi, kiểm tra `primary != duplicate`, cả 2 chưa bị `merged_into`.
   - Trả về:
     - `fields`: danh sách trường hợp lệ theo allowlist của `entity_type` kèm giá trị `primary_value`, `duplicate_value`, `default_choice` (`primary` nếu có giá trị, ngược lại `duplicate`).
     - `impact_counts`: số bản ghi liên kết đang trỏ tới `duplicate_record` theo từng DocType (Deals, Quotations, Orders, Conversations, WooCommerce, Tasks, Notes, Appointments, Calls, Communications, Files…).
     - `warnings`: danh sách cảnh báo nghiệp vụ (VD: khác `company` giữa 2 Contact, Lead đã `CONVERTED`, xung đột `WooCommerce Customer` cùng `connection`…).
     - `blocking_errors`: lỗi chặn gộp (VD: cả 2 Lead đều đã `CONVERTED` sang 2 Contact/Company khác nhau — yêu cầu gộp Contact/Company tương ứng thay vì gộp Lead; hoặc 1 Lead đã `CONVERTED` nhưng bị chọn làm `duplicate_record` thay vì `primary_record`).
2. **`POST doublet_crm.api.duplicate_merge.create_merge_request(entity_type, primary_record, duplicate_record, field_overrides, reason, auto_approve_and_execute=False)`:**
   - Kiểm tra `preview_merge` không có `blocking_errors`.
   - Kiểm tra chống trùng `Pending` theo `pair_key` dưới row lock.
   - Validate `field_overrides` chỉ chứa trường trong allowlist của `entity_type`; chặn `Sales User` đổi `*_owner` sang người khác (theo `validate_crm_protected_fields`).
   - Lưu `DoubleT Duplicate Merge Request` (`status = "Pending"`) + ghi `DoubleT Duplicate Merge Log` (`action = "Requested"`).
   - Nếu `requested_by` là `Sales User`: gửi `Notification Log` tới các `Sales Manager` / `System Manager` đang active.
   - Nếu `auto_approve_and_execute=True`: chỉ hợp lệ khi actor là `Administrator` / `System Manager` / `Sales Manager` (nếu `Sales User` truyền `True` → từ chối `HTTP 403`).
3. **`GET/POST doublet_crm.api.duplicate_merge.list_merge_requests(status="", entity_type="", offset=0, limit=30)`** & **`get_merge_request(name)`:**
   - `Administrator` / `System Manager` / `Sales Manager`: xem toàn bộ danh sách + audit logs.
   - `Sales User`: chỉ xem yêu cầu do mình tạo hoặc có quyền đọc cả 2 hồ sơ.
4. **`POST doublet_crm.api.duplicate_merge.approve_merge_request(name, review_note="", execute_now=True)`:**
   - Chỉ `Administrator` / `System Manager` / `Sales Manager` (`Sales User` / `Guest` → `HTTP 403`).
   - Khóa dòng `merge_request` (`for_update=True`), xác minh `status == "Pending"`, cập nhật `Approved`, ghi log `Approved`. Nếu `execute_now=True`, gọi thẳng `_execute_merge_locked(req)`.
5. **`POST doublet_crm.api.duplicate_merge.reject_merge_request(name, review_note)`:**
   - Chỉ `Administrator` / `System Manager` / `Sales Manager` (`HTTP 403` cho role khác).
   - Bắt buộc `review_note` không rỗng (≤ 500 ký tự). Cập nhật `status = "Rejected"`, ghi log `Rejected`, gửi `Notification Log` báo cho `requested_by`.
6. **`POST doublet_crm.api.duplicate_merge.cancel_merge_request(name)`:**
   - Cho phép `requested_by` hoặc Manager hủy khi `status == "Pending"`.
7. **`POST doublet_crm.api.duplicate_merge.execute_merge(name)`:**
   - Chỉ `Administrator` / `System Manager` / `Sales Manager` (`HTTP 403` cho role khác).
   - **Idempotency:** nếu `req.status == "Merged"` → trả về kết quả đã lưu mà không chạy lại.
   - **Concurrency & Transaction Safety:**
     - Khóa `merge_request` (`for_update=True`).
     - Khóa 2 bản ghi theo thứ tự tăng dần của `name` (`sorted([primary, duplicate])`) với `for_update=True` để chống deadlock.
     - Tái kiểm tra cả 2 bản ghi chưa có `merged_into` và không có `blocking_errors`.
     - Chụp `before_snapshot_json`.
     - Tạo `frappe.db.savepoint("doublet_duplicate_merge")`:
       1. Áp dụng `field_overrides` lên `primary_record` (chỉ các field allowlist; lưu qua `primary.save()`, gắn cờ nội bộ nếu Manager đổi owner).
       2. Chạy **Reparenting Matrix** (mục 3.4) cập nhật toàn bộ liên kết từ `duplicate_record` → `primary_record` mà **không** reprice Quotation/Order, **không** nhân bản Message/Communication/Call Log.
       3. Đánh dấu soft-merge trên `duplicate_record`: `merged_into = primary_record`, `merged_at = now_datetime()` (và `status = "JUNK"` nếu là Lead chưa `CONVERTED`).
       4. Cập nhật `req.status = "Merged"`, `executed_by`, `executed_at`, `execution_summary_json`.
       5. Ghi `DoubleT Duplicate Merge Log` (`action = "Merged"`, `before_snapshot_json`, `after_snapshot_json`, `reparent_counts_json`).
       6. Gửi `Notification Log` báo kết quả cho `requested_by`.
     - Nếu bất kỳ bước nào phát sinh exception: `frappe.db.rollback(save_point="doublet_duplicate_merge")`, cập nhật `req.status = "Failed"`, `req.error_message = str(exc)[:500]`, ghi `DoubleT Duplicate Merge Log` (`action = "Failed"`), trả lỗi rõ ràng (không crash nửa vời).

### 3.4 Ma trận bảo toàn & chuyển liên kết (Reparenting Matrix)

Được đối chiếu 100% từ toàn bộ schema `doublet_crm/doublet_crm/doctype/*/*.json` và Frappe core:

| Entity gộp | DocType liên kết | Trường cập nhật | Quy tắc an toàn & chống xung đột |
|---|---|---|---|
| **DoubleT Contact** | `DoubleT Deal` | `contact` | Cập nhật `contact = primary`. Nếu `deal_type == "COMPANY"` và `primary.company` khớp `deal.company` (hoặc rỗng) giữ nguyên; giữ nguyên giá trị/stage. |
| | `DoubleT Deal Contact` (child) | `contact` | Nếu `(parent, primary, role)` đã tồn tại → giữ dòng của `primary` (gộp `notes` nếu `primary` trống, giữ `is_primary=1` nếu một trong hai là primary) và xóa dòng trùng; ngược lại cập nhật `contact = primary`. |
| | `DoubleT Quotation` | `contact` | Cập nhật `contact = primary` bằng `db_set` / bypass reprice; **bảo toàn 100% snapshot giá, dòng sản phẩm, chiết khấu, tổng tiền, terms**. |
| | `DoubleT Order` | `contact` | Cập nhật `contact = primary`; **bảo toàn 100% snapshot đơn hàng**. |
| | `DoubleT Lead` | `converted_contact` | Cập nhật `converted_contact = primary`. |
| | `DoubleT Conversation` | `contact` | Cập nhật `contact = primary` (giữ nguyên PK `source+oa_id+external_user_id`), ghi `DoubleT Conversation Event`. Nếu Conversation đồng thời có `lead` trỏ tới Lead chưa convert → không phá vỡ guard `ensure_customer_identity`. |
| | `DoubleT Conversation CSAT` | `contact` | Cập nhật `contact = primary`. |
| | `DoubleT WooCommerce Customer` | `contact` | Kiểm tra trong cùng `connection`: nếu `primary` chưa gắn `external_customer_id` khác → cập nhật `contact = primary`; nếu xung đột 2 `external_customer_id` khác nhau trên cùng 1 `connection` → báo `blocking_error` ở bước preview/execute để tránh hỏng mapping Woo. |
| | `DoubleT WooCommerce Order`, `Log`, `Resolution` | `contact`, `selected_contact`, `candidate_contact` | Cập nhật sang `primary`. |
| | Dynamic Links CRM | `DoubleT Task` (`reference_docname`), `DoubleT Note` (`reference_name`), `DoubleT Appointment` (`reference_docname`), `DoubleT Call Log` (`reference_name`) | Cập nhật nơi `reference_doctype == "DoubleT Contact"` và reference == `duplicate`. |
| | Frappe Core | `Communication` (`reference_name`), `Comment` (`reference_name`), `File` (`attached_to_name`) | Cập nhật nơi doctype == `"DoubleT Contact"`; **giữ nguyên `File.is_private`** (không công khai file private). |
| **DoubleT Company** | `DoubleT Contact` | `company` | Cập nhật `company = primary`. |
| | `DoubleT Deal` | `company` | Cập nhật `company = primary`. |
| | `DoubleT Quotation`, `DoubleT Order` | `company` | Cập nhật `company = primary`; **bảo toàn 100% snapshot**. |
| | `DoubleT Lead` | `converted_company` | Cập nhật `converted_company = primary`. |
| | Dynamic Links CRM & Frappe Core | `Task`, `Note`, `Appointment`, `Call Log`, `Communication`, `Comment`, `File` | Cập nhật nơi doctype == `"DoubleT Company"`. |
| **DoubleT Lead** | `DoubleT Deal` | `source_lead` | Cập nhật `source_lead = primary`. |
| | `DoubleT Conversation`, `Conversation CSAT` | `lead` | Cập nhật `lead = primary`; ghi `DoubleT Conversation Event`. |
| | `DoubleT Lead Assignment Log` | `lead` | Cập nhật `lead = primary`. |
| | `DoubleT n8n Log` | `lead_name` | Cập nhật `lead_name = primary`. |
| | Dynamic Links CRM & Frappe Core | `Task`, `Note`, `Appointment`, `Call Log`, `Communication`, `Comment`, `File` | Cập nhật nơi doctype == `"DoubleT Lead"`. |

#### Allowlist trường được phép chọn giữ lại (`field_overrides`)
- **`DoubleT Contact`:** `first_name`, `last_name`, `phone`, `email`, `birthday`, `address`, `source`, `company`, `price_list`, `job_title`, `notes` (và `contact_owner` chỉ khi actor là Manager/Admin).
- **`DoubleT Company`:** `company_name`, `tax_id`, `phone`, `email`, `website`, `address`, `industry`, `size`, `price_list` (và `company_owner` chỉ khi actor là Manager/Admin).
- **`DoubleT Lead`:** `first_name`, `last_name`, `phone`, `email`, `company_name`, `source`, `campaign`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`, `notes` (và `lead_owner` chỉ khi actor là Manager/Admin). Tuyệt đối không cho ghi đè `converted_contact`, `converted_company`, `converted_deal`, `converted_on`, `merged_into`, `merged_at`.

---

## 4. Ma trận Phân quyền RBAC (4 vai trò + Guest)

Backend là security boundary duy nhất; frontend chỉ ẩn/hiện nút theo quyền để cải thiện UX.

| Chức năng / API | `Administrator` | `System Manager` | `Sales Manager` | `Sales User` | `Guest` |
|---|---|---|---|---|---|
| `get_unified_needs_review` | Toàn bộ 3 kênh (Zalo, Email, Woo) | Toàn bộ 3 kênh (Zalo, Email, Woo) | Zalo + Email toàn hàng đợi; Woo `restricted` (`None`) | Zalo được giao + Email mailbox được gán; Woo `restricted` (`None`) | **HTTP 403** |
| `scan_duplicates` / `get_record_duplicates` | Toàn bộ | Toàn bộ | Toàn bộ | Chỉ các cặp mà user có quyền `read` **cả 2 hồ sơ** (không lộ hồ sơ của Sales User khác) | **HTTP 403** |
| `dismiss_duplicate_pair` (`Keep Separate`) | Có | Có | Có | Chỉ trên cặp có quyền `read` cả 2 hồ sơ | **HTTP 403** |
| `preview_merge` & `create_merge_request` (`Pending`) | Có | Có | Có | Có (chỉ trên cặp có quyền `read` cả 2 hồ sơ; không đổi owner) | **HTTP 403** |
| `auto_approve_and_execute=True` | Có | Có | Có | **HTTP 403** | **HTTP 403** |
| `approve_merge_request` / `reject_merge_request` / `execute_merge` | Có | Có | Có | **HTTP 403** | **HTTP 403** |
| `cancel_merge_request` | Có | Có | Có | Chỉ yêu cầu `Pending` do chính mình tạo | **HTTP 403** |
| `list_merge_requests` / `get_merge_request` | Toàn bộ | Toàn bộ | Toàn bộ | Chỉ yêu cầu do mình tạo hoặc đọc được cả 2 hồ sơ | **HTTP 403** |

---

## 5. Thiết kế Frontend UI (`UI_DESIGN_STANDARD.md` v1.0) & i18n (`vi.csv`)

### 5.1 Kiến trúc màn hình & Điều hướng (Không phá vỡ scope Thư)
- **Không sửa** các file lõi Contact Center của Thư (`ContactCenterInbox.vue`, `EmailInbox.vue`, `ZaloInbox.vue`).
- Tạo mới 1 hub tập trung:
  - Route: `/data-hygiene` (name: `DataHygiene`, component: `frontend/src/pages/DataHygieneView.vue`), hỗ trợ query `?tab=needs-review|duplicates|requests` (`NAV-04`).
  - Lối vào trên `AppSidebar.vue` (nhóm CRM, dưới `Companies`/`Campaigns`): **Làm sạch dữ liệu** (`Data Hygiene` / `Needs Review & Merge`) — chỉ hiện cho user đã đăng nhập có quyền CRM.
- **3 Tab trong `DataHygieneView.vue`:**
  1. **Cần rà soát (`Needs Review`):**
     - Bộ lọc theo kênh (`Tất cả`, `Zalo OA`, `Email`, `WooCommerce` — ẩn hoặc đánh dấu restricted nếu không có quyền), ô tìm kiếm, KPI badges theo kênh (`tabular-nums`).
     - Mỗi dòng hiển thị badge kênh, tiêu đề, thông tin định danh (email/SĐT/ID ngoài), lý do, thời gian (`dd/mm/yyyy HH:mm`) và nút hành động **Mở xử lý** (deep link sang đúng thread Zalo/Email hoặc log WooCommerce) / **Liên kết nhanh** khi hỗ trợ.
  2. **Hồ sơ trùng (`Duplicates`):**
     - Chọn loại hồ sơ (`Contact`, `Company`, `Lead`), lọc mức độ (`Tất cả`, `Trùng chắc chắn`, `Nghi vấn`), tìm kiếm.
     - Hiển thị từng cặp trùng với badge `Definite` (đỏ/cam) / `Probable` (vàng), lý do khớp, nút **So sánh & Đề xuất gộp** (mở `MergeComparisonModal.vue`) và **Giữ riêng** (mở Dialog nhập lý do theo `DLG-01`).
  3. **Yêu cầu duyệt gộp (`Merge Requests`):**
     - Lọc trạng thái (`Pending`, `Approved`, `Merged`, `Rejected`, `Failed`, `Dismissed`), bảng lịch sử + modal xem chi tiết (`MergeRequestDetailModal.vue`).
     - Với `Sales Manager` / `System Manager` / `Administrator`: nút **Duyệt & Gộp**, **Từ chối** (bắt buộc nhập lý do), **Thử lại** (nếu `Failed`).
     - Với `Sales User`: xem trạng thái, lý do từ chối và nút **Hủy yêu cầu** (khi `Pending`).
- **Tích hợp nhẹ vào màn hình chi tiết hiện có (Reuse first):**
  - `DoubleTContactDataPanel.vue`: giữ nguyên cảnh báo trùng hiện có, bổ sung nút **Đề xuất gộp** bên cạnh **Open existing** khi đang sửa Contact đã tồn tại.
  - `ContactDetailView.vue`, `CompanyDetailView.vue`, `FrappeLead.vue`: nếu hồ sơ có `merged_into`, hiển thị banner cảnh báo rõ ràng kèm link chuyển sang hồ sơ chính.

### 5.2 Modal so sánh & chọn trường (`MergeComparisonModal.vue`)
- Nền trắng đặc `bg-white` (`style="background-color: #ffffff;"`), `z-50`, body cuộn được khi dài, footer dính đáy (`Cancel` trái, `Gửi yêu cầu duyệt` / `Duyệt & Gộp ngay` phải — tuân thủ `DLG-01`, `DLG-02`, `RES-02`).
- Cho phép đảo vai trò **Hồ sơ chính ↔ Hồ sơ trùng** bằng 1 nút (khóa đảo nếu 1 Lead đã `CONVERTED`).
- Bảng so sánh 2 cột (Hồ sơ chính vs Hồ sơ trùng) có radio chọn giá trị giữ lại từng trường.
- Khối tóm tắt **Tác động liên kết** (`impact_counts`: số Deal, Quotation, Order, Conversation, Task/Note/Call/Email sẽ chuyển sang hồ sơ chính) + cảnh báo `warnings` / lỗi chặn `blocking_errors`.
- Ô nhập **Lý do gộp (`*`)** bắt buộc (`FORM-01`).

### 5.3 Chuẩn UI & Responsive áp dụng (`UI_DESIGN_STANDARD.md` v1.0)
- Quy tắc áp dụng: `NAV-01`, `NAV-04`, `NAV-06`, `BTN-01..03`, `DLG-01..03`, `FORM-01..04`, `LIST-01..04`, `ERR-01` (dùng `RecordLoadError.vue` / `recordErrors.js`), `DATA-01`, `RES-01..03`, `A11Y-01..02`.
- Breakpoint nghiệm thu: Chrome 100% tại `1440×900`, `1366×768`, `1024×768` và smoke mobile `390×844` (card layout `< 640px`, không tràn ngang, không che nút footer dialog).

### 5.4 Việt hóa (`doublet_crm/translations/vi.csv`)
- 100% nhãn UI, tiêu đề, badge trạng thái, thông báo lỗi/thành công và chuỗi backend `_()` phải được bọc `__()` và dịch đầy đủ vào `doublet_crm/translations/vi.csv` (dự kiến ~65–80 chuỗi: `Data Hygiene`, `Needs Review`, `Duplicates`, `Merge Requests`, `Definite Duplicate`, `Probable Duplicate`, `Keep Separate`, `Primary Record`, `Duplicate Record`, `Swap Primary`, `Request Merge`, `Approve & Merge`, `Reject Merge`, `Merged into`, v.v.), xác minh bằng `frontend/tests/translation.test.mjs` (0 missing keys, 0 placeholder mismatches).

---

## 6. Kế hoạch Verification & Focused Tests (Chạy sau khi được duyệt IMPLEMENT)

### 6.1 Backend Focused Tests (trên QA site được phê duyệt)
Tạo mới `doublet_crm/test_duplicate_merge.py` phủ các nhóm kịch bản:
1. **Unified Needs Review (`NEW-03`):**
   - Gom đúng Zalo (`Pending`/`Conflict`), Email (`Needs Review`), WooCommerce (`Needs Review` + `identity_review`).
   - RBAC 4 vai trò + `Guest 403`: `Sales User A` không thấy Zalo/Email của `Sales User B`; `Sales User` & `Sales Manager` nhận `woocommerce = None` (không lộ log Woo); `System Manager`/`Administrator` thấy đủ 3 kênh.
2. **Duplicate Detection & Keep Separate (`CRM-06`):**
   - Chuẩn hóa phone (`+84 901 234 567` vs `0901234567`), email hoa/thường, `tax_id` có dấu gạch ngang.
   - Phân biệt `Definite` vs `Probable`.
   - `Sales User A` không thấy cặp trùng chứa bản ghi của `Sales User B` (không rò rỉ dữ liệu ngoài quyền).
   - `dismiss_duplicate_pair` lưu `Keep Separate` + audit log và ẩn cặp đó khỏi lần quét kế tiếp.
3. **Merge Workflow, Reparenting, Snapshot & Rollback (`EXT-04`):**
   - Happy path `Sales User` tạo request → `Sales Manager` duyệt & thực thi gộp `DoubleT Contact`: kiểm tra `field_overrides`, kiểm tra **Deal, Deal Contact (dedupe không trùng), Quotation (giữ nguyên snapshot tổng tiền/items), Order (giữ nguyên snapshot), Lead (`converted_contact`), Conversation + Event, Task/Note/Appointment/Call Log, Communication, File (`is_private=1` giữ nguyên)** đều trỏ đúng về `primary_record`; `duplicate_record.merged_into == primary_record`; có `DoubleT Duplicate Merge Log`.
   - Happy path gộp `DoubleT Company` và `DoubleT Lead` (gồm chặn gộp sai chiều `CONVERTED` Lead).
   - **RBAC negative:** `Guest` nhận `403` trên mọi endpoint; `Sales User` gọi `approve_merge_request` / `reject_merge_request` / `execute_merge` / `auto_approve_and_execute=True` nhận `403`.
   - **Idempotency & Rollback:** gọi lại `execute_merge` trên request đã `Merged` trả kết quả cũ không lỗi; mô phỏng lỗi giữa quá trình reparent → rollback savepoint hoàn toàn (0 bản ghi bị chuyển nửa vời, `duplicate_record.merged_into` vẫn rỗng, request thành `Failed` kèm audit log).
4. **Regression tối thiểu:** `test_zalo_inbox`, `test_email_inbox`, `test_woocommerce`, `test_doublet_lead`, `test_doublet_deal`, `test_doublet_quotation`, `test_doublet_order`, `test_history`.

### 6.2 Frontend Focused Tests
- `frontend/tests/duplicateMerge.test.mjs`: kiểm tra pure helpers (chuẩn hóa trạng thái, phân quyền nút hành động theo role, xây payload `field_overrides`, kiểm tra `blocking_errors`, định dạng `dd/mm/yyyy HH:mm`, xử lý `counts.woocommerce === null`).
- `frontend/tests/translation.test.mjs`: đảm bảo 0 missing keys trong `vi.csv`.

### 6.3 Manual Browser QA (Do người dùng thực hiện sau HANDOFF — không tự chạy browser)
- Đăng nhập `Sales User` vs `Sales Manager` vs `Administrator` trên Chrome zoom `100%` (`1440×900`, `1366×768`, `390×844`):
  - Kiểm tra tab **Needs Review** gom đúng 3 kênh theo quyền và deep link mở đúng ngữ cảnh.
  - Kiểm tra tab **Duplicates** phát hiện đúng trùng SĐT/Email, thử **Giữ riêng** và **Đề xuất gộp**.
  - Kiểm tra **Sales User** gửi yêu cầu → **Sales Manager** nhận thông báo, so sánh trường, **Duyệt & Gộp** → mở hồ sơ chính xác nhận toàn bộ Deal/Quotation/Order/Activity/Chat/Email còn nguyên vẹn; mở hồ sơ cũ xác nhận hiển thị banner `Đã gộp vào...`.

---

## 7. Tiêu chí nghiệm thu Cụm 1B (Acceptance Gate)
1. **Unified Needs Review (`NEW-03`):** Gom đúng hàng chờ Zalo/Email/WooCommerce theo quyền từng vai trò (`Guest 403`, không lộ dữ liệu kênh ngoài quyền) và xử lý/điều hướng được về đúng luồng gốc.
2. **Duplicate Detection & Keep Separate (`CRM-06`):** Phát hiện chính xác trùng `Definite`/`Probable` trên Contact/Company/Lead theo dữ liệu chuẩn hóa; hỗ trợ đánh dấu `Keep Separate` có lý do & audit log; không rò rỉ bản ghi ngoài quyền.
3. **Approval & Lossless Merge (`EXT-04`):** Quy trình `Request → Approve/Reject → Execute Merge` tuân thủ RBAC 4 vai trò + `Guest 403`; chọn trường giữ lại chính xác; chuyển toàn bộ liên kết/lịch sử không mất và không sửa snapshot Quotation/Order; rollback sạch khi lỗi và idempotent khi retry.
4. **UI/UX & i18n:** Giao diện tuân thủ `UI_DESIGN_STANDARD.md` v1.0, Việt hóa 100% trong `vi.csv`, không phá vỡ Contact Center và các màn hình hiện có.
