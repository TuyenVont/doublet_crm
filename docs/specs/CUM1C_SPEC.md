# Cụm 1C · Sales Target, Contact–Company N–N & Custom Fields/Tags UI

- **Batch / Luồng:** `Cụm 1C · Sales Target, Contact–Company N–N & Custom Fields/Tags UI` (`X-02`, `EXT-01`, `EXT-28`)
- **Owner:** Tuyền | **Branch:** `feat/cum1c-target-nn-custom-fields`
- **Baseline:** `origin/main` (`d247b84`)
- **Trạng thái đặc tả:** `PLAN_ONLY` (Đề xuất mở khóa `BLOCKED_SPEC` cho `X-02` tách khỏi `X-03`, `EXT-01`, `EXT-28` — dừng chờ duyệt trước khi triển khai)
- **Tài liệu tham chiếu:**
  - [B10 Batch Scope — Sales Target & Audit Log](../batches/B10_SALES_TARGET_AUDIT_LOG.md)
  - [B07 Batch Scope — Custom Fields & Tags](../batches/B07_CUSTOM_FIELDS_TAGS.md)
  - [Contact, Company & Customer 360](../features/crm/CUSTOMER.md) (`EXT-01`)
  - [Saved Views, Import/Export & Custom Fields](../features/platform/VIEWS_IMPORT_CUSTOM_FIELDS.md) (`EXT-28`)
  - [Sales Performance](../features/analytics/SALES_PERFORMANCE.md) (`REP-02`, `EXT-13`)
  - [Permission Model](../architecture/PERMISSION_MODEL.md)
  - [Business Flow Contract](../architecture/BUSINESS_FLOW_CONTRACT.md) (`BF-02`, `BF-03`, `BF-04`, `BF-05`)
  - [Data Model](../architecture/DATA_MODEL.md)
  - [UI Design Standard v1.0](../architecture/UI_DESIGN_STANDARD.md)

---

## 1. Mục tiêu, Phạm vi & Đối chiếu AS-IS / TO-BE / GAP

### 1.1 Phạm vi Cụm 1C (In Scope)
1. **`X-02` — Sales Target (Chỉ tiêu doanh số theo kỳ & nhân viên, tách khỏi `X-03`):**
   - Quản lý chỉ tiêu doanh số (`Monthly` / `Quarterly` / `Yearly`) theo nhân viên kinh doanh và loại KPI chuẩn hóa (`Won Deal Value` hoặc `Booked Sales`).
   - Tính toán tiến độ đạt chỉ tiêu (`actual`, `attainment_pct`, `remaining_amount`, trạng thái tiến độ) và drill-down trực tiếp trên **cùng permission-scoped dataset** của `doublet_crm/reports.py` (không tạo nguồn KPI song song, không ép `unknown` thành `0`).
2. **`EXT-01` — Quan hệ Contact–Company N–N (Một Contact đại diện nhiều Company):**
   - Cho phép 1 `DoubleT Contact` liên kết nhiều `DoubleT Company` kèm chức danh (`role_title`), trạng thái hoạt động (`is_active`) và đúng 1 công ty chính (`is_primary`).
   - Giữ nguyên trường `DoubleT Contact.company` làm **Primary Company Mirror** (tương thích ngược 100%) và cập nhật đồng bộ 6 điểm validation/reparent backend (`Deal`, `Deal Contacts`, `Quotation`/`Order`, `Pricing`, `Sales Completion`, `Lead Conversion`, `Duplicate Merge`) cùng các màn hình UI chọn đúng Company đại diện trên từng Deal/Báo giá.
3. **`EXT-28` — Custom Fields & Tags UI (Lead / Contact / Deal / Company):**
   - Tái sử dụng hạ tầng chuẩn Frappe Core (`Custom Field` và `Tag` / `Tag Link` / `_user_tags`), **không sửa Frappe core** và **không tạo bảng dữ liệu song song**.
   - Cung cấp màn hình Admin cấu hình Custom Field (`System Manager`/`Administrator`), tự động hiển thị/nhập/lưu Custom Field đúng `permlevel` và gắn/gỡ/lọc Tags trên `DoubleT Lead`, `DoubleT Contact`, `DoubleT Deal`, `DoubleT Company`.

### 1.2 Ngoài phạm vi (Out of Scope)
- **`X-03` (Audit Log toàn hệ thống):** tách riêng khỏi `X-02` và không nằm trong Cụm 1C; tiếp tục giữ `BLOCKED_SPEC` chờ chốt riêng theo hướng ưu tiên Frappe `Version` & chính sách che field hạn chế.
- **Team / Region Target (`team_filter`):** `DoubleT Deal` chưa có trường `team`; chỉ tiêu chỉ áp dụng ở mức `salesperson` (User) và tổng hợp từ danh sách nhân viên trong phạm vi quyền.
- **Saved Views (`EXT-25`) & Import/Export nâng cao (`EXT-26`):** không nằm trong Cụm 1C.
- **Không tự động sửa/reprice Quotation/Order lịch sử:** nếu Contact sau này ngừng đại diện một Company, các `DoubleT Quotation`/`DoubleT Order` đã rời trạng thái `Draft` vẫn giữ nguyên snapshot khách hàng và giá lịch sử.
- **Không chạm file thuộc phạm vi báo cáo của Thư** (trừ 1 liên kết điều hướng nhẹ ở `SalesPerformanceReport.vue` nếu được duyệt).

### 1.3 Bằng chứng khảo sát Graphify & Source AS-IS
- **Graphify Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** đã truy vấn có scope cho `DoubleT Contact`, `DoubleT Company`, `DoubleT Deal`, `DoubleT Order`, `DoubleT Quotation`, `reports.py`, `sales_performance`, `tag` → định vị `doublet_contact.py`, `doublet_company.py`, `doublet_deal.py`, `doublet_quotation.py`, `doublet_order.py`, `pricing.py`, `reports.py`.
- **Graphify Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** đã truy vấn có scope cho `ContactDetailView`, `CompanyDetailView`, `DealDetailView`, `FrappeLead`, `SalesPerformanceReport`, `tag` → định vị các trang Detail/List và `SalesPerformanceReport.vue`.
- **Đối chiếu source trực tiếp có giới hạn:** kiểm tra thêm các file mới hơn snapshot (`doublet_crm/api/deal_contacts.py`, `doublet_crm/api/duplicate_merge.py`, `doublet_crm/sales_completion.py`, `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.py`, `doublet_crm/permissions.py`, `frontend/src/pages/DealCreateView.vue`, `frontend/src/pages/DoubleTEntityDetail.vue`).

### 1.4 Đối chiếu AS-IS / TO-BE / GAP

| Hạng mục | AS-IS (Baseline `d247b84`) | TO-BE (Cụm 1C) | GAP cần triển khai |
|---|---|---|---|
| `X-02` Sales Target | `doublet_crm/reports.py` (`get_sales_performance`) đã tính `booked_sales` & `won_deal_value` theo `deal_owner` và kỳ, có RBAC & `None` khi thiếu quyền Deal. Chưa có DocType chỉ tiêu, chưa có API/UI đặt target và tính `%` đạt chỉ tiêu. | Có DocType `DoubleT Sales Target` (kỳ Tháng/Quý/Năm, nhân viên, loại KPI `Won Deal Value`/`Booked Sales`, khóa unique `target_key`), API CRUD & tính tiến độ/drill-down trên cùng nguồn `reports.py`, UI `/sales-targets`. | 1 DocType mới + hooks RBAC + `api/sales_targets.py` + `SalesTargetsView.vue` / `SalesTargetModal.vue` + `utils/salesTargets.js`. |
| `EXT-01` Contact–Company N–N | `DoubleT Contact` chỉ có 1 trường `company`. 6 điểm backend (`doublet_deal.py`, `doublet_quotation.py`/`doublet_order.py`, `pricing.py`, `sales_completion.py`, `doublet_lead.py`, `duplicate_merge.py`) kiểm tra cứng `contact.company == company`. Frontend `DealCreateView.vue` và `DoubleTEntityDetail.vue` chỉ lọc theo `company`. | Child Table `DoubleT Contact Company` (`company`, `role_title`, `is_primary`, `is_active`, `notes`) + đồng bộ 2 chiều với `DoubleT Contact.company` (Primary Mirror) + backfill patch idempotent. Helper N–N dùng chung cho 6 điểm backend. UI quản lý nhiều Company trên Contact, hiển thị Contact N–N trên Company và chọn đúng Company khi tạo Deal/Quotation. | 1 Child Table DocType + trường `companies` trên `DoubleT Contact` + patch backfill + `api/contact_companies.py` + cập nhật 6 điểm backend + UI Contact/Company/Deal/Quotation. |
| `EXT-28` Custom Fields & Tags UI | `DoubleT Lead`, `DoubleT Contact`, `DoubleT Deal`, `DoubleT Company` dùng tập trường cố định trên Vue; chỉ có `email_inbox_schema.py` tạo Custom Field nội bộ cho `Communication`. Chưa có UI cấu hình Custom Field, chưa render động Custom Field theo `permlevel`, chưa có UI gắn/lọc Tags (`_user_tags` / `Tag Link`). | Tái sử dụng Frappe `Custom Field` (prefix `custom_`, allowlist kiểu dữ liệu an toàn, hỗ trợ `permlevel`) và Frappe `Tag`/`Tag Link`/`_user_tags`. Màn hình Admin `/settings/custom-fields`, component dùng chung `CustomFieldsSection.vue` & `RecordTagsSection.vue` trên 4 trang Detail, lọc theo Tag trên 4 trang List. | `api/custom_fields.py` + `api/tags.py` (không tạo DocType song song) + `CustomFieldsSettingsView.vue` + `CustomFieldsSection.vue` + `RecordTagsSection.vue` + filter trên 4 List View. |

---

## 2. Thiết kế Schema, DocType & Migration

### 2.1 `X-02` — DocType mới: `DoubleT Sales Target`
- **Module:** `DoubleT CRM` | **Autoname:** `hash` | **Engine:** `InnoDB` | **Title Field:** `salesperson`

| Fieldname | Fieldtype | Options / Constraints | Mô tả |
|---|---|---|---|
| `salesperson` | `Link` | `User`, `reqd=1`, `in_list_view=1`, `search_index=1` | Nhân viên kinh doanh được giao chỉ tiêu |
| `period_type` | `Select` | `Monthly\nQuarterly\nYearly` (default `Monthly`, `reqd=1`, `in_list_view=1`) | Loại kỳ chỉ tiêu |
| `year` | `Int` | `reqd=1`, `in_list_view=1`, `search_index=1` | Năm dương lịch (`2020..2100`) |
| `period_no` | `Int` | `reqd=1`, `in_list_view=1` | Số kỳ: `1..12` (Monthly), `1..4` (Quarterly), `1` (Yearly) |
| `period_start` | `Date` | `read_only=1`, `search_index=1` | Ngày đầu kỳ (tự tính trong `validate()`) |
| `period_end` | `Date` | `read_only=1`, `search_index=1` | Ngày cuối kỳ (tự tính trong `validate()`) |
| `target_metric` | `Select` | `Won Deal Value\nBooked Sales` (default `Won Deal Value`, `reqd=1`, `in_list_view=1`) | Nguồn KPI đối chiếu (khớp `reports.py`, không trộn 2 chỉ số) |
| `target_amount` | `Currency` | `reqd=1`, `in_list_view=1` | Giá trị chỉ tiêu (`> 0`, tính theo `base_currency`) |
| `currency` | `Data` | `read_only=1` | Tiền tệ cơ sở (`get_base_currency()`) |
| `target_deal_count` | `Int` | default `0` (`>= 0`, tùy chọn) | Mục tiêu số lượng Deal Won / Order (nếu có) |
| `target_key` | `Data` | `unique=1`, `read_only=1`, `no_copy=1`, `search_index=1` | `{salesperson}|{period_type}|{year}|{period_no}|{target_metric}` |
| `is_active` | `Check` | default `1`, `in_list_view=1` | Trạng thái hiệu lực của chỉ tiêu |
| `notes` | `Small Text` | tùy chọn | Ghi chú phân bổ chỉ tiêu |

- **DocPerm `DoubleT Sales Target`:**
  - `System Manager`: `read=1, write=1, create=1, delete=1, report=1, export=1`.
  - `Sales Manager`: `read=1, write=1, create=1, delete=1, report=1, export=1`.
  - `Sales User`: `read=1` (bị giới hạn record-level chỉ thấy `salesperson == frappe.session.user` thông qua `permission_query_conditions` & `has_permission` trong `hooks.py`).

### 2.2 `EXT-01` — Child Table mới: `DoubleT Contact Company` & Mở rộng `DoubleT Contact`
- **Child Table DocType:** `DoubleT Contact Company` (`istable=1`, `module: DoubleT CRM`, `engine: InnoDB`)

| Fieldname | Fieldtype | Options / Constraints | Mô tả |
|---|---|---|---|
| `company` | `Link` | `DoubleT Company`, `reqd=1`, `in_list_view=1`, `search_index=1` | Công ty mà Contact đại diện |
| `role_title` | `Data` | `in_list_view=1` | Chức danh / vai trò tại công ty này |
| `is_primary` | `Check` | default `0`, `in_list_view=1` | Đánh dấu công ty chính (tối đa 1 dòng/Contact) |
| `is_active` | `Check` | default `1`, `in_list_view=1` | Đang đại diện (`1`) hay đã ngưng đại diện (`0`) |
| `notes` | `Small Text` | tùy chọn | Ghi chú quan hệ đại diện |

- **Mở rộng additive trên `DoubleT Contact` (`doublet_contact.json`):**
  - Giữ nguyên trường `company` (`Link → DoubleT Company`, `in_list_view=1`) làm **Primary Company Mirror**.
  - Thêm 1 trường `companies` (`Table`, `options: DoubleT Contact Company`, `label: Companies`) ngay sau `company`.
- **Quy tắc đồng bộ 2 chiều trong `DoubleTContact.validate()`:**
  1. Nếu `self.companies` có dữ liệu:
     - Chặn trùng `company` trong cùng Contact.
     - Chặn nhiều hơn 1 dòng có `is_primary = 1`.
     - Chặn dòng vừa `is_primary = 1` vừa `is_active = 0` (nếu ngưng đại diện công ty chính, phải chuyển `is_primary` sang công ty `is_active = 1` khác hoặc bỏ `is_primary`).
     - Kiểm tra quyền `read` trên từng `DoubleT Company` (trừ khi có cờ nội bộ `allow_conversion_customer_context` / `allow_merge_reparent`).
     - Nếu chưa có dòng `is_primary = 1` mà có dòng `is_active = 1`: ưu tiên dòng khớp `self.company` làm `is_primary = 1`, nếu không có thì lấy dòng `is_active = 1` đầu tiên.
     - Đồng bộ `self.company = primary_active_row.company` (hoặc `None` nếu không có dòng active nào).
  2. Nếu caller cũ chỉ gán/đổi `self.company` (VD: tạo Contact mới với `company = C1` và `companies = []`, hoặc ghi đè `contact.company = C2` từ script cũ mà không sửa `companies`):
     - Nếu `self.company` khác rỗng và chưa có trong `self.companies`: thêm dòng `(company=self.company, is_primary=1, is_active=1)` và bỏ `is_primary` ở các dòng cũ.
     - Nếu `self.company` đã có trong `self.companies`: đặt dòng đó `is_primary=1, is_active=1` và bỏ `is_primary` ở các dòng khác.
     - Nếu `self.company` bị xóa rỗng và trước đó có đúng 1 dòng khớp `previous.company`: đồng bộ gỡ/bỏ `is_primary` nhất quán.

### 2.3 `EXT-28` — Tái sử dụng Frappe Core (Không tạo DocType song song)
- **Custom Fields:** sử dụng trực tiếp DocType chuẩn `Custom Field` của Frappe (`frappe.custom.doctype.custom_field.custom_field`). Mọi trường tạo qua UI đều bắt buộc prefix `custom_` (`fieldname = custom_<slug>`), lưu cột vật lý chuẩn MariaDB trên `tabDoubleT Lead`, `tabDoubleT Contact`, `tabDoubleT Deal`, `tabDoubleT Company` → bền vững qua `bench migrate` và nâng cấp Frappe.
- **Tags:** sử dụng trực tiếp hạ tầng chuẩn Frappe `Tag`, `Tag Link` và cột `_user_tags` có sẵn trên mọi DocType CRM (`frappe.desk.doctype.tag.tag.add_tag`, `remove_tag`).

### 2.4 Kế hoạch Migration & Backfill Patch
- Thêm 1 patch idempotent vào `doublet_crm/patches.txt`:
  - `doublet_crm.patches.backfill_contact_companies`: duyệt các `DoubleT Contact` có `company` khác rỗng và chưa có dòng tương ứng trong `tabDoubleT Contact Company` → chèn dòng `(parent=contact.name, parenttype='DoubleT Contact', parentfield='companies', company=contact.company, is_primary=1, is_active=1, role_title=contact.job_title)`.
- Không xóa hoặc đổi kiểu cột cũ nào → 100% additive, zero breaking schema change, rollback an toàn.

---

## 3. Backend API, Validation & Ma trận RBAC (4 vai trò + Guest 403)

### 3.1 `X-02` — API `doublet_crm/api/sales_targets.py`

| Endpoint | Method | Chức năng & Validation |
|---|---|---|
| `get_sales_targets(period_type, year, period_no, salesperson, target_metric, include_inactive)` | `GET/POST` | Trả danh sách `DoubleT Sales Target` trong phạm vi quyền (kèm `salesperson_full_name`). `Sales User` bị ép `salesperson = frappe.session.user`. |
| `save_sales_target(payload)` | `POST` | Tạo/cập nhật chỉ tiêu. Validate `salesperson` là `System User` active có role Sales/Manager; `target_amount > 0`; `year` & `period_no` hợp lệ; chống trùng `target_key` (`UniqueValidationError`). |
| `delete_sales_target(name)` | `POST` | Xóa (hoặc deactivate) chỉ tiêu. Chỉ `Administrator`, `System Manager`, `Sales Manager`. |
| `get_sales_target_progress(period_type, year, period_no, salesperson, target_metric, include_drilldown)` | `GET/POST` | Đối chiếu từng chỉ tiêu với số thực tế (`actual`) tính từ cùng hàm permission-scoped của `doublet_crm/reports.py` (`_orders_for_period` cho `Booked Sales`, `_outcome_deals(..., "won_on")` cho `Won Deal Value`). Nếu caller thiếu quyền đọc `DoubleT Deal` hoặc `DoubleT Order` → trả `actual=None`, `attainment_pct=None`, `restricted=True` (không ép `0`). Khi `include_drilldown=1`, trả danh sách Deal/Order cấu thành `actual` trên cùng dataset. |

### 3.2 `EXT-01` — API `doublet_crm/api/contact_companies.py` & Cập nhật 6 điểm Backend

| Endpoint | Method | Chức năng & Validation |
|---|---|---|
| `get_contact_companies(contact)` | `GET/POST` | Kiểm `DoubleT Contact` `read`. Trả danh sách `companies` của Contact; nếu caller không có quyền `read` một Company cụ thể → che tên/metadata và đánh dấu `restricted=True` (không lộ dữ liệu Company ngoài quyền). |
| `save_contact_companies(contact, companies)` | `POST` | Kiểm `DoubleT Contact` `write` + `read` từng `DoubleT Company` trong payload. Lưu qua `contact_doc.save()` để chạy toàn bộ validation & đồng bộ `contact_doc.company`. |
| `get_company_contacts(company, search, include_inactive, start, page_length)` | `GET/POST` | Kiểm `DoubleT Company` `read`. Truy vấn hợp nhất các `DoubleT Contact` có `company == company` HOẶC có dòng trong `DoubleT Contact Company` (lọc `is_active=1` mặc định), **lọc chặt theo `frappe.get_list("DoubleT Contact", ...)` permission-scoped** và phân trang server (`start`, `page_length`, `has_more`, `next_start` theo `LOOK-08`). |

- **Helper dùng chung `contact_belongs_to_company(contact_doc, company_name, allow_inactive=False)`:**
  - Cập nhật đồng bộ 6 điểm hiện hữu:
    1. `DoubleTDeal._validate_customer_context()` (`doublet_deal.py:187`) & `_validate_deal_contacts()` (`doublet_deal.py:212`): kiểm tra `contact_belongs_to_company(contact, self.company)`.
    2. `DoubleTQuotation.validate_customer()` (`doublet_quotation.py:269`) — tự động áp dụng cho `DoubleTOrder.validate()` (`doublet_order.py:48`):
       - Với chứng từ mới / `Draft`: yêu cầu `contact_belongs_to_company(contact, self.company, allow_inactive=False)`.
       - Với chứng từ đã qua `Draft` (`Sent`/`Accepted`/`Confirmed`/`Completed`/`Cancelled`): nếu `contact` & `company` không thay đổi so với `previous`, **không chặn save** kể cả khi Contact sau đó đã chuyển `is_active=0` hoặc gỡ khỏi Company (bảo toàn snapshot lịch sử).
    3. `pricing.resolve_price_list()` (`pricing.py:59`): kiểm tra `contact_belongs_to_company(contact_doc, company_doc.name)`.
    4. `sales_completion._quotation_context()` (`sales_completion.py:72`): kiểm tra `contact_belongs_to_company(contact, deal.company)`.
    5. `DoubleTLead._validate_contact_company()` (`doublet_lead.py:76`): khi convert Lead `COMPANY` dùng Contact đã tồn tại thuộc Company khác, nếu caller có quyền `write` Contact → tự động **thêm Company mới vào `contact.companies`** (giữ nguyên `is_primary` cũ nếu Contact đã có Primary Company) thay vì chặn lỗi; khi convert `PERSONAL` vẫn giữ nguyên hành vi kiểm tra nhất quán hiện hành.
    6. `duplicate_merge.py` (`lines 692, 731, 1102`):
       - Merge 2 Contact: hợp nhất `companies` từ `duplicate` vào `primary` (dedupe theo `company`, giữ `primary.company` là chính).
       - Merge 2 Company: reparent cả `DoubleT Contact.company` lẫn `DoubleT Contact Company.company` từ `old_id` sang `new_id` (dedupe dòng trùng nếu Contact đã gắn cả 2 Company).

### 3.3 `EXT-28` — API `doublet_crm/api/custom_fields.py` & `doublet_crm/api/tags.py`

**Allowlist DocType:** `ALLOWED_DOCTYPES = ("DoubleT Lead", "DoubleT Contact", "DoubleT Deal", "DoubleT Company")`.
**Allowlist Fieldtype:** `ALLOWED_FIELDTYPES = ("Data", "Small Text", "Int", "Float", "Currency", "Date", "Datetime", "Check", "Select")`.

| Endpoint | Method | Chức năng & Validation |
|---|---|---|
| `get_custom_fields_schema(doctype)` | `GET/POST` | Kiểm `doctype in ALLOWED_DOCTYPES` + `frappe.has_permission(doctype, "read", throw=True)`. Chỉ trả các `Custom Field` có `fieldname` bắt đầu bằng `custom_` và `permlevel` nằm trong `meta.get_permlevel_access("read")` (kèm cờ `can_write_field` theo `permlevel` `write` và `can_manage_schema` cho Admin). |
| `save_custom_field(payload)` | `POST` | Chỉ `Administrator` / `System Manager` (`403` cho role khác). Validate `doctype`, `fieldtype` trong allowlist, `fieldname` tự động chuẩn hóa `custom_<slug>` (`^[a-z][a-z0-9_]{1,60}$`), chặn trùng tên field core, kiểm `options` bắt buộc khi `fieldtype == "Select"`, `permlevel in (0, 1, 2)`. Ghi qua `frappe.get_doc("Custom Field", ...)` chuẩn Frappe (không DDL tay). |
| `delete_custom_field(name)` | `POST` | Chỉ `Administrator` / `System Manager`. Chỉ cho xóa `Custom Field` có `dt in ALLOWED_DOCTYPES` và `fieldname.startswith("custom_")` (không bao giờ xóa field core hoặc field tích hợp như `doublet_email_*`). |
| `get_record_custom_fields(doctype, docname)` | `GET/POST` | Kiểm `doc.check_permission("read")`. Chỉ trả các trường `custom_*` mà caller có `permlevel` `read`. |
| `save_record_custom_fields(doctype, docname, values)` | `POST` | Kiểm `doc.check_permission("write")`. Chỉ chấp nhận key là `custom_*` hợp lệ trong `meta` và có `permlevel` `write` (từ chối `403` nếu cố ghi trường ngoài `permlevel` hoặc `read_only=1`). Lưu qua `doc.save()`. |
| `list_available_tags(doctype, search, limit)` | `GET/POST` | Kiểm `doctype in ALLOWED_DOCTYPES` + `read`. Tổng hợp danh sách tag từ các bản ghi mà caller có quyền `read` (join `Tag Link` với tập record trong permission scope → không rò rỉ tag từ bản ghi bị hạn chế). |
| `get_record_tags(doctype, docname)` | `GET/POST` | Kiểm `doc.check_permission("read")`. Trả danh sách tag của bản ghi (từ `Tag Link` / `_user_tags`). |
| `add_record_tag(doctype, docname, tag)` | `POST` | Kiểm `doc.check_permission("write")`. Chuẩn hóa tag (`strip`, độ dài `1..60`, cấm dấu `,` và ký tự điều khiển). Gọi `frappe.desk.doctype.tag.tag.add_tag(tag, doctype, docname)`. |
| `remove_record_tag(doctype, docname, tag)` | `POST` | Kiểm `doc.check_permission("write")`. Gọi `frappe.desk.doctype.tag.tag.remove_tag(tag, doctype, docname)`. |

### 3.4 Ma trận phân quyền RBAC (4 vai trò + Guest 403)

| Chức năng / Endpoint | `Administrator` | `System Manager` | `Sales Manager` | `Sales User` | `Guest` |
|---|---|---|---|---|---|
| `X-02` CRUD `DoubleT Sales Target` | Toàn quyền | Toàn quyền | Toàn quyền | **403** | **403** |
| `X-02` Xem Target & Progress / Drill-down | Toàn đội | Toàn đội | Toàn đội | Chỉ bản thân (`salesperson == self`) & record trong quyền đọc | **403** |
| `EXT-01` Đọc `get_contact_companies` / `get_company_contacts` | Toàn quyền | Toàn quyền | Toàn quyền | Chỉ Contact/Company trong quyền `read`; Company ngoài quyền bị mask `restricted=True` | **403** |
| `EXT-01` Sửa `save_contact_companies` | Toàn quyền | Toàn quyền | Toàn quyền | Cần quyền `write` Contact + `read` từng Company được gắn | **403** |
| `EXT-28` CRUD định nghĩa `Custom Field` (`/settings/custom-fields`) | Toàn quyền | Toàn quyền | **403** | **403** | **403** |
| `EXT-28` Đọc/Ghi giá trị Custom Field trên hồ sơ | Toàn quyền | Theo `permlevel` | Theo `permlevel` | Theo `read`/`write` record + `permlevel` từng trường (ngoài `permlevel` → ẩn / `403`) | **403** |
| `EXT-28` Xem / Lọc / Gắn / Gỡ Tag trên hồ sơ | Toàn quyền | Toàn quyền | Toàn quyền | Xem/lọc tag trên record `read`; gắn/gỡ chỉ trên record có `write` | **403** |

---

## 4. Thiết kế Frontend UI (`UI_DESIGN_STANDARD.md` v1.0) & `vi.csv`

### 4.1 Quy chuẩn UI/UX áp dụng
Áp dụng `UI_DESIGN_STANDARD.md` v1.0: `NAV-01..06`, `BTN-01..03`, `DLG-01..03`, `FORM-01..05`, `LOOK-01..08`, `LIST-01..04`, `DETAIL-01..02`, `ERR-01`, `DATA-01..03`, `RES-01..03`, `A11Y-01..02`.
- Mọi Dialog dùng nền trắng đặc (`bg-white`), nút `Cancel` bên trái, hành động xác nhận bên phải, cuộn được ở Chrome `100%` (`1440×900`, `1366×768`, `1024×768`) và smoke responsive `390×844`.
- Không hiển thị hash ID dưới tên Contact/Company (`LOOK-03`); lookup phân trang server (`LOOK-08`).
- Mọi trạng thái loading / empty / error / `403` phân biệt rõ, không giả lập `0` khi API lỗi hoặc bị hạn chế (`ERR-01`).

### 4.2 Cấu trúc Component & Route mới / cập nhật
1. **`X-02` Sales Target:**
   - Route mới: `/sales-targets` (`SalesTargetsView.vue`), thêm mục **Sales Targets** trên `AppSidebar.vue` (và 1 nút liên kết nhẹ trên `SalesPerformanceReport.vue`).
   - Component & Utils: `frontend/src/utils/salesTargets.js`, `frontend/src/pages/SalesTargetsView.vue`, `frontend/src/components/SalesTarget/SalesTargetModal.vue`.
   - Giao diện: bộ lọc Kỳ (`Monthly`/`Quarterly`/`Yearly`), Năm, Tháng/Quý, Loại KPI (`Won Deal Value` / `Booked Sales`), Nhân viên (chỉ Manager); thẻ KPI tổng (Tổng chỉ tiêu, Thực đạt, % Hoàn thành, Còn thiếu); bảng chi tiết theo nhân viên có thanh tiến độ màu semantic (`Achieved` xanh lá, `On Track` xanh dương, `At Risk` cam/đỏ, `Unavailable` xám) và ngăn kéo/modal Drill-down Deal/Order.
2. **`EXT-01` Contact–Company N–N:**
   - Component & Utils: `frontend/src/utils/contactCompanies.js`, `frontend/src/components/Contact/ContactCompaniesSection.vue`.
   - Tích hợp vào:
     - `DoubleTContactInfoPanel.vue` / `ContactDetailView.vue`: hiển thị khối **Companies** với danh sách nhiều công ty, chức danh (`role_title`), badge `Primary` / `Inactive`, nút **Add Company**, đặt làm công ty chính, ngưng đại diện / gỡ.
     - `DoubleTEntityDetail.vue` (Company Detail): tải danh sách Contact qua `get_company_contacts` (hiển thị cả Contact đại diện phụ kèm chức danh & badge `Primary`).
     - `DealCreateView.vue`, `DealContactsSection.vue`, `QuotationForm.vue`, `OrderForm.vue`:
       - Khi tạo Deal từ Contact có **>= 2 Company active**: cho phép chọn đúng Company mà Contact đại diện trong Deal này (không tự chọn ngẫu nhiên theo `LOOK-06` & `BF-03`).
       - Dropdown Representative Contact trên Deal/Quotation dùng `get_company_contacts` phân trang server thay vì filter cứng `company`.
3. **`EXT-28` Custom Fields & Tags UI:**
   - Route mới: `/settings/custom-fields` (`CustomFieldsSettingsView.vue`, chỉ hiển thị cho `System Manager`/`Administrator` trong `AppSidebar.vue` / Settings).
   - Component & Utils:
     - `frontend/src/utils/customFields.js`, `frontend/src/pages/CustomFieldsSettingsView.vue`, `frontend/src/components/Settings/CustomFieldModal.vue`.
     - `frontend/src/components/Common/CustomFieldsSection.vue` (dùng chung cho Lead / Contact / Deal / Company Detail).
     - `frontend/src/components/Common/RecordTagsSection.vue` (dùng chung cho Lead / Contact / Deal / Company Detail).
     - `frontend/src/components/Common/TagFilterSelect.vue` (nhúng vào thanh filter của `LeadsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `DealsView.vue`).
   - Chi tiết UX:
     - `CustomFieldsSection.vue` chỉ hiển thị khi DocType có ít nhất 1 `custom_*` field trong `permlevel` của user (hoặc empty state gọn cho Admin kèm link cấu hình); hỗ trợ nhập & lưu trực tiếp với thông báo lỗi từng trường.
     - `RecordTagsSection.vue` hiển thị chip tag, ô thêm tag có autocomplete từ `list_available_tags` (hỗ trợ nhấn `Enter` an toàn IME `!isComposing`), nút `×` xóa tag khi có quyền `write`.
4. **Bản địa hóa (`doublet_crm/translations/vi.csv`):**
   - Bọc `__()` 100% chuỗi mới cho `X-02`, `EXT-01`, `EXT-28` (nhãn UI, trạng thái tiến độ, vai trò, kiểu Custom Field, empty state, lỗi validation/RBAC) và bổ sung đầy đủ vào `doublet_crm/translations/vi.csv` (đảm bảo `translation.test.mjs` đạt `0 missing keys`, `0 placeholder mismatches`).

---

## 5. Các điểm cần chốt trước khi triển khai (Decision Gates)

> [!IMPORTANT]
> Trước khi chuyển từ `PLAN_ONLY` sang `IMPLEMENT`, cần xác nhận 4 quyết định sau (nếu đồng ý toàn bộ phương án đề xuất mặc định, chỉ cần xác nhận **Duyệt triển khai Cụm 1C**):

1. **`X-02` — Nguồn KPI & Kỳ chỉ tiêu mặc định:**
   - **Đề xuất:** Hỗ trợ cả 2 chỉ số chuẩn đã có trong `reports.py` là `Won Deal Value` (mặc định) và `Booked Sales` (tách riêng, không cộng gộp), với 3 loại kỳ `Monthly` / `Quarterly` / `Yearly` theo năm dương lịch. `Sales User` chỉ xem chỉ tiêu của chính mình; chỉ `Sales Manager` / `System Manager` / `Administrator` được giao/sửa/xóa chỉ tiêu.
2. **`EXT-01` — Hành vi khi Convert Lead `COMPANY` tái sử dụng Contact đã thuộc Company khác:**
   - **Đề xuất:** Khi chuyển đổi Lead doanh nghiệp chọn lại một Contact đã tồn tại (đang gắn Company A) sang Company B, nếu actor có quyền `write` Contact thì **tự động thêm Company B vào bảng con `DoubleT Contact Company`** (giữ nguyên Primary Company A) thay vì báo lỗi chặn như trước đây.
3. **`EXT-28` — Phạm vi kiểu trường (`fieldtype`) trên Admin UI Custom Fields:**
   - **Đề xuất:** Cho phép 9 kiểu an toàn (`Data`, `Small Text`, `Int`, `Float`, `Currency`, `Date`, `Datetime`, `Check`, `Select`) với prefix `custom_` và hỗ trợ `permlevel` (`0`, `1`, `2`). Không mở `Link`/`Table`/`HTML`/`Code` trên UI nhanh (Admin nâng cao vẫn có thể dùng Frappe Desk nếu cần).
4. **`EXT-28` — Vị trí điều hướng cho `Sales Targets` và `Custom Fields`:**
   - **Đề xuất:**
     - `Sales Targets` (`/sales-targets`): đặt trong `AppSidebar.vue` (nhóm All Views, ngay dưới `Reports`) và thêm nút mở nhanh tại `SalesPerformanceReport.vue`.
     - `Custom Fields` (`/settings/custom-fields`): đặt trong nhóm Settings (cùng vùng với `Lead Assignment Rules` / `Integrations`, chỉ hiển thị với `System Manager` / `Administrator`).

---

## 6. Kế hoạch Focused Tests & Acceptance Gates

### 6.1 Tiêu chí nghiệm thu Cụm 1C (5 Acceptance Gates)
1. **`AC-01` (`X-02` Sales Target):** CRUD `DoubleT Sales Target` chống trùng `target_key`; tính `actual`, `attainment_pct` và drill-down khớp 100% nguồn `reports.py` theo quyền; `Sales User` chỉ xem target của mình và nhận `403` khi CRUD hoặc xem target người khác; `Guest` nhận `403`; thiếu quyền đọc Deal/Order trả `actual=None` (không ép `0`).
2. **`AC-02` (`EXT-01` Contact–Company N–N):** 1 Contact gắn 2+ Company với đúng 1 `is_primary=1` đồng bộ `DoubleT Contact.company`; patch backfill idempotent; tạo Deal / Deal Contacts / Quotation / Order / Pricing cho cả Primary lẫn Secondary Company thành công; từ chối Company không gắn với Contact; giữ nguyên snapshot Quotation/Order cũ khi Contact ngừng đại diện; merge Contact/Company không mất liên kết N–N.
3. **`AC-03` (`EXT-28` Custom Fields):** `Administrator`/`System Manager` tạo/sửa/xóa Custom Field `custom_*` trên Lead/Contact/Deal/Company không sửa core; `Sales Manager`/`Sales User`/`Guest` nhận `403` khi quản trị schema; đọc/ghi giá trị tuân thủ tuyệt đối record permission & `permlevel` (field ngoài `permlevel` bị ẩn ở GET và `403` ở POST).
4. **`AC-04` (`EXT-28` Tags):** Gắn/gỡ/lọc Tag qua Frappe `Tag`/`Tag Link`/`_user_tags` trên Lead/Contact/Deal/Company; `list_available_tags` không rò rỉ tag từ record ngoài quyền; `Sales User` chỉ gắn/gỡ trên record có `write`; `Guest` nhận `403`.
5. **`AC-05` (UI/UX & i18n):** Production `vite build` PASS; toàn bộ chuỗi mới có trong `vi.csv` (`translation.test.mjs` PASS); Manual Browser QA trên Chrome `100%` (`1440×900`, `1366×768`) và `390×844` (ghi nhận `NOT RUN` cho đến khi người dùng kiểm thử trực tiếp).

### 6.2 Kế hoạch Focused Tests (khi bước vào `IMPLEMENT`)
- **Backend tests (trên site QA được phê duyệt sau backup + `bench migrate`):**
  - Mới: `doublet_crm.test_sales_targets` (`X-02`: CRUD, unique `target_key`, Won Deal Value vs Booked Sales, `None` khi restricted, drill-down, RBAC 4 vai trò + Guest `403`).
  - Mới: `doublet_crm.test_contact_companies` (`EXT-01`: N–N sync `company` mirror, backfill idempotency, Deal/Deal Contacts/Quotation/Order/Pricing/Lead conversion/Duplicate Merge với Secondary Company, inactive snapshot, RBAC + Guest `403`).
  - Mới: `doublet_crm.test_custom_fields_tags` (`EXT-28`: Admin CRUD `custom_*`, chặn non-Admin `403`, field-level `permlevel` read/write enforcement, Tags add/remove/filter/no-leakage, Guest `403`).
  - Regression: `test_reports`, `test_doublet_deal`, `test_doublet_deal_contacts`, `test_doublet_quotation`, `test_doublet_order`, `test_doublet_lead`, `test_duplicate_merge`.
- **Frontend tests (`node --test`):**
  - Mới: `frontend/tests/salesTargets.test.mjs`, `frontend/tests/contactCompanies.test.mjs`, `frontend/tests/customFieldsTags.test.mjs`.
  - Regression: `frontend/tests/translation.test.mjs`, `frontend/tests/dealContacts.test.mjs`, `frontend/tests/salesPerformanceReport.test.mjs`.
- **Manual Browser QA:** Cung cấp hướng dẫn từng bước theo 4 vai trò + Chrome `100%` & `390px` ở bước HANDOFF (không tự chạy browser automation).
