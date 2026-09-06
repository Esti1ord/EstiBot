# Phase 24: Local OCR Empty-Stage Attribution Shadow Result

## Status

Implementation and isolated verification are complete. Production activation is
pending the separately required approval to change the private deployment
configuration and restart the service. No production behavior or configuration
was changed while that approval remained unavailable.

## Goal and Hypothesis

The phase tests whether existing local OCR `no_text` outcomes can be attributed
to one fixed internal stage without a second inference and without changing the
OCR result, prompt timing, context, participation, generation or sending.

The hypothesis is that same-call observation at RapidOCR's existing score-filter
boundary can distinguish detector absence, recognizer absence, below-threshold
candidates and post-engine sanitizer rejection while preserving the original
vendor return exactly.

## Frozen Baseline and Variable

- Baseline: local RapidOCR runs once with the existing model files, detector
  side, angle classifier, confidence threshold, result bounds and scheduler.
- Sole variable: `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false|true`.
- The observer flag is excluded from OCR cache identity because it cannot alter
  accepted text.
- The phase does not change semantic dispatch, payload, provider, deadline,
  fallback, direct wait, context replacement, participation or language.

## Implementation Result

The implementation adds:

- a fail-open probe owned by `local_ocr.py` that wraps the existing vendor
  filter only when the private flag is enabled;
- fixed result metadata for `detector_empty`, `recognizer_empty`,
  `below_confidence`, `sanitizer_empty` and `diagnostic_unavailable`;
- a focused process-local observer and bounded aggregate;
- a strict content-safe runtime-stat schema, independent Prometheus counter and
  admin summary;
- a read-only cross-restart evaluator over the shared bounded snapshot owner.

The wrapper invokes the original bound filter exactly once with the original
arguments and returns its value unchanged. Per-call diagnostic state resets
inside the existing engine lock. Missing, throwing, malformed or incompatible
diagnostics map to the fixed unavailable outcome and do not change OCR status.

## Privacy, Safety and Rollback

- No OCR text, boxes, coordinates, exact confidence, image identity, chat
  identifier, provider identity, exception detail or input path is emitted.
- Only fixed route/stage enums and booleans enter runtime stats and metrics.
- The evaluator writes nothing and hides exact timestamps and its input path.
- Observer, stat and metric failures are fail-open for the OCR/reply path.
- Rollback is the private flag set to false followed by a normal service
  restart; the tracked default remains false.

## Verification

The committed artifact was checked in an isolated detached worktree so
uncommitted parallel work could not satisfy imports or tests accidentally.

- Python compilation passed for the bridge entry point and all bridge modules.
- The focused cross-layer suite passed: `250 passed`.
- Coverage includes config identity, exact vendor return preservation, all fixed
  stages, hostile diagnostics, concurrent state isolation, empty-only runtime
  emission, observer fail-open behavior, strict stat allowlists, metrics, admin
  state and evaluator gates/privacy.
- The Git index was audited before commit; no episodic-memory, language,
  search, service-name or unrelated report changes were included.

An initial read-only evaluation of the existing sanitized runtime-stat history
returned `insufficient_evidence` with zero Phase-24 observations. This is the
expected pre-activation result. It selected no experiment and changed no runtime
state.

## Commits and Rollback Points

- Protocol freeze: `ff71093`.
- Protocol anchor: `a289066`.
- Implementation, tests, code-spec and operator documentation: `5e2a831`.
- Initial pre-activation result record: `66f1e33`.

## Deployment State

The tracked implementation is ready, but the private flag has not been enabled
and the production service has not been restarted in this result snapshot. The
deployment step requires explicit approval for that concrete private-state
change. Until then, the observer remains inactive and natural evidence cannot
accumulate.

## Limitations and Next Gate

The hook is vendor-version-specific, and detector absence is inferred from the
filter boundary not being reached. Compatibility failure therefore remains an
explicit first-class outcome.

After approved activation, completion of this phase requires service health,
admin and metric verification plus one invented local-only smoke with no
network, persistence or outbound effect. The evaluator must then remain read
only. No Phase 25 behavior variable may be selected until natural background
evidence reaches all frozen gates: 30 samples, seven days, 0.99 diagnostic
availability, 0.70 dominant-stage rate, 0.50 Wilson lower bound, and zero
invalid/error evidence.
