# CURRENT TASK — B05 Chat realtime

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

## Checkpoint kế thừa — B01 đã merge

## Active checkpoint — 2026-12-02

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
