# Search v2 Phase 6b — Expand offline evaluator to 40+ quality categories

## Goal

Turn the current 15-category v1-oriented search evaluator into an authoritative,
privacy-safe v2 quality gate with at least 40 distinct meaningful categories. It
must measure comprehensive/fresh/accurate retrieval decisions, adaptive provider
stages, evidence sufficiency/conflicts, false-refusal behavior, privacy, and
natural Chinese output without any network, live key, or shadow cost.

## Requirements

- Evolve `qq_hermes_bridge/search_eval.py` and the synthetic fixture into a typed
  v2-first evaluator while preserving useful v1 parity checks. Use canonical
  policy/planner/ranking/assessment/orchestrator/runtime selector/rendering and
  natural reply cleanup; do not duplicate their production logic.
- Require at least 40 unique nonempty categories and unique case IDs. Categories
  must represent distinct behaviors/risks, not renamed duplicates or padding.
  Reject missing required dimensions, malformed cases, duplicate IDs/categories
  where uniqueness is expected, unknown schema fields/modes, and zero-assertion
  cases.
- Use a versioned bounded dataset schema with only synthetic text, `.example`
  public-style URLs, fixed date/time, fake provider scripts, and fixed enum
  expectations. Reject real public/provider domains, raw QQ/user/group IDs,
  credentials/env names, endpoints, tokens, prompt/chat dumps, or arbitrary code.
- Cover search/no-search intent and plan quality: subjective/local tasks, explicit
  search, current/latest, official/source requests, high-risk metrics, live event/
  schedule/matchup, exact date, imprecise date without fabrication, English/
  complementary variants, answer slots, CQ/mention/identifier privacy.
- Cover evidence ranking/assessment: freshness, target-date match/mismatch,
  answer-slot mismatch, source originality, one-vs-two independent sources,
  qualified current evidence, sufficient corroboration, stale/undated evidence,
  numeric/matchup conflicts, unrelated numbers, units/ranges/versions, verified-
  page-only influence, failed page ignored, and deterministic order reversal.
- Cover plan-level orchestration with scripted exact typed providers: Tavily early
  stop, conditional AnySearch, qualified corroboration, fallback-only SearXNG,
  partial success, provider/auth/rate/quota/transport/timeout failure, cache hit
  zero cost, circuit-open zero call, one targeted fetch, one follow-up, deadline/
  budget stop, exact stage call counts, stop reason, assessment, and Tavily median/
  p95 distribution.
- Cover runtime selection/render/output: default v1, explicit v2, allowlisted and
  nonallowlisted canary, invalid/unavailable fallback, no shadow; bounded typed
  evidence markers; artifact/provider/evidence-ID stripping; direct one-link trace,
  proactive no-link; natural concise qualified/insufficient/conflicting replies;
  false-refusal rejection when evidence is sufficient/qualified.
- Add required dimensions beyond the original seven, including typed intent/plan,
  assessment reason/missing/next action, orchestrator calls/stop/cost, selector,
  boundary rendering, privacy, natural output, trace policy, and false refusal.
  Every required dimension must have multiple cases and score `1.0` for completion.
- Evaluation must be deterministic under fixed clock/date and response order.
  Provider scripts must be pure in-memory exact `SearchResponse` records, bounded
  to plan limits, with no threads/network/files/env mutation other than reading the
  fixture itself.
- Output remains content-safe aggregate JSON: case/category counts, per-dimension
  totals/scores, overall, and failure case ID/dimension only. Never print user
  text, query, evidence, URL, provider payload, response body, or fixture content.
- CLI completion gate requires no failures, category_count >= 40, all required
  dimension scores `1.0`, and overall `1.0`. Keep an optional lower score flag
  only for local exploration; CI/task acceptance uses exact full score.
- Add tests that mutate fixture cases to prove the evaluator catches false
  freshness, missing assist/fallback, excess Tavily cost, unsafe query leakage,
  source spoofing, false refusal, visible AI/report artifacts, trace excess,
  duplicate/padded categories, and real-domain/identifier/credential data.

## Acceptance Criteria

- [x] Dataset contains at least 40 unique meaningful privacy-safe categories and
  unique IDs; schema validator rejects duplicates, padding, zero-assertion cases,
  real domains, identifiers, credentials, unknown modes/fields, and unbounded data.
- [x] Evaluator directly exercises canonical typed intent/planner/ranking/
  assessment/orchestrator/selector/rendering plus visible natural reply policy;
  no copied production decision logic or network path.
- [x] Required intent/plan/privacy/freshness/assessment/conflict/source/page/
  orchestrator/cost/selector/render/natural/trace/false-refusal dimensions each
  have multiple assertions and score exactly `1.0`.
- [x] Scripted orchestration cases assert exact role calls, call order, stop reason,
  assessment status/reason/missing/action, cache/circuit cost semantics, deadline,
  one follow-up/fetch, and Tavily median <=1/p95 <=2.
- [x] Sports/current cases include the original MSI-style failure pattern: explicit
  2026 final query, target-date evidence, unrelated prior match, short “today”
  semantics at policy boundary, qualified single-source answer, corroborated
  sufficient answer, conflict, and no false refusal when answer-slot evidence exists.
- [x] Natural output cases are concise Chinese, remove AI/report/citation artifacts,
  never expose provider/evidence IDs/internal boundaries, attach at most one
  validated direct trace only when policy permits, and reject screenshot/request-
  resend fallback when usable evidence exists.
- [x] Negative mutation tests prove every major dimension and schema/privacy gate
  can fail independently and reports only case ID/dimension.
- [x] CLI on the authoritative fixture reports >=40 categories, every dimension
  `1.0`, overall `1.0`, and zero failures.
- [x] Focused/full tests, compile, diff, Trellis, service restart, health, preflight,
  and admin pass with deployed v1/canary disabled and no external requests.

## Definition of Done

- Evaluator and dataset implementation plus independent quality/privacy review are
  complete.
- Specs document authoritative dimensions, schema/privacy gates, exact score bar,
  and mutation-test expectations.
- One evaluator-only commit is recorded and child archived before live canaries.

## Technical Approach

Add a strict schema parser that constructs bounded canonical typed cases. Reuse
one deterministic scripted provider/orchestrator harness and production rendering/
reply functions. Keep legacy compatibility assertions as separate optional fields
within cases. Aggregate assertions through one content-free checker. Build 45–55
categories so the >=40 floor has margin and each required dimension has depth.

## Decision (ADR-lite)

**Context**: The existing evaluator has 15 categories and mostly calls v1 wrappers;
it cannot prove the adaptive v2 runtime fixes the observed conservative no-result
behavior or stays within provider budgets.

**Decision**: Make a strict v2-first synthetic evaluator the pre-canary gate, with
meaningful categories, exact full-score completion, and mutation tests.

**Consequences**: Live canaries can focus on transport/operational structure rather
than rediscovering deterministic policy/ranking/output regressions; evaluator
changes themselves become reviewable and privacy-safe.

## Out of Scope

- Live external requests, real MSI/team claims, production canary selection,
  learned/LLM judging, vendor billing reconciliation, or default cutover.

## Technical Notes

- Authoritative plan: sections 10–13 evaluation/canary, Phase 4/6 exit floors.
- Likely owners: `search_eval.py`, `tests/fixtures/search_quality_eval.json`,
  evaluator/reply/orchestrator tests, README/specs.
- Phase-entry floor: 1113 tests, 15 categories, all prior dimensions 1.0.

## Verification Evidence

- Authoritative schema v2 CLI: `64 cases`, `64 categories`, `15/15` required
  dimensions at `1.0`, overall `1.0`, zero failures.
- Observed Tavily cost distribution: median `1`, p95 `2`.
- Focused evaluator/reply/schema/mutation suite: `50 passed`.
- Full regression suite: `1145 passed`.
- Independent review fixed a qualified-evidence false refusal that the original
  fixture incorrectly passed, distinct-case dimension depth, self-fulfilling
  conflict/source assertions, schema privacy/type/mode/timing/duplicate gaps,
  provider-absence circuit modeling, and unusable local `--min-score` behavior.
- Added meaningful categories for short `今天的呢`, unrelated numbers,
  equivalent units, version/range alignment, all-provider-empty, and
  unauthenticated assist skip. Qualified current evidence now requires a natural
  answer with `false_refusal=false`.
- Mutation tests cover schema/duplicates/padding/zero assertions/real domains/
  identifiers/credentials, freshness, assist/fallback/cost, source/conflict,
  false refusal, natural Chinese/artifacts/trace, and network/env mutation.
- Twenty authoritative runs completed in `0.866s` (~`43.3ms/run`) with stable
  output. Compile, diff check, Trellis validation, generated-cache cleanup,
  service restart/health, preflight `3/3` roles + `2/2` credentials + zero
  duplicates, admin readiness, deployed v1, and canary disabled passed.
