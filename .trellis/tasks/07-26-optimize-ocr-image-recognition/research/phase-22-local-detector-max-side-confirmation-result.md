# Phase 22: Local OCR Detector Max-Side Confirmation Result

## Outcome

The unique installed-engine confirmation produced a valid negative result.
Detector max-side 1600 met every absolute recall and latency bound, but it did
not improve recall over the deployed 1024 control on any fixture family.
The frozen selection therefore returned `selected=none`.

No production configuration was changed. The 1024 deployed value and tracked
defaults remain intact, and this 1600 treatment branch is closed without rerun,
threshold changes, fixture changes or a larger-side ladder.

## Frozen Sources and Conditions

- Protocol commit: `4f74af0`.
- Implementation commit: `f88d67a`.
- Schema: `ocr-local-det-side-confirmation-v1`.
- Arms: detector max-side 1024 and 1600.
- Fixed fields: angle classification true, confidence 0.50, 64 lines and
  800 result characters.
- Six deterministic invented PNG fixtures with hashes pinned in committed source.
- Three repeats per arm and 36 alternating measured calls after one warmup per
  arm.
- No runtime configuration, real image, chat archive, provider, network, prompt,
  context, participation, generation or send path was read or changed.

## Verification Before Opening

The implementation was opened only after it was committed. Pre-opening
verification completed with:

~~~text
Python package compilation: passed
Focused and adjacent OCR regression: 442 passed in 105.03s
git diff --check: passed
~~~

The verification covered the new benchmark, local OCR, the earlier angle
confirmation, preprocessing, vision provider, media fetch, OCR configuration,
admin status and bridge OCR routing.

## Unique Confirmation

Command:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_det_side_benchmark
~~~

The command exited with code 1 because a valid frozen gate failed. It was not an
execution error. The complete aggregate result was:

~~~json
{"arms":{"side_1024":{"calls":18,"duration_ms":{"max":317,"median":198.5,"p90":315},"families":{"F0":3,"F1":3,"F2":3,"F3":3,"F4":3,"F5":3},"full_recall":18,"full_recall_rate":1.0,"marker_hits":72,"marker_total":72,"ok":18,"token_recall":1.0,"warmup_ok":true},"side_1600":{"calls":18,"duration_ms":{"max":851,"median":376.0,"p90":670},"families":{"F0":3,"F1":3,"F2":3,"F3":3,"F4":3,"F5":3},"full_recall":18,"full_recall_rate":1.0,"marker_hits":72,"marker_total":72,"ok":18,"token_recall":1.0,"warmup_ok":true}},"content_hidden":true,"contrasts":{"easy_non_regression_families":1,"full_recall_gain":0.0,"median_overhead_ms":177.5,"resolution_improved_families":0},"fixture_count":6,"gates":{"control_warmup":true,"easy_non_regression":true,"full_recall_gain":false,"median_overhead":true,"resolution_improvement":false,"treatment_all_ok":true,"treatment_full_recall":true,"treatment_max":true,"treatment_median":true,"treatment_p90":true,"treatment_token_recall":true,"treatment_warmup":true},"identifiers_hidden":true,"passed":false,"production_unchanged":true,"repeat_count":3,"schedule_calls":36,"schema":"ocr-local-det-side-confirmation-v1","selected":"none","single_changed_field":true,"status":"gate_failed"}
~~~

## Interpretation

Both arms achieved 72/72 marker hits and 18/18 full-recall calls. The treatment
therefore had zero absolute full-recall gain and improved zero of the four frozen
resolution-sensitive families. Its median overhead was 177.5 ms; its median,
P90 and maximum remained within the absolute 450, 900 and strict 1200 ms bounds.

The result rejects the hypothesis that detector max-side 1600 improves these
clean invented layouts. It does not prove that detector resolution is irrelevant
to all real images. It shows that this preregistered treatment has no measurable
benefit on its frozen evidence while consuming additional latency, so rollout is
not authorized.

## Safety, Privacy and Rollback

- Output contains only fixed schema fields, aggregate counts, recall, latency and
  booleans.
- No fixture text, OCR text, image bytes or hashes, filesystem paths, dependency
  identity, timestamps, provider details or private identifiers were emitted.
- Production remained unchanged, so no service restart or configuration rollback
  was required.
- Operational rollback remains `OCR_LOCAL_DET_MAX_SIDE=1024`, which is already
  the deployed value.

## Limitations and Next Gate

The clean rendered fixtures were not discriminative: the control already
achieved perfect recall. Under the frozen stop rule, that limitation cannot be
repaired by editing or rerunning Phase 22. The next OCR phase must use a new,
independently preregistered variable tied to the remaining direct local-miss
behavior and must not reuse this result as permission to raise detector side,
extend semantic wait or change multiple OCR variables together.

Result record commit: `76459d0`.
