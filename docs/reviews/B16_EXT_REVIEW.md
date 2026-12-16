# B16-Ext · Email Templates & Quick Replies · FINALIZED 16/12/2026

- **Batch / Checklist IDs:** `B16-Ext` (`EXT-22`, `CC-06`)
- **Owner:** Tuyền | **Branch:** `feat/b16-templates-quick-replies` | **Baseline:** `origin/main` (`ce4905c3a830ee075993fd665a038d340b72c460`)
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b16-templates-quick-replies-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang đợt QA1/QA4 trên `main`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`, `21,852 links`): truy vấn `email`, `zalo`, `quotation_email`, `template` → định vị `doublet_crm/zalo_inbox.py`, `doublet_crm/zalo_oa.py`, `quotation_email.py`, `test_quotation_email.py`, `test_zalo_inbox.py`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`, `5,872 links`): truy vấn `email`, `zalo`, `quotation`, `inbox`, `template` → định vị `ZaloInbox.vue`, `ZaloConversationThread.vue`, `ZaloRecordChat.vue`, `QuotationForm.vue`, `QuotationEmails.vue`.
  - `FALLBACK` có giới hạn cho các file B16 mới sau snapshot (`email_inbox.py`, `ContactCenterInbox.vue`, `EmailInbox.vue`, `EmailActionDialog.vue`), đã đối chiếu trực tiếp source. Không rebuild Graphify.

## Phạm vi triển khai

1. **Schema & DocTypes (2 DocType độc lập, không seed dữ liệu mẫu):**
   - `DoubleT Email Template` (`template_name` unique, `category`, `subject`, `body`, `is_active`, `sort_order`, `description`).
   - `DoubleT Quick Reply` (`title`, `shortcut` unique & chuẩn hóa rỗng về `None` trong `validate()`, `channel`, `category`, `content`, `is_active`, `sort_order`).
   - DocPerm: `System Manager` & `Sales Manager` CRUD; `Sales User` chỉ đọc (`read`).
2. **Backend API & Safe Placeholder Engine (`doublet_crm/api/templates.py`):**
   - 8 endpoint: `list_email_templates`, `save_email_template`, `delete_email_template`, `render_email_template`, `list_quick_replies`, `save_quick_reply`, `delete_quick_reply`, `render_quick_reply`.
   - Chặn `Guest` (`403`), chặn `Sales User` tạo/sửa/xóa (`403`) và chặn `Sales User` render mẫu `is_active=0` (`403`).
   - Regex allowlist 12 placeholder (`customer_name`, `contact_name`, `company_name`, `lead_name`, `customer_email`, `deal_name`, `quotation_name`, `quotation_total`, `quotation_valid_until`, `quotation_currency`, `agent_name`, `agent_email`), không dùng Jinja2 (chống SSTI), kiểm quyền `read` trên bản ghi chính và các bản ghi liên kết, format `quotation_total` theo tiền tệ `fmt_money`, giữ nguyên token thiếu trong `missing_placeholders`.
3. **Frontend & UI/UX (`UI_DESIGN_STANDARD.md` v1.0 — `NAV-01/06`, `BTN-01..03`, `DLG-01`, `FORM-01..03`, `LOOK-01/05`, `ERR-01`, `RES-01..03`, `A11Y-01/02`):**
   - `frontend/src/utils/messageTemplates.js`: pure helpers (`extractSlashQuery`, `insertTextAtCursor`, `needsOverwriteConfirm`, `filterQuickReplies`).
   - `frontend/src/components/Templates/EmailTemplatePicker.vue`: tích hợp vào `QuotationForm.vue` (Send by Email), `QuotationEmails.vue` (Reply), `EmailActionDialog.vue` (New email) và `EmailInbox.vue` (Reply `bodyOnly`), có xác nhận ghi đè bằng Frappe `Dialog` và cảnh báo placeholder chưa điền.
   - `frontend/src/components/Templates/QuickReplyPicker.vue`: tích hợp vào `ZaloConversationThread.vue` (phủ cả `ZaloInbox.vue` và `ZaloRecordChat.vue`) và `EmailInbox.vue` (Reply), hỗ trợ nút bấm & `/shortcut`, chặn `Enter` gửi tin khi popover đang mở và tôn trọng IME tiếng Việt (`!isComposing`).
   - `frontend/src/pages/MessageTemplatesView.vue` (`/contact-center/templates`): trang quản lý 2 tab `Email Templates` | `Quick Replies`, gắn vào `AppSidebar.vue` & `ContactCenterInbox.vue`, responsive desktop table / mobile cards (`390px`).
   - `doublet_crm/translations/vi.csv`: bổ sung đầy đủ chuỗi tiếng Việt mới.

## Kết quả kiểm thử (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b16-templates-quick-replies`)

| Hạng mục | Lệnh / Phạm vi | Kết quả |
|---|---|---|
| QA Backup & Migrate | `bench --site baseline-qa-v2.localhost backup` (`20261216_092502`) + `migrate` | **PASS** |
| Backend focused | `doublet_crm.test_message_templates` | **PASS 4/4** |
| Backend regression | `test_email_inbox` (**16/16**), `test_quotation_email` (**10/10**), `test_zalo_inbox` (**15/15**) | **PASS 41/41** |
| Frontend focused | `node --test frontend/tests/messageTemplates.test.mjs frontend/tests/translation.test.mjs` | **PASS 8/8** |
| Production build | `vite build --base=/assets/doublet_crm/frontend/` (`2532` modules, `49.37s`) | **PASS** |
| Manual Browser QA | Chrome `100%` (`1440×900`, `1366×768`, `390×844`) | **NOT RUN (approved deferral sang QA1/QA4 trên `main`)** |

## Hướng dẫn Manual Browser QA

1. Đăng nhập **Sales Manager** → vào Contact Center → **Templates** (`/contact-center/templates`):
   - Tạo 1 Email Template có `{{customer_name}}`, `{{quotation_name}}`, `{{quotation_total}}`, `{{quotation_valid_until}}`.
   - Tạo 2 Quick Replies (1 có shortcut `/baogia`, 1 để trống shortcut) kiểm tra lưu thành công không lỗi trùng shortcut.
2. Đăng nhập **Sales User**:
   - Mở `/contact-center/templates`: chỉ thấy các mẫu đang Active, không có nút Tạo/Sửa/Xóa.
   - Mở **QuotationForm** → `Send by Email` → bấm `Use template` → chọn mẫu → kiểm tra điền đúng Subject/Body, sửa nội dung rồi gửi (hoặc đóng dialog).
   - Mở **Inbox → Zalo OA** (và **Inbox → Email** Reply) → gõ `/baogia` (cả với bộ gõ tiếng Việt Telex/VNI), bấm `Enter` → xác nhận chỉ chèn mẫu vào ô soạn, **không tự gửi tin**; sửa và bấm Send bình thường.
3. Kiểm tra responsive tại `1440×900`, `1366×768` và `390×844` (Chrome zoom `100%`), đảm bảo không tràn ngang hay bị che nút.
