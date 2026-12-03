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

## B05 · FINALIZED / ACCEPTED

- Review F01–F05 ACCEPTED. Manual preview 8/8 và retest F04 2/2 PASS trên source tree `fb24ec8`. Giữ regression 7/7, Vite build và checksum 112/112. [Evidence B05](reviews/B05_REVIEW.md).
- B05 tích hợp main `dd26cd7` với một PR trên feat/chat-realtime. Merge và QA0 cutover chờ phê duyệt theo revision.

## B05 · F04/F05 FIX / HANDOFF

- F04 giữ trailing refresh theo lượt tải hiện tại, coalesce nhiều invalidation và bỏ hàng đợi khi đổi conversation/context hoặc mất quyền. Focused component regression **PASS 7/7**. Browser retest F04 chờ trên candidate mới.
- F05 sửa mã manual QA 03/12: RT05 Retry khi API lỗi, RT06 Transfer và thu hồi quyền. Manual **PASS 8/8** thuộc preview đã nghiệm thu. Xem [review B05](reviews/B05_REVIEW.md). Chờ review revision mới trước FINALIZE và Draft PR.

## B05 · FIX / HANDOFF · 03/12/2026

- F01–F03 và UI Inbox/record Chat đã cập nhật trong `feat/chat-realtime`. Manual preview ngày 03/12 **PASS 8/8** do Thư xác nhận; review độc lập đang chờ. Xem [review B05](reviews/B05_REVIEW.md).
- Tree đã test `5ba45b8988b45ea5f7fc7a7473450488253d1681`, release QA b05-b04-b02.TJH7UNOW. Xác minh checksum và evidence xem [review B05](reviews/B05_REVIEW.md).
- Branch giữ baseline `7b02203`. Kiểm tương thích riêng trên candidate B04 + B02, lấy từ main `4fd41de`. Không suy ra trạng thái MERGED/FINALIZED từ evidence thử nghiệm.

## B05 · IMPLEMENTED / HANDOFF · 02/12/2026

- Owner Thư, feat/chat-realtime từ main 7b02203. B01 merged, B04 FINALIZED tại fc0714d / Draft PR #43, QA0 đã đạt scope trên candidate main. QA :18085 dùng lại cùng môi trường.
- After-commit Redis/Socket.IO invalidation rỗng theo user room, gửi tới người đọc được hiện tại và người vừa bị thu hồi. Inbox và record chat tải lại qua API permission-scoped, dedupe theo message name. Reconnect, focus, 15 giây fallback khi socket không kết nối.
- Backend **PASS 15/15** gồm event 3/3, Message 7/7, Inbox/record/permissions 5/5. Frontend **PASS 5/5** và Vite build **PASS**. QA :18085 hash HTTP PASS, Socket.IO :19085 handshake transport PASS. Thư xác nhận manual hai phiên **PASS 6/6**. RT-03 component **PASS 2/2**: giữ đủ tin qua load older/realtime và bỏ response cũ khi chuyển A sang B. Manual riêng RT-03 **NOT RUN**.
- Scope giữ MOCK, schema và policy hiện tại. Review scoped diff chờ Thư sau manual. [Review B05](reviews/B05_REVIEW.md). Checkpoint, diff, hướng dẫn và infra delta tại ~/frappe-crm/handoffs/2026-12-02-b05-realtime.

## B04 · Tích hợp với B02 · 03/12/2026

- `fix/call-customer-context` tại `fc0714d` đối chiếu main `4fd41de` (PR #44). B02 giữ nguyên checkpoint và tài liệu. Delta B04 giữ nguyên nhãn Linked record type và hai file test.
- Thư xác nhận manual B04-01–04 **PASS 4/4** trên QA :18085, tree `9bc6cecb204509a3e43c29d225fdf95474b36b2e`. Giữ Calls 7/7, conversion/transfer permission 1/1, frontend 3/3 file, Vite build và HTTP asset 3/3.
- [Bằng chứng review](reviews/B04_REVIEW.md) đã bổ sung kết quả tích hợp. Review scoped diff và phê duyệt cập nhật cùng PR #43 đang chờ.

## B04 · FINALIZE / ACCEPTED · 02/12/2026

- Thư duyệt scoped diff cuối và phê duyệt FINALIZE, commit/push và Draft PR của fix/call-customer-context. Baseline main 7b02203. [Review nghiệm thu](reviews/B04_REVIEW.md).
- QA :18085 bundle B04: nhãn, WAV DEMO, lưu/mở lại Note **PASS 3/3**; Callback Task và bốn role **PASS**. Evidence Calls 7/7, AI Note 4/4, frontend 9/9 và Recovery 4/4 giữ theo revision đã kiểm.
- Cutover :8000 theo phê duyệt riêng. QA0 tiếp tục giữ bản evidence và phương án một lần sau merge.

## B04 · Manual tích hợp đã xác nhận · 02/12/2026

- Thư xác nhận Administrator trên QA :18085, bundle b04-7b02203. **PASS** Linked record type, phát WAV DEMO, lưu và mở lại đúng Note. Kiểm chỉ đọc sau manual xác minh mỗi Call DEMO có một Note gắn với đúng Call nguồn và hồ sơ. Giữ Calls 7/7, AI Note 4/4, frontend 9/9, Recovery 4/4, Callback Task và các role đã xác nhận.
- Implementation diff giữ b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d. Manual gate đạt, review độc lập của diff cuối đang chờ. FINALIZE, commit, push và Draft PR theo phê duyệt.

## B04 · Preview candidate tích hợp · 02/12/2026

- qa-pr42.localhost:18085 đang phục vụ b04-7b02203 từ archive đã kiểm SHA và 63 tệp, gồm entrypoint. HTTP hash của JS/CSS chính và CallLogDetails-Cf3Fl8cc.js **PASS**. Chunk có Linked record type. Fixture đang mở có selector, Administrator có thể cập nhật Note DEMO hiện có qua candidate. Kiểm chuẩn bị là chỉ đọc.
- Giữ Calls 7/7, AI Note 4/4, frontend 9/9, nhãn Recovery 4/4 và manual QA0 theo build đã nghiệm thu. Lượt manual nhãn/WAV/lưu mở lại Note trên bundle tích hợp đang chờ Thư.
- Hướng dẫn và scoped diff review độc lập tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0. Gate còn thiếu là manual tích hợp và review trước FINALIZE, commit/push/Draft PR.

## B04 · Xác nhận manual và review · 02/12/2026

- Branch fix/call-customer-context, baseline 7b02203. Thư xác nhận PASS trên :18085 cho selector Lead/Contact, mở lại đúng Callback Task, thông tin khách hàng/người phụ trách và bốn vai trò. Bundle B04 có manual Recovery PASS 4/4 cho nhãn Linked record type, diff nhãn và checksum bundle khớp. Asset candidate main ở :18085 vẫn mang nhãn Customer type.
- Giữ focused Calls 7/7, AI Note 4/4 và frontend 9/9. Báo cáo mới chưa tách kết quả manual phát WAV hoặc lưu/deny AI Note. [Review B04](reviews/B04_REVIEW.md).
- Scoped diff cuối và xác nhận manual tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0. Sau review mới FINALIZE và chuẩn bị Draft PR. QA0 dùng cùng site, cutover :8000 cần phê duyệt riêng.

## B04 · Handoff runtime QA · 02/12/2026

- Branch fix/call-customer-context, main 7b02203. QA cô lập qa-pr42.localhost:18085, runtime main đã migrate. Scoped test process chạy patch B04 từ release riêng, kiểm đường dẫn import.
- PASS 7/7 Calls và 4/4 AI Note. Sửa fixture test AI dùng tên manifest riêng để tránh ghi đè manifest DEMO đã restore. QA đã phục hồi manifest và hash tệp, DB sau test khớp trước test. Diff nhãn giữ nguyên, dùng lại frontend 9/9 và manual Recovery 4/4.
- Review diff cập nhật và manual role/callback/AI Note trên runtime mới còn chờ. [Review B04](reviews/B04_REVIEW.md). Hướng dẫn chung và evidence tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0.

## B04 · Handoff sau PR #42 · 02/12/2026

- Chủ nhiệm Thư. `fix/call-customer-context` đã fast-forward lên `7b02203c5e5503abf0aaec2b2ac7d6049353d80d`, giữ cả checkpoint Recovery và tài liệu B01.
- Dùng lại Recovery frontend 9/9 và manual 4/4 với diff nhãn đã duyệt. Vite build cô lập trên baseline mới **PASS**. Compile hai file test và `git diff --check` **PASS**. Runtime backend và manual sau tích hợp **NOT RUN**. [Review B04](reviews/B04_REVIEW.md).
- Đã cập nhật test manager link Lead, customer search theo quyền, callback transfer và deny Sales lưu AI Note. Hai Docker QA cũ không còn bench/site config ở bind mount. Backup preflight của `:8000` đã xác minh, runtime chính vẫn ở `fc9c6db`. Chờ phê duyệt môi trường QA cô lập mới để chạy focused và manual.
- Diff, artifact build và kịch bản test tại `~/frappe-crm/handoffs/2026-12-02-b04-qa0`. Chờ review và manual kết quả mới trước FINALIZE, commit và Draft PR.

## B04 T02a Recovery checkpoint — 02/12/2026

- Chủ nhiệm Thư. Branch `fix/call-customer-context`, baseline GitHub main `9efacf4ec4b656d659ec5756b17149807849b92b`, worktree `~/frappe-crm/doublet-t02a-recovery`. Checklist `CALL-01`, `CALL-02`, `CC-10`.
- Tái lập một dòng nhãn `Linked record type` ở `CallLogDetails.vue` cho cả Calls và Call Logs. Source check **PASS**, focused frontend **9/9 PASS**, Vite build **PASS**, preview HTTP **PASS**. Generated assets và dependency ở bản sao QA riêng.
- Browser manual **4/4 PASS** trên preview chỉ đọc `127.0.0.1:18084` với fixture tổng hợp. Thư đã duyệt diff một dòng. Chốt phạm vi Recovery theo [review B04](reviews/B04_REVIEW.md). Frappe runtime mới và LIVE **NOT RUN**.
- [Kết quả B04 và bước kiểm manual](testing/T02A_ACCEPTANCE_EVIDENCE.md#b04-recovery). Hồ sơ [T02a lịch sử](testing/T02A_ACCEPTANCE_EVIDENCE.md) và [QA0](batches/QA0_BASELINE_QA.md) giữ riêng kết quả từng revision. Checkpoint T01 giữ nguyên bên dưới.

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
