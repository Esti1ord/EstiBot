# Search v2 Phase 3c — Ranking extraction

## Goal

Extract deterministic evidence normalization, deduplication, provenance merge,
relevance/freshness/authority/completeness scoring, and domain diversity into pure
`qq_hermes_bridge/search/ranking.py` while preserving exact v1 ranked evidence
order and fields.

## Requirements

- Make `search/ranking.py` the canonical pure ranking module with no runtime,
  provider transport, cache, assessment, prompt, model, or legacy service import.
- Consume typed `Evidence` and `RetrievalPlan`/`SearchIntent`; do not re-run
  search decision, planning, provider policy, or inspect runtime/global state.
- Normalize/dedupe public URLs deterministically, remove tracking parameters,
  merge all independent immutable provenance paths, preserve separate best page
  verification, and never let a provider-supplied flag self-promote trust.
- Rank using the current deterministic combination of subject relevance,
  category/intent freshness, bridge-computed original-source authority,
  completeness, and stable same-domain diversity penalty.
- Preserve publication-date parsing, publisher-local calendar semantics,
  target-date provenance, query-term tokenization, entity/domain authority hints,
  original-path rules, and stable tie-breaking.
- Provider/query order, provider display `source`, provider score/rank, and number
  of duplicated retrieval paths must not become overriding quality signals.
- Make bridge-computed `original_source` and any date-pinned provenance
  fail-closed: provider-authored values are overwritten before scoring; multi-
  provenance merge may OR only already validated bridge records.
- Keep `search_service.rank_search_evidence` and helper names needed by current
  assessment/tests as explicit Phase 7 wrappers/projections with exact legacy
  `SearchEvidence` fields, equality, bounds, and order.
- Update compat/facade call sites to use canonical ranking without duplicating
  scoring/dedupe logic. Shared pure date/source helpers may be exported for the
  later assessment extraction but must remain provider/runtime independent.
- Do not change evidence assessment thresholds/reasons, targeted follow-up,
  provider calls, cache, orchestration, telemetry, prompts, traces, or replies.

## Acceptance Criteria

- [x] Canonical ranking imports only stdlib, contracts, and pure policy/planner
  metadata; it has no forbidden execution/assessment/legacy dependencies.
- [x] Existing v1 ranking fixtures and independent old-oracle randomized cases
  match exact result order and every legacy evidence field.
- [x] Multi-provider/query provenance survives dedupe without provider-order
  quality bias; page verification remains separate and deterministic.
- [x] Provider-authored original/date/rank/provenance/page flags cannot improve
  ranking; bridge-owned post-boundary metadata still round-trips losslessly.
- [x] Relevance, current/live freshness, target-date handling, authority,
  completeness, tracking URL dedupe, domain diversity, and stable ties retain
  exact v1 behavior under the compatibility wrapper.
- [x] Canonical typed ranking uses intent/plan fields and does not parse private
  chat, recent context, prompts, OCR, user/group IDs, or provider responses.
- [x] Result/field/content/provenance bounds, invalid dates/URLs/containers, and
  adversarial object inputs fail safely without leaking through repr/log/admin/
  metrics/prompt/reply.
- [x] Focused canonical/legacy/ranking/privacy tests, large independent
  differential, full regression, evaluator, compile, diff, service restart,
  preflight/admin pass.

## Definition of Done

- Implementation and independent parity/security review are complete.
- Executable specs document canonical ranking, provenance merge, trust rules,
  stable ties, and Phase 7 wrapper removal.
- One ranking-only commit is recorded and the child is archived before
  assessment/follow-up extraction.

## Technical Approach

Move ranking helpers as a cohesive pure module. Convert v1 plan/evidence to typed
contracts at the compatibility boundary, rank canonically, then project back.
Use an independent pre-extraction oracle/frozen digest rather than comparing two
paths backed by the same new implementation.

## Decision (ADR-lite)

**Context**: Ranking is interleaved with assessment helpers and legacy evidence
fields, making provider-neutral quality changes risky.

**Decision**: Extract and freeze ranking behavior before changing assessment or
orchestration. Multi-provenance becomes first-class; provider arrival order
remains non-authoritative.

**Consequences**: Assessment can later consume shared pure evidence/date/source
facts. Temporary v1 projections remain until Phase 7.

## Out of Scope

- Changing ranking weights/heuristics, assessment sufficiency/conflict policy,
  provider scheduling, caches/circuits, prompts, traces, or reply wording.
- Adding learned/LLM reranking.
- Removing v1 compatibility exports before Phase 7.

## Technical Notes

- Authoritative plan: sections 5.4, 7, 13 Phase 3, sequence step 7.
- Preserve natural reply behavior by keeping final evidence order identical in
  the v1 path.
- Phase-entry floors: 863 tests and 15 evaluator categories.

## Verification Evidence

- Focused ranking/compatibility/privacy suite: `102 passed`.
- Full regression suite: `878 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Independent detached pre-extraction oracle source: commit `cee5b20`.
- Independent seeded 2,048-case digest:
  `d3c3259d715b9742413623c9b6fb1dc15901b0da6fdfcf064b89b01defbfb269`.
- Compile, diff check, Trellis task validation, and independent review passed.
- Service is active; `/health` passed after restart.
- Search preflight reports `3/3` provider roles ready, `2/2` credentials ready,
  and zero duplicate credential definitions. Admin readiness agrees.
- Runtime remains deliberately on v1 with canary disabled until the later
  orchestrator, resilience, evaluator expansion, and cutover phases complete.
