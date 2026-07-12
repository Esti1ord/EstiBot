# Search v2 Phase 3b — Planner and query-purpose extraction

## Goal

Extract deterministic intent-to-plan and query-expansion logic into pure
`qq_hermes_bridge/search/planner.py`, producing typed `RetrievalPlan`,
`QueryVariant`, purpose, and budget contracts while preserving exact v1 query
text/order/count and provider behavior.

## Requirements

- Make `search/planner.py` the canonical pure planner with no runtime, provider
  transport, cache, ranking, assessment, prompt, model, or legacy service import.
- Consume a canonical `SearchIntent`; do not re-run raw search decision, risk,
  answer-slot, source, timezone, or date classification.
- Produce a frozen `RetrievalPlan` with opaque local plan ID, at most four unique
  sanitized variants, explicit query purpose, language, target date, optional
  validated preferred domains, one follow-up limit, and bounded
  `RetrievalBudget`.
- Preserve v1 base/date/official/disambiguation/metric-methodology/English
  expansion text, order, category, max-result/candidate/timeout bounds, compact
  date/email privacy, Latin entity rules, and deterministic deduplication.
- Assign fixed purposes (`primary`, `date`, `official`, `corroboration`,
  `conflict_resolution`) based on why each variant exists; purpose must never be
  inferred later from array position or query text.
- Use `SearchIntent.target_date/date_range` as the canonical date source. A
  date-less v2 event intent must not silently become today.
- Preserve the exact current v1 date-less event expansion behind one explicit
  Phase 7 compatibility option used only by the `search_service.build_search_plan`
  wrapper, so production call counts/query strings remain unchanged during
  extraction.
- Keep `search_service.build_search_plan` and plan helper names required by
  existing callers as explicit Phase 7 projections/wrappers with identical
  `SearchPlan` fields and equality behavior.
- Update v1/v2 adapters/facade to use canonical plan/variant/purpose/budget
  conversions without duplicating expansion logic.
- Do not change provider invocation, tiering, cache, deadlines in execution,
  ranking, assessment, targeted follow-up, telemetry, prompts, or replies.

## Acceptance Criteria

- [x] Canonical planner imports only stdlib, contracts, and pure policy helpers;
  it has no forbidden runtime/transport/execution dependencies.
- [x] Every existing v1 plan fixture has exact canonical-compat parity for
  decision, queries, order, count, category, bounds, budget, and sanitization.
- [x] Typed variants carry correct stable purpose/language/target-date metadata
  for base, date, official, disambiguation, metric, English, range, and no-search
  intents without leaking raw private context.
- [x] v2 date-less event planning adds no fabricated date; only the explicit v1
  compatibility projection retains current date fallback until Phase 7.
- [x] Budgets and variants are bounded under invalid/NaN/infinite/oversized input;
  plan IDs remain repr/log/admin/metrics/prompt invisible.
- [x] No planner path inspects provider results, recent chat, profiles, OCR,
  prompts, event dictionaries, or runtime globals.
- [x] Provider call counts/request shapes, ranking, assessment, prompts, and
  visible replies remain unchanged under v1.
- [x] Focused canonical/legacy/planner/privacy tests, randomized parity, full
  regression, evaluator, compile, diff, service restart, preflight/admin pass.

## Definition of Done

- Implementation and independent parity/privacy review are complete.
- Executable specs document query purposes, budgets, v1 date fallback ownership,
  and Phase 7 removal.
- One planner-only commit is recorded and the child is archived before ranking
  extraction.

## Technical Approach

Move expansion helpers and bounds into a pure planner that emits v2 contracts.
Provide a lossless `RetrievalPlan -> SearchPlan` projection for v1. Keep any
legacy-only behavior as a named option at the compatibility boundary, not hidden
inside canonical defaults. Generate plan IDs through an injectable factory for
deterministic tests.

## Decision (ADR-lite)

**Context**: v1 query strings are positional tuples with implicit reasons, and
date semantics are reparsed downstream.

**Decision**: Make each query a typed `QueryVariant` with an explicit purpose and
carry the policy-resolved date/budget in one `RetrievalPlan`.

**Consequences**: v2 orchestration can select only the next useful query instead
of dispatching all strings. A named v1 compatibility fallback remains until
cutover to preserve current production behavior during extraction.

## Out of Scope

- Provider scheduling/early stop, ranking, assessment, targeted follow-up,
  caching/circuits, metrics, prompt, or reply changes.
- Enabling v2 execution or changing selector defaults.
- Removing v1 plan projections before Phase 7.

## Technical Notes

- Authoritative plan: sections 5.2, 5.3, 13 Phase 3, sequence step 6.
- Query/domain constraints must be policy-generated and validated; arbitrary user
  text never becomes a provider domain allowlist.
- Phase-entry floors: 830 tests and 15 evaluator categories.

## Verification Evidence

- Independent review replaced same-source parity with a git-HEAD pre-extraction
  oracle, fixed historical substring/imprecise/month-day query drift, and moved
  planning dictionaries into content-free `SearchIntent.planning_facets`.
- Arbitrary valid legacy plan queries/order/category/bounds now round-trip; exact
  canonical query matches copy purpose metadata and unmatched custom queries use
  a fixed `primary` fallback without positional/text guessing.
- Preferred-domain, plan-ID, invalid-container, and non-finite integer/budget
  boundaries fail safely and remain repr/content safe.
- Focused planner/policy/compat/facade tests: 181 passed.
- Independent old-implementation differential: 50,000/50,000 random valid cases;
  frozen summary regression: 5,000 combinations.
- Full regression: 863 passed (phase-entry floor: 830).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Compile, `git diff --check`, task validation, service restart, `/health`, safe
  preflight, and safe admin passed; three roles are ready, v1 remains selected,
  canary remains disabled.
