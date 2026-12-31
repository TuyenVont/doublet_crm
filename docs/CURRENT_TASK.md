# CURRENT_TASK — Worktree `gvhd-marketing-tracking-direct-order`

- **Batch / Luồng:** `GVHD-2312` · Marketing Tracking (UTM / Cost / Lifecycle) + Direct Deal-to-Order & Auto Price List
- **Owner:** Tuyền
- **Branch:** `feat/gvhd-marketing-tracking-direct-order`
- **Baseline:** `origin/main` (`b48e84a`)
- **Cập nhật gần nhất:** 23/12/2026
- **Trạng thái:** `HANDOFF / READY FOR REVIEW` (`IMPLEMENT` hoàn tất; Backend **145/145 PASS**, Frontend **18/18 PASS**, Backup + `bench migrate` + patch idempotency **PASS** trên `baseline-qa-v2.localhost`, `vite build` **PASS**; Manual Browser QA **NOT RUN**)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` đối chiếu trực tiếp các file mới hơn snapshot. Không rebuild Graphify.
- **Tài liệu đặc tả, Contract & Review:**
  - [GVHD_2312_MARKETING_DIRECT_ORDER_SPEC.md](specs/GVHD_2312_MARKETING_DIRECT_ORDER_SPEC.md)
  - [MARKETING_ATTRIBUTION_CONTRACT.md](features/reports/MARKETING_ATTRIBUTION_CONTRACT.md) (contract API `doublet_crm/api/marketing.py` để Thư nối UI Reports sáng 24/12, không đụng `reports.py`)
  - [GVHD_2312_REVIEW.md](reviews/GVHD_2312_REVIEW.md)
- **Verification:**
  - Backup (`20261223_122632`, `529.5KiB`) + `bench migrate` + idempotency 2 lượt `backfill_marketing_attribution` (`0` thay đổi cả 2 lượt) trên `baseline-qa-v2.localhost`: **PASS**.
  - Backend focused + regression (**145/145 PASS**): `test_marketing_attribution` **6/6**, `test_direct_deal_order` **2/2**, `test_doublet_order` **21/21**, `test_pricing` **15/15**, `test_doublet_lead` **21/21**, `test_doublet_deal` **29/29**, `test_doublet_quotation` **27/27**, `test_woocommerce` **24/24**.
  - Frontend focused + i18n (**18/18 PASS**): `marketingAttribution.test.mjs`, `directDealOrder.test.mjs`, `translation.test.mjs`, `dealContext.test.mjs`.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2,591 modules`, `1m 2s`).
  - Manual Browser QA: **NOT RUN**.
  - **Quick Polish (3 UI Gaps, 23/12/2026):** thêm `SegmentPriceListsModal.vue` + nút trên `PriceListsView.vue` (API hẹp `get/update_segment_price_list_settings` RBAC chặt), đồng bộ auto Price List hint trên `QuotationForm.vue`, thêm nhãn `Campaign` permission-safe trên `OrderForm.vue`, +8 key `vi.csv`. Re-test: `test_pricing` **15/15**, `test_direct_deal_order` **3/3**, FE (`directDealOrder` 5/5, `marketingAttribution` 4/4, `translation` 5/5), `vite build` **2,592 modules PASS**.
- **Bước kế tiếp:** Chờ review scoped diff `gvhd-2312-review.diff` và manual browser QA trước khi `FINALIZE`.

---

# CURRENT_TASK — Branch `fix/qa01-final-regression-green`

- **Batch / Luồng:** `QA-01` · Chốt xanh 100% hồi quy BE/FE & Migrate Team (#87)
- **Owner:** Thư | **Branch:** `fix/qa01-final-regression-green` | **Baseline (`origin/main` sau PR #89):** `72c035fab87630149585c7c360b39778ccc3ee06`
- **Cập nhật gần nhất:** 19/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (xem chi tiết tại [QA1_QA4_THU_HANDOFF.md](reviews/QA1_QA4_THU_HANDOFF.md))
- **Graphify:** `USED` (`graphify-out/graph.json`: truy vấn `convert_lead` & `DoubleTContact` xác nhận callers `test_doublet_lead.py`, `test_dashboard.py`) + `REUSED` định vị `test_reports.py`, `reports.py` và 4 file test FE từ `QA1_QA4_THU_HANDOFF.md`. Không rebuild Graphify.
- **Migrate DB `doublet.localhost`:** `bench --site doublet.localhost migrate` **PASS** (`tabDoubleT Region`, `tabDoubleT Team`, `tabDoubleT Team Member` + Single DocType `DoubleT Team Scope Settings` trong `tabSingles`). *(Ghi nhận ngoài phạm vi PR cho Tuyền: `test_team_scope` fail 3/6 vì `permissions.py:62` gọi `frappe.db.table_exists("DoubleT Team Scope Settings")` trên Single DocType.)*
- **Backend Regression (`doublet.localhost`):**
  - `doublet_crm.test_reports` **56/56 PASS** (`0.366s`); `test_zalo_inbox` **15/15 PASS** (`6.642s`, với `enable_auto_reply=0`, `enable_auto_assignment=0`, đã khôi phục `=1` và xác nhận lại bằng `get_singles_dict`); `test_b15_bulk_export` **5/5**; `test_b10_audit_log` **6/6**; `test_reports_b14` **3/3**; `test_contact_center_b17` **6/6**; `test_contact_center_b18b` **4/4**; `test_ui_boot` **3/3**; `test_doublet_lead` **21/21**; `test_contact_companies` **4/4**.
- **Frontend Regression (`verify.sh frontend-all`):** **247/247 PASS (54/54 files, 0 fail, `8.171s`)**; `dealsResource.test.mjs` **1/1 PASS** (đã mock `list_pipelines`).
- **Build & Site:** `yarn build` (`2,586` modules, `1m 17s`) + `clear-cache` + `clear-website-cache` **PASS**; SHA-256 `4167909d...0ad6ae`; `HTTP 301 → 200` trên `/doublet-crm`.
- **Manual Browser QA (Desktop `100%` + Mobile `360×800`):** `NOT RUN`.

---

# CURRENT_TASK — Branch `docs/qa1-qa4-thu-handover`

- **Batch / Luồng:** `Chốt bàn giao Bước 2` (`QA-01` Hồi quy E2E & Ma trận phân quyền 4 mức + `QA-04` Bảng 32 FR & Đo chỉ số `SM-01`, `SM-02`, `SM-03`, `SM-05`)
- **Owner:** Thư | **Branch:** `docs/qa1-qa4-thu-handover` | **Baseline (`origin/main` sau PR #88):** `50d85f66ac14b0d6de2beaa49eb674073d4ec53b`
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Docs-only — không sửa code tính năng; xem chi tiết tại [QA1_QA4_THU_HANDOFF.md](reviews/QA1_QA4_THU_HANDOFF.md))
- **Graphify:** `NOT REQUIRED` (nhiệm vụ `VERIFY + MEASURE + DOCS-ONLY`, toàn bộ file test/API/DB xác minh trực tiếp trên `BASE_SHA` `50d85f66`; không rebuild Graphify).
- **Kết quả `QA-01` trên `doublet.localhost` (`50d85f66`):**
  - **Backend (23 modules):** **21/23 modules PASS 100%** khi bật `auto_reply=0` cho nhóm Inbox/Quotation (`test_contact_center_b17` **6/6**, `test_contact_center_b18b` **4/4**, `test_zalo_realtime` **3/3**, `test_message_templates` **4/4**, `test_notifications` **2/2**, `test_dashboard` **8/8**, `test_activity_reports` **9/9**, `test_smart_insights` **31/31**, `test_reports_b14` **3/3**, `test_b15_bulk_export` **5/5**, `test_b10_audit_log` **6/6**, `test_history` **12/12**, `test_ui_boot` **3/3**, `test_users_assignments` **4/4**, `test_n8n` **15/15**, `test_contact_center_calls` **22/22**, `test_doublet_call_log` **9/9**, `test_callback_task_permissions` **4/4**, `test_doublet_call_ai_summary` **17/17**, `test_email_inbox` **16/16** khi `auto_reply=0` / 13/16 khi `=1`, `test_quotation_email` **10/10** khi `auto_reply=0` / 9/10 khi `=1`); `test_zalo_inbox` **14/15** khi `auto_reply=0` / 2/15 khi `=1` (1 lỗi cross-module `EXT-01` của Tuyền); `test_reports` **54/56** (2 lỗi pre-existing PR #86/#87). Đã khôi phục nguyên trạng `enable_auto_reply=1` & `enable_auto_assignment=1` trên `doublet.localhost`.
  - **Frontend (`verify.sh frontend-all`):** **243/247 PASS** trên 54 files (51/54 files PASS; 4 fail pre-existing tại `pipelineAnalytics.test.mjs`, `customerLifecycle.test.mjs`, `dealContext.test.mjs`).
  - **Build & Site:** `yarn build` (`2,586` modules, `2m 29s`) **PASS**; `doublet_crm.html` SHA-256 `4167909d...0ad6ae` khớp `index.html`; `HTTP 301 → 200` trên `/doublet-crm`.
  - **Ma trận RBAC 4 mức + Guest:** Guest HTTP `403` **30/30 PASS**; Admin / Sales Manager / Sales User 1 vs Sales User 2 **PASS 100%** cho Zalo/Email Inbox, Queue/SLA/CSAT, `@mention`, Calls, Dashboard & 8 Reports, Scheduled Reports, Bulk Actions (`Sales User 403`), Export 360° PDF/Excel, Field Audit Log.
- **Kết quả `QA-04` (`BASE_SHA` `50d85f66`):**
  - Hoàn thiện bảng đối chiếu **32 FR** (tách rõ **Thư / Tuyền / Chung**, **LIVE / MOCK / CODE**, `R2-01`/`EXT-19` Zalo LIVE = `BLOCKED`, `CC-09` = `Future Scope`).
  - **`SM-05` (DB vs API parity):** **216/216 (100% khớp)** across `Administrator`, `Sales Manager`, `Sales User 1`, `Sales User 2` trên Dashboard + 8 Reports + Smart Insights + MoM.
  - **`SM-01` / `SM-02` / `SM-03`:** Email DB `5/5` (`100%`) unique `message_id` & linked Lead; Zalo MOCK demo `7/7` (`28/28` tin nhắn dedupe `100%`, `6/6` hội thoại đã định danh khớp đúng Lead); Contact/Company/Deal 360° `complete=True` (`14/14` luồng truy xuất đủ); ghi rõ phần chờ Tuyền ghép thêm dữ liệu CRM/Sales/Woo (`B11`/`B12`).
- **Open Findings cho Tuyền:** (1) `test_reports.py:131,367` (`team_filter.supported`); (2) `test_reports.py:347` (`has_permission` mock thiếu lượt cho `DoubleT Pipeline`); (3) `doublet_contact.py:117` × `doublet_lead.py:467` (`PermissionError` khi Sales User convert tạo Company mới); (4) 4 stale frontend test assertions; (5) 4 bảng `DoubleT Team*` PR #87 chưa migrate trên `doublet.localhost`.

---

# CURRENT_TASK — Branch `fix/ux02-r206-handover-polish`

- **Batch / Luồng:** `Chốt bàn giao Bước 1` (`UX-02` Việt hóa & UI 360px Contact Center / Reports / Currency Modal + `R2-06` Rà soát Log / Retry / Idempotency kênh Email & Zalo)
- **Owner:** Thư | **Branch:** `fix/ux02-r206-handover-polish` | **Baseline:** `origin/main` (`b39a846`)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Frontend focused + regression **85/85 PASS** trên 18 file test, `translation.test.mjs` **5/5 PASS** / 0 missing keys toàn `frontend/src/`; Backend `test_reports_b14` **3/3**, `test_zalo_realtime` **3/3**, `test_contact_center_b17` **6/6**, `test_contact_center_b18b` **4/4**, `test_activity_reports` **9/9**, `test_b15_bulk_export` **5/5**, `test_b10_audit_log` **6/6**, `test_ui_boot` **3/3 PASS** trên `doublet.localhost`; `yarn build` 2.586 modules `1m 15s` + `clear-cache` + `clear-website-cache` **PASS**; Manual Browser QA Chrome `100%` & `360×800` **NOT RUN**)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`: định vị `zalo_oa.py`, `quotation_email.py`, `test_quotation_email.py`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`: định vị `ZaloInbox.vue`, `ReportsPage.vue`, `reportsHub.test.mjs`); `FALLBACK` đối chiếu trực tiếp source cho các file mới hơn snapshot (`CurrencySettingsModal.vue`, `email_inbox.py`, `email_inbound.py`, `scheduled_reports.py`, `useZaloRealtime.js`, `AuditLogPanel.vue`, `BulkActionBar.vue`, `ProfileExportMenu.vue`, 6 màn hình Reports). Không rebuild Graphify.
- **Phần A (`UX-02`):**
  - **Việt hóa & định dạng `dd/mm/yyyy`:** rà soát toàn bộ Contact Center, Dashboard, 8 Reports (`SalesPerformanceReport.vue`, `PipelineAnalyticsReport.vue`, `QuotationOrderReport.vue`, `CustomerJourneyReport.vue`, `ActivityContactCenterReport.vue`, `SmartInsightsReport.vue`, `PeriodComparisonReport.vue`, `ContactCenterFrtCsatReport.vue`, `ScheduledReportsPanel.vue`), `ReportActions.vue`, `ReportsPage.vue`, `BulkActionBar.vue`, `ProfileExportMenu.vue`, `AuditLogPanel.vue`, `CurrencySettingsModal.vue`. Bọc `__()` cho `MetricCard`/`ReportTable`/`SourceSection`/`RiskTable`/`Th`, sửa 4 lỗi gọi `.replace()` trước `__()`, chuẩn hóa `dd/mm/yyyy` / `dd/mm/yyyy HH:mm` trên `Dashboard.vue`, `EmailInbox.vue`, `ZaloInbox.vue`, `ZaloRecordChat.vue`, `ConversationCsatSection.vue`, `CallLogDetails.vue`, `contactCenterCalls.js` và 6 Reports. Bổ sung **195 chuỗi mới** (0 trùng lặp, 0 missing keys toàn `frontend/src/`) vào `doublet_crm/translations/vi.csv` và mở rộng `frontend/tests/translation.test.mjs`.
  - **`CurrencySettingsModal.vue` & Responsive `360×800`:** chuyển `CurrencySettingsModal.vue` sang hộp thoại nền trắng đặc (`bg-white`, `#ffffff`, `z-50`), nút `Close` / `Save` tương phản cao (`#111827` / `#ffffff`), layout thẻ xếp dọc `< 640px` (`sm:hidden`) + bảng `overflow-x-auto` (`sm+`) không tràn ngang `360×800`; bổ sung responsive `w-full sm:w-auto` cho ô tìm kiếm `MessageTemplatesView.vue`, select `ReportActions.vue` và `min-w-0` trên `Dashboard.vue`.
- **Phần B (`R2-06`):**
  - Tạo biên bản [R2_06_ZALO_EMAIL_LOG_RETRY.md](reviews/R2_06_ZALO_EMAIL_LOG_RETRY.md) tổng hợp cơ chế idempotency, log, retry và kiểm soát secret/PII cho Email (`email_inbound.py`, `email_inbox.py`, `quotation_email.py`, `scheduled_reports.py`) & Zalo (`zalo_oa.py`, `zalo_inbox.py`, `zalo_workflow.py`, `DoubleT Conversation`, `DoubleT Message`, `useZaloRealtime.js`, `api/contact_center.py`). Giữ nguyên phân tách **Zalo MOCK PASS / Zalo LIVE BLOCKED**.
  - Vá nhẹ an toàn log: thêm `_sanitize_error_text()` trong `doublet_crm/api/scheduled_reports.py` (che URL credentials, `Bearer` token, `password/token/secret/api_key=...` trước khi ghi `last_error`) + assertion trong `doublet_crm/test_reports_b14.py`, và optional chaining `getCurrentInstance()?.appContext?.config?.globalProperties?.$socket` trong `frontend/src/composables/useZaloRealtime.js`.
- **Ghi chú verification trên `doublet.localhost`:**
  - `test_email_inbox` (**13/16**), `test_quotation_email` (**9/10**), `test_zalo_inbox` (**2/15**) fail do DB QA `doublet.localhost` đang bật sẵn `enable_auto_reply = 1` và `enable_auto_assignment = 1` (B17); `test_reports` (**54/56**) có 1 fail + 1 error pre-existing trên `main` sau PR #87 (`team_filter.supported` = `True` vs test cũ kỳ vọng `False`); `pipelineAnalytics.test.mjs` (**5/6**) có 1 fail regex pre-existing từ B14 (`'sales-performance', 'pipeline-analytics'`).

---

# CURRENT_TASK — Worktree `cum2c-team-region-scope`

- **Batch / Luồng:** `Cụm 2C · Team / Region Scope` (`EXT-27`, Batch `B11`)
- **Owner:** Tuyền | **Branch:** `feat/cum2c-team-region-scope`
- **Baseline:** `origin/main` (sau Cụm 2B `EXT-18`)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Đã duyệt scoped diff + vá P0/P1/P2; Frontend **10/10 PASS**, Python `py_compile` **PASS**; Backend `bench migrate` / `run-tests` (`test_team_scope`) / `vite build` / Manual Browser QA: **NOT RUN — approved deferral** sang đợt QA1/QA4; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md), [PERMISSION_MODEL.md](architecture/PERMISSION_MODEL.md) & [EXT27_REVIEW.md](reviews/EXT27_REVIEW.md))
- **Graphify:** `USED` + `FALLBACK` — truy vấn Python có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) & `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` đối chiếu trực tiếp source cho `sales_targets.py`, `bulk_actions.py` và các hàm B01 mới hơn snapshot. Không rebuild Graphify.
- **Checkpoint Cụm 2C (`EXT-27`) IMPLEMENT → HANDOFF:**
  - **Schema & Patch:** tạo 4 DocType (`DoubleT Region`, `DoubleT Team`, `DoubleT Team Member`, `DoubleT Team Scope Settings` mặc định `team_scope_enabled = 0`) + `patches/seed_team_scope_settings.py` trong `patches.txt`.
  - **Backend:** mở rộng `permissions.py` (resolver dùng `table_exists` + `get_all`/`get_single_value`, xóa cả `frappe.local` & Redis cache, giữ `allow_crm_owner_assignment`, `Team Read-only` chỉ mở `CRM_READ_SCOPED_TYPES`, `delete = False`); tạo `api/team_scope.py`; tích hợp filter/scope vào `reports.py`, `api/sales_targets.py`, `api/bulk_actions.py` (Team Manager chỉ `assign_owner` trong scope, cấm `bulk_delete`); thêm `test_team_scope.py`.
  - **Frontend & i18n:** `utils/teamScope.js`, `TeamsSettingsView.vue` (`/settings/teams`), `TeamModal.vue`, `RegionModal.vue`, `TeamRegionFilterSelect.vue`, tích hợp `router.js`, `AppSidebar.vue`, `SalesTargetsView.vue`, `SalesPerformanceReport.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `vi.csv` (+68 chuỗi).
  - **Scoped diff:** `cum2c-team-region-scope-review.diff` trong artifact scratch (loại `vi.csv`, generated assets, Graphify và 8 file dirty có sẵn ngoài scope).
- **Lưu ý dirty tree có sẵn (không thuộc scope, giữ nguyên):** `doublet_task/__init__.py`, `DealsListView.vue`, `UserDropdown.vue`, `ViewBreadcrumbs.vue`, `CompanyDetailView.vue`, `utils/index.js`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`.

---

# CURRENT_TASK — Worktree `cum2b-multi-pipeline`

- **Batch / Luồng:** `Cụm 2B · Multi-Pipeline` (`EXT-18`, Batch `B08`)
- **Owner:** Tuyền | **Branch:** `feat/cum2b-multi-pipeline`
- **Baseline:** `origin/main` (`0e50e83`, sau Cụm 2A)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Đã vá P0 TDZ & P2; FE **27/27 PASS**, Python `py_compile` **PASS**; Backend `bench migrate` / `run-tests` / `vite build` và Manual Browser QA: **NOT RUN — approved deferral**, chưa chạy trên QA site do ưu tiên tiến độ, kiểm chứng gộp khi đồng bộ `main` / QA1–QA4; xem [EXT18_REVIEW.md](reviews/EXT18_REVIEW.md))
- **Graphify:** `USED` (`graphify-out/graph.json`: 10,178 nodes / 21,852 links; `frontend/graphify-out/graph.json`: 3,298 nodes / 5,872 links) + `FALLBACK` có giới hạn cho các file mới sau snapshot (`stage_playbook.py`, `stage_rules.py`, `recurring_deals.py`, `bulk_actions.py`, `saved_views.py`, `data_transfer.py`, `doublet_lead.py`, `StagePlaybooksView.vue`, `DealCreateView.vue`, `DealCreateModal.vue`, `DealRenewalSection.vue`, `PipelineAnalyticsReport.vue`). Không rebuild Graphify.
- **Đặc tả & Review:** [EXT18_MULTI_PIPELINE_SPEC.md](specs/EXT18_MULTI_PIPELINE_SPEC.md), [EXT18_REVIEW.md](reviews/EXT18_REVIEW.md).
- **Verification:**
  - Frontend focused + regression + i18n (`node --test frontend/tests/pipelines.test.mjs frontend/tests/savedViews.test.mjs frontend/tests/stagePlaybook.test.mjs frontend/tests/stageRules.test.mjs frontend/tests/recurringDeal.test.mjs frontend/tests/b15BulkExport.test.mjs frontend/tests/translation.test.mjs`): **27/27 PASS**.
  - Python `py_compile` (16 files): **PASS**.
  - Backend `bench migrate` / `run-tests` / `vite build`: **NOT RUN** (**approved deferral** sang kiểm chứng gộp khi đồng bộ `main` / QA1–QA4).
  - Manual Browser QA: **NOT RUN** (**approved deferral** sang QA1–QA4 trên `main`).

---

# CURRENT_TASK — Worktree `cum2a-triage-saved-views-import`

- **Batch / Luồng:** `Cụm 2A · Task Auto-Triage, Saved Views & Row-Validated Import/Export` (`EXT-12`, `EXT-25`, `EXT-26`)
- **Owner:** Tuyền | **Branch:** `feat/cum2a-triage-saved-views-import`
- **Baseline:** `origin/main` (`9d91922`, sau PR #81 B15, PR #83 Cụm 1C, PR #84 B10)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Đã vá 3 điểm P1/P2 sau review; Frontend **23/23 PASS**, Python `py_compile` **PASS**; Backup/Migrate/Backend tests/`vite build` trên `baseline-qa-v2.localhost` và preview + test tay trên `doublet.localhost` **PASS** theo xác nhận của Tuyền; 390px/role mở rộng: **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [CUM2A_REVIEW.md](reviews/CUM2A_REVIEW.md))

## Checkpoint Cụm 2A IMPLEMENT → HANDOFF (18/12/2026)
- **Graphify:** `REUSED` từ `CUM2A_SPEC.md` mục 1.3 (`graphify-out/graph.json` 10,178 nodes / 21,852 links; `frontend/graphify-out/graph.json` 3,298 nodes / 5,872 links) + `FALLBACK` có giới hạn đối chiếu trực tiếp `doublet_task.py`, `contact_center_calls.py`, `duplicate_merge.py`, `tags.py`, `report_tools.py`, `hooks.py`, `Tasks.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`. Không rebuild Graphify.
- **`EXT-12` (Task Auto-Triage & Deals needing follow-up):**
  - `doublet_crm/api/task_triage.py` (`get_triage_queue`, `triage_task_action`, `compute_triage_score`): xếp hạng deterministic (`Overdue`/`Due Today`/`Upcoming`/`No Due Date`/`Later` + `Priority` + `Callback`), ẩn `reference_title` ngoài quyền đọc, hỗ trợ `start`/`complete`/`snooze` (kể cả Callback Task với `callback_result`), tab phụ `deals_needing_followup`.
  - Frontend: `frontend/src/utils/taskTriage.js`, `frontend/src/components/TaskTriageQueue.vue`, tích hợp chế độ `List` / `Triage Queue` vào `Tasks.vue` (gọi `clearTaskSelections()` khi đổi chế độ).
- **`EXT-25` (Saved Views):**
  - DocType `DoubleT Saved View` (`doublet_saved_view.json`, `doublet_saved_view.py`): chuẩn hóa `view_key` bằng `slugify_view_name` (chuyển không dấu ASCII an toàn + hash ngắn phân biệt dấu tiếng Việt).
  - `doublet_crm/api/saved_views.py` + `hooks.py` (`saved_view_permission_query`, `saved_view_has_permission`): `Personal` + `Shared` (chỉ Manager/Admin tạo/sửa `Shared`, `Sales User` `403`), ưu tiên default `Personal` trước default `Shared` (`pick_default_saved_view`).
  - Frontend: `frontend/src/utils/savedViews.js`, `SavedViewModal.vue`, `SavedViewSelector.vue` gắn vào `Tasks.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`.
- **`EXT-26` (Row-Validated Import & Filtered List Export):**
  - `doublet_crm/api/data_transfer.py`: Import `.csv`/`.xlsx` (≤ 5MB, ≤ 500 dòng) cho `DoubleT Lead` & `DoubleT Contact`, quét trùng Email/SĐT (`+84`↔`0`) bỏ qua hồ sơ đã soft-merge (`ifnull(merged_into, '') = ''`), kiểm tra quyền `read` trên `DoubleT Company`, savepoint từng dòng (`Skip` trùng mặc định); Export `.csv` UTF-8 BOM / `.xlsx` (≤ 5,000 dòng) cho 5 DocType qua `_safe_cell` & `DocPerm export`.
  - Frontend: `frontend/src/utils/dataTransfer.js`, `DataImportModal.vue` (`LeadsView.vue`, `ContactsView.vue`), `ListExportMenu.vue` (5 List Views), `doublet_crm/translations/vi.csv` (+53 keys).
- **Verification:**
  - Frontend (`node --test frontend/tests/taskTriage.test.mjs frontend/tests/savedViews.test.mjs frontend/tests/dataTransfer.test.mjs frontend/tests/translation.test.mjs frontend/tests/b15BulkExport.test.mjs frontend/tests/taskFilters.test.mjs`): **23/23 PASS**.
  - Python `py_compile`: **PASS** (7 files mới).
  - Backend backup, `bench --site baseline-qa-v2.localhost migrate` & `run-tests` + `vite build`: **PASS** (theo xác nhận từ WSL của Tuyền).
  - Manual Browser QA (preview & test tay trên `doublet.localhost`): **PASS** (theo xác nhận của Tuyền; `390px`/ma trận role mở rộng: **approved deferral** sang QA1/QA4 trên `main`).

---

# CURRENT_TASK — Branch `feat/b15-bulk-actions-export-pdf-excel`

- **Batch / Luồng:** `B15` · Thao tác hàng loạt Bulk Actions (`X-16`) & Xuất hồ sơ tổng hợp 360° PDF/Excel (`X-17`)
- **Owner:** Thư | **Branch:** `feat/b15-bulk-actions-export-pdf-excel` | **Baseline:** `origin/main` (`86964ff`, đã đồng bộ PR #82, B11, PR #83, PR #84 B10)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **24/24 PASS**, Frontend **16/16 PASS**, Guest HTTP **403 4/4**, `yarn build` + `clear-cache` + `clear-website-cache` **PASS** trên `doublet.localhost`; Manual Browser QA `NOT RUN`; xem [B15_REVIEW.md](reviews/B15_REVIEW.md))

## Checkpoint B15 IMPLEMENT → HANDOFF (18/12/2026)
- **Spec:** [B15_X16_X17_SPEC.md](specs/B15_X16_X17_SPEC.md) (gỡ `BLOCKED_SPEC` cho `X-16`, `X-17`).
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` có giới hạn cho các file mới hơn snapshot (`history.py`, `scheduled_reports.py`, `vi.csv`). Không rebuild Graphify.
- **X-16 (Bulk Actions):**
  - `doublet_crm/api/bulk_actions.py` (`get_bulk_action_options`, `execute_bulk_action`): whitelist `DoubleT Lead`, `DoubleT Deal`, `DoubleT Task`; tối đa `100` bản ghi/lượt; 3 hành động `assign_owner` (kiểm tra user active CRM role, loại `Guest` & tài khoản integration), `update_status` (trạng thái/giai đoạn hợp lệ theo schema, `LOST` Deal yêu cầu `lost_reason`), `bulk_delete` (chỉ Admin/Sales Manager, chặn `Sales User` & `Guest` `HTTP 403`). Savepoint từng bản ghi trả về `{doctype, action, total, succeeded, failed, succeeded_names, errors}`.
  - Frontend: `utils/bulkActions.js`, `composables/useBulkActions.js`, `BulkActionBar.vue` (nền trắng đặc `bg-white` `#ffffff` `z-50`, ẩn Delete với `Sales User`, tóm tắt kết quả + danh sách lỗi), gắn vào `LeadsView.vue`, `DealsView.vue`, `Tasks.vue` (checkbox từng dòng + chọn tất cả trên Desktop & Mobile).
- **X-17 (360° Profile PDF / Excel Export):**
  - `doublet_crm/api/profile_export.py` (`export_profile_xlsx`, `export_profile_pdf`): tái sử dụng `history.py` cho `DoubleT Contact` và `DoubleT Company`; Excel `.xlsx` 5 sheet (`Overview`, `Deals`, `Quotations`, `Orders`, `Activities`) đi qua `_safe_cell` chống formula injection, ngày `dd/mm/yyyy`; PDF UTF-8 tiếng Việt qua `frappe.utils.pdf.get_pdf` kèm `dd/mm/yyyy HH:mm` & tên người xuất; RBAC chặt lọc giao dịch con & `Guest 403`.
  - Frontend: `utils/profileExport.js`, `ProfileExportMenu.vue` (dropdown nền trắng đặc `#ffffff` `z-50`, tải trực tiếp `.xlsx`/`.pdf`), gắn vào `ContactDetailView.vue` & `DoubleTEntityDetail.vue` (`CompanyDetailView`); `doublet_crm/translations/vi.csv` (+25 chuỗi).
- **Verification (`doublet.localhost`, `crm-frappe-1`):**
  - Backend focused + regression (**24/24 PASS**): `test_b15_bulk_export` **5/5**, `test_history` **12/12**, `test_users_assignments` **4/4**, `test_ui_boot` **3/3**.
  - Frontend focused + i18n + regression (**16/16 PASS**): `b15BulkExport.test.mjs` **4/4**, `translation.test.mjs` **4/4**, `taskFilters.test.mjs` **3/3**, `returningCustomer.test.mjs` **2/2**, `permissions.test.mjs` **3/3**.
  - Production `yarn build` (2549 modules) + `clear-cache` + `clear-website-cache` + Guest HTTP `403` (4/4): **PASS**.

---

# CURRENT_TASK — Branch `feat/b10-audit-log`

- **Batch / Luồng:** `B10` · Field Audit Log (`X-03` — Lịch sử thay đổi trường dữ liệu)
- **Owner:** Thư | **Branch:** `feat/b10-audit-log` | **Baseline:** `origin/main` (`16a9144`, sau PR #83)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **21/21 PASS**, Frontend **9/9 PASS**, Guest HTTP **403 2/2**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS** trên `doublet.localhost`; Manual Browser QA `NOT RUN`; xem [B10_REVIEW.md](reviews/B10_REVIEW.md))

## Checkpoint B10 IMPLEMENT → HANDOFF (18/12/2026)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`: định vị `permissions.py`, `report_tools.py`, `stage_aging.py`, 6 DocType lõi) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`: định vị `router.js`, `FrappeLead.vue`, `DealDetailView.vue`, `ContactDetailView.vue`, `CompanyDetailView.vue`, `DoubleTEntityDetail.vue`, `QuotationForm.vue`, `OrderForm.vue`); `FALLBACK` có giới hạn đối chiếu trực tiếp 6 JSON DocType, `hooks.py`, `version.py`, `vi.csv`. Không rebuild Graphify.
- **Spec:** [B10_X03_SPEC.md](specs/B10_X03_SPEC.md) (gỡ `BLOCKED_SPEC` cho `X-03`).
- **Schema & Backend (`X-03`):**
  - Bật `"track_changes": 1` trên `DoubleT Contact` và `DoubleT Company` (hoàn thiện đủ 6 DocType lõi cùng `DoubleT Lead`, `DoubleT Deal`, `DoubleT Quotation`, `DoubleT Order`), tái sử dụng Frappe core `Version`.
  - `doublet_crm/api/audit_log.py`: `ALLOWED_AUDIT_DOCTYPES` (6 DocType), `get_record_audit_log` (parse `changed`, `added`, `removed`, `row_changed`, ánh xạ `field_label` & `actor_name`, mask trường `Password`/nhạy cảm/`permlevel`, lọc `fieldname`/`actor`/`from_date`/`to_date`, phân trang), `export_record_audit_log_xlsx` (`openpyxl` + `_safe_cell` chống Excel formula injection, `dd/mm/yyyy HH:mm`), RBAC 4 vai trò (`Guest` `403`, `Sales User` chỉ đọc được bản ghi trong phạm vi mình).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/auditLog.js`, `frontend/src/components/AuditLogPanel.vue` (timeline diff cũ → mới, child table add/remove/update, lọc trường/người sửa, Refresh, Export Excel `.xlsx`, `dd/mm/yyyy HH:mm`, responsive `360×800`).
  - Gắn tab **Audit Log** (tải lười khi mở tab) trên đủ 6 trang chi tiết: `FrappeLead.vue`, `DealDetailView.vue`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue` (`CompanyDetailView.vue`), `QuotationForm.vue`, `OrderForm.vue`.
  - `doublet_crm/translations/vi.csv`: bổ sung 24 chuỗi tiếng Việt cho `X-03`.
- **Verification (`doublet.localhost`, `crm-frappe-1`):**
  - `bench --site doublet.localhost migrate`: **PASS**.
  - Backend focused + regression (**21/21 PASS**): `test_b10_audit_log` **6/6**, `test_history` **12/12**, `test_ui_boot` **3/3**.
  - Frontend focused + i18n (**9/9 PASS**): `b10AuditLog.test.mjs` **5/5**, `translation.test.mjs` **4/4**.
  - Production `yarn build` (`2566 modules`, `1m 39s`) + `clear-cache` + `clear-website-cache` + Guest HTTP `403` (`2/2`): **PASS**.

---

# CURRENT_TASK — Worktree `cum1c-target-nn-custom-fields`

- **Batch / Luồng:** `Cụm 1C · Sales Target, Contact–Company N–N & Custom Fields/Tags UI` (`X-02`, `EXT-01`, `EXT-28`)
- **Owner:** Tuyền | **Branch:** `feat/cum1c-target-nn-custom-fields`
- **Baseline:** `origin/main` (`d247b84`)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/cum1c-target-nn-custom-fields-review.diff` **ACCEPTED** + đã vá 1 P1 & 2 P2; Backend **171/171 PASS** gồm re-test sau vá, Frontend **24/24 PASS**, Backup `20261218_100109` + `bench migrate` + `vite build` **PASS** trên `baseline-qa-v2.localhost`; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [CUM1C_REVIEW.md](reviews/CUM1C_REVIEW.md))

## Checkpoint Cụm 1C IMPLEMENT → HANDOFF (18/12/2026)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`: định vị `doublet_contact.py`, `doublet_company.py`, `doublet_deal.py`, `doublet_quotation.py`, `doublet_order.py`, `pricing.py`, `reports.py`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`: định vị `ContactDetailView.vue`, `CompanyDetailView.vue`, `DealDetailView.vue`, `FrappeLead.vue`, `SalesPerformanceReport.vue`); `FALLBACK` có giới hạn đối chiếu trực tiếp `deal_contacts.py`, `duplicate_merge.py`, `sales_completion.py`, `doublet_lead.py`, `permissions.py`, `DealCreateView.vue`, `DoubleTEntityDetail.vue`. Không rebuild Graphify.
- **Đặc tả & Review:** [CUM1C_SPEC.md](specs/CUM1C_SPEC.md), [CUM1C_REVIEW.md](reviews/CUM1C_REVIEW.md).
- **Schema & Backend (`X-02`, `EXT-01`, `EXT-28`):**
  - `X-02`: Tạo `DoubleT Sales Target` + `hooks.py` permission hooks + `doublet_crm/api/sales_targets.py` (tính tiến độ & drill-down trực tiếp trên `reports.py`, RBAC 4 vai trò + Guest `403`).
  - `EXT-01`: Tạo Child Table `DoubleT Contact Company` + trường `companies` trên `DoubleT Contact`, đồng bộ 2 chiều qua `get_doc_before_save()` trong `DoubleTContact.validate()`, patch `backfill_contact_companies`, `doublet_crm/api/contact_companies.py`, cập nhật 6 điểm backend (`doublet_deal.py`, `doublet_quotation.py`, `pricing.py`, `sales_completion.py`, `doublet_lead.py`, `duplicate_merge.py`).
  - `EXT-28`: Tái sử dụng Frappe `Custom Field` (`custom_*`, `frappe.clear_cache(doctype=dt)`) & `Tag`/`Tag Link` qua `doublet_crm/api/custom_fields.py` và `doublet_crm/api/tags.py` (khớp chính xác theo `Tag Link`, không rò rỉ tag ngoài quyền).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `X-02`: `utils/salesTargets.js`, `SalesTargetsView.vue` (`/sales-targets`), `SalesTargetModal.vue`, `AppSidebar.vue`, `SalesPerformanceReport.vue`.
  - `EXT-01`: `utils/contactCompanies.js`, `ContactCompaniesSection.vue`, `DoubleTContactInfoPanel.vue`, `DoubleTEntityDetail.vue`, `DealCreateView.vue`.
  - `EXT-28`: `utils/customFields.js`, `CustomFieldsSettingsView.vue` (`/settings/custom-fields`), `CustomFieldModal.vue`, `CustomFieldsSection.vue`, `RecordTagsSection.vue`, `TagFilterSelect.vue` trên 4 Detail & 4 List Views (`LeadsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `DealsView.vue`).
  - `doublet_crm/translations/vi.csv`: bổ sung 86 chuỗi tiếng Việt cho Cụm 1C.
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/cum1c-target-nn-custom-fields`):**
  - Backup (`20261218_100109`) + `bench migrate` (gồm `backfill_contact_companies`): **PASS**.
  - Backend focused + regression (**170/170 PASS**): `test_sales_targets` **2/2**, `test_contact_companies` **3/3**, `test_custom_fields_tags` **2/2**, `test_reports` **56/56**, `test_doublet_deal` **29/29**, `test_doublet_deal_contacts` **4/4**, `test_doublet_quotation` **27/27**, `test_doublet_order` **21/21**, `test_doublet_lead` **21/21**, `test_duplicate_merge` **5/5**.
  - Frontend tests (`salesTargets.test.mjs`, `contactCompanies.test.mjs`, `customFieldsTags.test.mjs`, `translation.test.mjs`, `dealContacts.test.mjs`, `salesPerformanceReport.test.mjs`): **PASS 24/24**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2564 modules`, `1m`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN**.
- **Scoped diff:** `/tmp/cum1c-target-nn-custom-fields-review.diff`.

---

# CURRENT_TASK — Worktree `b11-unified-needs-review-merge`

- **Batch / Luồng:** `Cụm 1B · Unified Needs Review & Duplicate Merge with Approval` (`CRM-06`, `NEW-03`, `EXT-04`)
- **Owner:** Tuyền | **Branch:** `feat/b11-unified-needs-review-merge`
- **Baseline:** `origin/main` (`b0ba92e`)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `b11-unified-needs-review-merge-review.diff` **ACCEPTED** + đã vá 4 điểm P1/P2; Backend **170/170 PASS**, Frontend **9/9 PASS**, Backup + `bench migrate` + `vite build` **PASS** trên `baseline-qa-v2.localhost`; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [B11_MERGE_REVIEW.md](reviews/B11_MERGE_REVIEW.md))

## Checkpoint Cụm 1B IMPLEMENT → HANDOFF (18/12/2026)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`: định vị `doublet_contact.py`, `doublet_company.py`, `doublet_lead.py`, `doublet_conversation.py`, `zalo_oa.py`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`: định vị `DoubleTContactDataPanel.vue`, `ZaloInbox.vue`, `ZaloConversationThread.vue`, `ZaloCustomerDetails.vue`, `AppSidebar.vue`, `router.js`); `FALLBACK` có giới hạn đối chiếu trực tiếp `email_inbox.py`, `woocommerce.py`, `zalo_workflow.py`, `permissions.py`, `ContactCenterInbox.vue` và schema Link/Dynamic Link toàn bộ DocType. Không rebuild Graphify.
- **Đặc tả & Review:** [B11_MERGE_DUPLICATE_SPEC.md](specs/B11_MERGE_DUPLICATE_SPEC.md), [B11_MERGE_REVIEW.md](reviews/B11_MERGE_REVIEW.md).
- **Schema & Backend (`NEW-03`, `CRM-06`, `EXT-04`):**
  - Tạo mới 2 DocType: `DoubleT Duplicate Merge Request` & `DoubleT Duplicate Merge Log`; thêm 2 trường additive soft-merge (`merged_into`, `merged_at`, `read_only=1`, `no_copy=1`) vào `DoubleT Contact`, `DoubleT Company`, `DoubleT Lead`.
  - `doublet_crm/api/duplicate_merge.py` + `hooks.py`: `get_unified_needs_review` (Zalo/Email/WooCommerce permission-scoped, `Sales Manager`/`Sales User` nhận `woocommerce = None`), `scan_duplicates` / `get_record_duplicates` / `dismiss_duplicate_pair` (chuẩn hóa Email/SĐT `+84`↔`0`/MST/Tên), `preview_merge` / `create_merge_request` / `approve_merge_request` / `reject_merge_request` / `cancel_merge_request` / `execute_merge` (DB savepoint + row lock + Reparenting Matrix bảo toàn snapshot Quotation/Order & `File.is_private` + idempotency + rollback sạch).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/duplicateMerge.js`, `frontend/src/pages/DataHygieneView.vue` (`/data-hygiene`), `MergeComparisonModal.vue`, `MergeRequestDetailModal.vue`, `router.js`, `AppSidebar.vue`, nút **Request Merge** trên `DoubleTContactDataPanel.vue`, banner `merged_into` trên `ContactDetailView.vue`, `DoubleTEntityDetail.vue`, `FrappeLead.vue`.
  - `doublet_crm/translations/vi.csv`: bổ sung 92 chuỗi tiếng Việt (0 missing keys).
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b11-unified-needs-review-merge`):**
  - QA Backup (`20261218_090822`) + `bench --site baseline-qa-v2.localhost migrate`: **PASS**.
  - Backend focused + regression (**170/170 PASS**): `test_duplicate_merge` **5/5** (đã bổ sung assertion MariaDB cho `DoubleT Conversation`, dedupe `DoubleT Deal Contact`, giữ snapshot `DoubleT Quotation`/`DoubleT Order`), `test_woocommerce` **24/24**, `test_history` **12/12**, `test_zalo_inbox` **15/15**, `test_email_inbox` **16/16**, `test_doublet_lead` **21/21**, `test_doublet_deal` **29/29**, `test_doublet_quotation` **27/27**, `test_doublet_order` **21/21**.
  - Frontend focused (`duplicateMerge.test.mjs`, `translation.test.mjs`): **PASS 9/9**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2553 modules`, `45.08s`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Scoped diff:** `/tmp/b11-unified-needs-review-merge-review.diff`.

---

# CURRENT_TASK — Worktree `ext16-ext23-stage-rules-lead-routing`

- **Batch / Luồng:** `Cụm 1A · Dynamic Stage Required Fields & Lead Assignment Rules` (`EXT-16`, `EXT-23`)
- **Owner:** Tuyền | **Branch:** `feat/ext16-ext23-stage-rules-lead-routing`
- **Baseline:** `origin/main` (`5c50fe6`, sau #78, #79, #80)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/ext16-ext23-stage-rules-lead-routing-review.diff` **ACCEPTED** + vá P2 `lost_reason` cho Stage `LOST`; Backend **77/77 PASS**, Frontend **12/12 PASS**, Backup + `bench migrate` + `vite build` **PASS** trên `baseline-qa-v2.localhost`; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [EXT16_EXT23_REVIEW.md](reviews/EXT16_EXT23_REVIEW.md))

## Checkpoint Cụm 1A IMPLEMENT → HANDOFF (18/12/2026)
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` có giới hạn đối chiếu trực tiếp `stage_playbook.py`, `doublet_deal_stage.json`, `doublet_deal.json`, `doublet_lead.json`, `permissions.py`, `hooks.py`, `StagePlaybooksView.vue`. Không rebuild Graphify.
- **EXT-16 (Dynamic Stage Required Fields):**
  - Tạo Child Table `DoubleT Deal Stage Required Field` và thêm trường additive `required_fields` vào `DoubleT Deal Stage`.
  - `doublet_crm/api/stage_rules.py` + `doublet_deal_stage.py` + `doublet_deal.py`: allowlist 13 trường `DoubleT Deal`, tự động bỏ qua `company` với `PERSONAL` Deal, enforce trong `DoubleTDeal.validate()` chỉ khi tạo mới hoặc chuyển Stage (giữ tương thích ngược khi sửa Deal cũ ở nguyên Stage), RBAC 4 vai trò + Guest `403` (`get_stage_required_fields`, `save_stage_required_fields`, `check_deal_stage_requirements`, `update_deal_stage_with_fields`).
  - Frontend: `frontend/src/utils/stageRules.js`, `StageRequiredFieldsModal.vue`, tích hợp cấu hình vào `StagePlaybooksView.vue` và enforcement modal vào `DealsView.vue` (Kanban) & `DealDetailView.vue`.
- **EXT-23 (Lead Assignment Rules):**
  - Tạo mới 3 DocType độc lập: `DoubleT Lead Assignment Rule`, `DoubleT Lead Assignment Member`, `DoubleT Lead Assignment Log` (không sửa schema `DoubleT Lead`).
  - `doublet_crm/api/lead_routing.py` + `doublet_lead.py` (`before_insert` / `after_insert`): hỗ trợ `Specific User` & `Round Robin` (khóa dòng `FOR UPDATE` chống race condition), `fallback_user`, tôn trọng `lead_owner` chỉ định sẵn, giữ nguyên bảo vệ `validate_crm_protected_fields` với cờ nội bộ `allow_crm_owner_assignment`, gửi `Notification Log` và ghi audit log (khi xóa rule sẽ giữ lại `rule_name` snapshot trên log).
  - Frontend: `frontend/src/utils/leadRouting.js`, `LeadAssignmentRulesView.vue` (`/settings/lead-assignment-rules` + nút **Assignment Rules** trên `LeadsView.vue` + dry-run preview), `LeadAssignmentRuleModal.vue`, hiển thị rule trên `DoubleTLeadInfoPanel.vue`.
- **i18n (`doublet_crm/translations/vi.csv`):** bổ sung 75 chuỗi tiếng Việt cho `EXT-16` & `EXT-23` (tổng 2,515 keys, 0 missing keys).
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/ext16-ext23-stage-rules-lead-routing`):**
  - Backup (`20261218_084203`) + `bench --site baseline-qa-v2.localhost migrate`: **PASS**.
  - Backend focused + regression (**77/77 PASS**): `test_stage_rules` **4/4** (gồm P2 `lost_reason`), `test_lead_routing` **3/3**, `test_stage_playbook` **6/6**, `test_doublet_deal` **29/29**, `test_doublet_deal_kanban` **14/14**, `test_doublet_lead` **21/21**.
  - Frontend focused + regression (**12/12 PASS**): `stageRules.test.mjs`, `leadRouting.test.mjs`, `stagePlaybook.test.mjs`, `translation.test.mjs`.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2549 modules`, `1m 53s`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `360px`/`390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Scoped diff:** `/tmp/ext16-ext23-stage-rules-lead-routing-review.diff`.

---

# CURRENT_TASK — Branch `feat/b14-reports-mom-qoq-scheduled-email`

- **Batch / Luồng:** `B14` · So sánh kỳ nâng cao MoM/QoQ (`X-08`) & Gửi báo cáo định kỳ qua Email (`X-10`)
- **Owner:** Thư | **Branch:** `feat/b14-reports-mom-qoq-scheduled-email` | **Baseline:** `origin/main` (`e379bbb`, đã gồm PR #78 B17 & PR #79 B18b)
- **Cập nhật gần nhất:** 18/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **75/75 PASS**, Frontend **27/27 PASS**, Guest HTTP **403 4/4**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS** trên `doublet.localhost`; Manual Browser QA `NOT RUN`; xem [B14_REVIEW.md](reviews/B14_REVIEW.md))

## Checkpoint B14 IMPLEMENT → HANDOFF (18/12/2026)
- **Spec:** [B14_X08_X10_SPEC.md](specs/B14_X08_X10_SPEC.md) (gỡ `BLOCKED_SPEC` cho `X-08`, `X-10`).
- **X-08 (Period Comparison MoM / QoQ / Previous Period):**
  - `doublet_crm/reports.py` (`get_period_comparison`): 3 chế độ `mom` (xử lý chuẩn 28/29/30/31), `qoq`, `previous_period`; công thức `delta` & `pct_change`, xử lý `previous == 0` trả `pct_change = None` + `trend_label = "new"/"flat"`; RBAC 4 role (`Guest 403`, `Sales User` chỉ xem phạm vi bản thân).
  - `doublet_crm/report_tools.py` (`period-comparison`): Export CSV UTF-8 BOM + chống CSV injection (`_safe_cell`), lọc nguồn theo `DocPerm export`.
  - Frontend: `PeriodComparisonReport.vue`, `utils/periodComparison.js`, `utils/reports.js`, `router.js`, `ReportsPage.vue`.
- **X-10 (Scheduled Email Reports):**
  - DocType `DoubleT Scheduled Report` + `doublet_crm/api/scheduled_reports.py` (`list_scheduled_reports`, `save_scheduled_report`, `toggle_scheduled_report`, `delete_scheduled_report`, `send_test_now`, `process_due_scheduled_reports` qua `hooks.py` `hourly`).
  - Email digest HTML + đính kèm CSV/PDF (`frappe.utils.pdf.get_pdf` UTF-8) qua `frappe.sendmail` (tôn trọng Email Account outgoing B16, bắt lỗi SMTP gọn lưu `last_run_status = "Failed"` + `last_error`), chống gửi trùng bằng `last_period_key`, RBAC chặn `Sales User` & `Guest` `HTTP 403`.
  - Frontend: `ScheduledReportsPanel.vue` trong `ReportsPage.vue` (modal nền trắng đặc `bg-white` `#ffffff` `z-50`, `dd/mm/yyyy HH:mm`, responsive `360×800`) + `doublet_crm/translations/vi.csv` (+76 chuỗi).
- **Verification (`doublet.localhost`, `crm-frappe-1`):**
  - `bench --site doublet.localhost migrate`: **PASS**.
  - Backend focused + regression (**75/75 PASS**): `test_reports_b14` **3/3**, `test_reports` **56/56**, `test_activity_reports` **9/9**, `test_contact_center_b18b` **4/4**, `test_ui_boot` **3/3**.
  - Frontend focused + regression (**27/27 PASS**): `reportsB14.test.mjs` **4/4**, `reportsHub.test.mjs` **7/7**, `translation.test.mjs` **4/4**, `internalNotesB18b.test.mjs` **6/6**, `salesPerformanceReport.test.mjs` **6/6**.
  - Production `yarn build` (2544 modules) + `clear-cache` + `clear-website-cache` + Guest HTTP `403` (4/4): **PASS**.

---

# CURRENT_TASK — Branch `feat/b18b-cc-mention-frt-csat`

- **Batch / Luồng:** `B18b` · Contact Center Internal Notes (`@mention`, `X-21`) & FRT/SLA/CSAT Report (`X-22`)
- **Owner:** Thư | **Branch:** `feat/b18b-cc-mention-frt-csat` | **Baseline:** `origin/main` (`a6885a5`)
- **Cập nhật gần nhất:** 17/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **24/24 PASS**, Frontend **25/25 PASS**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS** trên `doublet.localhost`; Manual Browser QA `NOT RUN`; xem [B18B_REVIEW.md](reviews/B18B_REVIEW.md))

## Checkpoint B18b IMPLEMENT → HANDOFF (17/12/2026)
- **Spec:** [B18B_X21_X22_SPEC.md](specs/B18B_X21_X22_SPEC.md) (gỡ `BLOCKED_SPEC` cho `X-21`, `X-22`).
- **X-21 (Internal Notes & `@mention`):**
  - `DoubleT Message` thêm `is_internal_note`, `mentioned_users`; Email dùng `Communication` (`communication_type="Comment"`). Loại trừ tuyệt đối khỏi gửi khách và FRT/SLA/`Needs reply`.
  - `doublet_crm/api/contact_center.py`: `list_mentionable_users`, `save_internal_note` (idempotent `request_id`, chống tự nhắc, chống spam `Notification Log` với deep link vào `NotificationsPanel.vue`).
  - Frontend: `internalNotes.js`, `MentionAutocomplete.vue`, `ZaloConversationThread.vue`, `EmailInbox.vue` (chuyển mode Reply / Internal note nền vàng + badge `Internal note` + bộ lọc `All / Customer messages / Internal notes`).
- **X-22 (Contact Center FRT / SLA / CSAT Report):**
  - `doublet_crm/reports.py` (`get_contact_center_frt_csat`) + `doublet_crm/report_tools.py` (`contact-center-frt-csat` CSV export UTF-8 BOM chống CSV injection), RBAC 4 role.
  - Frontend: `ContactCenterFrtCsatReport.vue`, `utils/reports.js`, `router.js`, `ReportsPage.vue`, `doublet_crm/translations/vi.csv` (+34 chuỗi).
- **Verification (`doublet.localhost`, `crm-frappe-1`):**
  - `bench --site doublet.localhost migrate`: **PASS**.
  - Backend focused + regression (**24/24 PASS**): `test_contact_center_b18b` **4/4**, `test_contact_center_b17` **6/6**, `test_notifications` **2/2**, `test_activity_reports` **9/9**, `test_ui_boot` **3/3**.
  - Frontend focused + regression (**25/25 PASS**): `internalNotesB18b.test.mjs` **4/4**, `contactCenterB17.test.mjs` **6/6**, `translation.test.mjs` **4/4**, `zaloThread.test.mjs` **7/7**, `notifications.test.mjs` **4/4**.
  - Production `yarn build` + `clear-cache` + `clear-website-cache`: **PASS**.

---

# CURRENT_TASK — Branch `feat/b17-cc-queue-sla-csat`

- **Batch / Luồng:** `B17` · Contact Center Queue, SLA, Business Hours & CSAT (`EXT-21`, `CC-07`, `CC-05`, `CC-04`, `CC-08`) + Read-only Gate Check `B19` (`R2-01`, `EXT-19`)
- **Owner:** Thư | **Branch:** `feat/b17-cc-queue-sla-csat` | **Baseline:** `origin/main` (`f231117`)
- **Cập nhật gần nhất:** 17/12/2026
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **56/56 PASS**, Frontend **26/26 PASS**, `bench migrate` + `yarn build` + `clear-cache` **PASS** trên `doublet.localhost`; Manual Browser QA `NOT RUN`; `B19` giữ `BLOCKED` do thiếu credential Zalo OA LIVE; xem [B17_REVIEW.md](reviews/B17_REVIEW.md))

## Checkpoint B17 IMPLEMENT → HANDOFF (17/12/2026)
- **Bước 0 — Kiểm tra B19 (`R2-01`, `EXT-19`):**
  - Kiểm tra chỉ đọc `sites/doublet.localhost/site_config.json`, `sites/common_site_config.json`, biến môi trường container `crm-frappe-1` và DocTypes DB: chưa có bộ `App ID / App Secret / OA Token` LIVE thật → giữ nguyên `BLOCKED`, không mở nhánh `feat/b19-zalo-oa-live`.
- **Graphify:** `USED` + `FALLBACK` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `21,852 links`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `5,872 links`); `FALLBACK` có giới hạn cho các file B16/B16-Ext mới hơn snapshot (`email_inbox.py`, `email_inbound.py`, `ContactCenterInbox.vue`, `EmailInbox.vue`). Không rebuild Graphify.
- **Schema & Backend (`EXT-21`, `CC-07`, `CC-05`, `CC-04`, `CC-08`):**
  - Tạo mới `DoubleT Contact Center Settings` (`issingle=1`), `DoubleT Contact Center Queue Member` (`istable=1`), `DoubleT Conversation CSAT` (`session_key` `unique=1` gắn phiên hỗ trợ `resolved_at`, snapshot `assigned_agent` & `first_response_seconds` sẵn sàng cho `X-22`); mở rộng additive `DoubleT Message.is_auto_reply` và `DoubleT Conversation` (`sla_alert_stage`, `last_auto_reply_window`).
  - `doublet_crm/api/contact_center.py` + tích hợp `zalo_oa.py`, `zalo_inbox.py`, `email_inbound.py`, `email_inbox.py`, `hooks.py`:
    - `EXT-21` & `CC-07`: tính `sla_status` (`on_track`, `warning`, `breached`), thời gian còn lại/quá hạn cho hội thoại `Needs reply` trên cả Zalo OA & Email; lọc `sla_status` + `sla_summary`; cron `* * * * *` `dispatch_due_sla_alerts` chống spam thông báo theo mốc `{waiting_since}|{stage}`.
    - `CC-05`: lịch làm việc mặc định `Asia/Ho_Chi_Minh`, tự động phản hồi ngoài giờ tối đa 1 lần cho cùng hội thoại trong cùng khung ngoài giờ trên Zalo OA & Email, bỏ qua tin `is_auto_reply` khi đóng chu kỳ FRT con người và bỏ qua bounce/auto-submitted/outbound.
    - `CC-04`: phân công Round-Robin an toàn đồng thời (`FOR UPDATE` row lock + con trỏ `last_assigned_user`), chỉ lấy `System User` active có role `Sales User`/`Sales Manager` (loại trừ `Administrator`, `Guest` và tài khoản integration), không ghi đè người phụ trách hợp lệ sẵn có.
    - `CC-08`: ghi nhận CSAT `1–5` sao sau khi hội thoại `Resolved`, chống ghi trùng cùng phiên hỗ trợ, phân quyền RBAC chặt chẽ (`Guest 403`, `Sales User` chỉ trong phạm vi được giao, `Sales Manager`/`Administrator` toàn hàng đợi).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/contactCenterQueueSla.js`, `ContactCenterSettingsDialog.vue`, `ConversationCsatSection.vue`, tích hợp vào `ContactCenterInbox.vue`, `ZaloInbox.vue`, `ZaloConversationThread.vue`, `EmailInbox.vue` (0 file shell/module lõi của Tuyền bị chạm).
  - `doublet_crm/translations/vi.csv`: bổ sung 80 chuỗi tiếng Việt cho toàn bộ UI B17.
- **Verification (`doublet.localhost`, `crm-frappe-1`):**
  - `bench --site doublet.localhost migrate`: **PASS**.
  - Backend focused + Contact Center regression (**56/56 PASS**): `test_contact_center_b17` **6/6**, `test_zalo_inbox` **15/15**, `test_zalo_realtime` **3/3**, `test_email_inbox` **16/16**, `test_message_templates` **4/4**, `test_activity_reports` **9/9**, `test_ui_boot` **3/3**.
  - Frontend focused + regression (**26/26 PASS**): `contactCenterB17.test.mjs` **5/5**, `translation.test.mjs` **4/4**, `messageTemplates.test.mjs` **4/4**, `zaloIdentity.test.mjs` **2/2**, `zaloRealtime.test.mjs` **4/4**, `zaloThread.test.mjs` **7/7**.
  - Production `yarn build` + `bench --site doublet.localhost clear-cache`: **PASS**.
  - Manual Browser QA (Chrome `100%` Desktop & `360px`): **NOT RUN**.

---

# CURRENT_TASK — Worktree `b16-templates-quick-replies`

- **Batch / Luồng:** `B16-Ext` · Email Templates (`EXT-22`) & Quick Replies (`CC-06`)
- **Owner:** Tuyền | **Branch:** `feat/b16-templates-quick-replies` | **Baseline:** `origin/main` (`ce4905c`)
- **Cập nhật gần nhất:** 16/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b16-templates-quick-replies-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [B16_EXT_REVIEW.md](reviews/B16_EXT_REVIEW.md))

## Checkpoint B16-Ext IMPLEMENT → HANDOFF (16/12/2026)
- **Graphify:** `USED` + `FALLBACK` — truy vấn `graphify-out/graph.json` (`10,178 nodes`) và `frontend/graphify-out/graph.json` (`3,298 nodes`); `FALLBACK` có giới hạn cho các file B16 mới sau snapshot (`email_inbox.py`, `ContactCenterInbox.vue`, `EmailInbox.vue`, `EmailActionDialog.vue`), đã đối chiếu trực tiếp source. Không rebuild Graphify.
- **Schema & Backend (`EXT-22`, `CC-06`):**
  - Tạo mới 2 DocType độc lập: `DoubleT Email Template` và `DoubleT Quick Reply` (chuẩn hóa `shortcut` rỗng về `None` trong `validate()`). DocPerm: System Manager & Sales Manager CRUD; Sales User chỉ đọc.
  - `doublet_crm/api/templates.py`: 8 API endpoints (`list_*`, `save_*`, `delete_*`, `render_*`), chặn Guest `403`, chặn Sales User CRUD & render mẫu inactive `403`, allowlist placeholder engine (chống SSTI, permission-scoped context, format `quotation_total` theo `fmt_money`).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/messageTemplates.js`, `EmailTemplatePicker.vue`, `QuickReplyPicker.vue` (nút + `/shortcut`, chặn `Enter` gửi khi popover mở, an toàn IME `!isComposing`), `MessageTemplatesView.vue` (`/contact-center/templates`).
  - Tích hợp vào `QuotationForm.vue`, `QuotationEmails.vue`, `EmailActionDialog.vue`, `EmailInbox.vue`, `ZaloConversationThread.vue`, `ContactCenterInbox.vue`, `AppSidebar.vue`, `router.js`.
  - `doublet_crm/translations/vi.csv`: bổ sung bản dịch tiếng Việt cho toàn bộ chuỗi mới.
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b16-templates-quick-replies`):**
  - QA Backup (`20261216_092502`) + `bench migrate`: **PASS**.
  - Backend focused + regression (**45/45 PASS**): `test_message_templates` **4/4**, `test_email_inbox` **16/16**, `test_quotation_email` **10/10**, `test_zalo_inbox` **15/15**.
  - Frontend focused (`messageTemplates.test.mjs`, `translation.test.mjs`): **PASS 8/8**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`2532` modules, `49.37s`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Review & Scoped diff:** [B16_EXT_REVIEW.md](reviews/B16_EXT_REVIEW.md), `/tmp/b16-templates-quick-replies-review.diff`.

---

# CURRENT_TASK — Worktree `ext30-recurring-renewal-deals`

- **Batch / Luồng:** `EXT-30` · Recurring / Renewal Deals (*Tạo Deal định kỳ cho khách gia hạn*)
- **Owner:** Tuyền | **Branch:** `feat/ext30-recurring-renewal-deals` | **Baseline:** `origin/main` (`373674e`)
- **Cập nhật gần nhất:** 16/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/ext30-recurring-renewal-deals-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [EXT30_REVIEW.md](reviews/EXT30_REVIEW.md))

## Checkpoint EXT-30 IMPLEMENT → HANDOFF (16/12/2026)
- **Graphify:** `USED` — truy vấn có scope trên `graphify-out/graph.json` (`10,178 nodes`, `doublet_deal`, `hooks.py`, `permissions.py`, `scheduler`) và `frontend/graphify-out/graph.json` (`3,298 nodes`, `DealDetailView`, `DoubleTDealInfoPanel`, `DoubleTDealKanban`, `DealsView`, `DealCreateModal`, `DealCreateView`); đối chiếu source trực tiếp. Không rebuild Graphify.
- **Schema & Backend (`EXT-30`):**
  - Mở rộng additive `DoubleT Deal` (`is_recurring`, `renewal_interval`, `renewal_interval_days`, `renewal_lead_days`, `next_renewal_date`, `renewal_status`, `renewal_target_stage`, `renewal_end_date`, `renewed_from_deal`, `renewal_root_deal`, `renewal_cycle_no`, `renewal_key` `unique=1` chuẩn hóa rỗng về `None`) và tạo mới `DoubleT Renewal Log`.
  - `doublet_crm/api/recurring_deals.py` + `hooks.py` (`daily` scheduler `process_due_renewals`): tạo Deal gia hạn idempotent (`for_update=True` + `renewal_key` + `UniqueValidationError`), chỉ tự sinh khi Deal nguồn `WON` & tới hạn `lead_days`, kế thừa Customer/Owner/Currency (tính lại tỷ giá mới)/B06/B07 (lọc contact đọc được)/EXT-05 (không copy Quotation/Order), tự kích hoạt B08 Playbook và gửi `Notification Log`.
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/recurringDeal.js`, `frontend/src/components/Deal/DealRenewalSection.vue`, `DoubleTDealInfoPanel.vue`, `useDoubleTDeals.js`, `dealFilters.js`, `DealsView.vue`, `DoubleTDealKanban.vue`.
  - `doublet_crm/translations/vi.csv`: bổ sung 45 chuỗi tiếng Việt cho `EXT-30`.
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/ext30-recurring-renewal-deals`):**
  - QA Backup (`20261216_090035`) + `bench migrate`: **PASS**.
  - Backend focused + regression (**58/58 PASS**): `test_recurring_deals` **5/5**, `test_doublet_deal` **29/29**, `test_doublet_deal_kanban` **14/14**, `test_doublet_deal_contacts` **4/4**, `test_stage_playbook` **6/6**.
  - Frontend focused (`recurringDeal.test.mjs`, `dealContacts.test.mjs`, `stagePlaybook.test.mjs`, `translation.test.mjs`): **PASS 17/17**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2528 modules, `1m 6s`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Review & Scoped diff:** [EXT30_REVIEW.md](reviews/EXT30_REVIEW.md), `/tmp/ext30-recurring-renewal-deals-review.diff`.

---

# CURRENT_TASK — Worktree `b08-stage-playbook-autotask`

- **Batch / Luồng:** `B08 · Stage Playbook & Auto-Task on Stage Change` (`EXT-17`, `EXT-29`)
- **Branch:** `feat/b08-stage-playbook-autotask`
- **Baseline:** `origin/main` (sau B07 `EXT-02`)
- **Cập nhật gần nhất:** 16/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b08-stage-playbook-autotask-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [B08_REVIEW.md](reviews/B08_REVIEW.md))

## Checkpoint B08 Stage Playbook & Auto-Task IMPLEMENT → HANDOFF (16/12/2026)
- **Graphify:** `USED` — truy vấn có scope trên `graphify-out/graph.json` (`10178 nodes`, `doublet_deal_stage`, `doublet_deal`, `doublet_task`, `kanban`) và `frontend/graphify-out/graph.json` (`3298 nodes`, `DealDetailView`, `DoubleTDealInfoPanel`, `DoubleTDealKanban`, `DealsView`, `Tasks`); đối chiếu source trực tiếp. Không rebuild Graphify.
- **Schema & Backend (`EXT-17`, `EXT-29`):**
  - Tạo mới `DoubleT Deal Stage Step` (child table trên `DoubleT Deal Stage`) và `DoubleT Stage Automation Log`; mở rộng additive `DoubleT Deal Stage` (`playbook_summary`, `playbook_steps`) và `DoubleT Task` (`playbook_stage`, `playbook_step_key`, `automation_key` `unique=1` `read_only=1`).
  - `doublet_crm/api/stage_playbook.py` + `doublet_deal.py` (`after_insert`, `on_update`): `evaluate_stage_auto_tasks` tạo Task idempotent qua `automation_key`, bắt `UniqueValidationError`/`DuplicateEntryError`, giữ nguyên quyền actor khi `DoubleT Task.insert()` (log `Skipped Permission` nếu thiếu quyền), ghi `DoubleT Stage Automation Log` bằng system audit log (`ignore_permissions=True`), `save_stage_playbook` cho `Sales Manager`/`System Manager` sửa hẹp playbook (`403` với `Sales User`/`Guest`).
- **Frontend & i18n (`UI_DESIGN_STANDARD.md` v1.0):**
  - `frontend/src/utils/stagePlaybook.js`, `frontend/src/components/Deal/DealPlaybookSection.vue`, `frontend/src/pages/StagePlaybooksView.vue`, `DoubleTDealInfoPanel.vue`, `DealDetailView.vue`, `DealsView.vue`, `router.js`.
  - `doublet_crm/translations/vi.csv`: bổ sung 48 chuỗi tiếng Việt cho B08.
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b08-stage-playbook-autotask`):**
  - QA Backup (`20261216_083911`) + `bench migrate`: **PASS**.
  - Backend focused + regression (**71/71 PASS**): `test_stage_playbook` **6/6**, `test_doublet_deal` **29/29**, `test_doublet_deal_kanban` **14/14**, `test_doublet_deal_contacts` **4/4**, `test_doublet_task` **18/18**.
  - Frontend focused (`stagePlaybook.test.mjs`, `dealContacts.test.mjs`, `translation.test.mjs`): **PASS 13/13**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2526 modules, `56.73s`; đã gỡ symlink `node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Review & Scoped diff:** [B08_REVIEW.md](reviews/B08_REVIEW.md), `/tmp/b08-stage-playbook-autotask-review.diff`.

---

# CURRENT_TASK — Worktree `b07-contact-role`

- **Batch / Luồng:** `B07` · Contact Role (`EXT-02` unlocked; `EXT-28` Custom Fields & Tags out of scope)
- **Owner:** Tuyền | **Branch:** `feat/b07-contact-role` | **Baseline:** `origin/main` (`9a49127`)
- **Cập nhật gần nhất:** 16/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b07-contact-role-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [B07_REVIEW.md](reviews/B07_REVIEW.md))

## Checkpoint B07 Contact Role IMPLEMENT → HANDOFF (15/12/2026)
- **Graphify:** `USED` — truy vấn có scope trên `graphify-out/graph.json` (`10178 nodes`, `doublet_deal`, `doublet_contact`) và `frontend/graphify-out/graph.json` (`3298 nodes`, `DealDetailView`, `DoubleTDealInfoPanel`) qua Python (CLI `graphify` chưa cài trên Windows Python, WSL bị sandbox chặn); đối chiếu source trực tiếp. Không rebuild Graphify.
- **Schema & Backend (`EXT-02`):**
  - Tạo Child Table DocType `DoubleT Deal Contact` (`contact`, `role`, `is_primary`, `notes`) và thêm field additive `deal_contacts` (`permlevel: 2`) vào `DoubleT Deal` (giữ nguyên tương thích `DoubleT Deal.contact`).
  - `doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.py`: thêm `DEAL_CONTACT_ROLES` (6 vai trò) và `_validate_deal_contacts()` kiểm tra quyền `read` trên `DoubleT Contact`, khớp `Company` với Deal `COMPANY`, chặn trùng `(contact, role)`, chặn nhiều `is_primary=1`.
  - `doublet_crm/api/deal_contacts.py`: `get_deal_contacts` & `save_deal_contacts` kiểm tra Guest `403`, `deal.check_permission("read"/"write")`, `permlevel 2` của `deal_contacts` và quyền `read` từng `DoubleT Contact`.
- **Frontend & i18n:**
  - `frontend/src/utils/dealContacts.js`, `frontend/src/components/Deal/DealContactsSection.vue`, `frontend/src/components/Deal/DoubleTDealInfoPanel.vue`: hiển thị tại Right Sidebar (dưới **Related**), lọc Contact theo Company, badge vai trò + `Primary`, trạng thái loading/empty/error/403.
  - `doublet_crm/translations/vi.csv`: bổ sung 25 chuỗi tiếng Việt (nhãn UI, 6 vai trò, empty state, lỗi validation/RBAC).
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b07-contact-role`):**
  - QA Backup (`20261215_115437`) + `bench migrate`: **PASS**.
  - Backend focused: `test_doublet_deal_contacts` **4/4 PASS**, regression `test_doublet_deal` **29/29 PASS** (**33/33 PASS**).
  - Frontend focused: `node --test frontend/tests/dealContacts.test.mjs` **5/5 PASS**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2523 modules, 53.81s).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Review & Scoped diff:** [B07_REVIEW.md](reviews/B07_REVIEW.md), `/tmp/b07-contact-role-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`, `graphify-out/**` và các file dirty có sẵn ngoài scope).

---

# CURRENT_TASK — Worktree `ux02-vi-localization`

- **Batch / Luồng:** `Chặng 2 · Việt hóa UI phần Tuyền` (`UX-02`)
- **Owner:** Tuyền | **Branch:** `feat/ux02-vi-localization` | **Baseline:** `main` (`0eb9e42`)
- **Cập nhật gần nhất:** 14/12/2026
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b08-stage-playbook-autotask-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`; đã đồng bộ [FEATURE_STATUS.md](tracking/FEATURE_STATUS.md) & [B08_REVIEW.md](reviews/B08_REVIEW.md))

## Checkpoint UX-02 IMPLEMENT → HANDOFF (14/12/2026)
- **Graphify:** Frontend `USED` + `FALLBACK` (`frontend/graphify-out/graph.json`, `3298 nodes`, `5872 links`, query `translation i18n AppSidebar LayoutHeader pagination` → định vị `translation.js`, `AppSidebar.vue`, `LayoutHeader.vue`; 40 file mới hơn snapshot nên đã đối chiếu trực tiếp trong `frontend/src/`); Root `USED` (`graphify-out/graph.json`, query `translate get_messages_for_boot doublet_crm.py boot locale language` → định vị `doublet_crm/www/doublet_crm.py`, `doublet_crm/test_ui_boot.py`). Không rebuild Graphify.
- **Hạ tầng i18n & Language Switcher:**
  - `doublet_crm/www/doublet_crm.py` (`get_boot`): bổ sung `"lang"` vào boot payload (`getattr(frappe.local, "lang", None) or frappe.db.get_default("lang") or "en"`).
  - `frontend/src/main.js`: nạp `setConfig('translatedMessages', window.translated_messages || {})` và đồng bộ `document.documentElement.lang = String(window.lang)`.
  - `frontend/src/translation.js`: tách pure helper `translateMessage()`, guard `if (!replace) return message`, fallback `window.translated_messages`.
  - `frontend/src/components/UserDropdown.vue`: bọc `__()` cho `Frappe Desk`, `Switch Theme`, `Log out` và thêm nút chuyển nhanh ngôn ngữ (`Ngôn ngữ: Tiếng Việt / Language: English`) cập nhật `User.language` (`vi`/`en`) rồi reload trang.
  - `frontend/src/utils/index.js`: bọc an toàn `timeAgo()` qua `globalThis.__` (`Just now`, `{0}m ago`, `{0}h ago`, `{0}d ago`).
- **Rà soát & bọc `__()` các chuỗi còn sót (phạm vi Tuyền, 0 file scope Thư):**
  - Shell & Common: `ViewBreadcrumbs.vue`, `recordErrors.js`.
  - CRM lõi: `useDoubleTLeads.js`, `useDoubleTContacts.js`, `useDoubleTCompanies.js`, `useDoubleTDeals.js`, `LeadsView.vue`, `FrappeLead.vue`, `LeadCreateModal.vue`, `DoubleTConvertToDealModal.vue`, `DoubleTEntityDetail.vue`, `DoubleTLeadInfoPanel.vue`, `DoubleTContactInfoPanel.vue`, `DoubleTDealInfoPanel.vue`, `Activities.vue`.
  - Bán hàng & Hoạt động & Tích hợp: `useDoubleTProducts.js`, `QuotationForm.vue`, `OrderForm.vue`, `SharedNotes.vue`, `WooCommerceSettings.vue`, `N8nSettings.vue`.
- **Từ điển tiếng Việt chuẩn Frappe (`doublet_crm/translations/vi.csv`):**
  - **2,041 dòng** UTF-8 CSV (0 missing keys, 0 placeholder mismatches) phủ 100% chuỗi `__()` toàn `frontend/src/` (bao gồm Chặng 1 Quick-Wins, Activities/Attachments/Comments, và toàn bộ chuỗi đã bọc `__()` của Dashboard/Reports/Contact Center mà **không sửa** file `.vue`/`.js` của Thư). Giữ nguyên thuật ngữ kỹ thuật (`Kanban`, `Pipeline`, `UTM`, `SKU`, `Webhook`, `API`, `PDF`, `WooCommerce`, `n8n`, `AI Copilot`) và giữ nguyên tên field DB, route, enum API.
- **Verification:**
  - Frontend tests (`frontend/tests/translation.test.mjs` 4/4 + 17 file regression): **PASS 88/88** (`translation.test.mjs` chạy lại sau vá cuối: **PASS 4/4**).
  - Backend boot test (`bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_ui_boot`): **PASS 3/3** (không đổi schema, không cần `bench migrate`).
  - Production `vite build --base=/assets/doublet_crm/frontend/` & `clear-cache` / `clear-website-cache` (`doublet.localhost`): **PASS** (`built in 44.09s`; đã gỡ symlink `frontend/node_modules`).
  - Manual Browser QA (Chrome `100%` & `390px`): **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).
- **Scoped diff:** `/tmp/ux02-vi-localization-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`, `frontend/graphify-out/**`). **0 file** thuộc scope Thư.

---

# CURRENT_TASK — Worktree `sales-quick-wins`

- **Batch / Luồng:** `Chặng 1 · Sales Quick-Wins` (`EXT-34`, `EXT-03`, `NEW-01`, `EXT-10`)
- **Owner:** Tuyền | **Branch:** `feat/sales-quick-wins` | **Baseline:** `origin/main` (`d01c4bc`)
- **Cập nhật gần nhất:** 14/12/2026
- **Trạng thái:** `HANDOFF` (Chờ review & Manual Browser QA Chrome `100%` & `360px`)

## Checkpoint Sales Quick-Wins IMPLEMENT → HANDOFF (14/12/2026)
- **Graphify:** Frontend `USED` (`frontend/graphify-out/graph.json`, 3298 nodes, query `DoubleTDealKanban ContactDetailView QuotationForm Tasks filter status priority due reset badge` → định vị `DoubleTDealKanban.vue`, `DealsView.vue`, `Tasks.vue`, `QuotationForm.vue`, `ContactDetailView.vue`); Root `FALLBACK` (`graphify-out/graph.json`, 10178 nodes, query `kanban deal task overdue` / `quotation revision amended_from status` không trả về node `kanban.py` / `doublet_quotation.py` → đối chiếu trực tiếp source theo chỉ định). Không rebuild Graphify.
- **EXT-10 (Task filters):**
  - `frontend/src/utils/taskFilters.js` + `frontend/tests/taskFilters.test.mjs`: `TASK_STATUSES`, `TASK_PRIORITIES`, `TASK_DUE_FILTERS`, `parseTaskFilterQuery`, `buildTaskFilters`, `buildTaskFilterQuery`, `isDefaultTaskFilter`.
  - `frontend/src/pages/Tasks.vue`: thêm bộ lọc `Priority` (All/Low/Medium/High/Urgent), đồng bộ `status` & `priority` lên URL query, thêm nút `Reset` & `aria-label`; nâng cấp UI/UX (`bg-gray-50/70` surface layering, 3 KPI cards có icon + `tabular-nums` + skeleton chống giật layout, select chuẩn `h-9 rounded-md`, batch fetch tên thật cho `Related Record` & `full_name` cho `Assigned To`, `break-words`/`line-clamp-2`, card layout `< 640px`).
- **EXT-34 (Kanban overdue task counter):**
  - `doublet_crm/kanban.py` (`get_overdue_task_counts`): tính số `DoubleT Task` quá hạn (`due_date < now_datetime()`, `status not in ("Done", "Canceled")`) theo từng Deal, kiểm quyền `DoubleT Deal` & `DoubleT Task` qua `frappe.get_list`, chặn `Guest` (`403`) và validate payload (cap 500).
  - `doublet_crm/doublet_crm/doctype/doublet_deal/test_doublet_deal_kanban.py`: bổ sung 3 test cases (14/14 PASS).
  - `frontend/src/utils/dealOverdue.js` + `frontend/tests/dealOverdue.test.mjs`, `frontend/src/pages/DealsView.vue`, `frontend/src/components/DoubleTDealKanban.vue`: hiển thị badge đỏ nhỏ kèm icon `alert-circle`, `title` & `aria-label` trên thẻ Deal Kanban.
- **EXT-03 (Returning customer badge):**
  - `doublet_crm/api/history.py` (`get_returning_customer_status`): read-only (không đổi schema), đếm `DoubleT Order` (`status != "Cancelled"`) và `DoubleT Deal` (`stage_type = "WON"`) trên tập dữ liệu đã scope theo quyền (`None` khi thiếu quyền read, không coi unknown là 0); đạt ngưỡng `>= 2` ở một trong hai chỉ số → `is_returning=True`.
  - `doublet_crm/test_history.py`: bổ sung test Orders/Won Deals/permissions/Guest 403 (12/12 PASS).
  - `frontend/src/utils/returningCustomer.js` + `frontend/tests/returningCustomer.test.mjs`, `frontend/src/pages/ContactDetailView.vue`: hiển thị badge xanh lá `Returning Customer` kèm tooltip số liệu (`—` nếu restricted).
- **NEW-01 (Quotation revision):**
  - `doublet_crm/doublet_crm/doctype/doublet_quotation/doublet_quotation.json`: thêm field additive `revision_of` (`Link → DoubleT Quotation`, `read_only=1`, `no_copy=1`, `search_index=1`).
  - `doublet_crm/doublet_crm/doctype/doublet_quotation/doublet_quotation.py`: thêm `create_revision(name)` (`POST`), cho phép `Sent` (gồm đã hết hạn) & `Rejected`, khóa dòng chống tạo trùng Draft, sao chép khách/Deal/Price List/template/terms/notes/dòng sản phẩm (giữ `unit_price` & chiết khấu), ngày mới `today` + `valid_until = today + validity gốc`, kiểm quyền read/create và khóa `revision_of` khỏi sửa tay.
  - `doublet_crm/doublet_crm/doctype/doublet_quotation/test_doublet_quotation.py`: bổ sung 2 test cases (27/27 PASS).
  - `frontend/src/utils/quotation.js` (`canCreateRevision`), `frontend/tests/quotation.test.mjs`, `frontend/src/pages/QuotationForm.vue`: nút `Create Revision` + Dialog xác nhận + chip `Revision of ...` & danh sách `Revisions: ...` link 2 chiều.
- **Verification (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/sales-quick-wins`):**
  - QA Backup (`20261214_075658`) + `bench --site baseline-qa-v2.localhost migrate`: **PASS**.
  - Backend focused (**103/103 PASS**): `test_doublet_deal_kanban` **14/14**, `test_history` **12/12**, `test_doublet_quotation` **27/27**, regression `test_doublet_deal` **29/29**, `test_doublet_order` **21/21**.
  - Frontend focused (**25/25 PASS**): `taskFilters.test.mjs` (chạy lại sau nâng cấp UI `Tasks.vue`: **3/3 PASS**), `dealOverdue.test.mjs`, `returningCustomer.test.mjs`, `quotation.test.mjs`, `dealsResource.test.mjs`, `permissions.test.mjs`.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (`built in 51.31s`; đã gỡ symlink `frontend/node_modules`).
  - Manual Browser QA (Chrome `100%` & `360px`): **NOT RUN**.
- **Scoped diff:** `/tmp/sales-quick-wins-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`, `frontend/graphify-out/**`). **0 file** thuộc scope Thư.

---

# CURRENT TASK — B13-2 n8n Workflow #2 (Follow-up, Aftercare Email & AI KPI Telegram) · FINALIZED 13/12/2026

- **Batch / Luồng:** `B13-2` · n8n Workflow #2 (`NEW-02`, `REP-13`)
- **Owner:** Tuyền | **Baseline:** `main` (`cdfe539`) | **Trạng thái:** `FINALIZED` (không sửa code app CRM)
- **Triển khai:**
  - Đặc tả: [B13_2_FOLLOWUP_AI_KPI.md](integrations/B13_2_FOLLOWUP_AI_KPI.md)
  - Workflow n8n sạch secret: [workflow_doublet_followup_ai_kpi.json](integrations/workflow_doublet_followup_ai_kpi.json) — đã import & publish `active=1` trên container `n8n` (ID `B132FollowUpKpi1`, Webhook `http://localhost:5678/webhook/doublet-followup-ai-kpi`, Schedule `08:30` hằng ngày).
  - Bật `doublet_email_inbox_accounts = {"DoubleT CRM": "Administrator"}` trên `doublet.localhost` để API `doublet_crm.email_inbox.compose` gửi email chăm sóc sau mua qua mailbox `DoubleT CRM`.
- **Verification LIVE E2E (PASS 3/3 nhánh):** [B13_2_REVIEW.md](reviews/B13_2_REVIEW.md) — Nhánh 1 tạo Task `bcolshnk69`/`bco0mhhn93` & chống trùng 2/2; Nhánh 2 tạo `Communication` `bd9ca4mtcn` + `Email Queue` `bdhqb6lp4e` gửi `23521756@gm.uit.edu.vn` & chống trùng 1/1; Nhánh 3 KPI khớp 100% `dashboard.get_overview`, AI `deepseek/deepseek-v4-flash-0731` qua guardrail (`guardrail_fallback=false`), không PII, gửi Telegram `message_id=35`. Đã dọn sạch dữ liệu test tạm.

---

# CURRENT TASK — B13-1 AI Chat tư vấn khách hàng · FINALIZED 13/12/2026

- **Batch / Luồng:** `B13-1` · AI Chat tư vấn khách hàng (`EXT-24`, `R3-01`, `R3-04` · `FR-08`, `FR-29`)
- **Owner:** Tuyền | **Baseline:** `main` (`637f2bb`) | **Trạng thái:** `FINALIZED` (không sửa code app CRM)
- **Triển khai:**
  - Đặc tả: [B13_1_AI_CHAT_ADVISOR.md](integrations/B13_1_AI_CHAT_ADVISOR.md)
  - Workflow n8n sạch secret: [workflow_doublet_ai_chat_advisor.json](integrations/workflow_doublet_ai_chat_advisor.json) — đã import & publish `active=1` trên container `n8n` (ID `B131AiChatAdv001`, Public Chat URL `http://localhost:5678/webhook/doublet-ai-chat-advisor/chat`, subtitle sạch không `&amp;`).
  - Nhúng bong bóng Chat Widget vào trang bán hàng WooCommerce (`http://localhost:8081/`, HTTP 200) qua MU-Plugin `wordpress-demo-web:/var/www/html/wp-content/mu-plugins/doublet-ai-chat-widget.php`.
  - Dùng `Chat Trigger` v1.4 (`public: true`, `availableInChat: true`, `responseMode: lastNode`), bộ nhớ hội thoại theo `sessionId` qua `$getWorkflowStaticData('global')`, cơ chế **Explicit Opt-in Consent Nghị định 13/2023/NĐ-CP** (chỉ tạo Lead sau khi khách xác nhận `Đồng ý`, xóa PII khỏi session khi nhắn `Không đồng ý`), đọc `DoubleT Product` qua `http://frappe:8000` (`Host: doublet.localhost`), gọi Beeknoee LLM (`deepseek/deepseek-v4-flash-0731`), Guardrail chống bịa giá/prompt injection, chống trùng `check_duplicate_lead` và tạo `DoubleT Lead` (`source=Website`, `utm_source=ai_chat`) tự kích hoạt B21/B08b.
- **Verification LIVE E2E (PASS):** [B13_1_REVIEW.md](reviews/B13_1_REVIEW.md) — 4 ca nền (`26fl3a190h` / `26f8coun6n`) + 3 ca Consent NĐ13 (Ca A chưa đồng ý 0 Lead, Ca B từ chối xóa PII 0 Lead, Ca C xác nhận `Đồng ý` tạo `7q55m8e7rf` kèm `[NĐ13 Consent: ...]` & `7q6qg9tp3g` `http_status=200`). Đã dọn sạch dữ liệu test tạm.

---

# CURRENT TASK — B16 Email End-to-End · HANDOFF 08/12/2026

**Cập nhật 09/12.** Manual browser desktop/360 px và SCP-07 LIVE đã PASS. QUO-00001 có Email Queue Sent và PDF private. DB chưa có reply Received cùng thread. Test connection trả Connected cả hai chiều, UI đã bổ sung phản hồi tại nút. Thư kiểm lại nút và đối chiếu reply trước FINALIZE. [Evidence và Message-ID](reviews/B16_REVIEW.md)


- **Thư · SCP-07, CC-01, R2-04, SALE-07, HIST-01/02/05.** Branch `feat/b16-email-inbox-completion`, origin/main và HEAD `34c19090c8fc9015bda159db49a81df075097f50`. PR #51 đã merge. Worktree bàn giao `/home/thu/frappe-crm/b16-email-completion`.
- Đã bổ sung soạn thư theo Lead/Contact, link Needs Review, read/unread theo user, cấu hình/kiểm kết nối và retry. Thư duyệt thiếu owner vào Needs Review. Quotation Email sửa lịch sử share-only và tránh gửi lại cùng request. Dùng schema PR #51.
- **PASS** migrate, Inbox 16/16, Quotation Email 10/10, hồi quy Quotation 25/25, concurrency hai kết nối DB, HTTP role matrix, worker Redis sau commit, frontend regression/build. Site test `qa-b16-completion.localhost`.
- **BLOCKED** mailbox LIVE/QUO-00002 và EXT-22/CC-06. **NOT RUN** manual browser desktop/360 px. B03 aggregate thuộc Tuyền. Chờ review và manual trước FINALIZE. [Review record và hướng dẫn](reviews/B16_REVIEW.md).

# CURRENT_TASK — Worktree `b06-campaign-utm`

- **Batch / Luồng:** `B06` · Campaign & UTM Tracking (`X-01`)
- **Owner:** Tuyền | **Branch:** `feat/b06-campaign-utm` | **Baseline:** `main`
- **Cập nhật gần nhất:** 10/12/2026
- **Trạng thái:** `FINALIZED` (Manual Browser QA Chrome `100%` & `390px` **PASS 4/4** luồng; sẵn sàng Tuyền commit/push & mở PR merge `main`)

## Checkpoint B06 IMPLEMENT → HANDOFF (10/12/2026)
- **Graphify:** `USED` — đã truy vấn `graphify-out/graph.json` (`10178 nodes`, `doublet_lead doublet_deal convert_to_deal campaign utm lead_source`) và `frontend/graphify-out/graph.json` (`3298 nodes`, `LeadsView DealsView FrappeLead DealDetailView LeadCreateModal DealCreateModal campaign sidebar router`); đối chiếu source trực tiếp. Không rebuild Graphify.
- **Backend:**
  - Tạo mới DocType `DoubleT Campaign` (`campaign_name`, `campaign_code` slug unique, `status` `Draft/Active/Paused/Completed`, `start_date`, `end_date`, `budget`, `description`; DocPerm: System Manager & Sales Manager CRUD, Sales User read-only, Guest 403).
  - Bổ sung 6 trường additive (`campaign`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) vào `DoubleT Lead` & `DoubleT Deal`; chuẩn hóa UTM & kiểm quyền `read` trên `DoubleT Campaign`; `convert_lead()` tự động kế thừa 6 trường sang `DoubleT Deal`.
  - Tạo mới `doublet_crm/api/campaigns.py` (`get_campaign_stats` với `methods=["GET", "POST"]` tương thích `frappe-ui` `call()`, `save_campaign`, `delete_campaign`): thống kê số Lead, số Deal, Won Deal và giá trị Deal **permission-scoped** qua `frappe.get_list(...)` (không bypass quyền bằng raw SQL).
- **Frontend (`UI_DESIGN_STANDARD.md` v1.0):**
  - Tạo mới `CampaignsView.vue` (`/campaigns` + link `AppSidebar.vue` gated theo quyền `read`, surface layering `bg-gray-50/70`, KPI conversion rate/ROI, skeleton chống giật layout, mobile cards `<640px`), `CampaignModal.vue`, `CampaignAttributionSection.vue` (hiển thị Campaign pill link + UTM tags gọn, dùng chung cho `DoubleTLeadInfoPanel.vue` & `DoubleTDealInfoPanel.vue`), `frontend/src/utils/campaigns.js`.
  - Vá hiển thị hash ID trên dropdown `DoubleT Campaign` trong `frontend/src/utils/pagedLookup.js` (`lookupRequest`/`lookupOption`), `frontend/src/components/Controls/Link.vue` và `doublet_campaign.json` (`show_title_field_in_link: 1`).
  - Bổ sung chọn Campaign & nhóm thu gọn UTM Tracking vào `LeadCreateModal.vue`, `DealCreateModal.vue`; bổ sung cột/bộ lọc Campaign & UTM (kèm drill-down query `?campaign=...`) vào `LeadsView.vue`, `useDoubleTLeads.js`, `DealsView.vue`, `useDoubleTDeals.js`, `dealFilters.js`.
- **Verification:**
  - QA Backup (`20261210_131650`) + `bench --site baseline-qa-v2.localhost migrate` (`PYTHONPATH=/workspace/worktrees/b06-campaign-utm`): **PASS**.
  - Backend focused: `test_doublet_campaign` **5/5** (gồm HTTP GET/POST & Guest 403), `test_doublet_lead` **21/21**, `test_doublet_deal` **29/29** — **PASS 55/55**.
  - Frontend focused (`campaigns.test.mjs`, `pagedLookup.test.mjs`, `dealContext.test.mjs`, `permissions.test.mjs`): **PASS 19/19**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2515 modules, 59.15s; đã gỡ symlink `frontend/node_modules`, đã clear cache `baseline-qa-v2.localhost`).
  - Manual Browser QA (Chrome `100%` & `390px`): **PASS 4/4 luồng** (CRUD Campaign + UI mới, dropdown Campaign hiển thị tên/slug không lộ hash, Lead→Deal UTM inheritance, Stats/Drill-down List & Kanban, Permission Sales User read-only & Guest 403).
- **Đồng bộ docs (`FINALIZE`):** `docs/reviews/B06_REVIEW.md`, `docs/CURRENT_TASK.md`, `docs/tracking/FEATURE_STATUS.md` (`X-01`).
- **Scoped diff:** `/tmp/b06-campaign-utm-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`, `graphify-out/**`, `frontend/graphify-out/**`).

---

## E2E Self-Verification (`doublet.localhost` <-> WooCommerce local, 10/12/2026)
- **Hạ tầng & Flag:** `woocommerce_allow_local_http=1`, `sites/currentsite.txt=doublet.localhost`, `host.docker.internal` (`172.19.0.1`) thông 2 chiều (`8000` <-> `8081`).
- **Connection & Catalog:** `4a692db11e7e5329ef2c2586835a9848` (`DoubleT CRM`, `enabled=1`, `webhook_verified_at=2026-12-10 15:25:28.686670`); Catalog sync match `external_product_id=27` <-> `PRD-00003` (`is_active=1`).
- **E2E Order #39:** `order.created` (`ks6lapfan4`, `Success`, `15:25:23`) & `order.updated` (`kt8kuiahc3`/`ktmufrcmb7`, `Success`, `15:25:27`–`15:25:28`) -> tạo `DoubleT Contact` `ks4li5r0q0` (`khach-test-woo@example.com`) & `DoubleT Order` `ORD-00002` (`Draft`, `80.0 USD`, `external_order_id=39`) — **PASS**.

## Checkpoint B12 Local Config & Credential UX (10/12/2026)
- **Backend (`doublet_woocommerce_connection.py` & `test_doublet_woocommerce_connection.py`):**
  - Thêm helper `is_local_http_allowed()` trả về `True` khi `site.startswith(("qa-", "baseline-qa-", "test-"))` hoặc `bool(frappe.conf.get("woocommerce_allow_local_http"))`.
  - Thay cả 3 chỗ kiểm tra `approved_qa` / `site.startswith(...)` trong `normalize_delivery_base_url`, `normalize_rest_base_url` và `DoubleTWooCommerceConnection.validate` bằng `is_local_http_allowed()`, cho phép site local/demo bật cờ `woocommerce_allow_local_http=1` dùng HTTP + `host.docker.internal` trong khi mặc định vẫn khóa HTTPS.
  - Bổ sung unit test `test_local_http_flag_allows_http_and_docker_internal_on_regular_site` cho site thường (`doublet.localhost`) khi bật/tắt cờ.
- **Backend Round 2 (`woocommerce_catalog.py`, `woocommerce_media.py`, `test_woocommerce_catalog.py`, `test_woocommerce_media.py`):**
  - Tái sử dụng `is_local_http_allowed()` từ `doublet_woocommerce_connection.py` thay cho `_site_is_approved_qa()`, giữ nguyên chặn HTTP/private host khi tắt cờ ở Production.
  - Cập nhật & bổ sung unit test chứng minh `woocommerce_allow_local_http=1` cho phép `_rest_get`, `media_target` và `_resolve_target` dùng `http://host.docker.internal:8081` trên `doublet.localhost` và chặn khi tắt cờ.
- **Frontend (`WooCommerceSettings.vue` & `wooSettings.test.mjs`):**
  - Thêm nút toggle ẩn/hiện (icon `eye` / `eye-off`, kèm `aria-label`, `title`, `aria-pressed`) trong 2 ô **REST consumer key** và **REST consumer secret** (dùng chung cho cả `Set up WooCommerce` và `Connection settings`), reset về ẩn khi đổi/tạo mới connection, không làm lộ secret đã lưu từ backend.
- **Docs:** ghi chú cờ `woocommerce_allow_local_http` trong `docs/testing/B12_WOOCOMMERCE_MANUAL.md`.

---

# CURRENT_TASK — Worktree `b02b-ui-ux-final`

- **Batch / Luồng:** `B02b` · Navigation & Sales Regression — Hồi quy & Nâng cấp UI/UX CRM/Sales (`FR-01`, `FR-04`, `CRM-01`, `CRM-04`, `CRM-09`, `CRM-10`, `SALE-01..11`, `ORD-01..07`, `UX-01`)
- **Owner:** Tuyền | **Branch:** `feat/b02b-ui-ux-final` | **Baseline:** `origin/main` (`daf1417484aca31dc707a08a5bbaa44a87b9535c`)
- **Trạng thái:** `HANDOFF` (Chờ review & Manual Browser QA Chrome `100%` / `360px`)
- **Cập nhật gần nhất:** 09/12/2026

## Checkpoint B02b Unified Create Modals & Full UI/UX Sweep (09/12/2026)
- **Unified Create Modals:**
  - Tạo mới `DealCreateModal.vue`, `ContactCreateModal.vue`, `CompanyCreateModal.vue` (`size="2xl"`, form 2 cột `h-9`, `Link size="control"`, validate inline, `active:scale-[0.98]`); nâng cấp `LeadCreateModal.vue` lên `size="2xl"`.
  - Gắn vào `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue` (`CompanyDetailView`); giữ nguyên routes `/deals/new`, `/contacts/new`, `/companies/new`.
- **Company Detail & Timeline:**
  - `CustomerTimelinePanel.vue`: đổi filter pills sang `flex-wrap` để đủ 8 pill (`All`, `Sales`, `Email`, `Zalo OA`, `Calls`, `Tasks`, `Notes`, `Appointments`) không bị cắt thành pill trắng rỗng.
  - `DoubleTEntityDetail.vue`: thiết kế lại cột trái `lg:grid-cols-[360px_minmax(0,1fr)]`, header ngang Avatar + Tên + ID, grid 2 cột cho trường ngắn, `rounded-xl`, `tabular-nums`, `h-9` edit inputs.
- **Full CRM/Sales Sweep:** `DoubleTDealKanban.vue`, `ProductCategoriesView.vue`, `QuotationTemplatesView.vue`, `AppointmentModal.vue`, `DoubleTContactDataPanel.vue`, `LeadsView.vue`, `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`.
- **Verification:** Frontend focused **PASS 45/45**; Production Vite build **PASS** (2511 modules, 1m 18s); Backend (`test_doublet_lead` 21/21, `test_doublet_deal` 29/29, `test_doublet_quotation` 25/25, `test_doublet_order` 21/21, `test_sales_activities` 8/8) **PASS**; Manual Chrome (`100%` & `360px`): **NOT RUN**.
- **Scoped diff:** `/tmp/b02b-ui-ux-review.diff` (bao gồm cả 2 đợt trên `feat/b02b-ui-ux-final`, loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`).

## Checkpoint B02b Final UI/UX (09/12/2026)
- **Graphify:** `USED` — đã truy vấn `frontend/graphify-out/graph.json` (`3298 nodes`, `Contact Company Lead Deal Quotation Order Link lookup pagination breadcrumb`) và `graphify-out/graph.json` (`10178 nodes`, `doublet_lead doublet_deal doublet_quotation doublet_order doublet_pricing doublet_appointment search_link permission`); đối chiếu source trực tiếp trong phạm vi CRM/Sales. Không rebuild Graphify.
- **R2-F01 → R2-F04:**
  - `R2-F01` & `R2-F04`: `frontend/src/utils/pagedLookup.js` (`createPagedLookupController`), `frontend/src/components/Controls/Link.vue` (`:max-options="paged ? Math.max(26, pagedOptions.length) : 20"`), `frontend/tests/pagedLookup.test.mjs` (load pages 2/3, reset on query/context switch, ignore late responses).
  - `R2-F02`: `frontend/src/pages/QuotationForm.vue` & `OrderForm.vue` (`dealFilters` thêm `contact` khi Company đã chọn đại diện; `selectDeal` kiểm tra `dealsForCustomer` trước khi áp dụng và không ghi đè Contact/Company).
  - `R2-F03`: `doublet_crm/doublet_crm/doctype/doublet_quotation/quotation_email.py` (`next_start` trong `get_quotation_email_context`), `frontend/src/pages/QuotationForm.vue` (`emailContext.nextStart` + dedupe).
- **UI/UX Polish CRM/Sales (`UI_DESIGN_STANDARD.md`):**
  - `frontend/src/components/frappe-ui/Autocomplete.vue` (size `control` `h-9 rounded-md text-sm leading-normal`, bỏ `h-7` cứng), `QuotationForm.vue`, `OrderForm.vue`, `DealCreateView.vue`, `AppointmentsView.vue`, `ProductsView.vue`, `PriceListsView.vue`, `QuotationsView.vue`, `OrdersView.vue`, `ProductModal.vue` (`h-9` + `rounded-md` cho control/select/input, `rounded-xl` cho card/table, `tabular-nums` + căn phải cột tiền/số, `overflow-x-auto` cho `360px`, `active:scale-[0.98]`).
- **Verification:**
  - Frontend focused (`pagedLookup`, `dealContext`, `quotation`, `productCatalog`, `salesCompletion`, `permissions`, `dealsResource`): **PASS 35/35**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2508 modules, 41.90s; đã gỡ symlink `frontend/node_modules`).
  - Backend (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b02b-ui-ux-final`): `test_doublet_lead` **21/21**, `test_doublet_deal` **29/29**, `test_doublet_quotation` **25/25**, `test_doublet_order` **21/21**, `test_pricing` **15/15**, `test_sales_activities` **8/8**, `test_quotation_email` **8/9** (1 pre-existing FAIL `test_record_histories_follow_saved_links_and_isolate_same_customer_deals`).
  - Manual Browser QA (Chrome `100%` & `360px`): **NOT RUN**.
- **Scoped diff:** `/tmp/b02b-ui-ux-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`).

---

# CURRENT_TASK — Worktree `integrations-ui-polish`

- **Batch / Luồng:** UI Polish — Integrations Hub, WooCommerce & n8n Settings (`R2-05`, `R3-01`, `R3-05`)
- **Owner:** Tuyền | **Branch:** `feat/integrations-ui-polish` | **Baseline:** `origin/main` (`ec9e6865b5fc621246c8d8f142d75d6c5d178139`)
- **Trạng thái:** `HANDOFF` (Chờ migrate trên site/container mount worktree `integrations-ui-polish` và Manual Browser QA)
- **Cập nhật gần nhất:** 09/12/2026

## Checkpoint Integrations UI Polish (09/12/2026)
- **Graphify:** `FALLBACK` — đã truy vấn `graphify-out/graph.json` (`10178 nodes`, `DoubleT n8n Settings workflow_url doublet_n8n_settings api n8n WooCommerce` và `n8n`) và `frontend/graphify-out/graph.json` (`3298 nodes`, `IntegrationsHub IntegrationProviderCard WooCommerceSettings N8nSettings` và `Integrations`); snapshot chưa có các node B21/B12 mới nên đã đối chiếu trực tiếp source trong scope. Không rebuild Graphify.
- **Backend (`workflow_url`):**
  - `doublet_crm/doublet_crm/doctype/doublet_n8n_settings/doublet_n8n_settings.json`: thêm field tùy chọn `workflow_url` (`Data`, label `n8n Workflow URL`, length 500).
  - `doublet_crm/doublet_crm/doctype/doublet_n8n_settings/doublet_n8n_settings.py`: thêm `validate_workflow_url()` (rỗng hoặc `http://`/`https://` hợp lệ, không credentials/whitespace), gọi an toàn qua `self.get("workflow_url")`/`self.set(...)` trong `validate()`.
  - `doublet_crm/api/n8n.py`: serialize & lưu `workflow_url` trong `_serialize_settings` / `save_settings`.
  - `doublet_crm/test_n8n.py`: thêm `test_workflow_url_save_load_and_validation`.
- **Frontend (`UI_DESIGN_STANDARD.md` — `NAV-05`, `BTN-01/03`, `FORM-01/03`, `LIST-04`, `ERR-01`, `DATA-01`, `RES-01`, `A11Y-01/02`):**
  - `frontend/src/pages/N8nSettings.vue`: `max-w-4xl`, icon header, ô `n8n Workflow URL` + nút `Open in n8n ↗` (disable khi URL chưa hợp lệ), thanh **Pipeline Preview** 4 bước phản ánh cấu hình live, tách 2 tab `Configuration & Policy` | `Delivery Logs`, thanh trực quan hóa 3 dải điểm `Cold / Warm / Hot`, Toggle Switch cho `Enable n8n webhook` / `Enable AI Sales Copilot` / `Enable Telegram alert`, chuẩn hóa `h-9` sửa cắt chữ select `Authentication`, Delivery Logs có relative time + expandable row details.
  - `frontend/src/pages/WooCommerceSettings.vue`: `max-w-4xl`, icon header, ẩn card chọn `Connection` khi chưa có connection, đưa `Connection name *` cạnh `Store URL *`, `Advanced settings` mặc định collapsed với transition `200ms`, Stepper trực quan có số/tick hoàn tất.
  - `frontend/src/pages/IntegrationsHub.vue` & `frontend/src/components/Integrations/IntegrationProviderCard.vue`: đồng bộ `max-w-4xl`, icon cho WooCommerce/n8n/Telephony, responsive `360px`.
- **Verification:**
  - Migrate (`doublet.localhost`, `baseline-qa-v2.localhost`): `NOT RUN / BLOCKED` — container `crm-frappe-1` đang mount `/home/tuyen/frappe-crm/frappe-bench/apps/doublet_crm` ở branch `main`, chưa mount `worktrees/integrations-ui-polish`.
  - `doublet_crm.test_n8n` (trên `baseline-qa-v2.localhost` với `PYTHONPATH=/workspace/worktrees/integrations-ui-polish`): **14/15 PASS**, 1 FAIL tại `test_workflow_url_save_load_and_validation` (`get_settings()["workflow_url"] == ''` do DB chưa migrate field `workflow_url`).
  - `doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.test_doublet_woocommerce_connection`: **PASS 7/7**.
  - `node --test frontend/tests/integrationsHub.test.mjs frontend/tests/wooSettings.test.mjs`: **PASS 11/11**.
  - Production `vite build --base=/assets/doublet_crm/frontend/`: **PASS** (2508 modules, 1m 8s; đã gỡ symlink `frontend/node_modules` tạm).
  - Manual Browser QA (Chrome zoom 100% & 360px): **NOT RUN**.
- **Scoped diff:** `/tmp/integrations-ui-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`).

---

# CURRENT_TASK — Worktree `b03-sales-activity`

- **Batch / Luồng:** `B03` · Customer History (Sales/Activity & Unified Projection — phần Tuyền)
- **Branch:** `feat/b03-sales-activity`
- **Baseline:** `main` (`6707e36`, đã merge `B01`, `B02`, `B04`, `B05`, `B12`, `B16` `#51`, `B21/B08b/R3-04` `#53`)
- **Cập nhật gần nhất:** 09/12/2026
- **Trạng thái:** `FINALIZED` (Đã review `B03-F01` → `B03-F06` **ACCEPTED** & Manual Browser QA **PASS**, sẵn sàng Tuyền commit/push & mở PR merge `main`)

## Checkpoint B03 (09/12/2026)
- **Graphify:** REUSED root (`graphify-out/graph.json`, 10178 nodes, budget 3500, depth 2) và frontend (`frontend/graphify-out/graph.json`, 3298 nodes, budget 3500, depth 2); các file trong FIX round đã được chỉ định trực tiếp từ review findings và checkpoint B03.
- **Backend (`B03-F03`, `B03-F04`):** `doublet_crm/api/history.py` (`get_customer_history`, `get_customer_timeline`, tách `try...except` theo từng scope Email giữa `PermissionError` và `Exception` khác + `frappe.log_error`), `doublet_crm/test_history.py` (**PASS 11/11** trên MariaDB `baseline-qa-v2.localhost`: 8 unit tests + 3 `FrappeTestCase` integration tests có rollback sạch).
- **Frontend (`B03-F01`, `B03-F02`, `B03-F05`, `B03-F06`):** `frontend/src/utils/history.js` (route verified với `router.js`, fallback `scope_doctype`/`scope_name` cho Task/Note trên Contact/Company, `buildEmailScopesFromHistory`, `formatChannelPillCount`), `RecordEmailInbox.vue` (Deal + Deal Quotations; Company Contacts + 4 supported Email DocTypes; banner restricted/partial error rõ ràng), `CustomerTimelinePanel.vue` (`'—'` cho `restricted_channels`), `DealDetailView.vue` (`getCreatePermission('DoubleT Quotation')`), `DoubleTEntityDetail.vue` (giới hạn 3 DocType hỗ trợ), `ContactDetailView.vue`; `frontend/tests/customerHistory.test.mjs` + `permissions.test.mjs` (**PASS 13/13**); `yarn build` **PASS**.
- **Chi tiết findings:** xem bảng `B03-F01` → `B03-F06` tại [B03_REVIEW.md](reviews/B03_REVIEW.md).
- **Manual Browser QA (`http://baseline-qa-v2.localhost:8000`):** **PASS** (API Guest 403 & Console sạch; Contact 360°; Company 360°; Deal Isolation & Deal Quotation Emails; Responsive desktop & `360×844` không tràn ngang).
- **Đồng bộ docs:** `docs/reviews/B03_REVIEW.md`, `docs/CURRENT_TASK.md`, `docs/tracking/FEATURE_STATUS.md` (`CRM-05`, `EXT-31`).

---

# Previous — B21 / B08b / R3-04 n8n Lead Scoring & AI Copilot (`08/12/2026`)

- **Trạng thái lịch sử:** `FINALIZED` (Đã merge `main` `#53`)

## 1. Đã hoàn thành trên nhánh hiện tại
- **Hạ tầng nền B21 (`R3-01`, `R3-05`):**
  - Single DocType `DoubleT n8n Settings`, DocType `DoubleT n8n Log`, API `doublet_crm.api.n8n.*` chặn quyền `403` (chỉ System Manager / Administrator), ký xác thực HMAC-SHA256.
  - Trang cấu hình `frontend/src/pages/N8nSettings.vue` trong Integrations Hub (Test Connection, bảng 20 log gần nhất, nút Retry).
- **Workflow hợp nhất n8n (`R3-02`, `R3-04`):**
  - `n8n/workflow_doublet_lead_scoring_ai_copilot.json`: xác thực HMAC-SHA256, nhánh `test` trả `{"status": "ready"}`, chấm điểm 0–100đ, SLA (+24h/+4h), phân công `lead_owner → Sales Manager → Sales User → Administrator`, chống trùng Task mở, AI Sales Copilot (Beeknoee LLM) có lọc Prompt Injection, Guardrail kiểm giá/% chiết khấu và nhánh fallback `continueErrorOutput`.
- **Xác minh thực tế trên QA (`baseline-qa-v2.localhost:8000`):**
  - `Test Connection` trả `HTTP 200 OK` (`{"status": "ready"}`).
  - Gọi trực tiếp `dispatch_lead_event` (`lead.created`) trả `HTTP 200 OK`.

## 2. Lỗi phát hiện & Quyết định kiến trúc (08/12)
1. **Bug blocker trên background worker:** `logs/worker.error.log` báo `TypeError: dispatch_lead_event() missing 1 required positional argument: 'event'` do `frappe.enqueue(..., event=event)` bị Frappe nuốt tham số hệ thống `event`.
2. **Tách bạch Control Plane (CRM) — Execution Engine (n8n):** Không khóa cứng ngưỡng điểm/SLA/AI/Telegram trong n8n. CRM lưu và gửi kèm object `policy` (`warm_threshold`, `hot_threshold`, `warm_sla_hours`, `hot_sla_hours`, `enable_ai_copilot`, `enable_telegram_alert`) trong payload webhook; n8n đọc động từ `body.policy`.
3. **Định vị lại kênh thông báo (theo CS-10 & Nghị định 13/2023/NĐ-CP):**
   - **Kênh chính cho Sales:** In-app Notification (`Notification Log`) + Draft Task ngay trên `FrappeLead.vue`.
   - **Telegram (`R3-03`):** Optional Out-of-band Alert (mặc định **TẮT**) cho Manager khi có Hot Lead / lỗi đồng bộ; **không gửi PII** (chỉ gửi mã Lead, hạng điểm, link hồ sơ CRM `/doublet-crm/leads/<id>`).
4. **Tự động hóa UX:** Bỏ thao tác bấm `Refresh` tay ở `N8nSettings.vue` và F5 tay ở `FrappeLead.vue` bằng `frappe.publish_realtime` + nút **"Chạy AI / n8n"** ngay trên trang chi tiết Lead.

## 3. Việc cần làm tiếp (Next Actions)
- [ ] Fix `frappe.enqueue` trong `doublet_crm/api/n8n.py` (không dùng top-level `event=`) + unit test execute job thật.
- [ ] Bổ sung 6 trường **Automation Policy** động vào `DoubleT n8n Settings`, payload webhook, `N8nSettings.vue` và workflow `n8n/`.
- [ ] Bổ sung In-app Notification (`Notification Log`), realtime `doublet_n8n_delivery_updated` / `doublet_lead_ai_updated`, badge + nút **"Chạy AI / n8n"** trên `FrappeLead.vue`.
- [ ] Chạy `bench migrate`, focused backend/frontend tests, `yarn build`.
- [ ] Chạy Manual Browser QA trên `baseline-qa-v2.localhost:8000` (Admin cấu hình, Cold/Warm/Hot/Dedupe, Prompt Injection, AI fallback, Retry lỗi, chặn quyền `403` Sales User/Guest) → `FINALIZE` & mở PR merge `main`.

## 3b. Kết quả triển khai & kiểm thử (08/12/2026, site `baseline-qa-v2.localhost`)
- Đã làm (chờ review, chưa commit):
  - Làm sạch `n8n/workflow_doublet_lead_scoring_ai_copilot.json` và `docs/integrations/workflow_doublet_lead_scoring_ai_copilot.json` (bỏ toàn bộ token/chat_id/secret cứng, dùng `$env.DOUBLET_WEBHOOK_SECRET` / `$env.N8N_WEBHOOK_SECRET`, constant-time compare, fix guardrail kiểm tra `"chưa có dữ liệu báo giá"` / `"chưa có báo giá"` trên `summary`, `next_best_action`, `draft_message`).
  - Fix `dispatch_lead_event(lead_name, event=None, event_name=None, **kwargs)` + `trigger_lead_copilot` không truyền `event=` top-level; 6 trường Automation Policy (validate, get/save_settings, `policy` trong payload HMAC); fix `deliver_log()` giữ `Success` khi `AUTH_HMAC` + `enable_telegram_alert=0` và `test_connection()` nhận cả `"ready"` / `{"status": "ready"}`; Notification Log + realtime `doublet_lead_ai_updated` / `doublet_n8n_delivery_updated`; API `get_lead_sync_status`, `trigger_lead_copilot`; UI `N8nSettings.vue`, `FrappeLead.vue` (kèm `watch` đổi `leadId`).
- `bench backup` + `bench migrate`: **PASS** (backup `20261208_135233`).
- `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_n8n`: **PASS** (14/14 tests, 4.602s).
- `node --test tests/integrationsHub.test.mjs tests/b21TelegramWorkflow.test.mjs tests/permissions.test.mjs`: **PASS** (11/11). `scripts/test_scoring_node.js` (6/6), `scripts/test_ai_guardrail.js` (4/4): **PASS**.
- Kiểm tra JSON + HMAC + guardrail + no-PII trên `docs/integrations/workflow_doublet_lead_scoring_ai_copilot.json`: **PASS**. `vite build`: **PASS**.
- LIVE E2E 5 ca trực tiếp trên `baseline-qa-v2.localhost` (webhook thật sang n8n, không mock): **PASS** (`QA-N8N-Cold` `of4hdlgh3l` skipped 0 Task; `QA-N8N-Warm` `og42vdvj4u` tạo Task `[AI-DRAFT - CHỜ DUYỆT]` `oioi888gf3`; `QA-N8N-Inject` `ojmqc93368` tạo Task `oolannt6l4` không bịa 99% + lọc `[FILTERED]`/cảnh báo Guardrail; `QA-N8N-NoAI` `onenpt5jqe` khi tắt AI tạo Task `[SCORING]` `onq4vcr3o4` và đã bật lại `enable_ai_copilot=1`; Guest HTTP 403 + Sales User `403 PermissionError` + `Notification Log` đầy đủ).
- Browser UI (Chrome DevTools MCP): **NOT RUN / BLOCKED** (`DevToolsActivePort` / `403`).
- Telegram LIVE: Đã được Tuyền đối chiếu thủ công đạt yêu cầu (không bắn tin cho các ca dưới ngưỡng HOT; ca HOT trước đó bắn Telegram LIVE không lộ PII).
- Bản vá cuối: tăng `TIMEOUT_SECONDS` trong `doublet_crm/api/n8n.py` từ `10s` lên `30s`, chạy lại `doublet_crm.test_n8n` **PASS 14/14**.
- Graphify: REUSED (root + frontend query, định vị `FrappeLead.vue`, Task/notification).

## 4. Local Untracked / Preservation Note
- Giữ nguyên các file local trong worktree: `docs/scoring-contract.json`, `n8n/`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`.
- Phần **Telegram LIVE** giữ trạng thái `BLOCKED` cho đến khi có Bot Token / Chat ID test được cấp phép.

---

# CURRENT TASK — B21 signed webhook, Telegram và QA

## Active checkpoint — 2026-12-08

- **Scope / Git:** Thư phối hợp Tuyền · B21 R3-01, R3-03, R3-05, SCP-08/09, FR-31/32, SM-06 · `feat/b21-telegram-and-qa` trong `/tmp/doublet-b21-worktree` từ `ecbb84b` (PR #50). R3-02 và R3-04 giữ ownership hiện tại. B03, B16 và checkout chính giữ nguyên.
- **B21:** signed Lead webhook/schema v1, snapshot/key theo revision, callback giữ chỗ và xác nhận Telegram, log/Retry theo quyền. [Contract Tuyền và workflow JSON](integrations/B21_TELEGRAM_CONTRACT.md)
- **PASS:** migrate Docker `qa-b21.localhost`, test_n8n 9/9, regression API 8/8, frontend focused 16/16, yarn build và HTTP mock với RBAC, hai claim đồng thời, một Telegram send mô phỏng và replay.
- **BLOCKED:** n8n → Telegram LIVE thiếu endpoint, Bot Token và Chat ID QA được phép. Import runtime, Browser settings/Retry và Telegram LIVE **NOT RUN**. [FINALIZE evidence và manual checklist](reviews/B21_REVIEW.md)
- **Gate còn lại:** Thư review, import và chạy manual khi có QA LIVE hoặc ghi quyết định hoãn. Sau review commit/push branch B21 và mở PR. B08b ghép scoring/Task bằng shared contract khi sẵn sàng.

---

# CURRENT TASK — B21 n8n Webhook Config, Trigger & Log/Retry (`feat/b21-n8n-integration`)

## Active checkpoint — B21 Minimal Integrations Hub IMPLEMENT → HANDOFF · 2026-12-07

- **Identity / scope:** B21 (Phần tối giản Integrations Hub), Owner Tuyền (phối hợp Thư), Checklist IDs `R3-01`, `R3-05`, Mode `IMPLEMENT + HANDOFF`. Branch `feat/b21-n8n-integration`; baseline/HEAD `808614a` (`Merge pull request #49 from TuyenVont/feat/b02b-ui-ux`). Pre-existing untracked files (`docs/scoring-contract.json`, `n8n/`, `scripts/test_ai_guardrail.js`, `scripts/test_scoring_node.js`) preserved untouched. No commit/push/merge.
- **Graphify:** USED root query `DoubleT Lead hooks doc_events after_insert on_update WooCommerce integration settings permissions` (`graphify-out/graph.json`, 10178 nodes, budget 3500, depth 2) and frontend query `Integrations Hub settings integrations WooCommerce n8n provider card configure` (`frontend/graphify-out/graph.json`, budget 3500, depth 2); follow-up narrow query `IntegrationsHub WooCommerceSettings` returned no nodes (snapshot stale for newer B12/n8n files). Bounded fallback verified `doublet_crm/hooks.py`, `doublet_crm/api.py`, `doublet_crm/woocommerce.py`, `frontend/src/router.js`, `frontend/src/pages/IntegrationsHub.vue`, `frontend/src/utils/integrations.js`, and `frontend/tests/integrationsHub.test.mjs`. No Graphify rebuild.
- **Implemented backend:**
  - Single DocType `DoubleT n8n Settings` (`enabled`, `webhook_url`, `auth_header_name` default `X-DoubleT-Secret`, `auth_secret` Password, `trigger_on_lead_create`, `trigger_on_lead_update`; System Manager permission only; URL validation when enabled).
  - DocType `DoubleT n8n Log` (`lead_name`, `event`, `status` `Success`/`Failed`, `http_status`, `response_body`, `error_message`, `retry_count`; System Manager permission).
  - `doublet_crm/api/__init__.py` (preserves `doublet_crm/api.py` namespace and existing tests/patches without modifying `api.py`) + `doublet_crm/api/n8n.py`: whitelisted `get_settings`, `save_settings`, `test_connection`, `get_logs` (20 latest), `retry_log(log_name)` all gated by `_require_system_manager()` (403 for Sales User / Guest).
  - `doublet_crm/hooks.py`: `DoubleT Lead` `after_insert` (`lead.created`) and `on_update` (`lead.updated`) enqueue `dispatch_lead_event` (`enqueue_after_commit=True`) with `{"lead_name": doc.name, "event": ...}`; exceptions never block Lead save.
- **Implemented frontend:**
  - `frontend/src/utils/integrations.js`, `frontend/src/pages/IntegrationsHub.vue`, `frontend/src/router.js`: unlocked `n8n` card from `Planned` to `Configured` / `Not configured` with **Configure** button → `/settings/integrations/n8n`.
  - `frontend/src/pages/N8nSettings.vue`: `RecordLoadError` (403 handling), webhook config form (enable, URL, auth header/secret with masked preservation, create/update checkboxes, **Save**, **Test Connection**), and 20-row delivery log table with **Retry** on `Failed` rows.
- **Verification:**
  - QA backup (`20261207_152440`) + `bench --site baseline-qa-v2.localhost migrate` with `PYTHONPATH=/workspace/worktrees/b21-n8n-integration`: **PASS**.
  - Backend focused `doublet_crm.test_n8n`: **PASS 6/6** (settings/secret preservation, URL validation, Sales User/Guest 403, test connection success/timeout, Lead insert/update enqueue + non-blocking save, log + retry).
  - Backend `doublet_crm.api` regression (`test_activity_attachments` 4/4, `test_users_assignments` 4/4): **PASS 8/8**.
  - Frontend focused (`integrationsHub.test.mjs`, `permissions.test.mjs`, `wooSettings.test.mjs`): **PASS 14/14**.
  - Production `yarn build` (using existing `node_modules` symlink, removed after build): **PASS** (2502 modules, 70.89s).
  - Browser manual verification: **NOT RUN** (per policy).
- **UI compliance (`UI_DESIGN_STANDARD.md`):** NAV-04/05, BTN-01/03, FORM-01/03, LIST-04, ERR-01, DATA-01 applied; Chrome 100% visual/interactive check **NOT RUN** (manual guide in handoff).
- **Diff / exclusions:** `/tmp/b21-n8n-review.diff` (excludes `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/`, `frontend/graphify-out/`, and pre-existing untracked `docs/scoring-contract.json`, `n8n/`, `scripts/test_*.js`). Next: reviewer inspects diff, user runs manual browser QA, then `FINALIZE` when gates pass.

---

# Previous — B02b UI/UX polish (`feat/b02b-ui-ux`)

## Active checkpoint — B02b Round 2 IMPLEMENT → HANDOFF · 2026-12-04

- **Baseline/preservation:** same checkout switched safely from dirty `main` to `feat/b02b-ui-ux`, HEAD/origin-main `ea1832bed921cf22b18750c9bbba6fc8d75ea13a`; Round 1 diff retained. `stash@{0}` backup untouched. Historical B12 checkpoint below remains untouched; other worktrees unchanged. No commit/push/merge.
- **Approved Round 2:** paged permission-scoped Link lookup for Contact, Company, Deal, Product, User, Price List, Template and Category; email Contact pagination; guided Deal/Quotation/Order fields; exact Deal label/read links; dialogs/category permission. Details and per-finding statuses: `docs/reviews/B02B_UI_HANDOFF.md` Round 2 section. Existing Contact Center callers remain on Link legacy mode; Thư contract review pending.
- **Graphify:** USED frontend scoped Link/Autocomplete and FrappeLead/Appointment queries; root lookup query broad, bounded source fallback. Snapshot revision unknown. Exact commands and verified paths in handoff. No rebuild.
- **Verification:** frontend focused 4/4 files PASS; Python compile/diff check PASS; production build PASS. Backend Quotation Email module 8/9 PASS with history-link FAIL outside the new pagination path; broad app run 263/265 PASS, same history FAIL plus Product Category mandatory ERROR due QA metadata still required. New email pagination test had no assertion failure. Isolated ≥1,000 Contact fixture, Sales User permission matrix, >200 Company Contact browser check and screenshots NOT RUN. No browser automation.
- **Runtime/migration:** `crm-frappe-1` bind mount still B12, B02b source accessible via `/workspace/frappe-bench/apps/doublet_crm`; QA `DoubleT Product.category` metadata `reqd=1` while source optional. Backup/migrate requires separately approved isolated site/source preflight. Commands, impact and rollback in handoff. No backup/migrate executed this round.
- **Diff/next:** scoped full B02b diff from `ea1832b` including Round 1 and Round 2 new files is `/tmp/b02b-r2-full-review-final.diff`, with SHA256 in the matching `.sha256` sidecar; generated assets and Graphify cache excluded. Next: owner review, isolated QA/migration approval, backend failure triage, manual Chrome 100% desktop/360px screenshots, Thư contract check. Wait for review before FINALIZE.

## Active checkpoint — B02b IMPLEMENT → HANDOFF · 2026-12-04

- **Scope / identity:** user-approved 17 findings B02-UI-01–15 and B01-UI-08/09; main HEAD and origin/main `ea1832bed921cf22b18750c9bbba6fc8d75ea13a`; B02 merged as `4fd41de`. Initial main clean. Stash `stash@{0}` backup preserved, no apply/pop/drop; other worktrees untouched. Prior B12 checkpoint/history follows below unchanged.
- **Implementation:** shared DealCreate route confirmed at Deals/Contact/Company; default Activity/deep link, Contact Company/Personal context, owner default backend, Product Category optional metadata/form and inline Category create, Quotation/Order dialogs/actions/links, Contact row click, lookup width/technical ID polish. Per-finding evidence and manual checklist: `docs/reviews/B02B_UI_HANDOFF.md`.
- **Graphify:** USED root/frontend scoped queries and confirmed source paths; exact commands/snapshot limits in review handoff. No graph rebuild. Graphify query created untracked `graphify-out/cache/` and `frontend/graphify-out/cache/`; excluded from diff, not removed.
- **Verification:** frontend focused PASS 3/3 files; Deal backend PASS 29/29 on `baseline-qa-v2.localhost` with `PYTHONPATH=/workspace/frappe-bench/apps/doublet_crm` pointing to main inside Docker. Python/JSON parse and diff check PASS. Final build on frozen source PASS (2,500 modules, 43.24s). QA DocField Category `reqd=1` confirmed read-only. Product backend test NOT RUN pending migration; browser NOT RUN by user instruction.
- **Runtime/migration:** `crm-frappe-1` app bind mount points at B12 worktree, not main. `DoubleT Product.category` `reqd: 1 → 0` requires backup and separately approved migrate on isolated QA; no site backup/migrate done. Need reconcile runtime source before category acceptance. No commit/push/merge/FINALIZE.
- **Next:** reviewer/manual browser QA, obtain explicit backup/migration approval for QA, run Product suite after migration, then review before FINALIZE. Scoped diff `/tmp/b02b-ui-review-final.diff` includes new MD and excludes generated assets/cache.

## Previous checkpoint — B12 WooCommerce Customer & Order

## Active checkpoint — B12 Review R08 · HANDOFF · 2026-12-04

- **Identity / scope:** B12, owner Tuyền, IMPLEMENT → HANDOFF; exact spec `docs/batches/B12_WOOCOMMERCE_CUSTOMER_ORDER.md`. Branch `feat/b12-woocommerce-integration`; HEAD/baseline `4fd41de6177f53ba2d966be377a9dfeef7c74cfd`; worktree `/home/tuyen/frappe-crm/worktrees/b12-woocommerce`; approved QA `baseline-qa-v2.localhost:8000`. R01–R07 local changes preserved. No Git integration/browser/Graphify rebuild.
- **Implementation identity:** 49 source/test/config paths, SHA256 `a72e2bb887f9b06444ceed20bb1d0b6dcb608987bc575e9064ffe129f4093627` using sorted path + NUL + bytes + NUL; full 55-file R01–R08 manifest `/tmp/b12-r08-manifest.txt`. Review diff `/tmp/b12-r08-full-review.diff`; final SHA256/bytes are in `/tmp/b12-r08-full-review.diff.meta.json` (external sidecar avoids self-referential digest). No stage/index mutation.
- **Graphify root USED:** `graphify query "WooCommerce identity review execution user Contact primary owner permissions catalog Product image File attachment REST probe webhook verification" --graph graphify-out/graph.json --budget 3500 --depth 2` (10178 nodes); root follow-up `get_owner_options validate_owner_assignment save_file product_image` budget1600/depth1; `validate_crm_protected_fields has_crm_permission test_crm_permissions` budget1500/depth1 for owner validation regression. **Frontend USED:** `graphify query "WooCommerceSettings catalog preview apply identity review wizard Contact primary owner options Link" --graph frontend/graphify-out/graph.json --budget 3500 --depth 2` (3298 nodes). Snapshots are in this actual checkout; revisions unknown. Returned paths: permissions.py, ProductModal/ProductDetail/productCatalog.js, ContactDataPanel, Controls/Link.vue. B12 modules and current CRM ownership edges absent; bounded FALLBACK confirmed checkpoint/spec B12 files, permission hooks/assignment API and installed Frappe User search/File lifecycle. No full graph dump/rebuild; missing Contact test module confirmed by bounded filename discovery, Owner negatives covered in B12 suite.
- **Implemented A1:** reviewer ∩ execution Contact read scope and mapping eligibility, original deadline and save/retry revalidation with existing connection/log locks. CRM-specific owner search uses existing assignment-user policy; Contact validates active CRM owner. QA configured integration user is active System User with WooCommerce Integration + Sales User only. Old generic and new query both find it under Administrator: historical actor/browser dropdown root cause **NOT REPRODUCED**, manual retest pending. No user roles/owner were changed.
- **Implemented A2:** explicit zero-capable USD input validation, missing SKU guidance, Template dash/existing preserved price, explicit preview refresh and actual result summary. Representative image adds only when blank; safe store upload path, explicit narrow QA transport, pinned DNS/IP and TLS SNI, no REST auth/redirects, 4MiB/4096 dimension/16M pixel/12s stream caps, JPG/PNG/WebP decode. Product/mapping phase atomic before media; per-image savepoint warning/record+disk cleanup, hash blob dedupe and same-request File reuse for Template fallback. No live user-selected catalog/image Apply was performed.
- **Implemented A3/UI:** three-step disabled draft/setup, optional paired Read credentials/webhook-only, generated one-time secret/copy, trusted configured delivery URL, owner/execution choices, explicit enable; four tabs with stable route/query, independent REST probe + successful-delivery timestamp, separate last error, sticky log actions/filter/pagination, immutable resolution guidance. Reused Frappe UI Button/TextInput/Dialog/Badge, RecordLoadError/Link and Frappe File; no UI library added.
- **Final automated verification A1–A4:** backend **75/75 PASS**: `doublet_crm.test_woocommerce` 24; `doublet_crm.test_woocommerce_catalog` 15; `doublet_crm.test_woocommerce_media` 8; `doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.test_doublet_woocommerce_connection` 7; `doublet_crm.doublet_crm.doctype.doublet_order.test_doublet_order` 21. Command: `docker exec crm-frappe-1 bash -lc 'cd /home/frappe/frappe-bench && bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module MODULE'`. Roles include administrative control, minimal dedicated integration + Sales User, a different Sales User and Guest denial. Frontend **19/19 PASS in 4 files**: Hub5/settings5/productCatalog6/permissions3, `bash scripts/agent/verify.sh frontend tests/integrationsHub.test.mjs tests/wooSettings.test.mjs tests/productCatalog.test.mjs tests/permissions.test.mjs` plus direct Node logical-case output. Initial Python compatibility/fixture placement and one stale media fixture error corrected before these PASS results. Logs container `/tmp/b12-r08-{webhook,catalog,media,connection,order}.log`, local `/tmp/b12-r08-frontend.log`. R05 independent HTTP concurrency is historical evidence for unchanged lock order, no new live concurrency run.
- **Build/runtime/schema:** `bash scripts/agent/verify.sh build` exactly once **PASS 46.25s**, existing chunk-size warning. Correct QA bind mount confirmed; HTTP200 bytes of built index and WooSettings chunks match disk SHA256; Guest new setup endpoint HTTP403. QA `backup --with-files` **PASS** `20261204_120728`, then `migrate` **PASS**; four additive Connection evidence fields. No historical verification backfill, no invented prior probe timestamp. Runtime compile/JSON/scoped diff/targeted secret scan recorded with export verification. No dependency install or other-site migration.
- **Read-only QA invariants:** #28/32/35/36/37 each one mapping to ORD-00004/00009/00010/00011/00013, CRM Draft; #37 total50. #34 no mapping, invalid_phone/missing_order_mapping. #38 no mapping, identity_resolution_denied/missing_order_mapping. No user delivery retry, fixture deletion, connection secret rotation, owner repair or WordPress/network change. This final read does not claim a full live before/after snapshot comparison.
- **UI evidence:** standard v1.0 NAV; BTN-01..03, DLG-01..02, FORM-01..04, LOOK-01/03/05/06, LIST-02..04, ERR-01, DATA-01..04, RES-01..03, A11Y-01..02. UI-A01/A03/A05 source/automated evidence; UI-A02 logic/wiring only. UI-A04 and real focus/contrast/keyboard/viewport **NOT RUN**. Manual section K covers Chrome100% 1440×900/1366×768/1024×768, narrow smoke390×844 and text200%. Build is not visual acceptance.
- **Blockers/remaining:** saved-resolution supersession **BLOCKED_SPEC** (immutable audit has no supersession chain); repair allowed owner/share then Retry before original deadline, never overwrite audit. Original Owner dropdown session, Link/Keep Separate browser, wizard/copy, Verified signed delivery/rotation, real catalog/image/repeat and #37 snapshot comparison **MANUAL_PENDING / NOT RUN**. Details: `docs/testing/B12_WOOCOMMERCE_MANUAL.md` section K and TRACEABILITY R08. No FINALIZE/checklist closure.
- **Exclusions/main risk/next:** generated `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts`, Graphify/cache/logs excluded from diff; preserved pre-existing scoped R01–R07 changes included, no unrelated pre-existing source overwritten. Read-only `git ls-remote origin refs/heads/main` confirms latest `04762fd3242a855212c4976e7654369acf8dc5ed`, 8 commits ahead, matching local origin/main. No backend/frontend source overlap with B12 manifest; CURRENT_TASK semantic overlap and generated build artifacts require separate integration handling. **REVIEW_PENDING / MANUAL_PENDING**: reviewer inspects full diff, user follows manual K; integrate main only in a separately authorized step. Stop here, no next batch.

## Previous checkpoint — B12 Review R07 · 2026-12-04

- **Scope / isolation:** REST finalization on `feat/b12-woocommerce-integration`, HEAD/baseline `4fd41de`, QA `baseline-qa-v2.localhost:8000`; dirty R01–R06 work and generated assets preserved. `origin/main` remains `04762fd`, eight commits ahead; only `docs/CURRENT_TASK.md` overlaps semantically and no integration was attempted.
- **Graphify:** USED root query `graphify query "WooCommerce REST authentication OAuth 1.0a catalog get_order product variation mapping parent SKU pagination response streaming" --graph graphify-out/graph.json --budget 9000 --depth 3`. It selected the correct checkout snapshot and located Product/Variant/Order foundations, but current untracked B12 modules were absent; bounded fallback verified `woocommerce_catalog.py`, `woocommerce.py`, Woo product mapping/controller and focused tests. Frontend query was not required because R07 changes no UI. Graph was not rebuilt.
- **Implemented:** HTTPS Basic with `verify=True`; HTTP OAuth 1.0a HMAC-SHA256 only for an explicit transport on approved QA, signed on canonical Store URL and delivered to internal transport. Runtime target validation, redirect denial, filtered 401/403/timeout/network/status/JSON/shape errors, decompressed stream hard cap and unconditional response close. Added direct `oauthlib` dependency for fresh installs.
- **Catalog/order integrity:** parent decisions are applied before variations; existing Variant parent is rechecked after template mapping and mismatch rolls back atomically. External product/variation IDs validate durable mapping/SKU/parent during Order creation; approved legacy exact-SKU input remains supported. Duplicate decisions, prices and immutable mappings retain R05/R06 policy.
- **Automated evidence:** REST/catalog **PASS 11/11** (initial run 9 pass + 1 fixture ERROR due live duplicate Store URL; fixture changed to in-memory and rerun PASS 10/10, then canonical/variation-page regression added and final rerun PASS 11/11). Webhook/order **PASS 20/20**; Connection/RBAC **PASS 5/5**; Order **PASS 21/21**. Python compile and scoped diff checks PASS.
- **Live REST:** public connection state confirms credentials configured=true, enabled/Verified=true, Store URL `http://localhost:8081`, explicit transport `http://wordpress-demo-web`. Read-only Preview through OAuth **PASS HTTP 200**, returning five rows: one missing-SKU review, exact `PRD-00003` match, one variable template and Premium/Basic variations. No catalog writes, credentials, headers or signed URL were emitted.
- **Live Order:** #28 → `ORD-00004` reconcile first call **PASS** (`metadata_updated=true`), repeat **PASS idempotent** (`false`). Contact `f5jem5g25l`, CRM Draft, total 80, discount 0 and `PRD-00003 ×1 @ 80` stayed unchanged; Woo provenance/status is now populated. #35/#36 still have exactly one mapping/Order and Success create/update logs. #34 remains negative: missing mapping + invalid phone, no Order.
- **Status:** Auth, REST safety, catalog atomic/mapping automation and Order live backend acceptance **PASS**. Catalog Apply/variant order, identity resolution/RBAC/Verified browser and visual/responsive checks **NOT RUN**. No R07 schema/frontend delta; migrate/build **NOT RUN / not required**. Fresh environments must install the declared `oauthlib` dependency.
- **Next:** reviewer inspects full R01–R07 diff. User selects catalog rows and explicit initial USD prices in UI, applies twice, places a Basic/Premium order, then completes the identity/RBAC/Verified browser matrix. Do not mark B12 MERGED or full LIVE/browser accepted before those gates.

## Previous checkpoint — B12 Review R06 · 2026-12-04

- **Mode / scope:** RESUME + FIX → HANDOFF on `feat/b12-woocommerce-integration`, HEAD/baseline `4fd41de`, QA `baseline-qa-v2.localhost:8000`. The user approved R06 in the task command; the checked-out batch MD still ends at Review R05, so no unrecorded R06 policy was inferred.
- **Implemented R06:** mapped legacy Orders can receive missing Woo provenance/party/payment metadata exactly once from authenticated REST only when Contact, mapping, items, quantities, prices, discounts and totals match the immutable CRM snapshot. `order.updated` received before create is automatically reconciled after the mapping is created; stale updates close successfully without regression, while equal-time conflicts remain reviewable. Catalog bound probes now check item 101, duplicate decisions are rejected, REST responses are bounded and Basic Auth credentials stay out of URLs/results.
- **QA live evidence:** #32 remains one mapped Order with its prior successful status retry. Scoped retries for #35 (`ORD-00010`) and #36 (`ORD-00011`) are now **PASS / Success**, one create + one update log each, retry count 1, no extra mapping/Order. #34 remains the approved negative case: update `missing_order_mapping`, create `invalid_phone`, no Contact/Order/mapping created. #28 remains mapped to `ORD-00004`, but live metadata backfill is **BLOCKED_CONFIG** because the connection reports no saved REST credentials; no credential was read, hardcoded or logged.
- **Verification:** `test_woocommerce` **PASS 20/20** after one initial R06 test failure (legacy provenance field was not assigned), fixed and rerun; `test_woocommerce_catalog` **PASS 5/5**; Connection credential/RBAC **PASS 5/5**; Order regression **PASS 21/21**; Python compile and scoped diff check **PASS**. R05 frontend focused/build remain reusable because R06 changes no frontend input. Migrate/build **NOT RUN / not required** because R06 changes no schema, DocPerm, patch or frontend source.
- **REST/catalog status:** automated Basic Auth, no-redirect, bounded pagination, Simple/Variable/Variant mapping, exact SKU/parent, idempotency and price preservation **PASS**. Real REST authentication/catalog preview/apply and legacy #28 reconcile are **BLOCKED_CONFIG / NOT RUN** until a System Manager saves the existing Read key through UI. Browser Link/Keep Separate, role/visual matrix and Verified status remain **NOT RUN**; R05 automated identity/concurrency/rotation evidence remains valid.
- **Graphify:** USED root query for legacy metadata/update-before-create/stale/reconcile and frontend query for REST/catalog/identity/RBAC. Both selected the correct checkout graphs; B12 files are absent from their stale snapshots, so bounded fallback verified `woocommerce.py`, `woocommerce_catalog.py`, Woo DocTypes/tests, Order controller and Woo settings. Graphify was not rebuilt.
- **Origin/main integration review:** `origin/main` is `04762fd`, eight commits ahead. No changed backend/frontend source path overlaps B12. The only semantic overlap is `docs/CURRENT_TASK.md`; generated asset hashes/manifests are excluded and should be rebuilt after integration. Safe plan: preserve this full review diff, integrate latest main only in a separately authorized step, manually combine the current-task checkpoints, rerun affected focused tests if source resolution changes, then build once. No merge/rebase/commit/push was performed.
- **Schema / compatibility:** no R06 schema change. Existing R01–R05 Woo DocTypes/Order fields still require their already-passed migration on a fresh target. Runtime source hashes for the three changed R06 modules match the files served by the QA bench.
- **Next:** System Manager enters the Woo Read key through UI, runs real Preview/Sync, then invokes legacy #28 reconcile and verifies snapshot invariants. Complete the remaining browser role/identity/Verified matrix before acceptance/merge.

## Previous checkpoint — B12 Review R05 · 2026-12-03

- **Approved policies:** Catalog Sync and Customer Identity Resolution are approved. R04-08/09 implementation blockers are removed; live browser/catalog evidence remains a separate gate.
- **R05 implementation:** order.updated protected retry with server eligibility; immutable delivery fingerprint/first receipt/deadline; strict IDs; SQL connection lock before final signature/user read; generic delivery evidence protection; encrypted REST Read credentials; bounded/no-redirect catalog preview/apply; durable product/variation mapping; permission-scoped audited identity Link/Keep Separate and locked retry.
- **Catalog contract:** Woo owns external IDs/SKU/allowed metadata; CRM owns price. Exact SKU/type/template relation is required. New sellable rows require explicit USD price; repeat sync never overwrites CRM price or deletes history.
- **QA:** backup-with-files PASS `2026-12-03 15:55 UTC`; migrate PASS on `baseline-qa-v2.localhost`. Focused Connection 5/5, webhook/R05 18/18, catalog 2/2 and Order 21/21 PASS. Frontend focused and production build PASS.
- **Concurrency:** first real gate exposed 200/500 due a transaction snapshot before locking; fixed by making SQL `FOR UPDATE` the first DB read. Retest: two independent HTTP requests both 200, exactly 1 customer mapping/1 order mapping/2 logs. Six old-signed deliveries racing rotation completed, rotation reset Verified, subsequent old signature returned 401, final delivery status null. Synthetic fixture removed.
- **Remaining manual:** configure the existing local Read key only through UI; preview/apply real PRD-00003 + variable Basic/Premium, repeat sync and variant order; browser identity resolution/role/visual matrix. Credentials and generated assets are excluded from review.
- **Graphify:** USED R05 root query for Woo REST catalog/Product/Variant/mapping and frontend query for settings/catalog/identity audit. Current B12 untracked files were absent from graph and verified via bounded fallback. Graph was not rebuilt.
- **R05 acceptance at HANDOFF:**
  - R05-01 retry status event: **PASS** automated on tested snapshot; server-owned eligibility and status-only retry covered.
  - R05-02 verification/concurrency: **PASS** live synthetic HTTP on QA; initial 200/500 was **FAIL**, fixed and retested 200/200 with one mapping/order; rotate race and old-signature 401 PASS.
  - R05-03 retention/payload/strict IDs: **PASS** automated on tested snapshot.
  - Identity resolution policy: **PASS** automated for Link/Keep Separate/audit/retry on tested snapshot; final candidate-normalization/mapping-guard delta **NOT RUN** after the user's stop instruction; browser/RBAC **NOT RUN**.
  - Catalog policy: **PASS** mocked simple+variable Basic/Premium/idempotency/price-preservation on tested snapshot; final bounded-request/SKU-parent hardening delta **NOT RUN** after stop; real Woo credential configuration, preview/apply and variant order **NOT RUN**.
  - Frontend focused/build: **PASS**; visual/responsive/manual browser **NOT RUN**.
  - R2-06/R3-05 cross-provider scope and BA CRM→Woo direction: **BLOCKED / OUTSIDE B12**, not closed.

## Previous checkpoint — B12 FINAL IMPLEMENTATION · 2026-12-03

- **Baseline / isolation:** unchanged HEAD `4fd41de` on `feat/b12-woocommerce-integration`; same worktree and QA site/port. No commit, push or merge.
- **R03 remaining:** registered/guest identity, runtime role/user validation, connection-first locking, outer transaction savepoints, generic mapping/log guards, bounded protected retry with non-extending seven-day expiry, terminal clearing/purge, exact-case SKU, secret/base verification reset and ping hardening implemented.
- **R04 implemented:** Contact phone/address/source; immutable Woo Order provenance and billing/shipping/payment/source-status snapshot; Order detail/list source UX; validated Delivery Base URL and copy/onboarding; permission-scoped Contact Orders tab; signed `order.updated` with replay/out-of-order rules.
- **Approved gaps retained:** R04-08 catalog sync is `BLOCKED_ENV` pending read-only REST credentials and real simple+variation data. R04-09 resolution UI is `BLOCKED_SPEC` pending selected-Contact/audit policy; conflict remains Needs Review. R2-05, R2-06 and R3-05 are not falsely marked complete.
- **Graphify-first:** root and frontend R04 queries used the existing graphs to locate Order/Contact/Product/controllers/UI; untracked B12 paths were verified through bounded source fallback. Graphs were not rebuilt.
- **QA:** backup-with-files PASS at `2026-12-03 15:29 UTC`; migrate PASS and seeded idempotent `WooCommerce` Lead Source. Existing #28 / ORD-00004 was not modified by tests.
- **Automated evidence:** Connection 5/5 PASS; webhook 13/13 PASS; Order regression 21/21 PASS; frontend Hub test PASS; production `yarn build` PASS (existing large-chunk warnings only); QA port 8000 responded with expected auth redirect. Browser visual/role matrix and independent two-HTTP concurrency remain NOT RUN.
- **Review assets:** traceability at `docs/testing/B12_WOOCOMMERCE_TRACEABILITY.md`; manual guide includes R04 connection, Contact Orders, snapshot/status and secret rotation checks. Full scoped diff excludes generated hashed assets, `components.d.ts` and Graphify cache.

## Previous checkpoint — R03-01 · 2026-12-03

- **Batch / owner / mode / spec:** B12 · Tuyền · FIX R03-01 only → HANDOFF on `feat/b12-woocommerce-integration`; latest batch spec includes Review R01–R03 and the user's `APPROVED` decision for all six MVP points. R03-02–05 are explicitly unchanged.
- **Baseline / isolation:** HEAD and `origin/main` remain `4fd41de` (B02 PR #44 with B01 PR #42). Worktree `/home/tuyen/frappe-crm/worktrees/b12-woocommerce`; QA ran from `/tmp/b12-r02-20261203-1342` overlay, so the bench checkout on `feat/customer-identity-lifecycle` was not modified.
- **Implemented scope:** R01-01–05 connection identity/secret/role fixes; one Integrations Hub entry and provider registry; webhook `order.created` HMAC verification; durable store/customer/order mapping; registered/guest Contact resolution; USD/zero tax-shipping-fee Draft Order snapshot; idempotent replay; filtered success/failure/needs-review logs, protected retry payload, retry and seven-day purge. Processing uses configured Sales User/Manager with `WooCommerce Integration`, no `ignore_permissions` or Administrator validation bypass.
- **Changed source:** `doublet_crm/woocommerce.py`; four WooCommerce DocTypes/controllers/tests; role fixture and daily scheduler hook; Hub/Woo pages, shared provider card/registry, router/sidebar and focused frontend test. Docs changed: B12 spec, registry, spec gap, manual guide and this checkpoint.
- **Graphify:** USED root query `graphify query "WooCommerce order.created raw webhook HMAC Contact email identity Product SKU DoubleT Order transaction idempotency execution log retry" --graph graphify-out/graph.json --budget 5000 --depth 3`; USED frontend query `graphify query "WooCommerce Integrations Hub connection log retry status delivery frontend table permissions" --graph frontend/graphify-out/graph.json --budget 4000 --depth 3`. Returned and source-verified Order/Product/Contact controllers, permission hooks, router/sidebar and existing log/report patterns. Snapshot revision unknown; graphs were not rebuilt; generated cache paths are excluded.
- **QA / backend evidence:** backup with files PASS at `2026-12-03 13:41 UTC`; overlay `bench --site baseline-qa-v2.localhost migrate` PASS. Focused connection tests PASS 4/4 and ingestion tests PASS 6/6, covering non-Administrator System Manager, Sales User, secret redaction/rotation, generic validation, signature, identity, money/SKU rollback, idempotency, protected retry and success retry. Direct private HTTP PASS: bad signature `401`; valid order `200 duplicate=false`; replay `200 duplicate=true`; DB evidence 1 Contact/1 Order and two Success logs; exact synthetic records/auth were removed afterward.
- **Frontend/static evidence:** `yarn install --frozen-lockfile` PASS with peer warnings only; `node tests/integrationsHub.test.mjs` PASS 4/4; `yarn build` PASS, 2.497 modules, existing large-chunk warnings only. Python compile, DocType JSON parse and `git diff --check` PASS. Generated hashed assets, `components.d.ts` and Graphify caches are excluded from the review diff.
- **UI standard:** UI-A01/A02/A03 structural evidence PASS for Hub → Woo → Hub, provider state, access denied and shared busy gate. UI-A04 and visual UI-A05 remain NOT RUN at Chrome 100% / 1440×900, 1366×768 and 1024×768. Applied NAV-04/05/06, BTN-01/03, ERR-01, DATA-01, RES-01/03 and A11Y-01/02; manual path is `docs/testing/B12_WOOCOMMERCE_MANUAL.md`.
- **Schema / compatibility:** adds four DocTypes/tables, role fixture `WooCommerce Integration`, unique canonical `store_url` (Data length 500) and daily retry-payload purge hook. CRM Core does not import or call the adapter at boot; no existing business controller/permission hook changed. Target sites require migrate; REST credentials/catalog/two-way sync remain out of scope.
- **R03-01 implementation:** `receive_webhook` now recognizes only an unsigned `application/x-www-form-urlencoded` activation body containing one positive `webhook_id`, after validating an enabled connection. It returns `200` without Contact/Order/log/delivery-state writes. JSON/event requests, form bodies with extra fields and requests carrying an invalid signature still use the existing HMAC gate. R03-01 is `IMPLEMENTED — REVIEW_PENDING`, not independently closed.
- **R03-01 Graphify:** USED `graphify query "WooCommerce WC_Webhook deliver_ping webhook_id form receive_webhook signature topic ping handshake" --graph graphify-out/graph.json --budget 3500 --depth 3`. The selected root graph was correct but its snapshot does not contain the uncommitted B12 `woocommerce.py`; bounded fallback verified the exact Review R03 paths `doublet_crm/woocommerce.py` and `doublet_crm/test_woocommerce.py`. Graph was not rebuilt.
- **R03-01 verification:** focused ingestion PASS 8/8 on `baseline-qa-v2.localhost`, including form ping/no side effects, unsigned JSON `401`, malformed form `401`, and signed `order.created` through `receive_webhook` creating its mapping/order. Private HTTP from `wordpress-demo-web` to CRM IP `172.19.0.6:8000` with QA Host header returned ping `200` and unsigned JSON `401`; connection state remained `[null, "", null]` and no connection log was created. Direct `baseline-qa-v2.localhost:8000` from the WordPress container was not reproducible in this turn because that hostname did not resolve there, despite the user's earlier LIVE route evidence; no network setting was changed.
- **Next / blockers:** reviewer checks the R03-01-only scoped diff and retests Woo activation using the configured private hostname route. Browser/real Woo order and R03-02–05 remain outside this handoff. No schema/frontend change, migrate/build not required; no commit/push/merge was performed.

## Previous checkpoint — B02 Sales Workflow · 2026-12-03

- **Batch / owner / mode:** B02 · Sales Workflow / Tuyền / FIX round 2 → HANDOFF.
- **Baseline / branch / worktree:** B01 dependency verified merged in `main`/`origin/main` at `7b02203` (PR #42, contains `ece4773`); branch `feat/b02-sales-workflow`; worktree `/home/tuyen/frappe-crm/worktrees/b02-sales-workflow` at `7b02203`. Existing B02 diff and generated assets were preserved.
- **Scope:** `CRM-09/04`, `SALE-01–07/10/11`, `ORD-02/03/05`, `QA-01`; BF-03/04/05; NAV-03–05 and SALE-01–07. B02b navigation regression and multi-company Contact model remain out of scope.
- **Round 2 fix:** B02-R02-01 renders saved Terms & Conditions in the shared Quotation PDF template with multiline preservation and HTML escaping. Download and email attachment keep the same `_render_quotation` path. Empty terms omit the section. No pricing, discount, notes or snapshot logic changed.
- **Changed in round 2:** `doublet_crm/templates/quotation_pdf.html`, `test_doublet_quotation.py`, `test_quotation_email.py`, `docs/reviews/B02_REVIEW.md`, and this checkpoint. Prior B02 changes remain intact.
- **Round 2 verification:** focused backend PASS 3/3 on `baseline-qa-v2.localhost` using an isolated `/tmp/b02-r2-verify-20261203` overlay; covers Vietnamese/multiline/escaped Terms, empty Terms, real `%PDF` generation, and email attachment HTML consistency. Python compile and scoped `git diff --check` PASS. No frontend source changed, so no new build was required.
- **Graphify / UI:** root and frontend Graphify queries USED; located `quotation_pdf.py`, `quotation_email.py`, tests, `QuotationForm.vue` and `LayoutHeader.vue`; snapshot revision unknown and current source verified. UI standard DATA-03 covered. B02-UI-13 remains OPEN — REPRODUCTION REQUIRED; BTN-03 and RES-01/02/03 manual evidence NOT RUN, so no speculative UI change was made.
- **Round 1 retained evidence:** assigned conversion permission matrix PASS 1/1; Deal backend PASS 29/29; frontend affected regression PASS 3/3 test files; production build PASS (2,493 modules). Prior unchanged Quotation 24/24, Pricing 15/15 and Order 21/21 evidence remains valid except the round-2 PDF behavior is now separately covered above.
- **Email evidence:** the history-projection test FAILS on exact baseline `7b02203` as well as the B02 worktree, so it is confirmed pre-existing and deferred to B03. No email/history code changed.
- **Browser/manual:** Round-2 PDF visual and B02-UI-13 reproduction NOT RUN by policy. No schema/patch/DocPerm change; migrate not required. Existing build-generated hashed assets remain excluded and must not be committed.
- **Next:** reviewer checks the round-2 scoped diff and visually confirms Terms on downloaded/emailed PDF. Reproduce B02-UI-13 with the same role, record status and viewport at Chrome 100%; fix only if an authorized action is inaccessible. FINALIZE only after review/manual evidence or approved deferral.

## Previous checkpoint — B01 · 2026-12-02

- **Batch / owner / mode:** B01 · Customer Lifecycle / Tuyền / FIX → HANDOFF.
- **Baseline / branch / worktree:** reviewed implementation baseline `fc9c6db`; current branch `feat/customer-identity-lifecycle` at `9efacf4`. Worktree remains dirty with the existing B01 diff plus generated frontend and Graphify artifacts; generated/Graphify files are excluded from review evidence.
- **Scope:** `CRM-01`, `CRM-02`, `CRM-04`, `CRM-06`, `CRM-07`, `R2-03`; related `CRM-05`, `NEW-03`. Primary `WF-11`; related `WF-01`, `WF-02`, `WF-04`; acceptance `ID-01–ID-06`, `NAV-01/02`, `HIST-03`.
- **Observable acceptance:** Personal conversion preserves one Contact and optional Deal; Company conversion preserves one Company, representative Contact and optional Deal; permission/identity conflict rolls back atomically; retry/concurrency creates no duplicate; converted navigation and Conversation history survive reload without the recorded Lead-page `TypeError`.
- **Completed:** round-1 F01–F05, round-2 R02-01–R02-04, manual findings UI-01–UI-07, round-4 R04-01–R04-03 and round-5 R05-01–R05-02 are implemented without expanding identity or permission policy. Round 5 uses GET for permission-scoped Source Leads, avoids a false zero on request failure and suppresses only the duplicate Lead permission toast. UI-08/UI-09 remain out of scope and unimplemented.
- **Verification:** Round 5 frontend focused regression PASS 15/15; production build PASS; `git diff --check` PASS. Read-only `baseline-qa-v2.localhost` evidence for Contact `r54k8bmvro` returned both `QA Duplicate` and `QA Personal`. Lead 21/21, Inbox/history 15/15, Quotation 24/24 and F03 concurrency evidence remain reusable because Round 5 changes no backend source/dependency. Scoped diff: `/tmp/b01-round5-review.diff`. Browser NOT RUN.
- **Browser:** E2E NOT RUN — pending manual verification. No Playwright/browser automation is part of the final B01 evidence; use `docs/testing/B01_CUSTOMER_LIFECYCLE_MANUAL.md`.
- **Contract/schema:** no field/table/patch added. DocPerm metadata and permission hooks changed; `bench migrate` is required. BF-02 remains controlling; no multi-source merge, realtime, Call Log or many-to-many Contact–Company expansion.
- **Review status:** F01–F05, R02-01–R02-04, R04-01–R04-03 and R05-01–R05-02 remain `IMPLEMENTED — REVIEW PENDING`; UI-01–UI-07 remain `IMPLEMENTED — MANUAL RETEST PENDING` in `docs/reviews/B01_REVIEW.md`. No finding is independently closed. Manual browser role/lifecycle acceptance remains NOT RUN.
- **Schema/runtime:** no new field/table/patch in this FIX. Existing B01 DocPerm metadata still requires migrate on a target site; no migrate was needed for the already-migrated QA site in this turn.
- **Next:** reviewer checks `/tmp/b01-round5-review.diff`, then manually retests only R05-01–R05-02 as needed. FINALIZE only after review/manual evidence or an approved deferral.

## B05 · FINALIZED / ACCEPTED

- Review F01–F05 ACCEPTED. Manual preview 8/8 và retest F04 2/2 PASS trên source tree `fb24ec8`. Giữ regression 7/7, Vite build và checksum 112/112. [Evidence B05](reviews/B05_REVIEW.md).
- B05 tích hợp main `dd26cd7` với một PR trên feat/chat-realtime. Merge và QA0 cutover chờ phê duyệt theo revision.

## B05 · F04/F05 FIX / HANDOFF

- F04 giữ trailing refresh theo lượt tải hiện tại, coalesce nhiều invalidation và bỏ hàng đợi khi đổi conversation/context hoặc mất quyền. Focused component regression **PASS 7/7**. Browser retest F04 chờ trên candidate mới.
- F05 sửa mã manual QA 03/12: RT05 Retry khi API lỗi, RT06 Transfer và thu hồi quyền. Manual **PASS 8/8** thuộc preview đã nghiệm thu. Xem [review B05](reviews/B05_REVIEW.md). Chờ review revision mới trước FINALIZE và Draft PR.

## B05 · FIX / HANDOFF · 03/12/2026

- F01–F03 và UI Inbox/record Chat đã cập nhật trong `feat/chat-realtime`. Manual preview ngày 03/12 **PASS 8/8** do Thư xác nhận; review độc lập đang chờ. Xem [review B05](reviews/B05_REVIEW.md).
- Tree đã test `5ba45b8988b45ea5f7fc7a7473450488253d1681`, release QA b05-b04-b02.TJH7UNOW. Xác minh checksum và evidence xem [review B05](reviews/B05_REVIEW.md).
- Branch giữ baseline `7b02203`. Kiểm tương thích riêng trên candidate B04 + B02, lấy từ main `4fd41de`. Không suy ra trạng thái MERGED/FINALIZED từ evidence thử nghiệm.

## B05 · IMPLEMENTED / HANDOFF · 02/12/2026

- Owner Thư, feat/chat-realtime từ main 7b02203. B01 merged, B04 FINALIZED tại fc0714d / Draft PR #43, QA0 đã đạt scope trên candidate main. QA :18085 dùng lại cùng môi trường.
- After-commit Redis/Socket.IO invalidation rỗng theo user room, gửi tới người đọc được hiện tại và người vừa bị thu hồi. Inbox và record chat tải lại qua API permission-scoped, dedupe theo message name. Reconnect, focus, 15 giây fallback khi socket không kết nối.
- Backend **PASS 15/15** gồm event 3/3, Message 7/7, Inbox/record/permissions 5/5. Frontend **PASS 5/5** và Vite build **PASS**. QA :18085 hash HTTP PASS, Socket.IO :19085 handshake transport PASS. Thư xác nhận manual hai phiên **PASS 6/6**. RT-03 component **PASS 2/2**: giữ đủ tin qua load older/realtime và bỏ response cũ khi chuyển A sang B. Manual riêng RT-03 **NOT RUN**.
- Scope giữ MOCK, schema và policy hiện tại. Review scoped diff chờ Thư sau manual. [Review B05](reviews/B05_REVIEW.md). Checkpoint, diff, hướng dẫn và infra delta tại ~/frappe-crm/handoffs/2026-12-02-b05-realtime.

## B04 · Tích hợp với B02 · 03/12/2026

- `fix/call-customer-context` tại `fc0714d` đối chiếu main `4fd41de` (PR #44). B02 giữ nguyên checkpoint và tài liệu. Delta B04 giữ nguyên nhãn Linked record type và hai file test.
- Thư xác nhận manual B04-01–04 **PASS 4/4** trên QA :18085, tree `9bc6cecb204509a3e43c29d225fdf95474b36b2e`. Giữ Calls 7/7, conversion/transfer permission 1/1, frontend 3/3 file, Vite build và HTTP asset 3/3.
- [Bằng chứng review](reviews/B04_REVIEW.md) đã bổ sung kết quả tích hợp. Review scoped diff và phê duyệt cập nhật cùng PR #43 đang chờ.

## B04 · FINALIZE / ACCEPTED · 02/12/2026

- Thư duyệt scoped diff cuối và phê duyệt FINALIZE, commit/push và Draft PR của fix/call-customer-context. Baseline main 7b02203. [Review nghiệm thu](reviews/B04_REVIEW.md).
- QA :18085 bundle B04: nhãn, WAV DEMO, lưu/mở lại Note **PASS 3/3**; Callback Task và bốn role **PASS**. Evidence Calls 7/7, AI Note 4/4, frontend 9/9 và Recovery 4/4 giữ theo revision đã kiểm.
- Cutover :8000 theo phê duyệt riêng. QA0 tiếp tục giữ bản evidence và phương án một lần sau merge.

## B04 · Manual tích hợp đã xác nhận · 02/12/2026

- Thư xác nhận Administrator trên QA :18085, bundle b04-7b02203. **PASS** Linked record type, phát WAV DEMO, lưu và mở lại đúng Note. Kiểm chỉ đọc sau manual xác minh mỗi Call DEMO có một Note gắn với đúng Call nguồn và hồ sơ. Giữ Calls 7/7, AI Note 4/4, frontend 9/9, Recovery 4/4, Callback Task và các role đã xác nhận.
- Implementation diff giữ b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d. Manual gate đạt, review độc lập của diff cuối đang chờ. FINALIZE, commit, push và Draft PR theo phê duyệt.

## B04 · Preview candidate tích hợp · 02/12/2026

- qa-pr42.localhost:18085 đang phục vụ b04-7b02203 từ archive đã kiểm SHA và 63 tệp, gồm entrypoint. HTTP hash của JS/CSS chính và CallLogDetails-Cf3Fl8cc.js **PASS**. Chunk có Linked record type. Fixture đang mở có selector, Administrator có thể cập nhật Note DEMO hiện có qua candidate. Kiểm chuẩn bị là chỉ đọc.
- Giữ Calls 7/7, AI Note 4/4, frontend 9/9, nhãn Recovery 4/4 và manual QA0 theo build đã nghiệm thu. Lượt manual nhãn/WAV/lưu mở lại Note trên bundle tích hợp đang chờ Thư.
- Hướng dẫn và scoped diff review độc lập tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0. Gate còn thiếu là manual tích hợp và review trước FINALIZE, commit/push/Draft PR.

## B04 · Xác nhận manual và review · 02/12/2026

- Branch fix/call-customer-context, baseline 7b02203. Thư xác nhận PASS trên :18085 cho selector Lead/Contact, mở lại đúng Callback Task, thông tin khách hàng/người phụ trách và bốn vai trò. Bundle B04 có manual Recovery PASS 4/4 cho nhãn Linked record type, diff nhãn và checksum bundle khớp. Asset candidate main ở :18085 vẫn mang nhãn Customer type.
- Giữ focused Calls 7/7, AI Note 4/4 và frontend 9/9. Báo cáo mới chưa tách kết quả manual phát WAV hoặc lưu/deny AI Note. [Review B04](reviews/B04_REVIEW.md).
- Scoped diff cuối và xác nhận manual tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0. Sau review mới FINALIZE và chuẩn bị Draft PR. QA0 dùng cùng site, cutover :8000 cần phê duyệt riêng.

## B04 · Handoff runtime QA · 02/12/2026

- Branch fix/call-customer-context, main 7b02203. QA cô lập qa-pr42.localhost:18085, runtime main đã migrate. Scoped test process chạy patch B04 từ release riêng, kiểm đường dẫn import.
- PASS 7/7 Calls và 4/4 AI Note. Sửa fixture test AI dùng tên manifest riêng để tránh ghi đè manifest DEMO đã restore. QA đã phục hồi manifest và hash tệp, DB sau test khớp trước test. Diff nhãn giữ nguyên, dùng lại frontend 9/9 và manual Recovery 4/4.
- Review diff cập nhật và manual role/callback/AI Note trên runtime mới còn chờ. [Review B04](reviews/B04_REVIEW.md). Hướng dẫn chung và evidence tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0.

## B04 · Handoff sau PR #42 · 02/12/2026

- Chủ nhiệm Thư. `fix/call-customer-context` đã fast-forward lên `7b02203c5e5503abf0aaec2b2ac7d6049353d80d`, giữ cả checkpoint Recovery và tài liệu B01.
- Dùng lại Recovery frontend 9/9 và manual 4/4 với diff nhãn đã duyệt. Vite build cô lập trên baseline mới **PASS**. Compile hai file test và `git diff --check` **PASS**. Runtime backend và manual sau tích hợp **NOT RUN**. [Review B04](reviews/B04_REVIEW.md).
- Đã cập nhật test manager link Lead, customer search theo quyền, callback transfer và deny Sales lưu AI Note. Hai Docker QA cũ không còn bench/site config ở bind mount. Backup preflight của `:8000` đã xác minh, runtime chính vẫn ở `fc9c6db`. Chờ phê duyệt môi trường QA cô lập mới để chạy focused và manual.
- Diff, artifact build và kịch bản test tại `~/frappe-crm/handoffs/2026-12-02-b04-qa0`. Chờ review và manual kết quả mới trước FINALIZE, commit và Draft PR.

## B04 T02a Recovery checkpoint — 02/12/2026

- Chủ nhiệm Thư. Branch `fix/call-customer-context`, baseline GitHub main `9efacf4ec4b656d659ec5756b17149807849b92b`, worktree `~/frappe-crm/doublet-t02a-recovery`. Checklist `CALL-01`, `CALL-02`, `CC-10`.
- Tái lập một dòng nhãn `Linked record type` ở `CallLogDetails.vue` cho cả Calls và Call Logs. Source check **PASS**, focused frontend **9/9 PASS**, Vite build **PASS**, preview HTTP **PASS**. Generated assets và dependency ở bản sao QA riêng.
- Browser manual **4/4 PASS** trên preview chỉ đọc `127.0.0.1:18084` với fixture tổng hợp. Thư đã duyệt diff một dòng. Chốt phạm vi Recovery theo [review B04](reviews/B04_REVIEW.md). Frappe runtime mới và LIVE **NOT RUN**.
- [Kết quả B04 và bước kiểm manual](testing/T02A_ACCEPTANCE_EVIDENCE.md#b04-recovery). Hồ sơ [T02a lịch sử](testing/T02A_ACCEPTANCE_EVIDENCE.md) và [QA0](batches/QA0_BASELINE_QA.md) giữ riêng kết quả từng revision. Checkpoint T01 giữ nguyên bên dưới.

## Previous completed task — T01 Automatic Lead from first inbound message

## Active objective

Triển khai `CRM-06` và `R2-03`: inbound Zalo OA MOCK dùng identity `source + oa_id + external_user_id` để tái sử dụng customer đã liên kết hoặc tự tạo đúng một `DoubleT Lead` khi identity mới đủ rõ. Thiếu identity, ambiguous hoặc conflict phải giữ conversation chưa liên kết để nhân viên xác nhận.

## Baseline

- Baseline: `main` tại `f5caa6c9ee97c165d915961e6cd6fff9bb5c93dc`.
- Working branch: `feat/customer-identity-lifecycle`.
- Site verification: `baseline-qa-v2.localhost`.
- Graphify: snapshot đúng `f5caa6c9`; chỉ dùng định vị, không rebuild.
- Existing generated/local changes phải được bảo toàn và tách khỏi task diff.

## Scope

- Durable customer identity theo source/OA/external user, có unique constraint và provenance.
- Transaction/idempotency/concurrency cho Conversation, Message và automatic Lead.
- Giữ đúng customer đã link; giữ continuity qua Lead conversion.
- Backend permission boundary cho inbound principal và manual review actions.
- Inbox hiển thị automatic link, trạng thái cần xác nhận và route tới Lead/Contact.
- Focused backend/frontend tests, migration, build và browser MOCK acceptance trên QA.
- Cập nhật BF-01/BF-02, WF-04/WF-11, ID-01–ID-06, feature/tracking/evidence liên quan.

## Out of scope

- Thay đổi conversion flow, merge hồ sơ, Zalo LIVE, realtime/Socket.IO, AI/n8n.
- Sửa Frappe core hoặc cấu hình runtime dùng chung.
- Commit, push, merge, deploy hoặc rebuild Graphify.

## Acceptance criteria

1. Tin đầu tiên của identity mới tạo một Lead `source = Zalo OA`, `status = NEW` và link Conversation.
2. Identity đã map dùng đúng Lead/Contact; conversion giữ history/provenance.
3. Thiếu identity, ambiguous hoặc conflict không tự link và không lộ record ngoài quyền.
4. Hai inbound đồng thời cùng identity tạo một Lead, một Conversation, hai Message; retry không tạo trùng; OA khác không bị trộn.
5. Browser MOCK từ Inbox mở đúng linked Lead/Contact; dùng Refresh vì Socket.IO thuộc T02b.

## Verification plan

- Focused controller/DocType tests, gồm transaction/connection độc lập cho concurrency.
- Focused frontend tests cho Inbox identity presentation.
- `bench --site baseline-qa-v2.localhost migrate`, production build và browser MOCK acceptance khi implementation sẵn sàng.
- Ghi command, site, role, PASS/FAIL/NOT RUN; không chạy lại toàn bộ 304 tests.

## Verification result — 2026-11-30

| Hạng mục | Site/role | Kết quả |
| --- | --- | --- |
| Migration | `baseline-qa-v2.localhost` | PASS; schema sync và `backfill_conversation_identity_status` thành công. |
| Backend focused | QA test runner | PASS 7/7 `test_doublet_message`; PASS 13/13 `test_zalo_inbox`. Không chạy lại suite 304. |
| Frontend focused | local Node | PASS 1/1 `node --test frontend/tests/zaloIdentity.test.mjs`. |
| Production build | local workspace | PASS `yarn build`; generated asset hashes được tách khỏi source changes. |
| Independent concurrency | QA, Administrator qua hai `bench execute` process đồng thời | PASS: Conversation `e2072...356c`, Lead `pvmr4654hf`, 2 inbound Message, 1 auto-link Event; retry `duplicate: true`. |
| Browser MOCK | `http://baseline-qa-v2.localhost:8000/doublet-crm/contact-center/inbox`, Administrator | PASS: đúng hostname QA; Refresh; badge `Auto-linked Lead`; đúng OA/user; 2 Message; details `Zalo OA/NEW`; mở `/leads/pvmr4654hf`. Inbox/Lead APIs trả 200. |

Lần concurrency đầu rollback đúng vì QA thiếu master `DoubleT Lead Source/Zalo OA`. Chạy patch seed chính thức hiện có `doublet_crm.patches.setup_zalo_lead_source.execute` riêng trên QA, xác minh record tồn tại rồi chạy lại PASS. Không bypass validation.

Browser ghi nhận một WebSocket-close warning đã hoãn T02b và một `TypeError` trong chunk `ZaloRecordChat` khi mở Lead. Lead detail vẫn tải và thao tác chính không bị chặn; file source đó không đổi trong T01, nên ghi rủi ro ngoài scope thay vì sửa lan sang task khác.

### Commands chính

- `bench --site baseline-qa-v2.localhost migrate`
- `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_message.test_doublet_message`
- `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_message.test_zalo_inbox`
- `node --test frontend/tests/zaloIdentity.test.mjs`
- `yarn build`
- Hai process độc lập gọi `bench --site baseline-qa-v2.localhost execute doublet_crm.zalo_oa.receive_mock_text ...`, sau đó query Conversation/Message/Event/Lead và replay cùng message ID.

### Acceptance summary

1. PASS — identity mới tạo một Lead `Zalo OA/NEW`, link Conversation và hiển thị trong Inbox.
2. PASS trong focused regression — existing link và converted Contact projection được giữ; full conversion UI NOT RUN vì ngoài phạm vi thay đổi.
3. PASS — missing identity/permission denial rollback; Lead+Contact conflict không tự link/tạo mới. Sales User browser matrix NOT RUN.
4. PASS — 2 connection/process độc lập tạo 1 Conversation, 1 Lead, 2 Message; retry không trùng; OA isolation PASS trong automated test.
5. PASS — browser Administrator/MOCK Inbox → Lead bằng Refresh trên đúng site QA.

## Stop conditions

Dừng sau implementation, verification, documentation/evidence và full diff so với baseline. Không tự chọn task tiếp theo. T01 kết luận READY trong phạm vi MOCK; OA LIVE/realtime/multi-source merge vẫn thuộc task khác.

## Review and manual acceptance — 2026-12-02

- Reviewed rounds 1–5.
- Manual core customer lifecycle: PASS in tested scenarios.
- UI-01–07: PASS in tested scenarios.
- R05-01 and R05-02: manual retest PASS, confirmed by user.
- Lead backend: 21/21 PASS.
- Inbox backend: 15/15 PASS.
- Frontend focused: 15/15 PASS.
- Production build: PASS.
- Remaining edge cases: NOT RUN.
- UI-08/UI-09 deferred to B02b.
- User approved publishing B01 for integration review.
