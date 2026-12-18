# Cụm 2C · Team / Region Scope (`EXT-27`)

- **Batch / Luồng:** `Cụm 2C · Team / Region Scope` (`EXT-27`, Batch `B11` — [B11_DUPLICATE_MERGE_TEAM_SCOPE.md](../batches/B11_DUPLICATE_MERGE_TEAM_SCOPE.md))
- **Owner:** Tuyền | **Branch:** `feat/cum2c-team-region-scope`
- **Baseline:** `origin/main` (sau Cụm 2B `EXT-18`); worktree HEAD lúc soạn: `f815fa5`
- **Trạng thái đặc tả:** `PLAN_ONLY` (đề xuất mở khóa phần `EXT-27` của `BLOCKED_SPEC` B11 — dừng chờ duyệt, chưa viết code)
- **Tài liệu tham chiếu:** [Permission Model](../architecture/PERMISSION_MODEL.md) · [User, Role & Record Scope](../features/crm/PERMISSIONS.md#feature-ext-27) · [Sales Target spec (CUM1C)](CUM1C_SPEC.md) · [B11 Merge spec](B11_MERGE_DUPLICATE_SPEC.md) · [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) (`CRM owner/team scope`) · [UI Design Standard v1.0](../architecture/UI_DESIGN_STANDARD.md) · [Cross-module Acceptance](../testing/CROSS_MODULE_ACCEPTANCE.md) (`ID-06`, `HIST-05`)

> Tài liệu này chỉ là đặc tả (DOCS-ONLY). Các mục "Quyết định cần duyệt" (mục 9) chưa được chủ sản phẩm chốt; không coi là policy đã duyệt.

---

## 1. Mục tiêu, phạm vi & đối chiếu AS-IS / TO-BE / GAP

### 1.1 In scope
1. Schema **Region**, **Team** và **thành viên Team** (additive, không đổi schema Lead/Contact/Company/Deal).
2. Mở rộng hook phân quyền `permissions.py` (`get_crm_permission_query_conditions`, `has_crm_permission`, `validate_crm_protected_fields`) để thêm phạm vi **Team Manager** giữa `Sales User` (own/share) và `Sales Manager` (toàn bộ).
3. **Permission parity**: list, detail, export, aggregate/report, Sales Target dùng chung cùng dataset đã scope (không tạo nguồn dữ liệu song song, unknown ≠ 0).
4. API + UI cấu hình Team/Region và bộ lọc Team/Region trên List View/Report.
5. `vi.csv`, kế hoạch focused tests, tương thích ngược.

### 1.2 Out of scope
- Realtime/event channel (`CC-03`, B05B), `DoubleT Conversation`/`Message`/`Call Log`/`Task`/`Appointment` hook riêng — giữ nguyên, chỉ ghi nhận gap (mục 8).
- Thêm field `team`/`region` vào 4 DocType CRM master (không snapshot; team suy ra từ owner + membership — xem 9.1).
- Chỉ tiêu theo Team/Region (`team_filter` của `X-02`), phân cấp tổ chức HR, SSO/LDAP sync.
- Không sửa Frappe core, không tạo Frappe Role mới (xem 9.2), không đụng B11 `EXT-04` merge ngoài việc tôn trọng scope (mục 3.6).

### 1.3 Bằng chứng khảo sát
- **Graphify: `USED` + `FALLBACK`.** Snapshot `graphify-out/graph.json` (10,178 nodes / 21,852 links; revision snapshot không xác định). Do CLI `graphify` không có trong PATH (không chạy được qua `wsl` — `E_ACCESSDENIED`), đã truy vấn có scope bằng Python đọc `graph.json` (lọc node file `permissions.py`, `hooks.py`, `reports.py`, `sales_targets.py` + láng giềng trực tiếp). Kết quả: `permissions.py` liên kết `contact_center_calls.py`, `ai_summary.py`, các hàm Call/Task permission; `reports.py` 66 láng giềng (`_validated_salesperson`, `_owner_key`, `_salesperson_breakdown`, `get_sales_performance`, `report_tools.py`); **snapshot không chứa** `sales_targets.py` và các hàm B01 `_crm_scope`/`has_crm_permission` → `FALLBACK`: đọc trực tiếp source đã xác định. Không rebuild Graphify. Frontend graph: `NOT REQUIRED` ở bước đặc tả (chỉ đề xuất file).
- **Source đã xác minh:** `doublet_crm/permissions.py`, `hooks.py` (dòng 142–173, 216–230), `reports.py`, `api/sales_targets.py`.

### 1.4 AS-IS / TO-BE / GAP

| Hạng mục | AS-IS (đã xác minh source) | TO-BE | GAP / Cách xử lý |
| --- | --- | --- | --- |
| Phạm vi Sales User | `_crm_scope()`: `owner` / `<owner_field>` / `DocShare` / assigned Conversation | Giữ nguyên 100% | Không đổi |
| Phạm vi Manager | `CRM_MANAGER_ROLES = {System Manager, Sales Manager}` → điều kiện `""` (toàn bộ) | `Sales Manager` vẫn toàn bộ (policy 9.2); thêm tầng Team Manager | Cần phân biệt Team Manager ≠ Sales Manager |
| Team/Region | Không có DocType nào; PERMISSION_MODEL 5.2: "channel/team membership chưa có" | `DoubleT Region`, `DoubleT Team`, `DoubleT Team Member` | Tạo mới additive |
| Report/KPI | `reports.py` dùng `frappe.get_list` → tự kế thừa hook; `_validated_salesperson` kiểm owner qua `get_list` | Kế thừa hook mới; thêm filter `team`/`region` | Phải test parity list = export = KPI = drill-down |
| Sales Target | `_is_manager()` (`System/Sales Manager/Administrator`) quản trị; `Sales User` chỉ thấy bản thân | Team Manager **đọc** target + tiến độ của thành viên trong scope; không tạo/sửa/xoá | Mở rộng `sales_target_permission_query/has_permission` + `_list_eligible_salespeople` |
| Owner change | `validate_crm_protected_fields`: chỉ manager đổi owner | Team Manager chỉ đổi owner sang thành viên trong scope của mình | Mở rộng có kiểm soát |
| Dữ liệu cũ | Chưa có team | User không thuộc team ⇒ hành vi hệt hiện tại | Mục 4 |

---

## 2. Thiết kế Schema & Migration (additive)

Module `DoubleT CRM`, `InnoDB`. Không sửa schema DocType hiện có. Cần `bench migrate` trên QA site được phê duyệt khi triển khai.

### 2.1 `DoubleT Region` (autoname `field:region_name`)
| Fieldname | Fieldtype | Ràng buộc |
| --- | --- | --- |
| `region_name` | Data | Reqd, unique, `strip()` |
| `parent_region` | Link `DoubleT Region` | Tuỳ chọn; chặn vòng lặp & tự tham chiếu |
| `enabled` | Check | Default 1 |
| `description` | Small Text | |

### 2.2 `DoubleT Team` (autoname `field:team_name`)
| Fieldname | Fieldtype | Ràng buộc |
| --- | --- | --- |
| `team_name` | Data | Reqd, unique |
| `region` | Link `DoubleT Region` | Tuỳ chọn (team không region vẫn hợp lệ) |
| `parent_team` | Link `DoubleT Team` | Tuỳ chọn; chặn vòng lặp, độ sâu tối đa 5 |
| `enabled` | Check | Default 1 |
| `include_child_teams` | Check | Default 1: Manager của team cha thấy các team con |
| `members` | Table `DoubleT Team Member` | |
| `description` | Small Text | |

### 2.3 `DoubleT Team Member` (child, `istable=1`)
| Fieldname | Fieldtype | Ràng buộc |
| --- | --- | --- |
| `user` | Link `User` | Reqd; enabled, `System User`, có role `Sales User` hoặc `Sales Manager`, không phải `Guest`/integration; unique trong cùng team |
| `team_role` | Select | `Member` / `Manager` (default `Member`) |
| `is_active` | Check | Default 1 |

Validation `DoubleT Team.validate()`: chống trùng user trong team, ≥ 0 manager (team không manager vẫn hợp lệ nhưng cảnh báo), chống vòng lặp parent, chặn disable region đang có team enabled (hoặc cảnh báo — xem 9.6).

### 2.4 `DoubleT Team Scope Settings` (`issingle=1`)
| Fieldname | Fieldtype | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `team_scope_enabled` | Check | **0** | Công tắc rollout; tắt ⇒ hệ thống chạy như hiện tại |
| `team_manager_can_write` | Check | 1 | Team Manager sửa record trong scope (không delete) |
| `member_peer_visibility` | Select | `Own Only` | `Own Only` / `Team Read-only` (9.3) |

### 2.5 DocPerm của DocType cấu hình
- `System Manager`: CRUD đầy đủ. `Sales Manager`: CRUD Team/Region/Member (đề xuất, 9.2). `Sales User`: **không** read trực tiếp DocType (xem thông tin team của chính mình qua API `get_my_team_scope`). `Guest`: không quyền.
- Team Manager (là Sales User) chỉ **đọc** team mình quản lý qua API, không sửa cấu trúc (9.4).

### 2.6 Migration / patch
- Không patch backfill dữ liệu bắt buộc. Tuỳ chọn `doublet_crm.patches.seed_team_scope_settings` (tạo Single mặc định `team_scope_enabled = 0`, idempotent). Rollback: tắt `team_scope_enabled`.
- Index: `DoubleT Team Member (user, is_active)` qua `search_index` trên `user`.

---

## 3. Hook phân quyền (`permissions.py`) & ma trận vai trò

### 3.1 Resolver (hàm mới, chỉ đọc, cache theo request `frappe.local`)
- `get_team_scope(user)` → `{teams_managed, teams_member, scoped_users (frozenset)}`:
  - `teams_managed`: team `enabled=1` mà user có dòng `team_role=Manager` & `is_active=1`, cộng team con (khi `include_child_teams`), tối đa độ sâu 5.
  - `scoped_users`: tất cả `user` active trong `teams_managed`, **bao gồm chính user** (own-scope luôn giữ).
- `is_team_scope_enabled()`: đọc Single (cache). Tắt ⇒ resolver trả rỗng.
- Giữ `CRM_MANAGER_ROLES` không đổi để không phá `Sales Manager`.

### 3.2 `get_crm_permission_query_conditions(user, doctype)`
Thứ tự: Administrator / `System Manager` / `Sales Manager` → `""` (không đổi) → `Sales User` → `_crm_scope()` hiện có **OR** (nếu user là Team Manager) `owner IN (scoped_users) OR <owner_field> IN (scoped_users)` → (nếu `member_peer_visibility = Team Read-only` và user là member) điều kiện đọc cùng team, chỉ cho `read` → còn lại `1=0`. Danh sách user được `frappe.db.escape` từng giá trị; danh sách rỗng ⇒ không thêm điều kiện (không sinh `IN ()`).

### 3.3 `has_crm_permission(doc, user, ptype)`
Giữ nhánh hiện tại; thêm trước khi `return False/shared`:
- Team Manager, `doc.owner` hoặc `doc.<owner_field>` ∈ `scoped_users`: `read`-type ⇒ `True`; `write` ⇒ `True` nếu `team_manager_can_write`; `delete` ⇒ `False` (giữ policy B01); `create` ⇒ `None`.
- Record mới chưa có `name`: không cấp scope team (chỉ own).
- Peer read-only: chỉ `ptype ∈ CRM_READ_SCOPED_TYPES`, tuyệt đối không `write`/`delete`.

### 3.4 `validate_crm_protected_fields`
Team Manager (không phải manager toàn cục) được đổi owner **chỉ** khi owner mới ∈ `scoped_users` và record hiện tại trong scope; ngược lại `frappe.PermissionError`. Tạo mới cho owner khác vẫn bị chặn trừ `allow_crm_owner_assignment` (giữ nguyên B23 routing).

### 3.5 Ma trận vai trò (nghiệm thu bắt buộc)

| Hành động | Administrator / System Manager | Sales Manager | **Team Manager** (Sales User + `team_role=Manager`) | Sales User (member / không team) | Guest / API principal |
| --- | --- | --- | --- | --- | --- |
| Đọc Lead/Contact/Company/Deal | Toàn bộ | Toàn bộ | Own + share + record của thành viên scope | Own + share + assigned conversation (+ peer read nếu bật 9.3) | `403` / `1=0` |
| Sửa record | Toàn bộ | Toàn bộ | Trong scope (nếu `team_manager_can_write`) | Own/share-write | `403` |
| Xoá customer master | Theo DocPerm | Theo DocPerm | **Không** | **Không** (`False`) | `403` |
| Đổi owner | Có | Có | Chỉ sang thành viên scope | Không | `403` |
| Report/KPI/Export/Drill-down | Toàn bộ | Toàn bộ | Cùng dataset đã scope | Chỉ own | `403` |
| Sales Target | CRUD | CRUD | Đọc target + tiến độ thành viên scope | Chỉ target của mình | `403` |
| Cấu hình Team/Region | CRUD | CRUD (9.2) | Chỉ xem team mình quản lý | Chỉ `get_my_team_scope` | `403` |

Team Manager **không** kế thừa quyền `Sales Manager` ở: phê duyệt merge (B11 `EXT-04`), cấu hình stage/rules/templates, Contact Center manager actions, xoá hàng loạt (`bulk_delete` giữ chỉ Admin/Sales Manager).

### 3.6 Tương tác module khác
- `duplicate_merge.py`: `scan_duplicates`/`preview_merge` phải dùng `frappe.get_list`/`has_permission` để không lộ cặp trùng ngoài scope; `approve/execute` giữ nguyên chỉ `Sales Manager`/`System Manager`.
- `bulk_actions.py` (`assign_owner`): Team Manager chỉ gán trong scope; `bulk_delete` giữ cấm.
- `data_transfer.py` export, `saved_views.py` (Shared view không rò record — dữ liệu vẫn qua hook), `tags.py`, `history.py`/`audit_log.py`: kiểm parity bằng test, không đổi code nếu đã dùng `get_list`/`has_permission`.

---

## 4. Tương thích ngược dữ liệu cũ

1. Mặc định `team_scope_enabled = 0` ⇒ mọi hook trả đúng kết quả cũ (regression bảo đảm bằng test).
2. Khi bật: user không thuộc team nào ⇒ phạm vi như cũ. Record có owner chưa thuộc team nào ⇒ chỉ owner/share/Sales Manager thấy (không ai "mất" quyền hiện có; Team Manager chỉ **được thêm** quyền).
3. Không thêm cột vào 4 DocType master; không patch dữ liệu; field/status/API route hiện có giữ nguyên.
4. Gỡ user khỏi team / disable team ⇒ chỉ thu hẹp quyền **thêm**, không đụng owner/share cũ; record vẫn giữ owner.
5. Đổi team của owner áp dụng ngay cho scope (scope động, không snapshot). Quotation/Order giữ snapshot giá/khách; chỉ quyền xem đổi.
6. User thuộc nhiều team ⇒ hợp (union) scope. Cache scope xoá khi `DoubleT Team` thay đổi (`on_update`/`on_trash` → `frappe.cache.delete_key`).

---

## 5. API (`doublet_crm/api/team_scope.py`) — mọi endpoint `frappe.whitelist()`, Guest `403`

| Endpoint | Quyền | Mô tả |
| --- | --- | --- |
| `get_team_scope_settings` / `save_team_scope_settings` | read: Manager; save: System Manager/Sales Manager | Công tắc & tuỳ chọn |
| `list_regions`, `save_region`, `delete_region` | read: Manager; ghi: Manager | Chặn xoá khi còn team tham chiếu |
| `list_teams`, `get_team`, `save_team`, `set_team_enabled`, `delete_team` | Manager; Team Manager chỉ `list/get` team mình | Trả `member_count`, `manager_names`, `region` |
| `list_team_candidates(search)` | Manager | User đủ điều kiện (enabled, System User, role CRM, loại Guest/integration), giới hạn 200 |
| `get_my_team_scope` | Mọi user đăng nhập (không Guest) | `{enabled, is_team_manager, teams, region_filters_available}`; dùng cho FE gating (chỉ UX) |
| `preview_user_scope(user)` | Manager | Dry-run: số record Lead/Contact/Company/Deal user đó đọc được (không trả dữ liệu) |

Quy ước: lỗi quyền dùng `frappe.PermissionError`; validate bằng `frappe.get_list`; không trả tên/label record ngoài quyền; không hard-code role ngoài hằng số `permissions.py`.

### 5.1 Bộ lọc Team/Region trên dữ liệu
- Tham số tuỳ chọn `team`, `region` cho `get_sales_performance`, `get_pipeline_analytics`, `get_sales_target_progress`, list API Lead/Deal/Contact/Company: resolver đổi thành tập `owner IN (...)` rồi **giao** với dataset đã scope (không bao giờ mở rộng quyền).
- `team`/`region` không tồn tại hoặc ngoài khả năng của caller ⇒ `PermissionError`/`ValidationError`, không trả rỗng im lặng. Team rỗng thành viên ⇒ kết quả rỗng có `unavailable` rõ ràng (unknown ≠ 0).

---

## 6. Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0 — đọc mục 0 + mục áp dụng khi implement)

| File đề xuất | Vai trò |
| --- | --- |
| `frontend/src/utils/teamScope.js` | Normalize payload, build filter, gating UX |
| `frontend/src/pages/TeamsSettingsView.vue` (`/settings/teams`) | Danh sách Team/Region, bật/tắt công tắc |
| `frontend/src/components/TeamModal.vue`, `RegionModal.vue` | Form (nền trắng đặc `bg-white` `z-50`, label, lỗi dưới field) |
| `frontend/src/components/TeamRegionFilterSelect.vue` | Select Team/Region dùng chung (searchable) |
| `router.js`, `AppSidebar.vue` | Route/menu, ẩn với Sales User (chỉ UX; backend là boundary) |
| Gắn filter | `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `SalesPerformanceReport.vue`, `SalesTargetsView.vue` (chỉ hiện với Manager/Team Manager) |

UI checklist: loading/empty/error state, Chrome 100% + `390px`, không overflow action, dd/mm/yyyy, thông báo "Bạn chỉ thấy dữ liệu trong phạm vi nhóm" cho Team Manager. Không thay UI song song cho nghiệp vụ đã có.

### 6.1 `doublet_crm/translations/vi.csv`
Format `"Source","Bản dịch",` (append, không trùng key). Dự kiến ~60 chuỗi, gồm tối thiểu: `Team`, `Teams`, `Region`, `Regions`, `Team Manager`, `Team Member`, `Parent Team`, `Include child teams`, `Team Scope`, `Enable Team Scope`, `Own Only`, `Team Read-only`, `Manage Teams`, `All Teams`, `All Regions`, `You can only see data within your team scope.`, `Team Scope is disabled.`, `User is already a member of this team.`, `Team hierarchy cannot contain a cycle.`, `Team has active members and cannot be deleted.`, `Region is used by a Team and cannot be deleted.`, `Only a CRM manager can change team structure.`, `You cannot assign records outside your team.`. Kiểm bằng `translation.test.mjs` (0 missing key).

---

## 7. Kế hoạch Acceptance & Focused Tests (chưa chạy — `NOT RUN`)

### 7.1 Acceptance (5)
1. **A1 — Cấu hình:** Manager tạo Region/Team/member; chặn trùng, vòng lặp, user không đủ điều kiện; Sales User/Guest `403`.
2. **A2 — Scope record:** Team Manager đọc/sửa record thành viên (list, detail, link-label); không xoá; không thấy record ngoài scope; Sales User A không thấy record Sales User B (khi `Own Only`).
3. **A3 — Parity:** cùng dataset cho list = export = Sales Performance/Pipeline/Sales Target = drill-down; filter `team`/`region` chỉ thu hẹp.
4. **A4 — Tương thích ngược:** công tắc tắt / user không team ⇒ kết quả giống baseline; Sales Manager vẫn toàn bộ.
5. **A5 — Giao dịch/merge:** đổi owner ngoài scope bị chặn; merge/bulk không lộ hoặc thao tác ngoài scope; retry/rollback an toàn.

### 7.2 Backend (`doublet_crm/test_team_scope.py`, site QA được phê duyệt `baseline-qa-*`/`qa-*`/`test-*`)
| Test | Kiểm tra |
| --- | --- |
| `test_schema_validation` | Trùng user, vòng lặp parent, user không đủ role, độ sâu > 5 |
| `test_flag_off_regression` | Công tắc tắt ⇒ query condition/`has_permission` bằng baseline cho 4 role |
| `test_team_manager_scope_query` | `get_list` 4 DocType; hai Sales khác team; Manager team cha thấy team con |
| `test_has_permission_matrix` | read/write/delete/create theo mục 3.5; delete luôn `False` |
| `test_owner_change_guard` | Đổi owner trong/ngoài scope |
| `test_report_target_parity` | `get_sales_performance`, `get_sales_target_progress`, export dùng cùng dataset; `team`/`region` filter |
| `test_guest_403` | Toàn bộ endpoint + `get_list` Guest |
| `test_api_rbac` | Matrix endpoint mục 5 cho Administrator, Sales Manager, Team Manager, 2 Sales User, Guest |
| `test_merge_bulk_scope` | `scan_duplicates`/`assign_owner` không vượt scope |

Regression bắt buộc có liên quan: `test_doublet_lead`, `test_doublet_deal`, `test_reports`, `test_sales_targets`, `test_duplicate_merge`, `test_b15_bulk_export`.

### 7.3 Frontend
`frontend/tests/teamScope.test.mjs` (normalize/filter/gating), `translation.test.mjs` (0 missing key). Python `py_compile` file mới. `vite build` chỉ khi đã có thay đổi FE và QA được phép.

### 7.4 Manual (người dùng chạy — `NOT RUN` cho đến khi có evidence)
Hai Sales User khác team + Team Manager + Sales Manager + Administrator + Guest: list/detail/export/KPI/target; Chrome 100% và `390px`.

---

## 8. Rủi ro & Gap còn lại

- Hiệu năng: điều kiện `IN (...)` lớn ⇒ giới hạn số thành viên scope (đề xuất ≤ 500) hoặc dùng subquery trên `tabDoubleT Team Member`; đo khi implement.
- Aggregate/export/realtime parity ngoài 4 DocType + Reports/Targets (Task, Conversation, Call Log, Appointment, realtime) giữ gap — ghi `docs/tracking/WORKFLOW_GAPS.md` ở FINALIZE.
- `Custom DocPerm` trên site có thể thay DocPerm mặc định; báo cáo riêng source vs site.
- Hook `permission_query_conditions` không áp cho `frappe.db.get_all`/SQL thô: rà các API mới/cũ dùng `get_all` trên 4 DocType (scoped fallback khi implement).

---

## 9. Quyết định cần duyệt trước khi IMPLEMENT (`SPEC_GAP`)

| # | Câu hỏi | Đề xuất mặc định |
| --- | --- | --- |
| 9.1 | Team suy ra từ owner + membership hay snapshot `team` lên record? | Suy ra động (không đổi schema master) |
| 9.2 | Có tạo Frappe Role riêng "Team Manager"? `Sales Manager` vẫn toàn cục? | Không tạo role; Team Manager = `team_role` trong Team; `Sales Manager` vẫn toàn cục |
| 9.3 | Sales User cùng team có thấy peer? | `Own Only` mặc định; `Team Read-only` tuỳ chọn |
| 9.4 | Team Manager sửa cấu trúc team? | Không (chỉ Sales Manager/System Manager) |
| 9.5 | Team Manager có write hay chỉ read? | Write trong scope, không delete (`team_manager_can_write`) |
| 9.6 | Xoá/disable Region/Team đang dùng? | Chặn xoá khi còn thành viên/team con; cho disable |
| 9.7 | Region có tự động gộp team (region manager)? | Không ở phiên bản này; Region chỉ dùng nhóm + lọc |

---

## 10. Thứ tự triển khai đề xuất & HANDOFF
Schema + settings → resolver + hook + owner guard → `team_scope.py` API → mở rộng reports/targets filter → FE settings + filter → `vi.csv` → focused tests → checkpoint → scoped diff (loại file dirty có sẵn ngoài scope) → dừng chờ review. Cập nhật `PERMISSIONS.md`, `PERMISSION_MODEL.md`, `FEATURE_STATUS.md`, `SPEC_GAPS.md` và `CROSS_MODULE_ACCEPTANCE.md` chỉ ở FINALIZE.
