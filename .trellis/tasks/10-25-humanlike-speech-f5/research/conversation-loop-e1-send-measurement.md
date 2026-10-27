# E1: account for suppressed sends after rate waiting

Date: 2026-10-27. This is an observability correction, not a speech-policy change.

## Baseline and defect

At baseline `3cd195c`, `send_group_msg_rate_limited` returned immediately when
`before_send` canceled after rate waiting, skipping its performance event.
Consequently the slow canceled branch was absent from this duration measure.
Also, the generic send-success parser accepts the legacy suppression envelope;
it must not make a canceled send appear successful in the new measurement.

## Implementation and unchanged behavior

The same suppression envelope/result now passes through the existing performance
emitter. No platform call or cooldown update occurs. Duration and rate-wait time
are retained; `ok=false` for suppressed sends. `suppressed_before_send` is distinct
from `suppressed_duplicate`, with no raw message or diagnostic reason added.
Only fixed counts/flags/durations and existing metadata are exposed. Queue,
limits, model, decisions and actual send results remain unchanged.

## Validation and rollback

The actual runtime test cancels before send, asserts zero platform calls,
unchanged cooldown, one measurement and correct non-success/non-duplicate flags.
Existing runtime/sending tests remain the regression coverage for normal sends.
This can be reverted independently; do not change a speech flag to roll back
this measurement. It establishes more complete timing, not lower latency.

## Verification, privacy and release boundary

All fixtures for this implementation are invented; model and platform I/O in the
regressions are mocked. The full-tree verification and exact results are recorded
in `conversation-loop-completion-status.md`. These tests establish mechanical
contracts, not naturalness, participation quality or a passed semantic gate.
No real review material has been sent to a provider, no QQ messages were sent,
no service was restarted and no candidate flag was enabled for this phase.
The ordinary groups retain their existing path. No auxiliary model is added.

Implementation baseline is `3cd195c`. See the completion status for the eventual
implementation commits. Candidate rollback is an empty
`CONVERSATION_CANDIDATE_STAGE` (back to B within its existing scope); disabling
`CONVERSATION_CONTROLLER_ENABLED` returns to the prior controller. The existing
view scope, permission/deletion checks and request budgets remain necessary.
Do not overwrite unrelated working-tree changes during rollback. Historical
A1/B/C/C1 failures and user-reviewed development labels remain frozen.
