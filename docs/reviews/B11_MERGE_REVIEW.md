# B11 · Unified Needs Review & Duplicate Merge with Approval — Review & Handoff

- **Batch / Luồng:** `Cụm 1B · Unified Needs Review & Duplicate Merge with Approval` (`CRM-06`, `NEW-03`, `EXT-04`)
- **Owner:** Tuyền | **Branch:** `feat/b11-unified-needs-review-merge`
- **Baseline:** `origin/main` (`b0ba92e`)
- **Đặc tả:** [B11_MERGE_DUPLICATE_SPEC.md](../specs/B11_MERGE_DUPLICATE_SPEC.md)
- **Trạng thái:** `FINALIZED · ACCEPTED` (Scoped diff `b11-unified-needs-review-merge-review.diff` **ACCEPTED** + đã vá 4 điểm P1/P2: `_reparent_conversations` persist DB, `MergeRequestDetailModal.vue` dùng `sessionStore`, `_zalo_needs_review_items` đẩy `or_filters` vào `frappe.get_list`, `DoubleTContactDataPanel.vue` giữ cảnh báo khi `Failed`; Manual Browser QA `NOT RUN` — **approved deferral** sang QA1/QA4 trên `main`)

---

## 1. Phạm vi triển khai

### 1.1 Schema & DocTypes
- Tạo mới `DoubleT Duplicate Merge Request` (`doublet_crm/doublet_crm/doctype/doublet_duplicate_merge_request/`): vòng đời `Pending → Approved → Merged / Rejected / Cancelled / Failed / Dismissed`, `pair_key`, `field_overrides_json`, `reason`, `review_note`, `execution_summary_json`, kèm permission hooks (`merge_request_permission_query`, `merge_request_has_permission`).
- Tạo mới `DoubleT Duplicate Merge Log` (`doublet_crm/doublet_crm/doctype/doublet_duplicate_merge_log/`): nhật ký kiểm toán bất biến lưu `before_snapshot_json`, `after_snapshot_json`, `reparent_counts_json`, `actor`, `occurred_at`, `note`.
- Bổ sung 2 trường additive `read_only=1`, `no_copy=1` (`merged_into`, `merged_at`) vào `DoubleT Contact`, `DoubleT Company`, `DoubleT Lead` (chính sách Soft-Merge, không hard-delete).

### 1.2 Backend (`doublet_crm/api/duplicate_merge.py` & `hooks.py`)
- **`NEW-03` (`get_unified_needs_review`):** gom hàng chờ `Needs Review` từ Zalo OA (`DoubleT Conversation`), Email (`Communication`), WooCommerce (`DoubleT WooCommerce Log`) theo đúng permission scope từng kênh; `Sales Manager` & `Sales User` nhận `channel_access.woocommerce = False`, `counts.woocommerce = None`; `Guest` chặn `HTTP 403`.
- **`CRM-06` (`scan_duplicates`, `get_record_duplicates`, `dismiss_duplicate_pair`):** chuẩn hóa Email, SĐT (`+84` ↔ `0`), Mã số thuế, Tên; phân loại `Definite` / `Probable`; loại trừ bản ghi `merged_into` và cặp `Dismissed` (`Keep Separate`); permission-scoped cả 2 bản ghi.
- **`EXT-04` (`preview_merge`, `create_merge_request`, `list_merge_requests`, `get_merge_request`, `approve_merge_request`, `reject_merge_request`, `cancel_merge_request`, `execute_merge`):** quy trình `Request → Approve/Reject → Execute Merge` chạy trong `frappe.db.savepoint` + deterministic row locks; bảo toàn toàn bộ liên kết (Deals, Deal Contacts dedupe, Quotations & Orders giữ nguyên snapshot, Conversations + Events, WooCommerce, Tasks/Notes/Appointments/Calls/Communications/Comments/Files giữ `is_private`); idempotent khi retry; rollback sạch khi lỗi.

### 1.3 Frontend (`UI_DESIGN_STANDARD.md` v1.0) & i18n
- `frontend/src/utils/duplicateMerge.js`, `frontend/src/pages/DataHygieneView.vue` (`/data-hygiene?tab=needs-review|duplicates|requests`), `frontend/src/components/DataHygiene/MergeComparisonModal.vue`, `frontend/src/components/DataHygiene/MergeRequestDetailModal.vue`.
- Tích hợp `router.js`, `AppSidebar.vue` (**Data Hygiene**), nút **Request Merge** trên `DoubleTContactDataPanel.vue`, và banner `merged_into` kèm nút **Open Primary Record** trên `ContactDetailView.vue`, `DoubleTEntityDetail.vue`, `FrappeLead.vue`.
- `doublet_crm/translations/vi.csv`: bổ sung 92 chuỗi tiếng Việt (0 missing keys).

---

## 2. Verification Matrix

| Hạng mục | Site / Môi trường | Command | Kết quả |
|---|---|---|---|
| QA Backup & Migrate | `baseline-qa-v2.localhost` (`crm-frappe-1`) | `bench --site baseline-qa-v2.localhost backup; bench --site baseline-qa-v2.localhost migrate` | **PASS** (`20261218_090822`) |
| Backend Focused | `baseline-qa-v2.localhost` | `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_duplicate_merge` | **PASS 5/5** (đã bổ sung assertion MariaDB cho `DoubleT Conversation`, dedupe `DoubleT Deal Contact`, giữ snapshot `DoubleT Quotation`/`DoubleT Order`) |
| Backend Regression | `baseline-qa-v2.localhost` | `test_woocommerce` (24/24), `test_history` (12/12), `test_zalo_inbox` (15/15), `test_email_inbox` (16/16), `test_doublet_lead` (21/21), `test_doublet_deal` (29/29), `test_doublet_quotation` (27/27), `test_doublet_order` (21/21) | **PASS 165/165** (Tổng BE: **170/170 PASS**) |
| Frontend Focused & i18n | Host Node | `node --test frontend/tests/duplicateMerge.test.mjs frontend/tests/translation.test.mjs` | **PASS 9/9** |
| Production Build | `crm-frappe-1` | `./node_modules/.bin/vite build --base=/assets/doublet_crm/frontend/` | **PASS** (`2553` modules, `45.08s`; symlink `node_modules` đã gỡ) |
| Manual Browser QA | Chrome `100%` (`1440×900`, `1366×768`, `390×844`) | Kiểm tra thủ công bởi người dùng | **NOT RUN** (**approved deferral** sang QA1/QA4 trên `main`) |

---

## 3. Hướng dẫn Manual Browser QA (sau HANDOFF)
1. Đăng nhập **Sales User**: mở `/data-hygiene`, kiểm tra tab **Needs Review** (chỉ thấy Zalo được giao & Email mailbox được gán; WooCommerce hiện `Restricted`), sang tab **Duplicates** gửi 1 yêu cầu gộp Contact.
2. Đăng nhập **Sales Manager**: mở `/data-hygiene?tab=requests`, mở chi tiết yêu cầu, kiểm tra bảng so sánh / **Approve & Merge**.
3. Mở Contact chính xác nhận các trường chọn giữ lại, Deal/Quotation/Order/Activity/Chat/File được bảo toàn; mở Contact trùng xác nhận hiển thị banner `Hồ sơ này đã được gộp vào...` và nút **Mở hồ sơ chính**.
