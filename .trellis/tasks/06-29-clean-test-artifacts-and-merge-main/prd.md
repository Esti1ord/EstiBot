# Clean test artifacts and merge main

## Goal

Clean chatbot/eval/smoke/local test-report related artifacts from the current branch before integrating to `main`, while preserving core project code, established regression tests, Trellis/project infrastructure, and the user's README documentation additions that are not stale references to removed tooling.

## What I already know

* User requested a whole-project subagent review, removal of test-related traces/files, verification, then git integration to `main`.
* A read-only subagent reviewed the repository and identified uncommitted planning/docs artifacts plus committed eval/smoke/report-related commits/files.
* Current branch is `complete-reply-speed-improvement-plan`; `main` is the integration target.
* Working tree has uncommitted README and Trellis/doc planning artifacts.
* User chose cleanup approach 1: remove the chatbot/eval/smoke/local report/perf benchmark testing toolchain and planning traces, while preserving core regression tests and project infrastructure.
* User explicitly wants their README additions submitted together with the cleaned branch; only README lines that become stale because tooling is removed should be adjusted.

## Requirements

* Remove uncommitted chatbot test planning/task artifacts and stale README references.
* Remove committed eval/smoke/report/perf benchmark artifacts that are part of the chatbot testing feature area.
* Preserve core regression tests, production bridge/runtime code, and general project infrastructure.
* Preserve and submit README additions that remain accurate after cleanup, including systemd, admin/memory, venv, and privacy-oriented guidance.
* Verify no stale references remain after cleanup.
* Run project syntax/tests where practical.
* Integrate the cleaned result into `main` locally, without pushing unless explicitly requested.

## Acceptance Criteria

* [ ] `README.md` retains the user's non-stale additions and no longer references removed eval/smoke/report/perf test tooling.
* [ ] Dedicated eval/smoke/report/perf benchmark files identified by review are absent.
* [ ] Core regression tests remain present.
* [ ] Grep check finds no stale references to removed test tooling in tracked docs/scripts/tests.
* [ ] Syntax check and regression test suite pass, or failures are reported verbatim.
* [ ] Cleaned branch is merged into `main` locally.

## Definition of Done

* Tests/checks run and results reported.
* Git status reviewed before and after staging/merge.
* Cleanup committed with a focused commit message before local merge to `main`.
* No push performed unless separately requested.

## Technical Approach

Remove files introduced solely for dataset eval, online/local smoke, privacy-gate artifact checking, generated local reports, and perf/load benchmarking. Remove uncommitted chatbot test planning traces. Edit README to keep the user's durable operational docs but delete or reword entries that point to removed scripts/templates/reports. Use normal file deletion and a cleanup commit rather than rewriting already-created branch history.

## Decision (ADR-lite)

**Context**: The branch contains useful production/docs work plus a separate chatbot testing/eval toolchain that should not be merged.
**Decision**: Use selective cleanup (approach 1): remove the testing toolchain and stale references, keep core tests/infrastructure and valid README additions.
**Consequences**: Branch history will still contain earlier test-related commits, but the merge result on `main` will not include those files. This avoids risky history surgery while producing the desired final tree.

## Out of Scope

* Removing all tests from the project.
* Removing Trellis/Claude/Cursor workflow infrastructure solely because it contains task metadata.
* Rewriting branch history to erase commit records.
* Pushing to a remote repository.

## Technical Notes

* Subagent candidates for removal: `eval_data/_templates/`, `scripts/eval/run_eval.py`, `scripts/ops/{smoke_check.py,privacy_gate.py,run_test_reports.py}`, `scripts/perf/load_onebot.py`, related tests, prometheus alert/dashboard docs if only tied to removed smoke work, uncommitted chatbot test plan docs/tasks, README references.
* Preserve core tests such as prompt/runtime/metrics/admin/group regression tests and existing infrastructure scripts.
