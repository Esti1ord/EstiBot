# Phase 24C: Native-Score Diagnostic Cohort

## Goal and Scope

Measure the repaired local OCR empty-stage diagnostic on natural traffic,
without mixing the incompatible historical observations into a claim about the
repaired adapter. This unblocks choosing a causally justified OCR hypothesis;
it is not itself a recall, latency or visible-reply improvement.

The runtime baseline is `c9f6aa7`; its native-score and fail-open repair is
`f060077af52e2a9cce1c39e018f8392781cd0390`. The previous goal turn implemented
and deployed that repair and therefore counts as progress. The root goal and
OCR priority remain active; episodic/linguistic work is not resumed here.

## Retained Evidence and Sole Variable

Before this protocol, the original cumulative gate contains 14 background
observations, including 12 detector-empty and two diagnostic-unavailable, over
78,952 seconds. It remains `gate_failed`, with no next experiment selected.
Those records are retained and are never relabeled, deleted, backfilled or
treated as repaired observations. Their individual underlying images are not
inspected or replayed.

The sole new variable is a default-off fixed native-cohort stat emitted beside
the original stat for the same already-produced empty result. The existing
legacy observer, aggregate, metric and stat remain unchanged. The new path does
not invoke OCR, a provider, fetch, preprocessing, a model or a sender.

## Contracts and Design

- `OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED=false` is the public default. Active
  requires the flag plus existing local OCR and empty-stage Shadow enablement.
  It does not attach a second vendor probe or change cache identity.
- Active additionally requires the existing `runtime_perf_enabled()` persistence
  prerequisite (runtime stats, performance observations and positive configured
  sample rate). `emit_perf_stat` does not randomly subsample these events. This
  pre-deployment refinement prevents admin from reporting active when the
  existing emitter cannot write; it changes no sampling or OCR setting.
- New fixed stat: `ocr_local_empty_native_shadow`. Its fields are exactly the
  original fixed route, stage, diagnostic-availability and unchanged-result
  booleans. There is no timestamp selector, user/group/image key or free-text
  revision label. The stat name is owned by the existing pure Shadow module.
- Reuse the exact legacy observation when available. If its observer throws or
  unexpectedly returns no event for an eligible empty result, emit a fixed
  unavailable sample to the new cohort rather than silently dropping the error.
- Native emission failure is fail-open for the legacy observation and OCR path.
  A storage failure cannot prove durable evidence; absent records cannot count
  as samples. Do not claim the measurement is failure-proof storage.
- Expose only native configured/active booleans in the existing admin summary.
  New cohort counts come from its independent persisted evaluator; do not
  duplicate the existing Prometheus observation count.
- Share the existing bounded snapshot reader, record validation, accumulator,
  formulas and gate validator. The old public evaluator keeps its exact
  schema, target and behavior. A new wrapper reports a distinct cohort schema,
  fixed source stat, fixed repair anchor, `legacy_evidence_reused=false`, and
  a nested result produced by the shared gates.
- The shared target-selection helper permits only the two fixed stat identities;
  neither CLI accepts a threshold, date, cohort-name or filtering override.
  Malformed stream lines remain invalid evidence, and any malformed target
  record or unavailable new sample fails closed.

## Frozen Gates and Branch Stop

Exactly the Phase-24 criteria apply to the new cohort: at least 30 background
samples spanning at least 604,800 seconds, at least 0.99 diagnostic availability,
at least 0.70 dominant actionable stage rate, two-sided 95% Wilson lower bound
at least 0.50, zero observer errors and zero invalid evidence. Direct traffic
is separate and cannot satisfy the background count or span.

A pass can only select the same matching invented-only follow-up hypothesis:
detector preprocessing, recognizer input/model, confidence precision/recall,
or sanitizer contract analysis. It cannot authorize production behavior.

If repaired diagnostic errors recur, preserve and investigate them; do not
rename the cohort or restart its sample clock merely to clear a failed gate.
If mixed or negative mature evidence remains, retain `next_experiment=none`.
Natural inactivity is a live measurement wait, not a reason to manufacture
traffic or to claim completion of OCR optimization.

## Alternatives and Decision

Re-evaluating only a hand-selected timestamp suffix would be unauditable across
restarts and invite post-hoc filtering. Resetting the cumulative file would
destroy negative evidence. Re-running private images would change workload and
violate the same-call boundary. A separate fixed stat tied to the repaired
deployment is selected; the old cumulative evaluator remains usable.

## Exact Verification Allowlist

Before execution review only these named files/nodes and their imports:

```text
./venv/bin/python -m pytest -q tests/test_ocr_local_empty_gate.py tests/test_ocr_local_empty_native_gate.py tests/test_ocr_local_empty_native_runtime.py tests/test_local_ocr_module.py tests/test_local_ocr_probe_compatibility.py
./venv/bin/python -m pytest -q tests/test_bridge_ocr.py::test_local_empty_stage_shadow_emits_separate_unchanged_empty_stat tests/test_bridge_ocr.py::test_local_empty_stage_shadow_disabled_and_observer_failure_are_fail_open
```

New gate checks use invented records/temporary snapshots. Runtime checks use
mocked emission and invented local results, with shared persistence disables;
they do not invoke the service lifespan, provider or sender. Existing local
tests use invented inputs. No broad discovery, sealed fixture readers, model
effect study or synthetic QQ send is allowed. Compile only the named changed
modules and run `git diff --check`.

Acceptance includes old/new target isolation, identical gate arithmetic,
sample/span/error failures, strict schema/privacy, default-off/prerequisite
behavior, legacy stat and return parity, observer/emitter exceptions, admin
booleans, actual process activation and service health. One pre-activation
read-only new gate must report zero samples; it is not a pass.

## Deployment, Privacy and Rollback

Commit protocol before code. After bounded correctness checks and code commit,
enable only the new private flag and restart the authorized user service.
Check actual flags, admin activation and bridge/OneBot health. Natural traffic
alone supplies the new evidence. Persist only safe aggregate research results;
never include OCR text, image references, exact scores, chat identifiers,
private paths or exception details.

Immediate rollback disables only the new flag and restarts the service. The
native-score repair, legacy observer, existing OCR configuration and all
historical evidence remain intact. Unrelated dirty work is excluded from every
commit; shared-file hunks must be staged individually.

## Results

Protocol only; implementation and natural evidence are not yet available.
