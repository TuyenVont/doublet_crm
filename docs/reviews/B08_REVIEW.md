# Review & Handoff Record — Batch B08 (`EXT-17`, `EXT-29`)

- **Batch:** `B08` · Stage Playbook (`EXT-17`) & Auto-Task on Stage Change (`EXT-29`) (`EXT-18` Multi-pipeline out of scope)
- **Owner:** Tuyền
- **Branch:** `feat/b08-stage-playbook-autotask`
- **Baseline:** `origin/main` (`fcc28598b9709c092dc5c62b5a12886691398614`)
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b08-stage-playbook-autotask-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`)
- **Ngày cập nhật:** 16/12/2026

---

## 1. Graphify Evidence

- **Root (`graphify-out/graph.json`, 10,178 nodes, 21,852 links):** `USED` — truy vấn từ khóa `doublet_deal_stage`, `doublet_deal`, `doublet_task`, `kanban` → định vị `doublet_deal_stage.py`, `doublet_deal.py`, `doublet_task.py`, `kanban.py`, `permissions.py`; đối chiếu trực tiếp source. Không rebuild Graphify.
- **Frontend (`frontend/graphify-out/graph.json`, 3,298 nodes, 5,872 links):** `USED` — truy vấn từ khóa `DealDetailView`, `DoubleTDealInfoPanel`, `DoubleTDealKanban`, `DealsView`, `Tasks` → định vị `DealDetailView.vue`, `DoubleTDealInfoPanel.vue`, `DoubleTDealKanban.vue`, `DealsView.vue`, `router.js`; đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 2. Tóm tắt triển khai (`EXT-17`, `EXT-29`)

### Schema & Migration
- Tạo mới Child Table DocType `DoubleT Deal Stage Step` (`step_key`, `step_title`, `step_description`, `auto_create_task`, `default_priority`, `due_in_days`, `assignee_rule`, `specific_user`, `is_required`, `enabled`).
- Mở rộng additive `DoubleT Deal Stage`: `playbook_summary` (`Small Text`) và `playbook_steps` (`Table` → `DoubleT Deal Stage Step`); giữ nguyên DocPerm (`System Manager` CRUD, `Sales Manager`/`Sales User` read) và giữ nguyên cấu trúc cột Kanban.
- Mở rộng additive `DoubleT Task`: `playbook_stage` (`Link`), `playbook_step_key` (`Data`), `automation_key` (`Data`, `unique: 1`, `read_only: 1`, `no_copy: 1`), chuẩn hóa chuỗi rỗng về `None` và khóa sửa tay từ client.
- Tạo mới `DoubleT Stage Automation Log` (`deal`, `from_stage`, `to_stage`, `step_key`, `step_title`, `idempotency_key`, `status`, `task`, `actor`, `message`, `triggered_at`; DocPerm `System Manager` CRUD, `Sales Manager` read).

### Backend & RBAC
- `doublet_crm/api/stage_playbook.py`:
  - `evaluate_stage_auto_tasks`: kích hoạt từ `DoubleTDeal.after_insert` / `on_update` (cover mọi luồng đổi stage: Deal Detail, Info Panel, Kanban `update_deal_stage` / `update_order_for_single_card`, API/ORM).
  - Idempotency key `deal_stage_auto:{deal}:{stage}:{step_key}` (fallback SHA-256 khi > 140 ký tự) + bắt `UniqueValidationError`/`DuplicateEntryError` → không nhân đôi Task khi retry hoặc quay lại stage cũ.
  - `DoubleT Task.insert()` chạy dưới quyền thật của actor (không bypass); nếu thiếu quyền `create` `DoubleT Task`, vẫn cho đổi stage và ghi log `Skipped Permission`.
  - `_write_automation_log()` dùng `insert(ignore_permissions=True)` cho system audit trail để `Sales User` đổi stage không bị lỗi permission trên `DoubleT Stage Automation Log`.
  - `save_stage_playbook`: cho phép `Administrator` / `System Manager` / `Sales Manager` cập nhật hẹp `playbook_summary` và `playbook_steps` (`Sales User` / `Guest` bị chặn `403`).
  - `get_deal_playbook`, `create_playbook_task`, `toggle_playbook_step`, `list_stage_playbooks`: kiểm quyền authenticated + `DoubleT Deal` read + `DoubleT Task` read/create/write (`tasks_restricted` khi thiếu quyền đọc Task).

### Frontend (`UI_DESIGN_STANDARD.md` v1.0) & i18n
- Quy chuẩn áp dụng: `NAV-01`, `NAV-05`, `NAV-06`, `BTN-01/02/03`, `FORM-01/03`, `DETAIL-01/02`, `ERR-01`, `DATA-01`, `RES-01/02`, `A11Y-01/02`.
- `frontend/src/utils/stagePlaybook.js`: pure helpers chuẩn hóa slug, validate step, tính progress, badge priority/log status.
- `frontend/src/components/Deal/DealPlaybookSection.vue` (gắn trong `DoubleTDealInfoPanel.vue`): checklist bước theo Stage hiện tại, progress bar (`tabular-nums`), toggle hoàn thành / `+ Create Task`, tự refresh khi đổi Stage, xử lý loading/empty/restricted/error + Retry.
- `frontend/src/pages/StagePlaybooksView.vue` (route `/settings/stage-playbooks`, nút mở từ header `DealsView.vue` cho Manager): cấu hình Playbook từng Stage và xem **Auto-Task Execution Logs**.
- `doublet_crm/translations/vi.csv`: bổ sung 48 chuỗi tiếng Việt cho B08.

---

## 3. Verification Matrix (`baseline-qa-v2.localhost`)

| Hạng mục | Command / Scope | Kết quả |
|---|---|---|
| QA Backup & Migrate | `bench --site baseline-qa-v2.localhost backup && bench --site baseline-qa-v2.localhost migrate` (`PYTHONPATH=/workspace/worktrees/b08-stage-playbook-autotask`, backup `20261216_083911`) | **PASS** |
| Backend Focused (`B08`) | `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_stage_playbook` | **PASS 6/6** |
| Backend Regression | `test_doublet_deal` (**29/29**), `test_doublet_deal_kanban` (**14/14**), `test_doublet_deal_contacts` (**4/4**), `test_doublet_task` (**18/18**) | **PASS 65/65** |
| Frontend Focused + i18n | `node --test frontend/tests/stagePlaybook.test.mjs frontend/tests/dealContacts.test.mjs frontend/tests/translation.test.mjs` | **PASS 13/13** |
| Production Build | `vite build --base=/assets/doublet_crm/frontend/` (2526 modules, `56.73s`; đã gỡ symlink `node_modules`) | **PASS** |
| Manual Browser QA | Chrome zoom `100%` (`1440×900`, `1366×768`) & `390×844` | **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`) |

---

## 4. Hướng dẫn Manual Browser QA (cho Tuyền)

1. **Manager cấu hình Stage Playbook (`/doublet-crm/settings/stage-playbooks`):**
   - Đăng nhập `Sales Manager` hoặc `Administrator`, bấm nút **Stage Playbooks** trên header `Deals`.
   - Chọn 2 Stage (VD: `Qualification` và `Proposal`), thêm 2–3 bước (ít nhất 1 bước bật `Auto-create Task on stage entry`), bấm **Save Playbook**.
   - Kiểm tra Kanban Deals vẫn giữ nguyên cột và thứ tự Stage.
2. **Sales đổi Stage & kiểm tra Auto-Task + Playbook Checklist:**
   - Mở một Deal ở `Deals` (Kanban drag-and-drop hoặc trong `DealDetailView`), chuyển sang Stage vừa cấu hình.
   - Kiểm tra card **Stage Playbook** ở Right Sidebar tự cập nhật, Task tự động xuất hiện với trạng thái `Todo` (cả trong Playbook và tab **Activities / Tasks**).
   - Tick hoàn thành bước thủ công hoặc bấm `+ Create Task` → xác nhận cập nhật đúng `DoubleT Task` và progress bar.
   - Quay lại Manager `/settings/stage-playbooks` xem bảng **Auto-Task Execution Logs** có bản ghi `Created` (và `Skipped Duplicate` nếu đổi đi rồi đổi lại Stage đó).
3. **RBAC & Responsive:**
   - Đăng nhập `Sales User`: không thấy nút sửa ở `/settings/stage-playbooks` (chỉ xem read-only); gọi `save_stage_playbook` bị `403`.
   - Kiểm tra ở Chrome zoom `100%` và `390×844` không tràn ngang, nút không bị cắt.

---

## 5. Scoped Diff

- File diff: `/tmp/b08-stage-playbook-autotask-review.diff` (xuất qua `scripts/agent/export-review-diff.py`).
- Đã loại trừ: `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`, `graphify-out/**`, `frontend/graphify-out/**` và các file CRLF-only có sẵn ngoài scope.
