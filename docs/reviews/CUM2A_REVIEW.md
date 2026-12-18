# Review Record — Cụm 2A (`EXT-12`, `EXT-25`, `EXT-26`)

- **Batch / Luồng:** `Cụm 2A · Task Auto-Triage, Saved Views & Row-Validated Import/Export` (`EXT-12`, `EXT-25`, `EXT-26`)
- **Owner:** Tuyền | **Branch:** `feat/cum2a-triage-saved-views-import` | **Baseline:** `origin/main` (`9d91922`)
- **Spec:** [CUM2A_SPEC.md](../specs/CUM2A_SPEC.md)
- **Trạng thái:** `FINALIZED`

## Các điểm đã vá sau review (18/12/2026)

1. **P1 — `frontend/src/components/Common/TagFilterSelect.vue`:**
   - Bổ sung `watch(() => props.modelValue, ..., { immediate: true })` với guard `lastResolvedTag` để đồng bộ `docnames-resolved` khi `applySavedView` / `clearSavedView` thay đổi `selectedTag` bằng code (trả `null` khi rỗng, gọi `get_tagged_docnames` khi có giá trị, không gọi trùng khi `@change` vừa bắn).
2. **P1 — `frontend/src/components/SavedViewSelector.vue` & `frontend/src/components/TaskTriageQueue.vue`:**
   - Đổi `const { user } = sessionStore()` sang `const { user } = storeToRefs(sessionStore())` (từ `pinia`) và sử dụng `user.value` để giữ reactivity.
3. **P2 — `frontend/src/components/ListExportMenu.vue`:**
   - Kiểm tra `call('frappe.client.has_permission', { doctype: props.doctype, docname: '', perm_type: 'export' })` trong `onMounted` và dùng `v-if="canExport"` để ẩn nút Export khi user thiếu `DocPerm export` (ví dụ `Sales User` trên `Tasks.vue`).

## Ma trận kiểm thử & Nghiệm thu

| Hạng mục | Lệnh / Phạm vi | Trạng thái | Ghi chú |
|---|---|---|---|
| Frontend focused & regression | `node --test frontend/tests/taskTriage.test.mjs frontend/tests/savedViews.test.mjs frontend/tests/dataTransfer.test.mjs frontend/tests/translation.test.mjs frontend/tests/b15BulkExport.test.mjs frontend/tests/taskFilters.test.mjs` | **23/23 PASS** | Chạy trực tiếp sau khi vá 3 điểm P1/P2 |
| Python syntax | `python -m py_compile` trên 7 file Python mới | **PASS** | — |
| Backend backup, migrate & tests | `baseline-qa-v2.localhost` (`bench migrate`, `test_task_triage`, `test_saved_views`, `test_data_transfer` & regression) | **PASS** | Theo xác nhận từ WSL của Tuyền (18/12/2026) |
| Production build | `vite build --base=/assets/doublet_crm/frontend/` trên `baseline-qa-v2.localhost` | **PASS** | Theo xác nhận từ WSL của Tuyền (18/12/2026) |
| Manual Browser QA | Preview & test tay trên `doublet.localhost` | **PASS** | Theo xác nhận test tay trên `doublet.localhost` của Tuyền; kiểm tra đầy đủ `390px` / ma trận role mở rộng: **approved deferral** sang QA1/QA4 trên `main` |
