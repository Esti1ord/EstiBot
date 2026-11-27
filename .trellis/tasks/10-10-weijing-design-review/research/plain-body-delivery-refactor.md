# Plain-body speech and optional delivery controls

Date: 2026-10-11

## Goal, evidence and scope

Replace the fragile mandatory completion envelope with ordinary answer text and
optional model-selected delivery controls. Preserve the user-approved two actions,
`speak` and `silence`, without adding a waiting state or enabling unsolicited speech.

A second group's production failure returned whitespace on the primary request,
its repair request and the fallback request: respectively 154, 249 and 149 content
characters, with 714, 354 and 365 completion tokens. All finished with `stop`, with
no tool calls. The initial context contained approximately 103 messages and 15,237
input tokens. This is evidence of blank provider output, not timeout or output-token
exhaustion. The mandatory JSON completion protocol competed with existing
plain-answer instructions and conversational history. Removing that protocol
conflict addresses a design weakness; it does not establish the provider's internal
cause or prove that blank responses cannot recur.

The previous implementation is the baseline. This is an engineering refactor of
one speech/delivery transaction, not a controlled single-variable reliability or
latency experiment. Search policy, persona, memory selection, model routing and
the existing model editor remain outside its scope.

## WeiJing reference and adaptation

Reviewed fork revision: `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`.

The reference establishes the trigger's initiator/message once, freezes its history
window, runs a tool conversation ending in plain text, and sends native OneBot
segments. Its quoted-send fallback follows an explicit platform refusal. Its actual
fork uses deterministic triggers and fixed quote/mention behavior; autonomous
silence and independent recipient/quote/mention selection are Esti extensions
requested by the user, not claims about existing upstream functionality.

## Final implementation

- `reply_actions.py`: ordinary text defaults to the current author, with no
  automatic quote or mention. `skip_reply({})` is explicit silence;
  `choose_delivery` independently chooses the addressee, quoted message and
  mentions from group-local handles. Preview shortening only affects the locator
  catalog; it does not limit the answer or remove full conversational text.
- `answer_agent.py`: advertises the two optional controls rather than `finish_turn`.
  Plain JSON is answer data, even if it contains an `action` field. Invalid control
  batches are repaired before retrieval; silence cannot be mixed with retrieval
  or text. Editing and output repairs retain the selected delivery. A metadata-only
  final round can acquire one tool-free wrap-up within the existing time/token
  budget. The unadvertised legacy tool has read-only compatibility support.
- `runtime.py` and `reply_queue.py`: capture and coalesce one group-local history
  snapshot and target directory with the trigger. Prompt history, shared-record
  lookup and the typed conversation frame use that snapshot. Mismatched trigger
  identity is rejected. Pending recalled triggers are cancelled; other recalled
  records and their locator previews are removed from queued snapshots.
- `outbound.py` and runtime delivery: send native reply/at/text segments, retaining
  CQ-looking body text as literal text. An explicit quoted-send refusal gets one
  plain fallback; an uncertain transport failure or timeout does not cause a resend.
  Duplicate keys include the interaction scope so distinct questions may receive
  identical answers. Successful history records describe actual delivery after
  any fallback.
- Admin reports `plain_body_optional_controls`, no forced JSON, snapshot use and
  native segments. Existing receive-to-send traces observe delivery selection,
  fallback, model attempts and completion.

## Boundaries and rollback

Private messages and proactive speech stay disabled. No QQ messages were sent by
the verification scripts and no private production conversation was replayed to a
provider. Real-model fixtures were invented. Ordinary telemetry remains content
safe; the operator's existing local reply-trace viewer is the diagnostic owner.
No credentials, raw chats, runtime identifiers, prompts or source URLs are included
in this document or the review patch. NapCat and login behavior are not changed.

The working tree already contained extensive unrelated changes. No aggregate
commit or blanket staging is performed. The precise pre-turn rollback backup is
`/tmp/esti-speech-refactor-before-89cqnyk9`; a scoped patch against that backup is
generated after validation. Its private environment backup is excluded from the
patch. To roll back, restore only the changed files from that backup, remove the
new mechanism test if appropriate, and restart only `qq-bot.service` when idle.
Do not restore unrelated files or change login automation.

## Verification

Focused and related regressions: **460 passed**, with one existing Starlette
deprecation warning. The selected modules cover the new mechanism, reply actions
and traces, answer tools, inflight handling, admin, model editing, answer
preservation, shared records, evidence attribution, reverse WebSocket runtime,
queues, runtime stats, transcript rendering, naturalness guards, outbound sends,
archives, name triggers and dialogue frames. Compile checks, `git diff --check`
and generated admin JavaScript syntax checks passed.

New tests cover plain JSON, default recipient, explicit silence, same-round body
and delivery, delivery stability through tools/repairs, invalid controls without
retrieval effects, bounded final wrap-up, safe partial answers, absence of forced
response format, literal native segments, explicit refusal versus transport
errors, snapshot/coalescing/recall behavior, scoped duplicates and actual delivery
in subsequent context.

Real configured-provider probes with invented fixtures passed five cases:

| Case | Model rounds | Seconds |
| --- | --- | --- |
| Ordinary answer | 1 | 1.442 |
| Explicit silence | 1 | 1.178 |
| Selected quote and mention | 2 | 4.252 |
| JSON answer data | 1 | 2.648 |
| Long-history follow-up | 1 | 3.400 |

The same invented long-history baseline also passed in one round at 4.103 seconds.
Neither baseline nor new-protocol probes reproduced the production whitespace
failure. These samples do not establish a statistically significant improvement
in speed or reliability. The existing post-generation editor adds its own request;
these timings measure the answer conversation, not full receive-to-send latency.

One additional invented tool-dialogue probe failed its exact execution-sequence
gate: it ran `web_search`, `web_search`, `read_url` in three provider rounds over
4.100 seconds, instead of exactly one search and one read. The script combined
that gate with body/delivery assertions and did not preserve their separate results
or tool arguments; whether the final facts were correct is therefore unknown.
The negative result is retained. Additional searches are valid under autonomous
retrieval, but the original experiment is not retrospectively marked as passing.
Deterministic regressions independently verify delivery surviving successful
retrieval and body repair. No repeat-to-success experiment was performed.

## Deployment and remaining limits

The bridge was restarted after confirming an idle reply queue. Deployment checks
passed: service active, health healthy, OneBot connected and online, zero pending
OneBot calls and event errors at the check, and the new protocol active without
forced JSON. The trace store was enabled with zero errors. NapCat's start time
was unchanged; private and proactive routes remained disabled. The admin viewer
and trace-list endpoints for all four configured groups returned successfully.
Deployment summaries are retained locally as
`/tmp/esti-speech-refactor-deployment.json` and
`/tmp/esti-speech-refactor-viewer-check.json`. The scoped review/rollback patch is
`/tmp/esti-speech-refactor-review.patch`; no commit was made in the dirty workspace.

No synthetic QQ send is part of deployment. Follow-up should inspect natural
traffic for blank outputs, control repairs, real recipient/quote/mention accuracy,
send failures and total latency. Do not infer success rates from zero post-restart
samples. A new behavioral change requires evidence of a remaining failure rather
than adding another mandatory envelope or deterministic answer-length rule.
