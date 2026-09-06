# Mature Background OCR Confidence Gate Result

## Goal and Scope

Re-evaluate the deployed Phase 16 paired background confidence Shadow with the
Phase 17 cross-restart evaluator after natural evidence had exceeded both the
100-sample and seven-day minimums.

This was a read-only aggregate evaluation. It did not change confidence
thresholds, local or semantic calls, provider routing, context, prompt,
participation, generation or sends.

## Frozen Sources

- Phase 16 implementation: `3966ccf`.
- Phase 17 current implementation checkpoint: `4937239`.
- Control confidence: 0.80.
- Treatment confidence: 0.60.
- Minimum successful treatment-only completions: 100.
- Minimum elapsed span: 604800 seconds.
- Minimum exact/high agreement Wilson lower bound: 0.95.

## Mature Evaluation

Command:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_background_confidence_gate \
  logs/runtime_stats.jsonl
~~~

The evaluator returned exit code 1 with a valid `status=gate_failed` result:

~~~json
{"content_hidden":true,"counts":{"agreement_successes":20,"both_eligible_candidates":108,"both_keep_candidates":569,"bridge_starts":652,"candidates":890,"completion_without_candidate":0,"completions":890,"control_only_candidates":0,"errors":0,"interrupted_candidates":0,"invalid_lines":0,"invalid_target_records":0,"lines_seen":664616,"pairing_loss":0,"pending_candidates":0,"phase16_records":1780,"treatment_only_candidates":213,"treatment_only_semantic_successes":195},"gates":{"control_only_zero":true,"elapsed_span":true,"evidence_valid":true,"observer_errors_zero":true,"pairing_balanced":true,"sample_count":true,"wilson_agreement":false},"identifiers_hidden":true,"passed":false,"persistent_input_read_only":true,"production_unchanged":true,"schema":"ocr-background-confidence-live-gate-v1","span":{"days":40.860382,"seconds":3530337},"status":"gate_failed","thresholds":{"confidence_level":0.95,"minimum_span_seconds":604800,"minimum_successful_treatment_only":100,"minimum_wilson_lower_bound":0.95},"timestamps_hidden":true,"wilson":{"lower_bound":0.067379858285,"successes":20,"total":195}}
~~~

## Interpretation

The evidence is mature and structurally valid:

- 195 treatment-only semantic successes exceeded the 100-sample threshold;
- evidence spanned 40.86 days;
- control-only candidates, owner errors, malformed records and anonymous pairing
  loss were all zero.

Only 20 of 195 treatment-only completions reached the frozen exact/high agreement
proxy. The Wilson lower bound was 0.0674, far below 0.95. Therefore the
0.60-confidence treatment cannot safely suppress semantic OCR. More waiting
cannot repair this result because both sample and elapsed-span gates already
passed.

## Decision, Safety and Rollback

- Reject actual semantic suppression for the Phase 16 0.60-confidence expansion.
- Keep the deployed Shadow observer only as inert historical evidence or disable
  it in a separately reviewed cleanup; it must not return a dispatch decision.
- Preserve semantic exactly-once behavior and the current context replacement
  path.
- No deployment change occurred, so no operational rollback was required.
- The aggregate output contains no content, identifiers, exact timestamps, paths,
  image data, OCR text or provider identity.

## Remaining OCR Gap

The mature direct gate shows 45/48 candidates already captured within 1200 ms,
while the remaining ambiguous semantic path is usually slower than six seconds.
The next useful experiment should target only real direct local `no_text`
outcomes. A default-off, no-reply-effect bounded tile-recovery Shadow can measure
whether a second local input strategy recovers those misses before any production
prompt or wait change is considered.

Evidence record commit: `b17c612`.
