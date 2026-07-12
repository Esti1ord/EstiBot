# Search v2 Phase 3a — Subject and intent policy extraction

## Goal

Extract search/no-search decision policy, privacy sanitization, typed intent
classification, exact date resolution, elliptical follow-up detection, and
short-lived subject memory into pure `qq_hermes_bridge/search/policy.py` while
preserving exact v1 decisions and runtime behavior.

## Requirements

- Make `search/policy.py` the canonical pure policy module with no runtime,
  provider transport, cache, ranking, assessment, prompt, or model dependency.
- Provide a typed intent entry point that returns `SearchIntent` with action,
  fixed reason, sanitized subject, volatility, risk, answer slot, source-request
  flag, timezone name, and exact target date/date range when safely resolvable.
- Preserve existing decision precedence: local/transform before explicit search;
  explicit high-risk metrics remain strict; subjective stays local; high-risk,
  event, current, volatile, external-fact, stable, and no-signal outcomes retain
  exact v1 action/reason/query behavior.
- Resolve explicit calendar dates and exact today/tomorrow/yesterday-style
  relative days once using an injected operational date/timezone. Do not rewrite
  imprecise “next week/last year” expressions as today.
- Classify answer slots (`event_matchup`, `metric`, `announcement`, `version`,
  `source`, `general`) and volatility/risk deterministically without inspecting
  provider results or chat history.
- Keep query sanitization privacy behavior byte-equivalent: remove CQ codes,
  mentions, labeled/private IDs and controls while preserving plausible compact
  dates and email addresses; scan a bounded raw turn before the 200-character
  outbound subject limit so long private prefixes cannot erase later signals.
- Move elliptical follow-up recognition and bounded `SearchSubjectMemory` into
  the canonical module. Preserve TTL, maximum-entry eviction, scalar group/user
  isolation, sanitized-only storage, same-user/group inheritance, date suffix,
  time-of-day suffix, and non-search continuity clearing.
- `search_service.decide_search`, `sanitize_search_query`,
  `is_elliptical_search_followup`, and `SearchSubjectMemory` remain explicit
  Phase 7 compatibility exports/wrappers and preserve monkeypatch/type behavior
  needed by current callers.
- Update the v1-to-v2 intent adapter/facade to consume canonical typed policy
  rather than independently inferring volatility/risk/answer slot from reasons.
- Do not change query expansion, query count, provider calls/order, cache,
  ranking, assessment, follow-up execution, telemetry, prompts, or visible replies.

## Acceptance Criteria

- [x] Canonical policy returns frozen typed intents and imports no runtime,
  provider, ranking, assessment, cache, prompt, or legacy search-service module.
- [x] Every existing decision fixture and adversarial precedence case is exactly
  equal through canonical and legacy entry points.
- [x] Timezone/date/risk/volatility/answer-slot/source semantics are resolved
  once and covered for event, metric, announcement, version, source, stable,
  exact-relative, explicit-date, invalid, subjective, and no-search cases.
- [x] Imprecise relative dates remain unresolved; host-local date/time cannot
  override an injected operational date/timezone.
- [x] Sanitization and long-prefix behavior remain byte-equivalent and leak no
  CQ/mention/private identifier into intent subject or subject memory.
- [x] Subject memory preserves all TTL/bound/isolation/clearing/inheritance
  contracts and root facade late-binding compatibility.
- [x] Planner/provider call counts, request shapes, assessments, prompts, and
  visible replies remain unchanged under the v1 orchestrator.
- [x] Focused canonical/legacy/direct-policy tests, full regression, evaluator,
  compile, diff, service restart, preflight/admin pass.

## Definition of Done

- Implementation and independent parity/privacy review are complete.
- Executable specs document the typed policy and compatibility removal.
- One intent-policy-only commit is recorded and the child task is archived
  before planner/query-purpose extraction.

## Technical Approach

Move marker tables, sanitization, decision precedence, typed classification, and
subject memory into the pure module. Keep small compatibility constructors in
`search_service.py`. Inject `today`/timezone instead of calling host-local time
inside deterministic policy tests. Preserve raw-turn and outbound-query bounds as
separate stages.

## Decision (ADR-lite)

**Context**: v1 repeatedly infers search semantics from raw text across decision,
planning, facade adaptation, and assessment.

**Decision**: Make typed `SearchIntent` the single policy result and let legacy
`SearchDecision` be a temporary projection of it.

**Consequences**: Planner extraction can consume explicit risk/date/answer-slot
fields. Temporary v1 wrappers remain until Phase 7 but classification logic has
one canonical owner.

## Out of Scope

- Query expansion/purpose planning, ranking, evidence assessment, or targeted
  follow-up policy (later Phase 3 subtasks).
- Changing provider orchestration, budgets, caches, circuits, prompts, or replies.
- Statistical/LLM intent classification; policy remains deterministic.

## Technical Notes

- Authoritative plan: sections 5.1, 13 Phase 3, and sequence step 5.
- Preserve natural QQ reply behavior by making this extraction invisible to
  final generation/output.
- Phase-entry floors: 769 tests and 15 evaluator categories.

## Verification Evidence

- Independent review fixed hyphen date false positives/false negatives, added
  exact English relative days, prevented duplicate facade classification, and
  sanitized explicit-source detection against CQ/private metadata.
- Focused policy/compat/facade/memory tests: 166 passed.
- Randomized canonical-v1 differential: 5,000 action/reason/query and sanitizer
  cases matched; policy-first and legacy-first import orders passed.
- Full regression: 830 passed (phase-entry floor: 769).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Compile, `git diff --check`, task validation, service restart, `/health`, safe
  preflight, and safe admin passed; three roles are ready, v1 remains selected,
  canary remains disabled.
