# Search Runtime v2 Phase 2a: Tavily adapter

Tavily request compilation, exact credential-destination validation, HTTP
transport, response normalization, process-local health, and local basic-attempt
accounting now live in `qq_hermes_bridge/search/providers/tavily.py`.

The canonical adapter accepts and returns the immutable v2 search contracts.
It reads the configured operator key at call time and sends it only to the exact
official Search endpoint. Requests retain the established basic-depth,
result-only JSON and timeout behavior. Provider-authored provenance, page,
date-constraint, rank, and original-source flags are ignored.

This adapter is now the only Tavily implementation. There is no forwarding
provider module, conversion layer, or alternate in-process search engine.
`search/stack.py` composes it as the sole primary route beneath the canonical
per-route cache/single-flight/circuit boundary.
