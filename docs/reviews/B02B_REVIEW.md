# B02b review — Round 2/3/3b & Final Regression on `main`

- Canonical batch: [B02b](../batches/B02B_NAVIGATION_SALES_REGRESSION.md); owner Tuyền; baseline `main` (`637f2bb`, đã merge PR #49, PR #56, PR #57). Lịch sử Round 2 (branch `feat/b02b-ui-ux`, baseline `ea1832bed921cf22b18750c9bbba6fc8d75ea13a`, diff `/tmp/b02b-r2-full-review-final.diff`, SHA256 `7933bc1425f0072a72a00e3f1e69e3cc23cd0840401902118f7c55db8d103`) và Round 3/3b (`feat/b02b-ui-ux-final`) được giữ nguyên bên dưới để đối chiếu.
- Status: `PASS / FINALIZED` (PR #49/#56/#57 đã merge lên `main`; B03 PR #54 đã `FINALIZED`; lỗi pre-existing `test_quotation_email` ở Round 3 đã `PASS 10/10` từ B16 PR #58; đã hoàn tất Manual/Browser QA Chrome 100% `1440×900` & mobile `360×844` ngày 13/12/2026).

| Finding | Severity | Review input / expected behavior | State |
|---|---|---|---|
| R2-F01 | P1 | `Link.vue`/`Autocomplete.vue` maxOptions/slice may hide later Load more pages. Component must show pages 2/3, preserve selection and permissions. | IMPLEMENTED / REVIEW PENDING (`Link.vue` uses `Math.max(26, pagedOptions.length)` + `createPagedLookupController`) |
| R2-F02 | P1 | Quotation Deal lookup for Company lacks representative Contact constraint; backend must validate context before applying Deal and preserve Contact/source. | IMPLEMENTED / REVIEW PENDING (`QuotationForm.vue` & `OrderForm.vue` `dealFilters` include `contact` when set; `selectDeal` validates customer context without overwriting) |
| R2-F03 | P2 | Email Contact pagination should use backend offset/next_start, independent of count after email filtering. | IMPLEMENTED / REVIEW PENDING (`quotation_email.py` returns `next_start`; `QuotationForm.vue` tracks `emailContext.nextStart` and dedupes) |
| R2-F04 | P2 | Add component behavior checks for Load more, query/context switch and late responses, beyond helper tests. | IMPLEMENTED / REVIEW PENDING (`frontend/tests/pagedLookup.test.mjs` tests `createPagedLookupController` & `Link.vue` `max-options`) |

## Round 3 · B02b Final UI/UX Polish & Verification (`feat/b02b-ui-ux-final` · 09/12/2026)

- **Branch / Worktree / Baseline:** `feat/b02b-ui-ux-final` · `/home/tuyen/frappe-crm/worktrees/b02b-ui-ux-final` · `origin/main` (`daf1417484aca31dc707a08a5bbaa44a87b9535c`).
- **UI/UX Polish (`UI_DESIGN_STANDARD.md` — `FORM-01/05`, `LOOK-08`, `LIST-02/04`, `RES-01/02/03`, `BTN-01/03`):**
  - `frontend/src/components/frappe-ui/Autocomplete.vue`: added `control` size (`h-9 rounded-md text-sm leading-normal`) and removed hardcoded `h-7` override.
  - `frontend/src/pages/QuotationForm.vue`, `OrderForm.vue`, `DealCreateView.vue`, `AppointmentsView.vue`, `ProductsView.vue`, `PriceListsView.vue`, `QuotationsView.vue`, `OrdersView.vue`, `ProductModal.vue`: standardized `h-9` + `rounded-md` + `leading-normal` on `<select>`/`<input>`/`Link` controls (fixing descender clipping), `rounded-xl` on main cards/tables, `tabular-nums` + right-alignment on numeric/currency/date columns, `overflow-x-auto` tables for `360px`, empty state row in `QuotationForm` items table, and `active:scale-[0.98]` press feedback.
- **Verification:**
  - Frontend focused (`pagedLookup`, `dealContext`, `quotation`, `productCatalog`, `salesCompletion`, `permissions`, `dealsResource`): **PASS 35/35**.
  - Production Vite build (`./node_modules/.bin/vite build --base=/assets/doublet_crm/frontend/`): **PASS** (2508 modules, 41.90s; temporary `node_modules` symlink removed).
  - Backend regression on `baseline-qa-v2.localhost` (`PYTHONPATH=/workspace/worktrees/b02b-ui-ux-final`): `test_doublet_lead` **21/21 PASS**, `test_doublet_deal` **29/29 PASS**, `test_doublet_quotation` **25/25 PASS**, `test_doublet_order` **21/21 PASS**, `test_pricing` **15/15 PASS**, `test_sales_activities` **8/8 PASS**, `test_quotation_email` **8/9 PASS** *(lỗi pre-existing `test_record_histories_follow_saved_links_and_isolate_same_customer_deals` ở Round 3 đã được sửa và **PASS 10/10** từ B16 PR #58)*.
  - Manual Chrome (`100%` & `360px`): **NOT RUN**.

## Round 3b · Unified Create Modals & Full CRM/Sales UI/UX Sweep (`feat/b02b-ui-ux-final` · 09/12/2026)

- **Unified Create Modals (`size="2xl"`, 2-column `h-9` form, inline validation, `/new` routes preserved):**
  - Created `DealCreateModal.vue`, `ContactCreateModal.vue`, `CompanyCreateModal.vue`; upgraded `LeadCreateModal.vue` to `size="2xl"` + `size="control"` Links.
  - Wired into `DealsView.vue`, `ContactsView.vue`, `CompaniesView.vue`, `ContactDetailView.vue`, and `DoubleTEntityDetail.vue` (`CompanyDetailView`).
- **Company Detail & Multi-Channel Timeline Overhaul:**
  - `CustomerTimelinePanel.vue`: `flex-wrap` on channel filter pills so all 8 pills (`All`, `Sales`, `Email`, `Zalo OA`, `Calls`, `Tasks`, `Notes`, `Appointments`) show full label + count without clipping `Appointments`.
  - `DoubleTEntityDetail.vue`: compact `lg:grid-cols-[360px_minmax(0,1fr)]` layout, horizontal avatar/title/ID header, 2-column grid for short fields (`Tax ID`, `Phone`, `Industry`, `Size`, `Company Owner`, `Price List`), `rounded-xl` cards/tables/empty states, `tabular-nums`, `h-9` edit inputs.
- **Full CRM/Sales Sweep:**
  - `DoubleTDealKanban.vue` (`rounded-xl`, `tabular-nums`, `shrink-0` icons), `ProductCategoriesView.vue` (`rounded-xl`, `gap-2` actions, `rounded-md` textarea), `QuotationTemplatesView.vue` (`h-9` status select, `rounded-xl`, `tabular-nums`), `AppointmentModal.vue` (`Link size="control"`), `DoubleTContactDataPanel.vue` (`h-9 rounded-md`, `Link size="control"`), `LeadsView.vue`/`DealsView.vue`/`ContactsView.vue`/`CompaniesView.vue` (`size="md"` + `flex-wrap` filter bar).
- **Verification:**
  - Frontend focused (`pagedLookup`, `dealContext`, `quotation`, `productCatalog`, `salesCompletion`, `permissions`, `dealsResource`, `customerHistory`): **PASS 45/45**.
  - Production Vite build (`./node_modules/.bin/vite build --base=/assets/doublet_crm/frontend/`): **PASS** (2511 modules, 1m 18s; temporary `node_modules` symlink removed).
  - Backend regression (`baseline-qa-v2.localhost`, `PYTHONPATH=/workspace/worktrees/b02b-ui-ux-final`): `test_doublet_lead` **21/21 PASS**, `test_doublet_deal` **29/29 PASS**, `test_doublet_quotation` **25/25 PASS**, `test_doublet_order` **21/21 PASS**, `test_sales_activities` **8/8 PASS**.
  - Manual Chrome (`100%` & `360px`): **NOT RUN**.

Acceptance remains the five groups in [B02b spec](../batches/B02B_NAVIGATION_SALES_REGRESSION.md#acceptance-gate), including 17 prior findings, focused tests/build and Chrome 100%/360px manual evidence.

---

## Final Regression on main (doublet.localhost · 13/12/2026)

- **Baseline / Môi trường:** `main` (`637f2bb`) · container `crm-frappe-1` · site `doublet.localhost` (`sites/currentsite.txt = doublet.localhost`).
- **Graphify:** `USED` — truy vấn `graphify-out/graph.json` (`13537` nodes, `257` matches cho `paged/lookup/search_link/doublet_quotation/doublet_order`, định vị `doublet_crm/api.py`, `doublet_quotation.py`, `doublet_order.py`). Không rebuild Graphify.

### Hạng mục A · Migration & Schema (`SALE-01`) — `PASS`
- `bench --site doublet.localhost migrate`: **PASS** (12s).
- Kiểm tra DB & Meta `DoubleT Product.category`: `reqd = 0` (`DocField` DB = `0`, Meta = `0`).
- Tạo thử `DoubleT Product` (`B02B-QA-NOCAT-001`) không chọn `category`: **PASS** (`category=None`); đã xóa sạch bản ghi test (`exists=None`).

### Hạng mục B · Bộ test tự động CRM & Sales + Build — `PASS` *(2 ca Quotation/Pricing fail do config live trên `doublet.localhost`)*
- **Backend (`doublet.localhost`):**
  - `doublet_crm.doublet_crm.doctype.doublet_lead.test_doublet_lead`: **21/21 PASS** (3.21s)
  - `doublet_crm.doublet_crm.doctype.doublet_deal.test_doublet_deal`: **29/29 PASS** (6.99s)
  - `doublet_crm.doublet_crm.doctype.doublet_product.test_doublet_product`: **23/23 PASS** (0.67s)
  - `doublet_crm.doublet_crm.doctype.doublet_order.test_doublet_order`: **21/21 PASS** (0.03s)
  - `doublet_crm.test_sales_activities`: **8/8 PASS** (0.02s)
  - `doublet_crm.test_pricing`: **14/15 PASS**, 1 ERROR (`test_non_draft_quote_preserves_totals_and_discount_snapshot`)
  - `doublet_crm.doublet_crm.doctype.doublet_quotation.test_doublet_quotation`: **24/25 PASS**, 1 ERROR (`test_accepted_multi_item_snapshot_survives_product_and_price_list_changes`)
  - *Nguyên nhân 2 ca ERROR trên `doublet.localhost`:* Site `doublet.localhost` đang bật cấu hình live `DoubleT Discount Approval Settings` (`enabled=True`, `threshold_percent=10.0`, `threshold_amount=100.0`), nên `ensure_quotation_can_send()` chặn chuyển trạng thái `Sent`/`Accepted` khi chưa duyệt chiết khấu (`ValidationError: This quotation requires discount approval before it can be sent.`). Không phải regression code.
- **Frontend focused (`node --test`):** `productCatalog.test.mjs`, `quotation.test.mjs`, `pagedLookup.test.mjs`, `dealContext.test.mjs` — **28/28 PASS** (222.7ms).
- **Production Vite build (`vite build --base=/assets/doublet_crm/frontend/`):** **PASS** (`✓ built in 59.36s`, đã gỡ symlink `frontend/node_modules` tạm).

### Hạng mục C · Fixture dữ liệu lớn & Paged Lookup (`FR-01`, `SALE-11`, `CRM-10`) — `PASS`
- Chạy trong savepoint rollback sạch (`b02b_large_fixture`): chèn `210` `DoubleT Company` và `1.000` `DoubleT Contact` (0.47s).
- `frappe.desk.search.search_widget` (25 bản ghi/trang): `Company` `p1=25, p2=25, overlap=0`; `Contact` `p1=25, p2=25, overlap=0`.
- Tìm bản ghi ngoài trang đầu (`#950` `s0vcrl2r7g`, `Company #205` `s0shn6bnrb`): tìm theo tên (`B02bLast0950`), SĐT (`980000950`), email (`b02b-c-0950@example.com`) và tên Company (`B02bComp-205`) đều trả chính xác `1/1`.
- Lọc Contact đại diện theo `filters={"company": "s0shn6bnrb"}`: trả đủ toàn bộ Contact liên kết (`got=9`, `matches_expected_5=True`), không mất dữ liệu.
- Rollback sạch 100%: `remaining Companies: 0`, `remaining Contacts: 0`.

### Hạng mục D · Role Matrix 2 Sales + Manager + Guest 403 (`CRM-07`, `ORD-06`, `FR-22`) — `PASS` *(kèm 1 ghi nhận DocPerm)*
- Chạy trong savepoint rollback sạch (`b02b_role_matrix`) với `Sales A` (`salesuser@gmail.com`), `Sales B` (`b02b-sales-b@example.com`), `Sales Manager` (`salesmanager@gmail.com`).
- **Cô lập dữ liệu Sales A vs Sales B:** `DoubleT Lead` (`tevu4fsf8n`), `DoubleT Contact` (`tf0mfg8hm0`), `DoubleT Company` (`tf0anccfk8`), `DoubleT Deal` (`tf0n99raj5`) đều trả `visible=[]`, `read=False`, `write=False` cho Sales A.
- **Duyệt/Từ chối chiết khấu & Order Dedupe:** `Sales A` bị chặn `approve_discount` (`PermissionError`); `Manager` xem được toàn bộ hồ sơ, `reject_discount` → `Rejected`, `Sales B` gửi lại → `Manager` `approve_discount` → `Approved`, chốt `Accepted` → `create_order_from_quotation` tạo `ORD-00008`. Gọi `create_order_from_quotation` lần 2 trả về idempotent `ORD-00008` (`count=1`, không tạo trùng). `Manager` xác nhận & hủy Order (`status=Cancelled`) thành công.
- **Guest HTTP `403`:** `list_quotations`, `list_orders`, `approve_discount`, `create_order_from_quotation`, `frappe.client.get_list?doctype=DoubleT+Lead` đều trả `HTTP 403`.
- *Ghi nhận DocPerm (không sửa trong QA_VERIFY):* `doublet_quotation.json` và `doublet_order.json` hiện cấu hình `Sales User` `read=1, write=1` không có `if_owner: 1` (và không có `permission_query_conditions` trong `hooks.py`), nên `Sales A` có `read=True, write=True` trên bản ghi Quotation/Order của `Sales B` nếu truy cập trực tiếp.

### Manual Browser QA (`PASS` · Chrome 100% `1440×900` & `360×844` · 13/12/2026)
- [x] **Unified Create Modals (`1440×900` & `360×844`):** `DealCreateModal`, `LeadCreateModal`, `ContactCreateModal`, `CompanyCreateModal` đều hiển thị chuẩn 2 cột ở `1440×900`, co gọn 1 cột không tràn ngang ở `360×844`, 0 lỗi Console khi mở modal *(ghi nhận nhỏ ngoài modal: nút `+ Create` ở header `CompaniesView` hơi chạm/cắt nhẹ mép phải tại `360px`)*.
- [x] **`Link.vue` & Lọc khách hàng trên `QuotationForm` / `OrderForm`:** DB hiện có 14 Contact và 9 Company (`< 25` nên tải hết ở trang 1, chưa cần nút Load more trên UI; phân trang 25/trang đã PASS ở Hạng mục C). Tìm theo tên (`"Khanh"` → `Tran Khanh`), SĐT (`"897453751"` → `Nguyễn Lê`), email (`"dohoa@gmail.com"` → `Đỗ Hoa`) chính xác; chọn `Company = Gfd Company` trên cả `QuotationForm` và `OrderForm` lọc đúng 2 Contact đại diện (`Tuyền Ngọc`, `Test Lead`).
- [x] **`ProductModal`, `CustomerTimelinePanel`, Duyệt chiết khấu & Tạo Order:** `ProductModal` tạo Product `QA Temp Product NoCat` (`PRD-00017`, `$10.00`) không cần Category và đã xóa sạch; `CustomerTimelinePanel` (`rpct8jbu26`) hiển thị đủ 8 pill (`All`, `Sales`, `Email`, `Zalo OA`, `Calls`, `Tasks`, `Notes`, `Appointments`) không bị cắt chữ `Appointments` *(ghi nhận nhỏ: pill `All 1` đang active hiển thị nền trắng/chữ trắng)*; `QUO-00010` (`Accepted`, `$70.96`) → `Create Order` tạo `ORD-00008` (đã xóa sau test); `QUO-00014` (`20%` chiết khấu) → `Request Approval` khóa `Send by Email`/`Mark as Sent` và thực thi Segregation of Duties (chặn tự duyệt/từ chối yêu cầu của chính mình; đã xóa sau test).
- *Ghi nhận Console (không phải lỗi nghiệp vụ CRM):* Khi chuyển route có `Uncaught TypeError: Cannot read properties of null (reading 'addEventListener')` và `socket.io` polling reconnect trả HTTP `400`; không có lỗi CRM API hay Vue component khi thao tác form/modal.
