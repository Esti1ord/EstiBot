# Accepted-plan send recovery

Baseline: `815a02f`. Scope: fix the newly reported reply-step failure after the
earlier recipient simplification. No provider routing or generation policy change.

## Evidence and cause

The earlier fix removed duplicate recipient fields in `choose_delivery`, but did
not cover `send_text`. Four later failing traces accepted a valid plan, rejected
the subsequent send, then rejected a repeated plan as already accepted. Seven
retained send attempts all passed the advertised argument schema and contained
nonempty bodies. Their recipient strings contained a serialized copy of the
typed plan recipient instead of a directory key. The directory resolver rejected
that string. The generic recovery instruction then incorrectly requested a new
plan, spending the shared repair on the wrong step. These were local protocol
rejections, not provider transport failures; transport fallback does not apply.

Parsing the retained JSON correctly found no literal Unicode escapes in those
bodies. No body decoding or rewriting is needed. Private chats, identifiers and
arguments are not reproduced here; tests use invented content only.

## Minimal implementation

- `text_sending.delivery_fields` accepts the observed serialized `{kind, ref}`
  shape and extracts its ref before the existing group-local directory lookup.
  Plain strings and omitted recipients retain their existing meaning. No
  guessing, new recipient permission, or general argument repair is added.
- The tool description recommends inheriting the accepted plan by omitting the
  optional recipient. Explicit recipient selection still clears inherited
  quote/mention fields unless the model supplies them independently.
- `rejected_send` distinguishes target/body errors and explains the current
  stage. Once a plan is accepted, recovery never asks to submit it again.
  Unknown exceptions map to a fixed code without reflecting sensitive text.
- `reply_processing` classifies exhausted send-protocol repair as a reply-step
  failure, instead of an unclassified generation failure.

Existing round/time/token bounds, single repair, two-text cap, source revocation,
real-mention obligation, group isolation and truthful transport receipts remain.
The >200-character merged-forward presentation remains in effect. No synthetic
messages were sent to QQ and no additional live model calls were required.

## Verification and rollout

New regressions exercise normal and serialized recipients, whole-group delivery,
quote/mention clearing, invalid/foreign/self targets, malformed/duplicate JSON,
retry with the existing plan, unchanged body text and safe error feedback.
The first run exposed two test-fixture errors: a made-up account key was not in
the runtime directory, and the final session item was not the tool receipt.
After correcting those fixtures, all 54 sending tests passed.

Combined verification passed **207 tests, zero failures/errors/skips** using
`python3 scripts/verify-tests.py --output-dir /tmp/qq-hermes-text-recipient-recovery-20261120`
with `test_text_sending`, `test_reply_actions`, `test_controller_protocol_recovery`,
`test_conversation_controller_runtime`, `test_generation_failure_notices`,
`test_long_reply_forward`, `test_all_group_conversation` and
`test_main_model_finalization` (all under `tests/`, with `.py` suffix).
`git diff --check` passed. Tests mock all model and QQ I/O; they establish protocol behavior,
not natural-language quality or a guarantee against every future model mistake.

Rollback: revert only this fix's scoped implementation commit and restart the
idle bot service; retain unrelated model-route changes and existing group data.

Implementation commit: `3beaa63`. Activated on 2026-11-20 after confirming idle
chat/media queues. The new service invocation was active and online with a
16-second heartbeat age and zero ERROR/Traceback/CRITICAL lines among its 211
startup records. This is startup health evidence; no post-deployment real-chat
success is claimed. Python compilation of all three changed modules passed.
