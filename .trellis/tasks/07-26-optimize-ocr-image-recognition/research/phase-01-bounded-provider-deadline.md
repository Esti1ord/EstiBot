# Phase 01: Bounded Vision Provider Deadline

## Phase Goal

Prevent cloud image-recognition calls from occupying runtime capacity for
minutes after the triggering direct reply has already proceeded. Preserve a
single useful fallback only when it is in a distinct transport failure domain.

## Hypothesis

Replacing the synchronous HTTPX phase-timeout path with one cancellable
wall-clock deadline will cap pathological provider latency near the configured
30-second bound. Suppressing same-transport fallback after timeout will avoid a
second ineffective wait without changing recognition prompts or output.

## Scope and Experimental Variable

The sole behavior variable is provider transport deadline/fallback semantics.

Changed:

- OpenAI-compatible image requests now use one outer async deadline.
- Text and image requests share the same total-deadline POST helper.
- Invalid image timeout values fail before dispatch.
- A timeout does not retry a fallback sharing normalized provider kind, endpoint,
  and credential identity.
- The deployed OCR provider timeout was aligned from 180 seconds to the tracked
  30-second default.

Held constant:

- Image prompt and result length.
- Provider models and normal primary/fallback routing.
- Direct 1.2-second prompt wait.
- Download, preprocessing, cache, and semaphore policy.
- Final reply language and speak/silence decisions.

## Baseline

Before this phase, `OpenAICompatibleVisionProvider` used a synchronous
`httpx.Client(timeout=<scalar>)`. The deployment configured 180 seconds, but
anonymous provider calls were observed at approximately 278-417 seconds. Four
of four sampled direct waits completed without image context. Primary and
fallback used the same transport identity.

## Implementation

- Added `openai_compat.post_json_with_total_deadline()` as the shared transport
  owner for both text and image OpenAI-compatible requests.
- `OpenAICompatibleVisionProvider.recognize_image()` validates a finite positive
  deadline, runs the shared async POST through `asyncio.run()`, and maps both
  outer and HTTPX timeouts to fixed `timeout`.
- Runtime compares a transport identity that intentionally excludes model name.
  A primary `timeout` with equal normalized endpoint/key identity returns without
  constructing fallback.
- Added content-safe `ocr_fallback_skipped` logging with fixed
  `same_transport_timeout` reason and no endpoint/key/model content.

## Important Design Decisions

### Shared transport owner

The prior text-model repair did not propagate to vision because each adapter
owned its own HTTP implementation. Sharing the low-level POST deadline makes
future text/vision divergence less likely while allowing each adapter to retain
its own request construction and response mapping.

### Model is excluded from timeout failure-domain identity

A different model can recover from a model-specific rejection or malformed
response. It cannot isolate a stalled endpoint/network path. Therefore normal
failures retain model-aware fallback availability, but timeout suppression uses
provider/endpoint/credential identity only.

## Privacy, Safety, and Observability

- No raw image, media URL/reference, prompt, OCR output, endpoint, key identity,
  key value, or response body is recorded.
- Invalid timeout results and cancellation results expose only fixed `timeout`.
- Fallback skip logs contain fixed type/reason/status/error fields.
- The local `/test` validation used invented text and performs no QQ send.

## Tests and Results

Focused compile and regression:

```text
python -m py_compile bridge.py qq_hermes_bridge/*.py
python -m pytest tests/test_model_client_module.py tests/test_vision_module.py tests/test_bridge_ocr.py -q
82 passed
```

The OCR-only run before shared-helper extraction also passed:

```text
python -m pytest tests/test_vision_module.py tests/test_bridge_ocr.py -q
67 passed
```

The complete repository suite was executed:

```text
python -m pytest tests -q
2820 passed, 1 skipped, 18 failed
```

All 18 failures are in pre-existing language-mechanics locked/evidence-state
tests or the package-wide runtime-independence scan affected by that unrelated
research state. The package-wide scan observes an unrelated `subprocess` import;
none of the failures assert the changed OCR/vision/model transport behavior.
These unrelated dirty research files were preserved.

Live deployment verification after restart:

- user service active with zero restart loop;
- `/health` returned `ok`;
- local direct `/test` returned the requested two-character answer;
- the primary text model completed in about 1.9 seconds;
- no QQ message was sent by the probe.

## Root-Cause Review

### 1. Root Cause Category

- **C — Change propagation failure:** the earlier total-deadline repair covered
  the text adapter but not the image adapter.
- **E — Implicit assumption:** the vision implementation treated an HTTPX scalar
  timeout as a total request budget.
- **D — Test coverage gap:** vision tests covered timeout mapping but did not use
  a slow async transport to assert wall-clock cancellation.

### 2. Why the issue persisted

The provider eventually returned successful results, so success-rate monitoring
looked healthy while direct inclusion remained effectively zero. Separate
adapter implementations and no cross-adapter deadline regression allowed the
old assumption to survive after the text fix.

### 3. Prevention Mechanisms

| Priority | Mechanism | Action | Status |
|---|---|---|---|
| P0 | Architecture | Share one OpenAI-compatible total-deadline POST helper | Done |
| P0 | Tests | Add real cancellation and invalid-timeout vision tests | Done |
| P0 | Fallback contract | Suppress same-transport timeout retry | Done |
| P0 | Documentation | Add executable OCR deadline contract to backend spec | Done |
| P1 | Runtime | Separate fetch/provider capacity and prioritize direct work | Next phase |
| P1 | Behavior | Add local OCR fast path for direct inclusion | Later isolated phase |

### 4. Systematic Expansion

- `media_fetch.py` also uses HTTPX phase timeouts without an outer route deadline.
  Current download latency is healthy, so changing it here would mix variables;
  it is retained as a specific later scheduling/download experiment.
- Provider success rate alone is insufficient. Future gates must pair success
  with route latency and direct inclusion rate.
- A fallback identity must match the failure class: model identity for
  model-specific failures, transport identity for timeout/network failures.

## Known Limitations

- This phase caps provider occupancy but does not make a cloud VLM fit the
  1.2-second direct budget. Direct inclusion improvement requires the later local
  OCR and scheduler phases.
- No real private image was used for the post-deployment smoke test.
- The service currently starts with inbound authentication disabled; this is an
  existing deployment security setting outside the OCR experiment and was not
  changed here.

## Rollback

- Revert the Phase 1 work commit and restore the previous deployed timeout value.
- Immediate behavior rollback remains `OCR_ENABLED=false` or a narrower
  `OCR_TRIGGER_MODE`.
- The shared helper retains the already-verified text-model deadline behavior; a
  rollback must not restore the old synchronous text transport.

## Commit / Rollback Point

Work commit: `a44cc5eb40d9e9d8091e1beb590b3dae53198597`. This is the Phase 1 code/spec/test rollback point.
The deployment-only `.env` timeout change is intentionally not tracked by Git.

## Next-Phase Gate

Proceed to scheduling changes only after this commit is retained and runtime
metrics confirm no provider task exceeds the configured deadline plus a small
cancellation margin. The next experiment must change scheduling only: split
fetch/provider capacity, prioritize direct work, and expire stale context work
without changing prompts or local OCR behavior.
