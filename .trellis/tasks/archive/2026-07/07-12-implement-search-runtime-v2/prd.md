# Implement Search Runtime v2

## Goal

Fully implement the approved
`docs/search-architecture-refactor-plan.md`: replace the current per-query,
monolithic search path with a modular plan-level Search Runtime v2, canary it,
make it the default, remove legacy orchestration, and prove the final runtime and
rollback behavior.

## Authoritative Plan

- `docs/search-architecture-refactor-plan.md`
- Archived audit:
  `.trellis/tasks/archive/2026-07/07-12-plan-search-architecture-refactor/research/current-search-architecture-audit.md`

## Requirements

- Preserve complete independence from Hermes, model tools, skills, subprocesses,
  and external session state.
- Preserve every existing privacy, endpoint, credential, SSRF, evidence, natural
  reply, admin, metrics, and runtime compatibility contract.
- Introduce first-class search intent, query-purpose, retrieval budget,
  multi-provenance evidence, missing-dimension, and next-action contracts.
- Move provider decisions to a plan-level bounded state machine.
- Use Tavily primary, conditional authenticated AnySearch assist, and SearXNG
  fallback without blindly calling every provider for every query.
- Add per-provider intent-aware caches, request coalescing, authentication
  identity circuits, and bounded recovery/backoff.
- Introduce one SearchRuntime facade while preserving `bridge.py` exec/globals and
  `BASE_DIR` behavior.
- Add safe stage/cost/stop telemetry through explicit sanitizer/spec allowlists.
- Expand the offline evaluator from 15 to at least 40 categories.
- Provide v1/v2 feature selection, allowlisted canary, startup rollback, and a
  documented rollback drill.
- Make v2 default only after parity/live evidence, then remove v1 orchestration,
  combined-response cache, temporary forwarding imports, and compatibility-only
  admin/config storage after the planned window.
- Keep user-visible replies concise, natural Chinese without internal provider or
  evidence machinery.

## Phases and Acceptance Criteria

### Phase 0 — Baseline and guardrails

- [x] Safe v1 stage/cost/stop telemetry is implemented and allowlisted.
- [x] Current 603-test and 15-category baselines are captured as parity floors.
- [x] v1/v2 configuration and rollback flag contracts are established without
  changing default behavior.
- [x] Credential preflight reports booleans/counts only.

### Phase 1 — Contracts and provider module extraction

- [x] Typed intent/plan/budget/provenance/assessment contracts exist.
- [x] Provider adapters are split into focused modules with unchanged behavior.
- [x] Provenance supports multiple retrieval sources and separate page
  verification state.
- [x] Temporary compatibility imports have explicit removal coverage.

### Phase 2 — Policy/planner/ranking/assessment extraction

- [x] Decision/follow-up policy, planning, ranking, and assessment are separated.
- [x] v1 deterministic behavior and full regression remain unchanged.
- [x] Search intent resolves timezone/date/risk/answer-slot semantics once.

### Phase 3 — Plan-level orchestrator v2

- [x] Bounded state machine implements Tavily-first early stopping, conditional
  AnySearch, fallback-only SearXNG, targeted fetch, and one follow-up.
- [x] Budgets are consumed before dispatch and every transition terminates.
- [x] Tavily basic credit-equivalent median/p95 targets are testable.
- [x] Full provider fault matrix and call-count/deadline assertions pass.

### Phase 4 — Provider cache and circuits

- [x] Provider-specific cache keys include normalized capability filters.
- [x] TTL is intent/risk aware and completes at provider-call completion.
- [x] Live/current/high-risk stale and negative-cache behavior is safe.
- [x] Auth rotation/revocation, quota/rate/transport backoff, half-open recovery,
  and request coalescing pass.

### Phase 5 — SearchRuntime facade and bridge integration

- [x] `runtime.py` depends on one SearchRuntime facade for search execution,
  status, prompt evidence, metrics, and subject memory.
- [x] `bridge.py` namespace mutation tests and deployment import remain valid.
- [x] Duplicate secondary/assist admin behavior enters its removal window.

### Phase 6 — Evaluation and canary

- [x] Offline evaluator contains at least 40 privacy-safe categories.
- [x] v2 canary can target allowlisted groups without full external shadow cost.
- [x] Live structural canaries cover Tavily, authenticated AnySearch, auth circuit,
  SearXNG fallback, current-event replay, service restart, and admin readiness.
- [x] Startup v1 rollback and previous artifact/config rollback drill pass.

### Phase 7 — Cutover and legacy removal

- [x] v2 becomes the default after canary evidence.
- [x] v1 provider orchestration, combined-response cache, legacy storage,
  duplicate admin fields, and temporary forwarding imports are removed.
- [x] Specs, README, scripts, diagrams, and operations guidance describe only the
  final architecture (except documented env migration aliases, if still within
  the agreed release window).

### Final audit

- [x] Full regression, >=40-category evaluator, compile/diff checks pass.
- [x] Live canaries and service restart pass on the final committed artifact.
- [x] Rollback drill is demonstrated and documented.
- [x] Worktree is clean and the Trellis task is archived; all verified completion
  evidence authorizes the final Goal-stop API action.

## Definition of Done

Every checkbox above is proved by authoritative code, tests, evaluator output,
runtime state, live structural canaries, documentation, and commits. Partial phase
completion does not complete this task or Goal.

## Technical Approach

The implementation used a strangler migration with small commits and a temporary
v1/v2 selector. It extracted and reused proven security behavior before changing
orchestration, then removed the selector and legacy runtime after cutover.

## Decision (ADR-lite)

**Context**: Current search is functional but per-query provider fan-out and a
1,806-line mixed-responsibility service prevent adaptive cost and safe extension.

**Decision**: Implement the approved Search Runtime v2 completely in ordered,
independently verified phases.

**Consequences**: Temporary dual paths and migration code are accepted, but only
with explicit rollback and deletion milestones.

## Out of Scope

- Reintroducing Hermes or model-managed search.
- Tavily-generated final answers or automatic advanced depth.
- Raw-content logging or provider response storage.
- Marking the Goal complete before legacy removal and final rollback/live audits.

## Technical Notes

- Baseline at task start: 603 tests, 15 evaluator categories.
- Both `TAVILY_API` and `ANYSEARCH_API_KEY` resolve non-empty with one definition
  each; values must never be printed or persisted.
- Production service is the user-level `qq-hermes-bridge.service`.
