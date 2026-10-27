# Classified generation-failure notices

## Goal and scope

Replace the single fuel-metaphor failure notification with a short explanation
of the actual error category. The user explicitly resolved account funding and
excluded further billing investigation. This change affects notification text,
not model behavior, budgets, retries, participation or provider routing.

## Baseline and variable

At source baseline `da711b9`, `_failed_direct_generation` retained selected error
labels but final `direct_failure_notice_for_event` replaced every visible failure
with the same text. Existing source/queue work was present and is not part of this
change. The variable is the deterministic mapping from the final failure reason
to the visible explanation.

## Implementation

`reply_processing.py` owns fixed notices, reason normalization and exact notice
recognition. The runtime uses it during failed generation and both final-notice
construction paths. Context capacity, output tokens, rounds, attempts, timeout,
understanding/protocol validation, empty output, response format, connection,
provider/configuration errors, output validation, changed sources and internal
errors have bounded explanations. Unknown labels produce generic text.

The existing quote/@ envelope and platform-error annotation remain. Recognition
includes every current notice plus the historical fuel metaphor, so model echoes
retain the existing bounded repair behavior. Normal explanatory sentences that
merely mention a notice are not exact-notice matches.

## Boundaries and rollback

No provider response, exception body, secret, identifier or group content is
interpolated into the notices. Optional-speech suppression, queueing, send counts,
group separation, history deletion and existing deadlines remain unchanged.
Official text and GPT deep-image routes remain as configured. No balance check,
external model probe or QQ test message was performed.

The implementation commit containing this document is the rollback unit; revert
only its source hunks and restart during an idle queue. Do not restore an entire
dirty runtime file over unrelated changes. Source-only pre-edit copies were used
to isolate the commit from pre-existing working changes.

## Validation

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-failure-notices-tests-2 tests/test_generation_failure_notices.py tests/test_direct_reply_inflight.py tests/test_reply_processing_module.py tests/test_reply_trace.py tests/test_text_transport_http.py tests/test_speech_intent_runtime.py tests/test_speech_opportunity.py tests/test_reply_templates.py
./venv/bin/python -m py_compile qq_hermes_bridge/reply_processing.py qq_hermes_bridge/runtime.py
git diff --check
```

Final targeted result: **172 passed in 30.11 seconds**, no failures. The first
run identified a synthetic sender-ID mismatch in the new test and two obsolete
random-template assertions; these test expectations were corrected before the
successful rerun. Both invocation artifacts are retained in temporary directories.

Tests exercise native failure through final send and annotated history, unknown
detail protection, all current and legacy notice echoes, unchanged repair limits,
queue drain, repeated failures, cross-group independence and optional speech.
No full-suite claim is made for this targeted notification change.

Deployment: confirmed empty reply queues/in-flight workers and inactive nightly
organization, restarted `qq-bot.service`, then verified health and OneBot connection.
Nonsecret model/experiment settings matched the pre-restart snapshot; private and
legacy proactive messaging remain disabled. No synthetic QQ send was used.

## Limitations and follow-up

These notices expose the reason already known at the failing layer. They do not
repair context exhaustion or invalid understanding, and a generic HTTP-status
failure does not claim a specific billing or provider diagnosis. New fixed reason
labels should be added at this owner if future failures require distinct text.
No next experiment or limit increase is introduced by this task.
