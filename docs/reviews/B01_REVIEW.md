# B01 — Review findings (round 1, 01/12/2026)

- Batch: [B01 Customer Lifecycle](../batches/B01_CUSTOMER_LIFECYCLE.md); owner Tuyền.
- Reviewed baseline: `fc9c6db5c0c085751670df24de3e1200fe7ae215`; branch `feat/customer-identity-lifecycle`.
- Reviewed artifact: `b01-customer-lifecycle-review.diff` SHA-256 `c69c646ef7b086158a88d0f4720b33d33045037cc5ac32e47ad3d17c19ea8093`. This is the historical first-round diff, not proof of the current working state.
- Review: static source/diff review; no independent runtime test. Codex reported automated PASS; full manual browser acceptance NOT RUN. Later local fixes/checkpoint must be verified before reusing findings or evidence.

| ID | Severity | Status | Source / concern | Expected correction / verification |
| --- | --- | --- | --- | --- |
| F01 | P0 | NEEDS VERIFICATION | `zalo_workflow.py::ensure_customer_identity`, assignment action, `permissions.py` CRM owner/business-owner/share scope, `zalo_inbox.py` links. Inbound-created Lead may be owned by Administrator/System Manager and unreadable to the assigned Sales User. | Verify assigned conversation → correct customer access and transfer/revoke policy; authorized user can continue lifecycle, unrelated user denied. Do not grant blanket CRM access or assume assignment equals ownership. Escalate unresolved policy. |
| F02 | P0 | NEEDS VERIFICATION | `permissions.py::has_crm_permission`, CRM DocPerm and Lead controller. New create/write/report/export/email permissions and owner/share checks may leave protected owner/converted links or alternate read/write paths insufficiently guarded. | Check actual effective DocPerm/field/record/API authorization and negative tests for unauthorized owner/converted link changes and restricted data; fix verified bypass only in scope, no arbitrary role expansion. |
| F03 | P1 | NEEDS VERIFICATION | `doublet_lead.py::_matching_names`, `_validate_new_contact_identity`, `_validate_new_company_identity`, row lock on Lead. Separate Leads may race on duplicate master creation. | Verify concurrent different-Lead conversions under the approved identity policy, preserve atomic rollback, report unsupported concurrency as pending; no implicit merge or uniqueness policy expansion. |
| F04 | P1 | NEEDS VERIFICATION | `DoubleTConvertToDealModal.vue::applyLeadCompanyDefault` baseline uses `.find()`; first match may be selected when multiple Company names match. | Verify current source; require explicit selection on ambiguity, no silent first-match choice; scoped frontend regression. |
| F05 | P1 | NEEDS VERIFICATION | `zalo_inbox.py::_reference_leads` uses permission-scoped Lead lookup for Contact/Company history. Owner scope can alter visibility of converted history. | Check approved history permission contract and exact source/reference links; no loss of authorized history and no leakage from restricted Lead/Conversation. If policy is unclear, record blocker rather than bypass permission. |

## Follow-up

- Recheck the actual B01 checkpoint and working diff; do not repeat already verified fixes. These are prior review risks/open findings, not five runtime-proven defects.
- Focused tests only for affected behavior. No browser automation. User performs remaining manual checks, including two roles and converted history.
- Reviewer acceptance: pending. Manual acceptance: NOT RUN. Merge: not verified. Do not mark B01 accepted or unblock dependent batches from this historical record alone.
