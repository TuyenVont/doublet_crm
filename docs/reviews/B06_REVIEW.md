# B06 · Campaign & UTM Tracking (`X-01`) — Implementation Handoff & Review Record

- **Batch:** `B06` · Campaign & UTM Tracking (`X-01`)
- **Owner:** Tuyền | **Branch:** `feat/b06-campaign-utm` | **Baseline:** `main`
- **Trạng thái:** `FINALIZED` (Đã hoàn tất Backend/Frontend focused tests, Vite build, QA migrate và Manual Browser QA Chrome `100%` & `390px` **PASS 4/4** luồng)
- **Ngày bàn giao:** 10/12/2026
- **Quyết định MVP đã chốt:**
  1. `Sales User` chỉ có quyền `read` trên `DoubleT Campaign` (chỉ `Administrator` / `System Manager` / `Sales Manager` được `create`/`write`/`delete`).
  2. Người có quyền `write` trên `DoubleT Deal` được phép chỉnh sửa `campaign` / `utm_*` sau khi convert từ Lead.
- **Ranh giới an toàn:** Không sửa `apps/frappe/`, không dùng `crm.api.*`, không đụng code Contact Center của Thư.

---

## 1. Graphify Evidence

- **Graphify:** `USED`
  - **Root (`graphify-out/graph.json`, 10,178 nodes / 21,852 edges):** Truy vấn thực thể `doublet_lead`, `doublet_deal`, `convert_to_deal`, `campaign`, `utm`, `lead_source` → định vị `doublet_lead.py/.json`, `doublet_deal.py/.json`, `doublet_lead_source.py/.json`, `test_doublet_lead.py`, `test_doublet_deal.py`. Đối chiếu trực tiếp `hooks.py`, `permissions.py`, `api/__init__.py`.
  - **Frontend (`frontend/graphify-out/graph.json`, 3,298 nodes / 5,872 edges):** Truy vấn thực thể `LeadsView`, `DealsView`, `FrappeLead`, `DealDetailView`, `LeadCreateModal`, `DealCreateModal`, `campaign`, `sidebar`, `router` → định vị `router.js`, `AppSidebar.vue`, `LeadsView.vue`, `DealsView.vue`, `LeadCreateModal.vue`, `DealCreateModal.vue`, `DoubleTLeadInfoPanel.vue`, `DoubleTDealInfoPanel.vue`. Đối chiếu trực tiếp `useDoubleTLeads.js`, `useDoubleTDeals.js`, `dealFilters.js`, `dealContext.js`.
  - Không rebuild/update Graphify.

---

## 2. Files Changed (Scoped)

### Backend
- `[NEW]` `doublet_crm/doublet_crm/doctype/doublet_campaign/__init__.py`
- `[NEW]` `doublet_crm/doublet_crm/doctype/doublet_campaign/doublet_campaign.json`
- `[NEW]` `doublet_crm/doublet_crm/doctype/doublet_campaign/doublet_campaign.py`
- `[NEW]` `doublet_crm/doublet_crm/doctype/doublet_campaign/test_doublet_campaign.py`
- `[NEW]` `doublet_crm/api/campaigns.py`
- `[MODIFY]` `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.json`
- `[MODIFY]` `doublet_crm/doublet_crm/doctype/doublet_lead/doublet_lead.py`
- `[MODIFY]` `doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.json`
- `[MODIFY]` `doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.py`

### Frontend
- `[NEW]` `frontend/src/utils/campaigns.js`
- `[NEW]` `frontend/src/components/Modals/CampaignModal.vue`
- `[NEW]` `frontend/src/components/CampaignAttributionSection.vue`
- `[NEW]` `frontend/src/pages/CampaignsView.vue`
- `[NEW]` `frontend/tests/campaigns.test.mjs`
- `[MODIFY]` `frontend/src/router.js`
- `[MODIFY]` `frontend/src/components/Layouts/AppSidebar.vue`
- `[MODIFY]` `frontend/src/utils/dealFilters.js`
- `[MODIFY]` `frontend/src/utils/pagedLookup.js`
- `[MODIFY]` `frontend/src/components/Controls/Link.vue`
- `[MODIFY]` `frontend/src/composables/useDoubleTLeads.js`
- `[MODIFY]` `frontend/src/composables/useDoubleTDeals.js`
- `[MODIFY]` `frontend/src/pages/LeadsView.vue`
- `[MODIFY]` `frontend/src/pages/DealsView.vue`
- `[MODIFY]` `frontend/src/components/Modals/LeadCreateModal.vue`
- `[MODIFY]` `frontend/src/components/Modals/DealCreateModal.vue`
- `[MODIFY]` `frontend/src/components/Lead/DoubleTLeadInfoPanel.vue`
- `[MODIFY]` `frontend/src/components/Deal/DoubleTDealInfoPanel.vue`

### Docs
- `[NEW]` `docs/reviews/B06_REVIEW.md`
- `[MODIFY]` `docs/CURRENT_TASK.md`

### Excluded from Scoped Diff
- `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `frontend/components.d.ts` (generated Vite build outputs)
- `graphify-out/**`, `frontend/graphify-out/**`

---

## 3. Schema / Migration Impact & Compatibility

- **Additive schema:** Tạo mới bảng `tabDoubleT Campaign` và thêm 6 cột optional (`campaign`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) vào `tabDoubleT Lead` và `tabDoubleT Deal`.
- **QA Backup & Migrate (`baseline-qa-v2.localhost`):**
  - Backup: `20261210_131650-baseline-qa-v2_localhost-database.sql.gz` — **PASS**
  - Migrate (`PYTHONPATH=/workspace/worktrees/b06-campaign-utm bench --site baseline-qa-v2.localhost migrate`): **PASS**
- **Compatibility:** Tương thích ngược 100%; không cần data backfill; Lead không có Campaign/UTM vẫn convert bình thường; `emptyDealForm()` giữ nguyên contract cũ.

---

## 4. Verification Matrix

| Hạng mục | Command / Scope | Site / Role | Kết quả |
|---|---|---|---|
| Python compile & JSON parse | `python -m py_compile ...` & `json.load(...)` | Local | **PASS** |
| QA Backup + Migrate | `bench --site baseline-qa-v2.localhost backup && migrate` (`PYTHONPATH=.../b06-campaign-utm`) | `baseline-qa-v2.localhost` | **PASS** |
| Backend Campaign tests | `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_campaign.test_doublet_campaign` | `baseline-qa-v2.localhost` (Admin, Sales Manager, 2 Sales Users, Guest 403, HTTP GET/POST) | **PASS 5/5** (3.795s) |
| Backend Lead regression | `... --module doublet_crm.doublet_crm.doctype.doublet_lead.test_doublet_lead` | `baseline-qa-v2.localhost` | **PASS 21/21** (2.950s) |
| Backend Deal regression | `... --module doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal` | `baseline-qa-v2.localhost` | **PASS 29/29** (6.614s) |
| Frontend focused tests | `node --test frontend/tests/campaigns.test.mjs frontend/tests/pagedLookup.test.mjs frontend/tests/dealContext.test.mjs frontend/tests/permissions.test.mjs` | Local Node | **PASS 19/19** |
| Production Vite build | `./node_modules/.bin/vite build --base=/assets/doublet_crm/frontend/` | Container `crm-frappe-1` | **PASS** (2515 modules, 59.15s) |
| Manual Browser QA | Chrome 100% (`1440×900`, `1366×768`, `1024×768`) + `390×844` | `baseline-qa-v2.localhost` (User manual QA: 4/4 luồng) | **PASS** |

---

## 5. UI Design Standard Compliance (`UI_DESIGN_STANDARD.md` v1.0)

- **Rule IDs áp dụng:** `NAV-01/04/05`, `BTN-01..03`, `DLG-01/02`, `FORM-01..04`, `LOOK-01..06`, `LIST-01..04`, `ERR-01`, `DATA-01`, `RES-01..03`, `A11Y-01/02`.
- **Reuse (`UI-A01`):** Tái sử dụng `Dialog`, `Button`, `Badge`, `TextInput`, `Dropdown`, `Link`, `RecordLoadError`, `EmptyState`, `LayoutHeader`, `ViewBreadcrumbs` và tạo component dùng chung `CampaignAttributionSection.vue` cho cả Lead & Deal detail.
- **Visual / Responsive (`UI-A04`):** **PASS** (Manual Browser QA trên Chrome 100% và `390px` xác nhận 4/4 luồng đạt).

---

## 6. Manual Browser QA Checklist (**PASS**)

Thực hiện trên Chrome zoom **100%** (`1440×900`, `1366×768`, `1024×768`) và smoke hẹp (`390×844`):
1. **Admin / Sales Manager CRUD Campaign (`/campaigns`):** Tạo Campaign mới (tự sinh slug tiếng Việt), sửa thông tin, kiểm tra KPI cards và bảng thống kê hiển thị đúng (`tabular-nums`, căn phải cột tiền/số). Thử tạo ngày kết thúc < ngày bắt đầu → báo lỗi inline.
2. **Lead → Deal Inheritance:** Tạo Lead mới gắn Campaign + UTM (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) → mở chi tiết Lead kiểm tra section **Campaign & UTM** → bấm **Convert to Deal** → mở Deal mới xác nhận tự động kế thừa đủ 6 trường; thử sửa UTM trên Deal và lưu lại.
3. **Stats & Drill-down:** Quay lại `/campaigns`, kiểm tra số `Leads`, `Deals`, `Deal Value` cập nhật khớp → click số `Leads` / `Deals` để drill-down sang `/leads?campaign=...` và `/deals?campaign=...` → kiểm tra lọc đúng trên cả **List View** và **Kanban View**, thử nhập ô `Filter UTM...`.
4. **Permissions:** Đăng nhập `Sales User` → vào `/campaigns` xác nhận **ẩn** nút Create/Edit/Delete và số liệu chỉ tính Lead/Deal trong phạm vi quyền của user đó. Gọi `/api/method/doublet_crm.api.campaigns.get_campaign_stats` khi chưa đăng nhập (Guest) → nhận HTTP `403`.
