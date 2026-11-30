---
name: doublet-workflow
description: Implement, resume, or finalize a bounded DoubleT CRM business batch using focused verification and concise checkpoint evidence.
---

# DoubleT workflow

Follow root AGENTS.md; it takes precedence. Use the user-specified batch and mode; default IMPLEMENT. Never assume a new task or permission to mutate a site.

## IMPLEMENT
- Verify Git status, HEAD, branch and baseline; retain existing changes. Read docs/CURRENT_TASK.md and use Graphify to locate only the required feature, contract, acceptance and source. Reuse known context; recheck stale information.
- Establish 3–5 observable acceptance criteria, then implement in dependency order. Inspect existing behavior before creating code. Run focused tests per subtask; validate identity, permission and transaction risks early.
- Update checkpoint after meaningful steps (template: docs/templates/BATCH_CHECKPOINT.md). Record commands, result and next action; do not replace active checkpoint with a blank template. Record contract changes immediately if others depend on them. Defer nonurgent documentation synchronization to FINALIZE.
- If blocked, record cause and continue only independent work inside scope. Do not auto-commit, merge, or rebuild Graphify.

## RESUME
- Read current checkpoint, Git status and scoped working diff. Confirm that the recorded evidence still applies to the current code. Reuse completed work; investigate only changed or missing context. Continue remaining acceptance items and focused tests. If no valid checkpoint, reconstruct only from relevant source/diff and evidence.

## FINALIZE
- Ensure all required acceptance items have evidence or an explicit blocker. Run appropriate regression, migration/build and browser E2E on an approved QA environment. Test roles as applicable; do not turn NOT RUN into PASS.
- Synchronize only affected feature/contract/workflow/acceptance/tracking docs once, preserving historical evidence. Review diff including new files. Use the export helper with explicit reviewed paths, not entire generated trees. List excluded and pre-existing changes separately. Report readiness and stop for user review.

## Helpers (run from the actual checkout)
- `bash scripts/agent/check-environment.sh`: read-only Git/tool/Graphify inventory; no network or Docker commands.
- `bash scripts/agent/verify.sh frontend tests/example.test.mjs`: focused frontend test; provide real existing test paths. `frontend-all` runs all existing .test.mjs tests; `build` explicitly builds assets. Use the actual frontend runtime and dependencies; do not install automatically.
- `bash scripts/agent/verify.sh backend --approved-qa SITE MODULE`: focused backend; run inside verified bench environment, use an approved QA site (name starts qa-/baseline-qa-/test-) and real dotted doublet_crm test module. `backend-all --approved-qa SITE` runs app tests. Approval is required; script never enables tests, migrates or modifies site configuration.
- `python3 scripts/agent/export-review-diff.py BASE /tmp/review.diff PATH...`: explicit individual tracked/untracked source/test/docs paths; review the manifest first, exclude generated files and credentials; no staging. Inspect output before sharing.
- Helpers do not grant runtime permissions. Use direct verified commands if helpers do not match the environment; record exact commands and evidence. Never run against production data.
