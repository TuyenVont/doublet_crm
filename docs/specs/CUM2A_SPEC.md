# Cụm 2A · Task Auto-Triage, Saved Views & Row-Validated Import/Export

- **Batch / Luồng:** `Cụm 2A · Task Auto-Triage, Saved Views & Row-Validated Import/Export` (`EXT-12`, `EXT-25`, `EXT-26`)
- **Owner:** Tuyền | **Branch:** `feat/cum2a-triage-saved-views-import`
- **Baseline:** `origin/main` (`9d91922`, sau PR #81 B15, PR #83 Cụm 1C, PR #84 B10)
- **Trạng thái đặc tả:** `PLAN_ONLY` (Đã chốt 4 điểm thiết kế mở khóa `BLOCKED_SPEC` cho `EXT-12`, `EXT-25`, `EXT-26` — dừng chờ duyệt triển khai)
- **Tài liệu tham chiếu:**
  - [B09 Batch Scope — Appointment Reminder & Email Status](../batches/B09_APPOINTMENT_REMINDER_EMAIL_STATUS.md) (`EXT-12`, `EXT-25`)
  - [B15 Batch Scope — Import/Export & Bulk Actions](../batches/B15_IMPORT_EXPORT_BULK_ACTIONS.md) (`EXT-26`)
  - [B18b Batch Scope — CC Reports & Saved Views](../batches/B18B_CC_REPORTS_SAVED_VIEWS.md) (`EXT-25`)
  - [B15 Review Record](../reviews/B15_REVIEW.md) & [B15 Spec](../specs/B15_X16_X17_SPEC.md) (`X-16`, `X-17`)
  - [Task & Work Queue](../features/activities/TASKS.md) (`ACT-01`, `EXT-10`, `EXT-12`, `EXT-34`)
  - [Saved Views, Import/Export & Custom Fields](../features/platform/VIEWS_IMPORT_CUSTOM_FIELDS.md) (`EXT-25`, `EXT-26`, `EXT-28`)
  - [Permission Model](../architecture/PERMISSION_MODEL.md)
  - [UI Design Standard v1.0](../architecture/UI_DESIGN_STANDARD.md)

---

## 1. Mục tiêu, Phạm vi & Đối chiếu AS-IS / TO-BE / GAP

### 1.1 Phạm vi Cụm 2A (In Scope)
1. **`EXT-12` — Task Auto-Triage & Sales Work Queue (*Hàng đợi việc cần xử lý lần lượt cho Sales*):**
   - Cung cấp chế độ **Triage Queue** trên `Tasks.vue` chấm điểm ưu tiên tự động (`Overdue` → `Due Today` → `Upcoming`, trọng số `Priority` & `Callback Task`) để nhân viên kinh doanh xử lý lần lượt từng việc (hoàn thành / bắt đầu / dời hạn) và tự động mở việc kế tiếp.
   - Bổ sung 1 tab phụ read-only **"Deals needing follow-up"** (các Deal đang mở trong quyền đọc chưa có Task mở hoặc đang có Task quá hạn, kèm nút tạo nhanh Task theo `BF-06`).
2. **`EXT-25` — Saved Views (*Lưu, dùng lại và chia sẻ bộ lọc danh sách*):**
   - Cho phép lưu, mở lại, đặt mặc định, sửa và xóa bộ lọc (kèm Search, Tag `EXT-28`, chế độ hiển thị List/Kanban) trên 5 trang danh sách cốt lõi: `LeadsView`, `DealsView`, `ContactsView`, `CompaniesView`, `Tasks`.
   - Hỗ trợ 2 phạm vi: **`Personal`** (cá nhân) và **`Shared`** (chia sẻ đội nhóm; dữ liệu trả về luôn lọc theo quyền record-level của người đang xem).
3. **`EXT-26` — Row-Validated Import & Filtered List Export (*Nhập Lead/Contact kiểm lỗi từng dòng & Xuất danh sách đã lọc*):**
   - Nhập `DoubleT Lead` và `DoubleT Contact` từ `.csv` / `.xlsx` (≤ `5MB`, ≤ `500` dòng/lượt) qua 2 bước bắt buộc: **Validate / Dry-Run Preview** (báo lỗi & trùng từng dòng) → **Confirm Import** (savepoint từng dòng, mặc định `Skip` bản ghi trùng).
   - Xuất danh sách đã lọc (kể cả Tag `EXT-28` & Saved View `EXT-25`) cho `DoubleT Lead`, `DoubleT Deal`, `DoubleT Contact`, `DoubleT Company`, `DoubleT Task` ra `.csv` (UTF-8 BOM) hoặc `.xlsx` (≤ `5,000` bản ghi/lượt) đúng `DocPerm export` và chống formula injection (`_safe_cell`).

### 1.2 Ngoài phạm vi (Out of Scope)
- **Email Reminder & Email Open/Delivery Status (`B09` phần còn lại):** tiếp tục giữ `BLOCKED_SPEC` theo `B09_APPOINTMENT_REMINDER_EMAIL_STATUS.md`.
- **Bulk Actions (`X-16`) & 360° Profile PDF/Excel Export (`X-17`):** đã hoàn tất ở B15 (PR #81); Cụm 2A chỉ đảm bảo tương thích 100%, không viết lại hay thay đổi contract B15.
- **Không dùng `ViewControls.vue` / `DataImport.vue` legacy:** hai file này kế thừa từ Frappe CRM cũ (gắn cứng `CRM Lead`, `CRM Deal`, `CRM Organization`, `/crm/leads`), không dùng cho DoubleT DocTypes.

### 1.3 Bằng chứng khảo sát Graphify & Source AS-IS (`origin/main` `9d91922`)
- **Graphify Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** `USED` — truy vấn có scope cho `doublet_task`, `DoubleT Task`, `saved_view`, `import`, `export` → định vị `doublet_task.py`, `test_doublet_task.py`, `test_callback_task_permissions.py`, `DataImport.vue`.
- **Graphify Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** `USED` — truy vấn có scope cho `Tasks.vue`, `ViewControls.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue` → định vị `useDoubleTLeads.js`, `useDoubleTDeals.js`, `useDoubleTContacts.js`, `useDoubleTCompanies.js`, `LayoutHeader.vue`, `ViewBreadcrumbs.vue`.
- **FALLBACK có giới hạn trên `origin/main` (`9d91922`):** đối chiếu trực tiếp source các file mới hơn snapshot (`B15_REVIEW.md`, `B15_X16_X17_SPEC.md`, `bulk_actions.py`, `profile_export.py`, `permissions.py`, `hooks.py`, `doublet_task.json`, `doublet_lead.json`, `doublet_contact.json`, `Tasks.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `ViewControls.vue`, `DataImport.vue`). Không rebuild Graphify.

### 1.4 Đối chiếu AS-IS / TO-BE / GAP

| Hạng mục | AS-IS (`origin/main` `9d91922`) | TO-BE (Cụm 2A) | GAP cần triển khai |
|---|---|---|---|
| `EXT-12` Task Auto-Triage | `Tasks.vue` đã có filter Status/Priority/Due (`EXT-10`) và `BulkActionBar` (`X-16`), nhưng chỉ hiển thị danh sách phẳng; chưa có hàng đợi xử lý tuần tự theo điểm ưu tiên và tab Deal cần follow-up. | Chế độ **Triage Queue** trên `Tasks.vue` (xếp hạng tự động `Overdue`/`Due Today`/`Upcoming` + `Priority` + `Callback`, thao tác nhanh `Complete`/`Start`/`Snooze` tự chuyển mục kế tiếp) + tab phụ read-only **Deals needing follow-up**. | `doublet_crm/api/task_triage.py` + `frontend/src/utils/taskTriage.js` + `TaskTriageQueue.vue` + tích hợp `Tasks.vue` (không đổi schema `DoubleT Task`). |
| `EXT-25` Saved Views | `ViewControls.vue` là legacy Frappe CRM (`CRM Lead`, `CRM Deal`). 5 trang DoubleT (`LeadsView`, `DealsView`, `ContactsView`, `CompaniesView`, `Tasks`) chỉ giữ filter cục bộ/URL query, chưa lưu/chia sẻ được. | DocType `DoubleT Saved View` (`Personal` / `Shared`) lưu filter (gồm cả Tag `EXT-28`), sort, `view_mode`, `is_default`. `SavedViewSelector` & `SavedViewModal` gắn sạch vào 5 trang. | 1 DocType `DoubleT Saved View` + hooks RBAC + `api/saved_views.py` + `utils/savedViews.js` + `SavedViewSelector.vue` + `SavedViewModal.vue` + gắn vào 5 trang. |
| `EXT-26` Import / Export | `DataImport.vue` là legacy Frappe CRM (`CRM *`). Chưa có Import kiểm lỗi từng dòng + chống trùng cho `DoubleT Lead`/`DoubleT Contact`; chưa có nút Export danh sách đã lọc trên 5 List View. | Import 2 bước (`Validate` → `Confirm`) cho Lead/Contact (`.csv`/`.xlsx`, ≤5MB, ≤500 dòng, mặc định `Skip` trùng, giữ quyền `read` trên `DoubleT Company`); Export danh sách đã lọc (`.csv` UTF-8 BOM / `.xlsx` ≤5,000 dòng, `_safe_cell`, `DocPerm export`). | `api/data_transfer.py` + `utils/dataTransfer.js` + `DataImportModal.vue` + `ListExportMenu.vue` + tích hợp vào 5 List Views. |

### 1.5 Ma trận tương thích 100% với B15 (`X-16`, `X-17`) & Cụm 1C (`EXT-01`, `EXT-28`)
- **Với B15 `BulkActionBar.vue` (`X-16`):**
  - `Tasks.vue`: khi chuyển giữa **List View** và **Triage Queue** (hoặc tab **Deals needing follow-up**), bắt buộc gọi `clearSelections()` từ `useBulkActions` để thanh nổi `BulkActionBar` (bottom `z-50`) không giữ selection cũ.
  - `LeadsView.vue`, `DealsView.vue`: `SavedViewSelector`, `DataImportModal` trigger và `ListExportMenu` đặt tại Header / Filter Toolbar; không chạm `BulkActionBar.vue` hay `useBulkActions.js`. Khi áp dụng Saved View mới, gọi `clearSelections()` nếu filter thay đổi.
- **Với B15 `ProfileExportMenu.vue` (`X-17`):**
  - `ProfileExportMenu.vue` chỉ phục vụ xuất hồ sơ 360° tại trang Detail (`ContactDetailView.vue`, `DoubleTEntityDetail.vue`). `ListExportMenu.vue` phục vụ xuất danh sách tại 5 trang List (`LeadsView`, `DealsView`, `ContactsView`, `CompaniesView`, `Tasks`) — tách biệt hoàn toàn.
- **Với Cụm 1C `TagFilterSelect.vue` (`EXT-28`) & `DoubleT Contact Company` (`EXT-01`):**
  - `SavedView` lưu cả `tag` từ `TagFilterSelect.vue` trong `filters_json` và `export_filtered_list` hỗ trợ tham số `tag` lọc chính xác theo `Tag Link`.
  - Khi Import `DoubleT Contact` có cột `company`, `doc.insert()` tự động kích hoạt `DoubleTContact.validate()` (Cụm 1C) để đồng bộ 2 chiều sang Child Table `DoubleT Contact Company`.

---

## 2. Thiết kế Schema, DocType & Migration

### 2.1 `EXT-12` — Không thay đổi Schema `DoubleT Task`
- Giữ nguyên `doublet_task.json` (`title`, `status`, `priority`, `due_date`, `assigned_to`, `reference_doctype`, `reference_docname`, `callback_call_log`, `playbook_stage`).
- **Zero migration risk** cho `DoubleT Task`.

### 2.2 `EXT-25` — DocType mới: `DoubleT Saved View`
- **Module:** `DoubleT CRM` | **Autoname:** `hash` | **Engine:** `InnoDB` | **Title Field:** `view_name`

| Fieldname | Fieldtype | Options / Constraints | Mô tả |
|---|---|---|---|
| `view_name` | `Data` | `reqd=1`, `in_list_view=1`, `length=120` | Tên Saved View |
| `doctype_name` | `Select` | `DoubleT Lead\nDoubleT Deal\nDoubleT Contact\nDoubleT Company\nDoubleT Task` (`reqd=1`, `in_list_view=1`, `search_index=1`) | Trang/DocType áp dụng |
| `scope` | `Select` | `Personal\nShared` (default `Personal`, `reqd=1`, `in_list_view=1`, `search_index=1`) | Phạm vi hiển thị |
| `owner_user` | `Link` | `User`, `reqd=1`, `in_list_view=1`, `search_index=1` | Người sở hữu view |
| `is_default` | `Check` | default `0` | Tự áp dụng khi mở trang |
| `view_mode` | `Data` | mặc định `"list"` (`list`/`kanban`/`triage`) | Chế độ xem lưu kèm |
| `filters_json` | `Long Text` | JSON string hợp lệ | Bộ lọc đã chuẩn hóa theo allowlist |
| `sort_by` | `Data` | tùy chọn | Trường & chiều sắp xếp |
| `view_key` | `Data` | `unique=1`, `read_only=1`, `no_copy=1` | `{scope}|{owner_user_or_shared}|{doctype_name}|{slug(view_name)}` |

- **DocPerm `DoubleT Saved View`:**
  - `System Manager`: `read=1, write=1, create=1, delete=1`.
  - `Sales Manager`: `read=1, write=1, create=1, delete=1`.
  - `Sales User`: `read=1, write=1, create=1, delete=1` — kiểm soát chặt tại `hooks.py` (`permission_query_conditions` & `has_permission`): `Sales User` chỉ đọc được `scope='Shared'` hoặc `owner_user == user`; chỉ `write`/`delete` được bản ghi `scope='Personal'` của chính mình.

### 2.3 `EXT-26` — Không tạo DocType song song
- Import và Export xử lý stateless qua `doublet_crm/api/data_transfer.py`. Không tạo bảng log/staging song song; ghi dữ liệu trực tiếp qua Frappe ORM (`doc.insert()`) để kích hoạt đầy đủ validation, `track_changes` (`B10`), `Lead Assignment Rules` (`EXT-23`), và `DoubleTContact.validate()` (`EXT-01`).

---

## 3. Backend API, Validation & Ma trận RBAC (4 vai trò + Guest `403`)

### 3.1 `EXT-12` — `doublet_crm/api/task_triage.py`
1. `get_triage_queue(owner=None, include_deals=1, limit=50)` (`GET`/`POST`):
   - Chặn `Guest` (`HTTP 403`).
   - Lọc `DoubleT Task` qua `frappe.get_list` (áp dụng sẵn `get_doublet_task_permission_query_conditions`), loại `status in ("Done", "Canceled")`, `limit` clamp `1..100`.
   - Bộ lọc `owner`: `Sales User` chỉ được lọc bản thân hoặc tất cả Task trong phạm vi quyền đọc của mình; `Sales Manager`/`System Manager`/`Administrator` lọc được theo `owner` bất kỳ hoặc `unassigned`.
   - **Công thức chấm điểm Auto-Triage (deterministic):**
     - Nhóm thời hạn: `Overdue` (`+1000` + số giờ quá hạn tối đa `240`), `Due Today` (`+600`), `Upcoming` trong 7 ngày (`+300`), `No Due Date` (`+100`), `Later` (`+50`).
     - Trọng số Priority: `Urgent` (`+400`), `High` (`+250`), `Medium` (`+100`), `Low` (`+0`).
     - Callback Task (`callback_call_log` có giá trị): `+150`.
   - Metadata `reference_docname`: chỉ resolve tiêu đề bản ghi liên kết sau khi kiểm tra `frappe.has_permission(ref_dt, "read", ref_name)`; nếu thiếu quyền đọc trả `reference_title = None` (không rò rỉ tên Lead/Deal/Contact/Company ngoài quyền).
   - Tab phụ `deals_needing_followup` (khi `include_deals=1` và user có `read` trên `DoubleT Deal`): lấy tối đa `30` Deal đang mở (`stage_type not in ("WON", "LOST")`) qua `frappe.get_list`, chọn các Deal **không có Task mở** hoặc **đang có Task quá hạn**, trả kèm `overdue_task_count` và `open_task_count`.
2. `triage_task_action(task_name, action, due_date=None, callback_result=None, callback_notes=None)` (`POST`):
   - Chặn `Guest` (`HTTP 403`).
   - Tải `DoubleT Task`, kiểm tra `doc.check_permission("write")`.
   - Hỗ trợ `action` trong `{"start", "complete", "snooze"}`:
     - `start` → `status = "In Progress"`.
     - `complete` → `status = "Done"` (nếu là Callback Task cần `callback_result` hợp lệ theo controller `DoubleTTask`).
     - `snooze` → cập nhật `due_date` hợp lệ (lớn hơn thời điểm hiện tại hoặc định dạng ISO/Datetime chuẩn).

### 3.2 `EXT-25` — `doublet_crm/api/saved_views.py`
1. `list_saved_views(doctype_name)` (`GET`/`POST`): chặn `Guest` (`403`), kiểm tra `doctype_name` thuộc allowlist 5 DocType và user có quyền `read` trên `doctype_name`. Trả danh sách view `Personal` của user + `Shared` được phép xem.
2. `save_saved_view(doctype_name, view_name, filters=None, scope="Personal", view_mode="list", sort_by=None, is_default=0, name=None)` (`POST`):
   - Chặn `Guest` (`403`).
   - Validate `scope in ("Personal", "Shared")`. **`Sales User` tạo/sửa `scope="Shared"` → chặn `HTTP 403`.**
   - Khi cập nhật (`name` có giá trị): kiểm tra `doc.check_permission("write")`, không cho `Sales User` sửa view của người khác.
   - Lọc `filters` theo allowlist key của từng DocType (loại bỏ key lạ/injection) và lưu vào `filters_json`.
   - Nếu `is_default == 1`: bỏ `is_default` ở các view cùng `(doctype_name, scope, owner_user)` trong cùng transaction.
3. `delete_saved_view(name)` (`POST`) & `set_default_saved_view(name)` (`POST`):
   - Chặn `Guest` (`403`), kiểm tra `doc.check_permission("delete")` / `doc.check_permission("write")`.

### 3.3 `EXT-26` — `doublet_crm/api/data_transfer.py`
1. **Giới hạn an toàn chung:**
   - `ALLOWED_IMPORT_DOCTYPES = {"DoubleT Lead", "DoubleT Contact"}`
   - `ALLOWED_EXPORT_DOCTYPES = {"DoubleT Lead", "DoubleT Deal", "DoubleT Contact", "DoubleT Company", "DoubleT Task"}`
   - `MAX_IMPORT_FILE_BYTES = 5 * 1024 * 1024` (**≤ 5MB**) — từ chối ngay trước khi parse nếu vượt ngưỡng.
   - `MAX_IMPORT_ROWS = 500` (**≤ 500 dòng/lượt**).
   - `MAX_EXPORT_ROWS = 5000` (**≤ 5,000 bản ghi/lượt**).
2. `download_import_template(doctype, file_format="xlsx")` (`GET`/`POST`):
   - Chặn `Guest` (`403`), kiểm tra `frappe.has_permission(doctype, "create")`. Trả file mẫu `.csv` UTF-8 BOM hoặc `.xlsx`.
3. `validate_import_file(doctype, file_content_b64, filename, duplicate_policy="skip")` (`POST`):
   - Chặn `Guest` (`403`), kiểm tra `frappe.has_permission(doctype, "create")`.
   - Kiểm tra kích thước decoded `<= 5MB`, phần mở rộng `.csv` / `.xlsx`, số dòng dữ liệu `1..500`.
   - **Validation từng dòng:**
     - Trường bắt buộc: `first_name` không rỗng.
     - Định dạng `email` hợp lệ (nếu có); chuẩn hóa SĐT `+84`↔`0` (tái sử dụng helper chuẩn hóa từ `duplicate_merge.py`).
     - Validate Link fields (`source` → `DoubleT Lead Source`, `campaign` → `DoubleT Campaign`) tồn tại; **riêng `DoubleT Contact.company` bắt buộc kiểm tra `frappe.has_permission("DoubleT Company", "read", company)`** (nếu không có quyền đọc Company thì báo lỗi dòng rõ ràng, tuyệt đối không dùng `ignore_permissions=True`).
     - Validate Select (`DoubleT Lead.status` thuộc tập hợp lệ, không nhận `CONVERTED` khi import mới).
     - `lead_owner` / `contact_owner`: `Sales User` chỉ được để trống hoặc gán chính mình (gán user khác báo lỗi quyền dòng); Manager/Admin kiểm tra user active CRM role.
     - Phát hiện trùng (theo Email chuẩn hóa hoặc SĐT chuẩn hóa) cả **trong cùng file** và **với bản ghi hiện có trong DB**; khi trùng chỉ báo `row`, `matched_by` (`email`/`phone`) và `reason`, **không lộ tên/ID bản ghi ngoài quyền đọc**.
   - **Không ghi DB**; trả `{total_rows, valid_rows, duplicate_rows, error_rows, preview_rows, errors: [{row, field, reason}]}`.
4. `execute_import_file(doctype, file_content_b64, filename, duplicate_policy="skip")` (`POST`):
   - Mặc định `duplicate_policy = "skip"` (chỉ hỗ trợ `"skip"` trong phạm vi Cụm 2A).
   - Chạy lại toàn bộ validation như bước `validate_import_file`.
   - Mỗi dòng hợp lệ được chèn trong `frappe.db.savepoint` riêng (`doc.insert()`, không `ignore_permissions=True`), khôi phục `frappe.local.message_log` khi lỗi để lỗi 1 dòng không làm hỏng lô.
   - Khi `DoubleT Lead` để trống `lead_owner`, `doc.insert()` tự động kích hoạt `EXT-23` Lead Assignment Rules (`before_insert`/`after_insert`).
   - Trả `{doctype, total, imported, skipped_duplicates, failed, imported_names, errors: [{row, field, reason}]}`.
5. `export_filtered_list(doctype, file_format="csv", filters=None, search=None, tag=None)` (`POST`/`GET`):
   - Chặn `Guest` (`403`).
   - Kiểm tra cả `frappe.has_permission(doctype, "read")` **và** `frappe.has_permission(doctype, "export")` (`DocPerm export`).
   - Xây dựng điều kiện lọc khớp 100% với bộ lọc List View + `Tag Link` (nếu `tag` có giá trị, tái sử dụng query chuẩn từ `tags.py`) + `frappe.get_list(..., limit_page_length=5000)` permission-scoped.
   - Áp dụng `doc.apply_fieldlevel_read_permissions()` / lọc cột theo quyền đọc trường (`permlevel`).
   - Toàn bộ ô dữ liệu đi qua `_safe_cell` / `_xlsx_cell_value` từ `doublet_crm.report_tools` để chống CSV/Excel formula injection (`=`, `+`, `-`, `@`).

### 3.4 Ma trận RBAC (4 vai trò + Guest `403`)

| Endpoint / Hành động | `Administrator` | `System Manager` | `Sales Manager` | `Sales User` | `Guest` |
|---|---|---|---|---|---|
| `task_triage.*` | Full | Full | Full (lọc mọi owner) | Chỉ Task/Deal trong quyền đọc/ghi | `HTTP 403` |
| `saved_views` (`Personal`) | Full | Full | Full | CRUD của chính mình (`403` view người khác) | `HTTP 403` |
| `saved_views` (`Shared`) | CRUD | CRUD | CRUD | Chỉ đọc (`403` khi create/write/delete) | `HTTP 403` |
| `data_transfer.validate/execute_import` | Full | Full | Theo `DocPerm create` | Theo `DocPerm create`, chỉ tự gán mình/để trống; kiểm `read` trên `Company` | `HTTP 403` |
| `data_transfer.export_filtered_list` | Full | Full | Theo `DocPerm export` + `get_list` | Theo `DocPerm export` + `get_list` (chỉ dữ liệu trong quyền) | `HTTP 403` |

---

## 4. Thiết kế Frontend UI (`UI_DESIGN_STANDARD.md` v1.0) & `vi.csv`

- **Tuân thủ `UI_DESIGN_STANDARD.md`:**
  - Modal và Dropdown (`SavedViewSelector`, `SavedViewModal`, `DataImportModal`, `ListExportMenu`) sử dụng nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`, `z-50`), không dùng `window.alert`/`window.confirm` (`DLG-01`), hỗ trợ keyboard & scroll footer (`DLG-02`).
  - Trạng thái loading/empty/error/403 phân biệt rõ (`ERR-01`), ngày hiển thị `dd/mm/yyyy` (`FORM-04`), responsive kiểm tra ở `1440×900`, `1366×768`, `1024×768`, `390×844` tại Chrome zoom `100%`.
  - Bọc `100%` chuỗi mới bằng `__()` và bổ sung bản dịch vào `doublet_crm/translations/vi.csv` (0 missing keys).
- **Files Frontend dự kiến:**
  - Utils: `frontend/src/utils/taskTriage.js`, `frontend/src/utils/savedViews.js`, `frontend/src/utils/dataTransfer.js`.
  - Components: `TaskTriageQueue.vue`, `SavedViewSelector.vue`, `SavedViewModal.vue`, `DataImportModal.vue`, `ListExportMenu.vue`.
  - Tích hợp: `Tasks.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`.

---

## 5. Các quyết định đã chốt

1. **`EXT-12`:** Hàng đợi chính là Task Auto-Triage (không đổi schema `DoubleT Task`) + tab phụ read-only *Deals needing follow-up* (kèm nút tạo nhanh Task theo `BF-06`).
2. **`EXT-25`:** `Personal` cho mọi CRM user; `Shared` chỉ cho `Administrator` / `System Manager` / `Sales Manager` (dữ liệu lọc theo quyền record-level của người mở) trên 5 trang (`LeadsView`, `DealsView`, `ContactsView`, `CompaniesView`, `Tasks`).
3. **`EXT-26` Import:** `.csv`/`.xlsx`, tối đa `5MB` và `500` dòng/lượt, 2 bước Validate (dry-run) → Confirm (savepoint từng dòng), mặc định `Skip` bản ghi trùng (chuẩn hóa Email & SĐT `+84`↔`0`, không lộ dữ liệu ngoài quyền), giữ chặt kiểm tra quyền `read` trên `DoubleT Company` khi import Contact.
4. **`EXT-26` Export:** `.csv` UTF-8 BOM / `.xlsx` (dùng `_safe_cell` chống formula injection), tối đa `5,000` bản ghi/lượt theo đúng bộ lọc/Tag/Saved View hiện tại và `DocPerm export`.

---

## 6. Kế hoạch Focused Tests & Regression

- **Backend (`bench --site <approved-qa-site> run-tests`):**
  - Focused mới: `test_task_triage.py`, `test_saved_views.py`, `test_data_transfer.py` (cover đủ 4 vai trò + Guest `403`, `>5MB` / `>500` dòng, trùng Email/SĐT `+84`↔`0`, quyền `read` trên `DoubleT Company`, formula injection `_safe_cell`, `Shared` vs `Personal` view).
  - Regression: `test_doublet_task`, `test_callback_task_permissions`, `test_b15_bulk_export`, `test_doublet_lead`, `test_custom_fields_tags`, `test_lead_routing`, `test_ui_boot`.
- **Frontend (`node --test`):**
  - Focused mới: `frontend/tests/taskTriage.test.mjs`, `frontend/tests/savedViews.test.mjs`, `frontend/tests/dataTransfer.test.mjs`.
  - Regression: `b15BulkExport.test.mjs`, `taskFilters.test.mjs`, `translation.test.mjs`.
- **Manual Browser QA:** Chrome `100%` Desktop (`1440×900`, `1366×768`) & Mobile (`390×844`) — giữ `NOT RUN` cho đến khi người dùng nghiệm thu thực tế.
