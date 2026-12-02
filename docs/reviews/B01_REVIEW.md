# B01 — Review findings (round 1, 01/12/2026)

- Batch: [B01 Customer Lifecycle](../batches/B01_CUSTOMER_LIFECYCLE.md); owner Tuyền.
- Reviewed baseline: `fc9c6db5c0c085751670df24de3e1200fe7ae215`; branch `feat/customer-identity-lifecycle`.
- Reviewed artifact: `b01-customer-lifecycle-review.diff` SHA-256 `c69c646ef7b086158a88d0f4720b33d33045037cc5ac32e47ad3d17c19ea8093`. This is the historical first-round diff, not proof of the current working state.
- Review: static source/diff review; no independent runtime test. Codex reported automated PASS; full manual browser acceptance NOT RUN. Later local fixes/checkpoint must be verified before reusing findings or evidence.

| ID | Severity | Status | Source / concern | Expected correction / verification |
| --- | --- | --- | --- | --- |
| F01 | P0 | IMPLEMENTED — REVIEW PENDING | `zalo_workflow.py::ensure_customer_identity`, assignment action, `permissions.py` CRM owner/business-owner/share scope, `zalo_inbox.py` links. Inbound-created Lead may be owned by Administrator/System Manager and unreadable to the assigned Sales User. | Verify assigned conversation → correct customer access and transfer/revoke policy; authorized user can continue lifecycle, unrelated user denied. Do not grant blanket CRM access or assume assignment equals ownership. Escalate unresolved policy. |
| F02 | P0 | IMPLEMENTED — REVIEW PENDING | `permissions.py::has_crm_permission`, CRM DocPerm and Lead controller. New create/write/report/export/email permissions and owner/share checks may leave protected owner/converted links or alternate read/write paths insufficiently guarded. | Check actual effective DocPerm/field/record/API authorization and negative tests for unauthorized owner/converted link changes and restricted data; fix verified bypass only in scope, no arbitrary role expansion. |
| F03 | P1 | IMPLEMENTED — REVIEW PENDING | `doublet_lead.py::_matching_names`, `_validate_new_contact_identity`, `_validate_new_company_identity`, row lock on Lead. Separate Leads may race on duplicate master creation. | Verify concurrent different-Lead conversions under the approved identity policy, preserve atomic rollback, report unsupported concurrency as pending; no implicit merge or uniqueness policy expansion. |
| F04 | P1 | IMPLEMENTED — REVIEW PENDING | `DoubleTConvertToDealModal.vue::applyLeadCompanyDefault` baseline uses `.find()`; first match may be selected when multiple Company names match. | Verify current source; require explicit selection on ambiguity, no silent first-match choice; scoped frontend regression. |
| F05 | P1 | IMPLEMENTED — REVIEW PENDING | `zalo_inbox.py::_reference_leads` uses permission-scoped Lead lookup for Contact/Company history. Owner scope can alter visibility of converted history. | Check approved history permission contract and exact source/reference links; no loss of authorized history and no leakage from restricted Lead/Conversation. If policy is unclear, record blocker rather than bypass permission. |

## Fix handoff — 02/12/2026

| Finding | Resolution and focused evidence |
| --- | --- |
| F01 | CRM record access now includes a permission-scoped Conversation assignment path; transfer changes the assignee source of truth, so the old Sales User loses customer access and the new assignee gains it. Inbox module PASS 14/14 on `baseline-qa-v2.localhost`. |
| F02 | Sales User record checks now cover read/select/write/print/email/report/export; owner takeover through write-share is rejected, and Lead converted fields require the conversion controller flag. Lead module PASS 17/17; Quotation permission regression PASS 24/24. |
| F03 | Different-Lead conversions serialize on a stable DB row until commit; exact Contact/Company checks use locking current reads. Two independent `bench execute` processes with the same email/phone produced one Contact, one converted Lead and one unchanged Lead rejected with explicit-selection validation. Fixture records were deleted afterward. |
| F04 | Company defaults use all exact label matches: exactly one may auto-select; multiple matches leave the existing-Company selection empty. Frontend focused test and production build PASS. |
| F05 | Converted-chain lookup is internal/non-permission-filtered, but every entry point still requires the destination record and Conversation to be readable; returned links remain individually permission-filtered. Inbox module PASS 14/14. |

Reviewer acceptance and manual browser acceptance remain pending; no finding is marked closed by this implementation handoff.

## Review findings — round 2, 02/12/2026

| ID | Severity | Status | Source / concern | Expected correction / verification |
| --- | --- | --- | --- | --- |
| R02-01 | P0 | IMPLEMENTED — REVIEW PENDING | An assigned Sales User can convert a Lead whose business owner is different. Destination owner propagation can conflict with `validate_crm_protected_fields`, while the technical creator may retain access after Conversation transfer. | Preserve the authoritative Lead owner through the conversion workflow without granting arbitrary owner mutation. Verify Contact/Company/Deal access before and after transfer. |
| R02-02 | P0 | IMPLEMENTED — REVIEW PENDING | The converted-link guard only compares an existing Lead with `get_doc_before_save()`. A new Lead may be inserted with system-managed converted fields populated. | Reject direct converted fields on both insert and update; only `convert_lead` may set them. Add backend negative tests. |
| R02-03 | P1 | IMPLEMENTED — REVIEW PENDING | `loadCompanies` fetches at most 200 rows, so the modal cannot infer global uniqueness from the loaded options. | Resolve the Lead Company default against an authoritative exact-match backend result. Never auto-select when missing permission, unresolved, or ambiguous; do not expose restricted matches. |
| R02-04 | P1 | IMPLEMENTED — REVIEW PENDING | Existing history coverage does not separate Lead owner, destination owner, Conversation assignee and unrelated users after conversion/transfer. | Add a focused permission matrix for converted history, transfer revocation and non-leakage across list/detail/message endpoints. |

F03 evidence remains applicable unless the identity locking source changes during this round.

### Round 2 fix handoff

| Finding | Resolution and focused evidence |
| --- | --- |
| R02-01 | `convert_lead` uses an internal-only owner-assignment flag and normalizes both technical `owner` and business owner on new Contact/Company/Deal to the authoritative Lead owner. The executing assignee receives access only through the assigned Conversation. Focused matrix verifies old-assignee revocation and new-assignee access after transfer. Inbox PASS 15/15. |
| R02-02 | Lead validation rejects non-empty converted fields on insert and any direct change on update unless the conversion controller flag is present. Negative coverage includes `converted_on`, Contact, Company and Deal links. Lead PASS 19/19. |
| R02-03 | The 200-row list remains display-only. Default selection now calls `resolve_company_default`, which uses a bounded global exact-match check and returns an ID only for one readable match; duplicate or restricted matches share the non-leaking `unresolved` result. Backend resolver cases, frontend focused test and production build PASS. |
| R02-04 | Focused history matrix separates business owner, first/second assignee and Conversation access across Lead/Contact/Company/Deal. Business owner can read owned records but not the unassigned Conversation; transfer revokes the former assignee and grants the new assignee without exposing restricted history. Inbox PASS 15/15. |

F03 was reused without rerun: the commit-scoped identity lock, locking reads and their dependencies were unchanged in round 2. Reviewer/manual acceptance remain pending; R02 findings are not independently closed.

## Manual review findings — 02/12/2026

The following failures were observed manually by Tuyền/Thư on 02/12/2026. The fixes below are implemented and covered by focused automated evidence, but manual retest is still pending; none is marked PASS or closed here.

| ID | Severity | Status | Resolution / verification |
| --- | --- | --- | --- |
| UI-01 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | Lead Data includes `CONVERTED` as a visible disabled status. Existing backend guards still reject changing the system-managed converted state outside `convert_lead`. |
| UI-02 | P1 | IMPLEMENTED — MANUAL RETEST PENDING | Contact Related renders every readable Lead whose actual `converted_contact` points to that Contact. The backend requires Contact read permission and permission-filters each returned Lead; focused two-Lead/non-leakage regression is included. |
| UI-03 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | The editable Deal suggestion uses Company plus Contact/Lead display name. No uniqueness constraint was added. |
| UI-04 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | Lead, Contact, Company and Deal use one record-load error component. Permission errors show `Access denied` and Back to list without Retry; transient/load errors show plain text, Back to list and Retry. Server HTML is stripped before display. |
| UI-05 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | Contact entry resets to Activity unless an explicit Zalo hash/query/context is present. Inbox customer links carry that Zalo context and conversation ID. |
| UI-06 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | Accept submits immediately without a Reason dialog. The unchanged workflow API still records actor and occurrence time in handling history; Inbox focused history regression remains green. |
| UI-07 | P2 | IMPLEMENTED — MANUAL RETEST PENDING | Lead, Contact, Company and Deal Zalo OA tabs render the shared `ZaloConversationActions` component and its backend-provided actions/history. Transfer, Resolve and history remain governed by existing Conversation/Message and record permissions. |

### Manual-review fix evidence and ownership

- B04 ownership explicitly excludes shared Inbox work; B05 owns Inbox/realtime. This fix does not modify `ZaloInbox.vue`, sockets or realtime code. Shared record actions are limited to the UI-06/UI-07 behavior approved by Tuyền and Thư.
- Focused backend on `baseline-qa-v2.localhost`: Lead conversion PASS 21/21; Inbox/conversation PASS 15/15. The record test covers actions/history for Lead, Contact, Company and Deal.
- Frontend source checks and production build PASS. Browser/manual retest was not run by Codex.
- F03 evidence remains valid: identity locking source and dependencies were not changed by UI-01–UI-07.

## Review findings — round 4, 02/12/2026

| ID | Severity | Status | Resolution / focused evidence |
| --- | --- | --- | --- |
| R04-01 | P2 | IMPLEMENTED — REVIEW PENDING | `DoubleTLeadDataPanel` now builds editable statuses without `CONVERTED`; only an already-converted Lead receives the extra visible option, and the control remains disabled. The existing backend conversion-state guard is unchanged. |
| R04-02 | P1 | IMPLEMENTED — REVIEW PENDING | `recordErrors` recursively normalizes arrays, JSON strings, objects and missing values before sanitizing/classifying them. Focused cases cover JSON/object PermissionError and ordinary load failures without throwing. |
| R04-03 | P1 | IMPLEMENTED — REVIEW PENDING | Contact passes the Inbox/deep-link Conversation ID into `ZaloRecordChat`. Selection uses only the permission-scoped backend list; an allowed requested ID is selected, while a missing/denied ID clears conversation data and never falls back to another row. Backend permission source is unchanged. |

Round 4 focused frontend regression PASS 14/14 and production build PASS. Lead backend 21/21 and Inbox permission/history 15/15 are reused because Round 4 changes no backend source or permission contract. Browser NOT RUN; none of R04-01–03 is independently closed by this handoff.

## Review findings — round 5, 02/12/2026

| ID | Severity | Status | Resolution / focused evidence |
| --- | --- | --- | --- |
| R05-01 | P1 | IMPLEMENTED — REVIEW PENDING | Contact Source Leads now calls the GET-only endpoint through `frappeRequest` with `method: 'GET'`; the backend permission-filtered function is unchanged. A failed request displays an explicit load error/Retry and hides both the count badge and empty placeholder instead of showing `Source Leads (0)`. Read-only QA evidence for Contact `r54k8bmvro` returned both `QA Duplicate` and `QA Personal`, each `CONVERTED`. |
| R05-02 | P2 | IMPLEMENTED — REVIEW PENDING | `useDocument` accepts a narrow `suppressPermissionErrorToast` override. Lead detail enables it so the full-page Access denied state is the single permission message; DoesNotExist, save/update and all other error toasts remain unchanged. |

Round 5 focused frontend regression PASS 15/15 and production build PASS. Lead backend 21/21 and other prior evidence remain reusable because Round 5 changes no backend source, schema or permission contract. Browser NOT RUN. UI-08 and UI-09 were not implemented.

## Follow-up

- Recheck the actual B01 checkpoint and working diff; do not repeat already verified fixes. These are prior review risks/open findings, not five runtime-proven defects.
- Focused tests only for affected behavior. No browser automation. User performs remaining manual checks, including two roles and converted history.
- Reviewer acceptance: pending. Manual retest for UI-01–UI-07: NOT RUN. Merge: not verified. Do not mark B01 accepted or unblock dependent batches from this historical record alone.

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
