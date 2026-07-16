# Document Main Changes Since Participation Baseline

## Goal

Produce a detailed, auditable local report comparing baseline main
`31cc12634931d6a46aa227bff27430f3e685e5c9` with the functional target main
`302501788bc91f2e4cd6bbce975771d91817dbc4`.

## Requirements

- Cover every functional commit and tracked file change in the range.
- Separate the Phase-06 A5 participation research from the later direct-reply
  failure-notice fix.
- Explain architecture, behavior, tests, metrics, runtime impact, limitations,
  rollback, and inspection commands.
- Use exact Git statistics and rerun current-main verification where needed.
- Do not expose private paths, environment values, identifiers, prompts, chat,
  search evidence, URLs, or credentials.
- Write the user-facing report to `docs/main-delta-31cc126-to-3025017.md`.

## Acceptance Criteria

- [x] Git range, commits, file counts, insertions, and deletions are exact.
- [x] A4/A5 development/test metrics and bootstrap limitations are recorded.
- [x] Direct failure-notice recovery behavior and attempt-budget invariants are recorded.
- [x] Current-main focused/full verification results are recorded.
- [x] Runtime/deployment effects and non-effects are clearly separated.
- [x] Report is committed and the Trellis task archived.

## Out of Scope

- Further product behavior changes.
- Runtime restart, deployment, live traffic, or private-state inspection.
- Editing the three gitignored research drafts.

## Definition of Done

- The report is locally available and linked to the user.
- Documentation-only work is committed; functional target `3025017` remains
  clearly identified even though report/archive commits advance `HEAD`.
