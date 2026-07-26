# Phase 02: Route-Aware Bounded OCR Scheduling

## Phase Goal

Ensure context-only image work cannot starve direct image work, and prevent old
background tasks/results from consuming provider capacity or mutating current
conversation state after their usefulness window.

## Hypothesis

Separating fetch/provider admission, reserving one provider slot for direct
work, using route-aware single-flight, and expiring background queue/results
will keep direct work schedulable under background saturation. This will reduce
queue-induced OCR failures even though the cloud provider still cannot normally
finish inside the 1.2-second prompt wait.

## Scope and Experimental Variable

The sole variable group is OCR scheduling policy.

Changed in this phase:

- fetch and provider capacity ownership;
- direct/background provider admission;
- background queue-age and result-age expiry;
- route-aware inflight joining;
- scheduled event-task caps;
- aggregate scheduler timing/drop observations.

Held constant:

- image download contract and bytes;
- provider deadline, models, fallback, prompt, and output parser;
- direct prompt wait;
- cache content/key policy;
- reply language and participation decisions.

## Baseline

The runtime currently uses one `asyncio.Semaphore` around both download and
provider work. With a limit of two, two slow provider calls block every later
fetch and direct provider attempt. Context and direct routes use the same
reference-key inflight owner, so direct commonly joins a context task that was
scheduled first and inherits its multi-second/minute completion. Pending event
tasks and context-result age are unbounded.

No post-Phase-1 real provider event is yet available in anonymous runtime stats;
the last observed provider call predates the fix and lasted about 278 seconds.
Therefore Phase 1 live latency remains unproven, and this phase relies on
deterministic concurrency/cancellation tests plus later live aggregate metrics.

## Selected Design

### Focused scheduler owner

Create `qq_hermes_bridge/ocr_scheduler.py` with a lazy runtime-owned instance. It
owns only bounded numeric configuration, monotonic timing, semaphores, route
normalization, stage admission, and content-safe observer callbacks. It imports
no runtime, media, provider, prompt, group, or storage owner.

### Capacity model

- Fetch stage has its own concurrency limit.
- Provider stage has a total concurrency limit equal to the existing
  `OCR_MAX_CONCURRENT_TASKS` value for compatibility.
- Background work first acquires a background semaphore whose capacity equals
  total provider slots minus the effective direct reservation, then acquires a
  total provider slot.
- Direct work acquires only the total provider semaphore.
- With the default provider limit two and reservation one, background can occupy
  at most one provider slot, leaving one schedulable for direct work.

### Queue and result expiry

- Background fetch/provider admission shares one deadline measured from event
  scheduling time. Expiry before admission returns a fixed stale stage result
  and performs no later operation.
- Provider execution, once admitted, retains the Phase-1 provider deadline; the
  queue deadline does not create an uncancellable thread.
- Context mutation separately checks a result-age TTL. An old result may still
  populate the success cache but cannot alter recent context.

### Route-aware single-flight

Inflight keys include a lane:

- direct joins direct;
- background joins direct when available, otherwise background;
- direct never joins background.

This allows one duplicate call only when a background owner has already started
and urgent direct work arrives. The duplication is intentional: preserving the
direct latency boundary is more important than forcing urgent work to inherit a
background queue/deadline.

### Bounded event tasks

Direct and context scheduled-task sets receive independent caps. Saturation
returns no task/context mutation and records only route, fixed reason, limit, and
pending count.

## Configuration

Planned deployment defaults:

| Key | Default | Meaning |
|---|---:|---|
| `OCR_MAX_CONCURRENT_TASKS` | 2 | Total provider concurrency (retained key) |
| `OCR_MAX_CONCURRENT_FETCHES` | 4 | Download-stage concurrency |
| `OCR_DIRECT_RESERVED_PROVIDER_SLOTS` | 1 | Provider slots background cannot consume |
| `OCR_CONTEXT_START_DELAY_MS` | 100 | Brief chance for same-event direct owner to start |
| `OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS` | 5 | Background admission age limit |
| `OCR_CONTEXT_RESULT_TTL_SECONDS` | 45 | Maximum age for context mutation |
| `OCR_MAX_PENDING_DIRECT_TASKS` | 16 | Direct event-task cap |
| `OCR_MAX_PENDING_CONTEXT_TASKS` | 32 | Context event-task cap |

## Privacy, Safety, and Observability

Allowed observations:

- `route=direct|background`;
- `stage=fetch|provider|task|context_update`;
- `status=admitted|stale|queue_full`;
- bounded queue wait, pending count, and configured limit.

Forbidden observations:

- image/media URL, bytes, hash, file ID, OCR/model text, prompt, endpoint, model,
  credential identity/value, raw exception, group/user/message ID.

## Tests and Gates

Required deterministic tests:

1. Background provider saturation leaves a direct provider slot usable.
2. Fetch capacity remains usable while provider work is blocked.
3. Background queue deadline causes zero provider dispatch.
4. Background joins direct inflight; direct does not join background inflight.
5. Direct/context scheduled-task caps reject excess work.
6. Expired context result does not mutate recent context.
7. Existing cache, direct wait shielding, cross-group task waits, provider
   deadlines, and fallback tests remain green.

## Rollback

- Revert the Phase 2 work commit.
- Immediate operational rollback may set the new queue/result limits to disabled
  values or disable context OCR through `OCR_TRIGGER_MODE=direct_only`.
- Phase 1 total deadline behavior must remain intact during rollback.

## Results

### Deterministic and cross-layer verification

```text
python -m py_compile bridge.py qq_hermes_bridge/*.py
python -m pytest \
  tests/test_ocr_scheduler_module.py \
  tests/test_bridge_ocr.py \
  tests/test_vision_module.py \
  tests/test_model_client_module.py \
  tests/test_media_fetch_module.py \
  tests/test_config_utils_module.py \
  tests/test_text_transport_http.py \
  tests/test_inbound_auth.py \
  tests/test_runtime_stats_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py -q
214 passed
```

The full repository suite retained exactly the previous unrelated failure set:

```text
python -m pytest tests -q
2836 passed, 1 skipped, 18 failed
```

The 18 failures remain confined to pre-existing language-mechanics locked/
evidence-state tests and the package-wide runtime-independence scan observing an
unrelated `subprocess` import. Phase 2 added no failure beyond the Phase 1
baseline.

### Controlled online smoke

A generated, non-private PNG was served from literal loopback and passed directly
to `recognize_media_for_event()` in a standalone process. The test did not call
`/onebot`, archive a chat event, mutate group context, or send QQ output.

Observed aggregate result:

| Stage | Result |
|---|---:|
| Fetch | 35 ms |
| Provider | 3185 ms |
| Total route | 3222 ms |
| Scheduler fetch admission | background / admitted |
| Scheduler provider admission | background / admitted |
| Provider result | success |
| Configured provider deadline | 30 seconds |

The service was restarted with explicit Phase 2 deployment values. `/health`
returned `ok`; admin reported provider limit 2, fetch limit 4, direct reservation
1, background provider limit 1, queue deadline 5 seconds, result TTL 45 seconds,
and direct/context pending caps 16/32. The service had zero restart loop.

This smoke supplies the first post-Phase-1 live provider sample and confirms the
normal success path completes under the configured deadline. It does not exercise
a real deadline expiry. At about 3.2 seconds, the cloud VLM still exceeds the
1.2-second direct prompt wait, so scheduling alone cannot solve direct inclusion.

### Gate outcome

- Direct provider reservation under background saturation: pass.
- Independent fetch capacity: pass.
- Background queue expiry before provider dispatch: pass.
- Route-aware inflight direction: pass.
- Direct/context scheduled-task caps: pass.
- Stale context-result mutation suppression: pass.
- JSONL/Prometheus/admin privacy and boundedness: pass.
- Direct OCR prompt inclusion improvement: not claimed; local OCR remains required.

## Bug Analysis: Context OCR Starved Direct Work

### 1. Root Cause Category

- **Category**: B - Cross-Layer Contract, with an E - Implicit Assumption
  contributor.
- **Specific cause**: runtime task creation, image download, provider execution,
  inflight deduplication, and context mutation shared one undifferentiated
  capacity/relevance model. This assumed provider latency was short enough that
  background ownership was harmless and every completed background result was
  still timely.

### 2. Why the Previous Guard Was Insufficient

1. The shared semaphore bounded concurrency but combined two different failure
   domains, so slow provider calls also blocked downloads.
2. Route-neutral single-flight reduced duplicate calls but let urgent direct work
   inherit a lower-priority background owner.
3. Background task creation and result application had no age/cap contract, so
   work could remain valid indefinitely from the runtime's perspective.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific action | Status |
|---|---|---|---|
| P0 | Architecture | Focused scheduler with separate fetch/provider capacity and a direct reservation | Done |
| P0 | Runtime | Background queue deadline, result TTL, and independent task caps | Done |
| P0 | Tests | Deterministic saturation, inflight-direction, expiry, cap, and privacy regression tests | Done |
| P1 | Observability | Fixed-cardinality admission/drop/result-age metrics for both stale and admitted paths | Done |
| P1 | Documentation | Scheduler ownership and error/logging contracts captured in backend specs | Done |

### 4. Systematic Expansion

- **Similar issues**: later preprocessing, content-hash caching, local OCR, and
  semantic VLM stages could recreate starvation if they bypass the scheduler or
  erase the direct/background lane.
- **Design improvement**: each future image stage must declare capacity owner,
  queue/relevance deadline, cancellation owner, and route-sharing direction.
- **Process improvement**: retain one-variable phases with saturation tests and
  content-safe live aggregate verification before enabling a new stage.

### 5. Knowledge Capture

- [x] Updated backend directory ownership.
- [x] Added the route-aware scheduling error-handling contract.
- [x] Added fixed-field logging and metrics boundaries.
- [x] Added unit and cross-layer regression tests.
- [x] No project template mirror exists under src/templates/markdown/spec, so
      no template sync is applicable.

## Commit / Rollback Point

Implementation commit:
`adc4740c3c778b5bf982c4158a4f91679416afe7`
(`feat: add route-aware bounded OCR scheduling`).

The exact rollback point is the parent of that commit; revert the implementation
commit to remove Phase 2 while retaining the Phase 1 provider deadline repair.

## Next-Phase Gate

Proceed to image normalization/content-hash caching only after scheduler tests
pass and runtime aggregate observations show direct admission remains available
under background activity. Do not add local OCR or modify prompts in this phase.
