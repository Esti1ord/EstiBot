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

This adapter is now the only AnySearch implementation. Production requires the
operator-owned credential to be non-empty before the canonical stack is ready;
the provider still rereads it at call time for rotation and revocation. There is
no forwarding provider module, conversion layer, or duplicate assist storage.
