# Cụm 2B · Multi-Pipeline (`EXT-18`, Batch `B08`)

- **Batch / Luồng:** `Cụm 2B · Multi-Pipeline` (`EXT-18`, phần còn lại của Batch `B08` sau khi `EXT-17` & `EXT-29` đã hoàn tất)
- **Owner:** Tuyền
- **Branch:** `feat/cum2b-multi-pipeline`
- **Baseline:** `origin/main` (`0e50e835051408295eb901536e679db6f150b124`, sau Cụm 2A)
- **Trạng thái đặc tả:** `PLAN_ONLY` (chờ duyệt trước khi triển khai code; tài liệu này mở khóa spec `BLOCKED_SPEC` cho `EXT-18`)
- **Tài liệu tham chiếu:** `AGENTS.md`, `docs/CURRENT_TASK.md`, `docs/batches/B08_MULTI_PIPELINE_STAGE_AUTOMATION.md`, `docs/features/crm/DEAL_PIPELINE.md`, `docs/reviews/B08_REVIEW.md`, `docs/reviews/EXT16_EXT23_REVIEW.md`, `docs/architecture/BUSINESS_FLOW_CONTRACT.md`, `docs/architecture/PERMISSION_MODEL.md`, `docs/architecture/UI_DESIGN_STANDARD.md` (v1.0).

---

## 0. Tóm tắt khảo sát AS-IS & Graphify Evidence

- **Graphify:** `USED` + `FALLBACK` (chế độ chỉ đọc, không rebuild Graphify):
  - **Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** truy vấn các entity `doublet_deal_stage`, `doublet_deal`, `kanban.py`, `reports.py`, `stage_aging` → định vị `doublet_deal_stage.py`, `doublet_deal.py`, `test_doublet_deal.py`, `test_doublet_deal_kanban.py`, `kanban.py`, `reports.py`, `report_tools.py`, `stage_aging.py`, `smart_insights.py`.
  - **Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** truy vấn `DealsView`, `DoubleTDealKanban`, `DealDetailView`, `useDoubleTDeals` → định vị `DealsView.vue`, `DoubleTDealKanban.vue`, `DealDetailView.vue`, `DoubleTDealInfoPanel.vue`, `DoubleTDealDataPanel.vue`, `useDoubleTDeals.js`, `dealFilters.js`, `router.js`.
  - **Fallback có giới hạn (file mới hơn snapshot Graphify):** đối chiếu trực tiếp `doublet_deal_stage.json`, `doublet_deal.json`, `doublet_crm/api/stage_playbook.py`, `doublet_crm/api/stage_rules.py`, `doublet_crm/api/recurring_deals.py`, `doublet_crm/api/bulk_actions.py`, `doublet_crm/api/saved_views.py`, `doublet_crm/hooks.py`, `doublet_crm/patches.txt`, `frontend/src/pages/StagePlaybooksView.vue`, `frontend/src/pages/DealCreateView.vue`.
- **AS-IS chính cần lưu ý:**
  1. `DoubleT Deal Stage` hiện là danh sách phẳng dùng chung toàn hệ thống (`autoname: "field:stage_name"`, `stage_name` `unique: 1`), đã có `playbook_summary`, `playbook_steps` (`B08`) và `required_fields` (`EXT-16`).
  2. `DoubleT Deal` hiện chỉ có trường `stage` (`Link → DoubleT Deal Stage`), chưa có trường `pipeline`. `DoubleTDeal.validate()` chỉ kiểm tra `stage_type` trong `{"OPEN", "WON", "LOST"}`, `lost_reason` cho `LOST` và `EXT-16` Required Fields.
  3. `doublet_crm/kanban.py` đồng bộ toàn bộ `DoubleT Deal Stage` vào một Desk `Kanban Board` duy nhất tên `"DoubleT Deal Pipeline"` (`after_migrate` + `doc_events`).
  4. `EXT-30` (`recurring_deals.py`), `B15` (`bulk_actions.py`), `Cụm 2A` (`saved_views.py`), `Lead Conversion` (`doublet_lead.py`) và `Reports` (`reports.py`, `stage_aging.py`, `report_tools.py`) đều đang giả định chỉ có một tập `DoubleT Deal Stage` toàn cục.
  5. `DealsView.vue` / `DoubleTDealKanban.vue` / `DealDetailView.vue` / `DealCreateView.vue` / `StagePlaybooksView.vue` đều tải toàn bộ Stage `enabled=1` mà chưa phân theo Pipeline.

---

## 1. Mục tiêu & Nguyên tắc thiết kế

1. **Tương thích ngược tuyệt đối (Zero-breaking):**
   - Toàn bộ `DoubleT Deal Stage` cũ giữ nguyên `name` (primary key) và được backfill vào **Default Pipeline** (`Default Sales Pipeline`, `pipeline_code = "default"`).
   - Toàn bộ `DoubleT Deal` cũ được backfill `pipeline` từ `stage.pipeline` (fallback Default Pipeline).
   - Mọi API, controller, test cũ không truyền `pipeline` vẫn hoạt động bình thường (tự suy luận `pipeline` từ `stage` hoặc dùng Default Pipeline).
2. **Backend là Security & Integrity Boundary:**
   - Mọi thao tác ghi `DoubleT Deal` (UI, Kanban, Bulk Action, Renewal, REST API, Desk) đều đi qua `DoubleTDeal.validate()` để chặn tuyệt đối việc gán/chuyển Deal sang Stage thuộc Pipeline khác sai quy trình.
   - Đổi Pipeline cho Deal đang tồn tại chỉ thực hiện theo luồng **có kiểm soát (atomic pipeline + target stage)**, giữ nguyên mọi rule của `LOST`, `EXT-16` Required Fields và `B08` Auto-Task.
3. **Reuse-first theo `UI_DESIGN_STANDARD.md` v1.0:**
   - Mở rộng trực tiếp `DealsView.vue`, `DoubleTDealKanban.vue`, `DealDetailView.vue`, `DealCreateView.vue`, `StagePlaybooksView.vue` và `PipelineAnalyticsReport` thay vì tạo màn hình song song.

---

## 2. Schema, DocType & Migration Backfill

### 2.1 DocType mới: `DoubleT Pipeline`
- **Module:** `DoubleT CRM`, `engine: InnoDB`, `autoname: hash`, `title_field: pipeline_name`, `track_changes: 1`, `sort_field: sort_order`, `sort_order: ASC`.
- **Fields:**
  | Fieldname | Fieldtype | Cấu hình | Ghi chú |
  | --- | --- | --- | --- |
  | `pipeline_name` | `Data` | `reqd=1`, `unique=1`, `in_list_view=1`, `length=140` | Tên hiển thị nghiệp vụ (VD: `Default Sales Pipeline`, `B2B Enterprise`, `Renewal Pipeline`) |
  | `pipeline_code` | `Data` | `unique=1`, `in_list_view=1`, `length=80` | Mã slug ASCII thường tự sinh từ `pipeline_name` nếu để trống (VD: `default`, `b2b_enterprise`) |
  | `description` | `Small Text` | | Mô tả mục đích / phân khúc áp dụng của Pipeline |
  | `is_default` | `Check` | `default=0`, `in_list_view=1` | Đúng **1** Pipeline đang hoạt động (`enabled=1`) được đánh dấu mặc định |
  | `enabled` | `Check` | `default=1`, `in_list_view=1` | Pipeline tắt không cho tạo Deal mới; Deal lịch sử vẫn đọc/chỉnh sửa bình thường |
  | `sort_order` | `Int` | `default=10`, `in_list_view=1` | Thứ tự hiển thị trong dropdown và màn hình Settings |
- **DocPerm:**
  - `System Manager`: full CRUD (`read`, `write`, `create`, `delete`, `report`, `export`, `print`, `email`, `share`).
  - `Sales Manager`: `read`, `write`, `create`, `delete`, `report`, `export`.
  - `Sales User`: `read=1` (chỉ đọc để dùng filter/Kanban/Detail/Create Deal).
  - `Guest`: không có quyền (`HTTP 403`).
- **Validation trên `DoubleTPipeline`:**
  - Chuẩn hóa `pipeline_name` (trim, không rỗng) và `pipeline_code` (ASCII slug `[a-z0-9_]+`, duy nhất).
  - Không cho đặt `is_default = 1` khi `enabled = 0`.
  - Khi lưu `is_default = 1`, tự động bỏ `is_default` trên Pipeline mặc định cũ trong cùng transaction.
  - Không cho tắt (`enabled = 0`), bỏ `is_default = 0` hoặc xóa (`on_trash`) Pipeline mặc định duy nhất.
  - Không cho xóa (`on_trash`) Pipeline khi còn bất kỳ `DoubleT Deal` nào tham chiếu (`frappe.ValidationError`, hướng dẫn tắt `enabled=0` hoặc chuyển Deal trước). Khi xóa Pipeline hợp lệ chưa có Deal, kiểm tra/chặn nếu còn Stage đang tham chiếu hoặc yêu cầu xóa Stage trước để tránh orphan link.

### 2.2 Mở rộng additive `DoubleT Deal Stage`
- **Field mới:**
  - `pipeline` (`Link`, `options: "DoubleT Pipeline"`, `in_list_view=1`, `search_index=1`). Đặt ngay sau `stage_name` trong `field_order`.
  - Giữ `reqd: 0` ở JSON để `bench migrate` và test/fixture cũ không vỡ trước khi `validate()` chạy; trong `DoubleTDealStage.validate()` tự gán `Default Pipeline` nếu `self.pipeline` rỗng.
- **Định danh (`autoname`) & tính duy nhất tên Stage giữa nhiều Pipeline:**
  - Gỡ `unique: 1` ở mức cột `stage_name` và chuyển `autoname` sang phương thức `DoubleTDealStage.autoname(self)`:
    - Toàn bộ Stage cũ trong DB **giữ nguyên `name` hiện có** (không rename, không phá khóa ngoại).
    - Khi tạo Stage mới: nếu thuộc `Default Pipeline` và `stage_name` chưa tồn tại làm `name` trong `tabDoubleT Deal Stage` → đặt `self.name = stage_name` (tương thích ngược 100% với fixture/test cũ).
    - Nếu thuộc Pipeline khác (hoặc `stage_name` đã bị dùng làm `name` bởi Pipeline khác) → sinh `self.name = f"{pipeline_code} - {stage_name}"` (cắt gọn ≤ 140 ký tự; nếu vẫn trùng thì nối hậu tố hash ngắn 6 ký tự).
  - Trong `DoubleTDealStage.validate()`:
    - Bắt buộc `pipeline` tồn tại.
    - Kiểm tra **duy nhất `(pipeline, lower(trim(stage_name)))`**: cho phép 2 Pipeline khác nhau cùng có tên hiển thị `Qualification`, `Proposal`, `Won`, `Lost`, nhưng chặn trùng tên trong cùng một Pipeline.
    - **Khóa đổi `pipeline` của Stage đang có Deal sử dụng:** nếu `previous and previous.pipeline and previous.pipeline != self.pipeline` và tồn tại `DoubleT Deal` có `stage = self.name` → ném `frappe.ValidationError`.
- **DocPerm giữ nguyên:** `System Manager` CRUD; `Sales Manager` & `Sales User` `read=1`. Manager thao tác cấu hình Stage qua API hẹp đã kiểm quyền trong `doublet_crm/api/pipelines.py` (cùng pattern với `save_stage_playbook` và `save_stage_required_fields`).

### 2.3 Mở rộng additive `DoubleT Deal`
- **Field mới:**
  - `pipeline` (`Link`, `options: "DoubleT Pipeline"`, `in_list_view=1`, `search_index=1`), đặt ngay trước `stage` trong `field_order`.
  - Giữ `reqd: 0` ở JSON và enforce đầy đủ trong `DoubleTDeal.validate()` để đảm bảo tương thích ngược với payload cũ chỉ gửi `stage`.

### 2.4 Migration & Backfill Patch (Idempotent)
- Tạo patch `doublet_crm/patches/backfill_default_pipeline.py`, đăng ký trong `doublet_crm/patches.txt` dưới `[post_model_sync]`.
- Các bước thực thi (chạy lặp lại nhiều lần không sinh dữ liệu trùng):
  1. **Đảm bảo Default Pipeline tồn tại:** tìm `DoubleT Pipeline` có `is_default = 1`. Nếu chưa có, tìm `pipeline_code = "default"` và bật `is_default = 1, enabled = 1`; nếu vẫn chưa có, tạo mới `DoubleT Pipeline` (`pipeline_name="Default Sales Pipeline"`, `pipeline_code="default"`, `is_default=1`, `enabled=1`, `sort_order=1`).
  2. **Backfill `DoubleT Deal Stage`:** cập nhật toàn bộ bản ghi `ifnull(pipeline, '') = ''` gán `pipeline = default_pipeline`.
  3. **Backfill `DoubleT Deal`:**
     - Cập nhật mọi Deal có `ifnull(deal.pipeline, '') = ''` lấy `pipeline` theo `tabDoubleT Deal Stage.pipeline` khớp `deal.stage`.
     - Fallback các Deal còn rỗng `pipeline` (nếu có dữ liệu cũ thiếu/hỏng stage) về `default_pipeline`.
  4. **Desk Kanban Board (`doublet_crm/kanban.py`):**
     - `sync_deal_kanban_board` và `validate_deal_kanban_board` chỉ lấy các `DoubleT Deal Stage` thuộc **Default Pipeline** (nếu đã có Default Pipeline; ngược lại fallback toàn bộ Stage như cũ) để không phá `Kanban Board` `"DoubleT Deal Pipeline"` khi người dùng tạo thêm Pipeline thứ 2, 3 và giữ nguyên PASS cho `test_doublet_deal_kanban`.

---

## 3. Quy tắc nghiệp vụ & Chặn sai Pipeline trên `DoubleT Deal`

### 3.1 Quy tắc kiểm tra trong `DoubleTDeal.validate()`
Chạy trước bước kiểm tra `stage_type`, `lost_reason` và `validate_deal_stage_required_fields`:
1. Đọc thông tin `stage_doc` (`name`, `pipeline`, `stage_type`, `enabled`) của `self.stage`. Nếu không tồn tại hoặc `stage_type not in {"OPEN", "WON", "LOST"}` → `ValidationError`.
2. **Suy luận tương thích ngược khi thiếu `self.pipeline`:**
   - Nếu `self.pipeline` đang rỗng:
     - Gán `self.pipeline = stage_doc.pipeline or get_default_pipeline()`.
   - Nếu `stage_doc.pipeline` đang rỗng (edge case unit test tạo Stage trực tiếp trước khi có pipeline):
     - Gán theo `self.pipeline` hoặc `get_default_pipeline()`.
3. **Kiểm tra trạng thái Pipeline:**
   - `self.pipeline` phải tồn tại trong `DoubleT Pipeline`.
   - Khi tạo mới Deal (`self.is_new()`) hoặc đổi sang Pipeline mới (`previous and previous.pipeline != self.pipeline`): bắt buộc `pipeline.enabled == 1` (`ValidationError` nếu Pipeline đã tắt).
   - Không chặn sửa thông tin khác trên Deal cũ đang thuộc Pipeline đã tắt (`previous and previous.pipeline == self.pipeline`).
4. **Rule chặn chuyển Deal sang Stage khác Pipeline sai quy trình:**
   - Nếu `stage_doc.pipeline != self.pipeline`:
     - **Ném ngay `frappe.ValidationError`:** `_("Stage '{0}' does not belong to Pipeline '{1}'. Use Change Pipeline to move this Deal to another pipeline.")`.
   - **Cấm đổi `pipeline` đơn lẻ không kèm `stage` hợp lệ:** nếu `previous and previous.pipeline and previous.pipeline != self.pipeline` mà `stage_doc.pipeline != self.pipeline` (ví dụ chỉ đổi `pipeline` giữ nguyên `stage` cũ) → bị chặn ngay bởi rule trên.
   - **Chặn chuyển sang Stage đã tắt (`enabled == 0`)** khi tạo mới hoặc đổi Stage (`self.is_new() or (previous and previous.stage != self.stage)`), trong khi vẫn cho sửa trường khác của Deal đang nằm sẵn ở Stage đã tắt.
5. **Luồng đổi Pipeline có kiểm soát (`change_deal_pipeline`):**
   - Chỉ thành công khi truyền đồng thời `target_pipeline` (đang `enabled=1`) và `target_stage` (đang `enabled=1` và thuộc `target_pipeline`).
   - Hỗ trợ truyền kèm `field_values` (allowlist của `EXT-16`) và `lost_reason` (nếu `target_stage.stage_type == "LOST"`).
   - Lưu trong 1 transaction duy nhất qua `deal.save()`: tự động chạy toàn bộ `DoubleTDeal.validate()` (customer context, `LOST`, `EXT-16` Required Fields), cập nhật `stage_entered_on` / `stage_entered_by`, kích hoạt `B08` Auto-Task idempotent cho `target_stage`, và ghi Frappe `Version` cho cả `pipeline` và `stage`.

---

## 4. Tương thích ngược & Tích hợp liên module

| Module / Tính năng | Tác động & Quy tắc tương thích ngược |
| --- | --- |
| **B08 Stage Playbook & Auto-Task (`EXT-17`, `EXT-29`)** | Playbook gắn trực tiếp trên `DoubleT Deal Stage` nên tự tách biệt theo từng Pipeline. `build_automation_key(deal.name, stage.name, step_key)` dùng `stage.name` duy nhất toàn cục → không đụng độ giữa 2 Pipeline có cùng `stage_name`. `list_stage_playbooks(pipeline=None)` thêm tham số lọc `pipeline` tùy chọn và trả kèm `pipeline`, `pipeline_name`. |
| **EXT-16 Dynamic Stage Required Fields** | `required_fields` gắn trên từng `DoubleT Deal Stage` → mỗi Pipeline có bộ trường bắt buộc riêng. `get_stage_required_fields(stage=None, pipeline=None)` bổ sung lọc `pipeline`. `check_deal_stage_requirements(deal, target_stage, target_pipeline=None)` kiểm tra khớp Pipeline trước khi tính `missing_fields` (nếu `target_pipeline` không truyền thì kiểm tra `target_stage.pipeline == deal.pipeline`; nếu truyền `target_pipeline` thì kiểm tra `target_stage.pipeline == target_pipeline`). `update_deal_stage_with_fields` giữ nguyên contract cho đổi Stage cùng Pipeline. |
| **EXT-30 Recurring / Renewal Deals** | `DoubleTDeal._validate_renewal_settings()` bổ sung kiểm tra `renewal_target_stage` phải là Stage `OPEN` đang `enabled=1` thuộc **cùng `self.pipeline`**. Khi `create_renewal_deal` / `process_due_renewals` sinh Deal chu kỳ mới: kế thừa `pipeline = source_deal.pipeline`; `_resolve_target_stage()` chọn `renewal_target_stage` nếu hợp lệ cùng Pipeline, ngược lại chọn Stage `OPEN` đầu tiên (`sort_order ASC`) trong **cùng `source_deal.pipeline`**. |
| **B15 Bulk Actions (`X-16`)** | `get_bulk_action_options("DoubleT Deal", pipeline=None)` hỗ trợ lọc Stage theo `pipeline` và luôn trả kèm `pipeline` + `pipeline_name` cho mỗi Stage. Trong `execute_bulk_action(..., action="update_status")`, mỗi Deal chạy trong savepoint riêng: Deal thuộc Pipeline khác `target_stage.pipeline` sẽ bị `DoubleTDeal.validate()` từ chối và ghi lỗi rõ vào `errors[]`, không ảnh hưởng các Deal cùng Pipeline khác trong cùng lượt. |
| **Cụm 2A Saved Views (`EXT-25`)** | Thêm `"pipeline"` vào `FILTER_ALLOWLIST["DoubleT Deal"]` trong `doublet_crm/api/saved_views.py` (`{"search", "pipeline", "stage", "deal_type", "deal_owner", "tag"}`). Saved View cũ không có khóa `pipeline` vẫn hoạt động bình thường. |
| **Lead Conversion (`BF-02`, `doublet_lead.py`)** | `convert_lead(..., pipeline=None)` chấp nhận tham số tùy chọn `pipeline` (mặc định Default Pipeline); khi `create_deal=1`, gán `deal.pipeline` và chọn Stage `OPEN` đầu tiên (`sort_order ASC`) thuộc đúng `pipeline` đó. |
| **Reports, Forecast & Stage Aging (`reports.py`, `stage_aging.py`, `report_tools.py`)** | `get_pipeline_analytics(start_date, end_date, salesperson=None, compare_previous=0, pipeline=None)` và `get_sales_performance(..., pipeline=None)` bổ sung tham số tùy chọn `pipeline=None` (giữ nguyên tương thích ngược cho caller cũ). Khi truyền `pipeline`: kiểm quyền `read` trên `DoubleT Pipeline`, lọc toàn bộ tập Deal (`created`, `open`, `won`, `lost`, `overdue`, `stale`, `forecast`, `stage_aging`) theo `deal.pipeline == pipeline`. Khi `pipeline=None` ("All Pipelines"): giữ tổng hợp toàn bộ Deal trong phạm vi quyền, đồng thời gắn `pipeline` & `pipeline_name` vào `by_stage`, `stage_aging.by_stage`, `recent_deals` và group theo `stage.name` (không gộp nhầm 2 Stage cùng `stage_name` khác Pipeline). Trả kèm danh sách `pipelines` và hỗ trợ `pipeline` trong `report_tools.py` export CSV/Excel. |

---

## 5. Whitelisted APIs & Ma trận RBAC (4 Vai trò + Guest 403)

### 5.1 Endpoints (`doublet_crm/api/pipelines.py`)
| Endpoint | Method | RBAC | Mục đích & Hợp đồng phản hồi |
| --- | --- | --- | --- |
| `list_pipelines(include_disabled=0)` | `GET`, `POST` | Guest `403`; yêu cầu `read` trên `DoubleT Pipeline` & `DoubleT Deal Stage` | Trả `{can_manage, default_pipeline, pipelines: [{name, pipeline_name, pipeline_code, description, is_default, enabled, sort_order, stage_count, deal_count, stages: [...]}]}`. `deal_count` tính permission-scoped theo `frappe.get_list`. |
| `save_pipeline(pipeline=None, pipeline_name=..., description=None, is_default=0, enabled=1, sort_order=10, create_default_stages=1)` | `POST` | Chỉ `Administrator`, `System Manager`, `Sales Manager` (`Sales User` & `Guest` → `403`) | Tạo mới hoặc cập nhật `DoubleT Pipeline`. Khi tạo mới với `create_default_stages=1`, tự tạo bộ Stage khởi đầu chuẩn (`Qualification` OPEN, `Proposal` OPEN, `Negotiation` OPEN, `Won` WON, `Lost` LOST) để Kanban sử dụng được ngay. |
| `delete_pipeline(pipeline)` | `POST` | Chỉ `Administrator`, `System Manager`, `Sales Manager` (`Sales User` & `Guest` → `403`) | Xóa Pipeline nếu không phải mặc định và không có `DoubleT Deal` tham chiếu (tự dọn các Stage rỗng thuộc Pipeline đó trong cùng transaction nếu chưa có Deal/Task/Log tham chiếu; ngược lại báo lỗi rõ ràng). |
| `save_pipeline_stage(pipeline, stage=None, stage_name=..., stage_type=..., sort_order=..., probability_configured=0, probability=None, color=None, enabled=1)` | `POST` | Chỉ `Administrator`, `System Manager`, `Sales Manager` (`Sales User` & `Guest` → `403`) | Tạo hoặc cập nhật `DoubleT Deal Stage` thuộc đúng `pipeline`; chạy đầy đủ `validate()` và đồng bộ Kanban board nếu là Default Pipeline. |
| `change_deal_pipeline(deal, target_pipeline, target_stage, field_values=None, lost_reason=None)` | `POST` | Guest `403`; kiểm tra `deal.check_permission("write")` và `read` trên `DoubleT Pipeline` & `DoubleT Deal Stage` | Chuyển Deal sang `target_pipeline` + `target_stage` nguyên tử; nếu thiếu `EXT-16` Required Fields hoặc `lost_reason`, trả/ném lỗi chuẩn như `update_deal_stage_with_fields`; thành công trả `{deal, pipeline, stage, stage_type, auto_tasks}`. |

### 5.2 Ma trận phân quyền 4 Vai trò + Guest
| Hành động | Administrator | Sales Manager | Sales User A | Sales User B | Guest |
| --- | :---: | :---: | :---: | :---: | :---: |
| `list_pipelines` / đọc Pipeline & Stage | PASS | PASS | PASS | PASS | **403** |
| Tạo / Sửa / Đặt mặc định / Xóa Pipeline & Stage (`save_pipeline`, `delete_pipeline`, `save_pipeline_stage`) | PASS | PASS | **403** | **403** | **403** |
| Tạo Deal mới chọn Pipeline đang bật | PASS | PASS | PASS (scope mình) | PASS (scope mình) | **403** |
| Đổi Stage cùng Pipeline trên Deal của User A | PASS | PASS | PASS | **403** (ngoài scope) | **403** |
| Đổi sang Stage khác Pipeline trực tiếp (sai quy trình) | **ValidationError** | **ValidationError** | **ValidationError** | **403 / ValidationError** | **403** |
| `change_deal_pipeline` có kiểm soát trên Deal của User A | PASS | PASS | PASS | **403** (ngoài scope) | **403** |
| Báo cáo `get_pipeline_analytics(pipeline=...)` | Toàn hệ thống | Scope Manager | Chỉ Deal của User A | Chỉ Deal của User B | **403** |

---

## 6. Thiết kế Frontend UI/UX & i18n (`UI_DESIGN_STANDARD.md` v1.0)

**Rule IDs áp dụng:** `NAV-01`, `NAV-02`, `NAV-05`, `NAV-06`, `BTN-01..03`, `DLG-01`, `DLG-02`, `FORM-01..03`, `LIST-01..04`, `DETAIL-01`, `DETAIL-02`, `ERR-01`, `DATA-01`, `RES-01..03`, `A11Y-01`, `A11Y-02`.

1. **Pure Helper (`frontend/src/utils/pipelines.js`):**
   - Chuẩn hóa danh sách Pipeline/Stage, chọn Default Pipeline, lọc Stage `enabled=1` theo `pipeline`, kiểm tra `isStageInPipeline(stage, pipeline)`, định dạng nhãn `[Pipeline] Stage` khi ở chế độ `All Pipelines`.
2. **Deals List & Kanban (`DealsView.vue`, `DoubleTDealKanban.vue`, `useDoubleTDeals.js`, `dealFilters.js`):**
   - Thêm **Pipeline Selector** đặt trước Stage Filter trên thanh controls:
     - **Kanban View:** luôn bám đúng **1 Pipeline đang chọn** (mặc định là `Default Pipeline`, ưu tiên query `?pipeline=...` hoặc Saved View); nếu đang chọn `All Pipelines` ở List rồi chuyển sang Kanban thì tự chuyển về `Default Pipeline` (hoặc Pipeline gần nhất). Các cột Kanban chỉ hiển thị Stage `enabled=1` thuộc Pipeline đang chọn; nút `+` trên cột truyền cả `pipeline` và `stage` sang `DealCreate`.
     - **List View:** cho phép chọn `All Pipelines` hoặc 1 Pipeline cụ thể; khi đổi Pipeline, tự xóa `selectedStage` nếu Stage cũ không thuộc Pipeline mới (`NAV-06`) và xóa bulk selection (`clearSelections()`). Khi ở `All Pipelines`, bảng hiển thị rõ tên Pipeline trên mỗi dòng Deal.
     - Kết nối `selectedPipeline` vào `buildDealListFilters`, `SavedViewSelector` (`current-filters`), `ListExportMenu` (`filters`) và `BulkActionBar` (chỉ hiện Stage hợp lệ của Pipeline đang chọn hoặc gắn nhãn Pipeline rõ ràng).
3. **Create Deal (`DealCreateView.vue` / điểm vào từ Deals, Contact, Company):**
   - Thêm dropdown **Pipeline** (`*`) phía trên/trước **Stage** (`*`), mặc định `Default Pipeline` (hoặc theo query `?pipeline=...`).
   - Khi đổi Pipeline: tự cập nhật danh sách Stage thuộc Pipeline đó và chọn Stage `OPEN` đầu tiên (`sort_order ASC`).
4. **Deal Detail (`DealDetailView.vue`, `DoubleTDealInfoPanel.vue`, `DealRenewalSection.vue`):**
   - Header hiển thị badge/nhãn tên Pipeline hiện tại bên cạnh Stage dropdown; Stage dropdown chỉ liệt kê các Stage thuộc **đúng Pipeline của Deal**.
   - Thêm nút **Change Pipeline** (cho người có quyền sửa Deal) mở modal `ChangePipelineModal.vue` (nền trắng đặc `bg-white` `#ffffff`, `z-50`, Cancel trái / Save phải theo `DLG-01/02`): chọn `Target Pipeline` → chọn `Target Stage` thuộc Pipeline đích → tự gọi `check_deal_stage_requirements(deal, target_stage, target_pipeline)` và hiển thị inline các trường bắt buộc còn thiếu (`EXT-16`) hoặc `lost_reason` (nếu `LOST`) ngay trong modal trước khi gọi `change_deal_pipeline`.
   - Trong `DealRenewalSection.vue`: dropdown `Target Stage for Next Cycle` chỉ liệt kê Stage `OPEN` đang `enabled=1` thuộc **cùng Pipeline của Deal**.
5. **Settings (`StagePlaybooksView.vue` — route `/settings/stage-playbooks`):**
   - Reuse-first: giữ nguyên route `/settings/stage-playbooks` (không phá bookmark/link cũ), bổ sung **Pipeline Switcher** ở đầu trang + nút **New Pipeline** / **Edit Pipeline** / **Add Stage** (chỉ hiện cho `canManage`; `Sales User` xem read-only).
   - Chọn Pipeline nào thì danh sách **Deal Stages** bên trái hiển thị đúng Stage của Pipeline đó, khung bên phải tiếp tục chỉnh **Required Fields (`EXT-16`)** và **Playbook Steps (`B08`)**.
6. **Reports (`PipelineAnalyticsReport`):**
   - Thêm dropdown lọc **Pipeline** (`All Pipelines` + từng Pipeline) cạnh bộ lọc ngày/Salesperson, truyền `pipeline` vào `get_pipeline_analytics` và hành động Export.
7. **i18n (`doublet_crm/translations/vi.csv`):**
   - Bọc `__()` toàn bộ nhãn, tooltip, modal và thông báo lỗi mới ở cả Python và Vue; bổ sung đầy đủ chuỗi tiếng Việt vào `doublet_crm/translations/vi.csv` (đảm bảo 0 missing keys và 0 placeholder mismatch).

---

## 7. Tiêu chí nghiệm thu (Acceptance Criteria — B08 `EXT-18`)

1. **Migration & Backward Compatibility:** `bench migrate` chạy patch `backfill_default_pipeline` thành công, idempotent; toàn bộ `DoubleT Deal Stage` cũ giữ nguyên `name` và thuộc `Default Sales Pipeline`; toàn bộ `DoubleT Deal` cũ được gán đúng `pipeline`; mọi test regression Deal/Kanban/Playbook/Required Fields/Renewal/Bulk/Saved Views/Reports đều PASS.
2. **Multi-Pipeline Integrity:** Cho phép tạo ≥ 2 Pipeline với tên Stage độc lập (kể cả trùng tên hiển thị `Qualification`/`Won`/`Lost` ở khác Pipeline); `DoubleTDeal.validate()` chặn cứng việc gán/chuyển Deal sang Stage thuộc Pipeline khác sai quy trình (`ValidationError`); `change_deal_pipeline` chuyển nguyên tử kèm `EXT-16` Required Fields, `LOST` `lost_reason`, cập nhật `stage_entered_on`/`by` và chạy `B08` Auto-Task idempotent (retry không nhân đôi Task).
3. **RBAC 4 Vai trò + Guest 403:** `Administrator` và `Sales Manager` quản lý được Pipeline/Stage; `Sales User` chỉ đọc (`403` khi gọi API tạo/sửa/xóa Pipeline/Stage) và chỉ thao tác Deal trong phạm vi quyền của mình; `Guest` nhận `HTTP 403` ở mọi endpoint.
4. **UI/UX, Reports & i18n:** Chọn/lọc Pipeline hoạt động nhất quán trên Deals List/Kanban, Deal Create, Deal Detail (`Change Pipeline`), Settings (`/settings/stage-playbooks`), Saved Views và Pipeline Analytics Report; `vi.csv` đầy đủ không thiếu key; responsive ở Chrome zoom `100%` (`1440×900`, `1366×768`, `1024×768`) và `390×844` (Manual Browser QA ghi `NOT RUN` cho đến khi có bằng chứng người dùng).

---

## 8. Kế hoạch Focused Tests (sẽ chạy sau khi spec được duyệt)

> **Lưu ý:** Trong phiên `DOCS-ONLY` hiện tại, toàn bộ các lệnh test/migrate/build dưới đây **chưa được chạy** (`NOT RUN`).

### 8.1 Backend Focused & Regression (trên QA site được phép, VD `baseline-qa-v2.localhost`)
- **Focused mới (`doublet_crm/test_pipelines.py`):**
  1. `test_backfill_default_pipeline_idempotent`: chạy patch 2 lần, kiểm tra 1 Default Pipeline duy nhất, Stage cũ giữ nguyên `name`, Deal cũ được backfill đúng `pipeline`.
  2. `test_pipeline_and_stage_validation`: bảo vệ Default Pipeline (không tắt/xóa), chặn xóa Pipeline còn Deal, cho phép trùng `stage_name` khác Pipeline nhưng chặn trùng trong cùng Pipeline, chặn đổi `pipeline` của Stage đang có Deal.
  3. `test_cross_pipeline_stage_guard_and_controlled_switch`: chặn chuyển Stage khác Pipeline (`ValidationError`); `change_deal_pipeline` thành công, enforce `EXT-16` Required Fields + `LOST` `lost_reason`, kích hoạt `B08` Auto-Task chống trùng khi retry.
  4. `test_cross_module_compatibility`: `EXT-30` Renewal kế thừa đúng `pipeline` & chọn Stage `OPEN` cùng Pipeline; `B15` Bulk `update_status` báo lỗi riêng từng Deal khác Pipeline trong `errors[]`; `EXT-25` Saved View lưu/khôi phục `pipeline`; `reports.py` `get_pipeline_analytics(pipeline=...)` lọc chính xác và không gộp nhầm Stage cùng tên khác Pipeline.
  5. `test_rbac_four_roles_and_guest_403`: kiểm tra đủ `Administrator`, `Sales Manager`, `Sales User A`, `Sales User B` và `Guest` (`403`).
- **Regression bắt buộc:**
  - `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal`
  - `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal_kanban`
  - `doublet_crm.test_stage_playbook`
  - `doublet_crm.test_stage_rules`
  - `doublet_crm.test_recurring_deals`
  - `doublet_crm.test_b15_bulk_export`
  - `doublet_crm.test_reports`

### 8.2 Frontend Focused & i18n
- **Focused mới:** `frontend/tests/pipelines.test.mjs` (test `utils/pipelines.js`, lọc Stage theo Pipeline, `buildDealListFilters` với `pipeline`, đổi Pipeline xóa Stage không hợp lệ).
- **Regression bắt buộc:** `frontend/tests/savedViews.test.mjs`, `frontend/tests/stagePlaybook.test.mjs`, `frontend/tests/stageRules.test.mjs`, `frontend/tests/recurringDeal.test.mjs`, `frontend/tests/b15BulkExport.test.mjs`, `frontend/tests/translation.test.mjs`.
