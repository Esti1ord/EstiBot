# Search v2 Phase 2a — Tavily adapter split

## Goal

Move Tavily request compilation, exact endpoint validation, HTTP transport,
response normalization, health state, and local basic-attempt accounting into
`qq_hermes_bridge/search/providers/tavily.py` behind the Phase 1 provider
contract, with exact v1 behavior and request-shape parity.

## Requirements

- Make `search/providers/tavily.py` the canonical Tavily implementation.
- Use the v2 `SearchRequest`/`SearchResponse`/`Evidence`/execution-summary
  contracts at the canonical provider boundary.
- Preserve exact official HTTPS endpoint pinning, call-time credential reads,
  environment-name validation, disabled proxy inheritance, request fields,
  category/topic mapping, `basic` depth, disabled auto parameters, result cap,
  timeout semantics, publication-date handling, and safe error mapping.
- Count a local Tavily basic credit-equivalent only after actual HTTP dispatch;
  retain dispatched attempt metadata on timeout/transport failure and keep zero
  for configuration/key/endpoint failures before dispatch.
- Preserve process-local provider health enums and identity behavior without
  exposing endpoint or credential details.
- Keep the existing `search_provider.py` public Tavily names as explicit
  Phase 7 compatibility exports/adapters so current imports and monkeypatches
  continue to work.
- Make the provider factory and route readiness/identity logic use the canonical
  Tavily module without changing any AnySearch or SearXNG implementation.
- Preserve legacy v1 request/response/evidence/stage-summary fields losslessly at
  the compatibility boundary and fail closed for provider-authored trust flags.
- Do not change provider order, fan-out, fallback, cache, ranking, assessment,
  orchestration selector, prompts, metrics semantics, or visible replies.

## Acceptance Criteria

- [x] Canonical Tavily provider implements the Phase 1 synchronous provider
  protocol and imports no bridge runtime globals.
- [x] Existing Tavily request JSON and HTTP headers/timeout are byte-for-byte
  equivalent for general/news requests.
- [x] All invalid endpoint, missing/invalid credential, auth, rate, quota,
  status, timeout, transport, JSON, shape, empty, and success cases retain fixed
  safe outcomes and health states.
- [x] Local basic credit-equivalent attempts are zero before dispatch and one
  after a dispatched basic request, including timeout/transport failure.
- [x] Existing `search_provider.TavilyProvider`, request builder, normalizer, and
  endpoint-dependent factory/status behavior remain compatible and are marked
  for Phase 7 removal.
- [x] AnySearch and SearXNG source behavior and tests are unchanged.
- [x] Focused provider/contract/factory tests, full regression, evaluator,
  compile, diff, service restart, safe preflight, and a bounded authenticated
  Tavily structural smoke pass.

## Definition of Done

- Implementation and independent review are complete.
- Executable specs identify the canonical module and compatibility removal.
- One Tavily-only commit is recorded and this child task is archived before the
  AnySearch adapter split begins.

## Technical Approach

Extract Tavily-specific pure helpers and transport into the canonical v2 module.
Use explicit compatibility conversion at `search_provider.py`; do not duplicate
protocol logic. Preserve late-bound factory monkeypatch behavior where existing
tests or runtime contracts require it. Compare serialized request payloads and
all fixed errors before accepting the move.

## Decision (ADR-lite)

**Context**: Provider transports must move independently so endpoint security and
error semantics can be reviewed without mixing protocols.

**Decision**: Tavily moves first because it is the primary provider and has the
strictest credential destination/cost-attempt contract.

**Consequences**: A temporary legacy wrapper/export remains until Phase 7, but
the canonical implementation becomes independently testable through v2 types.

## Out of Scope

- Moving AnySearch or SearXNG code.
- Changing search policy, call conditions, budgets, caching, circuits, ranking,
  assessment, reply generation, or default orchestrator.
- Deleting the legacy `search_provider.py` surface before Phase 7.

## Technical Notes

- Authoritative plan: sections 4.1, 5, 13 Phase 2, and sequence step 4.
- Preserve the exact official Tavily endpoint and never print credential env
  names/values, endpoint details, query text, URLs/evidence, or response bodies.
- Phase-entry floors: 627 tests and 15 evaluator categories.

## Verification Evidence

- Independent review fixed sanitize-before-bound parity for long private/CQ
  prefixes and invalid/non-finite timeout fallback to provider configuration.
- Focused canonical/legacy/provider/admin/preflight tests: 100 passed.
- Full regression: 662 passed (phase-entry floor: 627).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Compile, `git diff --check`, task validation, exact endpoint/error/health
  matrix, key rotation, disabled proxy inheritance, dispatched-attempt counting,
  and factory monkeypatch compatibility passed.
- Bounded authenticated Tavily structural smoke passed with one usable result,
  `available` health, and one dispatched local basic attempt.
- Service restart, `/health`, safe preflight, and safe admin readiness passed;
  effective orchestrator remains v1 and canary remains disabled.
