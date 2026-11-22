# Model-owned group feature tools

## Media admission notices (2026-11-22)

`action_tools.submit_media(event, args, *, name, epoch, outputs, submit, send_notice)`
shares the existing draw/speak admission owner and guarded runtime notice sender.
Accepted/queued jobs keep their existing asynchronous `ExternalReceipt` marker.
Busy/unavailable admission sends the returned status message once through
`send_action_tool_result`; the original admission status stays unchanged and a
separate `notification` receipt reports sent/not_sent/delivery_unknown. Duplicate
and invalid-argument responses do not create another notice. This adds neither a
queue nor a model validation step. Existing feature, sender, group and epoch
checks remain at the runtime/transport boundaries.

Only a marker containing a confirmed message ID counts as visible output.
Advertise `finish_reply` after output exists; if a background receipt arrives
during a model request, execution may accept that known completion control
against the now-confirmed receipt. Pending or uncertain delivery cannot finish.
The evaluator uses this same admission helper with a simulated sender, excludes
empty pending markers from visible output, and preserves the original cases and
scoring rules. Tests: `test_media_admission_notice.py`, `test_action_tools.py`,
`test_text_sending.py`, `test_glm_chat_eval.py` and media queue tests.

## 1. Scope / Trigger

Group chat commands are replaced by model-selected tools in the admitted answer
conversation, except user-restored daily luck (2026-11-15), status and
group moderation (2026-11-17).
`process_onebot_event` accepts the original exact normalized `jrrp`/`jrro`
matcher after group/access/dedup checks, reuses `build_jrrp_reply` and immediate
sending, and returns without model admission. Its native `jrrp` tool remains
available with the same daily state. Exact normalized `/stat`/`stat` uses the
same immediate-command owner without model admission. `/屏蔽` and `/取消屏蔽`
with real platform mentions use `process_moderation_command` after group and
blocked-sender checks, before ordinary ingress deduplication (the command owner
performs its own deduplication). Only bot operators may mutate group-local blocks.
The general command selector remains disconnected; draw, voice, context and fun
commands are not restored. Model tools coexist with these explicit commands. Real mentions, name/address
interpretation, reply admission, private-message denial and proactive switches
remain unchanged. Other bare legacy commands create no special invitation.

This contract supersedes the command-entry sections of the draw, voice, fun,
moderation and text-sending specs. Existing parsing/dispatch helpers retained for
historical filters and low-level consumers are not live group ingress routes.
HTTP administration, health and metrics endpoints are not chat commands.

## 2. Signatures

| Native tool | Parameters | Effect |
| --- | --- | --- |
| `stat` | none | Send the current safe model/function status report |
| `jrrp` | none | Use the authenticated requester's existing daily luck owner and send its result |
| `show_context` | none | Send the existing short current-group context view |
| `draw` / `speak` | Existing schemas | Existing independent background media owners |
| `resend_draw` | none | Explicitly resend retained pixels for this requester/group without new generation/charge |
| `wordcloud` | optional `period=today|yesterday|last_7_days` | Local current-group word-frequency PNG; tool only, no drawing quota |
| `daily_report` | optional `day` (YYYY-MM-DD) | Existing background report for this group |
| `sticker_catalog` | optional integer `character` | Read-only role directory or named action directory, returned only to the model |
| `make_sticker` | integer `character`, optional integer `action`, optional `text` | Existing local sheet/preview/caption renderer and queue |
| `moderate_user` | `action=block|unblock`, `person` token | Host-authorized group-local moderation and confirmation |
| `set_proactive_threshold` | integer `threshold=0..100` | Operator-requested current-group observation threshold, durable immediate update and confirmation |
| `finish_reply` | none | End after confirmed visible output, without additional prose |

Host entry: `execute_group_action_tool(event, name, args, *, targets, outputs,
epoch) -> str` returns JSON. `send_action_tool_result` binds transport/context to
that event. `action_tools.Outputs` holds request-local receipts and idempotency.

## 3. Contracts

- Tools use existing native/reply-action prerequisites and feature switches;
  no new slash-compatibility mode or semantic keyword router is introduced.
- The current group and requester come from the authenticated event. Tool
  arguments cannot supply a group/user ID, model, endpoint, credential or path.
- Only bot operators see `moderate_user`; execution rechecks `bot_admin(event)`.
  Resolve targets through this request's `Targets.people`, protect bot/operator
  accounts, preserve the existing durable store/revisions and early blocked exit.
  QQ owner/admin roles and quoted speakers do not confer bot authority.
- `set_proactive_threshold` uses the same operator-only schema and execution
  checks. Only the threshold is model-selected; use the event's group and the
  existing group storage root. See the atmosphere observer spec for persistence,
  live reads and stat formatting. The tool does not toggle proactive switches.
- Sending tools are standalone, subject to the existing participation and shared
  budget rules. Catalog reads are ordinary reads and may invalidate an old plan.
  No action tools are added to subagent read permissions.
- Immediate result sends require actual success and a message ID, use rate
  limiting/deduplication, and recheck group/access/epoch after rate waits. Source
  invalidation during transport must not repopulate archive/context. Identical
  immediate calls reuse their turn-local result, including delivery uncertainty.
- Async outputs share only an `ExternalReceipt` marker with their originating
  answer. Drawing, voice, reports and stickers retain their own delivery owners.
  Voice admission is `queued`; drawing/fun admission is `accepted`. Neither alone
  proves delivery. Actual confirmations, results and error notices can satisfy
  the original reply obligation; read-only data returned to the model cannot.
  The outer text-delivery owner shares this marker even when view-budget fallback
  disables the inner controller. Projection fallback must not turn a confirmed
  voice/draw/report/sticker/wordcloud output into a later empty-reply error.
- `finish_reply` is available in all eligible groups after action activity but
  succeeds only with a confirmed visible output. Later model failure after such
  output must not create a generic total-failure notice. It does not expand
  `send_text`: all admitted groups share the existing two-text cap.
- Resend uses `Request.resend=True`, never a forged `/draw` message. Retained
  pixels still require same group, requester, epoch and ten-minute lifetime.
- Status reads existing observations, not a new provider probe. If all text
  providers are unavailable, conversational tool selection is unavailable too;
  existing local HTTP admin/status endpoints remain independent.

### Last successful capability models (2026-11-21)

Both `/stat` and native `stat` use `build_stat_command_reply` and
`model_usage.last_successful_models(known_routes)`. The public card lists three model roles: text, vision and image generation,
with each selected successful call's duration. It also shows current-group
feature switches and the recent primary-failure-to-fallback percentage.
Each is the last retained `outcome=ok, response_state=valid` call for that
capability across the bot, with timestamp/rowid ordering. A successful fallback
appears as the corresponding capability, not a separate backup row. Later
failures/cancellations do not replace it. Text excludes refinement, summaries,
workers and probes; vision includes OCR and deep visual calls. This reports
successful provider responses, not a guarantee of final QQ delivery.

Successful relevant ledger rows retain a sanitized `model_name` only in SQLite;
passive events keep their prior allowlist. Names survive route changes/restarts.
Old hash-only rows resolve through current route labels, or report an unknown
historical name; never substitute a configured model without a matching success.
Missing successes show 暂无成功记录; unreadable data shows 记录暂不可读.
The existing off-loop two-second bounded reader remains. No live probes or
separate backup rows are added. Durations are from the same successful row as
the displayed model, never a later failed call. Missing durations are omitted.
The switches remain networking, vision, voice and drawing. Admin route health
and availability reporting are unchanged.

Tests cover command/tool equality, all groups, private exclusion, no model
calls, safe labels, last-success selection, same-time fallback ordering,
auxiliary/invalid-response exclusion, legacy hashes and restart persistence.

### Recent primary-failure fallback percentage (updated 2026-11-21)

Both stat entrances call `stat_command.recent_chat_fallbacks(path)` inside the
existing bounded off-loop read. Read active and dated/rotated runtime-stat JSONL,
deduplicate native direct_reply_agent model_call events by interaction_id, and
select the 100 requests with the latest observed calls across all groups.
Count a request once only if it records a primary ok=false call followed by an
actual fallback-phase call. Backup failure still counts as a switch. Primary
failure without backup, or cooldown-only backup with no primary failure in that
request, does not count. Multiple rounds and multiple backups share one slot.
Auxiliary/worker/draw/vision calls and missing request identities are excluded.

Show the percentage rounded to an integer and the actual sample count below
100. No usable records show 暂无数据 rather than 0%. The denominator is native
chat requests, not all ambient group messages, provider rounds or commands.
In-flight requests reflect only observed attempts. No new ledger or paid probe.
Tests cover rotations, deduplication, ordering, last-100 selection, fallback-only
and primary-only calls, failed backups, empty/partial samples and both entrances.

## 4. Validation & Error Matrix

| Condition | Result |
| --- | --- |
| Unknown fields, invalid types, unknown local target | No side effect; invalid argument/target receipt |
| Non-operator moderation | No exposed schema; host returns forbidden if invoked anyway |
| Disabled group feature / source changed | Unavailable; no new work/send |
| Busy, duplicate or cooldown | Existing owner status; no waiting slot or false success |
| Confirmed immediate send | `sent`, actual ID/text, one context entry |
| Unknown immediate delivery | `delivery_unknown`; cached, no blind retry |
| Accepted job without visible output | Finish rejected; no invented completion |
| Tool output followed by finish | One aggregate completed request; no extra message |
| Legacy command without admission | Ordinary ignored message, not immediate execution |

## 5. Good / Base / Bad Cases

Good: a group member asks for current status; model calls `stat`, observes its
sent receipt and calls `finish_reply`. Base: an ordinary greeting still yields
one normal answer without a feature call. Bad: fabricate a slash command/event,
let the model choose a destination group, or treat queued media as already heard.

## 6. Tests Required

`test_action_tools.py` exercises main-loop selection, non-pilot finish, genuine
mention obligation, async receipts, post-output failure, idempotency, operator
scope, source invalidation, catalog/no-output behavior, explicit resend and
retired command ingress. Keep all existing owner-level quota, review, persistence,
font/layout, source guard and transport regressions. Provider probe
`scripts/evaluate-glm-chat.py` supersedes the retired group-action probe with
dense invented histories, actual GLM choices, local tool receipts and separate
semantic review. Existing action-owner regressions remain mandatory.

## 7. Wrong vs Correct

Wrong: change an incoming message into `/draw ...` and call the old command
handler, or expose an arbitrary admin mutation tool and trust model permission.
Correct: pass typed arguments to existing owners, bind authenticated group/actor
and source lifetime in the host, then finish based on actual send receipts.
