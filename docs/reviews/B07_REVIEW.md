# B07 Review & Verification Record — Contact Role (`EXT-02`)

- **Batch / Checklist ID:** `B07` · Contact Role (`EXT-02` unlocked; `EXT-28` Custom Fields & Tags remain out of scope)
- **Owner:** Tuyền | **Branch:** `feat/b07-contact-role` | **Baseline:** `origin/main` (`9a49127`)
- **Trạng thái:** `FINALIZED` (Scoped diff `/tmp/b07-contact-role-review.diff` **ACCEPTED**; Manual Browser QA `NOT RUN` — **approved deferral** sang đợt QA1/QA4 trên `main`)
- **Cập nhật:** 16/12/2026

## 1. Phạm vi triển khai

- **Schema & Migration:**
  - Tạo Child Table DocType `DoubleT Deal Contact` (`doublet_crm/doublet_crm/doctype/doublet_deal_contact/`): `contact` (`Link → DoubleT Contact`, reqd), `role` (`Select`: `Decision Maker`, `Operator`, `Quotation Contact`, `Technical Evaluator`, `Billing / Finance`, `Other`, reqd), `is_primary` (`Check`), `notes` (`Small Text`).
  - Cập nhật `DoubleT Deal` (`doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.json`): thêm field additive `deal_contacts` (`Table → DoubleT Deal Contact`, `permlevel: 2`), giữ nguyên tương thích `DoubleT Deal.contact`.
- **Backend & RBAC:**
  - `doublet_crm/doublet_crm/doctype/doublet_deal/doublet_deal.py`: thêm `DEAL_CONTACT_ROLES` và `_validate_deal_contacts()` kiểm tra `DoubleT Contact` tồn tại + quyền `read`, ràng buộc `contact.company == self.company` với Deal `COMPANY`, chặn trùng cặp `(contact, role)`, chặn nhiều hơn 1 `is_primary=1`, và validate `role`.
  - `doublet_crm/api/deal_contacts.py`: `get_deal_contacts` (`GET`/`POST`) và `save_deal_contacts` (`POST`) chặn `Guest` (`403`), kiểm tra `deal.check_permission("read"/"write")` + `permlevel 2` của `deal_contacts`, và kiểm tra quyền `read` trên từng `DoubleT Contact` (không lộ PII nếu restricted).
- **Frontend & i18n:**
  - `frontend/src/utils/dealContacts.js`: pure helpers (`DEAL_CONTACT_ROLES`, `ROLE_BADGE_CLASSES`, `normalizeDealContactRows`, `setSinglePrimary`, `validateDealContactRows`, `formatDealContactPayload`).
  - `frontend/src/components/Deal/DealContactsSection.vue` + `frontend/src/components/Deal/DoubleTDealInfoPanel.vue`: hiển thị tại Right Sidebar (dưới **Related**), lọc `DoubleT Contact` theo `deal.company` khi Deal `COMPANY`, hỗ trợ thêm/sửa/xóa/đánh dấu `Primary`, trạng thái loading/empty/error/403 rõ ràng.
  - `doublet_crm/translations/vi.csv`: bổ sung 25 chuỗi dịch tiếng Việt cho UI, 6 vai trò, empty state và thông báo lỗi validation/quyền.

## 2. Verification Matrix

| Hạng mục | Command / Môi trường | Kết quả |
|---|---|---|
| QA Backup & Migrate | `bench --site baseline-qa-v2.localhost backup && PYTHONPATH=/workspace/worktrees/b07-contact-role bench --site baseline-qa-v2.localhost migrate` | **PASS** (backup `20261215_115437`) |
| Backend Focused (`EXT-02`) | `PYTHONPATH=/workspace/worktrees/b07-contact-role bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal_contacts` | **PASS 4/4** (1.544s) |
| Backend Regression (`DoubleT Deal`) | `PYTHONPATH=/workspace/worktrees/b07-contact-role bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal` | **PASS 29/29** (6.008s) |
| Frontend Focused | `node --test frontend/tests/dealContacts.test.mjs` | **PASS 5/5** |
| Production Build | `npx vite build --base=/assets/doublet_crm/frontend/` | **PASS** (2523 modules, 53.81s) |
| Manual Browser QA (Chrome `100%` & `390px`) | — | **NOT RUN (approved deferral → QA1/QA4 trên `main`)** |
| Scoped Diff Review (`/tmp/b07-contact-role-review.diff`) | Owner Tuyền | **ACCEPTED** (16/12/2026) |

## 3. Hướng dẫn Manual Browser QA (Chrome `100%` & `390×844`)

1. **Happy path (Enterprise Deal):** Mở một `DoubleT Deal` loại `COMPANY` → tại Right Sidebar dưới mục **Related**, mở **Contact Roles** → bấm **Edit** → gắn 3 Contact thuộc cùng Company với các vai trò `Decision Maker` (tích `Primary`), `Operator`, `Quotation Contact` → bấm **Save**. Kiểm tra toast thành công, reload trang vẫn giữ nguyên `DoubleT Deal.contact` chính và đủ 3 vai trò.
2. **Validation & Lookup:** Trong lúc sửa **Contact Roles**, kiểm tra dropdown `Contact` chỉ hiển thị Contact thuộc `Company` của Deal; thử gắn trùng cặp `(Contact, Role)` và xác nhận hiển thị lỗi inline tiếng Việt/Anh rõ ràng.
3. **RBAC:** Đăng nhập `Sales User` không phải owner Deal → xác nhận không xem/sửa được Deal Contacts; đăng nhập `Sales Manager` → xác nhận xem và cập nhật được.
4. **Responsive & i18n:** Kiểm tra ở Chrome zoom `100%` (1440×900) và `390×844`, chuyển ngôn ngữ sang Tiếng Việt để xác nhận 6 vai trò và nhãn hiển thị đầy đủ, không tràn ngang hoặc bị cắt nút.
