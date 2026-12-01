---
name: doublet-workflow
description: Resolve DoubleT CRM batch IDs and short commands (Triển khai, Tiếp tục, Sửa, Kiểm tra, Trạng thái, Finalize, Hướng dẫn test, Dừng) using versioned MD specs, scoped code changes and focused evidence.
---

# DoubleT workflow

Follow root AGENTS.md; it takes precedence. A short command with a batch ID invokes this workflow even without the skill name. Never assume a new task or permission to mutate a site.

## Resolve batch and mode
- Map commands using AGENTS.md. Resolve ID exactly (case-insensitive) from `docs/batches/INDEX.md`; no fuzzy matching, including B04b vs B04. Keep combined plan entries intact (QA4 + B22); do not invent separate scopes. If registry/spec is absent, stop with blocker, do not infer work from a filename or old prompt.
- Read only the selected Batch MD, source policy and its applicable spec-gap entries; use checklist IDs to resolve feature MD via FEATURE_INDEX. Do not promote proposed mappings or fill missing business policies. Read workflow/contract/acceptance sections referenced by that batch. Existing architecture/spec is normative for TO-BE, current source/evidence for AS-IS.
- Verify owner and overlapping scopes, dependency evidence, Git status/HEAD/branch/worktree and current checkpoint before changing files. Registry gates are not proof of runtime progress. If `BLOCKED_SPEC` or missing approval/dependency, stop affected work; independent work only if already approved. No switch/reset/overwrite of an active or dirty checkout; request correct worktree if needed. Do not hard-code historic SHA as the next baseline.
- For implementation, use Graphify to locate relevant code before opening source. If unavailable/stale, record and inspect only directly relevant source. No audit of all specs/code. Establish acceptance from the Batch MD; report missing acceptance as blocker, not an invented requirement.
- For dependency and STATUS evidence, read only the relevant batch review record(s) on the current checkout or verified merged baseline; use recorded accepted implementation identity and verify referenced PR/merge SHA when merge is required. Missing evidence is pending, never assumed PASS from a registry gate or unrelated CURRENT_TASK.
- QA and DOC commands may provide guidance/status; do not auto-run QA mutations or treat them as feature implementation.

## Read-only / pause modes
- DRY_RUN: `Mô phỏng <lệnh batch>` resolves ID/mode/spec/gates and reports the intended next action only. Overrides any nested mutating mode; no changes to files, checkpoint, branch, site, tests, build, migrate or browser.
- STATUS: report the exact registry ID, spec path, owner, gate and verified checkpoint/evidence for that batch only; if the active checkout/checkpoint belongs to another batch, report that limitation. Missing dependencies or BLOCKED_SPEC do not prevent a read-only status report. No edits/test/build.
- VERIFY: compare scoped implementation/evidence with acceptance; run only necessary approved focused tests; no code edits, build/migrate/browser unless separately requested and permitted.
- MANUAL_GUIDE: use batch acceptance to list setup, steps and expected results; no browser automation, no claim of execution.
- PAUSE: save checkpoint for current work only; no extra source reads/test/build/migrate. Preserve working diff.

## Context, verification and stop budget
- One initial context pass per batch/session: Git/checkpoint, exact registry row + selected spec, applicable gap entries, referenced feature/contract/acceptance sections, then scoped Graphify and source. Do not repeat this pass in IMPLEMENT/HANDOFF/FINALIZE if context remains valid. For RESUME/FIX, use checkpoint and scoped diff to read only missing, changed or conflicting sections. No repo-wide scan, subagent or full graph dump by default. STATUS and MANUAL_GUIDE need no source scan unless a concrete question requires it.
- Inspect scoped source/test paths; exclude generated assets, caches, logs and unrelated dirty files from searches, diffs and evidence. Record changed files as work proceeds. Read only relevant error excerpts; save full logs outside conversation if needed, without secrets. Do not dump full test logs, graphs or diffs into the chat.
- Maintain a small verification matrix by acceptance ID, affected paths, tested revision or scoped diff identity, command, site/role and result. Reuse PASS only when affected source, dependencies, config and test environment remain equivalent; otherwise rerun the affected test. Run targeted backend/frontend tests for each changed risk; do not delay required identity, permission, transaction or dedupe checks. Do not rerun unrelated tests or a full suite unless an approved release gate or concrete cross-module risk requires it; record why.
- No browser automation, Playwright, UI-driving or screenshot loops by default, including diagnostics. Provide manual setup, actions and expected results for outstanding acceptance; browser remains NOT RUN until user evidence. Explicit user request and approved environment are required for automation.
- Build only when changed frontend requires artifact verification; group compatible changes before a build. Migrate only when schema, DocPerm, patch or other verified migration need changes, on an approved isolated QA site; never assume approval from its hostname. Skip both for docs-only; don't repeat successful builds/migrations on unchanged inputs. If environment blocks execution, record NOT RUN rather than fabricate evidence.
- HANDOFF is the normal end of IMPLEMENT/RESUME/FIX: save a concise checkpoint, one scoped diff (including new files), focused verification summary, blockers and manual test guide or its path. Do not self-review in repeated loops, start another batch, or synchronize all feature/workflow/tracking MD at handoff. If new code or a test failure invalidates evidence, fix and rerun the affected check before handoff when feasible. Escalate unresolved business decisions, authorization or environment blockers rather than looping.
- If user reports quota <=20%, avoid starting optional analysis or new subtasks; finish the current small safe change and its essential verification if feasible, then handoff. If user reports <=10% or asks to pause, stop starting new work; save checkpoint and unresolved verification immediately at a safe boundary. These are user-reported thresholds, not telemetry. Never trade a security/transaction gate for a false PASS. On RESUME use recorded next action; no automatic continuation in a new batch.
- FINALIZE only once after review/manual gates; update affected MD once and do not rerun valid tests or re-export unchanged diffs just to repeat a report. A later actual fix can invalidate evidence and require targeted verification and revised handoff.

## IMPLEMENT
- Reuse the context already resolved above; recheck only stale information.
- Use the 3–5 acceptance criteria already defined by the Batch MD and referenced contracts. Implement in dependency order. Inspect existing behavior before creating code. Run focused tests per affected subtask; validate identity, permission and transaction risks early.
- Update checkpoint after meaningful steps (template: docs/templates/BATCH_CHECKPOINT.md). Record commands, result and next action; do not replace active checkpoint with a blank template. Record contract changes immediately if others depend on them. Defer nonurgent documentation synchronization to FINALIZE.
- If blocked, record cause and continue only independent work inside scope. Do not auto-commit, merge, or rebuild Graphify.

## RESUME
- Read current checkpoint, Git status and scoped working diff. Confirm that the recorded evidence still applies to the current code. Reuse completed work; investigate only changed or missing context. Continue remaining acceptance items and focused tests. If no valid checkpoint, reconstruct only from relevant source/diff and evidence.

## FIX
- Read `docs/reviews/<ID>_REVIEW.md` using the canonical registry ID (case-insensitive filename resolution only; no ambiguous matches). If absent, report that review input is missing; do not invent findings. Verify applicability against baseline/diff and source. Keep unchanged implementation and evidence; fix open findings within scope, run affected tests and record resolution/evidence per finding. Do not mark closed independently of review acceptance.

## HANDOFF (default after IMPLEMENT, RESUME or FIX)
- Save checkpoint and export scoped diff with new files using existing helper and explicit paths. List excluded/pre-existing files. Report acceptance evidence, blockers, command/site/role, schema impact, compatibility and next action. Include manual test steps only for outstanding scenarios. Browser = NOT RUN until user evidence. Stop for review; no full MD synchronization yet.

## FINALIZE
- Check external review and manual evidence against current diff. If missing, report pending gates; do not claim accepted. Do not run browser automation unless separately requested. Reuse valid focused evidence; regression/migrate/build only as needed and approved. Never turn NOT RUN into PASS.
- Synchronize only affected feature/contract/workflow/acceptance/tracking docs once, preserving historical evidence. Record durable batch-level acceptance in `docs/reviews/<ID>_REVIEW.md` using the reviewed implementation diff identity and paths, test/manual evidence and approved deferrals. Documentation-only updates that do not change behavior or acceptance scope do not invalidate the previously verified implementation; review the documentation delta separately. Behavior-affecting changes or changed acceptance scope require targeted re-verification and review. Re-export scoped diff if changed. No commit/push/merge or next batch without user request.

## Helpers (run from the actual checkout)
- `bash scripts/agent/check-environment.sh`: read-only Git/tool/Graphify inventory; no network or Docker commands.
- `bash scripts/agent/verify.sh frontend tests/example.test.mjs`: focused frontend test; provide real existing test paths. `frontend-all` runs all existing .test.mjs tests; `build` explicitly builds assets. Use the actual frontend runtime and dependencies; do not install automatically.
- `bash scripts/agent/verify.sh backend --approved-qa SITE MODULE`: focused backend; run inside verified bench environment, use an approved QA site (name starts qa-/baseline-qa-/test-) and real dotted doublet_crm test module. `backend-all --approved-qa SITE` runs app tests. Approval is required; script never enables tests, migrates or modifies site configuration.
- `python3 scripts/agent/export-review-diff.py BASE /tmp/review.diff PATH...`: explicit individual tracked/untracked source/test/docs paths; review the manifest first, exclude generated files and credentials; no staging. Inspect output before sharing.
- Helpers do not grant runtime permissions. Use direct verified commands if helpers do not match the environment; record exact commands and evidence. Never run against production data.
