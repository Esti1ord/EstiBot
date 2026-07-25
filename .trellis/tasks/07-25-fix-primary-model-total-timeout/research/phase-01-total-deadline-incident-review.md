# Phase 01: Primary Model Total-Deadline Incident Review

## Phase Goal, Hypothesis, and Scope

The goal is to restore bounded direct-reply latency after a network outage without
changing participation decisions, prompt language, provider selection, or QQ send
behavior. The hypothesis is that the primary provider is online, while the runtime's
configured timeout is incorrectly treated as a per-network-operation timeout rather
than an end-to-end deadline.

Scope is limited to the provider-neutral text HTTP transport and its regression tests.

## Baseline, Variables, and Conditions

Baseline observations after the bridge restart:

- Bridge health and QQ receive/send paths were healthy.
- A local `/test` request generated no QQ message and eventually succeeded.
- The request reported `timeout_s=180` but completed after 271,621 ms.
- Across 12 model calls during the restarted 16:00 hour, all 12 succeeded, 10 took
  longer than 180 seconds, average latency was 229,054 ms, and maximum latency was
  282,695 ms.
- Focused model HTTP/routing/direct-reply tests passed before the repair.

The only implementation variable in this phase is timeout ownership:

- Control: synchronous `httpx.Client.post` with `timeout=N` applied to individual
  network operations.
- Treatment: production `httpx.AsyncClient.post` enclosed by an outer end-to-end
  asyncio deadline of `N` seconds.

## Root Cause and Why It Escaped

The runtime passed a scalar timeout into synchronous HTTPX. HTTPX uses that value for
connect, pool, write, and read inactivity boundaries rather than as one wall-clock
budget for the whole request. Multiple slow phases therefore accumulated beyond the
configured 180 seconds. The log field was named `timeout_s`, which made the behavior
look like a hard deadline even though the transport contract did not provide one.

Existing tests used immediate mock responses or explicit fixed failures. They verified
request shape, safe errors, fallback ordering, and configuration, but did not include a
transport that remained pending beyond the configured deadline. Consequently, the
semantic gap between an operation timeout and a total deadline was untested.

## Implementation Decisions

- Keep the synchronous public model-client API to avoid spreading async concerns into
  runtime generation and fallback code.
- Use a cancellable async HTTP request only for the normal production path.
- Preserve injected synchronous clients for deterministic tests and compatibility.
- Normalize both HTTPX timeouts and outer asyncio deadline expiry to the existing
  fixed `timeout` reason.
- Stop passing the runtime's shared synchronous client into production calls so the
  cancellable path is actually exercised.
- Do not add subprocess, external model sessions, retries, or a second routing path.

## Privacy, Safety, Observability, and Rollback

- No prompts, chat content, model output, endpoints, API-key environment names, keys,
  response bodies, or QQ identifiers are added to logs or research records.
- Runtime stats retain only purpose, phase, duration, success, fixed error, input/output
  lengths, configured booleans, and timeout metadata.
- Timeout maps to the existing fallback contract; no extra provider attempt is added.
- Verification uses the local authenticated-or-open `/test` endpoint and does not send
  into QQ.
- Rollback is the parent of the final repair commit; reverting that commit restores the
  previous synchronous transport behavior.

## Tests and Results

Planned validation:

- Add a slow asynchronous mock transport regression proving end-to-end timeout.
- Run model client, HTTP routing, config, and direct-reply tests.
- Compile runtime modules.
- Restart the user service and verify health.
- Run a bounded live `/test` request and inspect content-safe `model_call` telemetry.

Implementation results:

- The slow asynchronous transport regression returns fixed `timeout` in about 50 ms
  and confirms cancellation cleanup.
- Invalid zero, negative, non-finite, and non-numeric deadlines fail content-safely.
- Compile, diff, and the final focused model/direct/auth/isolation suite passed:
  `93 passed in 9.58s`.
- The full suite reached `2811 passed, 19 failed, 1 skipped`; one new failure was
  an outdated test fake that rejected the now-intentional `profile="direct"` keyword.
  After updating that fake, its exact failing test and the full focused set passed.
  The remaining 18 failures match the pre-change baseline and remain in historical
  language-mechanics lock/anchor tests plus the existing runtime-independence check.
- After service restart, public health returned `ok`, the process had zero restarts,
  and the no-send direct probe returned HTTP 200 with a nonempty four-character reply
  in 1.521 seconds. Runtime telemetry recorded 1,509 ms, phase `primary`, success, and
  `timeout_s=30`; no fallback was needed.
- Exact implementation commit: pending at this stage; it will be recorded in a
  follow-up documentation commit without amending history.

## Break-the-Loop Analysis

### 1. Root Cause Category

- **Primary category: E - Implicit Assumption.** The scalar HTTPX timeout was treated
  as a total wall-clock budget even though it bounds individual I/O phases.
- **Secondary category: D - Test Coverage Gap.** Mocks returned immediately and never
  exercised cancellation after a wall-clock deadline.
- **Secondary category: B - Cross-Layer Contract.** The operational `/test` endpoint
  constructed a direct-message prompt but called the standard model path, so its
  success did not prove production direct readiness.

### 2. Why the Initial System Failed

1. The provider remained technically online, so eventual successes hid the latency
   failure from availability-only checks.
2. The 180-second value was logged as `timeout_s`, reinforcing the incorrect hard-
   deadline mental model.
3. The direct default of zero inherited the 180-second background-model budget, even
   though a distinct ready fallback was available.
4. The local probe bypassed the direct profile and could not detect the configuration
   or transport behavior used for real at-mention replies.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific Action | Status |
|---|---|---|---|
| P0 | Architecture | Cancellable async production transport with an outer total deadline | Done |
| P0 | Runtime | Default direct total deadline of 30 seconds before fallback | Done |
| P0 | Test coverage | Slow transport cancellation and invalid deadline regressions | Done |
| P1 | Cross-layer probe | `/test` now invokes the direct text route without QQ send | Done |
| P1 | Documentation | Backend error-handling spec defines deadline and probe contracts | Done |

### 4. Systematic Expansion

- Similar outbound HTTP integrations should distinguish per-operation inactivity
  timeouts from one plan/request deadline.
- Operational probes must call the same route/profile used in production; merely
  constructing a similar input is insufficient.
- Availability metrics need latency thresholds because eventual success can still be
  a user-visible outage.

### 5. Knowledge Capture

- Updated `.trellis/spec/backend/error-handling.md`.
- Added regression coverage in model client, routing, auth probe, and affected direct
  test fakes.
- Retained unrelated full-suite failures rather than rewriting historical evidence.

## Known Limitations

- The repair cannot make a degraded provider fast; it guarantees bounded waiting and
  enables the existing fallback/failure path.
- Creating an async client per request sacrifices connection pooling. A persistent
  async transport would require lifecycle ownership on one event loop and is not
  justified in this incident repair.
- The repository currently has unrelated failing historical research lock tests; they
  are retained and are not rewritten to make this repair appear green.

## Follow-up Gate

The repair may be committed only if the deadline regression, focused model tests,
compile check, service health check, and a post-restart live bounded request all pass.
Any change to model selection, fallback count, prompts, or QQ send behavior requires a
separate phase.
