# Directory Structure

> How backend code is organized in this project.

---

## Overview

This repository is a single Python/FastAPI service for the QQ bot bridge. The
root `bridge.py` is intentionally a compatibility entry point; runtime behavior
belongs in `qq_hermes_bridge/` modules.

---

## Directory Layout

```text
qq-hermes/
├── bridge.py                 # thin compatibility shim; keeps bridge:app imports working
├── qq_hermes_bridge/
│   ├── runtime.py            # FastAPI app, routes, queue workers, runtime globals
│   ├── model_routing.py      # single-source typed text/direct/OCR routing loader
│   ├── metrics.py            # dependency-free Prometheus text exporter
│   ├── app_helpers.py        # request auth and health response helpers
│   ├── handlers.py           # routing decisions
│   ├── commands.py           # /context, jrrp command helpers
│   ├── runtime_stats.py      # content-safe JSONL stat sanitization helpers
│   ├── search/               # Search Runtime v2 typed boundary and facade
│   │   ├── contracts.py      # pure immutable intent/plan/evidence contracts
│   │   ├── policy.py         # pure privacy, intent, date, and subject memory
│   │   ├── planner.py        # pure typed intent -> bounded retrieval plan
│   │   ├── ranking.py        # pure typed normalize/dedupe/rank/provenance merge
│   │   ├── assessment.py     # pure typed sufficiency/conflict/follow-up policy
│   │   ├── orchestrator.py   # cacheless bounded plan-level v2 state machine
│   │   ├── cache.py          # per-route intent TTL + deadline single-flight
│   │   ├── circuit.py        # content-free per-route circuit/backoff/recovery
│   │   ├── stack.py          # structural v2 route/cache/circuit/fetch construction
│   │   ├── rendering.py      # typed bounded evidence/context rendering
│   │   ├── compat.py         # explicit v1 adapters; removed in Phase 7
│   │   ├── runtime.py        # sole v1/v2 production facade and selector owner
│   │   └── providers/
│   │       ├── base.py       # synchronous provider-neutral protocol
│   │       ├── tavily.py     # canonical Tavily request/transport/normalization
│   │       ├── anysearch.py  # canonical AnySearch JSON-RPC/parser/auth circuit
│   │       └── searxng.py    # canonical loopback-only SearXNG JSON adapter
│   └── ...                   # focused business modules
├── tests/                    # pytest tests, many import bridge.py directly by path
└── scripts/                  # operational scripts
```

---

## Module Organization

- Put new reusable business logic in focused `qq_hermes_bridge/*.py` modules.
- Runtime model access is HTTP-only. Do not add an external model CLI/session
  adapter, subprocess fallback, or reads from external model home state.
- Keep canonical text/direct/OCR env parsing in `model_routing.py`; `runtime.py`
  consumes its resolved object and must not maintain duplicate config chains.
- `ModelRoutingConfig` is the only typed whole-route configuration object. Do not
  add a second flat configuration mirror unless production code consumes it;
  tests must target the canonical loader and actual runtime globals.
- Do not keep forwarding wrappers solely so tests can call historical names.
  Preserve a compatibility wrapper only when production code, an operational
  script, or an explicit external contract still depends on it.
- Keep root `bridge.py` thin. Do not add runtime logic there.
- Keep FastAPI routes and global runtime state in `qq_hermes_bridge/runtime.py`
  until an app-context refactor replaces the current globals.
- Preserve `bridge:app` as the deployment import target used by `start-bridge.sh`.
- Preserve legacy tests that mutate `bridge` module globals directly.

---

## Scenario: Runtime Split Compatibility Contract

### 1. Scope / Trigger

- Trigger: Any change to root `bridge.py`, `qq_hermes_bridge/runtime.py`, app
  startup, route registration, or global runtime state.
- Why: Tests and deployment import `bridge.py` directly and monkeypatch globals.
  Moving runtime code without preserving that namespace breaks behavior.

### 2. Signatures

- Deployment import target: `bridge:app`
- Compatibility shim signature:
  ```python
  _RUNTIME_PATH = Path(__file__).resolve().parent / "qq_hermes_bridge" / "runtime.py"
  exec(compile(_RUNTIME_PATH.read_text(encoding="utf-8"), str(_RUNTIME_PATH), "exec"), globals())
  ```
- Runtime source path handling:
  ```python
  _RUNTIME_SOURCE_PATH = globals().get("_RUNTIME_PATH")
  BASE_DIR = (
      Path(_RUNTIME_SOURCE_PATH).resolve().parent.parent
      if _RUNTIME_SOURCE_PATH is not None
      else Path(__file__).resolve().parent.parent
  )
  ```

### 3. Contracts

- `bridge.py` must expose the same globals/functions/classes as `runtime.py`
  after import.
- Tests must be able to do `bridge.BRIDGE_INBOUND_TOKEN = "secret"` and have
  route functions see that value.
- `BASE_DIR` must resolve to the repository root both when:
  - importing `bridge.py` via `bridge:app`; and
  - importing `qq_hermes_bridge.runtime` directly.
- Runtime paths derived from `BASE_DIR` (`logs/`, `.env`, `groups/`) must not
  point to the parent directory.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Import `bridge:app` via uvicorn/importer | `app` is a FastAPI app from runtime |
| Test mutates `bridge.MAX_REPLY_CHARS` | Runtime functions read the mutated value |
| Shim executes `runtime.py` | `BASE_DIR` remains repository root |
| Direct import of `qq_hermes_bridge.runtime` | `BASE_DIR` remains repository root |
| Runtime file missing | Import fails loudly; do not silently create a dummy app |

### 5. Good/Base/Bad Cases

- Good: add route logic in `runtime.py`; root `bridge.py` stays unchanged.
- Base: add a helper in `qq_hermes_bridge/<topic>.py` and call it from
  `runtime.py`.
- Bad: add business logic to root `bridge.py` or replace `exec(..., globals())`
  with a normal import that breaks monkeypatchable globals.

### 6. Tests Required

- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py`
- A bridge import/route test such as `tests/test_inbound_auth.py` must pass.
- Any change to `BASE_DIR` logic must assert paths remain under the repo root.
- Full regression for runtime refactors:
  ```bash
  GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q
  ```

### 7. Wrong vs Correct

#### Wrong

```python
# bridge.py
from qq_hermes_bridge.runtime import app
```

This exposes `app`, but functions imported from `runtime.py` still use the
`runtime.py` module globals. Tests that mutate `bridge.BRIDGE_INBOUND_TOKEN` no
longer affect `onebot_event()`.

#### Correct

```python
_RUNTIME_PATH = Path(__file__).resolve().parent / "qq_hermes_bridge" / "runtime.py"
exec(compile(_RUNTIME_PATH.read_text(encoding="utf-8"), str(_RUNTIME_PATH), "exec"), globals())
```

This keeps the historical `bridge` module namespace contract intact while the
source file lives under `qq_hermes_bridge/runtime.py`.

---

## Naming Conventions

- Module files use lowercase snake_case.
- Runtime env globals in `runtime.py` remain uppercase for compatibility.
- Model-routing dataclass fields use lowercase snake_case; runtime compatibility
  globals remain uppercase.

---

## Examples

- `qq_hermes_bridge/runtime.py` - runtime orchestration and FastAPI routes.
- `qq_hermes_bridge/metrics.py` - standalone helper module with no external
  dependency.
- `qq_hermes_bridge/runtime_stats.py` - content-safe stat sanitization helpers.

---

## Scenario: Search Runtime v2 Phase 1 compatibility seam

### 1. Scope / Trigger

- Trigger: changing `qq_hermes_bridge/search/`, search call sites in
  `runtime.py`, or the temporary v1/v2 adapters.
- Why: Phase 1 introduces a typed strangler boundary without changing provider
  traffic, v1 decisions, ranking, assessment, prompt evidence, or replies.

### 2. Signatures

```python
class SearchRuntime:
    async def search_direct(self, turn: SearchTurn) -> SearchOutcome: ...
    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome: ...
    def resolve_subject(self, group_key: object, user_key: object, text: object) -> tuple[str, bool]: ...
    def remember_subject(self, group_key: object, user_key: object, text: object) -> bool: ...
    def format_evidence(self, response: search_service.SearchResponse, *, max_chars: int = 2200) -> str: ...
    def admin_status(self) -> dict[str, object]: ...

WEB_SEARCH_RUNTIME: SearchRuntime
```

### 3. Contracts

- `search/contracts.py` imports neither `qq_hermes_bridge.runtime` nor provider
  transports. Content-bearing intent/query/evidence/turn/outcome contracts and
  opaque provenance/plan records are frozen, bounded, and `repr=False`.
- `Evidence` owns a tuple of bridge-computed `EvidenceProvenance` records.
  Deduplication merges independent paths. `PageVerification` remains separate
  and never replaces retrieval provenance.
- `search/providers/base.py` preserves the synchronous
  `search(SearchRequest) -> SearchResponse` boundary. Tavily's canonical v2
  transport lives in `search/providers/tavily.py`; AnySearch request/transport,
  onboarding discard, normalization, health, and anonymous-auth circuit live in
  `search/providers/anysearch.py`; literal-loopback endpoint validation, direct
  JSON GET transport, normalization, bounds, and health for SearXNG live in
  `search/providers/searxng.py`.
- `search_provider.TavilyProvider`, `build_tavily_request`,
  `normalize_tavily_response`, and the private endpoint helper are explicit v1
  compatibility adapters/exports. They convert through `search/compat.py`, keep
  late-bound factory monkeypatch behavior, and are removed in Phase 7.
- `search_provider.AnySearchProvider`, `build_anysearch_request`, and
  `normalize_anysearch_response` are likewise Phase 7 compatibility adapters.
  The class delegates behavior to the canonical provider while retaining the
  late-bound factory name and a content-free circuit mirror solely for historical
  private-state introspection.
- `search_provider.SearxngProvider`, `normalize_searxng_response`, and the
  historical endpoint helper are likewise Phase 7 compatibility adapters. The
  class delegates to the canonical provider and remains late-bound only for
  factory/monkeypatch compatibility. `search_provider.py` contains no concrete
  provider HTTP transport or response parser implementation.
- `search/compat.py` is the sole conversion boundary between v1 and v2
  dataclasses. Provider-boundary adaptation discards provider-authored provenance,
  verification, date-pinned, rank, and original-source flags unless a caller
  explicitly identifies a bridge-owned post-orchestration boundary.
- `search/policy.py` is the canonical pure owner of bounded raw-turn scanning,
  privacy sanitization, search/no-search precedence, frozen `SearchIntent`
  classification, safe injected-calendar resolution, elliptical follow-ups,
  and bounded subject memory. It imports no runtime, provider, planner, ranking,
  assessment, cache, prompt, or legacy search-service module.
- `search_service.decide_search`, `sanitize_search_query`,
  `is_elliptical_search_followup`, and `SearchSubjectMemory` are explicit Phase
  7 compatibility projections/exports. The memory export preserves class
  identity; the root facade still resolves replacements through its late-bound
  getter.
- `search/planner.py` is the canonical pure owner of intent-to-plan expansion,
  query-purpose assignment, language/date metadata, category, plan budgets, and
  opaque local plan IDs. It consumes `SearchIntent` and imports only stdlib,
  contracts, and pure policy helpers; it never reads runtime/provider/cache/
  ranking/assessment/prompt state.
- `search_service.build_search_plan` is a Phase 7 projection. Its only legacy
  semantic exception is the named date-less-event-today planner option, which
  retains exact v1 query strings/order/call count and must be deleted with the
  wrapper at cutover.
- `search/ranking.py` is the canonical pure owner of tracking-URL normalization,
  evidence deduplication, immutable provenance merge, publication-date parsing,
  relevance/freshness/original-source authority/completeness scoring, stable
  domain diversity, and deterministic ties. It imports only stdlib, typed
  contracts, and pure policy date/marker constants; it never imports runtime,
  providers, cache, assessment, prompt, or `search_service`.
- Canonical ranking consumes `Evidence` plus `RetrievalPlan`; it never
  reclassifies the subject or scans private chat/context. Provenance and page
  verification fail closed by default. Only an explicit bridge-owned boundary
  may set `trust_bridge_metadata=True`; provider adapters must not do so.
- `search_service.rank_search_evidence` and its historical date/source/scoring
  helpers are Phase 7 projections through `search/compat.py`. The ranking plan
  projection copies the already-decided action/reason/subject/query strings
  directly and must not call policy classification or planner expansion again.
- Duplicate ranking candidates retain every distinct validated provenance path
  while selecting `PageVerification` independently with a deterministic best-
  record key. Provider role, display source, rank/score, arrival order, and
  duplicate path count do not add canonical ranking bonuses. The v1 projection
  preserves every `SearchEvidence` field, including hidden provider/page/date/
  original metadata and historical bounds; its old provider-rank duplicate tie
  is isolated to the Phase 7 compatibility seam.
- `search/assessment.py` is the canonical pure owner of evidence sufficiency,
  numeric/matchup conflict detection, missing dimensions, next action, and one
  typed targeted follow-up. It imports only stdlib, contracts, and pure policy/
  ranking helpers; it never imports runtime, providers, cache, prompts, or
  `search_service`.
- Canonical assessment consumes only a revalidated `RetrievalPlan` and bounded
  typed `Evidence`. It uses the intent's resolved `target_date`; it never reparses
  the subject or consults the host calendar. Only verified page excerpts may
  affect sufficiency. Conflict candidates are selected by deterministic content
  keys before the bound, never by provider arrival order.
- `EvidenceAssessment.missing` and `.next_action` are authoritative. Follow-up
  construction consumes those fields, returns at most one unique sanitized
  `QueryVariant`, and never reconstructs policy from `reason` or invents a date.
  `search_service.assess_search_evidence` and
  `build_targeted_followup_query` are Phase 7 projections through `compat.py`.
  Their named legacy exceptions are date-less event=today, the historical
  treatment of nonempty zero-relevance evidence, and the absence of an explicit-
  source answer-slot gate; all disappear with v1. Because the five-field v1
  assessment has no `missing`/`next_action`, only this seam may reconstruct the
  historical follow-up policy needed for exact text parity.
- `search/orchestrator.py` is the Phase 4 cacheless synchronous owner of one
  `RetrievalPlan`: absolute deadline, budget reservation before dispatch,
  Tavily-first early stop, conditional authenticated AnySearch, fallback-only
  SearXNG, selective page verification, one follow-up, bridge provenance,
  canonical rerank/reassessment, fixed transitions, and execution summary. It
  imports no runtime/config globals, cache, prompt, legacy service, Hermes/tool/
  skill/subprocess, or caller/session state.
- Every `(provider role, query purpose)` is consumable at most once. A different
  variant ID cannot repeat an exhausted purpose. SearXNG becomes eligible only
  after external routes are empty/unavailable/exhausted or typed assessment still
  requests fallback/breadth; provider role never changes ranking authority.
- `SearchOrchestrator` accepts injected typed providers, monotonic clock,
  operational date, and optional `PageVerifier`. Its repr-suppressed result may
  contain only final typed response/assessment plus fixed `SearchTransition`
  enums. The core has no reusable cache; Phase 5 owns cache/circuit/coalescing.
- Production remains v1-selected until runtime/canary phases. Importing or
  testing the Phase 4 module must not make v2 available to the selector or alter
  root `bridge.py` monkeypatch behavior.
- `search/cache.py` wraps exactly one canonical provider route. It owns a private
  repr-hidden request fingerprint, intent/risk TTL policy, bounded success LRU,
  and deadline-aware single-flight. It imports typed contracts/provider protocol
  only; provider transports inject the exact `normalize_request()` they use.
- Cache identity includes private route identity, policy version/class, and the
  exact normalized dispatched query/count/category/purpose. Timeout, variant ID,
  plan ID, caller IDs, and prompt/runtime data are excluded. Do not case-fold or
  otherwise alter a normalized request unless the provider sends that alteration.
- A provider flight is removed from the shared map at publication; existing
  waiters retain the object directly. Thus late callers never reuse a completed
  failure/uncacheable success, while waiters that already joined still finish.
  Same-thread same-key reentry fails closed instead of waiting on itself.
- Trusted cache/coalesced state requires an exact private response type, module
  token, and process-local weak identity registration. Copies, deep copies,
  `dataclasses.replace`, pickle round-trips, subclasses, and arbitrary
  `cached=True` responses are untrusted. Cache entries, flight responses, owner
  returns, and hits are independently reconstructed so forced mutation of one
  object cannot poison another.
- Phase 5a adds no negative cache or stale-while-error. Failures always permit a
  later provider recovery call. `search/circuit.py` wraps exactly one raw route
  inside that cache boundary and imports only stdlib, typed contracts, and the
  provider protocol. The explicit Phase 5 composition is
  `cache(single-flight(circuit(raw provider)))`: hits/coalesced waiters bypass
  circuit admission, while distinct cache-miss owners share one route-wide
  half-open probe. Phase 6 constructs these wrappers for v2 runtime. V1
  `SearchService` remains unchanged until Phase 7.
- Circuit response admission performs an exact deep rebuild of response,
  execution summary, evidence, provenance, and page verification. Cache waiters
  each receive another independent failure rebuild. Provider/circuit/cache
  boundaries never share mutable nested objects even if frozen dataclasses are
  later attacked with `object.__setattr__`.
- Circuit policy reconstruction hard-clamps every configured class to its fixed
  range: transport `2..30s`, rate `30..300s`, quota `300..3600s`, authentication
  `60..900s`. A caller cannot expand a cooldown beyond its class by supplying a
  hostile but structurally valid policy object.
- Every network admission carries a circuit epoch. State changes caused by a
  concurrent/older call or reentrant clock/status callback invalidate the stale
  admission. A clock callback epoch change fails closed and anchors a fresh
  cooldown to the last safely observed time; the outer call cannot immediately
  turn that state into a half-open probe.
- `search/stack.py` is the structural v2 construction boundary. It requires
  canonical Tavily primary, authenticated AnySearch assist, and loopback-only
  SearXNG fallback with distinct route identities, wraps each as
  `cache(single-flight(circuit(raw)))`, and creates the typed page verifier.
  Startup validates only credential environment-slot presence; providers read
  and validate values at call time. Construction never reads, compares, hashes,
  retains, logs, or serializes key values and never sends a startup request.
- `search/runtime.py` is the sole search-facing owner of v1/v2 selection, typed
  v2 classify/plan, one `asyncio.to_thread` orchestration handoff, context/evidence
  rendering, safe observation, subject memory, and admin status. V1 compatibility
  callbacks remain injected until Phase 7 but no longer emit separate telemetry.
- `search/rendering.py` owns typed external-evidence and natural state context.
  It exposes only bounded public evidence fields, neutralizes forged markers/
  `<SILENT>`, and preserves exactly one complete start/end evidence boundary even
  at the 240-character minimum.
- `select_search_orchestrator(config, group_id, v2_available)` resolves one engine
  before provider dispatch. Fixed statuses are `selected_v1`, `selected_v2`,
  `selected_v2_canary`, `v2_unavailable_fallback_v1`, and
  `invalid_mode_fallback_v1`. Invalid mode is checked before canary; hostile
  group/container values cannot enter v2. Canary runs the real v2 path only for
  an allowlisted group and never starts a shadow request.
- `qq_hermes_bridge.runtime.WEB_SEARCH_RUNTIME` is the one production facade
  global. Direct, proactive, subject-memory, evidence-formatting, and admin
  paths observe a root `bridge.WEB_SEARCH_RUNTIME` replacement.
- Passive runtime identity is removed at both source and sink. `bridge_start`
  emits no PID/target group ID; `runtime.log` recursively strips identifier
  aliases before ordinary journal output; runtime stats/search stats omit group
  IDs; detailed health and the admin `runtime` block expose only configured/count/
  uptime/feature state. Authenticated explicit group-selection/memory/config
  controls remain group-scoped and are not passive observability.
- `WEB_SEARCH_SERVICE`, `WEB_SEARCH_PROVIDER`, `WEB_SEARCH_PAGE_FETCHER`,
  `_search_subject_memory`, `orchestrate_search`,
  `orchestrate_direct_search`, and `format_search_evidence` remain explicit
  compatibility seams only until Phase 7. Late-bound callbacks preserve tests
  that monkeypatch the historical root namespace.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Default facade runs | Existing v1 provider calls, cache, stage summaries, assessment, context, and reply behavior are unchanged |
| Root `WEB_SEARCH_RUNTIME` is replaced | Direct/proactive orchestration, admin status, and evidence formatting observe the replacement |
| Root `_search_subject_memory` is replaced during the compatibility window | Facade subject resolution and remembering observe the replacement through a late-bound getter |
| Search intent signal occurs after character 200 of a bounded input | The facade preserves the bounded raw turn for v1 policy; only the outbound query sanitizer applies the historical 200-character limit |
| Long CQ/mention/private-ID prefix precedes a late public signal | Sanitize the bounded 10,000-character raw turn before applying the separate 200-character outbound subject cap |
| Operational time is near a host/UTC day boundary | Resolve exact dates from the injected operational date and timezone; never consult host-local time in typed classification |
| Date is absent, invalid, or imprecise such as next week/last year | Leave `target_date`/`date_range` unresolved; never silently substitute today |
| Provider result spoofs provenance/page flags | Adapter overwrites/discards them; only bridge-supplied metadata enters v2 contracts |
| Whole-response adaptation omits an explicit trust decision | Fail closed and discard provider-authored provenance/page/original/date/rank flags |
| Duplicate URL arrives through two routes | One evidence item retains both immutable provenance records |
| Typed event intent has no `target_date` | Assessment leaves the date unresolved; it never substitutes host-local today |
| Evidence is nonempty but none is relevant to the answer slot | Canonical result is `insufficient/answer_slot_mismatch`, missing `answer_slot`, next action `assist` |
| Source answer slot has no bridge-computed original source | Canonical result is `insufficient/source_needs_original`, missing `original_source`, next action `assist` |
| Page verification is failed/unattempted | Its excerpt cannot affect relevance, freshness, conflicts, or sufficiency |
| More conflict candidates arrive than the inspection bound | Deterministic content-key selection produces the same result under reversal/shuffle |
| Typed follow-up has no operational target date | It may request “official/latest” but must not fabricate a calendar date |
| Deadline expires before provider dispatch | Reserve the route token, make zero provider calls, record timeout, and add zero Tavily dispatch cost |
| Canonical Tavily fails before HTTP dispatch | Preserve its exact execution-summary cost of zero |
| Canonical Tavily dispatched and later failed/timed out/returned late | Preserve one bounded dispatch-equivalent attempt even when evidence is discarded |
| Same role has another variant with an already-used purpose | Do not dispatch it |
| Preferred domains were only plan hints and not compiled into the request | Provenance records `domain_constraint_applied=False` |
| Variant target date is absent from the actual outbound query | Provenance records `date_constraint_applied=False` |
| Evidence lacks only `original_source` | Do not fetch a page because current `PageVerification` cannot prove originality; choose an eligible search route |
| Provider URL contains fragment, credentials, whitespace/control encoding, malformed port, invalid/non-public host | Reject the item before provenance/ranking |
| Stable result is later requested under live/current/high-risk policy | Use the stricter policy key/TTL; never serve the older stable lifetime |
| Owner completes while old waiters still unwind | Publish to existing waiters and remove the flight immediately so a late caller performs cache lookup/new recovery call |
| Waiter timeout expires | Return timeout only to that waiter; owner remains registered and continues |
| Same owner thread reenters the identical key | Fail closed immediately; never self-wait/deadlock |
| Clock throws, is non-finite, or moves backward | Clear cached entries and do not admit an age-uncertain hit |
| In-flight distinct-key count reaches the per-route bound | Reject additional owner election with a fixed busy failure |
| Trusted hit is copied/replaced/pickled/subclassed | The derived object is not trusted and cannot set cached provenance |
| Cache/coalesced hit is trusted but evidence is later inadmissible | It still consumes zero provider/follow-up attempts and reports `cache_hit`; evidence admission remains independently fail closed |
| Circuit is open before cooldown | Return fixed `circuit_open` with zero results, provider attempts, and Tavily cost; do not dispatch or wait |
| Cooldown boundary is reached by distinct cache keys | Exactly one route-wide half-open caller probes; all concurrent callers fail fast |
| Half-open provider returns a valid nonempty success | Close and clear class/count; the outer cache may store that recovery result |
| Failure class changes | Reset the consecutive count to one and use the new class range |
| Rotated credential appears during auth cooldown | The eligible probe lets the provider read it at call time; no key value/hash is retained by the circuit |
| Older provider call completes during a newer half-open epoch | Preserve its exact response/accounting for that caller but do not close, relabel, or perturb the active probe state |
| Circuit response nested evidence is force-mutated after return | Stored/shared/other caller objects remain unchanged because every layer was rebuilt independently |
| Two waiters receive the same provider failure | Each receives an equal but identity-distinct deep reconstruction |
| Hostile policy asks for a 24-hour transport cooldown | Clamp to the transport hard maximum of 30 seconds |
| Clock callback reenters status and changes the epoch | Fail the outer admission closed and keep a bounded cooldown; do not dispatch a probe |
| Deployed mode is v1 and v2 stack is structurally available | Execute only legacy v1; admin/preflight may safely report stack availability without any v2 provider call |
| Explicit v2 or allowlisted canary is requested with an available stack | Select effective v2 before the request; do not invoke v1 or shadow it |
| V2 is requested but stack construction is unavailable | Select v1 with `v2_unavailable_fallback_v1` before any provider call |
| Config mode is invalid and group is allowlisted for canary | Invalid-mode fallback wins; remain v1 |
| Group selector is a bool/container/hostile conversion object | Treat it as nonallowlisted without invoking conversion hooks |
| Stack constructs with credential env names present | Do not read credential values; raw providers read them only when called |
| V2 synchronous plan executes | Perform one bounded `asyncio.to_thread` handoff; no v1 shadow or duplicate classify/plan |
| V2 planning/stack/execution is cancelled, throws, or returns a hostile result | Return one fixed failed outcome and safe context; observer failure is isolated |
| Page fetcher throws or returns malformed data | Convert to fixed failed `PageVerification`; no exception or content crosses the typed boundary |
| Admin builder/stack status contains URLs, queries, timestamps, bodies, or hostile containers | Reconstruct only the fixed safe facade schema and discard everything else |
| Evidence context cap is 240 characters | Retain exactly one bridge-owned start marker and one end marker |
| Fresh runtime/root bridge import emits `bridge_start` | No PID or raw group identifier appears in fields or rendered log; configured/count fields remain |
| Detailed authenticated health is requested | Return target configured boolean and allowed count, never target/allowed IDs or PID |
| Passive admin runtime state is built | Omit PID, started-at process timestamp, and target group ID; retain status/uptime/count/features |
| Authenticated operator explicitly selects a group for admin/memory control | Preserve the requested group-scoped control behavior; do not confuse it with passive summary logging |
| Contract is logged with `repr()` | Query, URL, evidence, provider key, plan ID, and caller keys are absent |
| v1 response is round-tripped | Every public request/response/evidence/stage-summary field needed by v1 behavior is preserved |

### 5. Good/Base/Bad Cases

- Good: replace root `bridge.WEB_SEARCH_RUNTIME` and observe the replacement in
  direct, proactive, admin, subject-memory, and evidence-formatting paths.
- Good: adapt a provider response without a trust override and discard all
  provider-authored rank/date/page/original/provenance flags.
- Good: assess a typed current intent only from its injected date metadata and
  create one follow-up from explicit missing dimensions.
- Good: stop after one admitted Tavily request when assessment is sufficient;
  use one targeted AnySearch request only when a typed gap remains.
- Good: wrap Tavily and AnySearch in separate cache instances so a Tavily hit
  cannot suppress an independently selected AnySearch stage.
- Good: inspect only the immutable circuit status projection containing fixed
  state/class, bounded count, probe boolean, and rounded remaining cooldown.
- Good: set v2 in an isolated startup config, observe `selected_v2` without a
  provider request, then restart with v1 and observe zero v2 calls/state migration.
- Base: the default facade delegates to v1 with identical calls, cache results,
  assessments, prompt context, and visible reply behavior.
- Bad: capture `_search_subject_memory` at facade construction, truncate raw turn
  text to the outbound-query limit before v1 policy, or default a response-level
  adapter to trusted metadata.
- Bad: infer today inside assessment, use failed page text, inspect the first N
  arrivals for conflicts, or derive follow-up behavior again from `reason`.
- Bad: fan every variant to every provider, count a Tavily provider invocation as
  an HTTP dispatch, repeat `official` under another variant ID, or fetch a page
  merely because a URL exists.
- Bad: cache a whole plan, cache failures, key by case-folded raw input when the
  provider preserves case, reuse a finished failure flight, or trust a copied
  cache-marker response.
- Bad: put the circuit outside cache, share one circuit across route wrappers,
  retain credentials/endpoints/queries in state, or sleep/retry inside it.
- Bad: let canary override invalid mode, read key values during stack construction,
  emit v1 telemetry in the legacy callback, run v1 and v2 as live shadows, or
  serialize arbitrary stack/admin dictionaries.

### 6. Tests Required

```bash
./venv/bin/python -m pytest tests/test_search_v2_contracts.py -q
GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
git diff --check
```

Assertions must include a decisive search signal after character 200, root
subject-memory reassignment, response-level fail-closed metadata adaptation,
multi-query provenance retention, and root facade replacement across every
runtime seam. Assessment assertions must include zero-relevance and source-slot
gates, missing operational dates, verified-page-only influence, deterministic
conflict bounds, sanitized follow-up dedupe, malformed typed objects, and both
canonical/v1 behavior plus all three named Phase 7 compatibility exceptions.
Orchestrator assertions must cover every transition/fault permutation, exact
timeouts and call counts, zero/one dispatched Tavily cost, role+purpose
exhaustion, external-route exhaustion before fallback, provenance truthfulness,
late-result discard, order invariance, and production v1 non-selection.
Cache assertions must cover exact provider normalizer/key equality, policy TTL
isolation, completion-time expiry, clock invalidation, bounded LRU/inflight,
owner/waiter/reentry/late-join races, failure recovery, mutation isolation,
trusted-marker copy/pickle attacks, zero hit attempts/cost, and repeated stress.
Circuit assertions must additionally mutate nested evidence/provenance/page/
summary objects, compare waiter response identity, attack each policy hard clamp,
and reenter status from clock callbacks while asserting epoch-safe zero dispatch.
Runtime integration assertions must replace only root `WEB_SEARCH_RUNTIME`, cover
default/explicit/canary/unavailable/invalid selection, one classify/plan/thread
handoff, page verifier failures, tight rendering, identical safe v1/v2 observer
events, admin allowlists, bridge exec/global behavior, proactive silence, and a
zero-request v2→v1 startup rollback drill.

### 7. Wrong vs Correct

#### Wrong

```python
turn.user_text = raw_text[:200]
self._subject_memory = subject_memory
v1_response_to_v2(response, trust_bridge_metadata=True)
```

#### Correct

```python
turn.user_text = raw_text[:10_000]  # v1 still sanitizes outbound queries
self._subject_memory_getter = lambda: bridge_globals["_search_subject_memory"]
v1_response_to_v2(response)  # fail closed by default
```
