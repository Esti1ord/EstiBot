# Search v2 Phase 2b — AnySearch adapter split

## Goal

Move AnySearch JSON-RPC request compilation, public endpoint validation,
authenticated/anonymous transport, response normalization, onboarding discard,
health, and anonymous-authentication circuit into
`qq_hermes_bridge/search/providers/anysearch.py` behind the Phase 1 provider
contract with exact v1 behavior.

## Requirements

- Make `search/providers/anysearch.py` the canonical AnySearch implementation.
- Use v2 search contracts at the canonical boundary and preserve lossless v1
  compatibility through explicit Phase 7 adapters/exports.
- Preserve the exact JSON-RPC `tools/call` request shape, query sanitization,
  result/timeout bounds, redirect/proxy behavior, optional Bearer header, fixed
  safe error mapping, and process-local health states.
- Read the operator-owned API key at call time. Anonymous access remains allowed
  when no key is configured, but is never assumed stable.
- Recognize the fixed multi-label account-onboarding/credential response shape
  only when no normal result structure exists. Discard the whole onboarding
  payload before Markdown/JSON evidence parsing.
- Never expose, log, persist, register, retry with, or automatically adopt any
  returned API key, username, password, console link, endpoint, or registration
  value. Ordinary result pages that merely mention API keys must remain usable.
- Preserve the process-local anonymous `authentication_required` circuit: later
  anonymous calls short-circuit; an operator key appearing or rotating under the
  configured env name bypasses the anonymous circuit and is read fresh.
- Preserve live Markdown, structured/nested JSON-RPC, URL safety,
  deduplication, result bounds, publication dates, and safe invalid-shape/empty
  distinctions.
- Keep `search_provider.AnySearchProvider`, request builder, normalizer, and
  factory monkeypatch surface as explicit Phase 7 compatibility seams.
- Do not move SearXNG, and do not change Tavily, orchestration, fallback, cache,
  ranking, assessment, telemetry, prompt, or reply behavior.

## Acceptance Criteria

- [x] Canonical AnySearch provider implements the synchronous v2 provider
  protocol and imports no bridge runtime globals or legacy provider module.
- [x] Canonical and legacy JSON-RPC bodies, headers, timeouts, redirect/proxy
  behavior, result fields, errors, health, and circuit transitions are equivalent.
- [x] Anonymous onboarding values are discarded wholesale and absent from repr,
  logs, admin, metrics, prompts, visible replies, and retained provider state.
- [x] Normal Markdown/structured evidence mentioning API keys is not falsely
  classified as onboarding.
- [x] Anonymous circuit short-circuits repeat calls; operator key appearance and
  rotation bypass it and use the current value without retaining prior keys.
- [x] Endpoint, credential-env, timeout, transport, HTTP, JSON-RPC, tool,
  response-shape, empty, partial-success, and success matrices retain safe v1
  behavior.
- [x] Historical factory/import monkeypatch behavior remains and every temporary
  compatibility name is marked for Phase 7 removal.
- [x] Focused canonical/legacy/provider tests, full regression, evaluator,
  compile, diff, service restart, preflight/admin, and bounded authenticated
  AnySearch structural smoke pass.

## Definition of Done

- Implementation and independent security/parity review are complete.
- Executable specs document canonical ownership, onboarding discard, circuit,
  and compatibility removal.
- One AnySearch-only commit is recorded and the child task is archived before
  the SearXNG adapter split.

## Technical Approach

Extract the complete AnySearch protocol parser and provider state machine into
the canonical v2 module. Keep onboarding classification before any evidence
parser. Use the Phase 1 compat boundary for v1 callers and preserve the
late-bound legacy factory class so current monkeypatches remain effective.

## Decision (ADR-lite)

**Context**: AnySearch combines flexible response parsing with a sensitive
anonymous onboarding path and mutable authentication circuit.

**Decision**: Move the parser and circuit together as one canonical unit; do not
split transport from onboarding classification or duplicate credential handling.

**Consequences**: The old class remains a small wrapper until Phase 7, while the
sensitive state machine has one canonical implementation and focused tests.

## Out of Scope

- Moving SearXNG or changing Tavily.
- Registering for AnySearch, adopting returned credentials, or making anonymous
  access a reliability guarantee.
- Changing provider policy, call order, fallback, cache, circuits beyond the
  existing anonymous-auth circuit, ranking, assessment, or replies.

## Technical Notes

- Authoritative plan: sections 4.1, 6 Stage 2, 8 negative/circuit state, 12 fault
  matrix, 13 Phase 2, and sequence step 4.
- Never output credential identities/values, onboarding payloads, endpoint
  details, query text, URLs/evidence, response bodies, or user identifiers.
- Phase-entry floors: 662 tests and 15 evaluator categories.

## Verification Evidence

- Independent review fixed provider-boundary acceptance of forged preconstructed
  `Evidence`; only private adapter-parsed Markdown markers may cross internally.
- Focused AnySearch/canonical/legacy/security tests: 87 passed.
- Full regression: 703 passed (phase-entry floor: 662).
- Offline evaluator: 15/15 categories, overall and every dimension 1.0.
- Adversarial onboarding variants, mixed normal/onboarding, zero retention,
  anonymous circuit, key appearance/rotation/removal, authenticated revocation,
  request/timeout/proxy/redirect parity, bounds, factory monkeypatch, and
  fail-closed trust tests passed.
- Compile, `git diff --check`, task validation, service restart, `/health`, safe
  preflight/admin sensitive scan, and bounded authenticated AnySearch structural
  smoke passed; three roles are ready, v1 remains selected, canary remains off.
