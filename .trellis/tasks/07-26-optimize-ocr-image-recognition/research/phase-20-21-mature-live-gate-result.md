# Mature Direct OCR Live-Gate Result

## Goal and Scope

Re-evaluate the already deployed, no-effect Phase 20 direct local/cache inclusion
Shadow and Phase 21 ambiguous/local-miss semantic-grace evaluator after natural
production traffic had enough elapsed time to satisfy the seven-day requirement.

This audit changed no code path, configuration, wait, model/provider call, prompt,
context, participation, generation or send behavior. Both evaluators read only
the existing sanitized runtime-stat JSONL and emitted aggregate-only results.

## Frozen Evaluators

- Phase 20 implementation: `30cc4e5`.
- Phase 21 implementation: `b931f4e`.
- Phase 20 control/treatment waits: 1200/1600 ms.
- Phase 21 semantic grace: 6000 ms.
- Evidence was natural production traffic; no synthetic records were injected.

## Phase 20 Mature Result

Command:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_direct_local_inclusion_gate \
  logs/runtime_stats.jsonl
~~~

The evaluator returned exit code 0 with `status=control_adequate`:

~~~json
{"additional_wait":{"count":0,"max_ms":0,"median_ms":0.0,"p90_ms":0.0,"total_ms":0},"content_hidden":true,"counts":{"bridge_starts":652,"candidates":48,"control_captures":45,"errors":0,"interrupted_late":0,"interrupted_prompt":0,"invalid_lines":0,"invalid_target_records":0,"late_completions":0,"late_without_timeout":0,"lines_seen":664497,"outcome_without_candidate":0,"pairing_loss":0,"pending_late":0,"pending_prompt":0,"projected_captures":45,"prompt_outcomes":48,"target_records":96,"treatment_only_captures":0,"treatment_only_invalid_sources":0},"gates":{"absolute_gain":false,"control_adequate":true,"elapsed_span":true,"evidence_valid":true,"observer_errors_zero":true,"pairing_balanced":true,"projected_capture_rate":true,"sample_count":true,"treatment_only_count":false,"treatment_only_median_wait":true,"treatment_only_p90_wait":true,"treatment_sources_valid":true,"treatment_wilson":true},"identifiers_hidden":true,"passed":true,"persistent_input_read_only":true,"production_wait_unchanged":true,"rates":{"absolute_gain":0.0,"control_capture":0.9375,"projected_capture":0.9375},"schema":"ocr-direct-local-inclusion-gate-v1","span":{"days":38.378565,"seconds":3315908},"status":"control_adequate","thresholds":{"additional_wait_ms":400,"confidence_level":0.95,"control_wait_ms":1200,"maximum_treatment_only_median_wait_ms":250,"maximum_treatment_only_p90_wait_ms":400,"minimum_absolute_gain":0.15,"minimum_candidates":30,"minimum_control_capture_rate":0.8,"minimum_span_seconds":604800,"minimum_treatment_capture_rate":0.8,"minimum_treatment_only_captures":5,"minimum_treatment_wilson_lower_bound":0.65,"treatment_wait_ms":1600},"timestamps_hidden":true,"treatment_authorized":false,"wilson":{"lower_bound":0.831645619451,"successes":45,"total":48}}
~~~

The unchanged 1200 ms control captured 45 of 48 candidates, or 0.9375. Evidence
spanned 38.38 days, and the Wilson lower bound was 0.8316. The projected 1600 ms
arm captured exactly the same 45 candidates and added none. The frozen evaluator
therefore establishes that the 1200 ms control is adequate and explicitly
forbids a wait increase.

This closes the earlier architecture gate: direct local/cache inclusion is now
measured on a mature natural sample and has improved from the initial zero-of-four
baseline to 45-of-48 without increasing reply latency.

## Phase 21 Current Result

Command:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_direct_ambiguous_grace_gate \
  logs/runtime_stats.jsonl
~~~

The evaluator returned exit code 1 with `status=insufficient_evidence`:

~~~json
{"arms":{"ambiguous_treatment":{"counts":{"capture_successes":1,"eligible_completions":7,"projected_timeouts":6,"semantic_failures":0,"semantic_successes":7,"within_grace_completions":1},"gates":{"capture_rate":false,"capture_wilson":false,"elapsed_span":true,"projected_median_wait":false,"sample_count":false,"semantic_success":true},"projected_wait":{"count":7,"max_ms":6000,"median_ms":6000.0,"total_ms":40302},"rates":{"capture":0.142857142857,"semantic_success":1.0},"span":{"days":37.860856,"seconds":3271178},"wilson":{"lower_bound":0.025679624345,"successes":1,"total":7}},"visual_reference":{"counts":{"capture_successes":0,"eligible_completions":1,"projected_timeouts":1,"semantic_failures":0,"semantic_successes":1,"within_grace_completions":0},"gates":{"capture_rate":false,"capture_wilson":false,"elapsed_span":false,"projected_median_wait":false,"sample_count":false,"semantic_success":true},"projected_wait":{"count":1,"max_ms":6000,"median_ms":6000.0,"total_ms":6000},"rates":{"capture":0.0,"semantic_success":1.0},"span":{"days":0.0,"seconds":0},"wilson":{"lower_bound":0.0,"successes":0,"total":1}}},"content_hidden":true,"counts":{"ambiguous_treatment_completions":7,"bridge_starts":652,"candidates":48,"completion_without_candidate":0,"completions":48,"errors":0,"excluded_from_both_completions":40,"interrupted_candidates":0,"invalid_lines":0,"invalid_target_records":0,"lines_seen":664478,"pairing_loss":0,"pending_candidates":0,"target_records":96,"visual_reference_completions":1},"global_gates":{"evidence_valid":true,"observer_errors_zero":true,"pairing_balanced":true},"identifiers_hidden":true,"persistent_input_read_only":true,"production_unchanged":true,"schema":"ocr-direct-ambiguous-local-miss-semantic-grace-gate-v1","status":"insufficient_evidence","thresholds":{"confidence_level":0.95,"grace_ms":6000,"maximum_projected_median_wait_ms":5000,"minimum_capture_rate":0.8,"minimum_capture_wilson_lower_bound":0.65,"minimum_eligible_completions":30,"minimum_semantic_success_rate":0.95,"minimum_span_seconds":604800},"timestamps_hidden":true,"treatment_authorized":false}
~~~

Only seven ambiguous/local-miss completions were eligible. All semantic
continuations eventually succeeded, but only one completed within six seconds;
the projected median wait was the full 6000 ms. The sample-count gate is not
mature, while the observed capture and latency gates are already unfavorable.
A visible semantic grace remains unauthorized.

## Safety and Production Verification

- Both inputs were read-only and aggregate outputs hid content, identifiers and
  exact timestamps.
- Invalid target records, owner errors and anonymous pairing loss were all zero.
- The production service reported active/running, successful main status and
  zero automatic restarts.
- The local health endpoint returned `{"ok":true}`.
- No deployment or rollback action was required because both evaluators are
  observer-only.

## Decision and Remaining Gap

Keep the direct wait at 1200 ms. Do not introduce the projected 1600 ms wait or a
six-second ambiguous semantic grace. The normal direct path is already reliable
for most observed candidates; remaining work should target the small local-miss
tail with an independently frozen local-recognition variable rather than adding
global reply latency.

Evidence record commit: `e5bf1f2`.
