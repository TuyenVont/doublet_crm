# Batch review records

[Registry](../batches/INDEX.md) · [Template](../templates/REVIEW_FINDINGS.md)

- One active review record per canonical batch ID: `<ID>_REVIEW.md`. Keep historical rounds and their reviewed baseline/diff identity; append corrections, do not overwrite evidence.
- Reviewer supplies findings, scope, severity, reproduction/source evidence and expected behavior. An issue suspected but not reproduced is labeled RISK / NEEDS VERIFICATION, not a proven defect.
- `Sửa <ID>` reads the review record and current checkpoint, verifies applicability, fixes remaining findings in the same business branch and runs affected focused tests. It does not import findings from unrelated batches or assume review authorization implies deployment.
- Record OPEN / VERIFIED_FIXED / NOT_REPRODUCED / BLOCKED with supporting commands/diff evidence. Reviewer acceptance is distinct from agent verification. Preserve manual NOT RUN until user verification.
- After FINALIZE retain a durable acceptance summary in the same record: reviewed implementation revision/diff identity and affected paths, automated/manual scenario evidence, reviewer decision, any approved deferrals and unresolved blockers. On user-directed merge record the PR/SHA when known or verify it from Git/PR history; never equate merge with acceptance. Later dependency checks read only the relevant records, not unrelated checkpoint history. Docs-only changes that do not alter behavior or acceptance scope do not invalidate implementation evidence; review their delta separately.
- Review records are not an alternate spec. For policy conflicts use SPEC_GAPS and obtain decision. Do not include credentials, personal customer data or full generated diffs in Markdown.
