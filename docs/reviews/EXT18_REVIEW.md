# EXT-18 Review & Handoff Record (Cụm 2B · Multi-Pipeline)

- **Batch / Luồng:** `Cụm 2B · Multi-Pipeline` (`EXT-18`, Batch `B08`)
- **Owner:** Tuyền
- **Branch:** `feat/cum2b-multi-pipeline`
- **Baseline:** `origin/main` (`0e50e835051408295eb901536e679db6f150b124`, sau Cụm 2A)
- **Spec:** [EXT18_MULTI_PIPELINE_SPEC.md](../specs/EXT18_MULTI_PIPELINE_SPEC.md)
- **Trạng thái:** `FINALIZED` (FE **27/27 PASS**, Python `py_compile` **PASS**; Backend `bench migrate` / `run-tests` / `vite build` và Manual Browser QA: **NOT RUN — approved deferral** kiểm chứng gộp khi đồng bộ `main` / QA1–QA4)
- **Ngày cập nhật:** 18/12/2026

---

## 1. Graphify Evidence

- **Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`):** `USED` — truy vấn `doublet_deal_stage`, `doublet_deal`, `kanban.py`, `reports.py`, `stage_aging` → định vị `doublet_deal_stage.py`, `doublet_deal.py`, `kanban.py`, `reports.py`, `report_tools.py`, `stage_aging.py`. Không rebuild Graphify.
- **Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`):** `USED` — truy vấn `DealsView`, `DoubleTDealKanban`, `DealDetailView`, `useDoubleTDeals` → định vị `DealsView.vue`, `DoubleTDealKanban.vue`, `DealDetailView.vue`, `useDoubleTDeals.js`, `dealFilters.js`, `router.js`. Không rebuild Graphify.
- **Fallback có giới hạn (file mới hơn snapshot):** đối chiếu trực tiếp `doublet_deal_stage.json`, `doublet_deal.json`, `stage_playbook.py`, `stage_rules.py`, `recurring_deals.py`, `bulk_actions.py`, `saved_views.py`, `data_transfer.py`, `doublet_lead.py`, `StagePlaybooksView.vue`, `DealCreateView.vue`, `DealCreateModal.vue`, `DealRenewalSection.vue`, `PipelineAnalyticsReport.vue`.

---

## 2. Tóm tắt triển khai (`EXT-18`)

### Schema, Migration & Integrity
- Tạo mới DocType `DoubleT Pipeline` (`doublet_pipeline.json`, `doublet_pipeline.py`): `pipeline_name`, `pipeline_code` (tự sinh slug ASCII an toàn tiếng Việt `đ`/`Đ` → `d`/`D`, NFKD), `description`, `is_default`, `enabled`, `sort_order`; DocPerm: `System Manager` CRUD, `Sales Manager` CRUD, `Sales User` read.
- Mở rộng additive `DoubleT Deal Stage`: thêm `pipeline` (`Link → DoubleT Pipeline`), gỡ `"autoname": "field:stage_name"` và `"unique": 1` ở `stage_name` để `DoubleTDealStage.autoname()` giữ nguyên `name` cho Default Pipeline và sinh `{pipeline_code} - {stage_name}` cho Pipeline khác; chặn trùng `(pipeline, lower(trim(stage_name)))` và chặn đổi `pipeline` khi đã có Deal sử dụng.
- Mở rộng additive `DoubleT Deal`: thêm `pipeline` (`Link → DoubleT Pipeline`), `DoubleTDeal.validate()` tự suy luận `pipeline` từ `stage` (tương thích ngược) và chặn cứng (`ValidationError`) khi gán/chuyển sang Stage thuộc Pipeline khác sai quy trình; đồng thời khóa `renewal_target_stage` phải cùng `pipeline`.
- Patch idempotent `doublet_crm/patches/backfill_default_pipeline.py` (đăng ký trong `patches.txt`): tạo/bảo toàn `Default Sales Pipeline` (`pipeline_code="default"`), backfill `pipeline` cho toàn bộ Stage & Deal cũ.
- `doublet_crm/kanban.py`: phạm vi hóa `sync_deal_kanban_board` & `validate_deal_kanban_board` theo Default Pipeline.

### Backend APIs & Tương thích liên module
- `doublet_crm/api/pipelines.py`: `list_pipelines`, `save_pipeline`, `delete_pipeline`, `save_pipeline_stage`, `change_deal_pipeline` (chuyển Pipeline + Stage nguyên tử, tái sử dụng `apply_stage_field_values` của `EXT-16`, enforce `LOST` `lost_reason` và kích hoạt `B08` Auto-Task idempotent). RBAC 4 vai trò + Guest `403`.
- Cập nhật tương thích liên module:
  - `stage_playbook.py` (`list_stage_playbooks(pipeline=None)`), `stage_rules.py` (`get_stage_required_fields(..., pipeline=None)`, `check_deal_stage_requirements(..., target_pipeline=None)`).
  - `recurring_deals.py` (kế thừa `pipeline` khi sinh Renewal Deal, lọc `open_stages` & `_resolve_target_stage` theo `source_deal.pipeline`).
  - `bulk_actions.py` (`get_bulk_action_options(doctype, pipeline=None)`).
  - `saved_views.py` (`"pipeline"` trong `FILTER_ALLOWLIST["DoubleT Deal"]`).
  - `data_transfer.py` (`"pipeline"` trong `EXPORT_COLUMNS["DoubleT Deal"]` và `EXPORT_FILTER_ALLOWLIST["DoubleT Deal"]`).
  - `doublet_lead.py` (`convert_lead(..., pipeline=None)`).
  - `reports.py` & `report_tools.py` (`get_pipeline_analytics(..., pipeline=None)` + `pipelines` metadata + export filter `pipeline`).

### Frontend (`UI_DESIGN_STANDARD.md` v1.0) & i18n
- `frontend/src/utils/pipelines.js`, `frontend/src/utils/dealFilters.js`, `frontend/src/composables/useDoubleTDeals.js`.
- `frontend/src/pages/DealsView.vue`: Pipeline Selector trước Stage Filter, Kanban bám 1 Pipeline (mặc định Default Pipeline), List cho phép `All Pipelines` hoặc 1 Pipeline, đồng bộ `ListExportMenu`, `SavedViewSelector`, `BulkActionBar`, nút `+` Kanban truyền `initialPipeline`/`initialStage`.
- `frontend/src/components/Modals/DealCreateModal.vue` & `frontend/src/pages/DealCreateView.vue`: chọn `Pipeline *` + lọc `Stage *` theo Pipeline.
- `frontend/src/components/Deal/ChangePipelineModal.vue` & `frontend/src/pages/DealDetailView.vue`: hiển thị Pipeline badge, lọc Stage dropdown theo `deal.pipeline`, modal Đổi quy trình (`bg-white` `#ffffff` `z-[100]`) luôn hiển thị ô `lost_reason` khi `target_stage.stage_type === 'LOST'` và validate `EXT-16`.
- `frontend/src/pages/StagePlaybooksView.vue`: Pipeline Switcher + modal New/Edit Pipeline & Add Stage (chỉ Manager).
- `frontend/src/components/Reports/PipelineAnalyticsReport.vue`: dropdown lọc Pipeline + gắn badge Pipeline khi xem All Pipelines.
- `doublet_crm/translations/vi.csv`: bổ sung 27 chuỗi tiếng Việt cho `EXT-18`.

---

## 3. Verification Matrix

| Hạng mục | Command / Scope | Kết quả |
| --- | --- | --- |
| Frontend Focused + Regression + i18n | `node --test frontend/tests/pipelines.test.mjs frontend/tests/savedViews.test.mjs frontend/tests/stagePlaybook.test.mjs frontend/tests/stageRules.test.mjs frontend/tests/recurringDeal.test.mjs frontend/tests/b15BulkExport.test.mjs frontend/tests/translation.test.mjs` | **PASS 27/27** |
| Python Syntax | `python -m py_compile ...` (16 files Python mới/sửa) | **PASS** |
| Backend Backup, Migrate, Tests & Build | `bench --site baseline-qa-v2.localhost migrate`, `run-tests`, `vite build` | **NOT RUN** (**approved deferral** — chưa chạy trên QA site do ưu tiên tiến độ, kiểm chứng gộp khi đồng bộ `main` / QA1–QA4) |
| Manual Browser QA | Chrome zoom `100%` (`1440×900`, `1366×768`) & `390×844` | **NOT RUN** (**approved deferral** — kiểm chứng gộp khi đồng bộ `main` / QA1–QA4) |

---

## 4. Lệnh chạy tiếp trên WSL (`baseline-qa-v2.localhost`)

```bash
# 1. Backup & Migrate (chạy patch backfill_default_pipeline)
bench --site baseline-qa-v2.localhost backup
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost migrate

# 2. Backend focused + regression tests
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_pipelines
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal_kanban
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_stage_playbook
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_stage_rules
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_recurring_deals
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_b15_bulk_export
PYTHONPATH=/workspace/worktrees/cum2b-multi-pipeline bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_reports

# 3. Frontend production build
cd frontend && npx vite build --base=/assets/doublet_crm/frontend/
```

---

## 5. Scoped Diff

- File diff: `ext18-multi-pipeline-review-v2.diff` (xuất qua `scripts/agent/export-review-diff.py`).
- Loại trừ: 8 file dirty có sẵn ngoài scope (`doublet_task/__init__.py`, `DealsListView.vue`, `UserDropdown.vue`, `ViewBreadcrumbs.vue`, `CompanyDetailView.vue`, `utils/index.js`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`), generated frontend assets và Graphify.
