# Fix Primary Model Total Timeout

## Goal

Prevent an online but degraded primary model provider from blocking bot replies for
several minutes when the configured model timeout has already elapsed. Preserve the
existing provider-neutral HTTP route, fallback behavior, safe diagnostics, and QQ
message semantics.

## Requirements

- Treat the configured model timeout as an end-to-end request deadline, not a
  separate allowance for each connect/write/read phase.
- Cancel and close an in-flight production HTTP request when the deadline expires.
- Return the existing content-safe `timeout` reason so the canonical fallback route
  can run without exposing endpoints, credentials, prompts, or response bodies.
- Keep the synchronous injected-client path used by unit tests and compatibility
  callers, while using the cancellable transport for normal production calls.
- Keep model-call stats and counters unchanged apart from correctly bounded duration
  and timeout outcomes.
- Add regression coverage proving that a transport which remains active beyond the
  deadline returns promptly and does not leak task exceptions.
- Restart the bridge and verify one real, non-QQ model request after implementation.
- Record the incident cause, why existing tests missed it, rollback boundary, and
  prevention measures in a standalone research document.

## Acceptance Criteria

- [x] A deliberately slow production transport returns `reason="timeout"` within a
      small bounded margin of the configured total timeout.
- [x] Successful OpenAI-compatible calls and structured message calls still work.
- [x] Primary failure still reaches the existing fallback path exactly once.
- [x] Focused model routing/transport/direct-reply tests pass.
- [x] The bridge restarts healthy and a live local `/test` request returns within the
      configured deadline or cleanly falls back/fails at that deadline.
- [x] No QQ message is emitted by verification.
- [x] Changes are committed without including unrelated dirty worktree files.

## Definition of Done

- Code and regression tests are implemented.
- Relevant compile and pytest checks pass.
- Runtime behavior is verified after restart using content-safe logs/statistics.
- The root-cause review and prevention contract are documented.
- A rollback point and final commit are recorded.

## Technical Approach

Use an `httpx.AsyncClient` for the normal non-injected production path and wrap the
entire request lifecycle in an `asyncio` deadline. The synchronous public client API
remains unchanged; it runs the bounded coroutine from synchronous generation worker
threads. Existing injected synchronous clients remain supported for deterministic
unit tests. Runtime must stop passing the shared synchronous client so production
uses the cancellable path.

## Decision (ADR-lite)

**Context**: `httpx.Client.post(..., timeout=N)` applies timeouts to individual
network operations. During the incident, connect/read phases accumulated to
271–283 seconds even though runtime reported `timeout_s=180`.

**Decision**: Add a separate end-to-end asyncio deadline around the entire production
request rather than merely lowering phase timeout values.

**Consequences**: Production calls lose cross-call synchronous connection pooling,
but gain deterministic cancellation and bounded reply latency. Test injection remains
synchronous and compatible. A future persistent async client would require a
dedicated long-lived event loop and is outside this repair.

## Out of Scope

- Changing model/provider credentials, aliases, prompts, or fallback selection.
- Fixing unrelated language-mechanics research lock tests already failing in the
  dirty worktree.
- Sending a test message into a QQ group.

## Technical Notes

- Relevant owners: `qq_hermes_bridge/model_client.py` and
  `qq_hermes_bridge/runtime.py`.
- Relevant tests: `tests/test_model_client_module.py` and
  `tests/test_text_transport_http.py`.
- Baseline after restart: 12/12 model calls succeeded, but 10 exceeded 180 seconds;
  average 229,054 ms and maximum 282,695 ms.
- Existing focused model tests passed before the change, demonstrating that prior
  coverage validated request shape and error mapping but not wall-clock semantics.
