# Phase 24: Local OCR Empty-Stage Attribution Shadow Result

## Status

Implementation, isolated verification and the default-off Shadow's private
production activation are complete. The service restarted cleanly and the
observer is active with zero initial errors. Natural evidence remains immature,
so no later experiment or production OCR behavior change is authorized.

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
- A local-only smoke used an invented in-memory blank image with the installed
  RapidOCR engine. The probe attached successfully, preserved cache identity,
  returned the unchanged `empty/no_text` result and attributed
  `detector_empty`. A process audit hook observed zero network connections,
  filesystem writes and sends.

An initial read-only evaluation of the existing sanitized runtime-stat history
returned `insufficient_evidence` with zero Phase-24 observations. This is the
expected pre-activation result. It selected no experiment and changed no runtime
state.

## Commits and Rollback Points

- Protocol freeze: `ff71093`.
- Protocol anchor: `a289066`.
- Implementation, tests, code-spec and operator documentation: `5e2a831`.
- Initial pre-activation result record: `66f1e33`.
- Production activation and smoke result: `34efd46`.

## Deployment Result

After explicit operator approval, the private deployment configuration enabled
`OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=true` and `qq-bot.service` was restarted.
Post-restart verification established:

- systemd state `active`, successful health response and zero recent error-level
  journal records;
- admin `configured=true`, `active=true`, `content_hidden=true`,
  `identifiers_hidden=true`, `production_result_unchanged=true`;
- zero initial observations and zero observer errors, as expected before new
  natural local-empty traffic;
- a healthy metrics endpoint. The Phase-24 counter has no rendered series before
  its first observation because the dependency-free registry is intentionally
  lazy; unit coverage proves the fixed labels emitted after an observation.

The private `.env` remains untracked and was not added to Git.

## Limitations and Next Gate

The hook is vendor-version-specific, and detector absence is inferred from the
filter boundary not being reached. Compatibility failure therefore remains an
explicit first-class outcome.

Phase 24 implementation and activation are complete. The evaluator remains read
only and currently reports `insufficient_evidence`. No Phase 25 behavior variable
may be selected until natural background evidence reaches all frozen gates:
30 samples, seven days, 0.99 diagnostic availability, 0.70 dominant-stage rate,
0.50 Wilson lower bound, and zero invalid/error evidence.
