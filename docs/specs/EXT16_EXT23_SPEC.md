# Cụm 1A · Dynamic Stage Required Fields (`EXT-16`) & Lead Assignment Rules (`EXT-23`)

- **Batch / Luồng:** `Cụm 1A · Dynamic Stage Required Fields & Lead Assignment Rules` (`EXT-16`, `EXT-23`)
- **Owner:** Tuyền
- **Branch:** `feat/ext16-ext23-stage-rules-lead-routing`
- **Baseline:** `origin/main` (`5c50fe6e2f9c91d0e2e8bf674be5e79ddd6cef56`)
- **Trạng thái đặc tả:** `PLAN_ONLY` (chờ duyệt trước khi triển khai code)
- **Tài liệu tham chiếu:** `AGENTS.md`, `docs/batches/B08_MULTI_PIPELINE_STAGE_AUTOMATION.md`, `docs/features/automation/LEAD_ASSIGNMENT_SCORING.md`, `docs/architecture/PERMISSION_MODEL.md`, `docs/architecture/UI_DESIGN_STANDARD.md` (v1.0).

---

## 0. Tóm tắt khảo sát AS-IS & Graphify Evidence

- **Graphify:** `USED` + `FALLBACK` (không rebuild Graphify):
  - **Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** truy vấn các entity `doublet_deal_stage`, `DoubleT Deal Stage`, `doublet_deal`, `DoubleT Deal`, `doublet_lead`, `DoubleT Lead` → định vị `doublet_deal.py`, `doublet_deal_stage.py`, `doublet_lead.py`, `doublet_lead_source.py`, `kanban.py` và các test tương ứng.
  - **Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** truy vấn `DealStage`, `StagePlaybook`, `DoubleTDealKanban`, `DealsView`, `DealDetailView`, `DoubleTDealInfoPanel`, `LeadsView`, `LeadCreateModal`, `DoubleTLeadInfoPanel` → định vị `DealsView.vue`, `DealDetailView.vue`, `DoubleTDealKanban.vue`, `DoubleTDealInfoPanel.vue`, `LeadsView.vue`, `LeadCreateModal.vue`, `DoubleTLeadInfoPanel.vue`, `router.js`.
  - **Fallback có giới hạn (file mới sau snapshot):** đối chiếu trực tiếp `doublet_crm/api/stage_playbook.py`, `doublet_crm/doublet_crm/doctype/doublet_deal_stage/doublet_deal_stage.json`, `doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.json`, `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.json`, `doublet_crm/permissions.py`, `doublet_crm/hooks.py`, `frontend/src/pages/StagePlaybooksView.vue`.
- **AS-IS chính cần lưu ý:**
  - `DoubleT Deal Stage` hiện đã có `playbook_summary` và child table `playbook_steps` (`B08` — `EXT-17`, `EXT-29`); chưa có cấu hình trường bắt buộc động theo Stage (`EXT-16`).
  - `DoubleT Deal.validate()` hiện chỉ bắt buộc cứng `lost_reason` cho Stage `LOST` và `contact`/`company` theo `deal_type`; chưa có kiểm tra required fields động khi vào Stage.
  - `DoubleT Lead` chưa có rule tự động gán `lead_owner` (`EXT-23`). Trong `doublet_crm/permissions.py` (`validate_crm_protected_fields`), user không phải Manager bị chặn tạo record cho `lead_owner` khác trừ khi có cờ nội bộ `doc.flags.allow_crm_owner_assignment = True`.

---

## 1. `EXT-16` · Dynamic Stage Required Fields (Bắt buộc trường theo Stage)

### 1.1 Schema / DocType (Additive, tương thích ngược)

#### A. Child Table mới: `DoubleT Deal Stage Required Field`
- **Module:** `DoubleT CRM`, `istable: 1`, `engine: InnoDB`.
- **Fields:**
  | Fieldname | Fieldtype | Cấu hình | Ghi chú |
  | --- | --- | --- | --- |
  | `fieldname` | `Data` | `reqd=1`, `in_list_view=1`, `length=80` | Tên field trên `DoubleT Deal`, bắt buộc nằm trong allowlist |
  | `label` | `Data` | `in_list_view=1`, `read_only=1` | Nhãn hiển thị đồng bộ tự động từ allowlist backend |
  | `error_message` | `Data` | `length=200` | Thông báo hướng dẫn tùy chọn khi thiếu trường |
  | `enabled` | `Check` | `default=1`, `in_list_view=1` | Cho phép bật/tắt nhanh mà không mất cấu hình |

#### B. Mở rộng additive `DoubleT Deal Stage`
- Thêm cuối `field_order` (không đổi các trường hiện hữu):
  - `required_fields_section` (`Section Break`, label: `"Required Fields to Enter Stage"`).
  - `required_fields` (`Table`, options: `"DoubleT Deal Stage Required Field"`, label: `"Required Fields"`).
- **DocPerm giữ nguyên** (`System Manager` toàn quyền; `Sales Manager` & `Sales User` `read=1`). Manager sửa `required_fields` qua API hẹp `save_stage_required_fields` (cùng mẫu thiết kế với `save_stage_playbook` của B08).

#### C. Allowlist các trường `DoubleT Deal` được phép cấu hình
Đối chiếu trực tiếp `doublet_deal.json` — chỉ cho phép các field nghiệp vụ có thể nhập bởi người dùng:
- **Giá trị & dự báo:** `amount` (yêu cầu `> 0`), `currency`, `expected_close_date`, `probability` (yêu cầu `probability_configured = 1` và có giá trị hợp lệ `0–100`).
- **Khách hàng & sở hữu:** `deal_owner`, `contact`, `company`, `deal_contacts` (yêu cầu ít nhất 1 dòng).
- **Sản phẩm & nguồn:** `interested_products` (yêu cầu ít nhất 1 dòng), `source`, `campaign`, `utm_source`.
- **Đóng thất bại:** `lost_reason` (rule core của Stage `LOST` vẫn luôn được thực thi độc lập; rule động không thể tắt ràng buộc core của `LOST`).
- **Chặn tuyệt đối:** system fields (`name`, `owner`, `creation`, `modified`), read-only/derived fields (`base_amount`, `stage_entered_on`, `stage_entered_by`, `won_on`, `lost_on`, `renewal_*`) và các trường vốn đã `reqd=1` ở schema (`deal_title`, `deal_type`, `stage`).

> **Lưu ý ngữ cảnh `deal_type`:** Nếu rule yêu cầu `company` nhưng Deal là `PERSONAL` (vốn bắt buộc `company` phải rỗng theo `DoubleTDeal.validate()`), hệ thống bỏ qua yêu cầu `company` cho Deal `PERSONAL` (hoặc ghi chú rõ `applicable_deal_type = "COMPANY"` trong metadata allowlist) để không tạo trạng thái deadlock không thể chuyển Stage. Tương tự, `contact` trên Deal `COMPANY` vẫn hợp lệ vì Deal `COMPANY` có thể có `contact` đại diện thuộc đúng Company.

### 1.2 Backend Validation, API & RBAC

#### A. Validation trên `DoubleTDealStage` (`doublet_deal_stage.py`)
- Thêm `_validate_required_fields()` trong `DoubleTDealStage.validate()`:
  - Kiểm tra `fieldname` thuộc `ALLOWED_STAGE_REQUIRED_FIELDS` (`frappe.ValidationError` nếu ngoài allowlist).
  - Chặn trùng `fieldname` trong cùng một Stage (`frappe.ValidationError`).
  - Tự động điền `label` chuẩn từ metadata allowlist; trim `error_message`; chuẩn hóa `enabled` (`0`/`1`).

#### B. Thực thi bắt buộc trên `DoubleTDeal.validate()` (`doublet_deal.py`)
- Backend là security boundary duy nhất; mọi đường ghi (`Desk`, `Vue UI`, `Kanban drag-drop`, `frappe.client.set_value`, REST API) đều đi qua `DoubleTDeal.validate()`.
- Gọi `validate_deal_stage_required_fields(self, previous)`:
  - **Khi áp dụng:** Deal mới tạo (`self.is_new()`) hoặc Deal đổi sang Stage mới (`previous and previous.stage != self.stage`).
  - **Tương thích ngược dữ liệu cũ:** **Không chặn** khi sửa các trường khác trên Deal đang ở nguyên Stage cũ (`previous and previous.stage == self.stage`), tránh làm kẹt các Deal lịch sử tạo trước khi Manager thêm rule.
  - **Quy tắc kiểm tra giá trị thiếu:**
    - `amount`: `flt(doc.amount) <= 0` → thiếu.
    - `probability`: `not cint(doc.get("probability_configured")) or doc.get("probability") is None` → thiếu.
    - `interested_products`, `deal_contacts`: `len(doc.get(fieldname) or []) == 0` → thiếu.
    - `company` khi `deal_type == "PERSONAL"`: bỏ qua (không áp dụng cho Deal cá nhân).
    - Các trường `Link` / `Data` / `Date` / `Small Text` khác: `not cstr(doc.get(fieldname)).strip()` → thiếu.
  - **Khi thiếu ≥ 1 trường:** ném `frappe.ValidationError` liệt kê rõ tên Stage và danh sách trường còn thiếu (kèm `error_message` nếu có).
  - **Luồng tự động (`EXT-30` `process_due_renewals`):** không âm thầm bypass validation; nếu `renewal_target_stage` có required fields chưa thỏa, `DoubleT Renewal Log` sẽ ghi `Failed` kèm thông điệp lỗi rõ ràng.

#### C. Whitelisted APIs (`doublet_crm/api/stage_rules.py`)
| Endpoint | Methods | RBAC | Mục đích & Payload |
| --- | --- | --- | --- |
| `get_stage_required_fields(stage=None)` | `GET`, `POST` | Guest `403`; yêu cầu `read` trên `DoubleT Deal Stage` | Trả `can_manage`, `allowed_fields` (catalog + fieldtype + applicable_deal_type) và `stages` kèm `required_fields`. |
| `save_stage_required_fields(stage, required_fields)` | `POST` | Chỉ `Administrator`, `System Manager`, `Sales Manager` (`Sales User` & `Guest` → `403`) | Cập nhật hẹp `required_fields` trên `DoubleT Deal Stage`, chạy đầy đủ `validate()`, trả danh sách đã lưu. |
| `check_deal_stage_requirements(deal, target_stage)` | `GET`, `POST` | Guest `403`; kiểm tra `deal.check_permission("read")` và quyền đọc `DoubleT Deal Stage` | Đánh giá trước khi chuyển Stage; trả `{eligible, deal, current_stage, target_stage, stage_type, missing_fields: [{fieldname, label, fieldtype, options, error_message, can_edit}]}`. `can_edit` được kiểm tra bằng quyền write + `permlevel` thực tế trên backend. |

### 1.3 Frontend UI & i18n (`EXT-16`)
Tuân thủ `UI_DESIGN_STANDARD.md` v1.0 (`NAV-02`, `DLG-01`, `DLG-02`, `FORM-01`, `FORM-03`, `ERR-01`):
- **Màn hình cấu hình (Reuse-first):**
  - Mở rộng trực tiếp `frontend/src/pages/StagePlaybooksView.vue` (`/settings/stage-playbooks`): thêm khối **Required Fields to Enter Stage** phía trên hoặc theo tab song song với **Playbook Steps** cho từng Stage đang chọn.
  - Cho phép Manager chọn trường từ dropdown allowlist (ẩn trường đã thêm), nhập `Custom guidance / error message` (tùy chọn), bật/tắt `Enabled`, xóa dòng và lưu riêng hoặc cùng nút Save.
  - `Sales User` chỉ xem chế độ read-only kèm banner thông báo rõ ràng, không hiện nút sửa/lưu.
- **Trải nghiệm khi chuyển Stage (Kanban & Deal Detail):**
  - Tạo shared component `frontend/src/components/Deal/StageRequiredFieldsModal.vue` (nền trắng đặc `bg-white`, `z-[100]`, nút `Cancel` bên trái, `Save & Move Stage` bên phải).
  - Tích hợp vào `frontend/src/pages/DealsView.vue` (kéo-thả trên `DoubleTDealKanban.vue`) và `frontend/src/pages/DealDetailView.vue` / `DoubleTDealInfoPanel.vue`:
    - Trước khi commit chuyển Stage, gọi `check_deal_stage_requirements(deal, target_stage)`.
    - Nếu thiếu trường: mở `StageRequiredFieldsModal.vue` hiển thị đúng các trường thiếu với control tương ứng (`amount`, `expected_close_date`, `source`, `campaign`, `deal_owner`, `lost_reason`, ...). Với trường dạng bảng (`interested_products`, `deal_contacts`) khi đang ở Kanban, hiển thị hướng dẫn rõ + nút **Open Deal to Fill** để tránh nhân đôi form bảng phức tạp.
    - Nếu caller không có quyền sửa một trường thiếu (`can_edit === false`), hiển thị cảnh báo phân quyền rõ ràng và khóa nút xác nhận.
    - Nếu lưu thất bại (hoặc có rule thay đổi đồng thời từ backend), giữ nguyên dữ liệu đang nhập, hiển thị lỗi sát form và rollback thẻ Kanban về cột cũ (không báo success giả).
- **Helper thuần & i18n:**
  - `frontend/src/utils/stageRules.js` (pure helpers cho format/validation/parse lỗi).
  - Bọc `__()` toàn bộ nhãn/lỗi mới và bổ sung bản dịch vào `doublet_crm/translations/vi.csv`.

---

## 2. `EXT-23` · Lead Assignment Rules (Tự gán Lead theo nguồn / nhóm)

### 2.1 Schema / DocType (Mới, độc lập, không phá vỡ `DoubleT Lead`)

#### A. DocType mới: `DoubleT Lead Assignment Rule`
- **Module:** `DoubleT CRM`, `autoname: hash`, `title_field: rule_name`, `engine: InnoDB`, `track_changes: 1`.
- **Fields:**
  | Fieldname | Fieldtype | Cấu hình | Ghi chú |
  | --- | --- | --- | --- |
  | `rule_name` | `Data` | `reqd=1`, `unique=1`, `in_list_view=1` | Tên luật phân bổ |
  | `enabled` | `Check` | `default=1`, `in_list_view=1` | Bật/tắt luật |
  | `priority` | `Int` | `default=100`, `in_list_view=1` | Số nhỏ ưu tiên cao hơn (`1..9999`) |
  | `conditions_section` | `Section Break` | label `"Match Conditions"` | Các điều kiện đã điền kết hợp theo logic **AND**; bỏ trống = khớp mọi giá trị |
  | `source` | `Link` | options `"DoubleT Lead Source"`, `in_list_view=1` | Khớp chính xác `DoubleT Lead.source` |
  | `campaign` | `Link` | options `"DoubleT Campaign"` | Khớp chính xác `DoubleT Lead.campaign` |
  | `utm_source` | `Data` | `length=140` | Khớp không phân biệt hoa/thường sau trim với `DoubleT Lead.utm_source` |
  | `company_keyword` | `Data` | `length=140` | Khớp chuỗi con (case-insensitive) trong `DoubleT Lead.company_name` |
  | `assignment_section` | `Section Break` | label `"Assignment Strategy"` | Cấu hình người nhận & dự phòng |
  | `assignment_mode` | `Select` | `reqd=1`, `default="Specific User"`, options `"Specific User\nRound Robin"`, `in_list_view=1` | Chế độ gán cố định hoặc xoay vòng theo nhóm |
  | `assign_to_user` | `Link` | options `"User"`, `depends_on="eval:doc.assignment_mode=='Specific User'"` | Bắt buộc khi `Specific User` |
  | `members` | `Table` | options `"DoubleT Lead Assignment Member"`, `depends_on="eval:doc.assignment_mode=='Round Robin'"` | Danh sách thành viên nhóm cho Round-Robin |
  | `fallback_user` | `Link` | options `"User"` | Người dự phòng khi người chính hoặc toàn bộ nhóm không khả dụng |
  | `last_assigned_user` | `Link` | options `"User"`, `read_only=1`, `no_copy=1` | Con trỏ Round-Robin gần nhất |
  | `last_assigned_at` | `Datetime` | `read_only=1`, `no_copy=1` | Thời điểm gán gần nhất |
  | `notes` | `Small Text` | | Ghi chú vận hành |
- **DocPerm:** `System Manager` & `Sales Manager` CRUD (`read`, `write`, `create`, `delete`); `Sales User` `read=1` (chỉ đọc); `Guest` không có quyền (`403`).

#### B. Child Table mới: `DoubleT Lead Assignment Member`
- **Module:** `DoubleT CRM`, `istable: 1`, `engine: InnoDB`.
- **Fields:**
  - `user` (`Link → User`, `reqd=1`, `in_list_view=1`)
  - `enabled` (`Check`, `default=1`, `in_list_view=1`)

#### C. Audit Log DocType mới: `DoubleT Lead Assignment Log`
- **Module:** `DoubleT CRM`, `autoname: hash`, `engine: InnoDB`.
- **Fields:** `lead` (`Link → DoubleT Lead`, `reqd=1`, `search_index=1`), `rule` (`Link → DoubleT Lead Assignment Rule`), `rule_name` (`Data`), `assignment_mode` (`Data`), `assigned_user` (`Link → User`), `used_fallback` (`Check`, `default=0`), `status` (`Select`: `Assigned\nFallback Assigned\nSkipped Manual Owner\nNo Rule Matched\nNo Eligible User\nFailed`), `reason` (`Small Text`), `triggered_by` (`Link → User`), `triggered_at` (`Datetime`, `reqd=1`).
- **DocPerm:** `System Manager` & `Sales Manager` `read=1` (append-only bởi hệ thống, không cho sửa tay); `Sales User` & `Guest` không có quyền truy cập trực tiếp DocType.

### 2.2 Backend Routing Engine, Hooks, Concurrency & RBAC

#### A. Tiêu chí người phụ trách hợp lệ (`is_eligible_lead_assignee(user)`)
Nhất quán với `doublet_deal_stage.py` & `contact_center.py` (`B17 CC-04`):
- `User` tồn tại, `enabled == 1`, `user_type == "System User"`.
- Không phải `Guest` hoặc `Administrator`.
- Có ít nhất một CRM role trong `{"Sales User", "Sales Manager", "System Manager"}` (loại trừ tài khoản integration thuần như `WooCommerce Integration` / `Call Log API`).

#### B. Luồng thực thi tự động khi tạo `DoubleT Lead` (`doublet_crm/api/lead_routing.py`)
Tích hợp vào `DoubleTLead`:
- **`before_insert` (chạy trước `validate` và `validate_crm_protected_fields`):**
  1. Nếu `self.lead_owner` đã được chỉ định rõ ràng → **không ghi đè** (tôn trọng gán thủ công / chỉ định từ Manager), gắn cờ tạm `self.flags.ext23_routing_outcome = {"status": "Skipped Manual Owner", ...}` để ghi log nếu cần.
  2. Nếu `self.lead_owner` đang rỗng:
     - Truy vấn các `DoubleT Lead Assignment Rule` đang `enabled=1`, sắp xếp `priority ASC, creation ASC, name ASC`.
     - Chọn rule đầu tiên khớp toàn bộ điều kiện đã cấu hình (`source`, `campaign`, `utm_source`, `company_keyword`).
     - **Giải quyết người nhận:**
       - `Specific User`: kiểm tra `is_eligible_lead_assignee(rule.assign_to_user)`. Nếu không hợp lệ → kiểm tra `rule.fallback_user` (`used_fallback = 1`).
       - `Round Robin`: khóa dòng rule bằng `SELECT name, last_assigned_user FROM tabDoubleT Lead Assignment Rule WHERE name = %s FOR UPDATE` để an toàn đồng thời (chống race condition khi nhiều Lead từ n8n/Website/UI vào cùng lúc). Lọc danh sách `members` (`enabled=1`) qua `is_eligible_lead_assignee`, chọn người kế tiếp sau `last_assigned_user` (xoay vòng về đầu nếu ở cuối danh sách hoặc user cũ bị tắt), cập nhật `last_assigned_user` & `last_assigned_at`. Nếu không còn member nào hợp lệ → kiểm tra `rule.fallback_user` (`used_fallback = 1`).
     - Nếu tìm được `assigned_user`:
       - Đặt `self.lead_owner = assigned_user`.
       - Đặt `self.flags.allow_crm_owner_assignment = True` **chỉ từ engine nội bộ** (không nhận cờ từ client payload) để `validate_crm_protected_fields` chấp nhận quyền gán tự động mà không nới lỏng bảo mật khi user tự truyền `lead_owner` của người khác.
       - Lưu kết quả vào `self.flags.ext23_routing_outcome` để ghi audit log ở `after_insert`.
     - Nếu không có rule nào khớp hoặc không tìm thấy user hợp lệ (kể cả fallback): **không làm lỗi tạo Lead**; để `validate_crm_protected_fields` fallback về creator (nếu là Sales User) như hành vi hiện tại và ghi nhận trạng thái `No Rule Matched` / `No Eligible User` (khi có rule khớp nhưng thiếu user hợp lệ).
- **`after_insert`:**
  - Nếu có `ext23_routing_outcome` (khi rule khớp / fallback / no eligible user), ghi `DoubleT Lead Assignment Log` bằng `insert(ignore_permissions=True)` (bọc `try/except` + `frappe.log_error` để lỗi log không rollback Lead).
  - Nếu Lead được tự động gán cho user khác `frappe.session.user`, tạo `Notification Log` (`document_type="DoubleT Lead"`, `document_name=self.name`) thông báo cho `assigned_user`.
- **Cho phép đổi lại người phụ trách:**
  - `Sales Manager` / `System Manager` / `Administrator` đổi `lead_owner` trực tiếp trên Lead Detail bất kỳ lúc nào (giữ nguyên rule bảo vệ trong `permissions.py` — `Sales User` không được tự ý đổi sang người khác).

#### C. Whitelisted APIs (`doublet_crm/api/lead_routing.py`)
| Endpoint | Methods | RBAC | Mục đích |
| --- | --- | --- | --- |
| `list_lead_assignment_rules()` | `GET`, `POST` | Guest `403`; Sales User `read-only` (`can_manage=False`); Manager/Admin `can_manage=True` | Trả danh sách luật, thành viên, người dự phòng, trạng thái eligible hiện tại của từng user (cảnh báo nếu user đã bị tắt). |
| `save_lead_assignment_rule(data)` | `POST` | Manager/Admin only (`Sales User` & `Guest` → `403`) | Tạo/cập nhật luật; validate `priority` (`1..9999`), không cho lưu rule trống toàn bộ assignee, chống trùng member, bắt buộc user hợp lệ. |
| `delete_lead_assignment_rule(name)` | `POST` | Manager/Admin only (`Sales User` & `Guest` → `403`) | Xóa luật phân bổ. |
| `preview_lead_assignment(source=None, campaign=None, utm_source=None, company_name=None)` | `GET`, `POST` | Manager/Admin only (`Sales User` & `Guest` → `403`) | Mô phỏng rule khớp đầu tiên + assignee dự kiến + `used_fallback` (**read-only, không cập nhật `last_assigned_user`**). |
| `get_lead_assignment_logs(lead=None, rule=None, limit=50)` | `GET`, `POST` | Guest `403`; khi có `lead`: kiểm `lead.check_permission("read")`; khi xem toàn bộ không lọc `lead`: chỉ Manager/Admin (`Sales User` → `403`) | Trả lịch sử tự động gán Lead (phục vụ panel chi tiết Lead và kiểm tra vận hành). |

### 2.3 Frontend UI & i18n (`EXT-23`)
Tuân thủ `UI_DESIGN_STANDARD.md` v1.0 (`NAV-01`, `BTN-01..03`, `DLG-01..02`, `LIST-02..04`, `ERR-01`):
- **Điểm vào & Route:**
  - Route mới `/settings/lead-assignment-rules` (`name: 'LeadAssignmentRules'`, component `frontend/src/pages/LeadAssignmentRulesView.vue`).
  - Nút **"Assignment Rules"** trên header `frontend/src/pages/LeadsView.vue` (cùng pattern nút **"Stage Playbooks"** trên `DealsView.vue`, hiển thị cho user có quyền đọc/quản trị).
- **Màn hình quản trị `LeadAssignmentRulesView.vue`:**
  - Bề mặt nền `bg-gray-50/70`, header có nút **Test Routing** (mở panel/modal mô phỏng nhanh `preview_lead_assignment`), **Refresh**, **New Rule** (chỉ hiện với Manager/Admin).
  - Bảng luật hiển thị: `Priority`, `Rule Name`, `Match Conditions` (badge Source / Campaign / UTM / Keyword hoặc `All Leads`), `Strategy` (`Specific User` / `Round Robin (N members)`), `Fallback`, `Last Assigned`, `Enabled` toggle, actions `Edit` / `Delete`. Responsive `< 640px` chuyển sang dạng card.
  - Cảnh báo trực quan nếu `assign_to_user`, `fallback_user` hoặc member nào trong rule đã bị vô hiệu hóa (`disabled`).
  - Modal tạo/sửa `frontend/src/components/Lead/LeadAssignmentRuleModal.vue` (nền trắng đặc `bg-white` `z-50`, chọn `Source` / `Campaign` qua lookup chuẩn không lộ hash ID, chọn `Specific User` hoặc danh sách `Round Robin Members`, chọn `Fallback User`).
- **Hiển thị trên hồ sơ Lead (`DoubleTLeadInfoPanel.vue`):**
  - Hiển thị dòng metadata gọn (nếu có log `Assigned` / `Fallback Assigned`): `"Auto-assigned by rule: <rule_name>"` (kèm tag `Fallback` nếu dùng người dự phòng), đồng thời giữ nguyên ô chọn `Lead Owner` cho Manager đổi lại bình thường.
- **Helper thuần & i18n:**
  - `frontend/src/utils/leadRouting.js`.
  - Bọc `__()` 100% chuỗi mới và bổ sung bản dịch tiếng Việt vào `doublet_crm/translations/vi.csv`.

---

## 3. Kế hoạch Focused Tests & Acceptance Criteria

### 3.1 Acceptance Criteria (5 tiêu chí chính)
1. **EXT-16 Enforcement & Compatibility:** Khi chuyển Deal sang Stage có `required_fields` (hoặc tạo mới Deal vào Stage đó), backend chặn lưu (`ValidationError`) nếu thiếu trường bất kể từ UI/Kanban/API; khi điền đủ thì chuyển Stage thành công; Deal cũ đang ở nguyên Stage cũ không bị chặn khi sửa thông tin khác.
2. **EXT-16 Allowlist & RBAC:** Chỉ `Administrator` / `Sales Manager` / `System Manager` được lưu `required_fields`; `Sales User` & `Guest` bị chặn `HTTP 403`; cấu hình field ngoài allowlist hoặc trùng field bị từ chối.
3. **EXT-23 Matching, Round-Robin & Fallback:** Tạo Lead không có `lead_owner` khớp rule theo `priority` → gán đúng `Specific User` hoặc xoay vòng `Round Robin` (an toàn đồng thời, bỏ qua user disabled); khi user chính/nhóm không khả dụng → tự động dùng `fallback_user`; ghi `DoubleT Lead Assignment Log`.
4. **EXT-23 Override & Reassignment:** Lead tạo có `lead_owner` chỉ định sẵn không bị rule ghi đè; Manager đổi lại `lead_owner` thành công; `Sales User` không thể tự tạo Lead cho `lead_owner` khác bằng payload tay và không sửa được rule (`HTTP 403`).
5. **UI, i18n & Regression:** `StagePlaybooksView.vue`, `StageRequiredFieldsModal.vue`, `LeadAssignmentRulesView.vue` & `DoubleTLeadInfoPanel.vue` tuân thủ `UI_DESIGN_STANDARD.md` (Chrome 100%, `360px/390px` mobile, đầy đủ `vi.csv`), không làm vỡ regression B08 Stage Playbook / Deal Kanban / Lead Conversion.

### 3.2 Kế hoạch Focused Tests (sẽ chạy ở pha `IMPLEMENT` trên QA site được duyệt)
- **Backend focused (mới):**
  - `doublet_crm/api/test_stage_rules.py`:
    - Validation allowlist, chống trùng field trên `DoubleT Deal Stage`.
    - Happy path & negative path khi tạo Deal / đổi Stage thiếu `amount`, `expected_close_date`, `interested_products`, `deal_contacts`, `source`; bỏ qua `company` trên Deal `PERSONAL`.
    - Tương thích ngược: sửa Deal cũ ở nguyên Stage cũ không bị chặn.
    - RBAC 4 vai trò (`Administrator`, `Sales Manager`, 2 `Sales User` khác owner, `Guest` → `403`).
  - `doublet_crm/api/test_lead_routing.py`:
    - Matching theo `source`, `campaign`, `utm_source` (case-insensitive), `company_keyword` và thứ tự `priority`.
    - `Specific User` + `fallback_user` khi user chính bị disable / mất CRM role.
    - `Round Robin` xoay vòng qua 2–3 Sales User, bỏ qua member bị disable, rơi về `fallback_user` khi cả nhóm không khả dụng.
    - Tôn trọng `lead_owner` chỉ định sẵn; Manager đổi lại `lead_owner`; `Sales User` tạo Lead không có `lead_owner` vẫn được engine gán hợp lệ nhưng bị `403` nếu cố tình truyền `lead_owner` của người khác.
    - `preview_lead_assignment` không làm dịch con trỏ `last_assigned_user`.
    - RBAC 4 vai trò (`Administrator`, `Sales Manager`, 2 `Sales User`, `Guest` → `403`) cho rule CRUD & logs.
- **Backend regression (hiện có):**
  - `test_stage_playbook`, `test_doublet_deal`, `test_doublet_deal_kanban`, `test_doublet_lead`.
- **Frontend focused (mới) & regression:**
  - `frontend/tests/stageRules.test.mjs`
  - `frontend/tests/leadRouting.test.mjs`
  - Regression: `stagePlaybook.test.mjs`, `translation.test.mjs`, `permissions.test.mjs`.
- **Manual Browser QA (do người dùng thực hiện sau HANDOFF):**
  - Chrome zoom `100%` Desktop và Mobile `360×800` / `390×844` (kiểm tra modal nền trắng đặc, không cắt nút footer, không tràn ngang, tiếng Việt `vi.csv`).

---

## 4. Điểm cần chốt trước khi chuyển sang `IMPLEMENT`

1. **Vị trí cấu hình `EXT-16`:** Gộp trực tiếp vào `StagePlaybooksView.vue` (`/settings/stage-playbooks`) để tái sử dụng layout quản trị `DoubleT Deal Stage` (khuyến nghị), hay tách route riêng?
2. **Điểm vào `EXT-23`:** Đặt nút **Assignment Rules** trên header `LeadsView.vue` (giống nút **Stage Playbooks** trên `DealsView.vue`, khuyến nghị), có cần thêm link vào `AppSidebar.vue` không?
3. **Hành vi khi `Sales User` tạo Lead mới để trống `lead_owner`:** Nếu có rule khớp định tuyến sang Sales User khác, có cho phép rule tự gán sang người đó (nhưng creator vẫn xem được qua `owner = creator`), hay chỉ áp dụng auto-routing khi Manager / API / n8n tạo Lead? (Đặc tả hiện đề xuất áp dụng cho mọi Lead tạo mới chưa có `lead_owner`, tôn trọng explicit `lead_owner`.)
