# EXT-16 & EXT-23 Review Record (Cụm 1A)

- **Batch / Luồng:** `Cụm 1A · Dynamic Stage Required Fields & Lead Assignment Rules` (`EXT-16`, `EXT-23`)
- **Owner:** Tuyền
- **Branch:** `feat/ext16-ext23-stage-rules-lead-routing`
- **Baseline:** `origin/main` (`5c50fe6e2f9c91d0e2e8bf674be5e79ddd6cef56`)
- **Spec:** [EXT16_EXT23_SPEC.md](../specs/EXT16_EXT23_SPEC.md)
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/ext16-ext23-stage-rules-lead-routing-review.diff` **ACCEPTED** kèm vá P2 `lost_reason` cho Stage `LOST`; Automated BE/FE tests + `bench migrate` + `vite build` **PASS**; Manual Browser QA **NOT RUN** — **approved deferral** sang QA1/QA4 trên `main`)

## Verification Summary (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/ext16-ext23-stage-rules-lead-routing`)

- **Backup & Migrate:** `20261218_084203-baseline-qa-v2_localhost-database.sql.gz` + `bench --site baseline-qa-v2.localhost migrate` — **PASS**.
- **Backend Focused & Regression (`77/77 PASS`):**
  - `doublet_crm.test_stage_rules`: **4/4 PASS** (RBAC 4 vai trò + Guest `403`, allowlist/uniqueness validation, enforcement khi tạo/chuyển Stage + bỏ qua `company` trên `PERSONAL` Deal, tự append `lost_reason` khi chuyển Stage `LOST` thiếu field khác, tương thích ngược Deal cũ ở nguyên Stage).
  - `doublet_crm.test_lead_routing`: **3/3 PASS** (RBAC 4 vai trò + Guest `403`, Round Robin + fallback khi user disabled + `preview_lead_assignment` read-only, tôn trọng `lead_owner` chỉ định sẵn + Manager reassignment + chặn `Sales User` spoof `lead_owner`).
  - `doublet_crm.test_stage_playbook`: **6/6 PASS**.
  - `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal`: **29/29 PASS**.
  - `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal_kanban`: **14/14 PASS**.
  - `doublet_crm.doublet_crm.doctype.doublet_lead.test_doublet_lead`: **21/21 PASS**.
- **Frontend Focused & Regression (`12/12 PASS`):**
  - `node --test frontend/tests/stageRules.test.mjs frontend/tests/leadRouting.test.mjs frontend/tests/stagePlaybook.test.mjs frontend/tests/translation.test.mjs` — **12/12 PASS** (gồm `vi.csv` 0 missing keys, 0 placeholder mismatches).
- **Production Build:** `vite build --base=/assets/doublet_crm/frontend/` — **PASS** (`2549 modules transformed`, `1m 53s`; đã gỡ symlink `node_modules`).
- **Manual Browser QA (Chrome `100%` & `360px`/`390px`):** **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`).

## Manual Browser QA Guide
1. **EXT-16 (Cấu hình & Enforce):**
   - Đăng nhập `Sales Manager` → `/doublet-crm/settings/stage-playbooks` → chọn một Stage → thêm trường bắt buộc (VD: `Amount`, `Expected Close Date`) → nhấn **Save Rules** → tải lại trang xác nhận dữ liệu lưu đúng.
   - Chuyển sang `/doublet-crm/deals?view=kanban` → kéo Deal thiếu `Amount` sang Stage vừa cấu hình → modal **Bổ sung trường bắt buộc** nền trắng đặc hiện ra → nhấn **Cancel** xác nhận thẻ Kanban quay về cột cũ; kéo lại và điền đủ → nhấn **Lưu & Chuyển Stage** xác nhận chuyển thành công.
   - Thử tương tự trên Deal Detail (`/doublet-crm/deals/<id>`).
   - Đăng nhập `Sales User` → kiểm tra `/doublet-crm/settings/stage-playbooks` chỉ xem (không có nút thêm/lưu rules).
2. **EXT-23 (Rule phân bổ Lead):**
   - Đăng nhập `Sales Manager` → `/doublet-crm/leads` → nhấn **Luật phân bổ Lead** → tạo rule `Round Robin` theo `Source` + `UTM Source` + `Fallback User` → dùng **Thử định tuyến** kiểm tra kết quả.
   - Tạo Lead mới để trống `Lead Owner` khớp điều kiện → xác nhận tự động gán luân phiên và hiển thị dòng `Tự động gán theo luật` trên `DoubleTLeadInfoPanel`.
   - Tạo Lead mới có chọn sẵn `Lead Owner` → xác nhận không bị rule ghi đè.
   - Kiểm tra responsive tại `360×800` / `390×844` và zoom Chrome `100%`.
