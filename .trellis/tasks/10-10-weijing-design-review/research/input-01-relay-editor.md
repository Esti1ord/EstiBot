# Input optimization 1: configured-route editor

## Goal and baseline

Restore the existing model-owned pre-send editor after the free-primary switch.
The previous editor rejected every non-official destination before making a
request, despite receiving the correctly resolved free model configuration.

## Implementation

`reply_compression.supports_endpoint` accepts the administrator-selected HTTP(S)
answer destination, including a loopback relay. Reject malformed destinations and
embedded credentials. The admin active flag uses that same predicate. Group
content cannot choose an endpoint. The editor still sees only current question,
accepted draft, immutable persona and selected delivery context, uses no tools,
and makes one request with thinking disabled. Failure keeps the accepted draft.

Native generation now carries its last successful route phase internally. When
the answer used the configured official backup, its editor uses that same backup
in its one request; it does not first retry the failed free primary. No extra
editor fallback or recursive retry was added. Usage and trace phase stay accurate.

## Validation and limitations

The initial editor/voice/thinking suite passed 44 cases. New integration coverage
checks free-primary failure, official answer success, one official editor call,
one send, and correctly labelled usage phases. Endpoint validation, deadlines,
cancellation, malformed results, persona preservation and long necessary content
remain covered.

A live free editor probe failed with an upstream HTTP error; a second diagnostic
attempt received 502. Gateway logs showed upstream 403 and no healthy session,
while health was degraded. This negative result is retained; no proxy restart or
unsupported availability claim was made. The official Flash editor returned a
valid edited response in 1.11 seconds with the critical numeric condition retained.
The diagnostic and official checks use the endpoint-test accounting purpose; the
first failed compression probe used the ordinary compression purpose.

## Next gate

Observe real editor outcomes and added latency after deployment; free-route
success remains dependent on upstream recovery. Do not infer sustained free
availability from configuration readiness.

## Shared verification and rollback

Task-entry source snapshots live in the ignored private directory
`backups/input-optimization-20261017-171511`. No source commit was created over
existing user edits. Restore only this phase's changed blocks from that snapshot,
then restart the bot when no reply or nightly work is in flight. Preserve later
unrelated edits and do not restore an entire old environment.

The shared regression run covers generation, editing, participation, account
binding, tools, source attribution, image/forward continuity, transport and UI.
Mocked replies prove transport/invariant preservation, not human naturalness or
real answer accuracy. No raw group messages were replayed to external services,
no QQ test message was sent, and administrator persona files were not changed.

Final combined regression: 645 passed in 33.94 seconds. The guarded bridge
restart and live online/editor/routing checks passed. See
[input-optimization-rollout.md](input-optimization-rollout.md) for the exact
reproduction command, aggregate measurements and the retained upstream limitation.
