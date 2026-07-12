# Search v2 Phase 4 — Plan-level orchestrator

## Goal

Implement the bounded Search Runtime v2 plan-level state machine that starts
with Tavily, stops early on sufficient evidence, invokes authenticated AnySearch
only for explicit evidence gaps or primary failure, uses loopback SearXNG only as
fallback, selectively verifies pages, and performs at most one targeted
follow-up. Keep production selection on v1 until later runtime/canary phases.

## Requirements

- Add a focused `qq_hermes_bridge/search/orchestrator.py` owning plan execution,
  deadline/budget accounting, stage transitions, provider selection, canonical
  provenance attachment, ranking/reassessment, targeted fetch selection, one
  follow-up, final response, and content-free execution summary.
- Accept typed `RetrievalPlan`, canonical primary/assist/fallback providers, an
  optional typed page-verification callback, injected operational date, and an
  injected monotonic clock. Do not inspect chat history, prompts, model output,
  runtime globals, Hermes/tools/skills/processes, user/group IDs, or secrets.
- Start with exactly one best primary variant. Do not fan every query out to all
  providers. Tavily receives another variant only when an explicit missing
  dimension/query purpose can resolve the gap and its request budget remains.
- Invoke AnySearch conditionally when Tavily is unavailable/empty, evidence is
  insufficient, a high-risk/source request needs original or independent
  corroboration, domain diversity is inadequate, or qualified live evidence can
  still be corroborated within policy. Use one targeted assist call by default;
  allow a second only for conflict/high-risk policy and never beyond the plan.
- Invoke SearXNG only after active external routes are unavailable/empty or an
  explicit unresolved breadth/fallback condition remains. Provider role is a
  routing fact, never an authority/ranking bonus.
- Fetch pages only when target date, original-source verification, exact scope,
  answer-slot alignment, or a conflict can plausibly be resolved by page text.
  Select only bounded top canonical candidates and pass the shared absolute
  deadline; a failed/late fetch preserves existing evidence.
- Generate and dispatch at most one canonical typed follow-up from the current
  assessment's explicit `missing` fields. Select an eligible provider and consume
  its call budget before dispatch. Reassess once; never recurse or repeat an
  exhausted action/purpose.
- Consume every provider/fetch/follow-up budget token before dispatch and pass
  only the remaining bounded timeout to that call. Deadline exhaustion, provider
  failure, unchanged assessment, duplicate variant, and exhausted purpose must
  terminate deterministically without leaving worker threads.
- Attach bridge-computed immutable provenance to each admitted provider result:
  role, provider key, variant ID/purpose, rank/score, retrieval time,
  date/domain-constraint booleans, and cache state. Discard provider-authored
  trust flags before ranking; keep page verification separate.
- Aggregate and canonical-rank all usable evidence after every stage, retaining
  multi-route provenance. Final evidence and counts obey plan bounds. No failed
  response, raw score, provider order, or duplicate path promotes quality.
- Emit only fixed enum transitions and `SearchExecutionSummary` counts/outcomes/
  Tavily basic-credit-equivalent attempts/stop reason. Never emit or retain query
  text, URLs, evidence, endpoint, credential names/values, provider bodies,
  plan IDs, caller identifiers, or exception text in telemetry/admin/repr.
- V2 initially has no reusable response cache. Provider-level cache, circuits,
  and cross-caller coalescing are Phase 5; this task must expose clean provider
  call boundaries for them without depending on the v1 combined cache.
- Preserve the v1 facade, v1 default, bridge namespace monkeypatch behavior,
  replies, prompt formatting, admin shape, and existing tests. This task may add
  an explicit availability seam for later selection but must not route production
  traffic to v2 or enable canaries.

## Acceptance Criteria

- [x] Orchestrator imports only stdlib, typed contracts, pure policy/planner/
  ranking/assessment, and provider protocol; no runtime, prompt, legacy service,
  config-global, cache, Hermes/tool/skill/subprocess, or session-state dependency.
- [x] Deterministic transition tests cover primary sufficient early stop;
  conditional assist; qualified live corroboration; fallback-only behavior;
  targeted fetch; one follow-up; conflict/high-risk paths; and terminal failure.
- [x] Full provider fault matrix covers missing/disabled providers, empty results,
  auth/rate/quota/transport/timeout/internal failures, malformed responses,
  thrown exceptions, partial usable evidence, and late calls without leaking
  details or losing good evidence.
- [x] Every transition consumes call/fetch/follow-up budget before dispatch;
  exact call counts and remaining timeout assertions prove no overrun, retry loop,
  duplicate purpose, recursive follow-up, or call after deadline.
- [x] Provenance is bridge-computed, role-correct, immutable, multi-route, and
  separate from page verification; forged provider metadata cannot promote
  ranking or assessment.
- [x] Provider/query arrival order and response reversal produce identical final
  evidence, assessment, stop reason, and content-free transition history.
- [x] Offline fixture distribution makes Tavily basic-credit-equivalent median
  and p95 directly measurable, with target assertions `median <= 1` and `p95 <= 2`
  for the Phase 4 scenario matrix.
- [x] Hostile typed plans/providers/fetchers/clocks fail closed; all bounds,
  enum/repr/privacy/import-purity checks pass.
- [x] Existing v1 behavior remains exact and production preflight/admin still
  reports v1 selected with canary disabled.
- [x] Focused tests, full regression, evaluator, compile, diff, service restart,
  health, credential/provider preflight, and admin readiness pass.

## Definition of Done

- Implementation and independent state-machine/security review are complete.
- Executable specs document transition policy, budget-before-dispatch, provenance
  attachment, fixed telemetry, and Phase 5 cache/circuit ownership.
- One orchestrator-only commit is recorded and this child is archived before
  provider caches/circuits begin.

## Technical Approach

Use a synchronous injected orchestration core because current provider adapters
are synchronous; later `SearchRuntime` executes the whole bounded core off the
event loop. Represent transitions with fixed enums and keep evidence-bearing
state private/repr-suppressed. After each successful stage, attach provenance,
merge/rank canonically, assess, and choose the next permitted action from typed
missing dimensions plus route/budget state. Use recorded providers/fetchers in a
large deterministic matrix; do not incur live shadow cost.

## Decision (ADR-lite)

**Context**: v1 fans primary and assist per query before plan-level assessment,
which spends calls even when the first Tavily response already answers the user.
Conversely, conservative stopping can return no answer when a targeted second
route would resolve a known gap.

**Decision**: Use an explicit bounded state machine. Assessment identifies the
gap; orchestration decides which unexhausted route/action can resolve it. Provider
roles affect routing only, while ranking/assessment remain provider-neutral.

**Consequences**: Normal searches usually cost one Tavily basic request, while
freshness, source, conflict, and failure cases receive targeted extra breadth.
The new core stays opt-in and cacheless until resilience and canary phases prove
it safe.

## Out of Scope

- Enabling v2 in production, canary routing, final `SearchRuntime` ownership,
  prompt/reply changes, or v1/compat deletion.
- Reusable provider caches, TTL policy, circuits/backoff, half-open recovery,
  authentication rotation handling beyond provider error propagation, or
  cross-caller request coalescing.
- Expanding the evaluator to 40 categories; that remains the dedicated Phase 6
  quality/canary milestone, while this task adds deterministic state fixtures.

## Technical Notes

- Authoritative plan: sections 5.5–8, 10–13 Phase 4, sequence step 8.
- Likely owners: `search/orchestrator.py`, typed contracts, provider protocol,
  runtime availability seam, focused orchestration tests, README, and specs.
- Phase-entry floors: 906 tests and 15 evaluator categories.
- Production must remain `WEB_SEARCH_ORCHESTRATOR=v1`, canary disabled.
- `TAVILY_API` and canonical `ANYSEARCH_API_KEY` each have one non-empty local
  definition; values must never be printed or persisted.

## Verification Evidence

- Final orchestrator focused suite: `65 passed`.
- Related search combination after final cost fix: `146 passed`.
- Full regression suite: `971 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Named 40-scenario stage/fault cost matrix verifies each actual call first;
  Tavily basic-credit-equivalent median is `1`, p95 is `2`.
- Independent review fixed deadline/cost races, role-purpose reuse, fallback
  breadth, unsafe URL admission, false date/domain provenance, timeout outcome,
  hostile response subclasses, wasteful original-source fetch, and weak cost
  fixtures; final audit also restored exact pre-HTTP zero/actual-dispatch one
  Tavily accounting from canonical provider summaries.
- Compile, tracked/untracked diff checks, Trellis validation, import/repr/privacy,
  and generated-cache cleanup passed.
- Final post-fix orchestrator rerun is `65 passed`; service restarted active and
  `/health` returned `ok` on the final worktree.
- Preflight reports `3/3` roles ready, `2/2` credentials ready, zero duplicate
  definitions, v1 selected, and canary disabled; admin reports all roles ready.
