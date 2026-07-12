# Search v2 Phase 3d — Assessment and targeted follow-up extraction

## Goal

Extract evidence sufficiency, conflict detection, missing-dimension decisions,
and one targeted follow-up variant into pure `qq_hermes_bridge/search/assessment.py`
while preserving exact v1 outcomes. This creates the typed policy boundary the
v2 orchestrator needs to broaden search only when evidence is genuinely missing,
instead of either stopping too conservatively or fanning out every provider.

## Requirements

- Make `search/assessment.py` the canonical pure owner of evidence sufficiency,
  conservative numeric/matchup conflict detection, current/live freshness,
  target-date coverage, original/independent-source requirements, answer-slot
  strength, missing dimensions, next action, and targeted follow-up generation.
- Consume only typed `Evidence`, `EvidenceAssessment`, `RetrievalPlan`, and
  `QueryVariant`; do not inspect provider transports, caches, runtime globals,
  private chat/context, prompts, model output, user/group IDs, or raw responses.
- Use the already-resolved typed intent fields and canonical ranking/date/source
  helpers. Do not re-run search intent classification, subject memory, planning,
  provider selection, or broad raw-string heuristics that duplicate those layers.
- Produce fixed low-cardinality `status`, `reason`, `missing`, and `next_action`
  values. They must never contain queries, claims, URLs, domains, evidence text,
  provider bodies, credentials, identifiers, or exception text.
- Generate at most one bounded typed follow-up variant from explicit missing
  dimensions and the plan's sanitized subject/target date. Its purpose must be
  deterministic (`date`, `official`, `corroboration`, or
  `conflict_resolution`), duplicate existing variants must be rejected, and
  sufficient/qualified outcomes must never generate a follow-up.
- Preserve exact v1 assessment status/reason/counts and follow-up query behavior
  through explicit Phase 7 compatibility wrappers. Existing orchestration,
  provider calls, deadlines, page fetches, ranking, telemetry, replies, and
  proactive policy remain unchanged in this extraction phase.
- Fail closed on malformed typed inputs, hostile containers, invalid dates, and
  untrusted metadata. Only bridge-validated provenance/page verification and
  canonical original-source facts may influence assessment.
- Keep all outputs deterministic and bounded; provider role/name/score/rank,
  arrival order, duplicate retrieval-path count, and display source must not
  promote evidence quality.

## Acceptance Criteria

- [x] Canonical assessment imports only stdlib, typed contracts, and pure
  policy/planner/ranking helpers; it has no runtime/provider/cache/prompt/legacy
  service dependency.
- [x] Existing v1 assessment and follow-up fixtures plus an independent frozen
  pre-extraction oracle match exact status, reason, counts, and follow-up text.
- [x] Typed outcomes set exact `missing` and `next_action` values for no evidence,
  high-risk corroboration, stale/current evidence, target-date gaps, weak event
  matchups, numeric/matchup conflicts, qualified evidence, and sufficient evidence.
- [x] Follow-up creation consumes explicit missing dimensions, returns at most
  one unique bounded `QueryVariant`, and never reparses private chat/context or
  permits recursive follow-ups.
- [x] Current event evidence admits structurally strong date-pinned matchups and
  remains strict about material same-date matchup conflicts without confusing
  other match days, versions, years, ranges, units, or unrelated numbers.
- [x] Original-source and independent-domain requirements use bridge-computed
  facts only; provider labels, scores, ranks, or forged trust metadata cannot
  turn insufficient evidence into sufficient evidence.
- [x] Invalid/hostile inputs fail safely, output enums/counts are bounded, and
  repr/log/admin/metrics/prompt/reply surfaces reveal no sensitive content.
- [x] Focused canonical/legacy/privacy tests, independent differential, full
  regression, evaluator, compile, diff, service restart, preflight, and admin
  readiness pass.

## Definition of Done

- Implementation and independent parity/security review are complete.
- Executable specs document canonical assessment, explicit missing dimensions,
  next-action rules, follow-up uniqueness, and Phase 7 wrapper deletion.
- One assessment-only commit is recorded and this child is archived before the
  plan-level v2 orchestrator begins.

## Technical Approach

Move the cohesive assessment helpers from `search_service.py` into a pure typed
module. Reuse canonical ranking primitives for relevance, dates, site identity,
and original-source decisions. Convert v1 plans/evidence at the compatibility
boundary, assess canonically, then project the result and optional follow-up back
to exact v1 types/text. Freeze an independent pre-extraction assessment oracle
before replacing the monolith.

## Decision (ADR-lite)

**Context**: The legacy assessment currently computes useful quality gates, but
its five-field v1 result loses the missing dimension and next action. Compatibility
then reconstructs those decisions indirectly from the reason string.

**Decision**: Make the typed assessment authoritative. Status/reason/count parity
is frozen first, while `missing` and `next_action` become first-class outputs and
targeted follow-up consumes those outputs directly.

**Consequences**: The later orchestrator can adaptively choose AnySearch,
SearXNG, fetch, or one follow-up without repeating assessment heuristics. The v1
wrapper remains temporarily and is deleted at Phase 7 cutover.

## Out of Scope

- Changing thresholds, ranking weights, provider scheduling, budgets, cache or
  circuit behavior, page-fetch policy, final reply wording, or proactive speech.
- Adding LLM-based claim extraction, reranking, summarization, or generated
  provider answers.
- Starting v2 orchestration or removing v1 compatibility in this task.

## Technical Notes

- Authoritative plan: sections 5.5, 6 stages 2–5, 7, 13 Phase 3, sequence step 7.
- Likely owners: `search_service.py`, `search/assessment.py`, `search/compat.py`,
  typed contracts, focused assessment tests, README, and backend specs.
- Phase-entry floors: 878 tests and 15 evaluator categories.
- `TAVILY_API` and canonical `ANYSEARCH_API_KEY` each have one non-empty local
  definition; values must never be printed, persisted, or included in fixtures.

## Verification Evidence

- Focused canonical/legacy/v2 assessment suite: `115 passed`.
- Full regression suite: `906 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Independent detached pre-extraction oracle source:
  `957946b64cbb9717fb0fabcf374d3446f9f1d5bd`.
- Independent fixed 2,048-case digest:
  `302e6febbce7939de6cba2ce34ac37204ec9f62de8eb9c24e702d6d59e27d251`.
- Compile, diff check, Trellis validation, and independent security/parity review
  passed after ten checker-found defects were fixed.
- Service is active and `/health` passed after restart.
- Preflight reports `3/3` roles ready, `2/2` credentials ready, zero duplicate
  definitions, v1 selected, and canary disabled; admin reports all roles ready.
- Named Phase 7-only compatibility behavior is isolated to the v1 seam:
  date-less event=today, historical nonempty zero-relevance assessment, and the
  old absence of an explicit-source answer-slot gate.
