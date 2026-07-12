# Search Runtime v2 Phase 2b: AnySearch adapter

AnySearch JSON-RPC request compilation, public endpoint validation, optional
operator authentication, HTTP transport, response normalization, process-local
health, and the anonymous authentication circuit now live in
`qq_hermes_bridge/search/providers/anysearch.py`.

The canonical adapter accepts and returns immutable v2 search contracts. It
reads the configured operator key at call time, disables environment proxy
inheritance for its internal client, refuses redirects, and preserves the
historical query, timeout, result, structured JSON, Markdown, URL, date, and
deduplication bounds.

Anonymous onboarding is a separate protocol state, not search evidence. The
adapter recognizes only the fixed multi-label credential/account shape when no
normal result structure exists. That check runs before JSON or Markdown evidence
parsing, and the complete result object is then abandoned. Returned keys,
usernames, passwords, console links, endpoints, and registration values are
never exposed, retained, logged, persisted, retried, registered, or adopted.
The anonymous circuit stores only one boolean. A configured operator key that
appears or rotates bypasses the anonymous circuit because the environment value
is read fresh for every call; neither current nor previous keys become provider
state.

`qq_hermes_bridge/search_provider.py` still exports the historical AnySearch
class, builder, and normalizer as explicit Phase 7 compatibility adapters.
Legacy requests retain sanitize-before-bound behavior, conversions go through
`search/compat.py`, and the provider factory deliberately keeps its late-bound
historical class lookup for existing monkeypatches. A content-free private
boolean mirror remains only for historical compatibility introspection and does
not control the canonical circuit.

Tavily, SearXNG, provider ordering, fan-out, fallback, caching, ranking,
assessment, telemetry, prompts, and visible replies are unchanged in this phase.
