# Input/output repair 05: mention meaning and delivery separation

## Goal and baseline

On 2026-10-21 the user reported that ordinary self notifications became a topic
in answers and that mentions embedded in sentences could be interpreted as
requests to send outgoing notifications. The baseline is deployed input/output
phase 04, with main-model finalization, source-event history, continuity and
verified quotation pointers. Each answer must remain one QQ message.

Local recent-cache and retained trace inspection confirms a recent answer
copied the self-notification placeholder into the sent body. Earlier retained
answers also narrated being summoned or treated an unrelated phrase as a name.
The corresponding native model input duplicated the notification in its body,
legacy extra-mention header and required-response reminder. No newer retained
complete trace isolated the second reported semantic error; source inspection
and invented fixtures establish that input defect without claiming a reproduced
live-model judgment. No raw chat text, identifiers or prompt payload is copied
into this record.

## Diagnosis and variable

The current source string substitutes a first-person self placeholder for real
QQ mentions. Later prompt assembly tries numeric @ replacements in already
rendered text. Real display-name mentions can miss that replacement, while a
handwritten numeric token can be incorrectly changed if its account is also in
the actual mention list. The repeated notification header further emphasizes
the platform event instead of the user's content. Account rosters also ignored
received at-segment names when the member was absent from recent author rows.

This phase's variable is incoming mention representation and its meaning rule.
It does not classify topics or infer grammatical roles in code. Models still
interpret the sentence and independently choose whether/whom to notify.
Participation gates, delivery schemas/validation, group permissions, personas,
routes, tool budgets and one-message output remain fixed. Properly decoding
existing valid CQ self mentions can restore their intended mandatory trigger;
it does not change what a real self mention means in the participation policy.

## Implementation

- `speaker_identity.prompt_message_text` projects only actual outer at-segments
  into neutral account references, in their original order and position. Labels
  use the existing stable group account namespace. Roster names can come from
  those received segments when no author name is known. Self identity always
  overrides a misleading display name.
- `runtime.build_prompt` uses that source projection before clipping, only when
  the supplied current input equals its platform rendering. Preserve explicit
  caller overrides and coalesced inputs when different; do not overwrite them
  with another message. Remove the numeric @ regex replacement entirely.
- Account-context mention metadata is an ordered, deduplicated label array.
  Transcript current-task rendering omits the redundant legacy extra-@ header;
  other compilers keep default behavior. After the content boundary all body
  lines remain intact, including lines that resemble metadata headers.
- `speaker_identity.MENTION_RULE`, included in transcript account policy, treats
  a normal self notification as an invitation to respond to content, permits
  genuine discussion of names/notifications, and separates sentence references
  from outgoing notification requests. The required-response reminder preserves
  mandatory speech while avoiding an invitation to narrate being summoned.
- A new CQ fixture exposed an additional parser mismatch: the old outer-ID
  regex missed valid CQ mentions with display fields or reordered parameters.
  `onebot.mentioned_account_ids` now uses the existing segment decoder shared
  with source projection. It accepts arrays, single segments and CQ strings,
  tolerates malformed segment data, and never walks nested records or decodes
  CQ-looking text inside an already-parsed text segment as a real mention.

No original event, archive/cache row or administrator persona file is rewritten.
Historical records retain their original text. Shared-record internals keep
their existing attribution and cannot become outer participation signals.
No new store, classifier, provider lookup, model round, output rewrite or automatic
notification is introduced. Validated `choose_delivery.mentions` remains usable
for explicit requests and model-selected reminders.

## Verification

Initial existing-path compatibility: **122 passed in 6.01 seconds**. The expanded
mention fixtures initially exposed two CQ-field parsing failures, fixed through
the shared decoder rather than changing the fixture. The following focused
combined run passed 170 tests with two legacy global-profile failures.

An isolated process loaded phase-entry versions of runtime, identity, parser,
delivery and prompt modules without replacing production files. Both legacy
failures reproduced: **2 failed in 0.74 seconds** in
`tests/test_at_name_resolution.py`. They assume global people-file profile
admission under the old default social compiler. They were not repaired by
changing unrelated group data policies. Final scoped regression explicitly
deselects these two baseline assertions: **645 passed, 2 deselected in 36.86
seconds**. This is not an entirely green repository claim.

The 21 new cases cover default/custom roles, native arrays and CQ, original
position, same-name distinct accounts, plain numeric/name tokens, exact source
preservation, explicit overrides, metadata-like body lines, all-member mentions,
nested records, malformed data and mandatory empty-message self mentions.
Actual native runtime integration, using mocked completion/QQ send, verifies
one model request and one QQ message for both ordinary subject mentions and an
explicit model notification choice. No received mention is copied automatically
to outgoing delivery. The explicit selection still emits a real at-segment.

Reproduce the focused checks:

```bash
./venv/bin/python -m pytest -q tests/test_mention_meaning.py \
  tests/test_account_identity.py tests/test_transcript_prompt.py \
  tests/test_name_participation.py tests/test_required_at_reply.py \
  tests/test_quote_input_projection.py tests/test_shared_messages_runtime.py \
  tests/test_social_prompt_compiler.py tests/test_shared_messages.py
```

Expanded regression is the phase-04 583-test file list plus
`test_mention_meaning.py`, `test_shared_messages.py`,
`test_shared_messages_runtime.py`, `test_handlers_module.py` and
`test_at_name_resolution.py`, with both tests from the latter explicitly
`--deselect`ed by their full node IDs. No other phase-04 deselection is needed.

## Boundaries, rollback and limits

Tests use invented data, temporary persistence and mocked external operations.
No paid probe, synthetic QQ post or external replay of private chat was used.
Keep group separation, effective deletion, credentials/SSRF protection and all
existing private/proactive and spending/time controls. Raw local history and
daily derived fact organization remain separate.

Snapshot originals and SHA-256 manifest:
`backups/mention-semantics-20261021-200914/`. No commit is created in the existing
dirty worktree. Roll back only this phase's source/spec/test/doc blocks and its
new test; preserve phase-04 and unrelated user edits. No storage migration.

Mocked tests establish input fidelity and independent send controls, not that a
cloud model will always understand a sentence or never mention a notification.
Observe natural answers after deployment, especially mentions used as subjects
or objects and empty self invitations. Caller-transformed/coalesced bodies are
preserved rather than heuristically reconstructed from source segments. Do not
add sentence classifiers, lexical vetoes or a mandatory editing request based
solely on synthetic test success.

## Deployment

Backup hashes, changed Python syntax and scoped whitespace checks passed. The
fresh idle gate confirmed zero queued/active/inflight replies and RPCs, with
daily organization inactive. Only `qq-bot.service` restarted at **20:18:33
Asia/Shanghai on 2026-10-21**. At **20:19:01**, health was `ok`, QQ was
connected/online/confirmed with a **2.97-second-old heartbeat**, and all pending
counts plus event/trace errors were zero. Model routes, native answering,
delivery, text format, optional editing and limit configurations compared equal
before/after. NapCat and the model proxy were not restarted.

This verifies startup/connectivity and deployment configuration, not natural
model judgments. Observe new natural mentions and their replies at this
checkpoint before introducing another independent variable.
