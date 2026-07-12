# Web Search Architecture Refactor Plan

- Status: implemented; migration history below is retained for audit
- Date: 2026-07-12
- Owner: qq-hermes bridge
- Implementation style: incremental strangler migration

The final Phase 7 state is now authoritative: Search Runtime v2 is the only
in-process search engine, former provider/service/conversion modules and selector
storage are deleted, and rollback uses the versioned previous artifact/config.
Earlier sections describe the historical migration sequence, not selectable
current behavior.

## 1. Objective

Refactor web search into a modular, plan-level retrieval system that is more
accurate, fresher, cheaper, easier to test, and easier to extend while preserving
the existing security and natural-reply contracts.

The intended production policy remains:

- Tavily is the main AI-oriented retrieval source.
- AnySearch provides bounded corroboration and supplementary recall.
- Local SearXNG is a no-key fallback when external active sources cannot provide
  usable evidence.
- qq-hermes owns the complete pipeline; Hermes, model tools, and external skills
  are not part of search execution.

## 2. Current-state summary

The current implementation is functional and well tested, but its abstractions
have grown around successive fixes:

- `search_service.py`: 1,806 lines and many unrelated responsibilities.
- `search_provider.py`: 954 lines covering three protocols, normalization,
  endpoint security, factory construction, and route status.
- query execution owns provider tiering indirectly, causing each of up to four
  query variants to invoke Tavily and AnySearch before plan-level assessment;
- a single combined-response cache uses one TTL for live and stable topics;
- provider capabilities, query purpose, evidence provenance, and next-action
  assessment are not first-class domain objects;
- `runtime.py` still assembles search globals, orchestration, prompt context,
  metrics, and admin output.

Detailed evidence is recorded in the Trellis research note
`research/current-search-architecture-audit.md` for this planning task.

The current migration seams are concrete rather than conceptual:

| Concern | Current owner / contract |
|---|---|
| Environment normalization | `qq_hermes_bridge.search_config.load_search_config()` |
| Provider construction and route health | `qq_hermes_bridge.search_provider.build_search_provider()` and `search_provider_route_status()` |
| Per-query primary/assist/fallback fan-out | `qq_hermes_bridge.search_service.TieredSearchProvider.search()` |
| Four-query fan-out and unified ranking | `qq_hermes_bridge.search_service.execute_search_plan()` |
| Fetch, assessment, and one follow-up | `qq_hermes_bridge.search_service.execute_verified_search_plan()` |
| Combined response cache/coalescing | `qq_hermes_bridge.search_service.SearchService.search()` |
| SSRF-safe page verification | `qq_hermes_bridge.page_fetch.SafePageFetcher` and `fetch_top_pages()` |
| Visible natural reply/trace cleanup | `qq_hermes_bridge.search_reply.render_natural_search_reply()` |
| Runtime assembly and prompt boundary | `qq_hermes_bridge.runtime.orchestrate_search()` |
| Admin compatibility fields | `qq_hermes_bridge.runtime.admin_state()` (`secondary` and `assist`) |

The root `bridge.py` compatibility entry point executes `runtime.py` in the same
module namespace. The migration must preserve `bridge:app`, repository-root
`BASE_DIR` resolution, and monkeypatchable runtime globals until callers and tests
are deliberately migrated to the facade seam.

### 2.1 Options considered

| Approach | Benefits | Costs / risks | Decision |
|---|---|---|---|
| Keep patching current modules | Lowest immediate change and no migration seam | Preserves per-query provider fan-out, combined caching, and growing mixed-responsibility modules | Reject as the long-term architecture |
| One-shot rewrite | Clean target shape with no temporary adapters | High regression risk across endpoint security, SSRF, credential discard, evidence gates, prompt boundaries, natural replies, and runtime compatibility | Reject |
| Strangler-style v2 beside v1 | Small reversible steps, measurable call-count changes, and a startup rollback path | Temporary adapters and a longer migration | Select |

The selected approach permits compatibility code only when its owner and removal
phase are explicit. It does not permit v1 and v2 to issue live external searches
for every production turn merely to compare them.

## 3. Design principles

1. **Intent before query strings.** Parse what must be answered before creating
   provider requests.
2. **One objective, one budget owner.** A plan-level orchestrator controls calls,
   deadlines, credits, fetching, follow-ups, and stop conditions.
3. **Stop as soon as evidence is sufficient.** Do not pay for assist/fallback
   merely because a query variant exists.
4. **Provider capabilities stay behind adapters.** Policy describes intent;
   adapters compile it into Tavily/AnySearch/SearXNG requests.
5. **Provenance is immutable and internal.** Ranking and assessment may use it;
   prompts, logs, admin, and user replies may not expose it.
6. **Assessment must explain the next action.** Missing target date, original
   source, independent corroboration, or answer slot should be explicit.
7. **Freshness and cost are policy inputs.** Cache TTL and provider stages depend
   on intent volatility and risk.
8. **Security contracts are migrated, not reinvented.** Endpoint pinning, SSRF
   checks, credential discard, bounded evidence, and natural replies remain hard
   gates.
9. **v1 remains available until v2 proves parity.** Every phase has a rollback
   switch and measurable exit criteria.

## 4. Target architecture

```mermaid
flowchart TD
    Turn[Current user turn] --> Resolve[Follow-up subject resolver]
    Resolve --> Intent[Search intent parser]
    Intent --> Plan[Plan builder + budget policy]
    Plan --> Orchestrator[Plan-level orchestrator]

    Orchestrator --> T[Tavily primary request]
    T --> Normalize[Normalize + admit + dedupe + rank]
    Normalize --> Assess[Coverage and evidence assessment]
    Assess -->|stop| Finalize[Finalize bounded evidence]
    Assess -->|assist| A[AnySearch targeted request]
    Assess -->|fallback| S[SearXNG targeted fallback]
    Assess -->|fetch| Fetch[Bounded page verification]
    Assess -->|targeted follow-up| Followup[One provider-selected follow-up]
    A --> Normalize
    S --> Normalize
    Fetch --> Normalize
    Followup --> Normalize
    Assess -->|budget exhausted / no permitted action| Uncertain[Qualified or uncertain outcome]
    Uncertain --> Finalize
    Finalize --> Prompt[Bounded evidence context]
    Prompt --> Reply[Natural reply policy]

    Cache[(Per-provider intent-aware cache)] --> Orchestrator
    Orchestrator --> SafeMetrics[Low-cardinality stage metrics]
```

### 4.1 Proposed package layout

```text
qq_hermes_bridge/search/
├── __init__.py
├── contracts.py       # Intent, plan, budget, evidence, provenance, assessment
├── policy.py          # search decision, risk/volatility, follow-up resolution
├── planner.py         # intent -> query variants and provider stages
├── orchestrator.py    # plan-level staged execution and stopping
├── ranking.py         # dedupe, relevance, freshness, authority, diversity
├── assessment.py      # sufficiency, conflicts, missing dimensions, next action
├── cache.py           # per-provider TTL cache and request coalescing
├── runtime.py         # SearchRuntime facade used by bridge runtime.py
├── observability.py   # safe stage/result summaries
├── providers/
│   ├── base.py
│   ├── tavily.py
│   ├── anysearch.py
│   └── searxng.py
├── page_fetch.py      # moved after parity, initially reused
└── reply.py           # moved after parity, initially reused
```

Temporary compatibility imports are allowed only during migration and must have
an explicit removal phase. The final state should not keep forwarding modules
solely for historical tests.

## 5. Core contracts

The exact field names may change during implementation, but the following
semantics should be preserved.

### 5.1 Search intent

```python
@dataclass(frozen=True)
class SearchIntent:
    action: Literal["answer", "search", "clarify"]
    reason: str
    subject: str
    volatility: Literal["stable", "current", "live"]
    risk: Literal["ordinary", "external_fact", "high_risk_metric"]
    answer_slot: Literal[
        "general", "event_matchup", "metric", "announcement", "version", "source"
    ]
    target_date: date | None = None
    date_range: tuple[date, date] | None = None
    source_requested: bool = False
```

This replaces repeated downstream inference from raw query text.
Relative dates are resolved once using the bridge's configured operational
timezone (currently Asia/Shanghai), and the resolved date/range is carried through
the plan rather than reparsed against provider or host-local time.

### 5.2 Query variant

```python
@dataclass(frozen=True)
class QueryVariant:
    text: str
    purpose: Literal[
        "primary", "date", "official", "corroboration", "conflict_resolution"
    ]
    language: str
    target_date: date | None = None
    preferred_domains: tuple[str, ...] = ()
```

Each query exists for a recorded reason. Providers may compile target dates,
topics, and domain constraints into native request fields rather than appending
all semantics to text.
Domain constraints are policy-generated and URL-validated; arbitrary user text is
not copied into a provider allowlist.

### 5.3 Retrieval plan and budget

```python
@dataclass(frozen=True)
class RetrievalPlan:
    plan_id: str
    intent: SearchIntent
    variants: tuple[QueryVariant, ...]
    budget: "RetrievalBudget"
    max_followups: int = 1
```

`plan_id` is a process-local opaque correlation value and is not logged or exposed
to prompts/admin. Variants remain bounded to four, but the orchestrator initially
dispatches only the one selected for the current action rather than all four.

```python
@dataclass(frozen=True)
class RetrievalBudget:
    total_seconds: float
    tavily_basic_request_limit: int
    anysearch_call_limit: int
    searxng_call_limit: int
    page_fetch_limit: int
    max_candidates: int
    max_prompt_evidence: int
```

Initial recommended defaults:

| Intent | Tavily | AnySearch | SearXNG | Page fetch | Cache TTL |
|---|---:|---:|---:|---:|---:|
| Stable external fact | 1 basic call | 0–1 | fallback only | 0–1 | 30–60 min |
| Current news/version | 1–2 basic calls | 0–1 | fallback only | 1–2 | 3–5 min |
| Live event/schedule | 1–2 basic calls | 1 if needed | fallback only | 1–2 | 30–90 sec |
| High-risk exact metric | 1–2 basic calls | 1–2 corroboration | fallback if needed | 2–3 | 5–15 min |

Budgets must be configuration-driven and bounded. Tavily `advanced` and automatic
depth selection remain off unless a later cost policy explicitly enables them.
Tavily's [Credits & Pricing documentation](https://docs.tavily.com/documentation/api-credits)
currently states one API credit per `basic` Search request and two per `advanced`
request. The bridge should therefore reserve one local credit-equivalent before
each basic attempt and never start an attempt that exceeds the plan limit.
This is a conservative request budget, not vendor billing telemetry: the current
Search response does not expose authoritative per-request billed usage. Actual
account consumption must be reconciled from Tavily's account usage surface.

### 5.4 Evidence provenance

```python
@dataclass(frozen=True, repr=False)
class EvidenceProvenance:
    provider_key: str
    role: Literal["primary", "assist", "fallback"]
    query_variant_id: str
    query_purpose: str
    provider_rank: int
    provider_score: float | None
    retrieved_at: datetime
    date_constraint_applied: bool
    domain_constraint_applied: bool
    cached: bool
```

Provenance must be computed/validated by the bridge. Provider-supplied internal
flags are overwritten. `repr=False` is necessary but not sufficient: serializers,
admin views, metrics, logs, and prompt renderers must also use allowlists.
An evidence item owns a tuple of provenance records so deduplication can retain
independent retrieval paths without inventing a single winning provider. Page
verification status belongs to a separate bridge-computed verification record;
it must not overwrite retrieval provenance.

### 5.5 Evidence assessment

```python
@dataclass(frozen=True)
class EvidenceAssessment:
    status: Literal["sufficient", "qualified", "insufficient", "conflicting"]
    reason: str
    missing: frozenset[Literal[
        "answer_slot", "target_date", "original_source", "independent_source",
        "freshness", "claim_alignment"
    ]]
    next_action: Literal[
        "stop", "assist", "fallback", "fetch", "targeted_followup", "reply_uncertain"
    ]
```

The orchestrator follows `next_action` only when budget and policy permit it.
`reason`, `missing`, and `next_action` are fixed enums in production even if the
illustrative dataclass uses `str`; they must never contain a claim, query, domain,
or provider response text.

## 6. Plan-level provider policy

### Stage 1: Tavily primary

- Start with one high-quality query variant, not every possible expansion.
- Use native `topic`, date, and domain capabilities where applicable.
- Request only result evidence; no generated answer/raw content/images.
- Assess answer-slot coverage immediately.

### Stage 2: AnySearch assist

Invoke only when at least one of these is true:

- Tavily evidence is insufficient or lacks the requested answer slot;
- high-risk or disputed claims require independent corroboration;
- domain diversity is below policy threshold;
- the user explicitly requests an original/source link and admitted Tavily
  evidence does not already contain one;
- Tavily is unavailable, rate-limited, or quota-limited.

Use one targeted assist query by default. A second is allowed only for conflict
resolution or high-risk corroboration.

### Stage 3: SearXNG fallback

Invoke when active external routes are unavailable/empty or the assessment
explicitly requests fallback and budget remains. It should not run on every query
and should not be treated as lower-quality evidence solely due to its role.

### Stage 4: Page verification

Fetch only evidence whose missing dimension can be resolved by page content:

- exact date or matchup verification;
- original-source confirmation;
- high-risk metric scope/methodology;
- conflict resolution.

Do not fetch merely because pages are available.

### Stage 5: Targeted follow-up

Generate at most one follow-up variant from explicit `assessment.missing` fields.
Do not infer the follow-up reason again from raw strings.

### Stage stopping contract

The stages form a bounded state machine, not a mandatory linear pipeline:

| Assessment / route state | Next action |
|---|---|
| Sufficient and all risk-policy requirements met | Stop immediately |
| Qualified live/current evidence after permitted corroboration is exhausted | Return a naturally qualified direct answer; proactive policy decides whether to speak |
| Missing independent/original source and assist budget remains | One targeted AnySearch request |
| Active routes unavailable/empty, or missing breadth is explicitly fallback-resolvable | One targeted SearXNG request |
| A page can resolve date, scope, originality, or a conflict | Fetch only the selected candidate pages |
| A different query purpose can resolve an explicit missing dimension | One provider-selected follow-up request |
| No action is permitted, deadline is exhausted, or evidence conflicts remain | Return an insufficient/conflicting outcome; never loop |

Every transition consumes a call/fetch budget before dispatch. Reassessment may
choose only an action not already exhausted for that purpose, so a provider error
or unchanged assessment cannot create a cycle. High-risk exact metrics never stop
on a single unverified source merely because Tavily returned a high score.

## 7. Ranking and evidence quality

1. Apply hard admission checks before scoring: public URL, bounded content,
   subject relevance, target-date contradiction, and answer-slot compatibility.
2. Normalize provider scores per adapter; never compare raw Tavily scores directly
   with absent/different AnySearch scores.
3. Rank using relevance, freshness, source authority, completeness, and
   independent-domain diversity.
4. Provider role is a routing decision, not an authority score. Do not add a
   permanent “Tavily wins” ranking bonus.
5. Deduplication must merge provenance without allowing provider-supplied flags to
   promote evidence.
6. Conflict detection should compare aligned claims and scopes, not whole pages.

## 8. Cache and circuit policy

### Per-provider cache

Move caching below the orchestrator. Cache keys should include:

- provider identity;
- normalized provider request, including topic/date/domain filters;
- bounded result count;
- relevant request mode;
- volatility/risk policy version, or an equivalent expiry check that prevents a
  cache entry created for a stable intent from outliving a later live-intent TTL.

This allows Tavily results to be reused without freezing AnySearch/SearXNG state.

### Intent-aware TTL

Use the budget table defaults rather than one global TTL. Do not cache failed
search responses as evidence.

TTL starts when the provider request completes. A protocol-valid zero-result
response may mark the route available but is not reusable search evidence;
live/current empty results receive no negative cache. Stable ordinary requests may
use a very short negative-suppression TTL only after measurement, and request
coalescing is the default stampede control. Stale-while-error is allowed only for
stable, ordinary facts with an explicit stale provenance flag; it is forbidden
for live, current, disputed, or high-risk answers.

### Negative/circuit state

- Anonymous AnySearch authentication-required state may persist until an
  operator-owned key appears; it retains only the boolean state already required
  by the current safety contract.
- Authentication failure while an operator key is present uses a bounded cooldown
  and a single half-open probe. It must not disable the route forever because a
  value can rotate under the same environment-variable name and keys are read at
  call time.
- Rate-limit, quota, and transport circuits are separate per route identity and
  use bounded jittered backoff. Initial policy ranges should distinguish transport
  (seconds), rate limiting (tens of seconds), and quota (minutes), then be tuned
  from safe aggregate data.
- Half-open probes are single-flight; success closes the circuit and any failed
  probe reopens it using the matching fixed failure class.
- Circuits retain only fixed state/timestamps—never response content or returned
  credentials.

### Request coalescing

Coalesce identical provider requests, not combined multi-provider responses.
Waiters inherit the caller's remaining deadline.
Circuit checks and cache lookup occur before a network owner is elected; a waiter
must not extend the owner's deadline or start a replacement call while the
original request is still in flight.

## 9. Configuration model

Replace compatibility-shaped storage with first-class routes:

```python
@dataclass(frozen=True)
class SearchRouteConfig:
    role: Literal["primary", "assist", "fallback"]
    provider: str
    endpoint: str = field(repr=False)
    api_key_env: str = field(repr=False)
    max_results: int = 5
    enabled: bool = True

@dataclass(frozen=True)
class SearchRuntimeConfig:
    enabled: bool
    routes: tuple[SearchRouteConfig, ...]
    budget: RetrievalBudget
    cache_policy: SearchCachePolicy
    page_fetch: PageFetchConfig
```

Migration rules:

- continue reading legacy `WEB_SEARCH_PROVIDER`, `WEB_SEARCH_SECONDARY_*`, and
  current role variables during the migration phase;
- normalize them once into `routes`;
- emit only a safe deprecation boolean/count, never env names or values;
- remove legacy reads after one documented release/cutover window.

Validation admits at most one route per role, rejects unsupported providers and
invalid endpoints/env-name syntax before runtime construction, and deduplicates
the same provider/endpoint identity across roles. Tavily continues to accept only
its exact official HTTPS Search endpoint; local SearXNG continues to accept only
literal loopback addresses. Configuration identity never contains a secret value.

Credential state at planning time: the canonical `ANYSEARCH_API_KEY` has one
definition and resolves as non-empty, so authenticated AnySearch can be a formal
v2 acceptance path. Anonymous availability must still not be assumed permanent.
Key rotation/revocation behavior remains part of the circuit test matrix.

The repository dotenv loader uses `os.environ.setdefault()` while reading from top
to bottom. Therefore, appending a second `ANYSEARCH_API_KEY` at the end of `.env`
would not override the earlier definition in a fresh process, and a pre-existing
process environment overrides both. Startup/preflight tests must report only a
duplicate-definition count and non-empty readiness boolean; operators should keep
one canonical definition and restart the service after changing it. No value,
environment-variable name, endpoint, or credential fingerprint crosses logs,
metrics, or admin output.

## 10. Search runtime facade

`runtime.py` should depend on one object:

```python
class SearchRuntime:
    async def search_direct(self, turn: SearchTurn) -> SearchOutcome: ...
    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome: ...
    def admin_status(self) -> dict[str, object]: ...
```

`SearchTurn` contains only the current/coalesced user-authored text, route, current
time/timezone, and scalar group/user keys needed for bounded subject memory. It
never contains an event object, prompt, generated reply, provider result, or full
chat context. `SearchOutcome` contains the fixed status/stop reason, bounded
evidence, assessment, safe aggregate counters, and already-rendered untrusted
evidence section; it never exposes provider responses or credentials.

The facade owns configuration, providers, caches, subject memory, orchestrator,
page fetcher, safe metrics, and evidence rendering. Bridge runtime should not know
provider classes or construct search prompt instructions itself.

During migration, `qq_hermes_bridge.runtime` exposes one compatibility global such
as `WEB_SEARCH_RUNTIME`, and `bridge.py` continues its existing `exec(...,
globals())` contract. Integration tests may replace that facade global; the plan
must not change the deployment target to a normal `from ... import app` shim or
silently break tests and operational callers that mutate the runtime namespace.

## 11. Observability

Add only low-cardinality, content-safe fields:

- intent class and risk class;
- stages attempted (`primary`, `assist`, `fallback`, `fetch`, `followup`) as
  fixed booleans or enums, never provider names;
- stop reason;
- provider-role result-count buckets;
- provider-role latency and cache-hit booleans;
- Tavily basic requests reserved and dispatched after cache/circuit/config checks.
  Treat each dispatched basic Search request as one local credit-equivalent; do
  not label it authoritative billed usage unless Tavily later adds and documents
  such a response field;
- assessment status/reason;
- fallback and qualified-answer rates.

Never emit query text, URLs, evidence, provider response bodies, endpoints,
credential env names/values, prompts, or user identifiers.

The current `web_search_result` sanitizer/export contract accepts only its narrow
result fields. New stage telemetry must first add explicit allowlists and leakage
tests in `runtime_stats.py`, `metrics.py`, and the backend specs. Prefer a separate
`web_search_stage_result` stat with fixed role/action/outcome enums rather than
placing arrays or provider topology in the existing event. JSONL may retain
durations and bounded counts; Prometheus labels stay low-cardinality and numeric
values remain samples, not labels.

The online false-refusal proxy is a fixed boolean derived after visible-output
cleanup: evidence is `sufficient` or `qualified`, but the final answer still uses
one of the existing deterministic uncertainty/refusal patterns. It emits no reply
text. The actual false-refusal rate remains an offline labeled-evaluator/canary
metric; aggregate production telemetry alone cannot prove semantic correctness.

Suggested success metrics after a baseline period:

| Metric | Target |
|---|---|
| Required-search technical success | >= 98% excluding upstream total outage |
| Live/current false-refusal rate | reduce by >= 50% from v1 baseline |
| Unsupported definitive answer rate in evaluator | 0 |
| Tavily basic credit-equivalent attempts per required search | median <= 1, p95 <= 2 |
| Assist invocation rate | explainable and below primary invocation rate |
| Fallback invocation rate | below assist rate, but successful when invoked |
| Search p95 latency | no regression greater than 20% at equal evidence quality |
| Sensitive-content leakage tests | 0 failures |

## 12. Testing strategy

### Deterministic unit tests

- intent parsing and answer-slot classification;
- provider request compilation and capability differences;
- plan-level budgets, early stopping, and call limits;
- primary/assist/fallback transitions in every partial-failure combination;
- per-provider cache TTL/recovery/coalescing;
- duplicate dotenv definitions and first-definition/pre-existing-environment
  precedence without exposing values;
- provenance spoof rejection and serialization allowlists;
- assessment missing dimensions and next actions;
- ranking/date/conflict edge cases.

### Fault-injection matrix

For every provider role: success, empty, timeout, rate limit, quota,
authentication-required, invalid JSON/shape, slow response, and exception.
Assert call counts, deadlines, fallback decisions, final assessment, and thread
cleanup.

The AnySearch matrix separately covers anonymous onboarding payloads, authenticated
HTTP/protocol rejection, key appearance after an anonymous circuit, rotation under
the same environment-variable name, cooldown, and half-open recovery. Cache tests
must prove that a stable-intent entry cannot outlive a live-intent TTL and that no
stale entry can support a live or high-risk conclusion.

### Offline quality evaluator

Expand from 15 to at least 40 synthetic categories, including:

- live sports schedules and elliptical follow-ups;
- current versions/news/announcements;
- high-risk metrics with scope mismatch;
- same-name entities;
- stale and contradictory dates;
- provider disagreement;
- source requests and trace safety;
- natural Chinese output without report artifacts;
- provider-stage cost/stop decisions.

### Live structural canaries

Output only fixed status/count/latency/health fields. Cover:

- Tavily-only success;
- Tavily + authenticated AnySearch corroboration;
- anonymous AnySearch behavior in an isolated process/provider instance only;
- AnySearch authentication-required circuit;
- SearXNG fallback after active-source misses;
- one repeated current-event scenario;
- service restart/admin readiness.

Live tests must be opt-in and rate/cost bounded.
They must not remove the operator key from the running service or poison its
process-local authentication circuit. Output remains structural even on failure.

## 13. Migration plan

### Phase 0 — Baseline and guardrails

Deliverables:

- add sanitizer/spec-approved stage, local cost-equivalent, and stop-reason
  metrics to v1;
- record baseline latency, false-refusal proxy, assist/fallback rates, and Tavily
  basic attempts/search;
- freeze the current 603-test suite and 15-category evaluator as minimum parity;
- document current credential readiness without printing values.

Exit criteria:

- at least several days of representative baseline data;
- no observability leakage regressions.

Rollback: metrics-only removal.

### Phase 1 — Contracts and compatibility seam

Deliverables:

- introduce `search/contracts.py`, provider base contracts, and immutable
  provenance;
- add adapters from the current v1 dataclasses to the new contracts without
  changing provider calls or visible behavior;
- introduce a v1-backed `SearchRuntime` facade and a monkeypatchable runtime global
  while preserving `bridge.py` namespace behavior.

Exit criteria:

- exact deterministic behavior parity;
- full suite and evaluator remain green;
- direct/proactive/admin integration reaches v1 through the facade seam;
- no compatibility wrapper without a named removal phase.

Rollback: select the existing direct v1 assembly; no provider behavior changed.

### Phase 2 — Provider adapter split

Deliverables:

- move Tavily, AnySearch, and SearXNG transport/normalization into separate adapter
  modules behind the Phase 1 provider contract;
- preserve endpoint validation, call-time credential reads, AnySearch onboarding
  discard, runtime-health enums, and route-identity deduplication;
- retain old imports only through explicit temporary compatibility exports.

Exit criteria:

- byte-for-byte request-shape parity for existing adapter tests;
- complete safe error/health matrix remains green;
- harmless authenticated live smoke is structurally successful.

Rollback: switch factory imports back to `search_provider.py`.

### Phase 3 — Pure policy extraction

Deliverables:

- extract subject resolution, intent parsing, planning, ranking, assessment, and
  follow-up policy into focused modules;
- add typed volatility, risk, answer-slot, query-purpose, missing-dimension, and
  next-action fields;
- keep v1 orchestration order and call counts unchanged through adapters.

Exit criteria:

- deterministic behavior and call-count parity with v1 fixtures;
- current live-event and elliptical-follow-up regressions remain green;
- extracted modules have no runtime/global/provider transport dependency.

Rollback: facade selects the pre-extraction v1 implementation.

### Phase 4 — Plan-level orchestrator v2

Deliverables:

- implement Tavily-first early stopping, conditional AnySearch, fallback-only
  SearXNG, targeted fetch, and one targeted follow-up;
- add per-provider call/local-credit limits, transition history enums, and
  deterministic fault tests;
- leave v1 combined caching unchanged, but run v2 without a reusable response
  cache initially so orchestration effects can be measured independently; request
  coalescing still prevents duplicate in-flight calls.

Rollout:

- feature flag `WEB_SEARCH_ORCHESTRATOR=v1|v2`;
- optional allowlisted group canary;
- do not run a full external shadow request for every turn because it doubles
  Tavily cost. Use recorded candidate fixtures for offline shadow comparison.

Exit criteria:

- >= 40-category evaluator passes;
- no unsupported-answer regression;
- median Tavily usage <= 1 basic credit-equivalent attempt per required search;
- repeated live-event canaries meet reliability target.

Rollback: switch flag to v1 without service/data migration.

### Phase 5 — Per-provider cache and circuits

Deliverables:

- move cache/coalescing below orchestration with intent-aware TTLs;
- add provider circuits/backoff and recovery tests;
- prove live/high-risk requests cannot reuse over-age or stale stable evidence.

Exit criteria:

- provider recovery is not hidden by combined cache;
- current/live TTL behavior is verified;
- duplicate concurrent provider requests coalesce within caller deadlines;
- authentication, rotation, rate, quota, and transport recovery drills pass.

Rollback: v2 uses a no-cache adapter and stateless provider calls; v1 remains
selectable.

### Phase 6 — Runtime integration and canary

Deliverables:

- make the v2 facade own configuration, subject memory, providers, caches,
  orchestration, fetch, evidence rendering, metrics, and safe admin status;
- remove provider/config/prompt assembly details from bridge `runtime.py` while
  preserving the `bridge.py` exec/global compatibility contract;
- run allowlisted-group canaries without full live shadow traffic.

Exit criteria:

- runtime search integration tests replace only the facade global;
- direct/proactive one-reply, silence, prompt-boundary, and natural-output
  contracts pass;
- service restart, admin readiness, SearXNG fallback, and rollback-flag drills
  pass.

Rollback: startup flag selects the v1 facade before any search request is served.

### Phase 7 — Default cutover and legacy removal

Deliverables:

- make v2 default after canary period;
- remove `EnsembleSearchProvider`, `TieredSearchProvider`, combined-response cache,
  legacy config storage, duplicate admin fields, and temporary forwarding imports;
- update specs, README, operations scripts, and final architecture diagram.

Exit criteria:

- full regression, >= 40-category evaluator, live canaries, service restart, and
  rollback drill pass;
- no v1 usage during the agreed observation window;
- a versioned previous service artifact and its compatible config are available;
- worktree and operational config are clean.

Rollback: redeploy the versioned previous artifact/config during one release
window. Search state is process-local only, so no data migration is required.

## 14. Recommended implementation sequence

Use small reviewable commits:

1. Safe baseline metrics and expanded evaluator skeleton.
2. Contracts/provenance adapters with no runtime call-site change.
3. V1-backed facade seam and compatibility-global integration.
4. Tavily adapter split, then AnySearch, then SearXNG in separate commits.
5. Subject/intent policy extraction.
6. Planner/query-purpose extraction.
7. Ranking and assessment extraction.
8. Plan-level orchestrator plus deterministic transition/fault matrix.
9. Per-provider cache/coalescing, then circuits/recovery.
10. V2 SearchRuntime ownership and bridge runtime integration.
11. Canary tooling and v2 opt-in rollout.
12. Default cutover, then legacy deletion and final spec update.

Do not combine the module split, behavior change, and runtime cutover in one
commit. Every commit runs its focused tests; every phase exit runs the full suite
and evaluator required by that phase.

## 15. Definition of done for the refactor

- Search execution has no Hermes/tool/skill/process dependency.
- Tavily primary, AnySearch conditional assist, and SearXNG fallback are controlled
  at plan level, not repeated blindly per query.
- Search intent, budgets, query purpose, provenance, missing evidence, and next
  action are first-class typed contracts.
- Provider calls and Tavily basic credit-equivalent attempts are bounded and
  observable without content leakage; billed usage is not misrepresented as
  response telemetry.
- Caches are provider-specific and intent-aware.
- `runtime.py` uses a single SearchRuntime facade.
- Monolithic legacy orchestration and compatibility aliases are removed after a
  measured canary period.
- Full tests pass, the evaluator has at least 40 categories, live canaries pass,
  and rollback has been exercised.
- User-visible replies remain short, natural Chinese and never expose internal
  evidence/provider machinery.

## 16. Non-goals

- Reintroducing Hermes or model-managed search tools.
- Using Tavily-generated final answers.
- Automatically adopting AnySearch-returned credentials.
- Logging raw search content for debugging.
- Replacing deterministic safety gates with model-only judgment.
- Running all providers and all query variants for every search.
