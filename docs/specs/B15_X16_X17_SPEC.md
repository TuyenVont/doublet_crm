# B15 · Bulk Actions (`X-16`) & 360° Profile PDF/Excel Export (`X-17`)

- **Batch:** `B15` (`X-16`, `X-17`)
- **Baseline:** `origin/main` (`5c50fe6`, sau PR #80 B14)
- **Branch:** `feat/b15-bulk-actions-export-pdf-excel`
- **Mục tiêu:** Gỡ `BLOCKED_SPEC` cho `X-16` và `X-17`, triển khai thao tác hàng loạt trên Lead/Deal/Task với xử lý lỗi từng phần & RBAC chặt chẽ, và xuất hồ sơ & giao dịch tổng hợp 360° cho Contact/Company ra Excel (`.xlsx`) & PDF (`.pdf` UTF-8).

---

## 1. `X-16` · Thao tác hàng loạt (Bulk Actions)

### 1.1 Backend (`doublet_crm/api/bulk_actions.py`)
- **Whitelist DocType:** `DoubleT Lead`, `DoubleT Deal`, `DoubleT Task` (`ALLOWED_DOCTYPES`). DocType ngoài danh sách trả `ValidationError`.
- **Giới hạn lô:** Tối đa `100` bản ghi/lượt (`MAX_BULK_RECORDS = 100`). Danh sách rỗng hoặc vượt `100` phần tử trả `ValidationError` rõ ràng. Tự khử trùng `names` theo thứ tự xuất hiện.
- **Endpoints whitelisted:**
  - `get_bulk_action_options(doctype)` (`GET`/`POST`): yêu cầu CRM user (`Guest` chặn `HTTP 403`), trả `{doctype, can_delete, can_assign, owners, statuses}` tái sử dụng danh sách user hợp lệ từ `doublet_crm.api` (`_assignable_user_names`, `_user_profiles`).
  - `execute_bulk_action(doctype, action, names, value=None, lost_reason=None)` (`POST`):
    - Yêu cầu CRM user (`Guest` chặn `HTTP 403`).
    - Hỗ trợ 3 hành động:
      1. `assign_owner`: cập nhật `lead_owner` (`DoubleT Lead`), `deal_owner` (`DoubleT Deal`), `assigned_to` (`DoubleT Task`). Kiểm tra user đích tồn tại, `enabled == 1`, `user_type == "System User"`, không phải `Guest`, có role CRM hợp lệ (`Administrator`, `System Manager`, `Sales Manager`, `Sales User`) và không phải tài khoản integration (ví dụ `WooCommerce Integration` / `woo-integration@example.com`).
      2. `update_status`:
         - `DoubleT Lead`: cập nhật `status` trong tập hợp hợp lệ (`NEW`, `CONTACTED`, `NURTURE`, `QUALIFIED`, `UNQUALIFIED`, `JUNK`; từ chối `CONVERTED` vì phải qua `convert_lead`).
         - `DoubleT Deal`: cập nhật `stage` tới `DoubleT Deal Stage` tồn tại và `enabled == 1`. Nếu stage đích có `stage_type == "LOST"` thì bắt buộc có `lost_reason` không rỗng.
         - `DoubleT Task`: cập nhật `status` trong tập hợp hợp lệ (`Backlog`, `Todo`, `In Progress`, `Done`, `Canceled`).
      3. `bulk_delete`: **chỉ cho phép `Administrator`, `System Manager` và `Sales Manager`**; chặn `Sales User` và `Guest` bằng **`HTTP 403`** (`frappe.PermissionError`) trước khi xử lý bản ghi.
- **Xử lý lỗi từng phần & RBAC theo từng bản ghi:**
  - Không dùng `ignore_permissions=True`. Kiểm tra `doc.check_permission("write")` / `doc.check_permission("delete")` và chạy `doc.save()` / `doc.delete()` trong savepoint riêng cho từng bản ghi (`frappe.db.savepoint` / `rollback(save_point=...)`), khôi phục `frappe.local.message_log` khi lỗi để lỗi 1 dòng không làm hỏng cả lô hoặc rò `_server_messages`.
  - Bản ghi không tồn tại, ngoài quyền của `Sales User`, bị chặn đổi owner (`validate_crm_protected_fields`), hoặc vi phạm business rule (ví dụ Lead `CONVERTED`, callback Task không cho xóa) được ghi vào `errors: [{name, reason}]`.
  - Kết quả chuẩn:
    ```json
    {
      "doctype": "DoubleT Lead",
      "action": "update_status",
      "total": 3,
      "succeeded": 2,
      "failed": 1,
      "succeeded_names": ["LEAD-1", "LEAD-2"],
      "errors": [{"name": "LEAD-3", "reason": "..."}]
    }
    ```

### 1.2 Frontend (`X-16`)
- Tái sử dụng component dùng chung `BulkActionBar.vue` + helper `frontend/src/utils/bulkActions.js`:
  - Gắn vào `LeadsView.vue` (List view), `DealsView.vue` (List view, tự xóa selection khi chuyển sang Kanban hoặc đổi filter), và `Tasks.vue` (checkbox từng dòng + chọn tất cả trên cả Desktop table và Mobile cards, `@click.stop` tránh kích hoạt mở chi tiết).
  - Bulk Action Bar nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`, `z-50`), hiển thị số bản ghi đã chọn, nút **Assign Owner**, **Update Status** / **Update Stage**, nút **Delete** **chỉ hiện với Admin/Manager** kèm Dialog xác nhận (không dùng `window.confirm`), và nút **Clear** bỏ chọn.
  - Modal thao tác có độ tương phản cao, hiển thị tóm tắt kết quả (số thành công / số thất bại + danh sách lỗi chi tiết nếu có) và tự reload danh sách.

---

## 2. `X-17` · Xuất hồ sơ & giao dịch tổng hợp 360° PDF / Excel (`.xlsx`)

### 2.1 Backend (`doublet_crm/api/profile_export.py`)
- **Whitelist DocType:** `DoubleT Contact`, `DoubleT Company`.
- **RBAC chặt & tái sử dụng `history.py`:**
  - Tái sử dụng `_check_target_access(doctype, docname)`, `_collect_customer_scopes(doc)` và `get_customer_timeline(doctype, docname, channel="All", limit=250)` từ `doublet_crm.api.history`.
  - `Guest` hoặc user không có quyền CRM / không có quyền `read` trên bản ghi nguồn bị chặn **`HTTP 403`**.
  - Áp dụng `doc.apply_fieldlevel_read_permissions()` trên bản ghi chính; mọi Deals, Quotations, Orders, Activities con đều được lọc qua `frappe.get_list` theo đúng phạm vi quyền của user hiện tại (không lộ bản ghi của nhân viên khác; nhóm bị hạn chế quyền hiển thị trạng thái Restricted thay vì giả lập `0`).
- **Định dạng Excel (`.xlsx`) — `export_profile_xlsx(doctype, docname, download=1)`:**
  - Tạo workbook bằng `openpyxl` gồm **5 sheet rõ ràng**:
    1. `Overview`: thông tin hồ sơ chính, ngày tạo `dd/mm/yyyy`, ngày giờ xuất `dd/mm/yyyy HH:mm`, người xuất, bảng tổng hợp KPI (số lượng & tổng giá trị Deals / Quotations / Orders, số lượng Activities).
    2. `Deals`: danh sách Deal trong phạm vi quyền (`ID`, `Deal Title`, `Stage`, `Deal Type`, `Amount`, `Currency`, `Base Amount`, `Expected Close Date`, `Won On`, `Created On`).
    3. `Quotations`: danh sách Quotation trong phạm vi quyền (`ID`, `Status`, `Approval Status`, `Quotation Date`, `Valid Until`, `Grand Total`, `Currency`, `Base Grand Total`, `Deal`, `Created On`).
    4. `Orders`: danh sách Order trong phạm vi quyền (`ID`, `Status`, `Source`, `Source Status`, `Order Date`, `Total`, `Currency`, `Base Total`, `Deal`, `Quotation`, `Created On`).
    5. `Activities`: các tương tác & hoạt động (`Channel`, `Title`, `Summary`, `Status`, `Actor`, `Related Record`, `Date` `dd/mm/yyyy HH:mm`).
  - Tiêu đề bảng in đậm + tô nền nhẹ, tự canh độ rộng cột (`_auto_fit_worksheet_columns`), định dạng ngày `dd/mm/yyyy`, toàn bộ giá trị chuỗi đi qua `_safe_cell` / `_xlsx_cell_value` từ `doublet_crm.report_tools` chống Excel formula injection (`=`, `+`, `-`, `@`).
- **Định dạng PDF (`.pdf`) — `export_profile_pdf(doctype, docname, download=1)`:**
  - Render HTML UTF-8 (`<meta charset="utf-8">`, font `"DejaVu Sans", Arial, sans-serif`) qua `frappe.utils.pdf.get_pdf(html, {"page-size": "A4", "orientation": "Portrait"})`, hỗ trợ trọn vẹn tiếng Việt có dấu.
  - Có tiêu đề hồ sơ, ngày tạo `dd/mm/yyyy`, ngày giờ xuất `dd/mm/yyyy HH:mm`, tên người xuất, KPI tổng quan và các bảng Deals / Quotations / Orders / Activities đã lọc theo quyền.

### 2.2 Frontend (`X-17`)
- Tạo component dùng chung `ProfileExportMenu.vue` (`Export Profile` dropdown với 2 lựa chọn **Export Excel (.xlsx)** và **Export PDF (.pdf)**, menu nền trắng đặc `bg-white` + `style="background-color: #ffffff;"` `z-50`, trạng thái loading khi đang tải, thông báo lỗi gọn, tải thẳng file về máy qua `fetch` blob hoặc `downloadBase64File`).
- Gắn vào trang chi tiết `ContactDetailView.vue` (`DoubleT Contact`) và `DoubleTEntityDetail.vue` (khi `kind === 'Company'`, tức `CompanyDetailView.vue`).
- Bổ sung đầy đủ chuỗi dịch tiếng Việt vào `doublet_crm/translations/vi.csv`.
