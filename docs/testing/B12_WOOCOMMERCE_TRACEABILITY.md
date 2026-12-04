# B12 WooCommerce — traceability Review R04

Evidence date: 2026-12-03. Baseline `4fd41de`, branch `feat/b12-woocommerce-integration`, QA `baseline-qa-v2.localhost:8000`.

| Spec / BA / checklist | Implementation and evidence | Status |
| --- | --- | --- |
| R03-01 / webhook activation | Narrow form ping returns 200 without business writes; JSON/events remain HMAC-gated. Automated and prior live-local evidence. | PASS |
| R03-02 / customer identity | Registered↔guest reuses one Contact; different registered identity becomes Needs Review. | PASS automated |
| R03-03 / permission + transaction | Runtime owner/execution-user/role revalidation, fixed connection→log lock order, outer delivery/retry savepoints, generic mapping/log guard. Revoked-user and role tests pass. | PASS automated; two independent concurrent HTTP deliveries NOT RUN |
| R03-04 / retry | Nested shape checks, exact case-sensitive SKU, protected bounded payload, fixed seven-day expiry, terminal clearing, expired/success/topic guards and purge. | PASS automated |
| R03-05 / readiness | Secret/base change resets delivery verification; manual role/routing/SKU instructions updated. | PASS automated; browser retest pending |
| R04-01 / FR customer fields | New Contact receives normalized optional phone, address and seeded WooCommerce source; existing Contact is not overwritten. | PASS automated |
| R04-02 / Order provenance | Additive immutable source/store/external ID, billing/shipping/payment and source-status snapshot; manual and Quotation flows remain optional. | PASS automated; Order regression 21/21 |
| R04-03 / Order UI | Detail snapshot and list source/status/filter; no raw payload/secret. | BUILD PASS; browser pending |
| R04-04 / onboarding | Validated Delivery Base URL, server-built encoded URL, Copy action and two-webhook/API v3/Active guidance. | PASS automated/build; deployment route manual |
| R04-05 / hardening | Bounded ASCII activation ID, payload/retention limits, runtime checks and rollback guards. | PASS automated |
| R04-06 / FR-13–16 / US-05 | Permission-scoped paginated Contact Orders tab with CRM/source IDs/statuses/date/total. | BUILD PASS; browser role matrix pending |
| R04-07 / FR-15 / BA 4.3–4.4 | Signed `order.updated` updates only source status/time; stale replay ignored, equal-time conflict reviewed, missing map rejected. | PASS automated |
| R04-08 / R2-05 / SCP-06 | Admin-only bounded Woo REST Read preview/apply, encrypted credentials, separate QA transport origin, stable product/variation mapping, exact SKU/type/parent checks and explicit USD price for new sellable rows. CRM prices are preserved. | IMPLEMENTED; mock simple+Basic/Premium repeat sync PASS, real Woo UI sync NOT RUN |
| R04-09 / FR-17–23 / FR-30 | Permission-scoped candidates; immutable Link Contact/Keep Separate decision with actor/time/reason/source/result; retry revalidates mapping, permission and expiry under lock. Existing registered mappings cannot be replaced. | PASS automated; browser role matrix pending |
| R05-01 | Server returns topic/can_retry/can_resolve; protected status-only retry supports order.updated without creating an Order or changing CRM lifecycle. Internal retry does not mark webhook Verified. | PASS automated |
| R05-02 | SQL connection row lock is the first DB read before final signature/user selection and remains through processing/evidence; delivery evidence is controller-protected. | PASS: two independent HTTP 200 → one mapping/order; concurrent old deliveries + rotation leave Verified reset; old signature then 401 |
| R05-03 | Strict integer IDs, payload object validation, immutable fingerprint/first receipt/deadline, same-delivery conflict 409, purge/expiry lock and no payload resurrection. | PASS automated |
| R2-06 / R3-05 checklist | Woo-specific signed events/logs/configuration only. This does not complete the cross-provider/event or custom-app-wide checklist items. | PARTIAL, not closed |

Latest automated evidence: Connection 5/5, webhook/R05 18/18, catalog 2/2, Order 21/21, frontend Hub test PASS, production build PASS. QA backup-with-files and migrate PASS. Browser visual/role matrix, real credential entry/catalog import and new live Woo orders remain manual.

## Review R06 — 2026-12-04

| R06 acceptance | Evidence | Status |
| --- | --- | --- |
| Legacy order metadata #28 | One-time REST reconcile requires the existing durable mapping and exact Contact/item/quantity/price/discount/total snapshot; controller rejects overwrite or remap. Automated reconcile + mismatch rejection pass. QA #28 remains unchanged because no REST credential is configured. | PASS automated; BLOCKED_CONFIG live |
| Update before create / #32 #35 #36 | New create path reconciles retained status-only updates under the connection/order locks. Automated newer and stale cases pass. Existing #35/#36 logs were retried to Success with one Order each; #32 prior Success remains valid. | PASS |
| Negative #34 | `order.updated` remains `missing_order_mapping`; `order.created` remains `invalid_phone`; no mapping/Order was created. | PASS |
| Stale/equal event | Older timestamp returns duplicate without status regression; equal timestamp with a different status remains Needs Review. | PASS automated |
| REST auth and credential protection | Basic Auth tuple only, credentials absent from URL/public connection/Version, no redirects, bounded response; Connection tests 5/5 and catalog tests 5/5. Live endpoint fails closed while credentials are absent. | PASS automated; BLOCKED_CONFIG live |
| Catalog mapping/pagination | Simple + variable template + Basic/Premium variants, exact SKU/type/parent, stable external identity, idempotent repeat and CRM price preservation; item-101 bound probe and duplicate decision rejection. | PASS automated; real Woo NOT RUN |
| Identity / RBAC / Verified | Link/Keep Separate and audit covered by webhook module; System Manager/Guest credential boundary covered by Connection module. R05 live concurrency/rotation evidence reused. | PASS automated; browser NOT RUN |

Focused result: webhook/order 20/20, catalog/REST 5/5, Connection 5/5, Order 21/21. No R06 schema/frontend delta; migrate/build not required. The checked-out batch specification has no Review R06 section beyond the user's approved command, which remains a documentation gap rather than an invented policy.

## Review R07 — 2026-12-04

| R07 acceptance | Evidence | Status |
| --- | --- | --- |
| HTTPS/HTTP authentication | HTTPS Basic + TLS verify; HTTP uses canonical Store URL OAuth 1.0a HMAC-SHA256 and explicit QA transport. HTTP fallback/non-QA and disallowed targets fail before network. Live OAuth Preview returned five rows. | PASS automated + live read-only |
| REST safety | Filtered 401/403/redirect/timeout/network/status/invalid JSON/shape; streamed decompressed hard cap and response close. No secret, auth header, signed URL or raw response in evidence. | PASS 11/11 catalog suite |
| Pagination | Product and variation bounds probe item 101 using `per_page=1,page=101`. | PASS automated |
| Catalog parent/mapping | Template before children, existing Variant revalidated after parent mapping, mismatch rolls back all; duplicate decisions denied; repeat sync preserves CRM price. | PASS automated; live Apply NOT RUN |
| Order product identity | Payload external product/variation mapping must agree with exact SKU and Variant parent when durable mapping exists; legacy exact SKU remains valid when unmapped. | PASS automated |
| Legacy #28 | OAuth REST reconcile updated metadata once, repeat idempotent; Contact/items/discount/total/CRM Draft unchanged. | PASS live QA |
| #34/#35/#36 and stale status | #35/#36 exactly one mapping/Order and successful logs; #34 remains no mapping/Order; stale regression covered by webhook suite. | PASS live + automated |
| Browser gates | Catalog selection/prices/apply/repeat/variant order; Link/Keep Separate, RBAC, Verified rotation and visual matrix. | NOT RUN |

Final R07 focused counts: REST/catalog 11/11, webhook/order 20/20, Connection/RBAC 5/5, Order 21/21. No schema/frontend delta; migrate/build not required. `oauthlib` is declared for fresh installs and was already present in the QA environment.


## Review R08 — 2026-12-04 · REVIEW_PENDING / MANUAL_PENDING

Implementation: HEAD `4fd41de6177f53ba2d966be377a9dfeef7c74cfd` plus the 49-source-file manifest digest `a72e2bb887f9b06444ceed20bb1d0b6dcb608987bc575e9064ffe129f4093627` (SHA256 of sorted path + NUL + bytes + NUL). Full 55-file R01–R08 review manifest `/tmp/b12-r08-manifest.txt`; exported diff `/tmp/b12-r08-full-review.diff`, digest/bytes in `/tmp/b12-r08-full-review.diff.meta.json`. Test evidence below applies to this source identity; no commit/merge acceptance is implied.

| R08 acceptance | Current evidence | Status / remaining gate |
| --- | --- | --- |
| A1 / R08-09..11 Identity/RBAC | Reviewer ∩ execution-user candidates, mapping exclusion, save/retry revalidation, stale email, access revocation/repair, deadline retention, immutable decision and Keep Separate. Owner query exact-name search through Frappe search_link finds the configured minimal-role integration account; unauthorized owner assignment and disabled owner rejected. Tests use synthetic identities. | PASS automated; #38 unchanged and manual retest pending. Historical dropdown failure NOT REPRODUCED under Administrator; do not claim original actor/browser root cause proven. |
| A2 / R08-01..07 Catalog/images | Simple/template/two Variants, required SKU/exact identity/parent, explicit zero-capable price, transaction rollback before media, no-overwrite images/prices, own/fallback image, blob reuse and repeated sync without duplicate attachments. Pinned DNS/TLS, origin/path restriction, redirect/MIME/magic/size/dimension/time limits; failed File savepoint cleans record AND disk blob. Preview strips source URLs; unsafe images only warn. | PASS automated; real selected-row Apply/repeat/images and #37 snapshot comparison remain user-controlled. |
| A3 / R08-12..18 Wizard/status | Disabled new drafts, one-time generated secret, paired optional Read credentials/webhook-only, trusted configured URL, owner choices, independent probe/delivery status, evidence forgery denial, preserved verification after a later business error and explicit rotation reset. | PASS backend + frontend logic; wizard browser/role/secret-copy flows NOT RUN. Old logs are intentionally not backfilled into new verification history. |
| A4 / UI + regression | Webhook/identity/Owner 24/24; REST/catalog 15/15; media/File 8/8; Connection/RBAC 7/7; Order 21/21. Frontend Hub 5/5 + settings logic/wiring 5/5 + Product Catalog 6/6 + permission helpers 3/3 = 19/19 (4 files). Build once PASS in 46.25s; existing large-chunk warning. QA HTTP serves exact built index/Woo chunk bytes, Guest setup endpoint 403. | PASS automated (75 backend + 19 frontend). Browser NOT RUN; static/logic/build is not rendered interaction/visual acceptance. |
| A5 / Handoff | Checkpoint, batch addendum, manual section K and this matrix; full explicit source/test/docs diff, exclusions and main risk recorded. | REVIEW_PENDING / MANUAL_PENDING; no FINALIZE/checklist closure. |

Commands on approved QA `baseline-qa-v2.localhost`, verified Docker bind to this worktree:

- `docker exec crm-frappe-1 bash -lc 'cd /home/frappe/frappe-bench && bench --site baseline-qa-v2.localhost run-tests --app doublet_crm --module MODULE'`, with MODULE: `doublet_crm.test_woocommerce`, `doublet_crm.test_woocommerce_catalog`, `doublet_crm.test_woocommerce_media`, `doublet_crm.doublet_crm.doctype.doublet_woocommerce_connection.test_doublet_woocommerce_connection`, `doublet_crm.doublet_crm.doctype.doublet_order.test_doublet_order`. Roles: Administrator/System Manager control boundary; dedicated WooCommerce Integration + Sales User execution, second Sales User and Guest negatives. No System Manager role was granted to an execution account.
- `bash scripts/agent/verify.sh frontend tests/integrationsHub.test.mjs tests/wooSettings.test.mjs tests/productCatalog.test.mjs tests/permissions.test.mjs`; named files also executed directly with Node for logical-case counts. `bash scripts/agent/verify.sh build` exactly once. Runtime Python 3.11 compile, DocType JSON parse, scoped whitespace and targeted secret-pattern scan recorded in handoff.
- Backup `bench --site baseline-qa-v2.localhost backup --with-files` PASS, timestamp `20261204_120728`; then `bench --site baseline-qa-v2.localhost migrate` PASS. Four additive Connection fields: `webhook_verified_at`, `rest_probe_at`, `rest_probe_status`, `rest_probe_error`. No historic-log backfill; no user connection secret/owner/role/catalog/order was edited. Fresh successful signed delivery supplies new verification evidence.
- Logs: container `/tmp/b12-r08-{webhook,catalog,media,connection,order,backup,migrate}.log`; local `/tmp/b12-r08-{build,frontend}.log`. Initial environment errors (Python f-string/fixture placement) and one media fixture timestamp error were corrected before the final PASS. Independent HTTP concurrency from R05 remains historical evidence for the unchanged connection-first lock order; no new live concurrent delivery was sent in R08.

Read-only final QA invariants: #28→ORD-00004, #32→ORD-00009, #35→ORD-00010, #36→ORD-00011, #37→ORD-00013 each have one mapping and CRM Draft; #37 total 50. #34 has no mapping and remains invalid_phone/missing_order_mapping; #38 has no mapping and remains identity_resolution_denied/missing_order_mapping. This is a current read, not a before/after snapshot comparison of all live fields. Neither #38 nor any user delivery was retried by R08.

Graphify USED for root and frontend, then bounded FALLBACK for absent B12 modules and stale CRM ownership edges; actual commands/paths are in CURRENT_TASK. Graph revision unknown, no rebuild. UI standard v1.0 applicable: NAV/default/deep links; BTN-01..03; DLG-01..02; FORM-01..04; LOOK-01/03/05/06; LIST-02..04; ERR-01; DATA-01..04; RES-01..03; A11Y-01..02. Reused Frappe UI Button/TextInput/Dialog/Badge, shared RecordLoadError/Link, assignment-user policy and Frappe File. UI-A01/A03/A05 have source/automated evidence; UI-A02 has logic/wiring only; UI-A04 and actual focus/contrast/viewport checks NOT RUN. Manual K specifies Chrome 100% 1440×900, 1366×768, 1024×768, narrow smoke and 200% text zoom.

Policy limit: resolution supersession remains BLOCKED_SPEC because the schema is immutable and has no supersession chain. R08 preserves audit and original deadline; repair permitted ownership/share then Retry. No decision overwrite/merge/automatic grant was introduced.

Main risk: read-only `git ls-remote origin refs/heads/main` confirms `04762fd3242a855212c4976e7654369acf8dc5ed`, 8 commits ahead of HEAD, matching local origin/main. Its changed backend/frontend source paths do not overlap this B12 manifest; CURRENT_TASK overlaps semantically. Generated assets/manifests overlap by design and are excluded. Integrating main requires a separate authorized step, checkpoint reconciliation and affected verification/build afterward; no integration occurred here.
