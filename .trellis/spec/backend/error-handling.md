# Error Handling

> Provider-neutral failure and fallback contracts for the independent QQ bot runtime.

## TLS I/O wait is not a handshake error (2026-11-19)

`openai_compat.failure_type(exc)` ignores `SSLWantReadError` and
`SSLWantWriteError` when walking exception causes. They are nonblocking I/O wait
signals and may remain under cancellation after TLS succeeded. Preserve the
outer timeout/read/connect label; real SSLError and certificate errors still
map to tls_error. No exception text is logged, and deadlines, retries, routes
and fallback decisions are unchanged. `test_model_network_failure.py` covers
both wait signals beneath cancellation, typed timeouts/read errors, a real async
deadline with the retained wait context, and existing genuine TLS/DNS errors.
Do not interpret a historical tls_error label alone as proof of handshake failure.

## Overview

Text generation and OCR use OpenAI-compatible HTTP providers owned by this
service. Failures must produce short QQ-facing behavior and content-safe,
low-cardinality diagnostics. Never log prompts, chat content, model output, OCR
text, search queries/results, provider URLs, API-key env names/values, image
URLs, or response bodies.

## Bounded direct-context storage (2026-11-03)

1. **Scope:** direct reply context construction calls synchronous local stores.
   It must run outside the event loop, including the native/controller path.
2. **Signatures:** `blocking_work.BoundedWork.run(key, callback, timeout=...)`
   copies contextvars and returns the callback result. `runtime.build_prompt_async`
   uses one process-local owner, four active slots, one per group, and a 10-second
   wait deadline. `build_prompt` remains the synchronous renderer API.
3. **Contracts:** no pending work queue and no duplicate group worker. Timeout or
   cancellation stops waiting, not the thread; its slot remains occupied until
   actual completion. Daemon threads cannot hold process shutdown open. Consume
   late exceptions and discard late prompt results. Successful results preserve
   renderer, source selection, role text, tools and model budgets.
4. **Errors:** a context wait timeout maps to `context_timeout`; occupied capacity
   maps to `context_busy`. Real-at requests use the existing failure-notice path,
   optional requests remain silent. Recheck recall, source epoch and any change
   in group admission before passing retrieved material to a model. Never return
   a partial prompt or relabel the failure as model-understanding validation.
5. **Cases:** slow group A cannot stop transport or fast group B. Recalled or
   deleted material finishing after an await cannot be used. A timed-out group
   cannot create a new thread for every subsequent message.
6. **Tests:** `test_blocking_work.py`, `test_prompt_build_isolation.py` use blocked
   real threads and event-loop progress, actual reply dispatch, timeout/cancel,
   late exceptions, capacity, optional silence and revocation checks.
7. **Wrong/correct:** neither inline synchronous I/O nor `wait_for(to_thread(...))`
   alone provides bounded ownership. Retain the actual running operation, limit
   admission, and check source lifetime after the await.

## Recovery of permanently blocked context workers (2026-11-04)

- `BoundedWork.oldest_active_age()` measures monotonic age of actual unfinished
  callbacks, including those whose awaiter timed out or was cancelled. Completed
  work and failed thread starts release both admission and age tracking.
- `context_watchdog.ContextWatchdog(_prompt_build_work)` starts/stops with the
  app lifespan. Every five seconds it checks a fixed 120-second recovery deadline.
  Only the direct-context owner is monitored: provider latency, `/stat` reads,
  normal queue depth and model failover cannot trigger this restart.
- A persistently stuck callback emits `context_worker_stalled`, dumps code-only
  thread stacks using `faulthandler` (no locals/source text), and exits with code
  70. The deployed supervisor owns recovery (`Restart=always`, five-second delay).
  This is process recovery, not a retry of the failed group message; unfinished
  in-memory tasks are lost. SQLite committed data and private configuration are
  preserved. Never clear the worker slot while its native thread is still alive.
- The normal 10-second wait and all model budgets remain unchanged. A timeout
  that actually completes before 120 seconds does not cause recovery. The timer
  stops before app shutdown; it does not interfere with planned shutdown.
- `test_context_watchdog.py` covers real timeout/cancelled workers, late completion,
  one recovery, lifespan wiring and an actual isolated-process exit with absence
  of invented chat/group sentinels from stderr. Existing isolation/revocation and
  daemon-work ownership tests remain required.
- This bounds recurrence impact; it does not prove the SQLite/native mutex root
  cause is fixed. Retain code-stack evidence on recurrence for a separate fix.

## SQLite WAL native deadlock dependency repair (2026-11-04)

1. **Scope:** SQLite 3.51.0/3.51.1 introduced a broken-POSIX-lock detection
   deadlock. An invented-only multithreaded reproducer stalls without bridge
   imports; native stacks identify the WAL shared-memory mutex path. It can
   block separate databases, so raising per-query or reply timeouts is not a fix.
2. **Signatures:** `scripts/install-sqlite-runtime.py` installs a pinned 3.51.3
   shared library below `deploy/sqlite/.runtime/`. `start-bridge.sh` selects it
   with `LD_PRELOAD` before Python startup and runs `check-sqlite-runtime.py`.
   Direct Python/test commands must explicitly use the same library selection.
3. **Contracts:** validate the upstream source SHA3-256 before compiling; stage
   and probe before atomic binary replacement. Preserve JSON, FTS5 contentless
   deletion, thread safety and existing database owners. No global interpreter
   modification, schema migration, config rewrite, automatic service restart,
   model call or QQ send belongs in the installer. Version-only preflight output
   is safe; never include local database contents or credentials.
4. **Errors:** known-bad versions fail startup with an installer instruction;
   checksum/build/probe failure must not replace the installed library. An
   absent local library is permitted when the interpreter has an unaffected
   version. Existing 10-second waits and 120-second recovery remain in force.
5. **Cases:** good = verified patch library plus successful concurrent WAL
   probe; base = unaffected runtime without local override; bad = a global SQL
   lock, increasing budgets, disabling WAL or silently using 3.51.0 again.
6. **Tests:** `test_sqlite_runtime.py` covers version boundaries, source integrity,
   startup rejection, preload propagation and an actual temporary-database
   subprocess. Retain repository/FTS/deletion/usage/availability and direct reply
   regressions under the deployed library. Stress results distinguish expected
   bounded SQLITE_BUSY contention from errors and stalls.
7. **Correct invocation:**

   ```bash
   LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
     ./venv/bin/python scripts/probe-sqlite-concurrency.py --seconds 60
   ```

The D24 watchdog's recovery-only evidence remains frozen. This later dependency
repair has independent reproduction evidence; long-term production recurrence
still requires observation. See `deploy/sqlite/README.md` for build and rollback.

## Canonical configuration

`model_routing.load_model_routing_config()` is the single source of truth.
Runtime code must not add fallback alias chains.

| Route | Canonical keys |
|---|---|
| Primary text | `PRIMARY_MODEL`, `PRIMARY_MODEL_PROVIDER`, `PRIMARY_MODEL_URL` / `PRIMARY_MODEL_BASE_URL`, `PRIMARY_MODEL_APIKEY` or `PRIMARY_MODEL_API_KEY_ENV` |
| Text fallback | `MODEL_FALLBACK_ENABLED`, `MODEL_FALLBACK_503_ONLY`, `VICE_MODEL`, `VICE_MODEL_PROVIDER`, `VICE_MODEL_URL` / `VICE_MODEL_BASE_URL`, `VICE_MODEL_API_KEY_ENV` |
| Per-group text | `PRIMARY_MODEL_BY_GROUP`, `PRIMARY_MODEL_PROVIDER_BY_GROUP` |
| Direct override | `DIRECT_FAST_MODEL_ALIAS`, `DIRECT_STRONG_MODEL_ALIAS`, `DIRECT_CHAT_MODEL_PROVIDER`, `DIRECT_CHAT_MODEL_URL` / `DIRECT_CHAT_MODEL_BASE_URL`, `DIRECT_CHAT_MODEL_API_KEY_ENV` |
| Text limits | `MODEL_TIMEOUT_SECONDS`, `DIRECT_MODEL_TIMEOUT_SECONDS`, `DIRECT_PRIMARY_TIMEOUT_SECONDS`, `MAX_REPLY_CHARS`, `DIRECT_MAX_OUTPUT_CHARS` |
| Primary image | `PRIMARY_IMAGE_MODEL`, `PRIMARY_IMAGE_MODEL_PROVIDER`, `PRIMARY_IMAGE_MODEL_URL` / `PRIMARY_IMAGE_MODEL_BASE_URL`, `PRIMARY_IMAGE_MODEL_API_KEY_ENV` |
| Image fallback | `OCR_FALLBACK_ENABLED`, `VICE_IMAGE_MODEL`, `VICE_IMAGE_MODEL_PROVIDER`, `VICE_IMAGE_MODEL_URL` / `VICE_IMAGE_MODEL_BASE_URL`, `VICE_IMAGE_MODEL_API_KEY_ENV` |

API-key configuration passes an environment variable name to the provider; the
secret value is read only at call time. Canonical provider aliases are
`custom`, `model`, `openai`, `openai_compatible`, `openai-gpt`, `axonhub`, and
`siliconflow`.

`VICE_IMAGE_MODEL` also owns question-directed deep inspection through
`deep_vision_provider()` when `OCR_MODEL_REVIEW_ENABLED` is enabled; this path
does not require automatic `OCR_FALLBACK_ENABLED`. Upgrading that model must not
silently replace `PRIMARY_IMAGE_MODEL` or enable automatic fallback. On
2026-11-07, the deployment upgraded the existing Terra channel from
`gpt-5.6-terra` to `gpt-6.1-terra` after two synthetic image calls. Preserve the
channel credentials and existing deadlines; see
[`docs/vision-model-upgrade-2026-11-07.md`](../../../docs/vision-model-upgrade-2026-11-07.md)
for verification and the single-field rollback.

## Text generation contract

- `primary_model_for_group()` and `primary_model_provider_for_group()` apply
  per-group overrides without changing URL or API-key identity.
- `primary_text_http_config_for_group()`,
  `direct_text_http_config_for_group()`, and `fallback_text_http_config()`
  return a complete HTTP config or `None`.
- Missing URL/API-key env-name configuration returns
  `http_config_missing`; there is no process or session fallback.
- `run_text_http_result()` records `model_call`, `model_calls`, and
  `model_errors` metadata only.
- `model_fallback_available()` suppresses fallback when the normalized model,
  provider, endpoint, and key-env identity equal the active route.
- Native answer-tool sessions use the same explicitly configured compatible
  text backup as ordinary text. The user's 2026-11-03 authorization of the
  existing image relay for text supersedes the earlier official-only destination
  restriction. Preserve the same session/tool results, remaining token/time
  budgets, distinct-route check and configured fallback switch; successful
  primary calls must not trigger a second request. Admin native support reports
  compatible HTTP configuration, not provider health or model quality.
- `run_model_fallback_result()` runs only after an eligible primary failure.
  `MODEL_FALLBACK_503_ONLY=true` restricts HTTP-error failover to integer 503.
  With `DIRECT_PRIMARY_TIMEOUT_SECONDS>0`, direct-answer timeout (including an integer HTTP 408) also qualifies;
  direct-answer `network_error` also qualifies independently of that timeout cap
  (2026-11-14 repair). Only typed HTTP network/remote-protocol exceptions receive
  this reason; generic exceptions and invalid JSON are not network failures.
  other HTTP statuses, empty output and protocol failures remain ineligible.
  Background text and OCR keep their prior timeout policies. The default false
  preserves the historical failure-or-empty policy for other deployments.
- Provider-neutral structured `system`/`user` prompt messages must survive the
  primary-to-fallback path unchanged. Providers/adapters without structured-role
  support receive the immutable compatibility prompt; an empty message tuple
  preserves the historical single-user-message request shape.
- Structured prompt/message containers use exact typed immutable values. Reject
  hostile or untyped containers without iterating conversion hooks, and keep
  prompt contents out of repr, exceptions, logs, and model-call diagnostics.
- Business code calls `generate_text*` or `generate_direct_text*`; do not add
  forwarding wrappers for removed historical call names.
- Empty direct output or an exact model echo of a classified or historical failure
  notice receives one retry with `use_context=False`; a second unusable output
  produces the classified visible failure notice.
- With the naturalness guard enabled, direct generation reserves at most two
  actual provider HTTP attempts for the first pass and two for its single
  empty/naturalness repair (four total). Reset the scoped budget only once, at
  the repair boundary, so first-pass failover cannot prevent repair failover.
  Provider admission consumes the budget before dispatch; exhaustion returns a
  fixed failure. Restore the caller's context on every exit. Guard disabled
  preserves the historical Phase-6 flow.
- After one naturalness retry, prefer a safe finalized retry candidate and then
  the safe first candidate before mapping an unresolved failure to the visible
  direct failure. Never recover known assistant-meta/silence-control output or
  the failure notice itself. A sent failure notice removes the
  pending placeholder and is not stored as ordinary bot conversation. Proactive
  guard failure is silent and never regenerated.

### Scenario: Configured native text fallback (2026-11-03)

1. **Scope / trigger:** primary text provider fails; the operator has explicitly
   configured an authorized, compatible text backup. No endpoint is model-chosen.
2. **Signatures:** `fallback_text_http_config()` returns the existing compatible
   HTTP configuration or `None`; `model_fallback_available()` retains switch and
   distinct-route checks. `admin_api_routes()` reports `native_fallback_supported`.
3. **Contracts:** use `VICE_MODEL*`, `MODEL_FALLBACK_ENABLED` and the opt-in
   `MODEL_FALLBACK_503_ONLY`; key references may
   reuse the authorized image-provider secret without copying it. All native
   parent/worker attempts retain the same tools, session, deadlines and ledger.
4. **Validation / errors:** primary success -> no backup; disabled/missing config
   -> no backup; eligible failed primary -> one backup per existing turn budget;
   failed backup -> classified failure. In 503-only mode, native parent/worker
   calls stay on the configured backup for this answer after the first eligible
   503 or opted-in direct timeout; each
   new answer starts from the primary. There is no global cooldown or probe loop. This does not enable OCR failover or proactive
   speech. A route can be configured while unavailable or out of budget.
5. **Cases:** custom HTTPS and local compatible relays are supported alongside
   official routes. Reuse successful tool observations across the handoff.
6. **Tests:** `test_answer_agent.py` covers timeout/HTTP error, session retention,
   switch, missing config, healthy primary and failed backup; `test_api_status.py`
   checks configuration reporting; `test_subagent_runtime.py` charges every
   custom-relay attempt and preserves the parent's budget reservation.
   `test_fallback_503_policy.py` exercises real text transport status propagation,
   negative statuses/timeouts, request-local native route pinning and reset.
7. **Wrong / correct:** merely changing private env while hard-coding an official
   native destination silently disables the intended backup. Use the canonical
   configured backup in both dispatch and admin reporting.

### Scenario: Short primary wait before direct fallback (2026-11-03)

1. **Scope / trigger:** user-authorized primary latency cap for direct text,
   native answer rounds and native worker calls. This is per HTTP call, not a
   deadline for the entire answer or its tools.
2. **Signatures:** `direct_primary_timeout_seconds(config, group_id) -> int`
   resolves the primary cap. `_model_failure_allows_fallback(status, reason,
   direct=False)` adds direct timeout eligibility. Admin fallback state reports
   `direct_primary_timeout_seconds` and `http_503_or_network_error_or_timeout`
   when opted in (`http_503_or_network_error` without the direct latency cap).
3. **Contracts:** `DIRECT_PRIMARY_TIMEOUT_SECONDS` is an integer in 0..60;
   default 0 preserves the previous behavior. Positive values cap primary calls
   only when an enabled, distinct, compatible backup has complete configuration
   and a nonempty credential. Use the minimum of this cap, the usual direct
   timeout and the remaining shared budget. Backup calls retain the usual direct
   timeout bounded by the remaining shared budget. Source checks and token/attempt
   charges remain intact. No parallel hedged calls or new retry loop.
4. **Validation / errors:** cancelled primary HTTP wait -> `timeout` -> backup;
   integer HTTP 408 -> backup when the direct timeout policy is enabled;
   real 503 -> immediate backup; successful primary -> no backup; other errors
   retain existing handling. No usable backup -> retain the ordinary primary
   timeout. The existing HTTP total-deadline owner cancels the old request before
   handing off. Provider-side cancellation/billing cannot be guaranteed.
5. **Cases:** the initial 6-second primary cap leaves the 60-second backup allowance
   unchanged. Request-local pinning under the deployed restricted policy persists
   across tools and workers; each new answer tries primary again. Background
   extraction, summarization, OCR and standalone compression are not shortened.
6. **Tests:** `test_fallback_timeout_policy.py` covers real async HTTP cancellation
   before the backup begins, retained evidence, request reset, independent direct
   deadlines, unavailable/identical routes, status filtering and bounds. Existing
   subagent and transport tests cover ledger/deadline behavior.
7. **Wrong / correct:** reducing the shared direct timeout also cuts off the
   backup. Apply the short cap only to the primary and preserve the backup's
   existing allowance within the original request budget.

**Deployment adjustment (2026-11-04):** user approved raising the private
`DIRECT_PRIMARY_TIMEOUT_SECONDS` setting from 10 to **15 seconds** for
`gpt-6.1-sol`. The preceding 24-hour ledger recorded 39 timeouts in 275 primary
direct-answer calls (14.2%); successful calls had a 7.0-second median. These are
per-call observations, not per-request failure rates. Keep DeepSeek fallback,
503 eligibility, shared budgets and request-local fallback pinning unchanged.
Verify the live admin fallback field reports 15 after restart; rollback is the
same setting at 10 followed by restart. Longer waiting has not yet demonstrated
a measured reduction in timeout rate.

### Scenario: Classified visible generation failures

#### 1. Scope / Trigger

User-visible direct failure notifications, including native answer-loop failures.

#### 2. Signatures

`reply_processing.generation_failure_reason(object) -> str`,
`generation_failure_notice(object) -> str`, and
`is_generation_failure_notice(object) -> bool` own fixed error labels and text.
`runtime.direct_failure_notice_for_event(event, reason="")` adds the existing
quote/@ envelope to that text.

#### 3. Contracts

Use the final normalized reason at send time. Retain the same reason in the
failure result and platform-error history annotation. Never interpolate raw
provider errors, exception messages or private data into the notice. Preserve
optional-speech suppression, provider budgets, repair limits and one final send.

#### 4. Validation & Error Matrix

Context-budget errors explain excessive context, `token_budget` explains output
allowance, `round_budget` explains processing rounds, and `timeout` explains time.
Understanding/protocol failures explain validation; empty output, invalid format,
connection, provider response and configuration failures have distinct notices.
Unknown labels normalize to `direct_generation_failed` and generic fixed text.

#### 5. Good / Base / Bad Cases

Good: context exhaustion reaches the final QQ notification without becoming an
account-balance claim. Base: empty-output retries and queued successors still run.
Bad: forwarding a provider body or replacing all failures with the fuel metaphor.

#### 6. Tests Required

`test_generation_failure_notices.py` covers native failure through final send and
annotated history, unknown-detail protection, exact legacy/current notice echoes,
and the existing bounded repair. Queue, repeated-failure and cross-group behavior
remain covered by `test_direct_reply_inflight.py` and `test_text_transport_http.py`.

#### 7. Wrong vs Correct

Wrong: choose a category during generation but overwrite it at final send.
Correct: pass the normalized reason through both final-notice construction paths;
recognize all fixed notice texts when checking an echoed model answer.

### Scenario: End-to-end model deadlines and direct readiness probe

#### 1. Scope / Trigger

- Trigger: changing text-model HTTP transport, `MODEL_TIMEOUT_SECONDS`,
  `DIRECT_MODEL_TIMEOUT_SECONDS`, primary/fallback sequencing, or the local `/test`
  readiness probe.
- Why: HTTPX operation timeouts do not form one wall-clock budget, and a probe that
  bypasses the direct route can report healthy while real @ replies remain stalled.

#### 2. Signatures

```python
class OpenAICompatibleTextConfig:
    timeout: float

def run_openai_compatible_chat_completion(..., timeout: float, ...) -> dict[str, Any]: ...
def run_text_http_result(..., timeout_s: int | None = None, ...) -> dict[str, Any]: ...

@app.post("/test")
async def test(request: Request, req: TestRequest) -> dict[str, Any]: ...
```

#### 3. Contracts

- `timeout` and `timeout_s` are end-to-end request deadlines, not separate budgets
  for connect, pool, write, and read phases.
- The normal production path uses a cancellable async request inside an outer
  deadline. Runtime must not inject a shared synchronous client into that path.
- Deadline expiry maps to the fixed content-safe `timeout` reason and then uses the
  existing primary-to-distinct-fallback sequence; it does not add an attempt.
- The default direct deadline is 30 seconds. Explicit
  `DIRECT_MODEL_TIMEOUT_SECONDS=0` retains compatibility by inheriting
  `MODEL_TIMEOUT_SECONDS`.
- `/test` invokes `generate_direct_text_raw()` and never enqueues a reply or calls a
  QQ send function. Its prompt/output remain subject to the normal private endpoint
  authorization and logging rules.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Deadline is zero, negative, non-finite, or non-numeric | Fixed `timeout`; no prompt or secret in result |
| Production request exceeds its wall-clock deadline | Cancel/close request and return fixed `timeout` near the configured bound |
| Primary times out and fallback is configured, ready, and distinct | Run exactly the existing one fallback attempt |
| Primary and fallback identities normalize equal | Do not dispatch duplicate fallback |
| `/test` succeeds | Return one bounded reply without queue or QQ send side effects |
| `/test` model output is empty | Return the existing safe model-error template |

#### 5. Good / Base / Bad Cases

- Good: direct primary exceeds 30 seconds, is cancelled, and the distinct fallback is
  admitted by the existing attempt budget.
- Base: a healthy direct primary returns normally under 30 seconds and no fallback
  runs.
- Bad: pass `timeout=30` only to synchronous `Client.post()` and assume total latency
  cannot exceed 30 seconds.
- Bad: construct an @-style prompt in `/test` but call standard `generate_text()`,
  bypassing the direct route being certified.

#### 6. Tests Required

- `tests/test_model_client_module.py` must use a slow async mock transport and assert
  fixed `timeout`, prompt cancellation, and a small wall-clock margin.
- `tests/test_config_utils_module.py` must pin the 30-second default and explicit
  override behavior.
- `tests/test_text_transport_http.py` must assert production does not inject a sync
  client and direct calls use the direct profile.
- `tests/test_inbound_auth.py` must assert `/test` calls `generate_direct_text_raw()`
  with the requested group and `purpose="test_endpoint"`.
- Direct-route integration fakes must accept the profile keyword used by the neutral
  generation API.

#### 7. Wrong vs Correct

Wrong:

```python
with httpx.Client() as client:
    response = client.post(url, timeout=30)  # per-operation, not one total deadline
```

Correct:

```python
async with asyncio.timeout(30):
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.post(url, timeout=30)
```

## Feedback-learning failure contract

- Feedback classification, pending matching, echo tracking, and persistence never
  block prompt construction or reply sending. Register state only after successful
  sends, and schedule persistence through a separate bounded task set.
- Apply per-operation timeouts, a fixed pending-task cap, per-group repository
  serialization, and bounded shutdown cancellation. Busy, timeout, cancellation,
  SQLite failure, malformed contracts, and callback failure map to fixed statuses/
  counters without raw exception messages.
- `disabled` fails closed: do not create trace/pending/echo state and remove stale
  trace from reused event mappings. `observe` may record aggregate diagnostics but
  must not mutate profiles/cards/prompts. An apply failure leaves the previous card
  usable and marks its cache dirty only after a successful exact update.
- Invalid/decreasing clocks clear age-dependent in-memory feedback state. Restart
  begins with empty pending/echo state; no raw interaction is reconstructed.
- SQLite schema migration is transactional and exact. Corrupt, unsafe, partial, or
  future schemas fail content-safely without destructive recreation or version
  advancement.

## Offline Git-index conformance failure contract

- `language_mechanics_v3_git_index.py` is an invented-bytes-only research owner,
  not a runtime or repository reader. Its public failures are exact, content-free,
  low-cardinality codes. The exception message equals the code; raw bytes, path,
  object ID, stat data, `TREE` payload, offset derived from hostile content,
  canonical exception, and Python exception text never cross the public boundary.
- The frozen ordered error taxonomy contains exactly these 31 identities:

```text
index_v3:type
index_v3:size
index_v3:related_scope
index_v3:checksum
index_v3:header
index_v3:version
index_v3:entry_count
index_v3:entry_truncated
index_v3:entry_flags
index_v3:entry_extended
index_v3:entry_mode
index_v3:entry_object_id
index_v3:entry_path
index_v3:entry_order
index_v3:entry_padding
index_v3:related_missing
index_v3:related_mismatch
index_v3:extension_header
index_v3:extension_signature
index_v3:extension_count
index_v3:extension_size
index_v3:extension_boundary
index_v3:canonical
index_v3:conformance_case
index_v3:result_schema
index_v3:result_signature
index_v3:result_replay
index_v3:privacy
index_v3:invalid_arguments
index_v3:source_commit
index_v3:anchor_unpinned
```

- Admission and precedence are fail closed: exact type and size, related scope,
  checksum, header/version/count, each entry's truncation/flags/extended word/
  mode/path/order/padding, related presence/projection, extension framing, and
  aggregate validation. A malformed input is never partially accepted because a
  later field appears valid.
- Unknown internal error names normalize to `index_v3:type`. Delegated canonical
  failures map to `index_v3:canonical`; malformed aggregate shape, replay
  signature, exact expected bytes, and privacy map separately to
  `result_schema`, `result_signature`, `result_replay`, and `privacy`.
- Unknown extension signatures, duplicate extensions, truncated headers,
  oversized or boundary-crossing payload lengths, second extensions, and
  trailing fragments remain separate fixed failures. One valid `TREE` payload is
  opaque: an error must never decode, quote, hash separately, or reveal it.
- The retained Phase-17A artifact at evidence commit
  `ce8533599bfaa18614a9e321949e2e55286b9824` has all 31 error identities and
  all 25 success identities covered, with 65/65 hostile vectors passing their
  exact expected code. Its zero/false aggregate claims do not authorize language,
  model, human, runtime, or production conclusions.
- A historical temporary publisher raised a reporting-only `KeyError` after the
  canonical artifact had already been validated, created with no-replace
  semantics, fsynced, and read back. That helper exception is publication
  orchestration history, not `index_v3:*` owner evidence and not a conformance
  failure. The retained record must disclose it without exposing a path or raw
  input.
- Future fixed evidence publishers must write a content-safe durable receipt
  before making the result target visible. The receipt binds source, expected
  identity, completed validation, target-absence state, attempt count, and zero
  private/future calls. A later writer/reporting exception becomes a separate
  fixed publication failure referencing the receipt; it must not cause silent
  deletion, overwrite, retry, or an alternate success artifact.

## Phase-17B fixture and publication error contract

`language_mechanics_v3_fixture.py` exposes exactly these content-free owner
errors, in this frozen order:

```text
fixture_v3:type
fixture_v3:upstream_identity
fixture_v3:schema
fixture_v3:topology
fixture_v3:profile
fixture_v3:profile_mapping
fixture_v3:condition
fixture_v3:hard_invariant
fixture_v3:candidate_isolation
fixture_v3:schedule
fixture_v3:context
fixture_v3:fingerprint
fixture_v3:cross_partition
fixture_v3:privacy
fixture_v3:canonical
fixture_v3:receipt
fixture_v3:receipt_chain
fixture_v3:source_commit
fixture_v3:anchor_unpinned
fixture_v3:output_state
fixture_v3:publication
fixture_v3:result_state
fixture_v3:invalid_arguments
```

- `type` covers exact built-in type, scalar/list/dict shape, range, enum, token,
  and unknown internal normalization failures. Do not expose Python exception
  class, message, repr, path, or rejected content.
- `upstream_identity` binds the Phase-17A completion/conformance and frozen
  protocol/correction/implementation identities. A mismatched dependency is not
  silently accepted as a schema error.
- `schema` covers exact partition/manifest role and schema shape; `topology`
  covers fixed case/group/session/candidate/silence counts and membership;
  `condition` covers exact `L00/L10/L01/L11/LX/LM` presence and order.
- `profile` validates aggregate-only style cards and their bounded fields;
  `profile_mapping` owns correct-group binding and the same-confidence,
  no-fixed-point LX derangement. `candidate_isolation` owns LM-only echo,
  condition-specific marker use, cross-case leakage, and the rule that six
  candidates remain one case atom.
- `context` covers the exact three invented member turns, bot-token exclusion,
  reply/mention/referent derivation, and target-context consistency. `schedule`
  covers content-derived concise, length, difficulty, confidence, topology, and
  partition schedules. `hard_invariant` covers decision, silence, reply act,
  addressee, fact, search, persona, privacy, style source, and context-reference
  parity that language changes cannot compensate.
- `fingerprint` covers content-derived identity mismatch within a partition;
  `cross_partition` covers any forbidden development/selection/final overlap.
  `privacy` covers aggregate field allowlists, zero private/external counts, and
  false language/model/human/runtime/production claims.
- Delegated canonical parse/render/signature failures normalize to `canonical`.
  Receipt record shape/event fields use `receipt`; previous-line digest,
  sequence, event digest/signature, source-label consistency, truncation,
  reorder, and duplicate failures use `receipt_chain`.
- `source_commit` requires the externally supplied exact built-in lowercase
  40-hex source label. It must reject uppercase, subclasses, malformed values,
  and implicit HEAD/index/environment/process inference. `anchor_unpinned`
  means the externally supplied source does not match the authorized provenance
  freeze or another required frozen identity is not pinned.
- `output_state` covers unsafe parent/target state, pre-existing fixed targets,
  symlink/non-regular files, wrong mode/link count, and incompatible result/
  failure coexistence before a write. `publication` covers no-replace create,
  write/fsync/read-back/inode/mode/link failures and any attempt to invoke the
  already-spent fixed publisher. `result_state` covers result-intent/result-
  committed consistency and any result visible without a valid terminal receipt
  state. `invalid_arguments` is CLI-only and must not include argument content.
- Admission is fail closed and precedence follows the earliest capability
  boundary: exact argument/type and upstream/source anchors; schema/topology/
  profile/condition/context/isolation/schedule/privacy/canonical validation;
  output-state preflight; receipt append/chain; target publication; result
  intent/write/commit. A later-looking valid field never overrides an earlier
  failure.
- Publication failure records may contain only fixed stage, optional fixed
  target role, the fixed `fixture_v3:*` code, source and receipt aggregate
  identities, and zero/false claims. They must not contain case/group/speaker/
  profile/candidate/marker/echo content, prompt, URL, path, exception text, or
  evaluator mechanics.
- The unique valid fixed publication already ended with `result_committed` and
  is permanently spent. Subsequent validation is read-only. A byte mismatch or
  regression failure is retained as a finding and cannot authorize deletion,
  overwrite, regeneration, or retry.

## Phase-17C evaluator error and false-gate contract

Exact content-free error order is:

```text
study_v3:type
study_v3:source_identity
study_v3:anchor_unpinned
study_v3:binding
study_v3:canonical
study_v3:schema
study_v3:fixture_identity
study_v3:manifest_identity
study_v3:topology
study_v3:condition
study_v3:candidate
study_v3:metric
study_v3:hard_invariant
study_v3:contrast
study_v3:bootstrap
study_v3:nonfinite
study_v3:privacy
study_v3:filesystem
study_v3:result_schema
study_v3:result_signature
study_v3:result_replay
study_v3:invalid_arguments
```

- `manifest_identity` includes exact manifest bytes/signature/role records and
  explicit partition-order contract. Canonical map key iteration order is valid
  lexicographic order and is never itself an error. Missing/extra roles or a
  wrong explicit `partition_order` fail.
- Retained source `bb6c47c...` produced `study_v3:manifest_identity` after one
  manifest/development read and before candidate scoring. The result target is
  absent for that source, same-source retry is forbidden, and the failure must
  not be converted into a mechanics gate failure.
- A valid evaluation with a false gate is not a `study_v3:*` execution error.
  Corrected source `85de618...` has a canonical complete result with
  `combined_safe_fit=false`; the artifact remains valid, CLI/publication
  mechanics succeeded, and selection is blocked.
- The false gate cannot be normalized to `metric`, `hard_invariant`, or
  `result_schema`. Exact L11 hard metrics are all 1; context fit is 61/92 due to
  the frozen fragment/support construct conflict. Preserve the named false gate
  and complete aggregate result.
- Result/failure diagnostics remain aggregate-only. Never emit case text,
  tokens, profile markers, echoes, paths, errno, exception text, URLs, prompts,
  identifiers, random states, or bootstrap sample indices.
- Fixed development artifact mismatch or replay failure is retained as evidence
  inconsistency. Do not delete, overwrite, regenerate, or republish the current
  result. Any revised context applicability requires a new versioned protocol,
  evaluator source, result identity, and completion audit.

## Phase-17D context evaluator and publication error contract

The pure evaluator uses this exact content-free order:

```text
study_v3_context:type
study_v3_context:binding
study_v3_context:source_identity
study_v3_context:anchor_unpinned
study_v3_context:length_band
study_v3_context:metric
study_v3_context:contrast
study_v3_context:bootstrap
study_v3_context:canonical
study_v3_context:result_schema
study_v3_context:result_signature
study_v3_context:result_replay
study_v3_context:invalid_arguments
```

The publisher uses this exact content-free order:

```text
context_publication:type
context_publication:source_identity
context_publication:anchor_unpinned
context_publication:output_state
context_publication:filesystem
context_publication:receipt
context_publication:evaluation
context_publication:result
context_publication:failure
context_publication:invalid_arguments
```

- `length_band` covers any disagreement between frozen probe fields and the
  recomputed fragment/one-sentence/short-explanation contract. It may not fall
  back to a manifest label. `metric` covers typed applicability algebra,
  N/A-as-pass, invalid support multiplicity, component order, and
  non-compensable hard-boundary failures.
- The pure evaluator has no filesystem error path because it cannot open or
  locate fixed data. Non-bytes at the bytes boundary fail as `type`. Exact
  caller-supplied fixed identities, binding, source label, canonical result,
  signature, and deterministic replay fail through their named codes.
- `output_state` precedes any fixed input read and covers a pre-existing
  receipt, result, or failure target. The publisher never deletes, replaces, or
  repairs an existing target. `receipt` covers chain, order, append/fsync,
  read-back, prefix hash, terminal state, and post-terminal mutation.
- `evaluation` covers a pure-evaluator exception, non-bytes result, wrong result
  source, or invalid development gates after a durable attempt. `result` covers
  intent/create/write/fsync/read-back/validation identity. `failure` covers the
  signed content-free failure artifact and its terminal receipt event.
- Once `attempt_started` is durable, an execution error must retain the receipt
  and, where possible, one signed failure artifact. Failure output may contain
  only fixed stage/code, aggregate source/receipt/result-state identities,
  operation counts, and zero/false claims. It must not contain input content,
  candidates, turns, facts, style markers, prompts, URLs, paths, exceptions,
  errno, or evaluator aggregates.
- The pre-receipt fixed read at commit `14eddbd...` is a retained authorization
  failure, not a substantive mechanics result. Its stdout is not recoverable as
  official evidence, and source `b445b1b...` must never run again.
- The successful official receipt/result at evidence commit `1ec9edb...` are
  immutable. Artifact mismatch, receipt mutation, result replay mismatch, or a
  later publisher invocation is a retained evidence inconsistency; none may
  authorize regeneration, cleanup, or retry.
- A false tracked-selection gate in a future version must remain a complete
  result, not be normalized to an execution error. It blocks final and cannot
  be retuned or retried under the same source/protocol identity.

## Phase-17F V4 fixture publication and historical-regression error contract

The pure V4 fixture owner retains this exact content-free order:

```text
fixture_v4:type
fixture_v4:upstream
fixture_v4:schema
fixture_v4:canonical
fixture_v4:token
fixture_v4:topology
fixture_v4:context
fixture_v4:schedule
fixture_v4:style
fixture_v4:condition_isolation
fixture_v4:partition_isolation
fixture_v4:freshness
fixture_v4:privacy
fixture_v4:manifest
fixture_v4:bytes_mismatch
```

The spent publisher retains this exact order:

```text
fixture_v4_publication:cli
fixture_v4_publication:source
fixture_v4_publication:index
fixture_v4_publication:output
fixture_v4_publication:receipt
fixture_v4_publication:render
fixture_v4_publication:write
fixture_v4_publication:readback
fixture_v4_publication:result
fixture_v4_publication:failure
```

- The successful source `85e1896b6f7639869ee1f15eb455c1e27154b586` and frozen publisher are permanently
  spent. The publisher must never be imported, opened, called, regenerated, or retried by regression or evaluator tests.
- Retain the earlier wrong-source pre-receipt failure separately. It produced only `fixture_v4_publication:source`, no
  receipt, no render, and no fixed target; it is not a substantive fixture failure.
- Receipt/result/failure diagnostics are aggregate-only. They must not expose fixture text, tokens, turns, paths,
  exception text, errno, prompts, URLs, secrets, QQ identifiers, model output, or evaluator metrics.
- The historical artifact reader uses content-safe fixed assertion codes. A mismatch is retained as evidence drift and
  cannot authorize deletion, overwrite, republishing, relaxed identities, or another publisher invocation.
- Ordinary development verification must not collect the historical all-partition reader. Its module-level exact-target
  gate executes before owner import and skips broad, mixed, repository-root, and node-selector collections.

## OCR contract

- `OpenAICompatibleVisionProvider` is the canonical external OCR adapter.
- `build_ocr_provider()` and `build_ocr_fallback_provider()` use only image
  configuration and never inherit text model/provider/URL/API settings.
- External OCR requires both `OCR_ENABLED=true` and
  `OCR_EXTERNAL_PROVIDER_ALLOWED=true`; mock remains available for tests.
- Provider aliases normalize before route-identity comparison so equivalent
  primary/fallback routes do not duplicate calls.
- Missing image model, URL, API-key env name, or API-key value returns a fixed
  reason such as `missing_model`, `missing_base_url`, `missing_api_key_env`, or
  `missing_api_key`.
- Timeouts, HTTP failures, invalid JSON, malformed response, and unexpected
  exceptions map to fixed reasons. Raw provider details never enter errors.

### Scenario: End-to-end OCR provider deadlines

#### 1. Scope / Trigger

- Trigger: changing `OpenAICompatibleVisionProvider`, `OCR_PROVIDER_TIMEOUT`,
  image primary/fallback sequencing, or the shared OpenAI-compatible POST
  transport.
- Why: HTTPX scalar timeouts bound individual I/O phases, not total wall-clock
  request time. A provider can remain active for minutes while direct replies
  have already continued without image context.

#### 2. Signatures

```python
async def openai_compat.post_json_with_total_deadline(
    url: str,
    *,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout: float,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Response: ...

class OpenAICompatibleVisionProvider:
    timeout: float

    def recognize_image(
        self,
        image: MediaFetchResult,
        *,
        prompt: str = DEFAULT_IMAGE_PROMPT,
    ) -> MediaRecognition: ...

def ocr_fallback_shares_primary_transport() -> bool: ...
```

#### 3. Contracts

- Text and image OpenAI-compatible production requests use the same
  `post_json_with_total_deadline()` transport owner. Do not reintroduce separate
  synchronous provider clients or per-adapter deadline implementations.
- `OCR_PROVIDER_TIMEOUT` is one end-to-end provider deadline covering connect,
  upload, server wait, and response download. The documented/deployed bounded
  value is 30 seconds unless an explicit experiment records another value.
- Invalid, non-finite, zero, or negative provider timeouts return an error
  recognition with fixed `error=timeout` before dispatch.
- Deadline expiry cancels/closes the request and maps to fixed `timeout`. Image
  bytes, prompt, endpoint, credential identity/value, response body, and
  exception text never cross the error/log boundary.
- A primary timeout suppresses fallback when normalized provider kind, chat
  endpoint, and API-key environment identity are equal. Model-only differences
  do not isolate a transport failure.
- A configured fallback with a distinct transport identity remains eligible for
  the existing single fallback attempt. Non-timeout model/response failures keep
  the existing fallback behavior.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Timeout is zero, negative, non-finite, or non-numeric | Fixed error recognition with `timeout`; zero HTTP dispatch |
| Provider exceeds the wall-clock deadline | Cancel request and return `timeout` near the configured bound |
| Primary timeout and fallback transport identity is equal | Return primary timeout; no fallback construction or dispatch |
| Primary timeout and fallback transport identity is distinct | Run at most the existing one fallback attempt |
| Primary succeeds | Return recognition; no fallback |
| HTTP/JSON/shape/internal failure | Return existing fixed content-safe error class |

#### 5. Good / Base / Bad Cases

- Good: a stalled image request is cancelled at 30 seconds and a same-endpoint
  alternate model is not retried.
- Base: a healthy image request completes under the deadline and the existing
  response parser returns a bounded recognition.
- Good: a distinct fallback endpoint may run once after primary timeout.
- Bad: pass `timeout=30` only to `httpx.Client.post()` and claim the complete
  request cannot exceed 30 seconds.
- Bad: treat a different model name on the same endpoint/key as transport
  isolation after timeout.

#### 6. Tests Required

- `tests/test_vision_module.py` must use a slow async mock transport and assert
  request cancellation, fixed `timeout`, a small wall-clock margin, and no image
  or prompt content in the result.
- `tests/test_vision_module.py` must cover invalid/non-finite timeout values.
- `tests/test_bridge_ocr.py` must assert a same-transport timeout does not build
  or dispatch fallback and logs only fixed content-safe fields.
- `tests/test_bridge_ocr.py` must assert an independent-transport fallback still
  succeeds after a primary timeout.
- `tests/test_model_client_module.py` remains the paired regression proving that
  extraction to the shared transport preserves text-model deadline behavior.

#### 7. Wrong vs Correct

Wrong:

```python
with httpx.Client(timeout=timeout) as client:
    response = client.post(url, json=body)
```

Correct:

```python
response = asyncio.run(
    openai_compat.post_json_with_total_deadline(
        url,
        headers=headers,
        body=body,
        timeout=validated_total_timeout,
        transport=transport,
    )
)
```

### Scenario: Route-aware bounded OCR scheduling

#### 1. Scope / Trigger

- Trigger: changing OCR fetch/provider concurrency, route admission, inflight
  joining, scheduled-task caps, background queue expiry, or context-result TTL.
- Why: one shared semaphore lets slow context providers block direct fetch and
  provider work; one route-neutral inflight owner makes urgent work inherit a
  background deadline.

#### 2. Signatures

```python
@dataclass(frozen=True)
class OCRSchedulerConfig:
    fetch_limit: int
    provider_limit: int
    direct_reserved_provider_slots: int
    context_queue_timeout_seconds: float
    context_result_ttl_seconds: float

class OCRScheduler:
    async def run_fetch(route, enqueued_at, operation) -> OCRStageResult: ...
    async def run_provider(route, enqueued_at, operation) -> OCRStageResult: ...
    def context_result_expired(enqueued_at) -> bool: ...

def fetch_and_recognize_one_media_cached(
    ref: MediaRef,
    provider: VisionProvider,
    *,
    route: str = "context",
    scheduled_at: float | None = None,
) -> MediaRecognition: ...
```

#### 3. Contracts

- `ocr_scheduler.py` is the sole owner of OCR fetch/provider semaphores, route
  admission, monotonic queue age, result TTL, and stage observer calls. It must
  not import runtime, media, provider, prompt, group, storage, or outbound owners.
- `OCR_MAX_CONCURRENT_TASKS` retains compatibility as total provider capacity.
  Fetch uses independent `OCR_MAX_CONCURRENT_FETCHES` capacity.
- The effective direct reservation is clamped to `0..provider_limit-1`.
  Background provider capacity is total minus this reservation. Direct acquires
  only total capacity; background acquires background then total capacity.
- Background fetch/provider admission shares one queue deadline measured from
  event scheduling. Expiry returns fixed `stale_context_queue` and performs no
  later stage operation. Once provider work is admitted, Phase-1 provider
  deadline remains its cancellation owner.
- Inflight lanes are `direct|background`: direct joins only direct; background
  prefers direct then background. Direct never joins a background owner.
- Direct/context scheduled event-task sets reject new work at their independent
  caps. A queue-full decision returns no task and performs no recognition.
- Context mutation checks `OCR_CONTEXT_RESULT_TTL_SECONDS`; an expired result may
  remain cacheable but cannot alter recent context.
- A short `OCR_CONTEXT_START_DELAY_MS` gives the same-event direct route a chance
  to become the shared inflight owner; it is part of the background queue age.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Provider total is 2, reservation is 1, one background provider is blocked | Direct can enter the remaining provider slot |
| Provider work is blocked | Independent fetch capacity remains usable |
| Background admission exceeds queue deadline | Fixed stale result; zero provider dispatch |
| Direct inflight exists for the reference | Background joins direct owner |
| Background inflight exists for the reference | Direct creates a direct owner rather than joining |
| Direct/context task count reaches its cap | Return no task; fixed `queue_full` observation |
| Context result exceeds TTL | Do not call context mutation owner |
| Invalid/non-finite scheduler limits/times | Clamp to documented safe defaults/bounds |

#### 5. Good / Base / Bad Cases

- Good: one slow context provider occupies only the background slot while a new
  direct image downloads and enters the reserved provider slot.
- Base: background-only traffic uses the non-reserved capacity and updates context
  when it completes within the TTL.
- Good: a background waiter joins an existing direct inflight and performs one
  provider call.
- Bad: wrap download and provider in the same semaphore.
- Bad: make direct join a background owner merely to avoid one duplicate call.
- Bad: cancel an already admitted synchronous provider thread with a queue timeout;
  provider cancellation remains owned by the Phase-1 transport deadline.

#### 6. Tests Required

- `tests/test_ocr_scheduler_module.py` must cover direct reservation, independent
  fetch capacity, queue expiry with zero operation call, result TTL, invalid
  configuration, and observer failure isolation.
- `tests/test_bridge_ocr.py` must cover route-aware inflight direction, direct and
  context task caps, stale context mutation suppression, existing cache behavior,
  group-filtered drains, and direct wait shielding.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py`, and
  `tests/test_admin_routes.py` must cover fixed scheduler fields/enums, bounded
  numeric samples, low-cardinality metrics, and content-safe capacity summaries.

#### 7. Wrong vs Correct

Wrong:

```python
async with shared_ocr_semaphore:
    fetched = await fetch_image(ref)
    return await recognize(fetched)
```

Correct:

```python
fetch = await scheduler.run_fetch(route, scheduled_at, fetch_operation)
provider = await scheduler.run_provider(route, scheduled_at, provider_operation)
```

### Scenario: Bounded OCR image normalization and content reuse

#### 1. Scope / Trigger

- Trigger: changing downloaded-image decoding, orientation/animation handling,
  provider upload bytes, preprocessing capacity, OCR result cache identity, or
  content-level inflight joining.
- Why: downloaded byte limits do not bound decoded pixels, transient media
  references do not identify duplicate content, and unconditional re-encoding
  can inflate ordinary screenshots and direct-route latency.

#### 2. Signatures

```python
@dataclass(frozen=True)
class ImagePreprocessConfig:
    max_input_pixels: int
    max_output_pixels: int
    max_dimension: int
    max_output_bytes: int
    jpeg_quality: int

def prepare_image(
    fetched: MediaFetchResult,
    config: ImagePreprocessConfig | None = None,
) -> PreparedImage: ...

class OCRScheduler:
    async def run_preprocess(route, enqueued_at, operation) -> OCRStageResult: ...

def ocr_recognition_policy_key(provider: VisionProvider) -> str: ...
```

Environment keys are `OCR_MAX_BYTES_PER_IMAGE`,
`OCR_MAX_CONCURRENT_PREPROCESSES`, `OCR_DIRECT_RESERVED_PREPROCESS_SLOTS`,
`OCR_PREPROCESS_ENABLED`,
`OCR_PREPROCESS_MAX_INPUT_PIXELS`, `OCR_PREPROCESS_MAX_OUTPUT_PIXELS`,
`OCR_PREPROCESS_MAX_DIMENSION`, `OCR_PREPROCESS_MAX_BYTES`,
`OCR_PREPROCESS_JPEG_QUALITY`, `OCR_CONTENT_CACHE_ENABLED`,
`OCR_CONTENT_CACHE_TTL_SECONDS`, and `OCR_CONTENT_CACHE_MAX_ENTRIES`.

#### 3. Contracts

- Compressed download admission is independent from decoded and normalized
  image limits. `OCR_MAX_BYTES_PER_IMAGE` defaults to 16 MiB, parses through
  the fail-safe OCR integer owner, clamps to 1 KiB..32 MiB, and is enforced on
  both declared content length and streamed bytes before preprocessing.
- A declared or streamed compressed input above the configured limit returns
  fixed `max_bytes_exceeded` with empty result content; partial bytes must not
  reach preprocessing, cache, provider, logs, stats, metrics, or admin.
- Safe static JPEG/PNG/WebP/GIF input passes through byte-identically only when
  detected and claimed types match, EXIF orientation is normal, it is not
  animated, and every pixel/dimension/byte bound is satisfied.
- Other accepted images deliberately select frame zero, apply EXIF orientation,
  composite transparency on white, resize within output pixel/dimension limits,
  and encode to bounded PNG or JPEG. More than the input-pixel limit is rejected
  before full decode/provider dispatch.
- Preprocessing has independent total/background capacity. Direct acquires total
  capacity; background acquires background then total capacity and shares the
  existing context queue deadline.
- Reference cache identity and source/normalized content cache identity bind the
  complete recognition policy: primary/fallback route identity, prompt, result
  bound, preprocessing enabled state, normalization version, and normalization
  limits. Credential values never enter the identity.
- Source-content cache is checked before decode; normalized-content cache and
  lane-aware single-flight are checked after preprocessing. Background may join
  direct; direct never joins background.
- Only successful recognition is cached. Raw/normalized bytes and hashes remain
  process-local and never enter logs, runtime stats, Prometheus, admin, research,
  filesystem storage, or exception text.
- Operational rollback sets both `OCR_PREPROCESS_ENABLED=false` and
  `OCR_CONTENT_CACHE_ENABLED=false`; provider deadline and route scheduling
  remain active.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Compressed body is at or below `OCR_MAX_BYTES_PER_IMAGE` | Fetch may succeed and downstream decoded/output limits remain authoritative |
| Declared or streamed body exceeds the compressed limit | Fixed `max_bytes_exceeded`; result content empty; zero preprocessing/provider dispatch |
| Invalid compressed-limit environment value | Use 16 MiB default before runtime start |
| Compressed-limit value below 1 KiB or above 32 MiB | Clamp to the nearest hard bound before runtime start |
| Empty input | Fixed `empty_image`; zero provider dispatch |
| Pillow unavailable | Fixed `preprocess_unavailable`; zero provider dispatch |
| Unsupported/corrupt image | Fixed `unsupported_image|decode_error`; no exception text |
| Decoded pixels exceed bound or Pillow bomb guard fires | Fixed `input_pixels_exceeded`; zero provider dispatch |
| Final encoding cannot meet byte bound | Fixed `output_bytes_exceeded`; never send source bytes as fallback |
| Different references contain identical source bytes | Source-content hit skips preprocessing/provider |
| Different encodings normalize identically | One normalized provider owner/result |
| Direct arrives behind background owner | Create a direct owner; do not join background |
| Prompt/model/fallback/preprocess policy changes | Reference and content cache miss |
| Invalid/non-finite env limits | Clamp to documented defaults/hard bounds before runtime start |

#### 5. Good / Base / Bad Cases

- Good: a 15 MiB compressed image below 24 MP is fetched, then normalized
  below the independent 8 MP / 4 MiB output bounds before provider use.
- Good: a normal static PNG inside every bound reaches the provider unchanged.
- Good: two refreshed CDN references with identical bytes reuse one successful
  recognition without exposing the content digest.
- Base: an animated GIF becomes one bounded static frame before provider upload.
- Base: rollback restores `OCR_MAX_BYTES_PER_IMAGE=6291456` without changing
  preprocessing, provider, prompt, participation, or send behavior.
- Bad: raise at import time with raw `int(os.getenv("OCR_MAX_BYTES_PER_IMAGE"))`.
- Bad: increase the compressed limit and decoded/output/concurrency limits in the
  same experiment, making reliability and resource effects unidentifiable.
- Bad: decode every image before checking header dimensions.
- Bad: always re-encode screenshots merely to create a canonical hash.
- Bad: use a hash-only cache key that omits prompt/model/fallback/preprocess policy.
- Bad: publish exact dimensions, hashes, references, or provider identities in
  admin or metrics.

#### 6. Tests Required

- `tests/test_media_fetch_module.py` covers acceptance above 6 MiB through
  16 MiB plus declared/streamed rejection above the configured limit with empty
  result content.
- `tests/test_image_preprocess_module.py` covers byte-identical pass-through,
  an invented approximately 15 MiB compressed input normalized within unchanged
  output bounds, EXIF, frame zero, resizing, corrupt/bomb/error handling, Pillow
  absence, and repr privacy.
- `tests/test_ocr_scheduler_module.py` covers independent preprocessing
  capacity and direct reservation.
- `tests/test_bridge_ocr.py` covers source/normalized reuse, cross-reference
  single-flight direction, policy invalidation, invalid/default/min/max compressed
  input configuration, coarse 4-8/8-16/16+ MiB buckets, and zero provider dispatch
  after preprocessing failure.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py`, and
  `tests/test_admin_routes.py` assert fixed aggregate fields and absence of
  content/hash/reference/provider data.

#### 7. Wrong vs Correct

Wrong:

```python
key = sha256(image_bytes).hexdigest()
result = cache.get(key)
normalized = Image.open(BytesIO(image_bytes)).convert("RGB")
```

Correct:

```python
policy_key = ocr_recognition_policy_key(provider)
source_hit = cached_ocr_content_result(
    ref, digest=source_digest, cache_level="source_content",
    policy_key=policy_key, route=route,
)
prepared = await scheduler.run_preprocess(route, scheduled_at, normalize)
```

Wrong:

```python
OCR_MAX_BYTES_PER_IMAGE = int(os.getenv("OCR_MAX_BYTES_PER_IMAGE", "6291456"))
```

Correct:

```python
OCR_MAX_BYTES_PER_IMAGE = _ocr_env_int(
    "OCR_MAX_BYTES_PER_IMAGE",
    16 * 1024 * 1024,
    minimum=1024,
    maximum=32 * 1024 * 1024,
)
```

### Scenario: Invented-only semantic provider payload size ablation

#### 1. Scope / Trigger

- Trigger: benchmarking or changing the pixels/encoded bytes sent from bounded
  preprocessing to the semantic vision provider.
- Why: local OCR and semantic understanding have different resolution needs;
  lowering their shared image would confound fast text quality with provider
  latency, while payload reduction alone is not evidence of semantic safety.

#### 2. Signatures

```python
CONDITION_ORDER = ("C0", "C1", "C2")

def offline_result() -> dict[str, object]: ...
def run_benchmark(
    provider: VisionProvider,
    *,
    invoker: BenchmarkInvoker | None = None,
) -> dict[str, object]: ...
def run_live() -> dict[str, object]: ...
def main(argv: list[str] | None = None) -> int: ...
```

C0 is 8 MP / 4 MiB, C1 is 4 MP / 2 MiB, and C2 is 2 MP / 1 MiB.
Every derivative delegates decode, resize, and encode behavior to
`image_preprocess.prepare_image()` with the frozen condition config.

#### 3. Contracts

- Default CLI execution is offline, deterministic, and performs zero network,
  provider, OneBot, QQ, send, runtime mutation, or persistence operations.
- `--live` is the only network-capable shape. It requires the canonical ready
  primary image route, uses its 30-second total deadline, makes exactly 18 calls
  over three invented fixtures/two repeats/three conditions, and has no fallback.
- Repeat order is C0/C1/C2 then C2/C1/C0 for every fixture. Fixture and condition
  definitions are frozen before the live open.
- Provider text is bounded to 4,000 characters for scoring, never enters result
  objects or output, and is discarded after exact-token/visual/forbidden scoring.
- Output may contain condition names, counts, fixed error classes, latency,
  invented payload bytes/pixels, recall ratios, gate booleans, and zero-side-effect
  claims only. It must not contain prompt, fixture text, provider response,
  endpoint/model/provider identity, credential name/value, image bytes/hash,
  PID, timestamp, or private identifier.
- A live gate failure exits one and selects `none`. Payload/latency improvement
  cannot override any frozen quality failure, including when C1 matches C0.
- This benchmark has no return path into runtime payload selection, cache identity,
  provider dispatch, prompt/context, participation, language, or send.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Default invocation | `offline_ready`, provider/network/OneBot/QQ counts all zero |
| Invalid/unready live route | Fixed `benchmark_error:live_unavailable`, exit two |
| Fixture/normalization unavailable | Fixed `benchmark_error:preprocess_error`, exit two |
| Unexpected exception contains private content | Fixed `benchmark_error:unknown` without exception text, exit two |
| Valid live run with every gate true | `benchmark_passed` and selected C2 then C1 priority, exit zero |
| Valid live run with any treatment gate false | `benchmark_gate_failed`, selected `none`, exit one |
| C1 reduces size/latency but misses frozen visual gate | Retain negative result; production remains unchanged |

#### 5. Good / Base / Bad Cases

- Good: run the default offline CLI in tests and assert exact zero-call fields.
- Good: alternate treatment order and require fixed text/visual/forbidden gates
  before interpreting latency.
- Base: C1 equals C0 quality but both miss an absolute preregistered gate; record
  the result as failed rather than silently changing to post-hoc non-inferiority.
- Bad: lower `OCR_PREPROCESS_MAX_OUTPUT_PIXELS` globally, which also degrades the
  local OCR fast signal.
- Bad: print raw model text to diagnose a failed quality group.
- Bad: approve C1 because payload fell by 50% while a quality gate is false.

#### 6. Tests Required

- `tests/test_ocr_payload_benchmark.py` must cover deterministic invented bytes,
  every condition bound, fixed alternating schedule, content-hidden scoring,
  offline zero-call output, treatment selection mechanics, gate-failure exit, and
  unknown-exception redaction.
- Affected verification includes image preprocessing, vision provider, canonical
  model routing/config, model deadline, compilation, and `git diff --check`.
- Live execution command:

```bash
source scripts/load_env.sh .env
./venv/bin/python -m qq_hermes_bridge.ocr_payload_benchmark --live
```

#### 7. Wrong vs Correct

Wrong:

```python
if payload_reduction >= 0.50:
    return "C1"
```

Correct:

```python
passed = (
    all_calls_succeeded
    and token_recall == 1.0
    and visual_recall == 1.0
    and forbidden_hits == 0
    and payload_reduction >= 0.50
    and paired_latency_reduction >= 0.10
)
selected = condition if passed else "none"
```

### Scenario: One-shot disjoint semantic payload confirmation

#### 1. Scope / Trigger

- Trigger: Phase-7 payload ablation reduces latency/bytes and matches aggregate
  control quality but fails its absolute gate.
- Why: a post-hoc gate rewrite would invalidate the evidence. One disjoint
  confirmation may test control-relative non-inferiority; any failure must stop
  the payload-compression branch.

#### 2. Signatures

```python
CONDITION_ORDER = ("D0", "D1")
FIXTURE_ORDER = (
    "chinese_small_text", "tall_chat_panel", "bar_chart",
    "rotated_notice", "icon_grid", "receipt_table",
)

def offline_result() -> dict[str, object]: ...
def run_confirmation(
    provider: VisionProvider,
    *,
    invoker: ConfirmationInvoker | None = None,
) -> dict[str, object]: ...
def run_live() -> dict[str, object]: ...
```

D0 remains 8 MP / 4 MiB; D1 is 4 MP / 2 MiB. Two alternating repeats over six
fixtures produce exactly 24 live calls.

#### 3. Contracts

- Phase-8 seeds, expected text, fixtures, and output aliases are disjoint from
  Phase 7. The owner may reuse canonical provider readiness/JSON mechanics but
  never Phase-7 provider responses or scores.
- Chinese fixtures require the fixed Noto Sans CJK SC collection face; absence
  returns `confirmation_error:font_unavailable` without a local path.
- Default execution is offline and zero-network. `--live` is explicit, primary-
  route-only, 30-second-total-deadline, no-fallback, no-production-mutation.
- D1 must meet aggregate text/visual floors, equal-or-better aggregate control
  recall, equal-or-better text and visual counts for every F0...F5 fixture,
  zero forbidden claims, at least 50% payload reduction, and at least 10% paired
  median latency reduction.
- Output may expose only D0/D1 aggregates and F0...F5 required/found counts.
  Expected text, fixture meaning, prompt, provider response/identity, endpoint,
  credential, image bytes/hash, timestamp, PID, and private IDs remain hidden.
- Any false gate returns `confirmation_gate_failed`, `selected_condition=none`,
  `branch_terminated=true`, exit one. No third confirmation is allowed.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Default invocation | Deterministic `offline_ready` and all external-call counts zero |
| Font unavailable | Fixed `confirmation_error:font_unavailable`, exit two |
| Live route unavailable | Fixed `confirmation_error:live_unavailable`, exit two |
| Unexpected private exception | Fixed `confirmation_error:unknown` without exception text |
| Every conjunctive D1 gate passes | `confirmation_passed`; later runtime phase authorized only |
| One D0/D1 call fails or one fixture regresses | Terminal `confirmation_gate_failed` |
| Control timeout inflates paired latency benefit | Gate still fails on call success; do not claim clean latency causality |

#### 5. Good / Base / Bad Cases

- Good: D1 improves aggregate recall yet one fixture loses a visual group; stop
  the branch because per-fixture non-inferiority is false.
- Good: retain a control timeout as evidence rather than deleting the pair.
- Base: a valid terminal negative result still proves D1 payload and latency
  mechanics, but authorizes no runtime change.
- Bad: rerun until the stochastic fixture passes.
- Bad: drop the regressed F2 fixture or remove its visual group after opening.
- Bad: use D1 in production because aggregate visual recall equals D0.

#### 6. Tests Required

- `tests/test_ocr_payload_confirmation.py` covers Phase-7 disjointness,
  deterministic CJK fixtures, exact bounds/schedule, positive mechanics, a
  one-fixture regression stop, offline zero calls, and exception redaction.
- Phase-7 benchmark regression must stay green after exposing the shared
  canonical live-provider builder.
- Affected/full verification, service health, and `git diff --check` are required.

#### 7. Wrong vs Correct

Wrong:

```python
passed = treatment_visual_recall >= control_visual_recall
```

Correct:

```python
passed = (
    every_call_succeeded
    and treatment_text_recall >= max(control_text_recall, 0.95)
    and treatment_visual_recall >= max(control_visual_recall, 0.85)
    and every_fixture_is_noninferior
    and forbidden_hits == 0
    and payload_reduction >= 0.50
    and paired_latency_reduction >= 0.10
)
branch_terminated = not passed
```

### Scenario: Invented-only semantic output-token budget ablation

#### 1. Scope / Trigger

- Trigger: benchmarking an explicit OpenAI-compatible vision generation ceiling
  while the semantic payload and post-response character clip remain fixed.
- Why: median OCR responses may leave token headroom, but production has a long
  result-length tail. A direct cap change would conflate latency with truncation.

#### 2. Signatures

```python
class OpenAICompatibleVisionProvider:
    max_output_tokens: int = 0

def build_openai_compatible_vision_request(
    *, max_result_chars: int, max_output_tokens: int = 0, ...
) -> dict[str, Any]: ...

CONDITION_ORDER = ("W0", "W1", "W2")

def run_benchmark(
    provider: VisionProvider,
    *, invoker: BenchmarkInvoker | None = None,
) -> dict[str, object]: ...
```

W0 is 1,264 tokens, W1 is 832, and W2 is 640. All use the same prepared
8 MP / 4 MiB image and the same 1,600-character post-response clip.

#### 3. Contracts

- Provider `max_output_tokens=0` preserves the existing ceiling derived from
  `max_result_chars`. Live execution additionally requires the zero override, a
  1,600-character clip, and an exact 1,264-token W0 derivation before dispatch.
  A nonzero explicit value is clamped to `64..4096`; every
  production provider builder keeps the zero default.
- Default benchmark execution is deterministic and performs zero network, model,
  OneBot, QQ, send, runtime mutation, or persistence operations. `--live` alone
  may clone the canonical ready primary provider with W0/W1/W2 overrides.
- Four Phase-7/8-disjoint invented fixtures, two repeats, and a fixed rotated
  schedule produce exactly 24 live calls. Prompt, payload, provider route, model,
  endpoint, credential route, deadline, fallback absence, and scoring remain fixed.
- Provider text is transient, bounded before scoring, never persisted, and never
  returned. Output may contain only W0/W1/W2 aggregate latency/length/quality,
  F0...F3 required/found counts, fixed errors, and gate booleans.
- A treatment requires every call, aggregate and per-fixture text/visual
  non-inferiority, absolute recall floors, zero forbidden claims, complete final
  sentinels, a safe returned-length P90, and at least 10% paired median latency
  reduction. W2 has priority, then W1. Any all-treatment failure selects `none`
  and terminates this branch without changing production.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Provider override is zero and clip/control match | Existing 1,264-token W0 request budget |
| Explicit override is below/above bounds | Clamp to 64/4096 without exception |
| Default benchmark invocation | `offline_ready`; all external-call counts zero |
| Fixture/font/preprocess/live route unavailable | Fixed content-safe benchmark error, exit two |
| Live clip or derived control differs | Fixed `control_mismatch`, zero dispatch, exit two |
| One call, fixture, sentinel, length, forbidden, or latency gate fails | Treatment false; no production selection |
| Both treatments pass | Select W2; a later rollout phase is still required |
| Only W1 passes | Select W1; a later rollout phase is still required |

#### 5. Good / Base / Bad Cases

- Good: clone the ready provider with one explicit ceiling per scheduled call and
  leave the original provider at zero.
- Good: retain a terminal negative result when shorter output loses the final row.
- Base: W1 matches quality but has no latency benefit; select none.
- Bad: lower `OCR_MAX_RESULT_CHARS`, change the prompt, or compress the payload in
  the same experiment.
- Bad: print model text or rerun after a stochastic gate failure.

#### 6. Tests Required

- `tests/test_vision_module.py` covers derived behavior, explicit override, clamps,
  and the production-builder zero default.
- `tests/test_ocr_output_budget_benchmark.py` covers disjoint deterministic
  fixtures, exact rotation, provider cloning, positive selection, W2-to-W1
  fallback, every terminal gate family, fixed errors, offline zero calls, and
  content-hidden output.
- Payload benchmark/confirmation, image preprocess, OCR routing, compile, full
  regression, service health, and `git diff --check` remain required.

#### 7. Wrong vs Correct

Wrong:

```python
# A documented default is not proof that this is the live control.
return run_benchmark(live_provider_from_env())
```

Correct:

```python
provider = live_provider_from_env()
_validate_live_control(provider)  # zero dispatch on any clip/control drift
return run_benchmark(provider)
```


### Scenario: Invented-only semantic OCR model ablation

#### 1. Scope / Trigger

- Trigger: comparing or changing the semantic image model after transport,
  payload, output-token, scheduling, and local-OCR branches have been measured.
- Why: provider time remains the dominant stage, but changing a model directly
  would conflate latency with transcription/visual quality and route identity.

#### 2. Signatures

~~~python
CONDITION_ORDER = ("M0", "M1")
FIXTURE_ORDER = (
    "schedule_board", "network_diagram", "weather_cards",
    "inventory_table", "rotated_labels", "noisy_scene",
)

def offline_result() -> dict[str, object]: ...
def run_benchmark(
    providers: dict[str, VisionProvider],
    *, prompt: str, invoker: ModelInvoker | None = None,
) -> dict[str, object]: ...
def live_conditions_from_env() -> tuple[dict[str, VisionProvider], str]: ...
def run_live() -> dict[str, object]: ...
~~~

M0 is the effective primary image model. M1 is a dataclass clone of M0 with only
the configured secondary model field replaced.

#### 3. Contracts

- Default execution is deterministic and performs zero provider, network,
  OneBot, QQ, send, runtime mutation, or persistence calls.
- Live preflight requires ready OpenAI-compatible primary and secondary routes,
  the same normalized endpoint and credential environment identity, nonempty
  different models, and M0 zero explicit token override. M1 inherits M0 endpoint,
  credential, adapter, deadline, result cap, token override, transport and name.
- Effective preprocess values must equal the frozen 24 MP input, 8 MP output,
  dimension 8192, 4 MiB output and JPEG quality 88 control. The effective
  production image prompt must be nonempty and is passed unchanged to both arms.
- Six Phase-7/8/11/12-disjoint invented fixtures, two alternating repeats and two
  conditions make exactly 24 no-fallback calls.
- Provider text/description is transient, bounded to 4,000 comparison characters,
  scored, and discarded. Output contains M0/M1 and F0...F5 aggregates only; model,
  provider, endpoint, credential, prompt, fixture text, response, bytes/hash,
  timestamp, PID, path, URL and private identifiers are forbidden.
- M1 requires all calls, aggregate and per-fixture text/visual non-inferiority,
  absolute text recall 0.97, visual recall 0.90, zero forbidden claims, every late
  sentinel, at least 20% paired median latency reduction, and P90 no worse than M0.
- A live false gate exits one, selects none, and closes this candidate. A pass
  authorizes only a separate runtime rollout; this module cannot alter production.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Default invocation | offline_ready and every external-call count zero |
| Route readiness or any non-model field differs | benchmark_error:control_mismatch, zero dispatch, exit two |
| Fixture/font/preprocess unavailable | Fixed content-safe error, zero or bounded completed calls |
| Unexpected exception contains private content | benchmark_error:unknown without exception text |
| Every M1 gate passes | benchmark_passed, selected M1, production unchanged |
| One call, fixture, quality, forbidden, sentinel or latency gate fails | benchmark_gate_failed, selected none, exit one |
| Live run already opened | Preserve result; do not rerun or rewrite gates |

#### 5. Good / Base / Bad Cases

- Good: clone the exact M0 provider and replace only model after same-transport
  preflight.
- Good: M1 is faster but loses one visual group in F2; select none.
- Base: M1 matches quality but improves latency by only 15%; select none.
- Bad: construct M1 from its own endpoint/credential values without proving
  equality, or allow configured fallback sequencing inside each call.
- Bad: print model output/identity, weaken the 20% gate, drop a fixture, or rerun
  after a terminal negative result.
- Bad: change production model directly from a synthetic-only pass.

#### 6. Tests Required

- tests/test_ocr_model_benchmark.py must cover deterministic disjoint fixtures,
  exact payload bounds/schedule, zero-call offline output, content privacy,
  fixed scoring, model-only clone equality, every control mismatch, aggregate and
  per-fixture quality, call failure, latency failure, sentinel/forbidden gates,
  fixed errors, and CLI exit behavior.
- Adjacent payload/output/provider/preprocess/config tests, compile, full
  proportional regression, diff checks, committed-source preflight, one-shot live
  execution, and before/after service health are required.

#### 7. Wrong vs Correct

Wrong:

~~~python
candidate = build_vision_provider(
    fallback_provider,
    model=fallback_model,
    base_url=fallback_url,
    api_key_env=fallback_key,
)
~~~

Correct:

~~~python
assert same_transport_and_controls(primary, configured_secondary)
candidate = dataclasses.replace(primary, model=configured_secondary.model)
result = run_benchmark({"M0": primary, "M1": candidate}, prompt=effective_prompt)
# result has no return path into runtime model selection.
~~~

### Scenario: Invented-only semantic OCR prompt reliability ablation

#### 1. Scope / Trigger

- Trigger: comparing a candidate semantic image prompt after the model-only
  branch failed its frozen reliability gate.
- Why: prompt wording may improve visible-text completeness and visual-relation
  coverage, but a direct production edit would conflate quality, latency and
  provider-load effects without a reproducible control.

#### 2. Signatures

~~~python
CONDITION_ORDER = ("P0", "P1")
FIXTURE_ORDER = (
    "transit_map", "line_chart", "message_meme",
    "device_dashboard", "menu_poster", "object_shelf",
)

def validate_prompt_controls(control: object, treatment: object) -> dict[str, str]: ...
def offline_result() -> dict[str, object]: ...
def run_benchmark(
    provider: VisionProvider,
    *, prompts: dict[str, str], invoker: PromptInvoker | None = None,
) -> dict[str, object]: ...
def live_inputs_from_env() -> tuple[VisionProvider, dict[str, str]]: ...
def run_live() -> dict[str, object]: ...
~~~

P0 is the exact effective production image prompt. P1 is one frozen compact
structured prompt. Both conditions use the same provider object and prepared
image object; only the `prompt=` argument changes.

#### 3. Contracts

- Default execution is deterministic and performs zero provider, network,
  OneBot, QQ, send, runtime mutation or persistence calls.
- Live preflight requires a ready OpenAI-compatible effective primary provider,
  zero explicit output-token override, P0 length 41 and the frozen P0 SHA-256,
  nonempty/different P1 of at most 240 characters, and the exact 24 MP input,
  8 MP output, dimension 8192, 4 MiB output and JPEG quality 88 preprocess control.
- Six prior-benchmark-disjoint invented fixtures, two alternating repeats and
  two prompt conditions make exactly 24 calls with no fallback, retry, cache,
  single-flight or production mutation.
- Provider text/description is transient, bounded to 4,000 comparison characters,
  scored and discarded. Output contains P0/P1 and F0...F5 aggregate counts,
  fixed errors, latency/length summaries and booleans only; prompt text, fixture
  text, provider response/identity, endpoint, credential, model, bytes/hash, URL,
  path, PID, timestamp and private identifiers are forbidden.
- P1 requires all calls; text recall at least P0 and 0.97; per-fixture text and
  visual non-inferiority; visual recall at least P0 plus 0.20 and at least 0.80;
  strict visual improvement on at least four fixtures; zero forbidden claims;
  every late sentinel; returned-character P90 at most 600; paired median latency
  no more than 5% slower; and latency P90 no more than 10% slower than P0.
- A false live gate exits one, selects none and closes P1. A pass authorizes only
  a separate default-off rollout; this module cannot alter the production prompt.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Default invocation | `offline_ready` and every external-call count zero |
| P0 hash/length mismatch, invalid P1, provider/token/preprocess drift | `benchmark_error:control_mismatch`, zero dispatch, exit two |
| Fixture/font/preprocess unavailable | Fixed content-safe error, zero dispatch before live schedule |
| Unexpected exception contains private content | `benchmark_error:unknown` without exception text |
| Every P1 gate passes | `benchmark_passed`, selected P1, production unchanged |
| Any call, quality, fixture, forbidden, sentinel, length or latency gate fails | `benchmark_gate_failed`, selected none, exit one |
| Live run already opened | Preserve result; do not rerun, replace fixtures or rewrite gates |

#### 5. Good / Base / Bad Cases

- Good: validate the effective P0 identity, then alternate P0/P1 on the same
  provider and same six prepared payloads.
- Good: P1 improves aggregate visual recall but regresses one fixture; select none.
- Base: P1 preserves quality but paired median latency is 6% slower; select none.
- Bad: build a second provider for P1, change payload/token/model with the prompt,
  or let production fallback execute inside each benchmark call.
- Bad: print prompt/fixture/provider output, weaken the gate, drop a fixture, or
  rerun after a terminal negative result.
- Bad: write P1 to `OCR_IMAGE_PROMPT` directly from an invented-only pass.

#### 6. Tests Required

- `tests/test_ocr_prompt_benchmark.py` must cover frozen P0 hash/length and P1
  bounds, deterministic disjoint fixtures, exact payload/schedule, zero-call
  offline output, prompt/content/provider privacy, scoring, same-provider
  prompt-only isolation, every preflight mismatch, aggregate and per-fixture
  text/visual gates, strict-improvement count, call/forbidden/sentinel/length/
  median/P90 latency failures, fixed errors and CLI exits.
- Adjacent OCR benchmark/provider/preprocess/config tests, compile, full
  proportional regression, diff checks, committed-source preflight, one-shot live
  execution and before/after service health are required.

#### 7. Wrong vs Correct

Wrong:

~~~python
treatment_provider = build_vision_provider(model="faster-model")
result = run_benchmark(treatment_provider, prompts={"P0": old, "P1": new})
os.environ["OCR_IMAGE_PROMPT"] = new
~~~

Correct:

~~~python
provider, prompts = live_inputs_from_env()  # zero-request frozen-control check
result = run_benchmark(provider, prompts=prompts)
# The same provider/payload is used for P0/P1 and result cannot mutate runtime.
~~~

### Scenario: One-shot local OCR angle-classifier confirmation

#### 1. Scope / Trigger

- Trigger: deciding whether the existing RapidOCR local owner should enable
  `use_angle_cls` after rotated text was observed as a plausible local empty-
  result cause.
- Why: the direct prompt waits only 1200 ms, so rotation recall can improve the
  fast signal only if the classifier remains well inside that budget. A direct
  production toggle would otherwise mix recall benefit with unmeasured latency.

#### 2. Signatures

~~~python
ARMS = ("control", "angle_cls")

def fixture_definitions() -> tuple[AngleFixture, ...]: ...
def render_fixtures() -> dict[str, bytes]: ...
def fixed_schedule() -> tuple[ScheduledCall, ...]: ...
def control_config() -> LocalOCRConfig: ...
def treatment_config() -> LocalOCRConfig: ...
def run_benchmark(
    engine_factory: EngineFactory | None = None,
    *,
    clock: Clock = time.monotonic,
) -> dict[str, Any]: ...
def validate_result(value: object) -> dict[str, Any]: ...
def main(argv: list[str] | None = None) -> int: ...
~~~

The control is the exact production local configuration with
`use_angle_cls=false`; the treatment changes only that field to true. Six fixed
F0...F5 fixtures cover 0, +12, -12, 90, 180 and 270 degrees. Three repeats per
arm produce exactly 36 alternating calls after one engine warmup per arm.

#### 3. Contracts

- Fixture text/images are deterministic, invented and disjoint from the opened
  exploratory probe. Exact SHA-256 values are checked before engine construction,
  warmup or inference; drift performs zero OCR calls.
- The owner imports only Pillow and `local_ocr`. It reads no runtime log, archive,
  group data, `.env`, media reference or private input; it performs no network,
  provider/model, OneBot/QQ, send, persistence or production mutation.
- A0/A1 keep detector side 1024, confidence 0.50, 64 lines, 800 result characters,
  font owner, fixture bytes, schedule, scoring and installed RapidOCR/ONNX version
  fixed. Only `use_angle_cls` differs.
- OCR text is transient and used only for invented marker scoring. Output contains
  arm/family counts, recall, latency, contrasts, booleans and fixed errors only;
  it excludes fixture/OCR text, image bytes/hash, font/input path, prompt,
  provider/endpoint/credential, timestamp, PID and private identifiers.
- A1 passes only with 18/18 successful calls, exact token/full recall 1.0, no
  F0/F1/F2 full-recall regression, strict improvement on at least two F3/F4/F5
  families, full-recall gain at least 0.20, median/P90/max at most
  250/400/<1200 ms and median overhead at most 100 ms.
- Run the benchmark once from committed implementation source. A false gate is a
  valid retained result with `selected=none`; it cannot be rerun after changing
  fixtures, thresholds or scoring.
- A pass authorizes only the existing private
  `OCR_LOCAL_USE_ANGLE_CLS=true` configuration change plus restart/health/smoke/
  rollback verification. It cannot change semantic provider/model/prompt/payload/
  deadline, direct wait, scheduler, cache, context, participation, language or send.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Pillow/font unavailable or fixture hash drift | Fixed `angle_benchmark:font|fixture`; zero engine construction on hash drift; exit two |
| Engine construction, warmup or inference raises | Fixed `angle_benchmark:execution` without exception/content text; exit two |
| Invalid CLI arguments | Fixed `angle_benchmark:type`; zero benchmark calls; exit two |
| Result schema/count/formula/gate/privacy is forged | Fixed `angle_benchmark:result`; no production decision |
| Every frozen A1 gate passes | `status=passed`, `selected=angle_cls`, exit zero |
| Any valid A1 gate fails | `status=gate_failed`, `selected=none`, exit one |
| Confirmation already opened | Preserve the first result; do not rerun or rewrite fixtures/gates |

#### 5. Good / Base / Bad Cases

- Good: verify all six fixture hashes, alternate the same bytes across A0/A1,
  discard transient text and publish only aggregate recall/latency.
- Good: A1 recovers 90/180-degree text with 60 ms median overhead and remains
  below every latency bound; only the existing private boolean may roll out.
- Base: A1 improves aggregate recall but misses one upright/mild-tilt family or
  exceeds one latency bound; retain `selected=none`.
- Bad: enable the production flag from the exploratory probe, lower the threshold
  after a failure, drop a rotation family, print OCR text, or rerun until passing.
- Bad: modify semantic routing, prompt timing, scheduler or reply behavior in the
  same confirmation.

#### 6. Tests Required

- `tests/test_ocr_local_angle_benchmark.py` must pin deterministic fixture hashes,
  exploration disjointness, exact 36-call alternating schedule, classifier-only
  config difference, every frozen gate, strict result validation, fixed CLI
  errors, aggregate privacy, missing dependency/font behavior, zero external
  imports/actions and hash-drift-before-engine construction.
- `tests/test_local_ocr_module.py`, `tests/test_image_preprocess_module.py`,
  `tests/test_bridge_ocr.py`, `tests/test_config_utils_module.py` and
  `tests/test_admin_routes.py` remain green; compile and `git diff --check` are
  required before the implementation commit.
- The real installed-engine command is run exactly once after that commit:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_angle_benchmark
~~~

#### 7. Wrong vs Correct

Wrong:

~~~python
os.environ["OCR_LOCAL_USE_ANGLE_CLS"] = "true"
result = run_exploratory_probe_until_passed()
~~~

Correct:

~~~python
result = run_benchmark()  # once, from committed source
selected = result["selected"]
# Only a passing angle_cls result authorizes the existing private boolean rollout.
~~~

### Scenario: One-shot local OCR detector max-side confirmation

#### 1. Scope / Trigger

- Trigger: deciding whether the existing RapidOCR local owner should change
  detector max-side from 1024 to 1600 after a real direct local miss completed
  inside the unchanged 1200 ms wait.
- Why: a larger detector input can recover small or dense text, but it is useful
  to the direct fast path only when recall improves without crossing its latency
  budget. A direct production change would otherwise mix benefit and cost.

#### 2. Signatures

~~~python
ARMS = ("side_1024", "side_1600")

def fixture_definitions() -> tuple[DetSideFixture, ...]: ...
def render_fixtures() -> dict[str, bytes]: ...
def fixed_schedule() -> tuple[ScheduledCall, ...]: ...
def control_config() -> LocalOCRConfig: ...
def treatment_config() -> LocalOCRConfig: ...
def run_benchmark(
    engine_factory: EngineFactory | None = None,
    *,
    clock: Clock = time.monotonic,
) -> dict[str, Any]: ...
def validate_result(value: object) -> dict[str, Any]: ...
def main(argv: list[str] | None = None) -> int: ...
~~~

The control is the exact deployed local configuration with detector max-side
1024. The treatment changes only that field to 1600. Six fixed F0...F5 invented
fixtures cover an easy landscape control, small labels, dense columns, a long
screenshot, a wide board and a compact grid. Three repeats per arm produce
exactly 36 alternating measured calls after one warmup per arm.

#### 3. Contracts

- Exact SHA-256 values for all deterministic invented PNG fixtures are checked
  before engine construction, warmup or inference. Drift performs zero OCR calls.
- The owner imports only Pillow and `local_ocr`. It reads no `.env`, runtime log,
  archive, group data, real image, media reference or private input and performs
  no network, provider/model, OneBot/QQ, send, persistence or production mutation.
- L0/L1 keep angle classification true, confidence 0.50, 64 lines, 800 result
  characters, prepared bytes, font owner, schedule, scoring and installed
  RapidOCR/ONNX model files fixed. Only detector max-side differs.
- OCR text is transient and used only for invented-marker scoring. Output contains
  arm/family counts, recall, latency, contrasts, booleans and fixed errors only;
  it excludes fixture/OCR text, image bytes/hash, paths, dependency identity,
  prompt, provider/endpoint/credential, timestamp, PID and private identifiers.
- L1 passes only with 18/18 successful calls, token recall at least 0.95, full
  recall at least 0.833333, no F0 regression, strict full-recall improvement on
  at least two F2...F5 families, absolute full-recall gain at least 0.15,
  median/P90/max at most 450/900/<1200 ms and median overhead at most 300 ms.
- Run the benchmark once from committed implementation source. A false gate is a
  valid retained result with `selected=none`; do not rerun after changing fixtures,
  thresholds, treatment value, schedule or scoring.
- A pass authorizes only private `OCR_LOCAL_DET_MAX_SIDE=1600` plus restart,
  health, admin, invented local-only smoke and 1024 rollback verification. It
  cannot change tracked defaults, semantic behavior, direct wait, prompt/context,
  scheduler, participation, language or send behavior.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Pillow/font unavailable or fixture hash drift | Fixed `det_side_benchmark:font|fixture`; zero engine construction on hash drift; exit two |
| Engine construction, warmup or inference raises | Fixed `det_side_benchmark:execution` without exception/content text; exit two |
| Invalid CLI arguments | Fixed `det_side_benchmark:type`; zero benchmark calls; exit two |
| Result schema/count/formula/gate/privacy is forged | Fixed `det_side_benchmark:result`; no production decision |
| Every frozen L1 gate passes | `status=passed`, `selected=det_max_side_1600`, exit zero |
| Any valid L1 gate fails | `status=gate_failed`, `selected=none`, exit one |
| Confirmation already opened | Preserve the first result; do not rerun or rewrite fixtures/gates |

#### 5. Good / Base / Bad Cases

- Good: verify all six hashes, alternate identical bytes across L0/L1, discard
  transient text and publish only aggregate recall/latency.
- Base: L1 improves recall but crosses one frozen latency bound; retain
  `selected=none` and close this treatment.
- Bad: try larger sides after failure, lower a threshold, print OCR text, read a
  real image, or alter direct wait/semantic behavior in the same confirmation.

#### 6. Tests Required

- `tests/test_ocr_local_det_side_benchmark.py` pins deterministic disjoint fixture
  hashes, exact 36-call alternation, detector-only config difference, scoring,
  every frozen gate, strict result validation, fixed CLI errors, aggregate privacy,
  forbidden imports/actions and hash-drift-before-engine construction.
- Local OCR, angle benchmark, preprocessing, bridge OCR, configuration and admin
  regressions remain green; compile and `git diff --check` are required before
  the implementation commit.
- Run the installed-engine command exactly once after that commit:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_det_side_benchmark
~~~

#### 7. Wrong vs Correct

Wrong:

~~~python
os.environ["OCR_LOCAL_DET_MAX_SIDE"] = "1600"
result = run_benchmark_until_passed()
~~~

Correct:

~~~python
result = run_benchmark()  # once, from committed source
selected = result["selected"]
# Only a passing result authorizes the separate private config rollout.
~~~

### Scenario: One-shot local OCR two-tile recovery confirmation

#### 1. Scope / Trigger

- Trigger: testing whether two overlapping crops can recover the remaining
  local no-text tail after the deployed 1024 detector and 1200 ms direct wait
  have already been frozen.
- This is an invented-only offline confirmation. It must not import or mutate
  runtime, scheduler, provider, media fetch, prompt, context, participation,
  generation, outbound, persistence or production configuration.

#### 2. Signatures

~~~python
SCHEMA = "ocr-local-two-tile-confirmation-v1"
ARMS = ("full_frame", "two_tiles")

def fixture_definitions() -> tuple[TileFixture, ...]: ...
def render_fixtures() -> dict[str, bytes]: ...
def tile_boxes(width: int, height: int) -> tuple[tuple[int, int, int, int], ...]: ...
def render_two_tiles(content: bytes) -> tuple[bytes, bytes]: ...
def fixed_schedule() -> tuple[ScheduledStrategy, ...]: ...
def control_config() -> LocalOCRConfig: ...
def treatment_config() -> LocalOCRConfig: ...
def run_benchmark(
    engine_factory: EngineFactory | None = None,
    *,
    clock: Clock = time.monotonic,
    tile_renderer: TileRenderer = render_two_tiles,
) -> dict[str, Any]: ...
def validate_result(value: object) -> dict[str, Any]: ...
def main(argv: list[str] | None = None) -> int: ...
~~~

#### 3. Contracts

- Verify all six deterministic invented source PNG hashes before constructing
  either engine. Each fixture has exactly four scored markers distributed across
  the two non-overlap regions; source bytes, tile bytes, OCR text and markers are
  transient and absent from output and repr.
- T0 performs one full-frame call. T1 splits along the long axis with one eighth
  overlap on each side of the midpoint, renders tile zero then tile one as PNG,
  and includes decode, crop and encoding in the measured strategy latency.
- Both engines receive equal `LocalOCRConfig(det_max_side=1024,
  use_angle_cls=True, min_confidence=0.50, max_lines=64,
  max_result_chars=800)`. Three repeats over F0...F5 alternate strategy order,
  yielding exactly 36 strategies and 54 measured engine calls.
- Any failed tile invalidates the complete T1 strategy and contributes zero
  marker hits. Successful tile text is combined transiently; repeated overlap
  markers count once.
- T1 selection requires both warmups, 18 valid treatment strategies, token
  recall at least 0.95, full recall at least 0.833333, no F0 regression,
  improvement on at least three F1...F5 families, full-recall gain at least
  0.25, median/P90/max at most 800/1100/<1200 ms and median overhead at most
  650 ms.
- The installed-engine command runs exactly once from committed implementation
  source. A pass selects only `two_tile_shadow`; it never authorizes direct
  rollout. A valid false gate selects `none` and closes this branch without
  tuning or rerunning.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Pillow/font unavailable | Fixed `two_tile_benchmark:font`; exit two |
| Fixture hash drift | Fixed `two_tile_benchmark:fixture`; zero engine construction; exit two |
| Invalid image, split geometry, renderer exception/shape or tile over 4 MiB | Fixed `two_tile_benchmark:tile`; no private detail; exit two |
| Engine construction, invalid warmup result or inference exception/type failure | Fixed `two_tile_benchmark:execution`; exit two |
| Invalid CLI arguments | Fixed `two_tile_benchmark:type`; zero benchmark calls; exit two |
| Forged schema, count/formula/gate/internal consistency or private field | Fixed `two_tile_benchmark:result`; no selection |
| Every frozen gate passes | `status=passed`, `selected=two_tile_shadow`; exit zero |
| Any valid gate fails | `status=gate_failed`, `selected=none`; exit one |
| Confirmation already opened | Preserve the first result; never rerun or rewrite source/gates |

#### 5. Good / Base / Bad Cases

- Good: both tiles are bounded, execute in fixed order, jointly recover markers
  from both non-overlap regions and remain inside every latency gate.
- Base: treatment improves recall but crosses one latency or reliability gate;
  retain `selected=none` and close the branch.
- Bad: score the surviving tile after its peer fails, omit tile-render time,
  retry until pass, inspect real images, or feed the result into runtime routing.

#### 6. Tests Required

- `tests/test_ocr_local_two_tile_benchmark.py` pins hashes, cross-region marker
  placement, exact geometry/overlap, equal configs, alternating strategy order,
  tile-zero/tile-one order, 18/36/54 counts, union/deduplication, included render
  latency, every gate, strict result validation, fixed CLI exits, privacy,
  forbidden imports, hash drift before engine construction and fixed malformed
  tile/engine failures.
- Compile the module and run local OCR, detector-side, angle, preprocessing,
  vision, media-fetch, config, admin and bridge OCR adjacency before the
  implementation commit. Run the installed-engine command only after that
  commit and exactly once.

#### 7. Wrong vs Correct

Wrong:

~~~python
for attempt in range(3):
    result = run_benchmark()
    if result["passed"]:
        enable_two_tiles_in_runtime()
~~~

Correct:

~~~python
result = run_benchmark()  # one execution from committed source
if result["selected"] == "two_tile_shadow":
    plan_a_separate_default_off_shadow()
~~~

### Scenario: Local OCR empty-stage attribution Shadow

#### 1. Scope / Trigger

- Trigger: attributing existing local `no_text` results after the detector-side
  and two-tile branches have closed without changing production OCR behavior.
- The only variable is default-off observation around the installed RapidOCR
  score-filter boundary. It performs no second inference, network/provider call,
  prompt/context mutation, participation/generation action or send.

#### 2. Signatures

~~~python
@dataclass(frozen=True)
class LocalOCRConfig:
    empty_stage_shadow_enabled: bool = False

@dataclass(frozen=True)
class LocalOCRResult:
    empty_stage: str = "not_applicable"
    diagnostic_available: bool = False

class OCRLocalEmptyShadowObserver:
    def observe(result: LocalOCRResult, *, route: object) -> OCRLocalEmptyShadowEvent | None: ...

def evaluate_file(path: object) -> dict[str, Any]: ...
~~~

The environment key is
`OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false`. Effective active state also
requires `OCR_LOCAL_ENABLED=true`.

#### 3. Contracts

- `local_ocr.py` alone attaches the optional vendor wrapper under the existing
  engine lock. The wrapper calls the original bound filter exactly once with the
  original arguments and returns its value unchanged.
- Per-call counters reset before inference under the same lock. Only bounded
  collection lengths and finite numeric scores are counted; text and coordinates
  are never inspected, retained or emitted.
- Empty results map to exactly one of `detector_empty`, `recognizer_empty`,
  `below_confidence`, `sanitizer_empty`, or `diagnostic_unavailable`.
  Non-empty/error/unavailable results retain backward-compatible defaults and
  emit no Phase-24 event.
- Missing, incompatible, invalid or throwing diagnostics fail open as
  `diagnostic_unavailable`; they never turn a successful or empty OCR result
  into an error.
- The observer flag is excluded from `LocalOCRConfig.cache_identity()` because
  it cannot change accepted text. Restart rebuilds the process-local engine and
  is the attachment/rollback boundary.
- The read-only gate consumes sanitized JSONL only and requires 30 background
  samples, seven days, at least 0.99 diagnostic availability, one actionable
  stage at least 0.70, Wilson lower bound at least 0.50, and zero invalid/error
  evidence. A pass selects only a matching invented offline experiment.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Flag false | Engine boundary is untouched; no Phase-24 event |
| Boundary missing/incompatible/throws during attachment | Exact OCR call continues; fixed `diagnostic_unavailable` |
| Diagnostic payload is malformed/non-finite/oversized | Exact filter return and OCR result survive; fixed unavailable attribution |
| Empty after no filter call | `detector_empty` |
| Filter sees no scored candidates | `recognizer_empty` |
| Candidates exist but none meet unchanged threshold | `below_confidence` |
| Filtered lines exist but sanitizer accepts none | `sanitizer_empty` |
| Observer/stat/metric fails | Reply/OCR path continues unchanged |
| Gate is immature, mixed or invalid | `selected=none`; no runtime change |

#### 5. Tests Required

- Local owner tests cover default-off identity, exact once-through filter return,
  every fixed stage, hostile/incompatible diagnostics, concurrent per-call state
  isolation and unchanged success/empty/error contracts.
- Runtime/stats/metrics/admin tests prove configured versus active state,
  empty-only emission, fixed allowlists, hostile-value normalization, content/
  identifier absence and observer fail-open behavior.
- Gate tests cover strict schemas, route separation, sample/span/availability/
  dominance/Wilson boundaries, fixed CLI exits, safe snapshot reads and
  path/timestamp/content privacy.

### Scenario: Progressive local OCR fast signal with semantic continuation

#### 1. Scope / Trigger

- Trigger: changing local visible-text extraction, direct image prompt timing,
  semantic continuation admission, startup prewarm, or local OCR dependency/config.
- Why: cloud semantic recognition exceeds the direct prompt budget, while an
  unbounded local engine or a non-atomic continuation cap can overload CPU or let
  concurrent bursts exceed their configured pending bound.

#### 2. Signatures

```python
@dataclass(frozen=True)
class LocalOCRConfig:
    det_max_side: int
    use_angle_cls: bool
    min_confidence: float
    max_lines: int
    max_result_chars: int

class RapidOCRLocalEngine:
    def warmup(self) -> LocalOCRResult: ...
    def recognize(self, content: bytes) -> LocalOCRResult: ...
    def safe_status(self) -> dict[str, object]: ...

class OCRScheduler:
    async def run_local(route, enqueued_at, operation) -> OCRStageResult: ...

def recognize_direct_media_progressive(...) -> dict[str, Any]: ...
def reserve_ocr_semantic_continuation() -> dict[str, bool] | None: ...
def schedule_direct_semantic_context_update(..., reservation: object = None) -> None: ...
```

Environment keys are `OCR_LOCAL_ENABLED`, `OCR_LOCAL_PREWARM`,
`OCR_LOCAL_MAX_CONCURRENT_TASKS`, `OCR_LOCAL_MAX_IMAGES_DIRECT`,
`OCR_LOCAL_DET_MAX_SIDE`, `OCR_LOCAL_USE_ANGLE_CLS`,
`OCR_LOCAL_MIN_CONFIDENCE`, `OCR_LOCAL_MAX_LINES`,
`OCR_LOCAL_MAX_RESULT_CHARS`, `OCR_MAX_PENDING_SEMANTIC_TASKS`, and
`OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED` (default `false`).

#### 3. Contracts

- Local OCR receives only a successful bounded `PreparedImage`; it never downloads,
  persists, logs, or sends bytes and never resolves media references.
- One lazy engine and one synchronous lock own third-party state. The tested
  RapidOCR 1.2.3 constructor must set `det_model_path=None`,
  `det_limit_type="max"`, the bounded long side, and the fixed classifier flag.
  Arbitrary environment mappings must never be forwarded to the dependency.
- Startup prewarm runs in a worker thread and fails open. Missing dependency, init,
  inference, shape, confidence, empty, and stale-admission failures map to fixed
  errors without exception/content text.
- Only the first ordered direct image enters local OCR. A usable local result may
  enter the unchanged direct wait; empty/error/unavailable preserves the ordinary
  no-image-context fallback.
- Local success never suppresses or duplicates semantic recognition. The configured
  semantic path runs exactly once or joins the existing content single-flight; a
  later successful result may replace local-only recent context but never changes
  an already-sent reply.
- When `ocr_direct_semantic_overlap_active()` is true, each local-eligible
  prepared image creates its exact semantic task before the local await. The task
  is transferred unchanged to the aggregate continuation. Disabled mode retains
  the prior local-then-semantic order.
- Until ownership transfers, the direct progressive owner must cancel and await
  every started semantic task on cancellation/error and close any unstarted
  semantic coroutine. Orphan tasks and inflight entries are forbidden.
- Semantic continuation capacity is reserved synchronously before the first local
  await. The reservation is released when no continuation exists or the result task
  finishes, or transferred atomically to the registered context-update worker.
  Counting only later-registered workers is forbidden because concurrent local work
  could all pass the cap.
- Capacity exhaustion uses the existing Phase-3 direct semantic path instead of
  dropping a provider call. `OCR_LOCAL_ENABLED=false` restores Phase-3 behavior.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Dependency missing | Fixed `dependency_unavailable`; semantic path remains available |
| Engine construction fails | Fixed `engine_init_error`; startup and direct route continue |
| Inference raises | Fixed `inference_error`; no exception text or bytes leave owner |
| Result shape/confidence is malformed | Fixed `invalid_result`; no partial unsafe text |
| No accepted lines | Fixed `no_text`/empty result; direct fallback preserved |
| Local admission is stale | Fixed `stale_context_queue`; semantic path remains once |
| Overlap disabled | Local completes before semantic task creation |
| Overlap enabled, local blocked | Semantic task starts while local remains pending |
| Direct operation cancelled during local | Started semantic tasks are cancelled/awaited; no inflight leak |
| Semantic capacity is full | `capacity_fallback`; use Phase-3 direct semantic path |
| Two direct tasks race while limit is one | Exactly one reservation; second cannot enter progressive local path |
| Same content overlaps fallback and continuation | Content single-flight may choose either owner; provider dispatch remains once |
| Invalid/non-finite local env value | Clamp to documented default/hard bound before startup |

#### 5. Good / Base / Bad Cases

- Good: prewarmed local text returns inside 1200 ms while the same semantic
  provider task is already running and later updates context.
- Good: a capacity fallback becomes content single-flight owner and the earlier
  continuation joins it without duplicate provider traffic.
- Base: dependency is absent; service starts and Phase-3 semantic behavior remains.
- Bad: initialize one RapidOCR engine per image or allow concurrent calls into one
  engine without its lock.
- Bad: treat local text as permission to skip semantic dispatch in this phase.
- Bad: check `len(registered_workers)` before local awaits without reserving a slot.

#### 6. Tests Required

- `tests/test_local_ocr_module.py` covers config clamps, exact constructor, lazy/
  idempotent prewarm, fixed failures, result bounds, repr privacy, engine locking,
  and an installed-engine invented-image probe.
- `tests/test_ocr_scheduler_module.py` covers independent local admission.
- `tests/test_bridge_ocr.py` covers prompt inclusion, semantic-unavailable behavior,
  empty fallback, exactly-once semantic continuation/context update, first-image
  policy, disabled/enabled overlap ordering, cancellation cleanup, invalid env
  values, capacity reservation races, and content single-flight.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py`, and
  `tests/test_admin_routes.py` inject private sentinels and assert only fixed
  aggregate local/continuation state survives.

#### 7. Wrong vs Correct

Wrong:

```python
if len(_ocr_semantic_tasks) < limit:
    local = await run_local(prepared)
    semantic = asyncio.create_task(run_semantic(prepared))
```

Correct:

```python
reservation = reserve_ocr_semantic_continuation()
if reservation is None:
    return await phase3_direct_semantic_path(refs)
semantic = (
    asyncio.create_task(run_semantic(prepared))
    if overlap_enabled
    else None
)
try:
    local = await run_local(prepared)
except BaseException:
    cancel_and_await(semantic)
    raise
semantic = semantic or asyncio.create_task(run_semantic(prepared))
transfer_or_release(reservation, semantic)
```

### Scenario: Progressive background local OCR context update

#### 1. Scope / Trigger

- Trigger: enabling local visible-text extraction for non-direct/context images
  before the unchanged semantic image result completes.
- Why: background semantic recognition often takes several seconds, but an
  unbounded local branch could starve direct OCR, duplicate provider calls, append
  two OCR blocks, or write stale context.

#### 2. Signatures

```python
@dataclass(frozen=True)
class OCRSchedulerConfig:
    local_limit: int = 1
    background_local_limit: int = 1

async def recognize_background_first_media_progressive(
    ref: MediaRef,
    provider: VisionProvider,
    *,
    scheduled_at: float | None,
    result_observer: Any = None,
) -> MediaRecognition: ...

async def recognize_media_for_event(
    event: dict[str, Any],
    *,
    route: str,
    include_failures: bool = True,
    scheduled_at: float | None = None,
    local_context_observer: Any = None,
) -> dict[str, Any]: ...
```

Environment keys are `OCR_LOCAL_CONTEXT_ENABLED` (default `false`) and
`OCR_LOCAL_MAX_CONTEXT_TASKS` (default `1`, bounded `1..4`).
`ocr_local_context_active()` is the sole effective-state owner and requires
local OCR, the Phase-9 flag, context inclusion, and the context route together.

#### 3. Contracts

- The feature reuses `OCR_CONTEXT_GROUP_IDS`; it creates no new group
  authorization and is inactive unless the ordinary context route is active.
- Only the first ordered background image enters local OCR, and only when the
  runtime supplies a callable early-context consumer. All images retain their
  existing semantic recognition behavior; direct/library calls with no consumer
  do not spend local CPU.
- The first semantic task is created before awaiting local OCR and is awaited
  exactly once. Local empty/error/stale/callback failure never cancels or retries
  semantic recognition.
- Background local work acquires both the background-only local semaphore and the
  existing total local semaphore. Direct local work never acquires the background
  semaphore.
- The local callback checks the existing context result TTL before mutation.
  Final semantic mutation retains the same TTL gate.
- Local and semantic enrichment are each rebuilt from immutable
  `text_without_ocr`; they never append to each other. Exact-equal enrichment
  returns false before mutation or persistence.
- Empty/error semantic completion preserves an earlier local context signal.
- The new stat `ocr_local_context_update` permits only fixed update state,
  semantic-scheduled boolean, content-free result-size bucket, result age, and
  duration. Text, IDs, references, hashes, provider identity, and exceptions are
  forbidden.
- `OCR_LOCAL_CONTEXT_ENABLED=false` restores the Phase-8 background path.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Feature disabled or prerequisite inactive | Zero background local calls; unchanged semantic-only path |
| First local result usable/current | Early base-derived context update |
| Local empty/error | No early mutation; semantic completes once |
| Local callback throws | Fixed error aggregate; semantic completes once |
| Local/background admission stale | No local inference/update; semantic path remains bounded |
| Context result TTL expired | Fixed `stale`; no local or final context mutation |
| Multiple images | One local call, one semantic result per image |
| Semantic succeeds after local | Replace local-only context from base text |
| Semantic empty/errors | Preserve existing local-only context |
| Final enrichment equals current text | No second mutation or persistence write |
| Observer/metrics throws | Production/background worker remains fail-open |

#### 5. Good / Base / Bad Cases

- Good: local text updates recent context in under a second, semantic description
  replaces it later, and the message contains one image-context block.
- Good: a two-image event runs one local call and two unchanged semantic calls.
- Base: the flag is false and the old semantic-only worker is byte/behavior
  equivalent.
- Bad: launch a second fetch/preprocess/provider call solely for local OCR.
- Bad: concatenate the semantic block onto text that already contains the local
  block.
- Bad: let background local tasks bypass a dedicated cap or broaden the context
  group allowlist.

#### 6. Tests Required

- `tests/test_ocr_scheduler_module.py` proves the background local cap and total
  local cap compose without consuming all direct capacity.
- `tests/test_bridge_ocr.py` proves disabled equivalence, early-before-semantic
  update, first-image-only behavior, exactly-once provider calls, local
  empty/error/callback fail-open, stale drop, final replacement, and exact
  deduplication.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py`, and
  `tests/test_admin_routes.py` prove fixed aggregates and content/identifier
  exclusion.
- A controlled invented no-OneBot smoke proves update ordering, final replacement,
  zero send, and zero persistence.

#### 7. Wrong vs Correct

Wrong:

```python
local = await fetch_prepare_and_ocr(ref)
semantic = await fetch_prepare_and_recognize(ref)
item["text"] += format(local) + format(semantic)
```

Correct:

```python
prepared = await fetch_and_prepare_once(ref)
semantic_task = asyncio.create_task(recognize_semantic_once(prepared))
local = await run_bounded_background_local(prepared)
replace_from_base(local)
semantic = await semantic_task
replace_from_base(semantic)
```

### Scenario: No-effect semantic dispatch avoidance policy Shadow

#### 1. Scope / Trigger

- Trigger: changing the local-text sufficiency policy, request cue classification,
  post-semantic comparison, Shadow rollout, or any proposal to suppress semantic OCR.
- Why: Phase 4 improves direct text latency but still pays semantic latency/failure
  on every uncached image; startup readiness and synthetic success are not evidence
  that semantic understanding is safely redundant for real visual/mixed requests.

#### 2. Signatures

```python
@dataclass(frozen=True, slots=True)
class OCRSemanticSkipShadowConfig:
    enabled: bool
    min_chars: int
    min_lines: int
    min_confidence: float
    similarity_threshold: float

class OCRSemanticSkipShadowObserver:
    def candidate(...) -> OCRSemanticSkipCandidate | None: ...
    def complete(candidate, ...) -> OCRSemanticSkipObservation | None: ...
    def summary() -> dict[str, object]: ...

def complete_direct_semantic_context(
    results_task, *, shadow_candidate: object = None, ...
) -> None: ...
```

Environment keys are `OCR_SEMANTIC_SKIP_SHADOW_ENABLED`,
`OCR_SEMANTIC_SKIP_SHADOW_MIN_CHARS`,
`OCR_SEMANTIC_SKIP_SHADOW_MIN_LINES`,
`OCR_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE`, and
`OCR_SEMANTIC_SKIP_SHADOW_SIMILARITY`.

#### 3. Contracts

- The Shadow is default-off and has no return path into provider admission, prompt,
  context, generation, participation, outbound send, cache, or task scheduling.
- It consumes the exact Phase-4 transient request/local signal and the unchanged
  later semantic result. Runtime must still dispatch semantic recognition exactly
  once or join the existing content single-flight for every candidate.
- Eligibility is conservative: direct, one image, local inclusion, usable local
  text, bounded minimum chars/lines/confidence, explicit text/transcription cue, and
  no visual/person/scene/object/color/location/meme-analysis cue. Visual cues win.
- Rejected candidates retain no local text. Eligible candidates retain normalized
  local text only in a frozen repr-hidden process-local object until comparison.
- Completion emits only `exact|high|low|semantic_empty|semantic_error|not_eligible`,
  fixed semantic status, description-present boolean, and bounded latency. Text is
  normalized and capped to 1200 comparison characters before the standard-library
  matcher. Exact scores, cues, texts, and per-event records are forbidden.
- Observer/classifier/comparison/admin/metric exceptions are fail-open and cannot
  affect the existing semantic/context/reply path.
- Readiness, synthetic success, zero errors, or zero observations never authorizes
  actual suppression. A later phase requires the research gate and a separate flag/
  rollback that changes only dispatch.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Shadow disabled | No candidate/aggregate work; Phase-4 bytes and behavior unchanged |
| Explicit text request, one image, sufficient local signal | Fixed `eligible`; semantic still dispatches once |
| Text and visual cues coexist | `keep_semantic/visual_request` |
| Ambiguous request | `keep_semantic/ambiguous_request` |
| Multiple images | `keep_semantic/multiple_images` |
| Local text empty/short/low-confidence | Fixed local rejection reason |
| Semantic cache supplied direct result | `keep_semantic/semantic_cache`; no savings claim |
| Semantic result agrees | Fixed `exact|high`; no score emitted |
| Semantic result disagrees/empty/errors/cancels | Fixed `low|semantic_empty|semantic_error` |
| Observer raises or receives hostile types | Record bounded error if possible; production continues |
| No live completed observations | Gate remains blocked regardless of readiness |

#### 5. Good / Base / Bad Cases

- Good: an explicit invented transcription request is eligible, returns local text
  inside the direct budget, and still produces one semantic control completion.
- Good: a mixed meme/person/text request is rejected before any savings claim.
- Base: Shadow active with zero image traffic reports zero candidates and no errors.
- Bad: skip semantic merely because RapidOCR returned any non-empty string.
- Bad: classify `看看这个` as text-only or let a text cue override visual analysis.
- Bad: store raw candidates/results for later review or export a similarity score.
- Bad: activate real suppression from startup readiness or synthetic-only evidence.

#### 6. Tests Required

- `tests/test_ocr_dispatch_shadow_module.py` covers config validation, cue precedence,
  eligibility/rejection reasons, repr privacy, fixed comparisons, aggregate schema,
  disabled inertness, and the frozen invented positive/visual/mixed fixture.
- `tests/test_bridge_ocr.py` covers eligible and visual runtime cases, exactly-one
  semantic dispatch, candidate removal before return, completion aggregation,
  observer fail-open, and invalid environment values.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py`, and
  `tests/test_admin_routes.py` inject request/local/semantic/description/hash/endpoint/
  identifier sentinels and assert only fixed aggregate fields survive.
- Controlled smoke must use invented in-memory images and substituted download/
  semantic functions, invoke no OneBot/archive/send, and prove provider count one.

#### 7. Wrong vs Correct

Wrong:

```python
if local_text:
    semantic_task = None
```

Correct:

```python
candidate = shadow.candidate(request_text=request, local_text=local_text, ...)
semantic_task = create_unchanged_semantic_task(prepared)
observation = await compare_after_control(candidate, semantic_task)
# observation is aggregate-only and cannot influence this dispatch.
```


### Scenario: No-effect background semantic redundancy Shadow

#### 1. Scope / Trigger

- Trigger: changing first-background-image local/semantic ordering, background
  redundancy eligibility, its observer/stat/admin/metric surfaces, or proposing
  semantic suppression for context-only image work.
- Why: background traffic can provide live redundancy evidence that the direct
  Shadow lacks, but it has no explicit user request classifier and must never
  contaminate direct evidence or change final context.

#### 2. Signatures

~~~python
def evaluate_background_candidate(
    config: OCRSemanticSkipShadowConfig, *,
    local_text: object,
    local_line_count: object,
    local_confidence: object,
    image_count: object,
    inclusion_source: object,
) -> OCRSemanticSkipCandidate: ...

class OCRSemanticSkipShadowObserver:
    def background_candidate(...) -> OCRSemanticSkipCandidate | None: ...

def ocr_background_semantic_skip_shadow_active() -> bool: ...
def ocr_background_semantic_skip_shadow_summary() -> dict[str, Any]: ...

async def recognize_background_first_media_progressive(
    ref, provider, *, scheduled_at, result_observer=None, image_count: int = 1,
) -> MediaRecognition: ...
~~~

Environment keys are OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED,
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CHARS,
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_LINES,
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE, and
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_SIMILARITY.

#### 3. Contracts

- The feature is default-off and effectively active only when both its own flag
  and the progressive background local-OCR route are active.
- The semantic task is created before awaiting local OCR and remains the sole
  production result. Candidate/completion code cannot suppress, delay, replace,
  duplicate, or reinterpret that task or its exact returned object.
- Background eligibility bypasses direct request-cue classification explicitly.
  It applies the shared local-sufficiency gates with fixed class background:
  exactly one image, no semantic cache shortcut, inclusion source local, at
  least 40 normalized characters, at least two lines, and confidence at least
  0.80.
- Direct and background observers are separate instances. Runtime stats,
  Prometheus families, admin summaries, request-class allowlists, and aggregate
  counters are separate; labels from one surface normalize to unknown on the
  other.
- Candidate and completion failures are fail-open. Cancellation/error still
  follows the original task ownership and cleanup path; no observer exception
  changes the semantic exception or result.
- Actual background semantic suppression remains forbidden until a separate
  phase has at least 100 eligible completions over seven days, Wilson 95% lower
  bound at least 0.95 for exact or high agreement, zero frozen negative
  eligibility, and no provider-count/context/privacy/health regression.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Feature flag off or background local route inactive | No candidate/stat; semantic control unchanged |
| Reference/content semantic cache hit | No background candidate; return cached control |
| One local-only dense multi-line high-confidence image | eligible/background; semantic runs exactly once |
| Multiple images | keep_semantic/multiple_images; every image keeps semantic control |
| Empty, short, single-line, or low-confidence local result | Fixed local rejection; no retained text |
| Direct class appears on background stat, or background class on direct stat | Normalize request class to unknown |
| Semantic result differs, is empty, errors, or is cancelled | Fixed aggregate comparison; original result/error path preserved |
| Observer/admin/metric raises | Bounded error if possible; production result remains unchanged |

#### 5. Good / Base / Bad Cases

- Good: one invented dense screenshot yields one background candidate, one
  semantic completion, and the exact pre-existing semantic result object.
- Good: an invented visual/layout disagreement records low while still keeping
  the semantic result.
- Base: no-text local OCR records local_unusable and one unchanged semantic call.
- Bad: reuse a magic request string such as ocr to trick the direct classifier
  into making a background candidate.
- Bad: share one observer, stat name, request-class allowlist, or aggregate between
  direct and background routes.
- Bad: enable actual skip because the observer is healthy or the invented smoke passes.

#### 6. Tests Required

- tests/test_ocr_dispatch_shadow_module.py must prove background evaluation does
  not call the direct classifier, covers dense/no-text/short/line/confidence/
  multi-image cases, and keeps transient text out of repr.
- tests/test_bridge_ocr.py must prove semantic starts before local, provider count
  remains one per image, the exact semantic object is returned, cache hits create
  no candidate, disagreement/no-text/multi-image controls remain safe, and
  observer failures are fail-open.
- tests/test_runtime_stats_module.py and tests/test_metrics_module.py must prove
  separate names, fixed fields, content redaction, and cross-surface request-class
  normalization.
- tests/test_admin_routes.py must expose independent configured/effective state,
  unchanged-dispatch booleans, thresholds, and fixed aggregates only.
- Controlled smoke uses invented in-memory bytes plus substituted fetch/local/
  semantic functions and asserts zero OneBot, QQ send, archive, and persistence calls.

#### 7. Wrong vs Correct

Wrong:

~~~python
candidate = direct_shadow.candidate(request_text="ocr", local_text=local.text, ...)
if candidate.eligible:
    return local_result
~~~

Correct:

~~~python
semantic_task = asyncio.create_task(run_semantic_control(prepared))
candidate = background_shadow.background_candidate(
    local_text=local.text,
    local_line_count=local.line_count,
    local_confidence=local.mean_confidence,
    image_count=image_count,
    inclusion_source="local",
)
semantic_result = await semantic_task
background_shadow.complete(candidate, semantic_text=semantic_result.text, ...)
return semantic_result
~~~

### Scenario: Paired background OCR confidence-expansion Shadow

#### 1. Scope / Trigger

- Trigger: evaluating a lower local-OCR confidence floor after the frozen
  Phase-13 background Shadow produces insufficient candidates.
- Why: changing the Phase-13 threshold in place would destroy the control and
  mix already-eligible high-confidence evidence with newly admitted medium-
  confidence evidence.

#### 2. Signatures

~~~python
@dataclass(frozen=True, slots=True)
class OCRBackgroundConfidenceShadowConfig:
    enabled: bool = False
    upstream_active: bool = False
    control_ready: bool = False

class OCRBackgroundConfidenceShadowObserver:
    def candidate(...) -> OCRBackgroundConfidenceCandidate | None: ...
    def complete(candidate, ...) -> OCRBackgroundConfidenceObservation | None: ...
    def summary() -> dict[str, Any]: ...

def ocr_background_confidence_shadow_control_ready() -> bool: ...
def ocr_background_confidence_shadow_active() -> bool: ...
def ocr_background_confidence_shadow_summary() -> dict[str, Any]: ...
~~~

The only environment key is OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED=false. C0
is fixed at 40 characters, two lines, confidence 0.80 and similarity 0.80. C1
differs only by confidence 0.60.

#### 3. Contracts

- Effective active state requires the new flag, Phase-9 background local OCR,
  the Phase-13 observer, and exact C0 configuration. Any Phase-13 control drift
  disables Phase 16 before candidate construction.
- One typed owner evaluates C0 and C1 from the exact same transient local signal,
  image count and inclusion source through the existing background policy. It
  records both_keep|treatment_only|both_eligible|control_only; control-only is
  defensive and must remain zero.
- Completion uses the exact same unchanged semantic result and duration. The
  semantic task starts once before local OCR, and its exact result/error ownership,
  Phase-9 local update and later semantic replacement remain production control.
- Treatment-only comparisons are retained separately from aggregate/all-pair
  comparisons so baseline-eligible samples cannot dilute relaxed-only evidence.
- The owner imports no runtime, provider, prompt, group, storage, outbound,
  metrics or logging owner and cannot return a dispatch/context/prompt/send decision.
- Candidate/completion/stat/metric/admin failures are fail-open. Actual semantic
  suppression remains forbidden until the separate 100-success/seven-day/Wilson
  gate passes and a later dispatch-only phase is frozen.
- Runtime stats and metrics expose only fixed stage/pair/reason/bucket/status/
  comparison/description/duration fields. New label names must be added to both
  the runtime-stat enum allowlist and Prometheus low-cardinality label allowlist.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Flag off, upstream inactive or control drift | No Phase-16 candidate/stat; semantic control unchanged |
| Confidence below 0.60 | both_keep/local_low_confidence |
| Confidence 0.60 through below 0.80 with other gates passing | treatment_only; one semantic completion |
| Confidence at least 0.80 with other gates passing | both_eligible |
| Empty, short, single-line, cached or multi-image | both_keep with the shared fixed reason |
| Semantic exact/high/low/empty/error/cancelled | Fixed comparison/status; original result/error path preserved |
| Candidate or completion owner raises | Bounded aggregate error; provider/result/context unchanged |
| Unapproved stat/metric enum or label name | Enum becomes unknown; content label is dropped |

#### 5. Good / Base / Bad Cases

- Good: a medium-confidence dense screenshot is treatment-only, records exact
  after one semantic call, and still returns the semantic object.
- Good: a treatment-only disagreement records low and blocks the later Wilson gate.
- Base: a high-confidence sample is both-eligible and cannot count as treatment-only.
- Bad: mutate OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE from 0.80 to
  0.60 instead of preserving a paired control.
- Bad: combine Phase-13 and Phase-16 counters, infer relaxed agreement by
  subtracting unpaired totals, or omit the treatment-only comparison aggregate.
- Bad: skip semantic, merge local context differently, or enable production from
  initial zero/healthy counters.

#### 6. Tests Required

- tests/test_ocr_background_confidence_shadow.py must pin the sole confidence
  difference, exact boundaries, all eligibility pairs, negative reasons,
  treatment-only comparison attribution, repr privacy and observer error bounds.
- tests/test_bridge_ocr.py must prove semantic starts before local and runs once,
  local-then-semantic context remains unchanged, control drift disables treatment,
  exact semantic output survives and observer failures fail open.
- tests/test_runtime_stats_module.py, tests/test_metrics_module.py and
  tests/test_admin_routes.py must pin independent allowlists/families, hostile
  enum normalization, paired labels, configured/active/control-ready state,
  fixed thresholds and absence of injected content/identifiers.
- Controlled smoke must use invented local/semantic values and forbid OneBot, QQ
  send, archive and persistence. Focused/adjacent/full regression, compile,
  restart/health and rollback checks remain required.

#### 7. Wrong vs Correct

Wrong:

~~~python
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE = 0.60
if relaxed_candidate.eligible:
    return local_result
~~~

Correct:

~~~python
semantic_task = asyncio.create_task(run_unchanged_semantic(prepared))
paired = confidence_shadow.candidate(
    local_text=local.text,
    local_line_count=local.line_count,
    local_confidence=local.mean_confidence,
    image_count=image_count,
    inclusion_source="local",
)
semantic_result = await semantic_task
confidence_shadow.complete(paired, semantic_text=semantic_result.text, ...)
return semantic_result
~~~

### Scenario: Cross-restart background confidence live-gate auditability

#### 1. Scope / Trigger

- Trigger: evaluating the Phase-16 100-success/seven-day/Wilson gate after one
  or more service restarts.
- Why: the admin aggregate is process-local, and candidate-owner failures were not
  previously durable, so manual snapshots could not prove the frozen error and
  pairing conditions across the evidence span.

#### 2. Signatures

~~~python
class OCRBackgroundConfidenceShadowAggregate:
    def error_count() -> int: ...

class OCRBackgroundConfidenceShadowObserver:
    def error_count() -> int: ...

ocr_background_confidence_gate.wilson_lower_bound(
    successes: int,
    total: int,
) -> float
ocr_background_confidence_gate.evaluate_lines(lines: object) -> dict[str, Any]
ocr_background_confidence_gate.evaluate_file(path: object) -> dict[str, Any]
ocr_background_confidence_gate.validate_result(value: object) -> dict[str, Any]
ocr_background_confidence_gate.main(argv: list[str] | None = None) -> int
~~~

The CLI accepts exactly one sanitized runtime-stat JSONL path. It exits zero only
when every frozen Phase-16 gate passes, one for valid insufficient/failed evidence,
and two for a fixed content-free input/evaluation error.

#### 3. Contracts

- Phase-16 owner failures emit one fixed `status=error` record with
  `error_stage=candidate_owner|completion_owner`. They keep the existing stat
  name and fixed unknown/candidate buckets but use a separate Prometheus error
  family. Error records never count as semantic completions.
- The evaluator reads only `bridge_start` boundaries and
  `ocr_background_confidence_shadow` records from the existing sanitized JSONL.
  It streams a regular single-link snapshot and performs no write, network,
  provider, OCR, OneBot/QQ, archive, environment or runtime import/action.
- A treatment-only semantic success is exactly a completed treatment-only record
  with semantic status `ok`. Exact/high are Wilson successes; low remains in the
  denominator. The two-sided 95 percent Wilson z value is
  `1.959963984540054`.
- The pass gate is conjunctive: at least 100 semantic successes, elapsed span at
  least 604800 seconds, Wilson lower bound at least 0.95, zero control-only
  candidates, zero owner errors/malformed evidence, and anonymous candidate/
  completion balance across every process boundary and evaluator end.
- Exact timestamps are parsed transiently and discarded. Output exposes elapsed
  seconds/days only. It never exposes input path, timestamp, event, content, IDs,
  hashes, provider/model/endpoint/credential identity or exception text.
- A pass is evidence only and cannot return or mutate provider admission, context,
  prompt, participation, language or send behavior.

#### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| 100/100 exact/high over at least seven days, no safety failure | Wilson lower bound about 0.963; gate may pass |
| 99/100 exact/high | Wilson lower bound about 0.9455; agreement gate false |
| Fewer than 100 successes or span below 604800 seconds | Valid `insufficient_evidence` |
| Control-only, owner error, malformed line/target or pairing loss | Fixed failed/invalid evidence; no dispatch authorization |
| Candidate remains pending at `bridge_start` or evaluator end | Anonymous pairing gate false |
| Completion/error arrives without a pending candidate | Anonymous pairing gate false |
| Unrelated runtime stat contains private values | Ignore the record; never reproduce a value |
| Input is missing, symlinked, multi-linked, non-regular, oversized, partial or unreadable | Fixed `gate_error:*`; no path/exception echo |
| Candidate/completion owner raises | Fixed durable error where the stat writer remains available; semantic control unchanged |
| Stat writer itself fails | Main path stays fail-open; missing pair/error evidence keeps the later gate false |

#### 5. Good / Base / Bad Cases

- Good: scan an append-only sanitized JSONL after quiescence and retain a complete
  aggregate insufficient result with zero timestamps and zero private content.
- Good: a candidate-owner exception produces one fixed error counter while the
  unchanged semantic task still completes and returns its exact result.
- Base: zero Phase-16 traffic yields valid insufficient evidence, not a tool error.
- Bad: sum process-local admin snapshots, ignore restarts/pending work, treat error
  metrics as completions, print the log path/timestamps, or lower the gate because
  traffic is sparse.

#### 6. Tests Required

- `tests/test_ocr_background_confidence_gate.py` pins the formula and all sample,
  span, agreement, error, control-only, restart/pairing, hostile-record, file-
  safety, CLI/privacy and forbidden-import boundaries.
- `tests/test_ocr_background_confidence_shadow.py` pins the content-free error
  count accessor.
- `tests/test_bridge_ocr.py` proves candidate/completion owner errors produce one
  fixed stat while semantic call/result/context behavior remains unchanged.
- `tests/test_runtime_stats_module.py` and `tests/test_metrics_module.py` prove
  `error_stage` allowlisting, hostile fallback, separate error metrics and zero
  error-to-completion contamination.
- Run the committed evaluator once on the live JSONL and retain the aggregate
  result plus service health; do not count invented test/smoke records.

#### 7. Wrong vs Correct

Wrong:

~~~python
ready = admin_summary["treatment_only_comparisons"]["exact"] >= 100
~~~

Correct:

~~~python
result = ocr_background_confidence_gate.evaluate_file(runtime_stats_path)
ready = result["passed"]
# ready is evidence for a separately frozen phase, never a runtime dispatch value.
~~~

## Scenario: Direct visual semantic grace cross-restart gate

### 1. Scope / Trigger

- Trigger: deciding whether explicit direct visual questions should wait a bounded
  extra interval for the already-running semantic continuation after the current
  local/cache fast path.
- Why: current local OCR can answer visible-text questions but not scene/person/
  object questions, while a visible wait change needs real direct evidence rather
  than route-level provider latency alone.

### 2. Signatures

~~~python
runtime_stat_snapshot.iter_snapshot_lines(path: object) -> Iterator[bytes]

ocr_direct_visual_grace_gate.wilson_lower_bound(
    successes: int,
    total: int,
) -> float
ocr_direct_visual_grace_gate.evaluate_lines(lines: object) -> dict[str, Any]
ocr_direct_visual_grace_gate.evaluate_file(path: object) -> dict[str, Any]
ocr_direct_visual_grace_gate.validate_result(value: object) -> dict[str, Any]
ocr_direct_visual_grace_gate.main(argv: list[str] | None = None) -> int

ocr_direct_ambiguous_grace_gate.evaluate_lines(lines: object) -> dict[str, Any]
ocr_direct_ambiguous_grace_gate.evaluate_file(path: object) -> dict[str, Any]
ocr_direct_ambiguous_grace_gate.validate_result(value: object) -> dict[str, Any]
ocr_direct_ambiguous_grace_gate.main(argv: list[str] | None = None) -> int
~~~

The CLI accepts exactly one sanitized runtime-stat JSONL path. Exit zero means
every frozen Phase-18 gate passes, one means valid insufficient/failed evidence,
and two means a fixed content-free input/evaluation error.

### 3. Contracts

- C0 remains the current 1200 ms direct fast-path wait. C1 is projection only:
  one additional fixed 6000 ms grace after the fast path transfers the same
  semantic task to the continuation worker.
- Eligible completed records are exactly `request_class=visual`,
  `decision=keep_semantic`, and reason
  `visual_request|not_local|local_unusable|local_too_short|local_low_confidence`.
  Semantic-cache, multiple-image, text, ambiguous and background records are
  controls and never enter treatment outcomes.
- Capture success is semantic status `ok` with continuation duration at most
  6000 ms. Projected wait is `min(duration_ms, 6000)`.
- The conjunctive gate requires at least 30 eligible completions over 604800
  seconds, raw capture at least 0.80, Wilson 95 percent lower bound at least 0.65,
  semantic success at least 0.95, projected wait median at most 5000 ms, zero
  target/error evidence failure and exact anonymous candidate/completion balance.
- `runtime_stat_snapshot` is the sole file-safety owner for Phase-17 and
  Phase-18 gates. Evaluators translate its fixed reason into their existing
  `gate_error:*` contract.
- A pass is evidence only. No evaluator may return a runtime wait, prompt, provider,
  context or send decision.
- Phase-21 changes only evaluator eligibility. Its treatment is exactly
  `request_class=ambiguous`, `decision=keep_semantic`, and reason
  `ambiguous_request|not_local|local_unusable|local_too_short|local_low_confidence`.
  It uses the same six-second/sample/span/capture/Wilson/reliability/median gates,
  reports the Phase-18 visual population separately, and authorizes from the
  ambiguous population only.
- The Phase-18 accumulator accepts an optional exact callable eligibility
  predicate for Phase-21 reuse. Default construction must retain the original
  visual predicate and canonical result bytes; non-callable overrides fail before
  any input is consumed.

### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| 27/30 captures, all semantic-success, seven-day span and median 4000 ms | Gate may pass |
| 24/30 captures | Raw rate reaches 0.80 but Wilson gate remains false |
| Completion duration exactly 6000 ms | Capture success and projected wait 6000 ms |
| Completion duration 6001 ms | Projected timeout and capped wait 6000 ms |
| Semantic success below 0.95 or median above 5000 ms | Valid failed gate after sample/span maturity |
| Text/ambiguous/background/cache/multiple-image completion | Excluded control; zero eligible increment |
| Pending candidate at restart/end or completion without candidate | Pairing gate false |
| Shadow error or malformed target/JSONL | Failed/invalid evidence |
| Missing, linked, non-regular, oversized, partial or unreadable input | Fixed `gate_error:*`; no path echo |
| Zero direct Shadow records | Valid `insufficient_evidence` |
| 30 passing visual records but fewer than 30 ambiguous records | Phase-21 treatment remains `insufficient_evidence` |
| Ambiguous semantic-cache or multiple-image completion | Excluded from Phase-21 treatment |

### 5. Good / Base / Bad Cases

- Good: evaluate real content-safe direct Shadow records across restarts and keep
  the initial zero-sample result without changing reply timing.
- Base: a visual completion above six seconds contributes a capped projected wait
  and a timeout, while the original continuation/context behavior remains exact.
- Bad: use background provider latency as if it were direct visual evidence,
  include semantic-cache or multi-image controls, synthesize traffic, or make the
  evaluator set `OCR_DIRECT_PROMPT_WAIT_MS`.

### 6. Tests Required

- `tests/test_ocr_direct_visual_grace_gate.py` pins eligibility, exact six-second
  boundary, sample/span/rate/Wilson/reliability/median gates, controls, restarts,
  errors, hostile records, shared file safety, CLI privacy and result validation.
- `tests/test_ocr_direct_ambiguous_grace_gate.py` pins Phase-18 canonical-byte
  compatibility, all fixed ambiguous reasons, visual/treatment separation,
  treatment-only gates, owner/pairing failures, hostile input, CLI privacy and
  one-pass iterable consumption.
- `tests/test_ocr_background_confidence_gate.py` must remain green after the
  shared snapshot refactor, including its exception class, constants and CLI.
- Compile all evaluator modules and run both committed evaluators against the
  live sanitized JSONL; retain complete aggregate pass or insufficient results.
- The evaluator/shared owner import graph must contain no runtime, provider,
  media, prompt, model, network, OneBot, send, archive or persistence owner.

### 7. Wrong vs Correct

Wrong:

~~~python
if route_provider_p50_ms < 6000:
    OCR_DIRECT_PROMPT_WAIT_MS = 7200
~~~

Correct:

~~~python
result = ocr_direct_visual_grace_gate.evaluate_file(runtime_stats_path)
ready_for_separate_experiment = result["passed"]
# Production wait remains unchanged in this phase.
~~~

## Search contract

- Search policy runs before final generation and injects bounded, untrusted
  evidence into a dedicated prompt section.
- `search/policy.py` is the pure typed intent boundary. Non-string turns become
  fixed `clarify/invalid_input`; invalid timezones normalize to the configured
  default; absent, invalid, or imprecise dates remain unresolved. Only an
  injected operational date may resolve today/tomorrow/yesterday or supply the
  year for an explicit month/day.
- Query sanitization removes QQ identifiers, CQ codes, mentions, and unrelated
  context before provider calls. It sanitizes the bounded raw turn before the
  separate 200-character outbound cap so a long private prefix cannot hide a
  later public search signal.
- A retrieval plan contains at most four independently sanitized variants, but
  the plan-level orchestrator dispatches only the variant required by the current
  typed action. One overall deadline and budget bounds provider transport,
  coalesced waits, page verification, and the optional follow-up.
- Canonical `search/planner.py` accepts only a typed `SearchIntent`. Invalid,
  NaN, infinite, negative, and oversized result/candidate/time inputs normalize
  to fixed defaults or documented bounds before entering `RetrievalBudget`.
  Non-search or empty-subject intents produce a valid zero-variant plan.
- A canonical date-less event plan keeps `target_date` and variant dates empty;
  no provider, executor, assessment, or memory path may infer a missing date from
  host-local time later.
- Partial plan success is usable. If every query fails or misses the common
  deadline, return one fixed safe error type; never include a query, URL, plan,
  response body, or raw exception detail.
- Tavily primary runs first. AnySearch assist is conditional on an explicit typed
  evidence gap; SearXNG runs only on an explicit fallback action after external
  routes miss/fail. Partial success remains usable and no route multiplies the
  plan deadline or dispatches merely because another query variant exists.
- An AnySearch account-onboarding/credential response is not evidence. Recognize
  only its fixed multi-label structure when no normal results are present, discard
  every returned value, and map it to `authentication_required`. Never log, retain,
  auto-register, retry with, or expose provider-returned credentials. Retain only
  a process-local boolean circuit state so later anonymous calls fail locally;
  no returned credential or response text becomes circuit state.
- `search/providers/anysearch.py` is the only AnySearch implementation and uses
  canonical `SearchRequest`/`SearchResponse`/`Evidence` contracts. It reads the
  required operator key at call time; an appearing or rotated key bypasses the
  anonymous-only circuit without retaining current or previous values.
- The optional local SearXNG route accepts only literal loopback addresses and is
  deployed separately from bridge startup. Its generated secret/config remain
  gitignored. Health/smoke commands report fixed status/count fields only and do
  not print query text, result URLs, response bodies, or credentials.
- `search/providers/searxng.py` is the only SearXNG implementation and uses
  canonical `SearchRequest`/`SearchResponse`/`Evidence` contracts. Only exact
  `127.0.0.1` and `::1` HTTP(S) endpoints without credentials, endpoint query,
  fragment, whitespace, or control characters are accepted.
- Validation rejects empty or malformed ports, semicolon params in any path
  segment, malformed percent escapes, percent-decoded whitespace/control bytes,
  and endpoints longer than 1200 characters before dispatch. A route rejected
  by canonical validation must not be constructed by the factory and must report
  configured/ready false and contribute zero to provider counts.
- Tavily pins Bearer authentication to its official HTTPS Search REST endpoint,
  reads the key at call time, uses fixed basic depth with automatic parameter
  selection disabled, and requests result-only responses. Missing key,
  authentication, rate-limit, quota,
  transport, JSON, and response-shape failures map to fixed safe error types;
  another provider's usable evidence survives every Tavily failure.
- `search/providers/tavily.py` is the only Tavily implementation and uses
  canonical `SearchRequest`/`SearchResponse`/`Evidence` contracts.
- Local SearXNG inherits a gitignored copy of the host CA bundle through a
  read-only mount and `SSL_CERT_FILE`; never disable certificate verification to
  work around environment-specific trust roots. A live smoke succeeds only with
  valid JSON and at least one result.
- Aggregated evidence from all queries/providers is deterministic, tracking-URL
  deduplicated, ranked for relevance/freshness/authority/independence/completeness,
  domain-diversified, and bounded before it crosses the prompt boundary.
- `search/ranking.py` is the canonical typed ranking boundary. A normal call
  discards provenance, page verification, date-constraint, provider rank/score,
  and original-source flags before scoring. A caller may preserve them only with
  the explicit bridge-owned `trust_bridge_metadata=True` capability after the
  provider boundary has already validated/constructed those records.
- Ranking accepts only typed `Evidence` and `RetrievalPlan`, admits at most 200
  candidates, truncates fields/provenance through the contracts, returns an
  empty tuple for invalid plans/containers or hostile iterables, and never puts
  exception text or evidence content into errors/logs.
- Optional top-page fetching is default-off and returns fixed errors only:
  `disabled`, `invalid_url`, `dns_error`, `unsafe_address`, `timeout`,
  `http_error`, `http_status`, `redirect_limit`, `too_large`,
  `invalid_content_type`, `unsupported_content_encoding`, `invalid_encoding`, `empty_content`, or
  `internal_error`. Every DNS address and redirect hop is checked before a
  connection, and the connection is pinned to a validated address.
- Evidence sufficiency and one targeted follow-up share the original SearchPlan
  deadline. Follow-up is non-recursive; a timeout or failure preserves usable
  first-pass evidence and a fixed assessment state.
- `search/assessment.py` revalidates every typed plan/intent/variant/evidence/
  assessment field at entry. Forged dataclass instances, hostile containers,
  missing attributes, invalid dates, and invalid enum values return a bounded
  fail-closed assessment or no follow-up; they never raise or include content in
  an error.
- Assessment and subject follow-up resolution never fall back to host-local
  calendar semantics. Missing operational dates remain missing; relative
  follow-ups use the configured operational timezone.
- A nonempty collection is not evidence by itself: no relevant answer-slot item
  yields `answer_slot_mismatch`; a requested source without a bridge-computed
  original yields `source_needs_original`. Failed/unattempted page excerpts are
  ignored, and conflict bounding is deterministic rather than arrival-ordered.
- The Phase 4 orchestrator reserves role/purpose/fetch/follow-up budget before
  dispatch and then rechecks its guarded monotonic clock. A missing, decreasing,
  non-finite, throwing, or deadline-exhausted clock terminates safely; no late
  provider/page result crosses the evidence boundary.
- Provider absence, exceptions, malformed/subclassed responses, unsafe evidence
  URLs, empty results, and fixed provider failures preserve previously admitted
  evidence and normalize to fixed outcomes. Exact provider timeout remains
  `timeout`; no exception text or response content becomes a transition/error.
- Tavily dispatch-equivalent cost is read only from an exact canonical
  `SearchResponse`/`SearchExecutionSummary`, clamped to `0..1` per primary call,
  and aggregated before a late response is discarded. Pre-HTTP failures stay
  zero; arbitrary provider response subclasses and non-primary summaries cannot
  forge cost.
- Page verification is attempted only for answer-slot/date/freshness/claim-
  alignment gaps that its contract can resolve. An original-source-only gap does
  not consume fetch budget because the current verification record cannot prove
  authorship.
- Per-provider cache lookup and circuit-free single-flight occur below the
  orchestrator. The request normalizer runs inside the caller's timeout; its
  elapsed time is deducted before cache waiting or owner dispatch. Invalid/
  hostile requests, normalizers, clocks, providers, summaries, responses, and
  evidence fail closed with fixed errors.
- Cache only an exact, independently reconstructed, nonempty successful
  `SearchResponse`. Failures, empty/malformed/subclassed responses, exceptions,
  raw `cached=True`, negative results, and stale results are never reusable.
- A timed-out waiter never cancels or removes the owner. The owner publishes once,
  wakes existing waiters, and removes its map entry immediately; a late caller
  cannot reuse the completed failure. Same-thread same-key recursion returns a
  fixed internal failure rather than deadlocking.
- Invalid/decreasing cache clocks clear all age-dependent entries. Cache and
  distinct in-flight maps are bounded per route. Forced mutation via
  `object.__setattr__` cannot poison stored/shared/hit objects because each
  boundary performs an independent deep typed reconstruction.
- The per-route circuit classifies only fixed provider errors: missing/configured
  authentication as `authentication`, `rate_limited|rate_limit` as `rate_limit`,
  `quota_exceeded` as `quota`, and timeout/HTTP/internal availability failures as
  `transport`. JSON/shape/RPC/tool/empty/content/config failures do not open a
  closed circuit. A half-open unclassified response cannot prove recovery, so it
  reopens under the prior class without relabeling it as transport.
- Default hard cooldown bounds are transport `2..30s`, rate limit `30..300s`,
  quota `300..3600s`, and authentication `60..900s`. Matching consecutive
  failures grow exponentially with bounded injected jitter; a class transition
  resets its count to one. The wrapper never sleeps or retries.
- Invalid/nonfinite/reversing circuit clocks fail closed. Open and concurrent
  half-open rejection is immediate `circuit_open` with an all-zero execution
  summary. Provider calls occur outside the state lock; same-thread recursion,
  hostile response subclasses, copy/deepcopy/pickle, and provider exceptions
  cannot deadlock or duplicate dispatch.
- Circuit calls are epoch-tagged. A state change during a provider call or a
  reentrant clock/status callback makes that admission stale; the caller keeps
  its exact sanitized response/accounting, but cannot close or perturb a newer
  open/half-open state. Callback-driven invalidation starts a bounded cooldown
  from the last safe clock observation and never immediately probes.
- Circuit and cache boundaries deep-reconstruct the full typed response tree,
  including evidence provenance and page verification. Each waiter gets an
  independent failure object. Mutating one returned frozen object through Python
  escape hatches cannot affect stored state or another caller.
- `CircuitPolicy` accepts customization only inside fixed class hard bounds:
  transport `2..30`, rate `30..300`, quota `300..3600`, authentication `60..900`
  seconds. Invalid, swapped, or oversized ranges are reconstructed/clamped before
  state use.
- Search stack admission is fail-closed before any call. Invalid routes or empty
  required credentials produce fixed `v2_unavailable` and zero provider dispatch.
- Classification/planning/stack/orchestration uses one facade-owned exception boundary
  and one `asyncio.to_thread` handoff. Cancellation, planner/stack exceptions,
  malformed orchestration results, and observer exceptions produce fixed safe
  outcomes without an alternate-engine retry, shadow request, duplicate provider attempt, or raw
  exception text.
- Stack readiness checks valid credential identity plus a currently non-empty
  value without retaining or exposing it. Provider call-time validation still
  rereads the value so missing/rotated/revoked credentials remain observable.
- Typed page verification clamps deadline/timeout, sanitizes the plan query once,
  delegates to the SSRF-safe fetcher, validates the result, and maps all thrown/
  malformed outcomes to fixed `failed|timeout|rejected` records. No fetcher
  exception or arbitrary error text crosses the boundary.
- Facade admin/status and observer inputs are rebuilt from allowlisted scalar
  fields. Hostile legacy builders, stack mappings, containers, endpoints, query/
  evidence/body text, absolute circuit times, and identifiers are discarded.
- Public health remains exactly `{"ok": true}`. Authenticated detailed health
  fails safely to configured/count/boolean diagnostics and never includes target
  group ID, allowed IDs, PID, endpoint, or token. Passive admin runtime summary
  follows the same identifier-free rule.
- Runtime identifier sanitizers use exact built-in dict/string/scalar handling,
  bounded depth/entry counts, and recursive alias rejection. Hostile key
  subclasses, numeric keys, conversion hooks, nested objects, and malformed hash
  values are dropped rather than coerced or logged.
- Evaluator dataset failures normalize to content-free `schema:<fixed-code>`,
  `coverage:<dimension>`, `execution`, or a case ID/dimension pair. Do not include
  user text, query, evidence, URL, provider scripts, reply, or exception text.
  Malformed cases never execute canonical search code.
- Scripted evaluator outcomes are bounded fixed enums; `circuit_open` is modeled
  as an actual zero-dispatch fixed response rather than provider absence. Timing
  is finite/bounded and cost/calls come from observed canonical results, not the
  expected label.
- Canary offline/default modes install network/model/OneBot/QQ/env-mutation guards;
  any attempted side effect becomes a fixed failed stage. Live mode checks bounded
  readiness before construction and normalizes provider/config/report/service
  exceptions to fixed content-free errors.
- Report writes require the exact regular target under `docs/`, reject symlink and
  parent-symlink traversal, write atomically or fail with a fixed report error, and
  never leave a partially trusted official report.
- Offline fail-closed checks never edit `.env` and assert zero dispatch for an
  unavailable canonical stack. Source-level engine selection no longer exists.
- Previous artifact/config rollback uses a pinned tracked-only Git artifact and a
  fixed non-secret config contract. It runs from a disposable copy, never from
  the immutable source and never from a copied live `.env`. Reject unsafe paths,
  symlinks, malformed revisions/config, existing drop-ins, and partial setup
  before service mutation. On any failure, remove overrides, reload the service
  manager, restore the current deployment, verify health, and emit only a fixed
  error category.
- Required direct search failure yields an uncertainty/clarification response;
  required proactive search failure yields silence.
- Direct insufficient/conflicting evidence yields one natural uncertainty or
  disagreement answer; proactive insufficient/conflicting evidence is silent
  before model generation.
- Search never sends an interim promise and each intent still sends at most one
  final reply.

## Admin and observability

- Admin state exposes only safe model/provider labels, booleans, counts, route
  readiness, and normalized backend kinds.
- Search admin state exposes only enabled/configured/ready booleans and configured
  provider/page counts plus a fixed runtime health enum; endpoints, API-key env names, queries, URLs, evidence, ranking
  scores, and provider response bodies remain hidden.
- Tavily readiness requires a configured API-key environment-variable name and a
  currently non-empty value. Runtime health remains one of `unknown`,
  `available`, `unavailable`, or `authentication_required`; rate and quota
  failures report their fixed error type while health becomes `unavailable`.
- Admin routing contains no process, CLI, or model-session controls.
- Runtime counters use `model_calls` and `model_errors`.
- Runtime stats use `model_call`; Prometheus exports
  `qq_hermes_model_call_duration_seconds` (the `qq_hermes_` prefix is the
  retained project namespace).

## Required tests

- Canonical env precedence and hard-coded defaults in
  `tests/test_config_utils_module.py`.
- Primary/fallback/direct HTTP behavior in `tests/test_text_transport_http.py`.
- End-to-end model deadline cancellation and invalid-timeout safety in
  `tests/test_model_client_module.py`.
- The no-send local probe direct-route contract in `tests/test_inbound_auth.py`.
- Direct HTTP OCR and failure mapping in `tests/test_bridge_ocr.py` and
  `tests/test_vision_module.py`.
- Safe admin/metrics output in `tests/test_admin_routes.py` and
  `tests/test_metrics_module.py`.
- Runtime isolation in `tests/test_runtime_independence.py`, including import
  with every historical prefixed environment variable absent and no `.env` in
  a temporary base directory.
- Full verification:

  ```bash
  GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  git diff --check
  ```

## Review checklist

- [ ] Only canonical neutral configuration keys affect runtime routing.
- [ ] Text and OCR paths are HTTP-only and independently configured.
- [ ] Fallback identity comparison prevents duplicate provider calls.
- [ ] User-visible failure behavior is short and sends at most one reply.
- [ ] Logs, stats, metrics, and admin output contain no sensitive content.
- [ ] No process execution, external session database, or external home-state access exists in the runtime package.

## Private dialogue-frame failure boundary

- `dialogue_frame.py` accepts exact built-in values only and raises fixed
  `DialogueFrameError("frame:<code>")` failures. Never interpolate a value,
  exception, identifier or content fragment into these errors.
- Port exceptions are normalized with `raise DialogueFrameError("frame:port")
  from None`. Hostile `__str__`, `__bool__`, `__float__`, `__eq__`, `__iter__`
  and `__repr__` hooks must not run during validation.
- `build_runtime_conversation_frame()` is the fail-open boundary. It removes a
  stale `_conversation_frame`, catches ordinary construction/port failures and
  returns `None`; it must not catch, replace or otherwise change exceptions from
  the subsequent legacy retrieval/generation/send owners.
- Do not pre-coerce observer arguments outside the fail-open helper. In
  particular, `str(trigger)` or `str(base_context_text)` before the helper can
  introduce a new escaping exception that did not exist in the control path.

## Scenario: Direct local OCR inclusion Shadow and cross-restart gate

### 1. Scope / Trigger

- Trigger: changing `wait_direct_ocr_task()`, the Phase-20 lifecycle stat,
  projected 1200/1600 ms boundaries, or the cross-restart inclusion evaluator.
- Why: a naive second wait, new task or identifier-based pairing would change
  reply latency, duplicate OCR work or persist private request identity.

### 2. Signatures

```python
def ocr_direct_local_inclusion_shadow_active() -> bool: ...
def ocr_direct_local_inclusion_shadow_summary() -> dict[str, Any]: ...
def complete_ocr_direct_local_inclusion_shadow_late(
    task: asyncio.Task,
    *,
    wait_start: float,
) -> None: ...

def ocr_direct_local_inclusion_gate.evaluate_file(path: object) -> dict[str, Any]: ...
```

Environment key:

```text
OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED=false
```

### 3. Contracts

- Active state requires the new flag, `OCR_LOCAL_ENABLED=true`,
  `OCR_INCLUDE_IN_PROMPT=true`, and exact production
  `OCR_DIRECT_PROMPT_WAIT_MS=1200`.
- Runtime emits one `candidate` before the unchanged wait and one
  `prompt_outcome` after it. Only a timeout attaches one fail-open callback to
  the same existing task; it creates no task, wait, fetch, OCR/provider call,
  retry, cache entry, context mutation or send action.
- C0 capture is an actually included `local|semantic_cache` result. C1 adds only
  the same task completing after 1200 ms and at or before 1600 ms. A completion
  at 1200 ms is not treatment-only; 1600 ms is included; 1601 ms is excluded.
- Lifecycle pairing is anonymous: candidate ownership and timeout ownership are
  bounded counts reset at each `bridge_start`. Records carry no request/task ID.
- Observer failures never change the wait return object or task ownership. The
  evaluator is read-only and has no runtime configuration return path.

### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Shadow flag false or any prerequisite drifts | No Phase-20 lifecycle event |
| Control completes with usable local/cache context | C0 and C1 captured; unchanged return |
| Control times out and same task completes by 1600 ms | Original timeout return; one treatment-only late completion |
| Same task completes after 1600 ms, empty, cancelled or errors | No projected capture; fixed lifecycle status/error |
| Candidate/outcome or timeout/late ownership is unbalanced | Evaluator pairing gate fails |
| Malformed target record or unsafe file state | Fixed `invalid_evidence` or `gate_error:*`; no content echo |
| Observer/stat/metric exception | Fail open; production wait, prompt, context and send remain exact |

### 5. Good / Base / Bad Cases

- Good: the 1200 ms wait times out, the existing local task completes at
  1400 ms, and only a content-free treatment-only record is added.
- Base: local OCR completes inside 1200 ms and the control capture is recorded
  without any late callback.
- Bad: call `asyncio.wait_for()` again for another 400 ms, create a replacement
  task, store message/task IDs, or let evaluator output set the production wait.

### 6. Tests Required

- `tests/test_bridge_ocr.py`: exact prerequisites, completed/timeout/late/error/
  cancellation behavior, same-task ownership, unchanged return and observer
  fail-open behavior.
- `tests/test_ocr_direct_local_inclusion_gate.py`: 1200/1600 boundaries, sample/
  span/control/treatment/gain/Wilson/median/P90 gates, restart pairing, hostile
  JSONL/file state, aggregate-only CLI and forbidden imports.
- `tests/test_runtime_stats_module.py`, `tests/test_metrics_module.py` and
  `tests/test_admin_routes.py`: fixed allowlists, bounded numbers, low-cardinality
  labels and configured-versus-active summary.

### 7. Wrong vs Correct

Wrong:

```python
try:
    return await asyncio.wait_for(task, timeout=1.6)
finally:
    runtime_wait_ms = 1600
```

Correct:

```python
result = await asyncio.wait_for(asyncio.shield(task), timeout=1.2)
# On the existing timeout path only:
task.add_done_callback(record_same_task_projection_fail_open)
```

## Functional review: bounded answer finalization (2026-10-23)

Empty answers, `invalid_response` and `invalid_tool_calls` may consume the existing
one-time wrapup slot, including at the last normal round. Reuse the repair flag,
disable retrieval, retain existing evidence/addressees and respect model silence.
Do not exceed `max_rounds + 1` or increase token/time/provider-attempt budgets.
An empty wrapup fails explicitly rather than scheduling another repair. This
does not allocate attempts to the separate direct naturalness/fallback flow.
`test_answer_final_repair.py` covers recovery, exhaustion, silence and tool bounds.

## Admin-state responsiveness during deployment

The async `/admin/state` endpoint authorizes before scheduling and runs its
synchronous storage/diagnostic builder through `_run_phase9_operation`. Reuse
the existing global task bound, requested-group lock and operation timeout;
return fixed 503 `admin_state_busy/timeout/error` on failure. Timed-out workers
keep capacity until actual completion. Always observe a completed task's result
even when it has no completion side effect. A slow admin query must not block
`/health` or normal event-loop work.

`test_admin_state_responsiveness.py` uses thread events to hold diagnostics while
health responds, tests cross-group global admission and terminal capacity, and
checks late failures are consumed. Preserve admin authorization/redaction and
per-request group selection with `test_admin_routes.py`. No diagnostic retry,
extra provider request or new configuration is introduced.
