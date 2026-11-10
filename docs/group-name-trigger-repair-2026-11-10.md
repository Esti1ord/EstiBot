# Group-local name trigger repair — 2026-11-10

## Diagnosis and scope

The affected group's latest archived text request contained a typed bot name
prefixed with `@`, but its platform segments contained text only. The production
journal classified that same interaction as `has_at_bot=false`, `route=ignored`,
`reason=not_at_me`; no answering-model call followed. The group persona's name
was absent from the global routing aliases. Earlier actual mentions had received
replies. At inspection, QQ was connected and confirmed online, queues were idle,
and the affected group had no blocked users.

This establishes a pre-model routing omission for the observed request. It does
not establish a provider timeout, intentional model silence, or a failed send.
The last archived group event was at 20:49:20 local time; later attempts not present
in the archive cannot be explained by alias routing from this evidence alone.
Production journals, not shared test-written JSONL logs, were used for diagnosis.
Private identifiers, raw chat and configuration are deliberately excluded here.

## Implementation

Baseline: `b6cc34f`. Add the optional `PROACTIVE_NAME_TRIGGERS_BY_GROUP` map,
using existing group-map parsing and alias normalization. Example with synthetic
identities: `101=Lamp|小灯,202=Echo`. Values supplement the existing global names.
The affected group receives its own persona name in private deployment config.

One group-aware resolver supplies direct-name detection, legacy proactive scoring,
speaker identity and transcript account aliases. This repairs both admission and
the model's view of its own name. It introduces no classifier or model call.
Textual names retain optional participation; platform mentions remain separate.
No proactive switch, model, timeout, moderation policy or persona file changes.

## Verification

- 248 related tests passed: group aliases, name boundaries, proactive helpers and
  compatibility, speech-name handling, identity projection, transcript wiring,
  conversation controller, moderation and reply-to-bot behavior.
- The 12 new regression cases use synthetic traffic and mocked model/QQ I/O:
  environment parsing, case/word boundaries, group isolation, actual mentions,
  prompt identity, full ingress/queue/controller/send, optional silence and blocks.
- Python compilation and `git diff --check` are required before deployment.
- No unsolicited QQ message or paid model probe is used. Mechanical regression
  success does not claim natural-language decision quality or live end-to-end receipt.

## Deployment and rollback

Enable only the affected group's alias; wait for all reply/media/fun jobs to drain,
then restart the existing service and verify health, QQ connection and idle state.
Private configuration/deployment evidence lives under ignored `logs/`.
Remove the new group's map entry and restart to restore previous admission behavior.
The implementation is an isolated commit; existing unrelated workspace edits
remain excluded from it. No archived chat or historical failures are rewritten.
