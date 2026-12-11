# B03 Chat/Calls · FINALIZED · 04/12/2026

Phạm vi này thuộc Thư. Activity/API dùng chung và Sales thuộc Tuyền, vẫn có gate riêng.

| Gate | Evidence |
| --- | --- |
| Base và candidate đã kiểm | GitHub main 4c9dd2303a617610f2e4b057b6210c7949d2bd7a, QA candidate tree 4fda721cbab9fe534c1c8cae8a6b35119c2850a3, release b03-fix-4c9dd23.RmKMfzn2. |
| Review bản FIX | **REVIEW WAIVED BY OWNER** theo xác nhận của Thư. |
| Manual QA F01/F02 | **H01–H06 PASS 6/6**, Thư xác nhận trên :18085; không ghi nhận lỗi. |
| Focused và build | Backend 4/4 PASS, Vite build PASS, checksum bundle 112/112, HTTP asset 7/7, Socket.IO polling 200/upgrade 101 và Guest 403 ở 6 API. |

F01 giữ association Deal nhất quán giữa Inbox, list/thread và reply. F02 phân trang SQL permission-scoped và giữ provenance của Call Log. Schema, DocPerm, shared Activity/API và source records giữ scope cũ. So byte 6 file với QA và checksum lại bundle; giữ nguyên regression đã đạt.

Scoped diff code đã kiểm SHA-256 e89feae76efaea8c85c0e3b3101c6b41b2d46e24ab76c11899b53b64c590b53e. Commit FINALIZE chỉ thêm evidence so với candidate. Không kết luận toàn bộ B03 hoàn thành khi Activity/Sales chưa nghiệm thu.

---

## B03 Sales/Activity & Customer History (Phần Tuyền) · FINALIZED / ACCEPTED · 09/12/2026

- **Branch / Baseline:** `feat/b03-sales-activity` từ `main` (`6707e360de4fdf27da782c8c069eeda610c885d8`).
- **Phạm vi triển khai:**
  - Backend: `doublet_crm/api/history.py` (`get_customer_history`, `get_customer_timeline`) ghép read-only Sales (`DoubleT Lead`, `DoubleT Deal`, `DoubleT Quotation`, `DoubleT Order`), Activity (`DoubleT Task`, `DoubleT Note`, `DoubleT Appointment`), Calls (`DoubleT Call Log`), Zalo OA (`doublet_crm.zalo_inbox.list_record_conversations`), và Email Inbox (`doublet_crm.email_inbox.list_threads` theo `EMAIL_INBOX_CONTRACT.md`). Không copy bản ghi sang bảng trung gian; Deal A cô lập tuyệt đối khỏi Deal B; missing/restricted trả `None`/`{"restricted": True}` và `complete: False`, không ép `0`; Guest/non-CRM/ngoài quyền trả `403 PermissionError`.
  - Frontend: `frontend/src/utils/history.js`, `frontend/src/components/History/{CustomerHistoryOverview,CustomerTimelinePanel,RecordEmailInbox}.vue` tích hợp vào `ContactDetailView.vue`, `CompanyDetailView.vue` (`DoubleTEntityDetail.vue`), `DealDetailView.vue` (giữ tab mặc định theo `UI_DESIGN_STANDARD.md` NAV-03, responsive `360px`–`1440px`, zero layout shift).
  - Ranh giới Contact Center: Chỉ dùng read-only API của Thư (`email_inbox.py`, `zalo_inbox.py`, `DoubleT Call Log`). Không phát hiện thiếu trường contract ở `email_inbox.list_threads` / `get_thread` / `reply` cho phạm vi B03.
- **Kiểm thử tự động:**
  - Backend: `bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module doublet_crm.test_history` — **PASS 7/7** (`0.026s`).
  - Frontend: `node --test frontend/tests/customerHistory.test.mjs frontend/tests/permissions.test.mjs` — **PASS 8/8**.
  - Production build: `yarn build` (`vite build --base=/assets/doublet_crm/frontend/`) — **PASS** (`2508` modules, `126.08s`).
- **Browser Manual QA (`http://baseline-qa-v2.localhost:8000`, worktree `b03-sales-activity` mount vào `crm-frappe-1`):** **PASS** (Tuyền xác nhận 09/12/2026):
  - API Guest `403` & tải trang không lỗi Console: **PASS**
  - Contact 360° (`Activity` mặc định, `Overview`, `Timeline` lọc kênh + mở nguồn, `Emails`): **PASS**
  - Company 360° (`Deals` mặc định, `Overview`, `Timeline`, `Emails` gom Contact, `Calls`): **PASS**
  - Deal Isolation & Deal Quotation Emails (Deal A không lẫn Deal B): **PASS**
  - Responsive desktop & mobile `360×844` (không tràn ngang): **PASS**
- **Review diff Round 1 (`B03-F01` → `B03-F06`):** **PASS / ACCEPTED** (scoped diff SHA-256 `f0d41eb09399df0af7a4072547d426e1019823a5a3e4d7ba37885b6e5d4c72ec`).

### FIX Round 1 (`B03-F01` → `B03-F06`) · ACCEPTED · 09/12/2026

| Finding | File xử lý | Cách khắc phục & Bằng chứng | Trạng thái |
| --- | --- | --- | --- |
| `B03-F01` | `frontend/src/utils/history.js`, `frontend/src/components/History/RecordEmailInbox.vue` | Với `DoubleT Deal`, gọi `get_customer_history` để nạp email trên cả `DoubleT Deal` lẫn `summary.quotations` của đúng Deal đó; cô lập tuyệt đối khỏi `source_leads`, `contacts`, `company` và Deal B. Test: `customerHistory.test.mjs` (`buildEmailScopesFromHistory` cho Deal). | `ACCEPTED` |
| `B03-F02` | `frontend/src/utils/history.js`, `frontend/src/components/History/RecordEmailInbox.vue` | Với `DoubleT Company`, nạp `summary.contacts` vào `scopes` và lọc chỉ 4 DocType hỗ trợ của `email_inbox.list_threads` (`DoubleT Lead`, `DoubleT Contact`, `DoubleT Deal`, `DoubleT Quotation`). Dùng `Promise.allSettled` + `isRecordPermissionError`: không nuốt `PermissionError` hay lỗi nguồn thành danh sách rỗng; hiển thị banner `hasRestrictedScopes` / `hasPartialError` rõ ràng. | `ACCEPTED` |
| `B03-F03` | `doublet_crm/api/history.py` | Chuyển `try...except` vào bên trong vòng lặp `for ref_dt, ref_dn, ref_lbl in scopes:` của Email để 1 scope lỗi/thiếu quyền không bỏ sót các scope sau; tách `frappe.PermissionError` (`restricted_channels.add("email")`) khỏi `Exception` khác (`frappe.log_error` + `complete = False`), đồng thời chuẩn hóa unwrap dict `{"can_read", "conversations"}` của `zalo_inbox.list_record_conversations`. | `ACCEPTED` |
| `B03-F04` | `doublet_crm/test_history.py` | Giữ nguyên 7 unit test gốc, thêm 1 unit test per-scope Email (`PermissionError` vs `RuntimeError`) và bổ sung 3 integration test `FrappeTestCase` chạy thật trên MariaDB (`baseline-qa-v2.localhost`, rollback sạch): kiểm chứng SQL/cột thật, cô lập Deal A vs Deal B, tổng hợp Contact/Company, và `permissions.py` thật theo role (`Administrator`, `Sales Manager`, 2 `Sales User`, `Guest` 403). Kết quả: **PASS 11/11** (`4.973s`). | `ACCEPTED` |
| `B03-F05` | `DealDetailView.vue`, `CustomerTimelinePanel.vue`, `DoubleTEntityDetail.vue`, `history.js` | Dùng `getCreatePermission(call, 'DoubleT Quotation')` trong `DealDetailView.vue`; hiển thị `'—'` trên filter pill của `CustomerTimelinePanel.vue` khi kênh thuộc `restricted_channels` (`formatChannelPillCount`); giới hạn tab `Overview`/`Timeline`/`Emails` trong `DoubleTEntityDetail.vue` cho đúng 3 DocType được hỗ trợ (`SUPPORTED_HISTORY_DOCTYPES`). | `ACCEPTED` |
| `B03-F06` | `frontend/src/utils/history.js`, `frontend/tests/customerHistory.test.mjs`, `docs/CURRENT_TASK.md` | Đối chiếu tự động toàn bộ route trong `history.js` với `frontend/src/router.js`; bổ sung fallback mở `scope_doctype`/`scope_name` kèm `?tab=Tasks` / `?tab=Notes` cho Task/Note khi xem từ Contact/Company; bổ sung heading phân tách rõ lịch sử B21 trong `docs/CURRENT_TASK.md`. Frontend tests: **PASS 13/13**; `yarn build`: **PASS** (`2508` modules, `123.68s`). | `ACCEPTED` |
