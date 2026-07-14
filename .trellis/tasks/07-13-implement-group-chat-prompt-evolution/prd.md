# Implement the Complete Group-chat Prompt Evolution Program

## Objective

Implement every phase in `docs/group-chat-prompt-evolution-plan.md` in dependency
order, preserve the existing search/privacy/safety contracts, pass all phase gates
and the full project test suite, remove superseded legacy prompt behavior, and
complete a requirement-by-requirement final audit.

## Authoritative plan

`docs/group-chat-prompt-evolution-plan.md`

## Required phase sequence

1. Phase 0: offline naturalness baseline, fixtures, metrics, and human rubric.
2. Phase 1: provider-neutral typed prompt envelope and trust/role boundaries.
3. Phase 2: conversation state and typed `ReplyBrief`.
4. Phase 3: compact branch-specific social prompt compiler.
5. Phase 4: group culture profile repository, extraction, confidence, and decay.
6. Phase 5: bounded per-user interaction profiles.
7. Phase 6: ephemeral session rhythm shared by direct and proactive generation.
8. Phase 7: deterministic naturalness guard and bounded repair behavior.
9. Phase 8: bounded asynchronous feedback learning.
10. Phase 9: content-safe administrator controls and synthetic preview.
11. Phase 10: rollout flags, shadow mode, sticky variants, cleanup, and full audit.

Each phase must be its own child task. A child may start only after its declared
dependencies and previous phase gates are complete.

## Non-negotiable requirements

- The bridge, not Hermes, owns the entire runtime and learning behavior.
- Search evidence admission, factuality, false-refusal behavior, privacy, group
  isolation, and proactive silence semantics must not regress.
- Raw group messages, prompts, evidence, URLs, identifiers, replies, and learned
  content must not leak through ordinary logs, metrics, or admin summaries.
- Learning must be bounded, confidence-scored, decayed, reversible, and disabled
  by default until its rollout gate is met.
- Mechanical output constraints should move outside model-facing prompt prose;
  stable identity and hard invariants remain concise and explicit.
- Direct and proactive generation share one conversation/style resolution
  implementation rather than diverging copies.
- No live QQ/OneBot/model traffic is used for tests or canaries unless a later
  user request explicitly authorizes it.

## Completion criteria

- All child tasks are implemented, checked, committed, and archived.
- Every phase gate and final acceptance item in the authoritative plan has
  current evidence.
- Full pytest, strict search evaluator, prompt/chat evaluator, compile, shell,
  static privacy, migration, rollback, and clean-worktree checks pass.
- Superseded prompt and random-style logic is removed after rollback coverage is
  proven.
- A final audit document maps every plan requirement to authoritative evidence.

## Audit status (2026-07-14)

- [x] All Phase 0–10 child implementation tasks are checked, committed, and
  archived.
- [x] Current committed-code full suite passed (`1532 passed`); strict search,
  chat naturalness, naturalness guard, feedback recovery, compile, shell, diff,
  static privacy/import/network/runtime-SQL, and offline rollback/canary gates
  passed.
- [x] Superseded random style-hint behavior was removed after pinned rollback
  drill coverage.
- [x] Requirement mapping is recorded in
  `docs/group-chat-prompt-evolution-implementation-audit.md`.
- [ ] Original Phase 10 production acceptance remains pending explicit authority:
  live service deployment/restart, one real group shadow enrollment, sequential
  stage 0→4 rollout, meaningful aggregate telemetry, approved blind human A/B,
  and real p95/mimicry/proactive thresholds. Synthetic evidence correctly reports
  `insufficient_evidence` and is not counted as live completion.
