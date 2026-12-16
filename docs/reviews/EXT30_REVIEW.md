# Review & Handoff Record — `EXT-30` · Recurring / Renewal Deals

- **Batch / Feature:** `EXT-30` · Recurring / Renewal Deals (*Tạo Deal định kỳ cho khách gia hạn*)
- **Owner:** Tuyền
- **Branch:** `feat/ext30-recurring-renewal-deals`
- **Baseline:** `origin/main` (`373674e3c14df028793e48712cf5d6aa599c30ef`)
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/ext30-recurring-renewal-deals-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`)
- **Ngày cập nhật:** 16/12/2026

---

## 1. Graphify Evidence

- **Root (`graphify-out/graph.json`, 10,178 nodes, 21,852 links):** `USED` — truy vấn từ khóa `doublet_deal`, `hooks.py`, `permissions.py`, `scheduler` (`91 matched`) → định vị `doublet_deal.py`, `hooks.py`, `permissions.py`; đối chiếu trực tiếp source. Không rebuild Graphify.
- **Frontend (`frontend/graphify-out/graph.json`, 3,298 nodes, 5,872 links):** `USED` — truy vấn từ khóa `DealDetailView`, `DoubleTDealInfoPanel`, `DoubleTDealKanban`, `DealsView`, `DealCreateModal`, `DealCreateView` (`123 matched`) → định vị `DealDetailView.vue`, `DoubleTDealInfoPanel.vue`, `DoubleTDealKanban.vue`, `DealsView.vue`, `router.js`; đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 2. Tóm tắt triển khai (`EXT-30`)

### Schema & Migration
- Mở rộng additive `DoubleT Deal` (`doublet_deal.json` / `doublet_deal.py`):
  - Cấu hình: `is_recurring`, `renewal_interval` (`Monthly`, `Quarterly`, `Semi-Annual`, `Annual`, `Custom Days`), `renewal_interval_days`, `renewal_lead_days` (default `14`), `next_renewal_date`, `renewal_status` (`Inactive`, `Active`, `Paused`, `Completed`, `read_only=1`), `renewal_target_stage`, `renewal_end_date`.
  - Truy vết & chống trùng: `renewed_from_deal`, `renewal_root_deal`, `renewal_cycle_no`, `renewal_key` (`Data(140)`, `unique=1`, `read_only=1`, `no_copy=1`).
  - Chuẩn hóa `renewal_key` rỗng về `None` trong `DoubleTDeal.validate()` để `unique=1` không gây trùng trên Deal thường; cho phép `next_renewal_date` trống khi Deal đang `OPEN` (tự tính khi chốt `WON`) và giữ nguyên `renewal_status` nếu đang `Completed`/`Paused` khi sửa trường khác.
- Tạo mới `DoubleT Renewal Log`: `source_deal`, `renewal_deal`, `renewal_key`, `scheduled_for_date`, `trigger_mode` (`Scheduler`/`Manual`), `status` (`Created`/`Skipped Duplicate`/`Skipped Not Due`/`Skipped Ended`/`Skipped Permission`/`Failed`), `actor`, `message`, `triggered_at`.

### Backend, Scheduler & RBAC
- `doublet_crm/api/recurring_deals.py`:
  - `create_renewal_deal_for_source`: khóa dòng `for_update=True`, kiểm tra `renewal_key` + `UniqueValidationError`/`DuplicateEntryError`, chỉ tự sinh khi Deal nguồn ở Stage `WON`, `is_recurring=1`, `renewal_status="Active"` và (với Scheduler) `today >= next_renewal_date - renewal_lead_days`.
  - Kế thừa: `deal_title` (`<base> (Renewal #<N>)`), Customer (`deal_type`, `contact`, `company`), `deal_owner` (fallback `Administrator` nếu user bị disable), `currency`/`amount` (tính lại tỷ giá mới nhất), B06 Campaign/UTM, B07 `deal_contacts` (lọc contact còn tồn tại & user có quyền `read` trong luồng Manual), EXT-05 `interested_products`; **không** copy Quotation/Order cũ; `after_insert` tự kích hoạt B08 Playbook cho Stage mở đầu; gửi `Notification Log` cho `deal_owner`.
  - `process_due_renewals(as_of_date=None)`: đăng ký `scheduler_events["daily"]` trong `hooks.py`, dùng keyset pagination (`BATCH_SIZE = 200`).
  - APIs: `get_deal_renewal_context` (permission-scoped chain), `update_deal_renewal_settings`, `create_renewal_deal_now`, `run_due_renewals_now` (giữ nguyên `deal_owner` gốc khi `Sales Manager` gọi; `403` với `Sales User` & `Guest`).

### Frontend (`UI_DESIGN_STANDARD.md` v1.0) & i18n
- Quy chuẩn áp dụng: `NAV-01/05`, `BTN-01/02/03`, `DLG-01/02`, `FORM-01/03/04`, `DETAIL-01/02`, `DATA-01`, `ERR-01`, `RES-01/02/03`, `A11Y-01/02`.
- `frontend/src/utils/recurringDeal.js` + `frontend/src/components/Deal/DealRenewalSection.vue` (gắn trong `DoubleTDealInfoPanel.vue`): xem/sửa cấu hình định kỳ, Pause/Resume, `Create Renewal Now` qua Frappe UI `Dialog`, hiển thị `Renewed From Deal` & `Renewal Chain` theo quyền.
- `frontend/src/composables/useDoubleTDeals.js`, `frontend/src/utils/dealFilters.js`, `frontend/src/pages/DealsView.vue`, `frontend/src/components/DoubleTDealKanban.vue`: bộ lọc `All Deals / Recurring Deals / Renewed Deals` và badge `Recurring` / `#N` trên thẻ Kanban.
- `doublet_crm/translations/vi.csv`: bổ sung 45 chuỗi tiếng Việt cho `EXT-30`.

---

## 3. Verification Matrix (`baseline-qa-v2.localhost`)

| Hạng mục | Command / Scope | Kết quả |
|---|---|---|
| QA Backup & Migrate | `bench --site baseline-qa-v2.localhost backup && bench --site baseline-qa-v2.localhost migrate` (`PYTHONPATH=/workspace/worktrees/ext30-recurring-renewal-deals`, backup `20261216_090035`) | **PASS** |
| Backend Focused (`EXT-30`) | `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_recurring_deals` | **PASS 5/5** |
| Backend Regression | `test_doublet_deal` (**29/29**), `test_doublet_deal_kanban` (**14/14**), `test_doublet_deal_contacts` (**4/4**), `test_stage_playbook` (**6/6**) | **PASS 53/53** |
| Frontend Focused + i18n | `node --test frontend/tests/recurringDeal.test.mjs frontend/tests/translation.test.mjs frontend/tests/dealContacts.test.mjs frontend/tests/stagePlaybook.test.mjs` | **PASS 17/17** |
| Production Build | `vite build --base=/assets/doublet_crm/frontend/` (2528 modules, `1m 6s`; đã gỡ symlink `node_modules`) | **PASS** |
| Manual Browser QA | Chrome zoom `100%` (`1440×900`, `1366×768`) & `390×844` | **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`) |

---

## 4. Hướng dẫn Manual Browser QA (cho Tuyền)

1. **Cấu hình Deal định kỳ & Chốt WON:**
   - Mở một Deal `OPEN` ở `/doublet-crm/deals/<id>`, mở card **Recurring & Renewal** ở Right Sidebar → **Edit** → bật **Enable Recurring Renewal**, chọn chu kỳ `Monthly` (hoặc `Quarterly`), `Lead Days = 14`, để trống `Next Renewal Date` → **Save**.
   - Chuyển Deal sang Stage `WON` → xác nhận `Next Renewal Date` tự tính và nút **Create Renewal Now** xuất hiện.
2. **Tạo Deal gia hạn & Chống trùng:**
   - Bấm **Create Renewal Now** → xác nhận trong Dialog → chuyển sang Deal mới có tiêu đề `... (Renewal #1)`, giữ nguyên Customer, Amount/Currency, Campaign/UTM, Contact Roles, Interested Products và tự kích hoạt Stage Playbook (B08).
   - Quay lại Deal gốc kiểm tra `Renewal Status = Completed` và **Renewal Chain** hiển thị link 2 chiều; kiểm tra badge `#1` trên Kanban và bộ lọc `Recurring Deals` / `Renewed Deals` ở `/doublet-crm/deals`.
3. **RBAC & Responsive:**
   - `Sales User` khác owner bị chặn `403` khi mở Deal không được chia sẻ; Chrome zoom `100%` và `390×844` không tràn ngang, nút không bị cắt.

---

## 5. Scoped Diff

- File diff: `/tmp/ext30-recurring-renewal-deals-review.diff` (xuất qua `scripts/agent/export-review-diff.py`).
- Đã loại trừ: `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`, `graphify-out/**`, `frontend/graphify-out/**` và 13 file dirty có sẵn ngoài scope trên worktree.
