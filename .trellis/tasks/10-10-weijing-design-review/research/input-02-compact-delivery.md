# Input optimization 2: compact delivery directory

## Goal and baseline

Remove per-message JSON field repetition without restricting the model's choice
of person, quote or mention. The previous pointer directory still repeated author,
message handle, relationship and history field names for every selectable line.

## Implementation

`Targets.control_catalog` retains every person and message. `format` names array
columns once; people map handles to display name/account, and messages map handles
to author/history pointer. Explicit self/current/quoted fields preserve roles;
only messages not completely visible get an `unshown` preview. Truncated previews
retain a lookup ID. Control schemas and exact-ID resolution are unchanged, so no
new alias parser or guessed-identity layer is introduced.

The native directory legend explains the compact keys. Candidate interpretation
uses the explicit self handle. The full compatibility `catalog` stays unchanged
for existing consumers.

## Validation and measurement

The initial delivery/quota/required-mention/candidate/follow-up suite passed 116
cases. New coverage resolves every selectable message, keeps same-name accounts
distinct, rejects self mentions and proves unseen-source lookup survives.

On the same invented 90-message, 13-person fixture, directory size falls from
8,125 to 3,261 characters (59.9%). Compare the previous pointer directory, not an
inflated raw-body catalogue. This is a character reduction, not measured token or
currency savings.

## Next gate

Monitor recipient/quote/mention selection and actual per-request input. Do not
remove targets or replace exact account bindings to improve the size metric.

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
