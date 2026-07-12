# Current search architecture audit

## Scope

This audit reviews the bridge-owned web-search path after adding Tavily primary,
AnySearch assist, and SearXNG fallback roles. It covers code ownership, request
flow, cost, latency, evidence quality, cache behavior, observability, testing, and
migration risk.

## Current flow

```text
direct/proactive runtime
  -> search decision and deterministic 1-4 query plan
  -> each query calls TieredSearchProvider
       -> Tavily primary + AnySearch assist concurrently
       -> SearXNG only on total miss
  -> merge/dedupe/rank all query results
  -> optional page fetch
  -> evidence assessment
  -> optional one-query follow-up
  -> prompt evidence boundary
  -> natural visible reply policy
```

## Strengths to preserve

- Search is owned by qq-hermes and has no Hermes/tool/skill dependency.
- Queries are sanitized before transport.
- Provider credentials, endpoints, queries, evidence, URLs, and bodies stay out
  of ordinary logs/admin/metrics.
- Tavily credentials are pinned to the exact official HTTPS endpoint.
- AnySearch onboarding credentials are discarded and never adopted.
- SearXNG is loopback-only and independently health-checked.
- Provider partial success, deterministic ranking, evidence gates, safe page
  fetching, and natural reply cleanup are tested.
- The supplied live-event failure has deterministic and live regression coverage.

## Main structural problems

### 1. `search_service.py` is a 1,806-line mixed-responsibility module

It contains contracts, provider fan-out/tiering, query sanitization, search
decision policy, conversational subject memory, query planning, deduplication,
ranking, date parsing, matchup/numeric conflict detection, evidence assessment,
follow-up planning, plan execution, caching, and request coalescing.

Changes to one concern repeatedly require understanding and testing unrelated
concerns. This is the largest long-term correctness risk.

### 2. Provider orchestration is nested at the wrong level

`execute_search_plan()` runs up to four queries. Every query independently calls
`TieredSearchProvider`, which invokes Tavily primary and AnySearch assist.
Consequences:

- one user search may consume four Tavily credits before evidence is assessed;
- AnySearch is called four times even if the first Tavily query is sufficient;
- fallback decisions are per query rather than per search objective;
- the system cannot stop early after answer-slot coverage is achieved;
- provider capability filters cannot be allocated intelligently across variants.

### 3. The query model is text-first instead of intent-first

`SearchPlan` mainly contains strings, a category, and bounds. Important semantics
are reconstructed later from text:

- volatility and risk class;
- target date/date range;
- expected answer slot (matchup, metric, announcement, current version, etc.);
- whether official/independent corroboration is needed;
- why each query variant exists;
- which provider capabilities should be used.

This causes repeated regex/date inference and makes provider-specific features
such as Tavily topic/date filters difficult to use safely.

### 4. Provenance is too implicit

Evidence has hidden provider IDs/rank and a date-pinned boolean, but lacks a
single immutable provenance object for:

- provider role and provider key;
- query-variant purpose;
- provider result score/rank;
- retrieval timestamp;
- date/domain filters actually applied;
- cache origin;
- page-fetch result.

The missing structure makes ranking, debugging, calibration, and safe aggregate
metrics harder.

### 5. Evidence assessment is status-rich but action-poor

Assessment returns sufficient/qualified/insufficient/conflicting and counts, but
follow-up planning must infer what is missing again. It should explicitly return
missing evidence dimensions and the next permitted action.

### 6. Cache scope and TTL are too coarse

`SearchService` caches the combined tier response by query/max/category with one
global TTL. This can:

- keep live-event evidence for ten minutes;
- hide provider recovery/failure changes behind a combined cached response;
- prevent provider-specific cache reuse and diagnostics;
- couple expensive Tavily results to AnySearch/SearXNG state.

### 7. Configuration carries migration complexity into the runtime model

Primary/assist/fallback roles coexist with legacy provider/secondary aliases in a
single loader. The typed config still exposes `secondary` as storage and `assist`
as a property. This is acceptable during migration but should not become the
permanent domain model.

### 8. Runtime owns too much search assembly

`runtime.py` creates globals for config/provider/service/page fetcher, builds
prompt evidence, performs orchestration, emits metrics, and duplicates secondary
and assist admin fields. A dedicated search runtime facade should own this.

### 9. Observability proves health but not search efficiency

Current safe metrics expose status, assessment, result count, and duration, but
not enough low-cardinality information to answer:

- how often assist/fallback was needed;
- why the orchestrator stopped;
- how many provider calls/credits a search consumed;
- whether target answer-slot coverage was achieved on the first stage;
- provider-role latency/cache-hit buckets.

### 10. Offline evaluation is useful but still narrow

The 15-case fixture covers critical policies, but not plan-level cost budgets,
stage stopping, provider capability compilation, per-provider caches, route
recovery, or a broad fault matrix.

## Configuration finding

`TAVILY_API` and the canonical `ANYSEARCH_API_KEY` are both configured. There is
one AnySearch key definition and dotenv resolves it as non-empty. Anonymous
AnySearch was also available during an earlier live verification, but the
refactor must use the operator-owned key and retain authentication-required paths
for rotation, revocation, or upstream policy changes.

## Alternatives

### A. Continue incremental patches in current modules

Lowest immediate migration cost, but preserves the wrong orchestration level and
increases monolith complexity. Not recommended.

### B. Replace the search path in one rewrite

Cleanest end state, but too risky: current privacy, SSRF, credentials, evidence,
natural reply, and compatibility contracts are extensive. Not recommended.

### C. Strangler-style Search Runtime v2 (recommended)

Build modular v2 contracts and plan-level orchestration beside v1, reuse proven
provider/page/reply safety code, migrate deterministic tests and selected groups,
then delete v1 after parity and live canaries.

## Selected direction

Use C. The key architectural change is to move provider decisions above query
execution: one orchestrator owns the whole objective, budget, provider stages,
assessment, and stopping policy.
