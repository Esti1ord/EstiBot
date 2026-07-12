# Search Runtime v2 Phase 2a: Tavily adapter

Tavily request compilation, exact credential-destination validation, HTTP
transport, response normalization, process-local health, and local basic-attempt
accounting now live in `qq_hermes_bridge/search/providers/tavily.py`.

The canonical adapter accepts and returns the immutable v2 search contracts.
It reads the configured operator key at call time and sends it only to the exact
official Search endpoint. Requests retain the established basic-depth,
result-only JSON and timeout behavior. Provider-authored provenance, page,
date-constraint, rank, and original-source flags are ignored.

`qq_hermes_bridge/search_provider.py` still exports the historical Tavily class,
builder, normalizer, and endpoint helper. These are explicit compatibility
adapters: legacy requests are sanitized in the historical order, converted to
v2, executed by the canonical provider, and converted back with every public v1
field and execution-summary field preserved. The provider factory deliberately
keeps its late-bound historical class lookup so existing bridge tests and
monkeypatches continue to work. These exports are scheduled for removal with
the remaining v1 compatibility layer in Phase 7.

AnySearch, SearXNG, provider ordering, fan-out, fallback, caching, ranking,
assessment, prompts, metrics semantics, and visible replies are unchanged in
this phase.
