# B10 · Field Audit Log (`X-03`)

- **Batch / Checklist ID:** `B10` (`X-03`)
- **Baseline:** `origin/main` (`16a9144`, sau PR #83)
- **Mục tiêu:** Gỡ `BLOCKED_SPEC` cho `X-03` (*Field Audit Log — Lịch sử thay đổi trường dữ liệu*), tái sử dụng hoàn toàn Frappe core `Version` (`track_changes = 1`) trên 6 DocType lõi mà không tạo DocType mới hay sửa Frappe core.

---

## 1. Schema (`track_changes = 1`)

Bật `"track_changes": 1` trên toàn bộ 6 DocType lõi:
1. `DoubleT Lead` (đã bật)
2. `DoubleT Deal` (đã bật)
3. `DoubleT Contact` (bổ sung `"track_changes": 1`)
4. `DoubleT Company` (bổ sung `"track_changes": 1`)
5. `DoubleT Quotation` (đã bật)
6. `DoubleT Order` (đã bật)

Mỗi lần lưu thay đổi trên bản ghi của 6 DocType này, Frappe tự ghi bản ghi `Version` (`ref_doctype`, `docname`, `owner`, `creation`, `data`). Không tạo DocType lịch sử riêng, không thay đổi business logic cũ.

---

## 2. Backend API (`doublet_crm/api/audit_log.py`)

### 2.1 Whitelist & RBAC
- `ALLOWED_AUDIT_DOCTYPES`: chỉ cho phép đúng 6 DocType trên (`DoubleT Lead`, `DoubleT Deal`, `DoubleT Contact`, `DoubleT Company`, `DoubleT Quotation`, `DoubleT Order`). Mọi DocType khác bị từ chối với `frappe.ValidationError`.
- **Chặn Guest & non-CRM user (`HTTP 403`):** `Guest` hoặc user không mang một trong các role `System Manager`, `Sales Manager`, `Sales User` bị chặn bằng `frappe.PermissionError`.
- **Kiểm tra quyền đọc bản ghi cụ thể:**
  - Gọi `frappe.has_permission(doctype, "read", doc=doc)` (với `DoubleT Lead/Contact/Company/Deal` sẽ chạy qua `has_crm_permission` trong `doublet_crm/permissions.py`).
  - Với `DoubleT Quotation` và `DoubleT Order` (chưa gắn hook `has_permission` trong `hooks.py`), khi caller chỉ có `Sales User` (không phải `Administrator` / `System Manager` / `Sales Manager`), xác minh thêm scope sở hữu/chia sẻ/CRM liên kết (`doc.owner == user`, `DocShare(read=1)`, hoặc `deal`/`company`/`contact` gắn trên chứng từ đọc được theo `permissions.py`). Hồ sơ ngoài phạm vi trả **`HTTP 403`**.

### 2.2 Parse `Version.data` & Bảo mật trường
- Parse JSON `Version.data`:
  - `changed`: `[fieldname, old_value, new_value]` → ánh xạ `fieldname` sang `field_label` từ `frappe.get_meta(doctype)`.
  - `added` / `removed`: `[table_fieldname, row_dict]` → ghi nhận dòng bảng con được thêm/xóa (nhất là `items` của Quotation/Order, `deal_contacts`, `companies`, `interested_products`) kèm tóm tắt dễ đọc.
  - `row_changed`: `[table_fieldname, row_index, row_name, [[child_fieldname, old, new], ...]]` (hỗ trợ cả thứ tự `[table_fieldname, row_name, row_index, ...]`) → ghi nhận sửa từng trường trong dòng `#(row_index + 1)`.
- Ánh xạ `Version.owner` → `actor_name` (`User.full_name` nếu có) + `actor` (email/user ID).
- **Bảo mật trường nhạy cảm & `permlevel`:**
  - Mọi trường `fieldtype == "Password"` hoặc tên nhạy cảm (`password`, `secret`, `token`, `api_key`, `private_key`, `passphrase`, `credential`) được mask (`"••••••"` nếu có giá trị) để không bao giờ lộ giá trị thật.
  - Trường có `permlevel > 0` mà vai trò caller không có quyền đọc (`permlevel not in meta.get_permlevel_access("read")`) được mask (`"[Restricted]"`), không lộ giá trị cũ/mới.
  - Chuẩn hóa giá trị rỗng (`None`, `""`) rõ ràng.

### 2.3 Endpoints
1. `get_record_audit_log(doctype, docname, fieldname=None, actor=None, from_date=None, to_date=None, limit=50, offset=0)`
   - Hỗ trợ lọc theo `fieldname`, `actor`, khoảng ngày `from_date`/`to_date` (chấp nhận `YYYY-MM-DD` hoặc `dd/mm/yyyy`), phân trang (`limit`, `offset`, `total`, `has_more`, `available_fields`, `available_actors`).
2. `export_record_audit_log_xlsx(doctype, docname, fieldname=None, actor=None, from_date=None, to_date=None, download=1)`
   - Cùng rule RBAC, whitelist, lọc và masking.
   - Xuất `.xlsx` dùng `openpyxl`, bảo vệ mọi ô bằng `doublet_crm.report_tools._safe_cell` chống Excel formula injection (`=`, `+`, `-`, `@`), định dạng ngày giờ `dd/mm/yyyy HH:mm`.

---

## 3. Frontend (`AuditLogPanel.vue` & 6 màn hình chi tiết)

- `frontend/src/utils/auditLog.js`: format `dd/mm/yyyy HH:mm`, format giá trị rỗng (`—`), build URL xuất Excel, label cho hành động thay đổi.
- `frontend/src/components/AuditLogPanel.vue`:
  - Dòng thời gian gọn, rõ: **Ai sửa**, **Thời gian (`dd/mm/yyyy HH:mm`)**, **Trường**, **Giá trị cũ → Giá trị mới**, phân biệt rõ thêm/xóa/sửa dòng bảng con.
  - Bộ lọc theo trường, người sửa, nút **Refresh**, nút **Export Excel (.xlsx)**, trạng thái loading / empty / error / `Load more`.
  - Tuân thủ `UI_DESIGN_STANDARD.md` v1.0 & chuẩn PR #79–#81: control/select nền trắng đặc (`bg-white` + `style="background-color: #ffffff;"`), tương phản cao, không tràn ngang ở Mobile `360×800`.
- Tích hợp tab **Audit Log** (tải lười khi mở tab) trên cả 6 trang chi tiết:
  1. `FrappeLead.vue` (`DoubleT Lead`)
  2. `DealDetailView.vue` (`DoubleT Deal`)
  3. `ContactDetailView.vue` (`DoubleT Contact`)
  4. `DoubleTEntityDetail.vue` (`DoubleT Company` qua `CompanyDetailView.vue`)
  5. `QuotationForm.vue` (`DoubleT Quotation`)
  6. `OrderForm.vue` (`DoubleT Order`)
- Bổ sung đầy đủ chuỗi dịch tiếng Việt vào `doublet_crm/translations/vi.csv`.
