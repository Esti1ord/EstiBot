# Plan web search architecture refactor

## Goal

Produce a repository-local, implementation-ready refactor plan for the complete
bridge-owned web-search architecture after adding Tavily, AnySearch, and SearXNG.
No runtime behavior changes are part of this task.

## Requirements

- Audit current code boundaries, data flow, provider roles, cost, latency, cache,
  evidence quality, observability, tests, and operational risks.
- Preserve qq-hermes independence from Hermes/tools/skills.
- Compare incremental patching, rewrite, and strangler migration approaches.
- Define typed target contracts, module boundaries, provider staging, budgets,
  cache/circuit policy, observability, testing, rollout, rollback, and completion
  criteria.
- Address Tavily cost, AnySearch authentication instability, and SearXNG fallback.
- Write the final plan to `docs/search-architecture-refactor-plan.md` in English,
  following repository documentation conventions.
- Record the current credential-readiness finding without exposing values.

## Acceptance Criteria

- [x] Current architecture and concrete coupling points are documented.
- [x] At least three approaches are compared and one is selected.
- [x] The target architecture includes an end-to-end flow and module layout.
- [x] Core intent, budget, provenance, and assessment contracts are specified.
- [x] Provider-stage stopping, caching, observability, testing, rollout, and
  rollback policies are specified.
- [x] The plan is divided into independently verifiable implementation phases.
- [x] Definition of done and non-goals preserve natural replies and safety.
- [x] No production search code or `.env` value is changed.

## Definition of Done

- The local design document is internally consistent and references actual code.
- Markdown and git diff checks pass.
- The documentation task is committed and archived with a clean worktree.

## Technical Approach

Use a strangler-style Search Runtime v2 beside the current v1. Extract contracts
and safety logic first, then move provider decisions to a plan-level orchestrator,
add per-provider caches and a runtime facade, canary v2 behind a rollback flag,
and remove v1 only after measured parity.

## Decision (ADR-lite)

**Context**: The current search path is functional but provider orchestration is
nested per query and `search_service.py` mixes most search responsibilities.

**Decision**: Plan an incremental v2 migration rather than more monolithic patches
or a one-shot rewrite.

**Consequences**: Migration takes several phases but preserves rollback and
security contracts. Temporary compatibility code is allowed only with an explicit
removal phase.

## Out of Scope

- Implementing v2 in this task.
- Changing live provider order, call budgets, cache TTLs, or reply behavior.
- Editing credential values.

## Research References

- [`research/current-search-architecture-audit.md`](research/current-search-architecture-audit.md)
  — current flow, strengths, coupling, alternatives, and selected direction.

## Technical Notes

- Current sizes: `search_service.py` 1,806 lines; `search_provider.py` 954 lines.
- Current test/evaluator baseline: 603 tests and 15 synthetic quality categories.
- `TAVILY_API` and the canonical `ANYSEARCH_API_KEY` are configured. The
  AnySearch key has one definition and resolves as non-empty; authenticated,
  revoked, rotated, and authentication-required behavior should all be tested.
