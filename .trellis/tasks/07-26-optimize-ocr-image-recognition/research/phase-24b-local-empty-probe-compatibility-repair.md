# Phase 24B: Local Empty-Probe Compatibility Repair

## Goal, Baseline and Scope

Restore the Phase-24 same-call diagnostic contract. This directly supports OCR
reliability: a diagnostic must understand the installed vendor's scalar types
and must never turn successful inference into an error. It does not select a
Phase-25 recognition variable. Baseline code is `35f5111`; the Phase-24
implementation anchor remains `5e2a831`.

The latest user instruction authorizes continuous implementation and deployment.
The authoritative OCR priority takes precedence over the interrupted episodic
recovery draft. That draft and all unrelated work remain untouched.

## Evidence and Hypothesis

The read-only frozen gate over retained sanitized runtime statistics reports:

- 14 background observations over 78,952 seconds; no direct observations;
- 12 detector-empty and two diagnostic-unavailable observations;
- diagnostic availability 12/14, zero malformed evidence, two observer errors;
- `status=gate_failed`, `next_experiment=none`.

Installed RapidOCR decoding uses `np.mean(conf_list + [1e-50])`. Its internal
filter therefore receives NumPy scalars, whereas the external result converts
scores to strings. The diagnostic incorrectly reused the external result's
exact built-in scalar parser. An invented `np.float64(0.25)` reproduces
`empty/diagnostic_unavailable`; no private image was inspected or replayed.
This demonstrates a compatible failure mechanism, not the proven individual
cause of the two historical unavailable observations.

Separately, injecting an exception into the diagnostic capture changes the
unchanged fake vendor's empty result into `error/inference_error`. The filter
wrapper lacks the promised exception isolation.

## Decision and Implementation Plan

One bounded intervention restores the diagnostic adapter, not OCR policy:

1. Resolve exact optional NumPy float32/float64 types only during enabled probe
   attachment; convert those exact diagnostic scalars before delegating to the
   existing finite/range validator. Do not accept arbitrary numeric subclasses,
   conversion hooks, arrays, or change the public result sanitizer.
2. Isolate capture exceptions inside the wrapper, mark diagnostics unavailable,
   and invoke the original filter exactly once with unchanged arguments. Vendor
   exceptions retain their existing inference-error behavior.
3. Preserve default-off mode, cache identity, score floor, engine arguments,
   local/provider call counts, result text, timing budgets and all runtime
   consumers. No new environment key or stat schema is needed.

Alternatives rejected: broad `float()` coercion would execute foreign conversion
hooks; loosening the public result parser changes a separate contract; ignoring
the unavailable evidence or deleting old errors would manufacture a gate pass.

## Verification Allowlist

Only exact reviewed files are executable; no broad discovery or historical
research fixture readers:

```text
./venv/bin/python -m pytest -q tests/test_local_ocr_module.py tests/test_local_ocr_probe_compatibility.py
./venv/bin/python -m py_compile qq_hermes_bridge/local_ocr.py tests/test_local_ocr_probe_compatibility.py
git diff --check
```

The existing local engine test file uses fake engines and one invented in-memory
image with the installed engine. The new file will use invented scalars/fake
filters and installed decoding of invented arrays only. Shared conftest disables
private persistence. No model effects benchmark, sealed fixture, private-image
replay, synthetic QQ traffic or provider call is allowed. An installed local-only
smoke may verify unchanged output and zero networking.

## Privacy, Rollback and Next Gate

Persist only aggregate counts, fixed stages and booleans. Never record OCR text,
scores, images, chat identifiers, private paths or exception details. A code
rollback restores the pre-repair local adapter; immediate operational rollback
is the existing private observer flag set false and a normal user-service restart.

Keep the old 14 observations and all frozen gate constants unchanged. The
existing cumulative gate cannot become passing by this repair because its two
unavailable/error records remain. Do not silently filter, relabel or start a new
evidence epoch. Any new measurement cohort requires a separate preregistration;
no detector, recognition, threshold or prompt change is authorized here.

## Results and Commit

- Focused positive allowlist: `43 passed in 0.86s`.
- Named-module compilation and `git diff --check` passed.
- The installed decoder's invented-array score reproduces the native type and
  now yields `below_confidence` in the unchanged fake-vendor empty result.
- Exact Python/NumPy low, boundary and high scores preserve all original public
  fields, input objects, filter return identity and one-call behavior.
- Capture exceptions preserve empty and non-empty inference; vendor exceptions
  remain fixed inference errors. Hostile numeric subclasses, arrays, booleans,
  nonfinite and out-of-range values remain unavailable without arbitrary hooks.
- No project lint/type-check configuration was found; the named Python compile
  check is reported as compilation, not as an unexecuted lint/type-check pass.
- Implementation/spec/test commit: `f060077`.
- The authorized user-level `qq-bot.service` restart completed with
  `active/running`, zero automatic restarts, healthy bridge and healthy online
  OneBot. Actual process flags keep OCR, local OCR and the empty-stage observer
  enabled. No deployment environment value was changed.
- The authenticated aggregate admin state confirms observer configured/active,
  content/identifier hiding and unchanged production result, with zero initial
  observations and errors. Zero initial errors are startup health only, not a
  natural reliability result or a reset of persisted historical evidence.
- An installed-engine smoke compared observer off/on for two invented in-memory
  images (blank and text). All public result fields matched, probe attachment
  succeeded, four total local smoke inferences ran, and a network audit observed
  zero connection/name-resolution attempts. It imported no bridge runtime and
  performed no provider or QQ send. It is not a recognition-quality ablation.
- The cumulative gate remains failed; no new cohort, threshold or recognition
  variable has been activated. Historical observations remain in place.
- The root goal and OCR task remain active. Do not archive them on the strength
  of this bounded repair. A later independently registered measurement must
  distinguish repaired diagnostics from the retained incompatible cohort before
  it can support any recognition-parameter decision.

## Bug Analysis

1. Root cause: cross-layer contract and test coverage gaps. The public result
   parser was assumed compatible with pre-filter vendor internals.
2. Why prior verification missed it: fake candidates used Python floats, while
   the installed blank-image smoke never reached the score-filter boundary.
   This repair required no repeated policy tuning or failed experimental rerun.
3. Prevention: exact native-type normalization, wrapper-local exception
   isolation, installed-decoder invented-array coverage and public-result parity
   assertions are now implemented.
4. Systematic scope: `_safe_confidence` is shared with public sanitization, so
   changing it would broaden a separate contract. Normalization stays local to
   diagnostics; no wider numeric rewrite is needed.
5. Knowledge capture: the quality spec now documents native/public separation,
   failure and identity assertions, and the exact safe verification allowlist.
   This repository has no corresponding generated spec template to synchronize.
