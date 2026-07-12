# Search Runtime v2 Phase 1 boundary

This document records the first typed-boundary milestone. That migration phase
is complete; the current service no longer contains the former engine,
conversion layer, provider factory, callbacks, or response-level cache.

The surviving contracts introduced here are:

- frozen bounded intent, query, budget, plan, provenance, verification,
  evidence, assessment, request/response, turn/outcome, and execution-summary
  objects in `qq_hermes_bridge/search/contracts.py`;
- the synchronous provider-neutral protocol in `search/providers/base.py`;
- one canonical `SearchRuntime` facade exposed as `WEB_SEARCH_RUNTIME`;
- the root `bridge.py` `exec(..., globals())`, repository-root `BASE_DIR`, and
  facade-replacement behavior required by deployment and monkeypatch tests;
- strict privacy for queries, URLs, evidence, provenance, provider routing,
  plan IDs, page excerpts, identifiers, prompts, endpoints, credentials, and
  response bodies.

Current execution is v2-only: typed policy and planning feed one plan-level
orchestrator with Tavily primary, conditional authenticated AnySearch assist,
literal-loopback SearXNG fallback, per-route cache/circuit composition, bounded
rendering, and natural visible reply policy.

Verification now lives in canonical module tests,
`tests/test_search_architecture_v2_only.py`, runtime direct/proactive integration,
the full suite, and the strict 64-category evaluator.
