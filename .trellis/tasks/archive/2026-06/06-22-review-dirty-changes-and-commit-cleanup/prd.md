# Review dirty changes and commit cleanup

## Goal

Inspect the current dirty working tree and untracked files, classify them by intent/risk, apply safe handling (commit appropriate project changes; leave or ignore local-only/generated/private artifacts), verify the result, and create clean, logical commit(s) without deleting or reverting unrelated user work.

## What I already know

* The user asked: "检查这些脏改和未跟踪文件，进行合适处理后提交commit".
* The repository has many tracked modifications across docs, config, runtime, scripts, and tests.
* The repository has many untracked Trellis/Claude/Cursor generated files, active Trellis task metadata, and local artifacts (`ocr_input.jpg`, `jrrp_gmm_density.svg`).
* Prior session completed and archived `06-21-execute-cosmic-tickling-neumann-plan` with commits already on `complete-reply-speed-improvement-plan`.
* Project instructions say not to print or commit local secret config, ignore `.codegraph/`, editor lock files, and preserve content-safe logging.

## Assumptions (temporary)

* "合适处理" means use repo conventions and risk assessment instead of asking for every path individually.
* Do not delete local/untracked files unless clearly safe and created by this workflow; prefer leaving local-only artifacts untouched or adding ignore rules if appropriate.
* Split commits by coherent concern when multiple independent changes are present.

## Open Questions

* None yet; inspect first and ask only if a path cannot be classified safely.

## Requirements (evolving)

* Classify tracked modifications and untracked paths.
* Avoid committing secrets, local caches, ignored editor/runtime artifacts, or unrelated private files.
* Preserve user work; do not revert or delete without strong evidence/confirmation.
* Stage only reviewed paths/hunks and create logical commit(s).
* Run relevant validation before/after commits when code/test files are committed.

## Acceptance Criteria (evolving)

* [ ] Dirty/untracked paths are classified into commit / leave local / ignore / ask buckets.
* [ ] Committed changes are reviewed and grouped into logical commits.
* [ ] Validation commands relevant to committed code pass or failures are reported.
* [ ] Final status is reported, including any intentionally remaining local/untracked paths.

## Definition of Done

* Tests added/updated where behavior changes are committed.
* Lint/typecheck/test commands run where appropriate.
* Docs/notes updated if behavior changes.
* No secrets/local-only artifacts committed.
* Commit(s) created with clear messages.

## Out of Scope

* Rewriting unrelated features while cleaning the tree.
* Deleting user files that are not known-generated artifacts.
* Archiving unrelated active tasks unless explicitly required by the cleanup outcome.

## Technical Notes

* Use `git status --porcelain=v1 -uall`, `git diff --stat`, targeted diffs, and file inspection.
* Existing tracked Trellis files include backend specs, some tasks, archived tasks, and workspace journal files; many other Trellis platform/task files are untracked.
