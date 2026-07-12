# Search v2 Phase 5b — Provider circuits, backoff, and recovery

## Goal

Add independent per-route circuit breakers around actual v2 provider network
owners so authentication, rate-limit, quota, and transport failures back off
without blocking cache hits or permanently disabling a route. Prove bounded
single half-open recovery, key rotation/revocation recovery, and safe interaction
with per-provider cache/single-flight.

## Requirements

- Add focused canonical circuit ownership, preferably
  `qq_hermes_bridge/search/circuit.py`, wrapping exactly one typed provider route.
  It must import only stdlib, typed contracts, and provider protocol; no runtime
  globals, config/env reads, cache internals, orchestrator policy, prompts, legacy
  service, provider implementation, Hermes/tools/skills/processes, or caller state.
- Keep one content-free state machine per route wrapper with fixed states
  `closed|open|half_open`, fixed failure classes `authentication|rate_limit|quota|
  transport`, bounded consecutive counts, next-probe timestamp, and one probe-
  in-flight boolean. Retain no query, response/evidence, endpoint, credential env
  name/value/hash, returned onboarding credential, plan/caller ID, or exception.
- Classify only fixed provider error types. Authentication includes configured-key
  authentication failures/requirements; rate and quota are distinct; transport
  includes timeout/network/HTTP/internal availability failures. Protocol/content
  shape/empty-result errors must not open a transport circuit unless explicitly
  justified by the fixed matrix.
- Use separate deterministic bounded backoff ranges: transport in seconds, rate
  limiting in tens of seconds, quota in minutes, authentication in a bounded
  cooldown. Apply injected bounded jitter and exponential growth per matching
  class, with configured minimum/maximum and no unbounded sleeps or retries.
- Circuit checks occur only after an outer provider cache miss and single-flight
  owner election. Cached/coalesced hits bypass circuit state. Exactly one owner
  calls the circuit wrapper for an identical request; half-open admission is
  additionally single-flight across all distinct keys for that route.
- While open before `next_probe_at`, return a fixed bridge-owned
  `circuit_open` response with zero provider attempts/Tavily cost. When cooldown
  expires, exactly one caller becomes the half-open probe; concurrent callers
  fail fast without waiting or dispatching.
- A valid successful nonempty provider response closes the circuit and clears the
  matching count. A failed half-open probe immediately reopens using the new
  fixed failure class/backoff. Ordinary failures while closed/open update only
  their route wrapper and never affect another provider/route.
- Authentication recovery must not retain credentials and must not disable a
  route forever. Providers continue reading operator credentials at call time;
  after bounded cooldown a rotated/new key can succeed in the single probe and
  close the circuit. Revocation/failure reopens it. Existing AnySearch anonymous
  authentication-required boolean remains provider-owned and contains no values.
- Rate/quota/transport successes close their circuit; a different failure class
  resets or transitions according to one deterministic documented rule. Clock
  reversal/nonfinite/exception, hostile jitter/config/provider/response,
  reentrancy, and mutation fail closed without deadlock, busy looping, state
  corruption, or content leakage.
- Expose only a safe immutable status projection containing fixed state/failure
  class plus bounded counts/booleans and optionally rounded remaining cooldown;
  repr/admin/metrics must never expose timestamps, route identity, provider
  response, credential material, query, URL, or evidence.
- Integrate composition explicitly as cache(single-flight(circuit(raw provider)))
  or an equivalent ordering that proves cache lookup precedes circuit/network
  owner, owner failure is not cached, and recovery is not hidden by combined
  state. Do not instantiate the stack in production until Phase 6.
- Preserve v1 provider/cache behavior, production v1 selection, disabled canary,
  canonical provider call-time credential reads, and bridge monkeypatch behavior.

## Acceptance Criteria

- [x] Canonical circuit module is provider-neutral, content-free, import-pure,
  per-wrapper/per-route, and has no cache/orchestrator/runtime/config/env/provider-
  implementation/legacy dependency.
- [x] Fixed error classification matrix proves which failures open each class and
  which protocol/empty/content errors do not open a circuit.
- [x] Backoff tests prove class-specific initial ranges, exponential progression,
  caps, bounded injected jitter, class transition/reset behavior, and zero sleeps/
  retries inside the wrapper.
- [x] Open-state tests prove pre-cooldown zero calls/cost, exact boundary handling,
  one half-open probe across distinct request keys, concurrent fail-fast behavior,
  success close, failed probe reopen, and no route-wide deadlock/reentrancy.
- [x] Authentication rotation/revocation tests use call-time credentials without
  retaining values/hashes: missing/bad key opens, bounded cooldown permits new
  key probe success, later revocation reopens, and AnySearch onboarding data is
  never adopted or stored.
- [x] Cache composition tests prove trusted hits bypass open circuit, cache misses
  respect it, owner failures are not cached, waiter behavior remains correct, and
  recovery is visible immediately after eligible probe success.
- [x] Circuit-open and half-open rejections have fixed safe responses, zero
  provider attempts/cost, no cached provenance, and deterministic orchestrator
  fallback behavior.
- [x] Separate provider/route wrappers never share failure state; hostile clocks,
  jitter, config, provider responses/subclasses, mutation/copy/pickle, and high-
  contention stress fail safely with bounded state.
- [x] Safe status projection/admin/telemetry tests expose only allowlisted fixed
  values/counts/booleans and no route/key/query/URL/evidence/credential/timestamp.
- [x] Focused tests, full regression, evaluator, compile, diff, service restart,
  health, preflight, and admin pass while production remains v1/canary disabled.

## Definition of Done

- Implementation and independent recovery/security/concurrency review complete.
- Executable specs document classification, backoff, half-open, cache ordering,
  credential recovery, safe status, and Phase 6 construction ownership.
- One circuits/recovery-only commit is recorded and this child is archived before
  SearchRuntime/runtime integration begins.

## Technical Approach

Implement a synchronous provider decorator with an injected monotonic clock and
jitter source. Under a lock, gate network admission and elect one half-open probe
route-wide. Call the provider outside the lock, reconstruct an exact safe
response, then update only fixed circuit state. Compose it inside the Phase 5a
cache wrapper so cache lookup/single-flight precede circuit admission. Use fake
providers plus actual canonical adapter failure responses for deterministic
recovery drills; never use real keys in fixtures.

## Decision (ADR-lite)

**Context**: Retrying every failed route wastes latency/cost, but a permanent
authentication latch would break key rotation and a combined cache can hide
recovery.

**Decision**: Use bounded per-route classed circuits with one half-open probe and
call-time provider credentials, placed inside the per-provider success cache.

**Consequences**: Cache hits remain cheap even during outages; network failures
back off by class; rotated credentials and recovered routes become usable after a
bounded probe; Phase 6 can expose only safe state and wire the stack to runtime.

## Out of Scope

- Production v2 construction/selection, canary, runtime/admin wiring, evaluator
  expansion, negative cache, stale-while-error, cross-process state, or v1 removal.
- Vendor account reconciliation or parsing provider retry-after bodies/headers;
  use bridge policy only unless a later typed safe field is introduced.

## Technical Notes

- Authoritative plan: section 8 negative/circuit state + request coalescing,
  Phase 5 deliverables, sequence step 9.
- Likely owners: `search/circuit.py`, provider error/status contracts, cache stack
  integration helpers, focused recovery tests, README, and backend specs.
- Phase-entry floors: 1017 tests and 15 evaluator categories.
- Production remains v1 selected, canary disabled, all routes ready.

## Verification Evidence

- Final circuit module suite: `51 passed`.
- Provider/cache/orchestrator compatibility suite: `317 passed`; request,
  success, normalization, auth-onboarding, and v1 compatibility behavior pass.
- Full regression suite: `1081 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Concurrency coverage proves one route-wide half-open probe across distinct
  keys, exact boundary admission, immediate peer rejection, stale-admission epoch
  isolation, same-key cache owner/waiters, callback/provider reentry, and bounded
  high-contention state.
- Recovery/privacy coverage proves call-time fake-key appearance, rotation, and
  revocation; fixed onboarding/auth classification; no retained credential/query/
  route/timestamp content; frozen safe status; and rejected copy/deepcopy/pickle.
- Canonical AnySearch/SearXNG now preserve HTTP authentication/rate/quota classes
  for v2 circuits, while the explicit Phase 7 v1 adapters retain their historical
  generic `http_status` behavior.
- Compile, diff check, Trellis validation, import purity, hostile policy/clock/
  jitter/response checks, and evaluator passed.
- Independent review fixed deep response reconstruction across the circuit,
  per-waiter failure reconstruction, hard class-specific policy clamps, and a
  clock-callback/status reentry race that could otherwise bypass fail-closed
  cooldown admission.
- Service restarted active and `/health` passed; preflight reports `3/3` roles
  ready, `2/2` credentials ready, zero duplicate definitions, v1 selected, and
  canary disabled; admin reports all three routes ready.
