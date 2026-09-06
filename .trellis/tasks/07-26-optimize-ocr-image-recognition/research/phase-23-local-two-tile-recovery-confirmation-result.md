# Phase 23: Local Two-Tile Recovery Confirmation Result

## Outcome

The unique installed-engine confirmation produced a valid negative result. The
two-tile treatment substantially improved aggregate recall and remained inside
every frozen latency bound, but it strictly improved only two recovery families
instead of the required three. The frozen selection therefore returned
`selected=none`.

No production configuration or runtime path changed. The two-tile branch is
closed without fixture, overlap, threshold, schedule or scoring changes and
without a rerun.

## Frozen Sources and Conditions

- Protocol commit: `1f4625b` (anchored by `b87bdb7`).
- Implementation commit: `d1d32cb`.
- Schema: `ocr-local-two-tile-confirmation-v1`.
- T0: one full-frame local OCR call.
- T1: two overlapping long-axis tiles, processed in fixed tile order.
- Both arms used detector max-side 1024, angle classification enabled,
  confidence 0.50, 64 lines and 800 result characters.
- Six deterministic invented PNG fixtures were hash-pinned in committed source;
  four scored markers in each fixture were distributed across the two
  non-overlap regions.
- Three repeats per fixture and arm produced 18 control strategies, 18 treatment
  strategies and 54 measured engine calls after one warmup per arm.
- No runtime configuration, real image, chat archive, provider, network, prompt,
  context, participation, generation or send path was read or changed.

## Verification Before Opening

The installed engine was opened only after the implementation commit. The
pre-opening verification completed with:

~~~text
Python package compilation: passed
Focused and adjacent OCR regression: 259 passed in 124.68s
git diff --check: passed
staged diff check: passed
~~~

The regression covered the new benchmark, detector-side and angle benchmarks,
local OCR, preprocessing, vision, media fetch, configuration, admin routes and
bridge OCR integration.

## Unique Confirmation

Command:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_two_tile_benchmark
~~~

The command exited with code 1 because one valid frozen gate failed. It was not
an execution error. The complete aggregate result was:

~~~json
{"arms":{"full_frame":{"duration_ms":{"max":324,"median":202.5,"p90":290},"engine_calls":18,"families":{"F0":3,"F1":3,"F2":0,"F3":3,"F4":0,"F5":0},"full_recall":9,"full_recall_rate":0.5,"marker_hits":63,"marker_total":72,"ok":18,"strategies":18,"token_recall":0.875,"warmup_ok":true},"two_tiles":{"duration_ms":{"max":740,"median":601.5,"p90":693},"engine_calls":36,"families":{"F0":3,"F1":3,"F2":3,"F3":3,"F4":3,"F5":0},"full_recall":15,"full_recall_rate":0.833333,"marker_hits":69,"marker_total":72,"ok":18,"strategies":18,"token_recall":0.958333,"warmup_ok":true}},"content_hidden":true,"contrasts":{"easy_non_regression_families":1,"full_recall_gain":0.333333,"median_overhead_ms":399.0,"recovery_improved_families":2},"engine_calls":54,"fixture_count":6,"gates":{"control_warmup":true,"easy_non_regression":true,"full_recall_gain":true,"median_overhead":true,"recovery_improvement":false,"treatment_all_ok":true,"treatment_full_recall":true,"treatment_max":true,"treatment_median":true,"treatment_p90":true,"treatment_token_recall":true,"treatment_warmup":true},"identifiers_hidden":true,"passed":false,"production_unchanged":true,"repeat_count":3,"schema":"ocr-local-two-tile-confirmation-v1","selected":"none","single_changed_variable":true,"status":"gate_failed","strategy_calls":36}
~~~

## Interpretation

The treatment improved token recall from 0.875 to 0.958333 and full-recall rate
from 0.50 to 0.833333. It recovered complete recall for F2 and F4 while
preserving the easy F0 control; F1 and F3 were already complete under T0, and F5
remained incomplete under both arms. The absolute full-recall gain was 0.333333.

Treatment median, P90 and maximum latency were 601.5, 693 and 740 ms. Median
overhead was 399 ms. All reliability, absolute recall, non-regression and latency
gates passed. The sole false gate was `recovery_improvement`, because exactly two
of F1...F5 strictly improved and the frozen requirement was at least three.

The result shows that two tiles can improve scale-sensitive local OCR within the
1200 ms budget, but the preregistered evidence is not broad enough to justify
spending production CPU on a real-miss Shadow. The branch therefore remains
rejected even though several aggregate metrics were favorable.

## Safety, Privacy and Rollback

- Output contains only fixed schema fields, aggregate family/count, recall,
  latency, contrast and gate values.
- No fixture text, OCR text, source/tile bytes or hashes, filesystem paths,
  dependency identity, timestamps, provider details or private identifiers were
  emitted.
- Production remained unchanged, so no service restart or configuration
  rollback was required.
- Operational behavior remains the committed 1024 full-frame local OCR path with
  the unchanged 1200 ms direct wait.

## Limitations and Next Gate

The fixtures are clean rendered images and do not model blur, handwriting,
occlusion or real compression. The strategy also uses two sequential engine
calls and the single-machine latency result does not prove production capacity
isolation.

Under the frozen stop rule, Phase 23 cannot be tuned or rerun. The next OCR phase
must select a different, independently preregistered variable tied to the
remaining real local-miss behavior. It must not use this result to deploy tiling,
increase direct wait, reopen detector max-side, or mix preprocessing and runtime
capacity changes in one experiment.

Result record commit: `6bc38f2`.
