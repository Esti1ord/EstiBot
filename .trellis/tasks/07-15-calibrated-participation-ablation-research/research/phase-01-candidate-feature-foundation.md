# Phase 01 — Candidate and Feature Foundation

## Goal and hypothesis

Establish a pure offline representation for every eligible non-direct
participation window. The hypothesis is that multiparty structure and agent
self-restraint can be represented deterministically without importing runtime,
model, search, storage, OneBot, QQ, or private configuration.

## Scope

- Candidate eligibility and fixed exclusion reasons.
- Bounded synthetic/research turn input.
- Typed A0–A4 feature groups.
- Content-safe diagnostics and repr behavior.
- Pure unit tests for validation, bounds, structure, addressing, continuity,
  bot occupancy, and candidate age.

This phase does not implement a participation policy, evaluator, runtime hook,
research store, model call, search call, or outbound behavior.

## Baseline and variables

The behavioral baseline remains pre-experiment commit `2ef0952d2f54`. This
phase introduces representation only:

- A0 current-message signals;
- A1 bounded recent-turn signals;
- A2 turn-taking aggregates;
- A3 quote/addressee/continuity;
- A4 recent bot participation and timing/queue state.

No value is interpreted as a calibrated probability.

## Implementation design

The canonical owner is `qq_hermes_bridge/participation.py`. Content-bearing
research inputs are immutable, tightly bounded, and hidden from repr. The
resulting snapshot contains only enums, booleans, counts, ratios, and buckets.

The feature builder may reuse pure classification/constants from
`conversation_state.py`, `proactive.py`, and `matching.py`. It must not import
`runtime.py` or any side-effecting subsystem.

## Privacy, safety, and rollback

- Input speaker labels and text never appear in repr or diagnostics.
- No persistent storage or passive runtime telemetry is added.
- No environment, logs, group files, database, model, network, search, OCR, or
  outbound API is read or called.
- Default production behavior is byte-for-byte unaffected because runtime does
  not import or call the new module.
- Rollback is deletion of the new pure module/tests, or restoration from the
  verified private snapshot recorded in the task PRD.

## Verification plan

- Exact-type and bound validation.
- Eligibility precedence and fail-closed exclusions.
- Single-speaker, closed-dyad, and multiparty alternation cases.
- Quote/group/unknown addressee confidence.
- Recent bot and stale/direct-pending/cooldown state bucketing.
- repr/diagnostic scans for text and participant labels.
- Static import scan proving no runtime/network/storage imports.

## Results

- Implemented the pure typed feature owner in
  `qq_hermes_bridge/participation.py`.
- Added fixed eligibility precedence and immutable A0–A4 feature groups.
- Added caller-owned sensitive context, bounded turn/time/input validation,
  content-safe repr, and aggregate diagnostics.
- The Phase-01-only checkpoint passed 19 tests; the combined participation
  module suite passes 34 tests after the Phase-02 additions.
- Static source assertions find no runtime, network, environment, database,
  thread, subprocess, or file-read dependency.

## Next gate

Phase 02 may begin only after the pure module tests and static import/privacy
checks pass. Phase 02 will create a separate research document.

## Commit and rollback point

- Implementation commit: `1471614`.
- Code rollback: revert `1471614`, or restore the pre-experiment snapshot
  recorded in the task PRD.
