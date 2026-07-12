# Integrate Tavily search provider

## Goal

Add Tavily as a bridge-owned AI-oriented web-search provider alongside the local
SearXNG route, increasing recall and freshness without reintroducing Hermes,
leaking private content, or making Tavily availability a single point of failure.

## Requirements

- Add a provider-neutral `tavily` route using the official Search REST endpoint.
- Read the operator-owned key from the configured environment variable at call
  time. The existing local key name is `TAVILY_API`.
- Use Bearer authentication and never include the key in repr, logs, metrics,
  admin state, exceptions, or response objects.
- Default to `search_depth=basic` with `auto_parameters=false` for predictable
  one-credit requests.
- Request results only: no Tavily answer, raw content, images, or usage payload.
- Map bridge `news` category to Tavily `topic=news`; otherwise use `general`.
- Normalize result title, URL, content, and optional publication date into the
  existing `SearchEvidence` contract.
- Cap Tavily `max_results` at the official maximum of 20 even when the bridge
  candidate bound is higher.
- Keep SearXNG and Tavily partial failures independent within the ensemble.
- Add fixed content-safe mappings for missing key, authentication, rate limit,
  quota, timeout, HTTP, JSON, and response-shape failures.
- Configure the local `.env` to retain SearXNG primary and add Tavily secondary.
- Preserve natural reply and existing evidence assessment policies.

## Acceptance Criteria

- [x] A valid Tavily request uses the official endpoint, Bearer header, sanitized
  query, basic depth, bounded results, and no answer/raw/image options.
- [x] General and news categories map correctly.
- [x] Valid results join SearXNG results through existing dedupe/ranking.
- [x] Missing/invalid key and all relevant HTTP/shape failures return fixed safe
  error types without response content.
- [x] Provider/config/admin repr and runtime observability contain no key, query,
  URL, result content, endpoint, or response body.
- [x] A live content-safe Tavily smoke reports only status/count/health metadata.
- [x] A live ensemble search remains usable when either Tavily or SearXNG fails.
- [x] Full tests, offline evaluator, compilation, and diff checks pass.
- [ ] The restarted bridge reports both providers configured/ready and stays
  healthy.

## Definition of Done

- Unit and integration tests cover request, response, config, failures, privacy,
  ensemble partial success, and runtime health.
- Official API behavior is verified using the configured operator key without
  exposing search content or credentials.
- Documentation and executable code-spec contracts are updated.
- Changes are committed, service restarted, task archived, and worktree clean.

## Technical Approach

Implement `TavilyProvider` beside the existing AnySearch and SearXNG adapters.
Use the existing `EnsembleSearchProvider`, `SearchService`, SearchPlan execution,
ranking, evidence assessment, prompt boundary, and natural reply renderer.

## Decision (ADR-lite)

**Context**: Tavily is optimized for agent retrieval but is paid and externally
hosted. The bridge already has a verified local provider and provider-neutral
aggregation.

**Decision**: Add Tavily as a basic-depth secondary evidence provider. Do not use
Tavily answer synthesis or raw content, and do not replace SearXNG.

**Consequences**: Recall should improve while local fallback remains available.
A four-query SearchPlan can consume up to four Tavily credits; future work may add
explicit cost budgets if usage requires tighter control.

## Out of Scope

- Tavily Extract, Crawl, Map, or Research APIs.
- Tavily-generated final answers.
- Advanced-depth or automatic-depth selection.
- Sending full chat history, prompts, OCR content, or provider evidence back to
  Tavily.
- Reintroducing Hermes participation.

## Research References

- [`research/tavily-api-contract.md`](research/tavily-api-contract.md) — official
  request/response, cost, provider design, and error mapping.

## Technical Notes

- Expected modules: `search_config.py`, `search_provider.py`, safe error enums,
  tests, `.env.example`, README, and prompt/error-handling specs.
- The local `.env` is untracked and will be updated without exposing its key.
- Independent verification: 592 tests passed; all 15 offline evaluator categories
  and dimensions scored 1.0; live Tavily smoke returned available/ready with one
  result; both providers contributed to the live ensemble. The bearer key is
  pinned to the exact official HTTPS endpoint before any network call.
