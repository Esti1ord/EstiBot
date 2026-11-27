# Input optimization 3: shared prompt rule owners

## Goal and baseline

Stop the transcript compiler and native answer agent from adding overlapping
speech policies. Keep administrator-owned base/group personas unchanged.

## Implementation

`conversation_voice.INTENT_RULE` owns the default current-intent/output-focus rule;
shared voice rules include it once. The transcript owns message reading, account
interpretation and the role-specific speech block. Native answering adds compact
tool/evidence strategy, and adds speech/plain-text blocks only when the compiler
has not supplied them. The independent custom-role branch stays explicit.

Context priority is stable for both required and optional messages. Actual
required/optional participation reminders occur beside the current message rather
than also changing the system prefix. Genuine mentions still require speech;
name/reply candidates still require the model's boolean decision. Evidence failure,
source trust, role cognition and quoted-question continuity retain explicit rules.

## Validation and measurement

Coverage includes all four compilers, independent/default roles, system ownership,
required/optional decisions, bare mentions, quoted question marks, original detail
and editor persona parity. A bounded-context regression initially lost its last
recent turn because the shared context rule grew too large; compacting that same
rule restored the existing fixture. No budget was increased to hide the regression.

On the fixed invented 90-message fixture, default system characters fall from
6,511 to 4,477; custom-role system characters fall from 5,677 to 4,289. Combined
message-content characters, including the directory change, fall from 20,590 to
13,695 for default and 20,107 to 13,951 for custom. These are synthetic character
counts, exclude serialized tool schemas, and do not establish real cache/cost or
answer-quality improvement.

## Next gate

Compare actual same-route traffic for input, cache coverage, editor outcomes and
follow-up accuracy. Do not rewrite the administrator's persona to eliminate the
remaining user-owned repetitions.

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
