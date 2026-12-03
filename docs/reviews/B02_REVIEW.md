# B02 — Review findings (round 1, 02/12/2026)

- Batch: [B02 Sales Workflow](../batches/B02_SALES_WORKFLOW.md); owner Tuyền.
- Baseline: `7b02203`; branch/worktree: `feat/b02-sales-workflow` at `/tmp/doublet-crm-b02`.
- Review state: FIX implemented; reviewer acceptance and manual browser evidence pending.

| ID | Priority | Status | Finding | Resolution / evidence |
| --- | --- | --- | --- | --- |
| B02-R01-01 | P1 | IMPLEMENTED — REVIEW PENDING | Deal customer-read validation blocked B01 conversion for a Sales User assigned through Zalo before the Lead persisted conversion links. | Reproduced with `test_converted_history_permission_matrix_survives_transfer_without_leakage`. Conversion now sets a non-persistent internal flag only after source/destination permission checks; Deal still validates Contact–Company consistency and normal create/update still require readable customers. Focused conversion test PASS 1/1; Deal suite PASS 29/29, including unreadable customer denial and owned existing Deal/Stage update. |
| B02-R01-02 | P2 | IMPLEMENTED — REVIEW PENDING | Company Contact loading accepted stale responses and had no error/Retry state. | Added latest-request gating, stale-result rejection, explicit error/Retry, and save blocking while loading or failed. Frontend focused PASS; production build PASS. |
| B02-R01-03 | P2 | IMPLEMENTED — REVIEW PENDING | Route query changes could retain source Contact/Company and form context. | Each context load now invalidates Contact requests and clears source records, contacts, errors and the complete Deal form before loading the new route. Frontend focused PASS; production build PASS. |

## Verification matrix

| Acceptance | Command / environment | Result |
| --- | --- | --- |
| Assigned Lead conversion preserves owner/history/transfer scope | `baseline-qa-v2.localhost`, exact Zalo conversion permission test with B02 worktree on `PYTHONPATH` | PASS 1/1 |
| Customer permission, mismatch, existing Deal and Stage | `test_doublet_deal` on `baseline-qa-v2.localhost` | PASS 29/29 |
| Stale Company response, Retry state and route reset | Node focused: `dealContext`, `customerLifecycle`, `salesCompletion` | PASS 3/3 test files |
| Frontend compilation | Vite production build, 2,493 modules | PASS |
| Browser Personal/Company role E2E | Not requested in FIX | NOT RUN |

One discarded parallel run deadlocked while two tests updated the shared Kanban Board during setup; the affected conversion test was rerun alone and passed.

## Baseline deferral

The email-history assertion `test_record_histories_follow_saved_links_and_isolate_same_customer_deals` also FAILS on exact baseline `7b02203` (read-only shared-user projection omits an expected Communication). It is not introduced by B02 and is deferred to B03; no email/history source was changed in this FIX.

No schema, DocType, patch or migration change. No browser, commit, push, merge, FINALIZE or B02b work was performed.

## Round 2 — Manual QA Findings

- Evidence date: 2026-12-02.
- Baseline: 7b02203.
- Branch: feat/b02-sales-workflow.
- Restored worktree: ~/frappe-crm/worktrees/b02-sales-workflow.
- QA site: baseline-qa-v2.localhost:8000.
- Source: manual QA evidence and master CHECKLIST.
- Status: OPEN — FIX / REVIEW PENDING.

### Manual verification

- M01 Personal sales workflow: PASS.
- M02 Single Company representative: PASS.
- M03 Multiple Company contacts: core PASS.
- M04 Pricing and snapshot: PASS.
- M05 PDF: FAIL; live Email: BLOCKED_ENV.
- M06 Order lifecycle: PASS in tested cases.
- M07 Sales User/Manager: PASS in tested cases.

### Round 2 — Active findings

#### B02-R02-01 — Missing quotation terms

Priority: P1.
Status: IMPLEMENTED — REVIEW PENDING.

Terms & Conditions are saved but missing from exported
Quotation PDF. Observed on QUO-00001/02/03.

Acceptance:
- PDF displays saved Terms & Conditions.
- Vietnamese and multiline content render correctly.
- Export and email attachment use consistent PDF data.
- Preserve pricing, discount, notes and snapshot.
- Empty terms do not create a broken layout.

Resolution / evidence (2026-12-03): `quotation_pdf.html` now renders the saved
`terms` snapshot in a dedicated escaped, multiline section before Notes. Both
download and email attachment continue to use `_render_quotation`, so they use
the same source data. Focused tests PASS 3/3 on `baseline-qa-v2.localhost`,
including Vietnamese/multiline content, HTML escaping, empty terms, real PDF
generation and the email attachment render path. Visual browser/PDF inspection
remains NOT RUN pending reviewer/manual evidence.

#### B02-UI-13 — Responsive action bar

Status: OPEN — REPRODUCTION REQUIRED.

Some action buttons appear hidden at Chrome zoom 100%.

Verify the same role, record status and viewport.
Distinguish responsive overflow from permission gating.

Fix in B02 only if authorized actions are inaccessible.
Otherwise defer to B02b with evidence.

Use UI_DESIGN_STANDARD.md.

2026-12-03 FIX evidence: source inspection confirms `QuotationForm.vue` places
record actions in `LayoutHeader.vue`; no frontend change was made because the
required same-role/status/viewport reproduction is still missing and browser
automation was not requested. Status remains OPEN — REPRODUCTION REQUIRED.

### Round 2 — Focused verification (2026-12-03)

| Acceptance | Command / environment | Result |
| --- | --- | --- |
| Saved Terms render with Vietnamese, multiline text and HTML escaping; generated output is a PDF | `baseline-qa-v2.localhost`; `test_pdf_html_uses_usd_cents_and_sent_totals_remain_historical` using the B02 round-2 overlay | PASS 1/1 |
| Empty Terms omit the section without breaking the layout | Same site/overlay; `test_pdf_html_omits_empty_terms_section` | PASS 1/1 |
| Email attachment renders the same saved Terms data | Same site/overlay; `test_send_creates_one_linked_communication_with_pdf` | PASS 1/1 |
| Chrome 100% PDF visual and UI-13 action accessibility | Manual browser evidence not supplied | NOT RUN |

Graphify: USED. Root snapshot `graphify-out/graph.json`; query
`graphify query "Quotation PDF terms and conditions export email attachment" --seed quotation_pdf.py --depth 3 --budget 1800 --graph graphify-out/graph.json`
located `quotation_pdf.py`, `_render_quotation`, `quotation_email.py` and the
quotation tests. Frontend snapshot `frontend/graphify-out/graph.json`; query
`graphify query "Quotation action bar responsive buttons PDF email order" --seed QuotationForm.vue --depth 3 --budget 1800 --graph frontend/graphify-out/graph.json`
located `QuotationForm.vue` and `LayoutHeader.vue`. Current source verified those
paths. Snapshot revision is unknown; scoped source and diff were authoritative.

UI standard evidence: DATA-03 PASS by source and focused backend tests for the
shared PDF/email data path; BTN-03 and RES-01/02/03 remain NOT RUN for B02-UI-13
until the required manual reproduction. No schema, DocType, patch, migration,
frontend build, browser automation, commit, push, merge or FINALIZE was run.

### B02b — Proposed deferred findings

All items below remain OPEN and unimplemented.
Do not silently expand Round 2 into these items.

- B02-UI-01: Reuse one Create Deal form/dialog across
  Deals, Contacts and Companies; preserve prefill.
- B02-UI-02: Default new Deal to Activity; preserve
  explicit tab context and deep links.
- B02-UI-03: Standardize default Primary Owner;
  confirm business policy before implementation.
- B02-UI-04: Replace Browse Catalog with a clearer
  Add Products action.
- B02-UI-05: Allow inline Category creation from
  Product form, preserving draft and permissions.
- B02-UI-06: Optional Product Category.
  Requires business/spec approval.
- B02-UI-07: Replace native Mark as Sent confirmation
  with shared CRM Dialog. Delivery metadata requires
  separate contract approval.
- B02-UI-08: Improve Source Quotation link contrast.
- B02-UI-09: Display Deal title/link instead of
  internal technical ID on Order.
- B02-UI-10: Add Back to Quotation navigation.
- B02-UI-11: Prefer Company context when creating
  Deal from a Company-linked Contact; allow Personal
  when approved by the business contract.
- B02-UI-12: Make Contact list rows clickable while
  preserving checkbox and action independence.
- B02-UI-14: One search field in product lookup;
  product name primary, SKU secondary, search both.
- B02-UI-15: Standardize action buttons and
  confirmation dialogs across Quotation and Order.
- B01-UI-08: Expand dropdown/search width according
  to the shared UI standard.
- B01-UI-09: Hide unnecessary technical IDs while
  preserving actual identifiers and business codes.

### Environment and cross-batch blockers

- Live Email: BLOCKED_ENV because QA has no valid
  outgoing CRM Email Account.
- Verify actual sending/receiving on an approved
  configured environment. Do not copy credentials.
- Historical Email projection: pre-existing failure;
  defer to B03.
- Untested role/edge cases remain NOT RUN.

### Round 2 execution rules

- Apply AGENTS.md, doublet-workflow/SKILL.md and
  UI_DESIGN_STANDARD.md.
- Graphify-first for unresolved code locations.
- Verify snapshot compatibility with restored worktree.
- Record Graphify query or justified fallback.
- Preserve existing Round 1 changes and valid evidence.
- Run focused tests only for affected behavior.
- No automatic browser automation.
- No migration unless required and approved.
- No rebuild of Graphify.
- No commit, push, merge or FINALIZE without approval.
- Export scoped review diff including new source files.
- HANDOFF after implementation and focused verification.
