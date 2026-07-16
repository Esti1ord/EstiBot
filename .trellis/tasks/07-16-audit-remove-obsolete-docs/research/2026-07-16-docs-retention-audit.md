# Documentation Retention Audit — 2026-07-16

## Scope and baseline

This audit reviewed every tracked Markdown file directly under `docs/` at main
revision `dd74db1`. The directory contained 20 tracked documents before cleanup.
Three additional local research drafts were visible only as gitignored files and
were explicitly excluded from inspection, editing, staging, and deletion.

The task changes documentation only. It does not change runtime code,
configuration, credentials, services, search traffic, model traffic, OneBot/QQ
traffic, or persisted state.

## Audit method

Each document was checked against five signals:

1. last tracked modification date and commit subject;
2. references from current code, tests, README, specifications, scripts, and
   other tracked documentation;
3. whether the document describes the current runtime or a retired phase;
4. whether a final audit, canonical architecture document, operator guide, or
   archived Trellis record already owns the same information;
5. whether removing it would discard a still-required rollback contract,
   executable output target, active research manual, or unresolved work item.

Age alone was not used as a deletion rule. All tracked files were recently
modified, so semantic ownership and present-day accuracy were the decisive
criteria.

## Removed documents

| Document | Decision evidence |
|---|---|
| `search-runtime-v2-phase1.md` | Completed typed-boundary milestone; current contracts are owned by codegraph, backend specs, tests, and the final audit; zero current tracked references |
| `search-runtime-v2-phase2a-tavily.md` | Completed provider-adapter phase; current provider ownership is visible in code and codegraph; zero current tracked references |
| `search-runtime-v2-phase2b-anysearch.md` | Completed provider-adapter phase; current authentication/privacy contracts are owned by code/spec/tests; zero current tracked references |
| `search-v2-phase3b-planner.md` | Completed planner phase; current planner boundary is owned by codegraph, contracts, and tests; zero current tracked references |
| `search-v1-phase0-baseline.md` | Describes a retired v1 selector/canary configuration and stale configuration-only rollback commands; current runtime is v2-only and rollback uses an immutable previous artifact; zero current tracked references |
| `search-v2-canary-report.md` | Point-in-time generated evidence from an earlier revision; final audit contains the accepted aggregate result and archived Trellis records preserve the historical run; the canary tool can generate a fresh official-path report when explicitly requested |
| `search-v2-cutover-report.md` | Intermediate cutover snapshot superseded by `search-v2-final-audit-report.md`; current rollback procedure remains separately retained; zero current tracked references |

The seven files account for 322 removed lines. None is listed by the current
documentation index. The only live source reference to the canary report name is
the canary writer's strict official output-path validation; it does not require a
pre-existing file and therefore remains functional after removal.

## Retained exceptions

The following potentially historical documents were deliberately kept:

- `search-architecture-refactor-plan.md`: although implementation is complete,
  it still contains consolidated design rationale, alternatives, trust
  boundaries, migration order, and non-goals not reproduced in the shorter
  final audit.
- `search-v2-final-audit-report.md`: canonical accepted final evidence.
- `search-v2-cutover-rollback.md`: current immutable-artifact rollback procedure.
- `improvements.md`: both deferred items remain unresolved. No tracked Python
  dependency manifest/lock exists, and `runtime.py` still owns multiple runtime
  responsibilities.
- Prompt evolution, style administration, rollout, naturalness, participation,
  codegraph, and the latest main-delta documents: these remain current research,
  operator, architecture, evaluation, or audit material.

## Index change

`docs/README.md` now:

- identifies the retained canonical search document set;
- states that intermediate phase and point-in-time reports are not evergreen;
- links the current main-delta report and still-open improvements;
- records the semantic retention rule so future cleanup is based on ownership
  and accuracy rather than timestamps alone.

## Validation plan

- scan tracked files for references to every removed basename;
- run `tests/test_documentation_consistency.py`;
- scan tracked Markdown links for missing local targets;
- run `git diff --check` and Trellis task validation;
- confirm the three excluded research drafts remain ignored;
- confirm no non-documentation product file changed.

## Validation results

- `git diff --check`: passed.
- Trellis context validation: passed with six implementation entries and four
  check entries.
- Focused documentation and canary compatibility tests: `39 passed`.
- Full repository regression: `1,627 passed in 70.71 seconds`.
- Local Markdown target scan across root README and retained `docs/*.md`: no
  missing targets.
- Removed-basename scan: no current reference remains for six documents. The
  canary report basename remains only in the canary writer and its tests as the
  strict generated-output target; focused tests confirm the file need not exist
  beforehand.
- Post-cleanup retained tracked documents physically present under `docs/`: 13.
- Changed product/runtime files: zero.
- Gitignored research drafts: all three still ignored.

An initial focused test command used the system Python and failed during import
collection because that interpreter did not have the repository package on its
module path. The same tests were immediately rerun with the repository's
documented `./venv/bin/python` interpreter and passed. This was an invocation
environment error, not a test or product regression.

## Rollback

Revert the cleanup commit to restore the seven historical files and the previous
documentation index. No service restart or data migration is needed.
