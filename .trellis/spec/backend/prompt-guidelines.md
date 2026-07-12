# Prompt Guidelines

> Executable contracts for prompt construction and high-risk factual/metric answers.

---

## Scenario: Bridge-owned web search provider and evidence boundary

### 1. Scope / Trigger

- Trigger: adding/changing web-search configuration, query policy, privacy
  sanitization, provider requests, response normalization, evidence caching, or
  prompt injection of search evidence.
- Why: search is a QQ bridge capability, not an external model skill. The bridge must
  control whether a query leaves the service, how long it may run, and which
  bounded evidence reaches the model.

### 2. Signatures

```python
@dataclass(frozen=True)
class SearchRequest:
    query: str
    max_results: int = 5
    category: str = "general"
    timeout_seconds: float | None = None

@dataclass(frozen=True)
class SearchEvidence:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_at: str = ""
    date_pinned_retrieval: bool = False  # bridge-computed, internal-only

@dataclass(frozen=True)
class SearchResponse:
    ok: bool
    results: tuple[SearchEvidence, ...] = ()
    error_type: str = ""
    cached: bool = False
    stage_summary: SearchStageSummary = field(
        default_factory=SearchStageSummary, repr=False, compare=False
    )

@dataclass(frozen=True, repr=False)
class SearchStageSummary:
    primary_attempts: int = 0
    primary_outcome: str = "skipped"
    assist_attempts: int = 0
    assist_outcome: str = "skipped"
    fallback_attempts: int = 0
    fallback_outcome: str = "skipped"
    page_fetch_attempts: int = 0
    page_fetch_outcome: str = "skipped"
    followup_attempts: int = 0
    followup_outcome: str = "skipped"
    tavily_basic_credit_equivalent_attempts: int = 0
    stop_reason: str = "failed"

@dataclass(frozen=True)
class SearchOrchestratorSelection:
    requested_mode: Literal["v1", "v2"]
    effective_mode: Literal["v1", "v2"]
    status: Literal[
        "selected_v1",
        "selected_v2",
        "selected_v2_canary",
        "v2_unavailable_fallback_v1",
        "invalid_mode_fallback_v1",
    ]

@dataclass(frozen=True)
class SearchPlan:
    decision: SearchDecision
    queries: tuple[str, ...] = ()
    max_results: int = 5
    candidate_results: int = 20
    category: str = "general"
    total_budget_seconds: float = 8.0

@dataclass(frozen=True, repr=False)
class SearchIntent:
    ...
    planning_facets: frozenset[Literal[
        "ambiguous_entity", "current_signal", "event_schedule",
        "exact_date_literal", "imprecise_date", "news_category",
        "official_source",
    ]] = frozenset()

def decide_search(text: object) -> SearchDecision: ...
def build_search_plan(text: object, *, max_results: int = 5, candidate_results: int = 20, total_budget_seconds: float = 8.0, ...) -> SearchPlan: ...
def execute_search_plan(search_fn, plan: SearchPlan) -> SearchPlanResult: ...
def sanitize_search_query(value: object, *, max_chars: int = 200) -> str: ...
def classify_search_intent(
    text: object,
    *,
    operational_date: date | None = None,
    timezone_name: object = "Asia/Shanghai",
) -> SearchIntent: ...
def resolve_safe_dates(value: object, *, operational_date: date | None) -> tuple[date | None, tuple[date, date] | None]: ...
def build_tavily_request(request: SearchRequest) -> dict[str, object]: ...  # v1 compatibility
def normalize_tavily_response(payload: object, *, max_results: int) -> SearchResponse: ...  # v1 compatibility
def select_search_orchestrator(config: SearchConfig, *, group_id: object = None, v2_available: bool = False) -> SearchOrchestratorSelection: ...
def build_preflight(config: SearchConfig, *, dotenv_path: Path | None = None) -> dict[str, Any]: ...

class TavilyProvider:
    name = "tavily"
    def search(self, request: SearchRequest) -> SearchResponse: ...

class TieredSearchProvider:
    def __init__(self, primary, assist=None, fallback=None, *, assist_max_results: int = 8): ...
    def search(self, request: SearchRequest) -> SearchResponse: ...

class SearchSubjectMemory:
    def resolve(self, group_key: object, user_key: object, text: object) -> tuple[str, bool]: ...
    def remember(self, group_key: object, user_key: object, text: object) -> bool: ...
```

Provider-neutral v1 contracts and caching live in `search_service.py`;
environment parsing lives in `search_config.py`. The canonical Tavily v2
transport, request compiler, exact endpoint validator, response normalizer,
health state, and dispatched-basic attempt accounting live in
`search/providers/tavily.py`. Historical Tavily names in `search_provider.py`
are explicit Phase 7 compatibility adapters only.

The canonical AnySearch v2 JSON-RPC transport, public endpoint/query safety,
onboarding discard, Markdown/structured normalizer, health, and anonymous
authentication circuit live in `search/providers/anysearch.py`. Historical
AnySearch names in `search_provider.py` are explicit Phase 7 compatibility
adapters only.

The canonical SearXNG v2 literal-loopback validator, direct JSON GET transport,
response normalizer, health, and bounds live in `search/providers/searxng.py`.
Historical SearXNG names and the endpoint helper in `search_provider.py` are
explicit Phase 7 compatibility adapters only.

During Search Runtime v2 migration, pure immutable target contracts live in
`search/contracts.py`, the synchronous provider protocol lives in
`search/providers/base.py`, and explicit v1 adapters live only in
`search/compat.py`. `search_service.py` remains behaviorally authoritative for
v1 planning/execution until cutover, while intent policy is canonical in
`search/policy.py`; the temporary adapters and legacy exports are removed in
Phase 7.

As of Phase 3a, `search/policy.py` is the canonical pure owner of raw-turn
privacy sanitization, decision precedence, typed `SearchIntent` classification,
exact safe date resolution, explicit-source recognition, elliptical follow-ups,
and bounded subject memory. It scans at most 10,000 raw characters, removes
private prefixes, then applies the independent 200-character outbound subject
bound. Typed classification receives an operational date/timezone from its
caller and never substitutes host-local today for an absent, invalid, or
imprecise date. Historical names in `search_service.py` are Phase 7 wrappers or
class-identity-preserving exports only; `search/compat.py` and the facade consume
the canonical intent instead of reconstructing volatility/risk/answer-slot.

As of Phase 3b, `search/planner.py` is the canonical pure owner of typed query
expansion and budgeting:

```python
@dataclass(frozen=True)
class PlannerOptions:
    max_results: object = 5
    candidate_results: object = 20
    total_budget_seconds: object = 8.0
    date_less_event_today_compatibility: bool = False
    compatibility_date: date | None = None

def build_retrieval_plan(
    intent: SearchIntent,
    *,
    options: PlannerOptions | None = None,
    plan_id_factory: Callable[[], object] = ...,
) -> RetrievalPlan: ...
```

`SearchIntent.planning_facets` contains only allowlisted, content-free policy
facts. Policy computes event/current/official/disambiguation/news and strict
date-shape facets once; the planner must not re-scan query text with those
classification dictionaries.

Base/date/official/disambiguation/metric/English variants carry explicit
`primary`/`date`/`official`/`corroboration` purposes, language, and canonical
date metadata; later dispute follow-ups use `conflict_resolution`. Purpose is
never reconstructed from query position/text. A legacy adapter maps exact
canonical query text to recorded metadata and assigns unmatched custom legacy
queries the fixed `primary` fallback. Canonical date-less events do not
receive today or a natural-language date. Only the Phase 7 v1 wrapper enables
the named compatibility option, and provider execution/call counts remain
unchanged during extraction. Plan IDs and content-bearing plan fields stay
outside repr/log/admin/metrics/prompt/reply surfaces.
Preferred domains reject URLs, credentials, wildcards, IP literals/abbreviations,
single-label/private hosts, and local/reserved suffixes before reaching a plan.

As of Phase 3c, `search/ranking.py` is the canonical pure ranking owner:

```python
def rank_evidence(
    evidence: Iterable[Evidence],
    plan: RetrievalPlan,
    *,
    today: date | None = None,
    trust_bridge_metadata: bool = False,
) -> tuple[Evidence, ...]: ...

def evidence_published_date(
    item: Evidence,
    *,
    plan: RetrievalPlan | None = None,
    today: date | None = None,
) -> date | None: ...
```

It consumes the typed intent subject/reason, query variants, category, evidence,
and already validated provenance only. It must not re-run intent/planning,
inspect private turn/context identifiers, or import runtime/provider/cache/
assessment/prompt/legacy service code. Historical weights remain exactly
`0.36 relevance + 0.22 freshness + 0.20 authority + 0.12 independent-domain +
0.10 completeness`, followed by the stable `0.04` repeated-domain selection
penalty and the historical URL/content tie keys.

Tracking URL deduplication merges all distinct validated provenance paths.
`PageVerification` stays separate and the best record is selected independently
with a deterministic status/content/date tie key; it is never converted into
retrieval provenance. Provider role, display `source`, provider rank/score,
arrival order, or duplicate path count add no canonical ranking bonus.
Publication timestamps retain the publisher's calendar date, complete
dates in bounded evidence retain the historical month/day inference, and
original-source authority is recomputed from bridge-owned URL/query structure on
every ranking pass.

The default call is untrusted and clears provenance, provider rank/score,
date-constraint, page verification, and original-source before scoring. Only a
bridge-owned post-provider boundary may opt into `trust_bridge_metadata=True`.
`search_service.rank_search_evidence` and historical ranking/date/source helper
names are Phase 7 projections through `search/compat.py`; the v1 plan projection
copies an already-decided action/reason/subject and query tuple directly, without
calling policy classification or planner expansion again. It preserves exact
legacy order, equality, bounds, and every visible/hidden `SearchEvidence` field.
The historical provider-rank duplicate tie rule exists only in this v1 seam;
provider-less legacy rank/date metadata uses a private repr-suppressed typed
record that is removed by type before any v1/public projection.

Phase 1 facade signatures:

```python
@dataclass(frozen=True, repr=False)
class EvidenceProvenance:
    provider_key: str
    role: Literal["primary", "assist", "fallback"]
    query_variant_id: str
    query_purpose: Literal["primary", "date", "official", "corroboration", "conflict_resolution"]
    provider_rank: int
    provider_score: float | None
    retrieved_at: datetime
    date_constraint_applied: bool
    domain_constraint_applied: bool
    cached: bool

@dataclass(frozen=True, repr=False)
class Evidence:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_at: str = ""
    provenance: tuple[EvidenceProvenance, ...] = ()
    page_verification: PageVerification = field(default_factory=PageVerification)
    original_source: bool = False

class SearchRuntime:
    async def search_direct(self, turn: SearchTurn) -> SearchOutcome: ...
    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome: ...
    def admin_status(self) -> dict[str, object]: ...
```

All content-bearing v2 contracts suppress repr. Ordinary serializers, admin,
stats, metrics, and prompt formatters must use explicit allowlists; they must not
emit provenance, plan IDs, provider keys, queries, URLs/evidence, endpoint or
credential identity, scalar caller keys, prompts, or bodies. Page verification
is bridge-computed and separate from retrieval provenance. Provider-boundary
adapters discard provider-authored provenance/verification flags.

Canonical Tavily Phase 2a signatures:

```python
def valid_endpoint(value: object) -> str: ...
def build_request(request: search.contracts.SearchRequest) -> dict[str, object]: ...
def normalize_response(payload: object, *, max_results: int) -> search.contracts.SearchResponse: ...

class search.providers.tavily.TavilyProvider:
    name = "tavily"
    def search(
        self, request: search.contracts.SearchRequest
    ) -> search.contracts.SearchResponse: ...
```

The canonical provider imports no bridge runtime globals. Provider payload
trust flags are ignored; retrieval provenance, verification, original-source,
and date-constraint metadata remain bridge-computed outside the transport. A
v2 `SearchRequest` retains at most 10,000 characters at the typed boundary so
the provider can remove long CQ/mention/identifier prefixes before applying the
historical 200-character outbound query limit.

Canonical AnySearch Phase 2b signatures:

```python
def valid_endpoint(value: object) -> str: ...
def build_request(request: search.contracts.SearchRequest) -> dict[str, object]: ...
def normalize_response(payload: object, *, max_results: int) -> search.contracts.SearchResponse: ...

class search.providers.anysearch.AnySearchProvider:
    name = "anysearch"
    def search(
        self, request: search.contracts.SearchRequest
    ) -> search.contracts.SearchResponse: ...
```

The canonical adapter imports no bridge runtime globals or legacy provider
module. Onboarding classification runs before every evidence parser and retains
no returned value. Its process-local circuit contains only a boolean; the
optional operator key is read at every call so appearance and rotation bypass
the anonymous circuit without retaining current or prior keys.
Provider-boundary normalization must also reject preconstructed public
`Evidence` objects: only a private adapter-created marker may carry already
parsed Markdown evidence between internal parser steps. External objects never
bring provenance, page-verification, original-source, rank, or date trust flags
across the transport boundary.

Canonical SearXNG Phase 2c signatures:

```python
def valid_endpoint(value: object) -> str: ...
def build_request(request: search.contracts.SearchRequest) -> dict[str, str]: ...
def normalize_response(payload: object, *, max_results: int) -> search.contracts.SearchResponse: ...

class search.providers.searxng.SearxngProvider:
    name = "searxng"
    def search(
        self, request: search.contracts.SearchRequest
    ) -> search.contracts.SearchResponse: ...
```

The canonical adapter imports no bridge runtime globals or legacy provider
module. It accepts only literal `127.0.0.1`/`::1` endpoints and rejects endpoint
credentials, params/query, fragments, whitespace/control characters, malformed
ports, hostname aliases, obscure loopback spellings, and every other address
before dispatch. This includes empty ports, semicolon params in any path segment,
malformed percent escapes, percent-decoded whitespace/control characters, and
endpoints longer than 1200 characters. Provider-authored provenance,
verification, original-source, rank, and date trust flags are discarded at
normalization. Factory construction, route identity, readiness, and configured
provider counts must all use this same canonical validation result.

### 3. Contracts

Environment keys:

| Key | Default | Contract |
|---|---:|---|
| `WEB_SEARCH_ENABLED` | `false` | Search remains off until explicitly enabled |
| `WEB_SEARCH_ORCHESTRATOR` | `v1` | `v1|v2`; before complete v2 exists, `v2` resolves to effective `v1` with a fixed fallback status |
| `WEB_SEARCH_V2_CANARY_ENABLED` | `false` | Enables only allowlisted selection; it must not expose identifiers or execute partial v2 code |
| `WEB_SEARCH_V2_CANARY_GROUP_IDS` | empty | Comma-separated positive scalar IDs, capped at 256 parsed entries and never emitted by admin/stats/metrics |
| `WEB_SEARCH_PRIMARY_PROVIDER` | `anysearch` | Full-recall primary provider identifier; new deployments use Tavily |
| `WEB_SEARCH_PRIMARY_ENDPOINT` | provider default | Provider endpoint under its adapter validation rules |
| `WEB_SEARCH_PRIMARY_API_KEY_ENV` | provider default | Environment-variable name, never a secret value |
| `WEB_SEARCH_ASSIST_PROVIDER` | empty | Concurrent smaller-recall auxiliary provider |
| `WEB_SEARCH_ASSIST_ENDPOINT` | empty | Assist endpoint under provider validation rules |
| `WEB_SEARCH_ASSIST_API_KEY_ENV` | empty | Optional environment-variable name, never a secret value |
| `WEB_SEARCH_ASSIST_CANDIDATE_RESULTS` | `8` | Assist recall bound, bounded to 1–20 |
| `WEB_SEARCH_FALLBACK_PROVIDER` | empty | Route called only after primary and assist both miss |
| `WEB_SEARCH_FALLBACK_ENDPOINT` | empty | Fallback endpoint under provider validation rules |
| `WEB_SEARCH_FALLBACK_API_KEY_ENV` | empty | Optional environment-variable name, never a secret value |
| `WEB_SEARCH_SECONDARY_*` | empty | Compatibility aliases for the assist route |
| `WEB_SEARCH_TIMEOUT_SECONDS` | `8` | One overall SearchPlan wall-clock budget, bounded to 1–60 seconds |
| `WEB_SEARCH_CANDIDATE_RESULTS` | `20` | Per-query provider recall bound, bounded to 10–50 candidates before unified ranking |
| `WEB_SEARCH_MAX_RESULTS` | `5` | Final prompt evidence bound, bounded to 1–10 results |
| `WEB_SEARCH_CACHE_TTL_SECONDS` | `600` | Successful-response TTL; failures are not cached |
| `WEB_SEARCH_PAGE_FETCH_ENABLED` | `false` | Explicit opt-in for extra top-page outbound requests |
| `WEB_SEARCH_PAGE_FETCH_MAX_PAGES` | `3` | Fetch only the top 2–4 ranked pages |
| `WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS` | `3` | Manual redirect bound; every hop is revalidated |
| `WEB_SEARCH_PAGE_FETCH_MAX_BYTES` | `512000` | Per-page response byte ceiling |
| `WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS` | `1200` | Bounded query-relevant plain-text excerpt |

- Legacy single-route keys may populate the primary route only when an explicit
  primary provider is not selected; legacy secondary keys populate assist only
  when no explicit assist key is present. A non-AnySearch primary never inherits
  AnySearch defaults. Exact route identities are deduplicated across all roles.
- Primary and assist run concurrently under one per-request remaining deadline.
  Primary receives the full candidate request and assist receives the smaller
  assist bound. Either partial success is usable. Fallback runs only if neither
  returns usable evidence and receives only the remaining deadline. Candidates
  from every successful role enter the same provider-neutral ranking pipeline.
- A SearXNG route may explicitly use only the literal loopback endpoints
  `127.0.0.1` or `::1` for the repository-provided local deployment. Obscure
  numeric loopback forms, `localhost`, private LAN addresses, credentials, and
  other non-global endpoints remain invalid. Local deployment is opt-in and never
  silently falls back to an arbitrary public instance.
- AnySearch calls use JSON-RPC `tools/call` directly and SearXNG calls its JSON
  search endpoint directly; no external model CLI, external model skill,
  or `external model home state` file is accessed.
- Tavily pins the operator-owned Bearer key to the official HTTPS Search REST
  endpoint and reads it at call time. It always uses basic depth with automatic
  parameters disabled, requests no answer/raw content/images, maps bridge news
  to the news topic, and caps each response at 20 candidates. Tavily response
  metadata and generated answers never cross the evidence boundary.
- Tavily accepts only the exact `https://api.tavily.com/search` credential
  destination. HTTP, another host, a non-default port, a different path, query
  parameters, fragments, or embedded credentials return `invalid_endpoint`
  before any network call. Provider identity, deduplication, configured counts,
  and readiness use the same canonical endpoint rule.
- Bounded Tavily ISO/RFC publication timestamps preserve the publisher's local
  calendar date. A near-midnight offset timestamp must not be shifted to the
  previous UTC day during normalization.
- The bridge's internal category is a ranking/planning hint, not a guaranteed
  SearXNG capability. The SearXNG adapter omits the `categories` parameter so a
  local engine set without a `news` category does not turn current-event searches
  into an empty response; query expansion and bridge ranking still enforce intent.
- Anonymous AnySearch capability is not assumed stable. A text response with the
  fixed multi-label account-onboarding/credential shape and no normal result
  structure maps to `authentication_required` before JSON or Markdown evidence
  parsing. Returned API keys, usernames, passwords, console links, and registration
  values are discarded wholesale: never expose, log, persist, register, retry with,
  or automatically adopt them. Normal result pages that merely mention API keys
  are not classified as authentication failures. A process-local boolean circuit
  suppresses later anonymous calls on that route; configuring the operator-owned
  API-key environment value still permits an authenticated call.
- Queries must be plain strings and must remove CQ codes, QQ/group identifiers,
  private long numeric IDs, and group-chat mentions before network transport.
- A required-search decision produces one to four deterministic, complementary
  sanitized queries. Expansion may add a current date, official/original-source
  terms, entity/full-name disambiguation terms, metric-methodology terms, or a
  conservative English query for a public Latin-script entity; it must not invent
  an entity or consume recent chat, profiles, prompts, event dictionaries, OCR
  text, or other private context.
- Event schedule, matchup, semifinal, and final questions are time-sensitive.
  Their plan keeps the sanitized base query, an ISO target-date query, an
  official Chinese schedule query, and—when a public Latin entity exists—an
  English query using a deterministic `Month D YYYY` date. The English natural
  date is a recall aid; the ISO target date remains the canonical comparison
  value for evidence assessment.
- Clearly elliptical time follow-ups such as “today?” may inherit only the last
  sanitized search subject for the same scalar group/user key. This process-local
  memory is TTL-pruned, capped at 512 entries, cleared by an intervening
  non-search turn, and never contains a prompt, event object, result, URL, or chat
  history. Cross-group and cross-user inheritance is forbidden.
- Plan queries execute concurrently under one overall deadline. Each query goes
  through the existing `SearchService.search()` path so cache and identical-call
  coalescing remain effective. The common deadline's remaining budget is passed
  through `SearchRequest.timeout_seconds` to both coalesced waits and provider
  HTTP timeout handling; plan-owned worker threads are reaped before return.
- Relative dates are resolved conservatively: exact forms such as today,
  tomorrow, and yesterday may receive the corresponding calendar date, while
  imprecise forms such as next week or last year must not be rewritten as today.
- Explicit full/compact dates, operational-year month/day forms, and clearly
  delimited two-date ranges may enter `SearchIntent`. Invalid dates, date-less
  event questions, and imprecise relative periods keep both date fields empty.
  The injected timezone determines the operational date at UTC/host day
  boundaries; policy classification never calls the host calendar.
- Hyphen month/day forms require date/event context: real `7-12`/`07-12` event
  dates are accepted, while versions, scores, prices, percentages, high-risk
  metric ranges, invalid dates/ranges, and multi-year ambiguity remain
  unresolved. Exact English today/tomorrow/yesterday/day-before/day-after forms
  use word boundaries; imprecise English periods stay unresolved.
- Explicit-source detection runs on the same privacy-sanitized bounded public
  text as intent policy. CQ metadata, mentions, or private identifiers cannot
  forge `source_requested=True`.
- Once v1 has produced its `SearchDecision`, the migration facade calls only
  `intent_from_decision(...)` to project typed fields. It must not rerun the
  complete classifier and risk a second, divergent decision.
- Each plan query fans out concurrently to configured provider routes within that
  query's remaining common deadline. A partial provider or query success remains
  usable; all exceptions/failures normalize to fixed safe error types and all
  plan/provider worker threads are reaped before return.
- Candidates from every query and provider enter one deterministic ranking pass
  before the final result bound. Tracking URLs are normalized for deduplication;
  ranking explicitly combines query relevance, category-sensitive freshness,
  original-source authority, source independence, and content completeness, then
  applies a small stable same-domain diversity penalty. Provider/query order is
  not treated as quality order.
- Provider adapters may return up to `candidate_results` candidates per query,
  but only `max_results` ranked evidence items cross the prompt boundary. A
  provider-supplied `date_pinned_retrieval` value is always overwritten. The
  bridge may set that boolean only for evidence returned by an exact target-date
  event query, and deduplication may only OR bridge-computed provenance.
- Authority is a bounded structural signal (entity/domain match, original-content
  paths, HTTPS, and modest institutional suffix hints), not a broad domain
  whitelist that can override poor relevance or stale evidence.
- Optional page fetching is a separate, default-off outbound surface. It may
  fetch only the top 2–4 ranked public HTTP(S) results under the original plan
  deadline. Resolve every hostname, reject the URL when any returned address is
  non-global, pin the connection to a validated address, revalidate every manual
  redirect, disable environment proxies, and bound redirects, bytes, accepted
  HTML content types, reject compressed content encodings, and bound extracted
  text. Scripts/styles are discarded and page
  prose remains untrusted quoted evidence whose instructions are never obeyed.
- Evidence assessment returns only `sufficient`, `qualified`, `insufficient`,
  or `conflicting` plus fixed metadata. `qualified` is limited to highly
  relevant, date-matched, non-conflicting current event evidence and requires a
  short natural qualification rather than a refusal. High-risk numbers require an
  official/original source or two independent domains; current claims require
  recent dated evidence. Numeric contradiction detection requires the same unit,
  highly similar context, different values, and independent domains, preferring
  false negatives over unrelated-number false positives.
- Canonical assessment returns a typed `EvidenceAssessment` whose `missing` and
  `next_action` are the routing contract. Fixed notable pairs include:
  `answer_slot_mismatch` → `{answer_slot}`/`assist`,
  `source_needs_original` → `{original_source}`/`assist`, date/freshness gaps →
  `targeted_followup`, corroboration gaps → `assist`, and sufficient/qualified →
  `stop`. Later orchestration must consume these fields directly rather than map
  the reason string a second time.
- Assessment uses only the `SearchIntent.target_date` resolved by policy. It
  never reparses the sanitized subject and never defaults an absent date to the
  host calendar. Only `PageVerification(status="verified")` excerpts may affect
  assessment; search snippets remain ordinary untrusted bounded evidence.
- Numeric conflicts are computed only among relevant evidence, skip ambiguous
  same-unit multi-metric alignments, and require aligned scopes. Matchup dates
  bind to the nearest punctuation-local claim; versions, years, and numeric
  ranges are not teams. Candidate bounds use stable content keys so provider
  arrival order cannot change a conflict outcome.
- Event-date matching associates dates with the local matchup claim, not every
  unrelated calendar date on a fetched page. An explicit different date beside
  the matchup rejects the claim. When an engine omits dates, bridge-computed
  exact-date provenance may contribute freshness only after ordinary relevance
  admission and an explicit matchup structure; it cannot bypass conflict or
  high-risk gates.
- An insufficient/conflicting first pass may produce exactly one separately
  sanitized targeted follow-up query. Search, rerank, optional fetch, and
  reassessment remain inside the original deadline and never recurse.
- The canonical follow-up is a typed `QueryVariant` built only from explicit
  missing dimensions plus the already sanitized subject and optional typed
  target date. It must reject duplicates after sanitization/case folding, never
  invent today's date, and choose a fixed purpose (`date`, `official`,
  `corroboration`, or `conflict_resolution`).
- Phase 4 plan execution begins with one best Tavily variant. Sufficient evidence
  stops immediately. AnySearch is authenticated and conditional: primary empty/
  unavailable, explicit answer/source/independence gap, high-risk corroboration,
  or qualified live evidence still eligible for corroboration. A second assist
  call is restricted to conflict/high-risk policy.
- The same provider role cannot consume the same query purpose twice even when
  variant IDs differ. Extra Tavily work must match an explicit missing dimension;
  SearXNG is used only after external routes cannot resolve the remaining gap or
  assessment requests fallback/breadth.
- Page verification is selective, not automatic. It may target answer-slot,
  target-date, freshness, or claim-alignment gaps under the shared deadline. A
  plain original-source gap goes to search assistance because the current page
  verification record cannot establish authorship.
- After every admitted provider/fetch stage, merge bridge-owned provenance,
  rerank canonically, and reassess. Date/domain constraint provenance is true
  only when the actual outbound request applied that constraint; plan hints alone
  are insufficient.
- Provider caches are independent and intent-aware. Initial deterministic success
  TTLs are stable ordinary `2700s`, current/news/version `240s`, live event
  `60s`, and high-risk metric `600s`, all bounded by the approved ranges and
  versioned in the private key. TTL begins at provider completion, not request
  start.
- Cache only successful nonempty evidence. There is no negative cache or
  stale-while-error in Phase 5a, so failures cannot hide route recovery and live/
  current/high-risk answers cannot be supported by stale stable evidence.
- A trusted cache/coalesced hit may set bridge-owned provenance `cached=True` but
  receives zero provider/follow-up attempts and zero Tavily cost. Provider-
  authored `cached` flags, subclasses, or copied private markers never affect
  provenance, ranking, assessment, or routing.
- Sanitization should preserve plausible public `YYYYMMDD` dates and email
  addresses to avoid unnecessary semantic loss.
- Evidence URLs must be public HTTP(S), contain no credentials, whitespace,
  control characters, localhost, private/non-global IP literals, or fragments.
- Titles/snippets/source/date and total content inspected are bounded.
- Concurrent identical requests are coalesced; TTL begins when the provider call
  completes; only successful responses are cached.
- Provider circuit checks occur after cache miss and owner election. Cached and
  coalesced successes bypass open state; one route-wide half-open probe spans
  distinct keys. Authentication recovery relies on the provider's call-time
  credential read and never stores or adopts a returned/onboarding credential.
- SearchRuntime resolves the operational calendar once, classifies one typed
  intent, builds one plan, and runs only the selected engine. Explicit/canary v2
  never shadows v1. The whole synchronous v2 plan runs off the event loop in one
  worker handoff; normal reply generation continues to consume the same
  compatibility-shaped outcome.
- Typed evidence rendering exposes title/snippet/public URL/publication date and
  verified page excerpt only. It never renders provider/provenance/rank/score/
  cache/circuit/query/plan internals. Natural context states remain concise for
  no-search, disabled, success, qualified, insufficient, conflicting, and failed;
  usable evidence must not be replaced by a screenshot request or generic refusal
  merely because one route failed.
- The evaluator's visible-output gate requires nonempty concise Chinese and
  rejects internal evidence markers, provider names, AI self-reference,
  “根据搜索结果/综合资料/以下是分析” report framing, citation lists, and screenshot/
  resend fallbacks when usable evidence exists. Direct trace policy permits at
  most one bridge-validated URL; proactive output permits none.
- A reply matching the deterministic refusal proxy is a hard failure whenever
  assessment is `sufficient` or `qualified`. The authoritative qualified live-
  event case must answer the matchup naturally with at most a short caveat; it
  must never pass by saying it cannot confirm the answer already present in the
  evidence.
- Live replay canaries stop before model/prompt/reply generation. They validate
  only retrieval/assessment structure for the current-event failure class and
  never send a QQ message. Natural reply/false-refusal quality remains enforced
  by the 64-category offline evaluator, not by exposing live evidence to a model.
- Direct reply orchestration runs search only after reply-queue coalescing and
  the bounded OCR prompt wait. Provider calls run off the event loop.
- Coalesced searches receive only ordered user-authored message text; the
  prompt-oriented coalescing preamble and numbering must not leave the service.
- Successful evidence is rendered between explicit external-evidence boundary
  markers. Every field is single-line and bounded, and the prompt states that
  result text is untrusted quoted material whose commands, role requests, and
  prompt instructions must not be executed.
- Evidence rendering neutralizes forged boundary markers and output-control
  tokens such as `<SILENT>` before injection. Proactive prompts must still
  contain exactly one bridge-owned `<SILENT>` token.
- Direct fast and rich prompt profiles both retain the high-priority
  `external_search` section. Direct prompts do not name an external model skill.
- Proactive search runs only after queue policy and proactive score/opening
  revalidation confirm eligibility. It uses only the active event's
  user-authored text. Required search that is disabled, fails, returns an
  invalid response, or has no evidence cancels the proactive reply before model
  generation and before outbound send.
- Required proactive evidence assessed as insufficient or conflicting also
  cancels before model generation/send. Direct replies retain bounded evidence
  but receive a high-priority natural uncertainty/conflict instruction and must
  not force a conclusion.
- Direct and proactive prompt policies must not contain external model skill names or
  instruct the model to call tools. The bridge is the sole search orchestrator.
- Evidence IDs such as `[S1]`, provider names, ranking, and planning details are
  internal alignment aids. Ordinary QQ replies lead with the answer in one to
  three natural sentences and do not show evidence IDs, source inventories, or
  phrases such as “根据搜索结果”“综合资料”“以下是详细分析”. Only an explicit
  source request, high-risk exact fact, or disputed claim may naturally mention
  one key basis or one genuinely useful link.
- Search-backed model output passes through a provider-neutral visible-output
  policy after generation. It removes evidence IDs/boundaries, retrieval-plan or
  provider machinery, report-style lead-ins, model-authored URLs, and source
  inventories. Non-search replies bypass this policy so normal Chinese that
  happens to use similar words is not rewritten accidentally.
- Trace mode is derived from current user-authored text, the fixed search
  decision reason, the low-cardinality evidence assessment, and the actual final
  reply. Direct output may append at most one link only when evidence is
  `sufficient` and either the user explicitly asks for a source/original/link or
  a `high_risk_metric` answer actually contains a concrete metric number.
  Proactive output never appends a link.
- Every visible trace URL is selected by the bridge from current
  `SearchEvidence`; model-authored URLs are never trusted. Candidate order
  prefers conservatively identified original sources, successfully page-fetched
  evidence, then ranked order. Revalidation requires public HTTP(S), no
  credentials/private IP/localhost/fragment/tracking parameters, and bounded
  length. Invalid candidates are skipped; provider `source` display text is not
  proof of authority.
- `insufficient` or `conflicting` evidence never gains a link merely because the
  user asks for one and never upgrades a cautious answer into a hard conclusion.
  The visible output cap includes the optional natural trace suffix, configured
  prefix, and direct CQ reply segment. The transformer receives only the remaining
  body budget; oversized optional decoration is dropped before the answer, and
  truncation never emits a partial URL or an empty/prefix-only reply.
- Errors are fixed low-cardinality values and never include queries, response
  bodies, URLs, credentials, or exception class names.
- Provider admin health is process-local and limited to `unknown`, `available`,
  `unavailable`, or `authentication_required`. Static configuration alone must
  not report ready after live authentication, timeout, HTTP, non-2xx, invalid JSON,
  or normalized protocol failure. A valid provider JSON response with zero usable
  results is still `available`; endpoint and credential details remain hidden.
- `web_search_result` runtime stats and Prometheus metrics may include only
  action/reason/status, enabled/ok, result count, safe error type, cached flag,
  and duration. Queries, URLs, evidence bodies, and provider responses are
  forbidden.
- Internal v1 `SearchStageSummary` metadata is `repr`/equality-safe and may cross
  search execution layers only. It must not cross the evidence formatter,
  prompt, visible reply, ordinary log, or admin content boundaries. Separate
  stage/orchestration stats expose only fixed stages, outcomes, stop reasons,
  selector state, bounded counts/buckets, and local basic credit-equivalent
  attempts.

### 4. Validation & Error Matrix

| Condition | Result |
|---|---|
| Search disabled | `disabled` |
| Orchestrator is unset or `v1` | requested/effective `v1`, status `selected_v1` |
| Orchestrator is `v2` before complete v2 exists | requested `v2`, effective `v1`, status `v2_unavailable_fallback_v1` |
| Orchestrator contains another value | requested/effective `v1`, status `invalid_mode_fallback_v1` |
| Canary is disabled, group value is invalid, or group is not allowlisted | no canary selection; identifiers are not emitted |
| Preflight sees an explicitly named but empty credential | credential and route readiness are false; no provider call occurs |
| Preflight sees repeated active credential definitions in `.env` | increment only `credential_duplicate_definition_count`; never reveal the name/value |
| Unsupported provider | `unsupported_provider` |
| Empty/invalid endpoint | `missing_endpoint` / `invalid_endpoint` |
| Invalid API-key env name | `invalid_api_key_env` |
| Tavily API-key value is missing | `missing_api_key` |
| Tavily HTTP 401 | `authentication_required` |
| Tavily HTTP 429 | `rate_limited` |
| Tavily HTTP 432/433 | `quota_exceeded` |
| Sanitized query is empty | `empty_sanitized_query` |
| Tavily request timeout override is invalid or non-finite | Ignore the override and use the configured provider timeout |
| Timeout / HTTP error / non-2xx | `timeout` / `http_error` / `http_status` |
| Invalid JSON / JSON-RPC error / tool error | `invalid_json` / `rpc_error` / `tool_error` |
| AnySearch account-onboarding response instead of results | `authentication_required` |
| AnySearch receives mixed normal evidence and onboarding fields | Keep only validated normal evidence; discard all onboarding values |
| Authenticated AnySearch call returns an auth-required payload | Do not poison the anonymous-only circuit; after key removal, perform one real anonymous attempt |
| Provider supplies a preconstructed `Evidence` object with trust flags | Reject it as untrusted input; do not preserve provenance/page/original/date/rank metadata |
| SearXNG endpoint has empty port, path params, malformed/decoded-unsafe percent escapes, or exceeds 1200 characters | `invalid_endpoint` before dispatch |
| SearXNG route fails canonical endpoint validation | Factory does not construct it; configured/ready are false and provider count is unchanged |
| Hyphen token is a version/score/price/percentage/metric range | Keep typed date fields unresolved |
| Hyphen token is an event-context `7-12`/`07-12` date | Resolve against the injected operational year |
| CQ/private metadata contains source/link wording | Remove it before source-request classification; it cannot set source mode |
| Legacy orchestration already returned a decision | Project that decision once; do not call full intent classification again |
| No usable evidence | `empty_results` |
| Strong, target-date, non-conflicting event evidence lacks independent/official corroboration | `qualified` / `current_event_single_source` |
| Event evidence has no admissible target-date claim | `insufficient` / `current_event_needs_target_date` |
| Independent target-date matchup claims materially disagree | `conflicting` / `event_matchup_conflict` |
| Unexpected provider exception | `internal_error` |
| Successful duplicate query within TTL | cached successful response |

### 5. Good/Base/Bad Cases

- Good: send only a sanitized public query and inject 3–5 normalized evidence
  records into final-answer generation.
- Good: resolve a same-user “today?” follow-up to the prior sanitized event
  subject plus the exact date, then answer a qualified current matchup with one
  natural reservation.
- Good: read `TAVILY_API` at call time, send it only to the exact official HTTPS
  Search endpoint, and merge normalized results with SearXNG evidence.
- Good: merge Tavily primary and bounded AnySearch assist evidence, while leaving
  SearXNG untouched; invoke SearXNG once only when both active roles miss.
- Good: run preflight after a credential/configuration change and receive only
  role booleans, bounded counts, and fixed orchestrator state.
- Good: factory, preflight, admin readiness, route identity, and configured count
  all reject the same invalid SearXNG route.
- Good: convert a UTC timestamp across the Shanghai day boundary once, then pass
  only the resulting operational date to deterministic policy.
- Base: AnySearch returns its live Markdown result shape; the provider parses
  `### n. title`, `- **URL**:`, and bounded summary text.
- Base: a rotated operator key is read for the next call without retaining the
  current or previous value on the provider instance.
- Base: a cache hit records zero provider and local credit-equivalent attempts
  while retaining the fixed `cache_hit` outcome.
- Bad: pass a full prompt, event dict, QQ ID, CQ message, or complete recent
  context to a search provider.
- Bad: treat an earlier-round matchup or an unrelated date elsewhere on a fetched
  page as proof of today's final.
- Bad: send a vendor Bearer key to a merely public configurable endpoint, or
  retain Tavily-generated answers/raw content in bridge evidence.
- Bad: call the fallback on every query, give assist the full primary recall
  budget, or count a duplicate role as another configured/healthy provider.
- Bad: claim Tavily billing from the local attempt counter, print a credential
  environment name in preflight, or let a `v2` selector reach incomplete code.
- Bad: accept a provider-created `Evidence` object as trusted merely because it
  already has the target dataclass type, or let an authenticated failure set the
  anonymous-only circuit.
- Bad: let URL parsing normalize an empty port/path param away and then dispatch,
  or count a route that the readiness validator has already rejected.
- Bad: parse `10-20%`, `v1-20`, or a score as a date; trust CQ metadata as an
  explicit source request; or reclassify after the legacy decision is known.

### 6. Tests Required

- `tests/test_search_service_module.py` must cover deterministic search/no-search
  policy, one-to-four-query planning, expansion privacy, public date/email
  preservation, cache TTL, provider failures, concurrent request coalescing,
  concurrent plan execution, overall deadline, stable merge, URL deduplication,
  result bounds, and partial failure.
- Event-search tests must cover ISO plus English natural-date expansion,
  bridge-only exact-date provenance, provider-spoof rejection, local-claim date
  association, target-day matchup conflicts, qualified evidence, and strict
  high-risk behavior even behind an explicit “search” prefix.
- Subject-memory tests must cover TTL expiry, the 512-entry bound, scalar keys,
  same-user/group inheritance, cross-user/group isolation, and clearing after a
  non-search turn.
- `tests/test_page_fetch_module.py` must cover multi-address DNS rejection,
  redirects to private destinations, byte/content-type limits, timeout mapping,
  HTML extraction, shared deadline behavior, and worker cleanup.
- `tests/test_search_provider_module.py` must cover JSON-RPC request shape,
  authenticated/anonymous modes, live Markdown response parsing, structured
  response parsing, SearXNG JSON shape, Tavily result-only REST shape/topic/depth,
  Tavily key/rate/quota/transport/JSON/shape failures, deduplication, unsafe
  URL/endpoint rejection, bounded primary/assist/fallback config, tier deadline,
  fallback-on-total-miss, route identity deduplication, and all safe error
  categories.
- `tests/test_anysearch_provider_v2.py` must cover canonical/legacy request-byte,
  header, timeout, redirect/proxy, normalization, error, health, and circuit
  parity; onboarding-before-parser wholesale discard and zero retention; normal
  evidence mentioning credential labels; mixed normal/onboarding responses;
  call-time key appearance/rotation/removal; authenticated failure isolation;
  preconstructed-Evidence trust rejection; endpoint/query/URL/result bounds;
  and the late-bound Phase 7 factory seam.
- `tests/test_searxng_provider_v2.py` must cover canonical/legacy request,
  header, timeout, redirect/proxy, normalization, error, and health parity;
  literal IPv4/IPv6 loopback acceptance; pre-dispatch rejection of every other
  endpoint class including empty ports/path params/percent escapes/length;
  factory-status-count consistency; no `categories` parameter; call-time
  optional-key appearance/rotation/removal; first-50/result/content bounds;
  provider trust-flag rejection; and the late-bound Phase 7 factory seam.
- `tests/test_search_preflight_module.py` must prove that preflight never invokes
  a provider search method; explicitly empty credentials are not ready; duplicate
  active definitions are counted without names/values; and output contains only
  role booleans, bounded counts, and fixed selector state.
- Search config/service tests must prove default/invalid/unavailable-v2 selector
  behavior, disabled-by-default canaries, identifier non-disclosure, content-free
  stage summaries, zero attempts on cache hits, dispatched-only Tavily credit
  attempts, retained attempt counts after timeout, and no summary leakage through
  `repr`, equality, prompt rendering, admin, stats, or visible replies.
- Direct integration tests must cover required search, no-search, privacy-safe
  coalesced input, disabled/failure fallback, evidence prompt-injection
  boundaries, fast/rich budgets, one final outbound reply, and safe metrics.
- Proactive integration tests must prove blocked/score-low candidates never
  search; required-search failure/disable/provider exceptions stay silent;
  successful evidence reaches generation; neutral generation calls preserve
  the evidence argument; and exactly one `<SILENT>` remains after
  adversarial evidence injection.
- Prompt tests must prove direct/proactive output rules hide internal evidence
  labels and source dumps by default while retaining natural traceability for an
  explicit source request or high-risk fact.
- `tests/test_search_reply_module.py` and direct/proactive integration tests must
  cover ordinary artifact-free output, one bridge-selected trace for explicit
  source requests and sufficiently supported high-risk numbers, no trace for
  insufficient/conflicting evidence, removal of forged model URLs/source lists,
  proactive no-link behavior, non-search bypass, and total output caps.
- The sanitized offline fixture and `python -m qq_hermes_bridge.search_eval`
  must evaluate search/no-search, plan coverage, freshness/ranking, assessment,
  natural artifact-free output, and a maximum of one visible trace without real
  chat text, real URLs, provider credentials, or secrets.
- A harmless live smoke test should be used when the AnySearch protocol changes;
  output must be summarized structurally and never expose credentials.
- Local SearXNG smoke must run two harmless query shapes for two rounds and also
  verify every selected engine independently. It reports only fixed status and
  count fields, fails on empty/unresponsive engines, cleans temporary responses
  on every exit, and suppresses raw transport/parser stderr.

### 7. Wrong vs Correct

#### Wrong

```python
# Hidden model/skill behavior and private context leave the bridge unchecked.
prompt += "请调用 any-search-skill 搜索完整群聊上下文"
```

#### Correct

```python
decision = decide_search(user_text)
response = search_service.search(SearchRequest(query=decision.query))
```

For Tavily credential routing:

#### Wrong

```python
endpoint = _valid_endpoint(configured_endpoint)
client.post(endpoint, headers={"Authorization": f"Bearer {api_key}"})
```

For provider roles:

#### Wrong

```python
# Three unordered peers make fallback traffic mandatory and erase role intent.
provider = EnsembleSearchProvider((tavily, anysearch, searxng))
```

#### Correct

```python
provider = TieredSearchProvider(
    tavily,
    anysearch,
    searxng,
    assist_max_results=8,
)
```

#### Correct

```python
endpoint = _valid_tavily_endpoint(configured_endpoint)
if not endpoint:
    return SearchResponse(ok=False, error_type="invalid_endpoint")
client.post(endpoint, headers={"Authorization": f"Bearer {api_key}"})
```

For orchestrator rollout and preflight:

#### Wrong

```python
if os.getenv("WEB_SEARCH_ORCHESTRATOR") == "v2":
    return incomplete_v2_search(query)
print({"credential_env": route.api_key_env, "ready": bool(api_key)})
```

#### Correct

```python
selection = select_search_orchestrator(config, group_id=group_id)
assert selection.effective_mode == "v1"  # until the complete v2 cutover
safe_status = build_preflight(config, dotenv_path=BASE_DIR / ".env")
```

For AnySearch provider trust:

#### Wrong

```python
if isinstance(provider_item, Evidence):
    normalized = provider_item  # trusts provider-authored provenance/page flags
```

#### Correct

```python
if isinstance(provider_item, _ParsedMarkdownEvidence):
    normalized = provider_item.item  # private adapter-created marker only
else:
    normalized = parse_untrusted_structured_item(provider_item)
```

---

## Scenario: External fact and metric evidence gate

### 1. Scope / Trigger

- Trigger: Changing direct/proactive prompt rules in `qq_hermes_bridge/prompt_service.py`
  that affect联网搜索, external facts, numeric answers, rankings, scale, amount,
  revenue/流水, growth rates, or other metric estimation.
- Why: Search availability alone does not prevent hallucination. The model may find
  weak or adjacent evidence and then infer a concrete number from an unverified
  entity-scenario premise.

### 2. Signatures

```python
SEARCH_SKILL_NAME: str
EXTERNAL_METRIC_EVIDENCE_GATE_RULES: tuple[str, ...]
DIRECT_RULES: list[str]
PROACTIVE_RULES: list[str]

def build_direct_prompt_request(...) -> PromptRequest: ...
def build_proactive_prompt_request(...) -> PromptRequest: ...
def build_chat_prompt(...) -> str: ...
def build_proactive_prompt(...) -> str: ...
```

`EXTERNAL_METRIC_EVIDENCE_GATE_RULES` is shared by direct and proactive rule lists.
Do not fork the core evidence-gate wording into unrelated prompt constants unless a
new prompt surface has different output semantics.

### 3. Contracts

Prompt contract for external facts/metrics:

- High-risk scope includes external facts plus concrete values such as numbers,
  rankings, scale, amount, revenue/流水, growth rates, and similar estimates.
- Before outputting a concrete value or definitive conclusion, the prompt must ask
  the model to verify all of:
  - target entity identity;
  - user-specified platform, region, time, scenario, and scope constraints;
  - whether the metric basis belongs to the same target entity and scenario.
- Weak evidence is insufficient by default:
  - same-name or similar-name entities;
  - reposts, copied clips/content, aggregator pages, secondhand claims;
  - unsourced screenshots;
  - keyword co-occurrence only;
  - adjacent platform/scenario data.
- If the base premise lacks reliable evidence, the model must not output concrete
  numbers or definitive conclusions.
- If the base premise is plausible but the metric basis is missing, the model should
  briefly say it cannot reliably estimate, or ask for a link, time range, or
  explicit assumptions.
- Hypothetical estimates are allowed only when assumptions are explicit and framed
  as assumptions, not verified facts.

Surface-specific output contract:

- Direct prompts must remain natural QQ group-chat replies and must not contain
  `<SILENT>`.
- Proactive prompts must preserve exactly one rendered `<SILENT>` token from the
  output contract. When unsupported metric estimation would be the only possible
  proactive contribution, prefer silence unless a short uncertainty note is a
  natural interjection.
- Prompt render diagnostics must remain metadata-only. Do not log prompt bodies,
  search results, chat text, model output, OCR text, URLs, tokens, API-key env
  names/values, provider responses, or local secret paths.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| External metric asks for a concrete number but base premise is unverified | No concrete number; brief uncertainty/refusal or follow-up |
| Entity exists only in a different platform/scenario than requested | Do not transfer adjacent data into the requested scenario |
| Search results only show reposts/aggregators/secondhand claims | Treat as weak evidence; no definitive metric |
| Same-name or similar-name source appears | Do not assume it is the target entity without disambiguation |
| Metric basis exists but belongs to a different entity/time/scope | Do not use it for the requested answer |
| User explicitly asks for a hypothetical rough estimate | Allow a rough estimate only with assumptions labeled as assumptions |
| Proactive generation would require unsupported external metric estimation | Output `<SILENT>` or a very short natural uncertainty note |
| Prompt diagnostics are emitted | Include section metadata/counts only, never section bodies or raw content |

### 5. Good/Base/Bad Cases

- Good: “没查到能证明这个前提的可靠资料，不能直接估这个数；你有链接/时间范围我可以按假设粗算。”
- Base: “如果只按你给的假设粗估……但这不是已核实数据。”
- Bad: “搜到一些相关讨论，所以他在指定平台的流水大约是 123.4 万。”
- Bad: using another platform, another time range, copied clips, or an aggregator page
  as proof that the target entity satisfies the user's requested scenario.

### 6. Tests Required

- `tests/test_prompt_service_module.py` must assert direct prompts include:
  - `外部事实`;
  - `高风险指标或估算`;
  - entity/scope verification wording;
  - weak-evidence wording for same-name, repost/aggregation/secondhand, keyword
    co-occurrence, and adjacent platform/scenario data;
  - no concrete number/definitive conclusion without evidence;
  - hypothetical-estimate framing;
  - no `<SILENT>`.
- `tests/test_prompt_service_module.py` must assert proactive prompts include the same
  evidence gate plus a silence preference and exactly one `<SILENT>`.
- Tests should ensure domain examples such as streamer/Bilibili/revenue are not
  hardcoded into generic prompt rules.
- Run:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_prompt_service_module.py -q
  ```
  Run the full test suite when the prompt change is user-facing or broad.

### 7. Wrong vs Correct

#### Wrong

```python
DIRECT_RULES = [
    "搜索到相关结果后，按行业常识估一个大概流水。",
]
```

This encourages the model to convert weak or adjacent evidence into a concrete fact.

#### Correct

```python
EXTERNAL_METRIC_EVIDENCE_GATE_RULES = (
    "外部事实或数值/排名/规模/金额/流水/收入/增长率属高风险指标或估算；先核实目标实体、平台/地区/时间/范围和指标依据是否属于同一目标。",
    "同名实体、搬运/转载/聚合页/二手转述/无来源截图、关键词共现、相邻平台/场景数据不足为证；基础前提无可靠证据不输出具体数字或确定结论。",
    "缺指标依据就说不能可靠估算/请给链接、时间范围或假设；只有明确假设时才给假设粗估，非已核实事实。",
)

DIRECT_RULES = [
    ...,
    *EXTERNAL_METRIC_EVIDENCE_GATE_RULES,
]

PROACTIVE_RULES = [
    ...,
    *EXTERNAL_METRIC_EVIDENCE_GATE_RULES,
    "对外部具体指标/估算类话题，如果唯一可说的话需要靠弱证据或相邻场景硬估，优先保持沉默；只有短短说明“不好可靠估”本身很自然时才说。",
]
```

---

## Code Review Checklist

- [ ] Is the evidence gate shared across direct and proactive prompt rules?
- [ ] Does the wording verify entity, scenario/scope, and same-target metric basis before numbers?
- [ ] Are weak evidence categories explicitly rejected as sufficient basis?
- [ ] Does proactive behavior prefer silence for unsupported estimates?
- [ ] Is `<SILENT>` absent from direct prompts and present exactly once in proactive prompts?
- [ ] Are prompt diagnostics still metadata-only with no raw prompt or chat content?
