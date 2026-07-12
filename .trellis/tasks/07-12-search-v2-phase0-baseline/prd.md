# Search v2 Phase 0 — Baseline and guardrails

## Goal

Add content-safe baseline telemetry, explicit v1/v2 selection and rollback
configuration, and credential/provider preflight without changing the default v1
search behavior.

## Requirements

- Add a bounded `WEB_SEARCH_ORCHESTRATOR` selector with default `v1`; recognize
  `v2` for future phases but do not route production traffic to an unimplemented
  engine.
- Add a disabled-by-default allowlisted v2 group-canary configuration contract
  without exposing group IDs in admin/metrics.
- Capture internal, content-safe stage summaries for primary, assist, fallback,
  page fetch, follow-up, and final stop.
- Capture locally computed Tavily basic credit-equivalent attempts; do not claim
  provider-billed usage.
- Emit stage/stop/cost telemetry only through explicit runtime-stat and Prometheus
  allowlists with fixed enums/buckets.
- Never emit provider names, arrays, queries, URLs, evidence, endpoints, key env
  names/values, prompts, user IDs, or response bodies.
- Add a no-search credential/provider preflight command that reports booleans,
  counts, role readiness, and orchestrator mode only.
- Document the v1 baseline, commands, rollback selector, and metric semantics.
- Preserve current provider calls, ranking, assessment, caching, replies, admin
  compatibility, service behavior, and `bridge.py` namespace semantics.

## Acceptance Criteria

- [x] Default mode remains v1 and produces identical search behavior.
- [x] Selecting v2 before implementation fails closed or resolves to v1 with a
  fixed safe status; it never calls a partial v2 engine.
- [x] Primary/assist/fallback attempt counts and Tavily credit-equivalent attempts
  are observable without content leakage.
- [x] Stop reasons distinguish sufficient, qualified, insufficient, conflicting,
  failed, disabled, no-search, and budget exhaustion through fixed enums.
- [x] Stage metrics accept only approved roles/stages/outcomes/buckets.
- [x] Preflight confirms Tavily and AnySearch credential readiness and SearXNG
  route readiness without making a search request.
- [x] Baseline document records the pre-Phase-0 floor of 603 tests and 15 evaluator
  categories and the commands needed to reproduce verification.
- [x] Focused/full tests, evaluator, compile, and diff checks pass.
- [x] Live service restart preserves v1 behavior and reports safe readiness.

## Definition of Done

- Phase 0 code/docs/specs are independently reviewed and committed.
- Parent Phase 0 checkboxes are updated with authoritative evidence.
- The child task is archived before Phase 1 begins.

## Technical Approach

Introduce small internal stage-summary contracts and explicit sanitizer/metrics
allowlists. Thread summaries through existing v1 responses without exposing them
in repr/equality/prompt rendering. Add mode/preflight configuration now; defer v2
execution until the plan-level orchestrator phase.

## Decision (ADR-lite)

**Context**: v2 needs a measurable baseline and safe rollback before behavior
changes.

**Decision**: Instrument and configure v1 first, with no default behavior change.

**Consequences**: Small internal response metadata is accepted temporarily and
will migrate into final v2 contracts in Phase 1.

## Out of Scope

- Implementing v2 search decisions or provider scheduling.
- Changing provider order, query count, cache TTL, evidence thresholds, or reply
  wording.
- Emitting real queries/provider topology for debugging.

## Research References

- `docs/search-architecture-refactor-plan.md`, sections 8, 11, 13 Phase 0.
- `.trellis/tasks/archive/2026-07/07-12-plan-search-architecture-refactor/research/current-search-architecture-audit.md`.

## Technical Notes

- Runtime stats currently special-case only `web_search_reply_quality`; Phase 0
  must add explicit allowlists for new search telemetry.
- Prometheus currently exports only search status/duration/error and visible reply
  quality.
- Current SearchService caches combined tier responses; this remains unchanged in
  Phase 0.

## Verification evidence

- Independent focused regression: 165 passed.
- Full regression: 618 passed (frozen floor: 603).
- Offline evaluator: 15 categories / 15 cases; every dimension 1.0.
- Compile and `git diff --check`: passed.
- No-search preflight: 3 configured/ready roles, 2 credential-configured and
  credential-ready roles, 0 duplicate credential definitions, effective v1,
  canary disabled.
- Service restart: `qq-hermes-bridge.service` active; `/health` returned
  `{"ok":true}`; safe admin state reported v1/selected-v1, canary disabled, and
  three configured/ready roles.
