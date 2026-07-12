# Search v2 Phase 1 — Contracts and compatibility seam

## Goal

Introduce the typed Search Runtime v2 contracts, immutable multi-source
provenance, provider base protocol, legacy adapters, and a v1-backed
`SearchRuntime` facade without changing provider traffic, search decisions,
ranking, assessment, prompts, visible replies, or admin behavior.

## Requirements

- Create the target `qq_hermes_bridge/search/` package with focused
  `contracts.py`, `providers/base.py`, and `runtime.py` modules.
- Add frozen typed contracts for search intent, query purpose/variant, retrieval
  plan, bounded retrieval budget, evidence provenance, page verification,
  evidence, missing dimensions, next action, and assessment.
- Resolve target date/range and timezone semantics once in `SearchIntent`; typed
  contracts must not reparse raw chat or depend on runtime globals.
- Evidence owns a tuple of bridge-computed provenance records. Deduplication may
  retain multiple retrieval paths; page verification is a separate record and
  never replaces retrieval provenance.
- Provenance, opaque plan IDs, provider keys, queries, URLs, evidence, endpoint
  identities, credentials, user/group IDs, prompts, and bodies must remain out of
  repr/log/admin/metrics/visible serialization unless an existing explicitly
  allowlisted evidence formatter requires a safe field.
- Add explicit adapters between current v1 dataclasses and the new contracts.
  Provider-supplied provenance/verification flags are discarded or overwritten
  by bridge-computed values.
- Add a provider-neutral base protocol that preserves the current synchronous
  `search(SearchRequest) -> SearchResponse` boundary. Do not move Tavily,
  AnySearch, or SearXNG transports in this phase.
- Add a v1-backed `SearchRuntime` facade and one monkeypatchable
  `WEB_SEARCH_RUNTIME` global in `qq_hermes_bridge.runtime`.
- Route direct/proactive search orchestration, subject memory, readiness/status,
  and evidence formatting through the facade seam while preserving all current
  compatibility globals and `bridge.py` `exec(..., globals())` behavior.
- Existing v1 globals may remain as temporary aliases only when production/tests
  still require them; each compatibility seam must name Phase 7 as its removal
  milestone and have regression coverage.
- Preserve exact provider calls, query fan-out, deadlines, cache behavior, stage
  summaries, telemetry, natural Chinese reply cleanup, and safe failure behavior.

## Acceptance Criteria

- [x] New contracts are frozen, bounded, typed, and constructible without
  importing `qq_hermes_bridge.runtime` or provider transports.
- [x] Multi-provenance deduplication/adaptation retains independent retrieval
  paths and keeps page verification separate.
- [x] Unsafe provenance and plan fields do not appear in repr, admin state,
  runtime stats, metrics, prompts, or visible replies.
- [x] Legacy-to-v2 and v2-to-legacy adapters preserve every existing public v1
  evidence/request/response field needed by current behavior.
- [x] `WEB_SEARCH_RUNTIME` is monkeypatchable from the root `bridge` namespace;
  direct/proactive/admin paths observe the replacement.
- [x] Default execution still selects and runs v1 with identical deterministic
  call counts, request shapes, cache results, assessments, and replies.
- [x] Compatibility exports/aliases are explicitly marked for Phase 7 removal
  and tested; no unowned forwarding wrapper is introduced.
- [x] Focused contract/facade/bridge tests, full regression, evaluator, compile,
  diff checks, service restart, and safe readiness checks pass.

## Definition of Done

- Implementation and tests are independently reviewed.
- Executable backend specs document the new contracts and facade seam.
- One reviewable Phase 1 commit is recorded and this child task is archived
  before the provider adapter split begins.

## Technical Approach

Build a strangler seam around the existing v1 implementation. New contracts and
adapters are pure modules. The facade initially delegates to the existing
`search_service`, `search_provider`, `page_fetch`, and reply/evidence helpers;
runtime call sites depend on the facade global, but provider behavior is not
rewritten. Keep conversion at explicit boundaries so Phase 2 can move each
provider adapter independently.

## Decision (ADR-lite)

**Context**: The current flat modules are behaviorally mature but mix v1 domain
objects with transport/orchestration concerns. A one-shot rewrite would risk the
security and natural-reply contracts.

**Decision**: Introduce typed v2 contracts and a v1-backed facade first, with
explicit lossless compatibility adapters and no provider transport movement.

**Consequences**: Temporary aliases and conversions exist until Phase 7. This
adds small short-lived duplication but creates a testable boundary for later
provider and policy extraction without changing production search behavior.

## Out of Scope

- Moving Tavily, AnySearch, or SearXNG implementation modules (next phase).
- Changing provider order, conditional invocation, query count, budgets, cache
  policy, circuits, ranking, assessment, telemetry semantics, or reply wording.
- Enabling executable v2 orchestration or changing the default selector.
- Removing existing v1 dataclasses or compatibility globals before cutover.

## Technical Notes

- Authoritative sections: `docs/search-architecture-refactor-plan.md` sections
  4, 5, 10, 13 Phase 1, and 14 steps 2–3.
- Preserve root `bridge.py` namespace mutation and `BASE_DIR` behavior exactly.
- Current full-suite floor is 618 tests; current evaluator floor is 15 categories.
- Phase 2 will split provider transports; Phase 7 owns deletion of temporary
  imports, aliases, v1 orchestration, and migration-only storage.

## Verification Evidence

- Independent review fixed long-turn policy truncation, static subject-memory
  capture, and response-level trusted-metadata defaulting; each has regression
  coverage.
- Focused acceptance suite: 107 passed.
- Full regression: 627 passed (Phase 0 floor: 618).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Compile, `git diff --check`, task validation, `bridge.py`/direct-runtime
  `BASE_DIR`, service restart, `/health`, safe preflight, and safe admin readiness
  checks passed.
- No provider transport moved; effective orchestrator remains v1 and canary
  remains disabled.
