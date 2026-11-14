# Group commands migrated to model-selected tools

Date: 2026-11-14. Baseline: `9605765` (text continuation implementation `f7420ef`).
Status: deployed; all-group model action entrypoints enabled.

## Goal and scope

The user requested removal of `/draw`, `/stat` and every other group command
entrypoint, with Esti selecting the corresponding tool from the actual request
and no obligatory extra prose after a tool sends its result. This changes the
entry and completion contract, not the underlying model routes, media pipelines,
permissions, quotas or ordinary participation settings.

A real mention, a name addressed to the bot or an otherwise admitted reply now
enters the existing answer loop. The model may call a function, ask for missing
information, answer normally or remain silent where already permitted. A bare
legacy command no longer bypasses admission or invokes a deterministic action.
Textual legacy notation inside an admitted conversation is ordinary model input;
there is no slash compatibility dispatcher and no new keyword intent classifier.

This applies to all currently eligible groups. The separate two-text `send_text`
pilot retains its existing explicit enrollment. Ordinary proactive speech and
private messages remain disabled. Backend HTTP administration is outside this
chat-command migration and remains available.

## Interfaces and implementation

| Former feature | Model tool | Result owner |
| --- | --- | --- |
| Drawing | `draw` | Existing guarded per-group drawing job |
| Retained image resend | `resend_draw` | Same requester/group/epoch retained pixels, explicit resend flag |
| Voice | `speak` | Existing per-group voice job, unchanged language/voice settings |
| Current status | `stat` | Existing safe status renderer; actual observation data |
| Daily luck | `jrrp` | Existing authenticated-requester daily state/distribution |
| Short local context | `show_context` | Existing current-group local context renderer |
| Daily poster | `daily_report` | Existing archive/report/render job |
| PJSK directory and sticker | `sticker_catalog`, `make_sticker` | Pinned local assets and existing bounded workers |
| Block/unblock | `moderate_user` | Existing bot-operator check and persistent group-local moderation store |
| End without more prose | `finish_reply` | Confirmed output receipt, no additional send |

`action_tools.py` defines schemas, concise guidance and the request-local output
state. Runtime binds tools to the original group, authenticated actor, valid
opaque person directory and source epoch. Sending tools use the same controller
participation boundary as drawing/voice; catalog access is a read. The main
model selects functions directly. No arbitrary admin/configuration, file, shell,
URL or cross-group sending tool is introduced, and subagents gain no new rights.

The live `process_onebot_event` route no longer calls either the ordinary command
dispatch or the early moderation-command bypass. Historical filters and old
low-level parser/dispatch helpers remain for existing consumers and regression
coverage, but are not group ingress entrypoints. User-facing sticker, daily and
image-resend guidance now asks for natural-language requests rather than slash
syntax. Admin state exposes the tool interface and retired command-entry status.

## Delivery, completion and failure behavior

An `Outputs` object holds actual visible receipts independently of the text-send
pilot. Immediate functions return their actual sent ID/body; identical calls
reuse the turn-local result, including an uncertain send, rather than send again.
They check group, actor and source epoch after rate-limit waiting and do not
repopulate cleared context/archive after invalidation during transport.

Background jobs receive only a small shared receipt marker. Existing draw/voice
receipts and report/sticker confirmations/images update it after confirmed
platform delivery. `queued` voice work and `accepted` drawing/report work do not
by themselves satisfy an unanswered mention. A completed tool result or actual
job notice permits `finish_reply`; a read-only catalog result does not. No loop
polls until a human replies or until a background image is finished.

Successful tool output followed by model failure remains successful partial
output; no generic total-failure notice is appended. A tool can still be followed
by useful prose if the model chooses. Ordinary final prose remains available.
The current answer's round, time, token and tool budgets remain in effect.

Moderation schemas are visible only to authenticated bot operators, and the
executor checks authority again. Group-admin role, nickname, forwarded speaker
and model claims confer no authority. Targets must resolve to the current local
person directory; bot/operator accounts remain protected. Group isolation,
persistent block revisions, early blocked-sender rejection and quota exemptions
are unchanged. A blocked account's prior queued requests are not revived by
unblocking it.

Image resend sets `Request.resend=True`; it does not fabricate a command or
regenerate pixels. Existing retention, requester matching, source invalidation
and successful-generation quota accounting remain authoritative. Sticker text
and indices pass the existing validator; no user path/URL becomes a local asset.

## Verification and evidence

Tests use invented traffic, temporary state and mocked model/QQ transports.
Feature tests cover native selection and finish outside the text pilot, no finish
after a read-only result, actual async receipts including voice's `queued`
status, post-output failures, repeated/uncertain sends, operator isolation,
recall, retained-image reuse without generation/charge, and retired command
entrypoints. Existing command-route assertions were migrated to tool execution
while preserving the business/persistence/security assertions.

Focused protocol/runtime run: 101 passed. Additional tool/text/voice/sticker
boundary run: 126 passed. The retained 1585-case run produced **1584 passed and
one failure** in 300.66 seconds. The only failure still asserted the retired
immediate `/context` route; its group-isolation and no-context-echo assertions
were migrated to `show_context`. The follow-up retained context/action suite
then produced **39 passed** in 6.32 seconds. No production source changed after
the large run; the source manifest comparison identified only that test file.
The original nonzero result is retained, not represented as a single green run.
The follow-up artifacts are `/tmp/action-tools-context-final/`.

All changed modules and the probe compile; `git diff --check` passes. This turn
did not repeat unrelated frozen OCR/research suites from the previous task.

The opt-in `scripts/probe-group-action-tools.py` ran once against the configured
primary provider with five invented requests. No QQ messages were sent and no
private chat/history was read. All five checks passed:

| Scenario | Actual selected action | Completion | One observed duration |
| --- | --- | --- | --- |
| Ordinary greeting | No feature tool | Normal final prose | 6.221 s |
| Current status request | `stat` | `finish_reply`, no extra prose | 8.371 s |
| Daily luck request | `jrrp` | `finish_reply`, no extra prose | 11.115 s |
| Drawing request | `draw` | `finish_reply` after simulated visible notice | 13.097 s |
| Daily poster request | `daily_report` | `finish_reply` after simulated visible notice | 8.492 s |

These are single synthetic protocol observations, not a latency benchmark,
proof of human naturalness, live generation success or perfect tool selection.
Artifacts are `/tmp/group-action-tools-live.json` and the retained regression
output directory `/tmp/action-tools-final-verification/`.

## Deployment, rollback and limitations

Implementation commit: `196022e`. Restarted only `qq-bot.service` at
Sat 2026-11-14 18:44:13 CST after confirming all reply, drawing (including retained results),
voice and fun jobs were idle. The subsequent real heartbeat confirmed connected,
online and fresh, with zero event errors. `/health` returned `ok`; the startup
journal contained no traceback/error lines. Both the ordinary test group and the
separate persona group reported action tools enabled, command entrypoints false
and finish-after-output true. The two-text pilot remained enrolled only in its
existing test scope. Private messages and ordinary proactive speech remained off.

NapCat was not restarted or relogged; no QQ test message was sent. No credentials
or runtime configuration changed. Existing unrelated workspace edits, including
the previously deployed watchdog, were preserved and excluded from the commit.
The final source manifest still matched the deployed tree after restart. Health
and scope are confirmed; real conversational quality remains to be observed.

Rollback is the baseline code or reverting the scoped implementation commit and
restarting after active reply/media/command jobs drain. No schema/data migration
is required. Disabling the earlier text-send pilot alone does not restore slash
commands or disable action-result completion.

Normal language interpretation now necessarily costs a model decision; unlike
the retired direct `/stat` route, status requests depend on a functioning primary
or fallback text provider. The existing local HTTP health/admin interfaces remain
independent for operator diagnosis. Observe real tool selection, unnecessary
extra prose, failed/duplicate sends and moderation attribution before broadening
permissions or introducing further background behavior.
