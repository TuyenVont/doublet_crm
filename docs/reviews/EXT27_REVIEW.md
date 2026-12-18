# Review Record — Cụm 2C · Team / Region Scope (`EXT-27`)

- **Batch / Luồng:** `Cụm 2C · Team / Region Scope` (`EXT-27`, Batch `B11`)
- **Owner:** Tuyền | **Branch:** `feat/cum2c-team-region-scope`
- **Baseline:** `origin/main` (worktree HEAD `f815fa5`)
- **Spec:** [EXT27_TEAM_REGION_SCOPE_SPEC.md](../specs/EXT27_TEAM_REGION_SCOPE_SPEC.md)
- **Trạng thái:** `FINALIZED` (Đã duyệt scoped diff + vá 4 điểm: 1 P0, 1 P1, 2 P2; Frontend **10/10 PASS**, Python `py_compile` **PASS**; Backend `bench migrate` / `run-tests` (`doublet_crm.test_team_scope`) / `vite build` / Manual Browser QA: **NOT RUN — approved deferral** sang đợt QA1/QA4)

## 1. Phạm vi đã triển khai
- **Schema & Patch:**
  - Tạo 4 DocType additive: `DoubleT Region`, `DoubleT Team`, `DoubleT Team Member` (`istable=1`), `DoubleT Team Scope Settings` (`issingle=1`, mặc định `team_scope_enabled = 0`, `team_manager_can_write = 1`, `member_peer_visibility = "Own Only"`).
  - Thêm patch `doublet_crm.patches.seed_team_scope_settings` vào `doublet_crm/patches.txt`.
  - Không sửa schema `DoubleT Lead`, `DoubleT Contact`, `DoubleT Company`, `DoubleT Deal`.
- **Backend (`permissions.py`, `team_scope.py`, `reports.py`, `sales_targets.py`, `bulk_actions.py`):**
  - Resolver `get_team_scope_settings`, `is_team_scope_enabled`, `get_team_scope`, `resolve_team_region_users` dùng `frappe.db.table_exists` + `frappe.get_all` / `frappe.db.get_single_value` (không gọi `frappe.get_list`).
  - Xóa cả `frappe.local` lẫn Redis cache (`clear_team_scope_cache`) khi `DoubleT Team` / `DoubleT Region` / `DoubleT Team Scope Settings` thay đổi (`on_update` / `on_trash`).
  - `get_crm_permission_query_conditions`, `has_crm_permission`, `validate_crm_protected_fields` giữ nguyên nhánh `team_scope_enabled = 0`, giữ `allow_crm_owner_assignment`, giới hạn `Team Read-only` chỉ mở `CRM_READ_SCOPED_TYPES`, giữ `delete = False` và cấm `bulk_delete` / duyệt merge với Team Manager.
  - `doublet_crm/api/team_scope.py`: đủ endpoint cấu hình, CRUD Region/Team, `list_team_candidates`, `get_my_team_scope`, `preview_user_scope`, `resolve_team_region_filter_owners`, `get_team_region_filter_owners` (Guest `403`, Sales User `403` cho cấu hình/lọc).
  - `reports.py` (`get_sales_performance`, `get_pipeline_analytics`) & `sales_targets.py` (`sales_target_permission_query`, `sales_target_has_permission`, `get_sales_targets`, `get_sales_target_progress`): giao bộ lọc `team`/`region` với scope caller, team rỗng trả tập rỗng.
  - `bulk_actions.py`: cho phép Team Manager `assign_owner` trong `scoped_users` trên Lead/Deal; giữ cấm `bulk_delete`.
- **Frontend & i18n:**
  - `utils/teamScope.js`, `pages/TeamsSettingsView.vue` (`/settings/teams`), `components/Settings/TeamModal.vue`, `RegionModal.vue`, `components/Common/TeamRegionFilterSelect.vue`.
  - Tích hợp `router.js`, `AppSidebar.vue`, `SalesTargetsView.vue`, `SalesPerformanceReport.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`.
  - `doublet_crm/translations/vi.csv`: bổ sung 68 chuỗi tiếng Việt.

## 2. Verification & Bằng chứng
- **Frontend focused + regression + i18n** (`node --test frontend/tests/teamScope.test.mjs frontend/tests/translation.test.mjs frontend/tests/salesTargets.test.mjs`): **10/10 PASS** (`teamScope` 3/3 gồm case object `{ label, full_name }`, `salesTargets` 3/3, `translation` 4/4 — 0 missing keys trong `vi.csv`).
- **Python syntax** (`python -m py_compile` trên các file Python mới/sửa, gồm `report_tools.py` & `bulk_actions.py` sau vá): **PASS** (`PY_EXIT=0`).
- **Backend `bench migrate` / `run-tests` (`doublet_crm.test_team_scope`) / `vite build` / Manual Browser QA:** **NOT RUN** (**approved deferral** sang đợt kiểm chứng gộp QA1/QA4).

## 3. Các điểm đã vá sau review diff
1. **P0 — `teamScope.js`, 4 composable & `teamScope.test.mjs`:** cập nhật `filterRecordsByAllowedOwners()` trích xuất owner ID an toàn từ object `{ label, full_name }` qua `extractOwnerId()`, bổ sung raw `owner` vào `useDoubleTLeads.js`, `useDoubleTDeals.js`, `useDoubleTContacts.js` (kèm `'owner'` trong `fields`), `useDoubleTCompanies.js`, và thêm unit test case object shape.
2. **P1 — `doublet_crm/report_tools.py`:** bổ sung `"team"` và `"region"` vào `REPORTS["sales-performance"]["filters"]` và `REPORTS["pipeline-analytics"]["filters"]` để `export_report`, `export_report_xlsx`, `save_filter` không ném `Unsupported report filter`.
3. **P2 — `doublet_crm/api/bulk_actions.py`:** kiểm tra thêm `get_team_scope_settings().get("team_manager_can_write")` cho nhánh `is_team_manager` khi `assign_owner`.
4. **P2 — `frontend/src/pages/LeadsView.vue`:** xóa `selectedTeam.value = ''` và `selectedRegion.value = ''` trong `clearSavedView()`.

## 4. Ngoại lệ & Loại trừ diff
- Không sửa `apps/frappe/`, không dùng `crm.api.*`, không rebuild Graphify, không tự commit/push/merge.
- Giữ nguyên 8 file dirty có sẵn ngoài scope: `doublet_task/__init__.py`, `DealsListView.vue`, `UserDropdown.vue`, `ViewBreadcrumbs.vue`, `CompanyDetailView.vue`, `utils/index.js`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`.
- Loại trừ tuyệt đối `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`, `graphify-out/**`, `frontend/graphify-out/**`.
