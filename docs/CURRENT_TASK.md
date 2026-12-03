# CURRENT TASK — B02 Sales Workflow

## Active checkpoint — 2026-12-03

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
