# Search v2 Phase 2c — SearXNG adapter split

## Goal

Move SearXNG endpoint validation, JSON request transport, response
normalization, health, and bounds into
`qq_hermes_bridge/search/providers/searxng.py` behind the Phase 1 provider
contract, complete the provider-module split, and enforce the documented local
loopback-only deployment boundary.

## Requirements

- Make `search/providers/searxng.py` the canonical SearXNG implementation using
  v2 request/response/evidence contracts and no runtime/legacy provider import.
- Accept only literal `127.0.0.1` or `::1` endpoints. Reject `localhost`, obscure
  numeric loopback forms, private/LAN/global hosts, embedded credentials,
  malformed URLs, whitespace/control characters, and fragments before dispatch.
- Preserve direct JSON search request shape with only sanitized `q` and
  `format=json`; omit `categories` so local engine sets without a news category
  remain usable.
- Preserve query sanitization order, candidate/result bounds, public evidence
  URL validation, hostname-derived source, publication fields, deduplication,
  timeout behavior, optional call-time key, disabled proxy inheritance, no
  redirects, fixed safe errors, and process-local health states.
- Preserve the first-50 candidate inspection behavior and lossless v1
  request/response/evidence/stage-summary conversion.
- Keep `search_provider.SearxngProvider`, normalizer, endpoint helper usage, and
  factory monkeypatch surface as explicit Phase 7 compatibility seams.
- Refactor factory/status/route identity/counting to canonical provider
  constants/helpers. After this task, `search_provider.py` must contain no
  provider-specific transport or response parser implementation.
- Do not change Tavily/AnySearch behavior, tiered provider order, fallback
  condition, orchestration, cache, ranking, assessment, telemetry, prompt, or
  visible reply behavior.
- Preserve the separately managed official SearXNG deployment and its
  content-safe health/smoke output contract.

## Acceptance Criteria

- [x] Canonical SearXNG provider implements the synchronous v2 protocol and
  imports no runtime, legacy provider, or legacy search-service dataclasses.
- [x] Literal IPv4/IPv6 loopback endpoints work; every nonliteral/nonloopback or
  credential-bearing endpoint fails before a network request.
- [x] Canonical/legacy query params, headers, timeout, redirect/proxy behavior,
  normalization, errors, health, candidate bounds, and fields are equivalent.
- [x] No SearXNG `categories` parameter is sent for either general or news
  bridge categories.
- [x] Provider-authored provenance/page/original/date/rank trust flags are
  rejected; only safe normalized evidence fields cross the provider boundary.
- [x] Historical import/factory monkeypatch behavior remains and all temporary
  names are marked for Phase 7 removal.
- [x] Static audit shows provider protocol literals/parsers/transports live only
  in the three canonical modules; `search_provider.py` is compatibility/factory
  and tiered-v1 assembly only.
- [x] Focused canonical/legacy/deployment tests, full regression, evaluator,
  compile, diff, service restart, safe preflight/admin, and the full local
  SearXNG two-shape/two-round/per-engine smoke pass.

## Definition of Done

- Implementation and independent parity/security review are complete.
- Parent provider-module extraction checkbox is proved and updated.
- Executable specs/README describe all three canonical adapters and Phase 7
  compatibility removal.
- One SearXNG-only commit is recorded and this child is archived before pure
  policy/planner/ranking/assessment extraction.

## Technical Approach

Extract the remaining SearXNG-specific helpers, parser, and transport into the
canonical module. Keep a thin v1 wrapper and late-bound factory name. Treat the
existing public-endpoint acceptance as implementation drift from the executable
loopback-only spec and close it with explicit tests. Do not alter tiered call
policy in this task.

## Decision (ADR-lite)

**Context**: The repository deploys and tests a local isolated SearXNG fallback;
arbitrary public instances weaken reliability, privacy, and operational control.

**Decision**: Canonical SearXNG accepts only literal loopback endpoints and keeps
the repository deployment as the supported route.

**Consequences**: A previously accepted arbitrary public SearXNG URL becomes
invalid, aligning runtime with existing specs and deployment guidance. Local
IPv4/IPv6 routes and all fallback behavior remain supported.

## Out of Scope

- Changing enabled engines/container image/deployment policy except documentation
  needed for the canonical adapter.
- Changing Tavily, AnySearch, provider order, fallback conditions, orchestration,
  caches, circuits, ranking, assessment, or replies.
- Removing legacy v1 wrappers before Phase 7.

## Technical Notes

- Authoritative plan: sections 4.1, 6 Stage 3, 12 live canaries, 13 Phase 2, and
  sequence step 4.
- `scripts/searxng-local.sh smoke` must remain content-safe and run two harmless
  query shapes for two rounds plus each selected engine independently.
- Phase-entry floors: 703 tests and 15 evaluator categories.

## Verification Evidence

- Independent review fixed empty-port and non-final path-param bypasses,
  malformed/decoded-unsafe percent escapes, overlong endpoint normalization, and
  factory construction of routes already rejected by readiness validation.
- Focused canonical/legacy/preflight/deployment tests: 110 passed.
- Full regression: 769 passed (phase-entry floor: 703).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Complete content-safe local smoke passed: two query shapes, two rounds, both
  selected engines, minimum aggregate 23, minimum per-engine 10, zero
  unresponsive engines. Canonical live call returned five bounded results with
  `available` health.
- Compile, `git diff --check`, task validation, static legacy-module audit,
  service restart, `/health`, safe preflight, and safe admin readiness passed;
  three roles are ready, v1 remains selected, canary remains disabled.
