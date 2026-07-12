# Search Runtime v2 Phase 1 boundary

Phase 1 adds a typed boundary around the existing search implementation. It is
an architecture change, not a search-policy change: v1 still decides whether to
search, builds and executes queries, calls Tavily/AnySearch/SearXNG, caches,
ranks, assesses, fetches pages, emits telemetry, and renders the existing prompt
context.

## New modules

- `qq_hermes_bridge/search/contracts.py` contains frozen, bounded intent,
  query-variant, retrieval-budget, plan, provenance, page-verification,
  evidence, assessment, request/response, turn, outcome, and execution-summary
  contracts. Content-bearing and route-bearing objects hide their repr.
- `qq_hermes_bridge/search/providers/base.py` defines the synchronous
  provider-neutral `search(SearchRequest) -> SearchResponse` protocol. No
  transport moved in this phase.
- `qq_hermes_bridge/search/compat.py` explicitly converts between current v1
  dataclasses and the new contracts. It retains multi-route provenance at a
  bridge-owned boundary, keeps page verification separate, and rejects
  provider-authored trust flags by default.
- `qq_hermes_bridge/search/runtime.py` exposes the v1-backed `SearchRuntime`
  facade.

## Runtime seam

`qq_hermes_bridge.runtime` exposes one `WEB_SEARCH_RUNTIME` global. Direct and
proactive orchestration, bounded subject memory, evidence formatting, and admin
status all reach v1 through this object. Because root `bridge.py` still executes
`runtime.py` with `exec(..., globals())`, tests and operational callers can
replace `bridge.WEB_SEARCH_RUNTIME` and every routed path observes it.

The facade uses late-bound v1 callbacks so existing tests that replace
`WEB_SEARCH_SERVICE`, `WEB_SEARCH_PROVIDER`, or other compatibility globals keep
working. These callbacks, the old orchestration/formatting exports, the
`_search_subject_memory` alias, and v1 adapters are explicitly temporary and are
removed in Phase 7.

## Privacy boundary

Queries, URLs, evidence, provenance, provider keys, provider ranks, opaque plan
IDs, page excerpts, group/user keys, prompts, endpoint identities, credentials,
and response bodies do not enter repr, admin state, runtime stats, metrics, or
ordinary visible serialization. Existing allowlisted prompt evidence formatting
still receives only the same bounded v1 fields as before.

## Verification

The focused contract test proves frozen/bounded construction, repr suppression,
multi-provenance deduplication, page-verification separation, spoof rejection,
lossless v1 round trips, the synchronous provider protocol, and root facade
monkeypatching across direct/proactive/admin/formatting paths. Full regression
and the offline evaluator remain the phase-exit gates.
