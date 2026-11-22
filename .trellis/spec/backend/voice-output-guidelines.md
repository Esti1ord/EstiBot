# Optional GPU voice output

## Audio duration and diagnostics (2026-11-22)

The shared `voice_output.MAX_AUDIO_SECONDS` is 60; `MAX_AUDIO_BYTES` is 16 MiB
so a full mono 16-bit 60-second WAV fits even at the supported 96 kHz maximum.
The engine's cumulative PCM check, service WAV validation and bridge client all
use these limits. Duration includes leading silence and all spans; do not crop.
Keep the existing concise speech guidance and synthesis request timeout.
Prompt/control descriptions interpolate the shared duration constant.

Engine `voice:duration` and `voice:size` become fixed `duration` and `size`
statuses. Other exceptions remain `failed`; never forward exception text.
The client preserves known `size|duration|format|failed` error statuses from the
local 413/502 JSON response; unknown/malformed errors retain `unavailable`.
This lets existing voice_synthesis records distinguish bounds from engine errors.
The earlier generic `unavailable` records cannot establish the historical cause.

Tests cover 30+ and 45-second acceptance, the 60-second inclusive boundary,
oversized duration, engine span aggregation/lead-in, supported sample rates,
and engine → local HTTP → client fixed-error propagation. Both bot and voice
service must restart to apply the shared constants; do not change only one side.

## Ambient speech language (2026-11-22)

For unified proactive entries (`event._atmosphere_entry == "ambient"`), expose
`speak.language` with enum `["zh"]` and describe Chinese-only speech. Runtime
validates submissions against that same request-local schema before queueing.
`answer_agent.speak_tool(chinese_only=True)` copies the existing schema; it must
not mutate the global bilingual tool or another concurrent request's options.
Omitted language remains Chinese. Do not relabel Japanese text as Chinese or add
a translation/provider round. Invalid Japanese submissions do not create jobs.

Real @, name and reply-to-bot entries retain `["zh", "ja"]`; user-requested
Japanese and its translation behavior are unchanged. Text output, participation,
thresholds, persona, queueing, synthesis parameters and receipts are unchanged.
The existing model chooses whether to use voice at all.

`test_speak_tool.py` covers actual main-model schema and job wiring for ordinary
and ambient entries, host rejection of proactive Japanese, Chinese default,
unchanged invitation Japanese and absence of global schema mutation. Retain
voice-output, all-group and unified-admission regressions.

> 2026-11-14: Group-chat command entrypoints are retired. See
> [Action Tools](./action-tools-guidelines.md) for the current model-selected
> interface and all-group confirmed-output completion; underlying owners remain.

## 1. Scope

Speech defaults to Chinese (`zh`); a current request can explicitly select
Japanese (`ja`). Japanese speech includes a Chinese translation, while Chinese
speech sends audio without duplicating its transcript as text. Ordinary answer
text is not automatically read aloud. Both /speak and the main model's speak tool
are supported, including the conversation-view/controller group.

`voice_output.py` owns the local TTS client; `voice_service.py` owns one GPT-SoVITS
GPU worker. `VOICE_OUTPUT_ALL_GROUPS=true` enables all admitted groups under the
existing master switch; false retains explicit group enrollment. Group admission
is independent, one speech job per group with no same-group waiting slot. Only
GPU transport is serialized across groups. Private/proactive switches do not change.

**Current contract:** section 13 supersedes older Japanese-only, legacy-only and
global running-plus-waiting descriptions retained below as historical context.

## 2. Signatures

- `Settings.from_env(env)`, `Settings.active(group_id)`
- `Script = tuple[tuple[str, str], ...]`, ordered `(language, text)` spans
- `parse_script(wire_list)`, `script_payload(script)`, `script_text(script)`
- `Client.synthesize(script) -> Audio(status, data, duration)`
- `Targets.control_schemas(..., voice_enabled=False)`
- `Targets.resolve_control(..., voice_enabled=False)`
- `Delivery.output_mode`: `text` by default, or `voice`
- `Delivery.voice_script`: immutable spans, required for voice output
- `Delivery.voice_translation`: complete Chinese translation, required for Japanese spans
- Local service: `POST /tts` with exactly `{"segments": [{"language":"ja","text":"こんにちは。"}]}`, WAV response;
  `GET /health` returns readiness/busy flags without model inference.
- `ChatArchive.archive_outbound(..., synthesis_text="")` accepts a trusted local
  transcript only for a record-only outgoing message with a message ID.

## 3. Contracts

`VOICE_OUTPUT_ENABLED=false`, `VOICE_OUTPUT_ALL_GROUPS=false`, `VOICE_OUTPUT_GROUP_IDS`, `VOICE_OUTPUT_URL` and
`VOICE_OUTPUT_TIMEOUT_SECONDS=30` are the only bridge settings. The URL must be
literal HTTP loopback, without credentials/path/query/fragment; invalid settings
disable the capability. No automatic CPU or external-provider fallback exists.

Expose output_mode, voice_script and the request-local policy only for internally
marked /speak requests in enrolled legacy groups. Ordinary messages retain text
behavior even when they mention voice. The controller route remains excluded.
The command binds the requester; model-selected quote/@ delivery is not allowed.

The same answer conversation produces ordinary text plus a separate voice_script
in choose_delivery. A model may set/revise that script after its participation
decision without changing the frozen addressee, quote or mentions. No separate
classifier or mandatory second generation call. Script spans have exact keys
language/text and language ja only. Reject zh spans, including mixed zh/ja scripts. Reject other alphabetic scripts, empty
spans and excess total length; the model owns transliteration, not a regex rewrite.

When voice is eligible, the concatenated script becomes the actual reply candidate
and passes the existing output guard, finalization and consistency review. Guard
rejection preserves the independently accepted written reply and disables voice.
If later editing/prefixing/consistency repair changes the candidate, send its
accepted text rather than synthesize stale spans. Synthesis/platform failure falls
back to the accepted script's text. History contains the actual sent/spoken body,
not an unsent written draft. A truncated answer cannot select voice.

Synthesize the accepted script outside the group send lock. Recheck source
epoch, recall, group access and enrollment under the existing send guard. All
delivery goes through the existing rate-limited owner. Send one record segment
with base64 bytes; do not introduce a media server or second message consumer.

Limits are 32 spans and 4000 total input characters, 16 MiB PCM WAV, mono 16-bit, 8–96 kHz,
and 60 seconds including leading silence. Bounds cause complete text fallback, never silent cropping.
Service concurrency is one. Shield the actual worker from request cancellation
and hold the slot until it completes; release the task's retained audio afterward.
The worker uses all_ja per span, concatenates PCM in order and enforces
combined byte/duration bounds. One script owns the slot until all spans complete.
The old text-only /tts payload and non-ja language tags are rejected.
The answering model writes natural Japanese even for Chinese questions; ordinary
written reply language is unchanged. Keep valid Japanese kanji: Unicode blocks
cannot distinguish Chinese prose from Japanese kanji. Semantic language choice
belongs to the model policy, not an extra classifier or a kana-presence heuristic.

Local engine settings own pacing: speed_factor defaults to 0.85 (0.5..2.0),
leading_silence_seconds to 0.3 (0..2.0). Do not expose them as model/request
controls. Pass speed_factor to upstream inference for every script span;
prepend zero PCM frames only once, at the utterance start. Include those bytes
and frames in the existing combined size/duration limits. Original pacing is
1.0/0.0. Tests verify exact silence and absence of repeated prefixes across spans.

`output_gain_db` is local-only (default 16, range 0..24). `amplify_pcm` applies gain
after all spans are joined, with a smoothed -1 dBFS sample-peak limiter using the
actual sample rate. Forward 80 ms recovery and backward 5 ms anticipatory attack
only lower the per-sample permitted gain. A transient must not reduce gain for
the whole utterance. Zero gain is a byte-identical bypass. Preserve zeros and
duration; do not normalize each chunk separately or hard-clip int16 output.
Measured RMS gain can be below configured gain, and limiting can alter timbre.
This is gain adjustment, not denoising. Test quiet gain, loud peak caps, smooth
attack/recovery, silence and bypass. Perceptual improvement requires listening.

`ARCHIVE_TRANSCRIPT` is a request-local ContextVar carrying group and synthesis
input only while sending voice. Reset it in finally and clear before text fallback.
The central send owner rejects missing voice message receipts before archiving.
Record archive rows retain actual segment type and a labelled synthesis input,
not an asserted speech-recognition transcript. Existing deletion owns these rows.

Dedup includes a bounded audio digest, never an empty text projection or raw
base64. `reply_trace.Store._clean` removes record payloads before serialization.
No audio or reference transcript goes into ordinary logs, feedback or memory.

## 4. Errors

| Condition | Outcome |
|---|---|
| Busy, timeout, bad WAV, excessive size/duration | Send complete text once |
| Final accepted body differs from script | Send accepted text, no stale-script synthesis |
| Non-ja language tag or invalid script at service boundary | HTTP 400 before inference |
| Explicit OneBot rejection | Text fallback once through the same guards |
| Transport error or missing voice message receipt | No automatic replacement send |
| Recall, deletion or enrollment removed while synthesizing | Suppress send |
| GPU unavailable | Speech service cannot start; no silent CPU use |
| HTTP request cancelled while GPU still works | Keep service busy until work ends |

## 5. Cases

Good: an enrolled explicit request selects voice, receives one playable record,
and keeps synthesis input bound to its group/message ID. Base: disabled or other
group uses the original text path. Bad: accept an old zh/ja mixed script or strip
kanji to enforce Japanese. Bad: synthesize from raw history, bypass the
send guard, expose model/file switches to the answering model, or retry an
ambiguous send.

## 6. Tests

`tests/test_voice_output.py` covers schema gating, group/controller exclusion,
audio bounds, client timeout, cancellation/single-flight, rejected versus uncertain
sends, missing receipts, recall/disable races, digest keys, trace redaction and
archive text. Regressions include reply actions, answer agent, outbound, archive,
reply queue, trace, conversation controller and history query.

Mocked tests do not establish GPU quality, latency or QQ playback. Require a local
CUDA synthesis/listening checkpoint, followed by the user-designated private
playback probe. The operator subsequently authorized the explicit command rollout
described in section 10; the earlier private-only rollout restriction is superseded.

## 7. Wrong versus correct

Wrong: release a semaphore as soon as an HTTP client disconnects while a thread
continues GPU inference; the next request can overlap it. Correct: the service
owns the shielded worker task and releases the slot only on its completion.

Wrong: archive only `[语音]` or store the full base64 wire payload. Correct: keep
the existing group/message-bound row with labelled synthesis text and record type,
while omitting binary media and media locations.

## 8. Manual private playback probe

`voice_private_smoke.Probe` and `/voice/private-smoke` reuse the existing reverse
WebSocket. GET returns readiness only; POST `/{send|recall}/{short|numbers|japanese|zh_ja}`
operates only on fixed local smoke WAVs and one locally configured recipient.
Both routes require a loopback caller and a nonempty existing OneBot bearer token.
Missing `.runtime/private-smoke.json` disables sending. Do not enable general
private replies or group voice to exercise this probe.

Persist an exclusive mode-0600 per-sample marker before dispatch; never resend
automatically after uncertain delivery, rejection, cancellation or restart.
Store only state, recipient and successful message ID, not audio, token or text.
Recall uses only that saved message ID and checks the current recipient binding.
Good: status, explicit sample send, human playback, explicit recall. Bad: arbitrary
recipient/action/path parameters, health checks that send, or deleting an uncertain
marker to retry without checking delivery. Tests cover auth/scope, durable duplicate
suppression, cancellation and recall ownership. This probe does not validate the
group answering model, source recall races or archive integration end to end.

The legacy zh_ja slot is retained for old receipt recall only; smoke generation
now produces Japanese scripts in short/numbers/japanese, with --long writing
japanese.wav. Remove old bilingual WAVs from active sample storage and preserve
their receipts. Never infer a WAV language from its filename.

## 9. Actual engine initialization

Engine import alone does not prove inference readiness. GPU resampling needs
resampy, and automatic language segmentation needs the fixed fastText model in
the upstream-selected pretrained_models/fast_langdetect directory. NLTK rejects
group/world-writable data directories; fix local resource permissions rather than
disable that check. Discarded diagnostic streams must explicitly use UTF-8 so
Chinese upstream print calls survive locale changes during Japanese preprocessing.
Cover that behavior with an ASCII-default regression and verify actual synthesis.

## 10. Explicit /speak command (current deployment contract)

### Scope and signatures
`handlers.command_action_for_text` recognizes /speak and /speak followed by
whitespace and content (case-insensitive command, preserved argument). No @ is
required. Embedded occurrences, /speaker and plain speak are not commands.
`speak_command.command_content(text)` returns None for noncommands, an empty
string for bare commands, or the preserved content for a focused request.
Private messages retain the existing precheck rejection.

`speak_command.Queue.submit(event, epoch, run, failed)` returns queued, duplicate,
busy or unavailable. One global worker owns generation through send completion,
with at most one additional waiting request. HTTP event handlers return promptly
for admitted work. `invalidate(group_id)` removes waiting work and invalidates
active work; `close()` cancels work during shutdown without later sends.

### Content and lifecycle contracts
The same existing prompt builder reads only this group's current context/persona.
The existing native answer agent and model routing/fallback generate the separate
Japanese script. /speak is explicit participation, so ordinary invitation/lottery
controls do not run for it. This does not change ordinary-message participation.
The model chooses what to say from current context and the hydrated quote, not
from an operator-written fixed response or a translation of an old answer. No
mandatory second translation model call. Do not claim the command contains audio.

Command processing is bounded to 120 seconds; waiting requests older than 150
seconds expire without generation. Build context when dequeued. Existing source
epoch, enrollment and group-access checks apply before model submission, after
generation/synthesis and again under the actual send lock. Recall invalidates
that group's waiting/active requests. A timed-out client cannot free the speech
server's still-running GPU worker; its existing single-flight guard remains.

Commands bypass normal message learning/OCR/participation paths. Busy/failure
notices are quoted plain text and are not added to conversational context. A
successful record stores only the accepted spoken script and actual message ID
in recent context and archives. Unsent ordinary text is never recorded as sent.
Every successful command now sends the corresponding Chinese translation after
the confirmed Japanese voice receipt, quoting its message ID. The model supplies
`voice_translation` together with `voice_script` in the same turn. A changed
script requires a new translation; unchanged delivery retains the pair, and text
mode clears both. Translation is bounded, nonempty and passes credential/meta
checks before synthesis. Chinese language and semantic fidelity are model
contracts, not extra classifier calls. Neither draft is an independent reply.
Attached command content is the question for targets, prompt and answer/tools;
context supports that question. Bare commands retain autonomous contextual choice.
The model aims for about 20 seconds (usually 60–90 Japanese characters); actual
service and client WAV validation reject >60 seconds, never clip speech.
Both sends share the queue job, source guards and central sender. Reset the
transcript ContextVar before translation. Only confirmed sends enter history
with their own IDs. Missing/failed/uncertain translation receipts do not replay
audio or retry text. Recall before translation suppresses it.

### Errors (command-specific, superseding generic text fallback above)
| Condition | Result |
|---|---|
| One active plus one waiting | Quote incoming /speak and ask to retry later; no model/TTS |
| Group not enrolled | Quoted not-enabled notice; no generation |
| Queue expiry, model/TTS failure, invalid or edited script | Quoted short retry notice |
| Source recalled, group access/enrollment removed | Suppress stale result |
| Explicit record send rejection | One quoted failure notice; no spoken-text fallback |
| Transport uncertainty, timeout during send, missing receipt | No automatic resend or replacement notice |
| Successful record send | Japanese voice followed by corresponding Chinese text; each confirmed message recorded independently |

### Cases and tests
Good: bare /speak admits a contextual Japanese response without @. Base: ordinary
chat still receives its original text flow. Bad: queueing unlimited requests,
using another group's context, restarting a cancelled GPU job, or retrying an
uncertain send. Tests cover exact routing, private exclusion, global FIFO capacity,
expiry, shutdown, recall, source guards, script changes, success/history and
rejected versus uncertain/missing-receipt outcomes. Existing voice/action/answer/
command/archive regressions remain applicable.

### Authorized operator greeting
`POST /voice/group-greeting` is loopback-only and requires the existing nonempty
OneBot bearer token. It accepts no recipient, text or file arguments: local
.runtime/group-greeting.json fixes group_id and must pass current enrollment.
A fixed Japanese SCRIPT is synthesized into .runtime/smoke/greeting.wav during
operator preparation; no runtime filenames are supplied by the caller.
The existing send owner binds its transcript and actual receipt. An exclusive
mode-0600 marker is persisted before dispatch; any attempted marker blocks repeat
sends across restart. No automatic retry and no change to general proactive
speech. Use this only for the operator-authorized rollout greeting. Remove the
local group-greeting configuration after that send to disable the route.

## 11. Required voice completion after retrieval

For `answer_agent.run(..., voice_enabled=True)`, ordinary text is not a complete
/speak answer. Before accepting a terminal body, require a selected voice
Delivery with both voice_script and voice_translation. Missing voice mode or
fields consumes the existing single completion-repair allowance, retains all
successful observations, closes retrieval and asks for choose_delivery using
`voice_output.COMPLETION_REMINDER`. A second incomplete body fails with
voice_delivery_missing rather than returning default text as success.

Keep choose_delivery callable during final/repair requests, including an already
allocated stale-retrieval wrap-up. Do not increase round, token, deadline or
transport budgets or force a named/required tool choice. A missing control on the
last ordinary round does not allocate another round. Existing malformed-control
repair uses the same voice-specific instruction and allowance. Legacy finish_turn
cannot bypass the required paired voice control. Ordinary text requests retain
their default delivery behavior; valid voice completions add no model round.

Tests cover read→plain body→voice repair with retained evidence, explicit text
mode, missing translation, repeated failure, final-round exhaustion, existing
wrap-up control availability and the complete record-then-Chinese send path.


## 12. Main-model speak tool

### Scope / trigger

The user authorized exposing existing voice output alongside draw. In enrolled
legacy groups, the main model may choose speech for a voice request, greeting,
congratulation, reassurance or a short character line. No keyword classifier,
extra script-writing model call or mandatory voice completion is added to ordinary
chat. Existing participation and private/proactive switches still apply.
The conversation-view/controller group remains outside voice enrollment.

### Signatures

- `SPEAK_TOOL`: `speak(text: str, translation: str)`; both required, each at most
  4000 characters. No group, recipient, file or model override arguments.
- `enabled_tools(..., speak=False)` appends only the opt-in tool schema.
- `speak_tool_active(event)` checks existing voice enrollment and group access,
  and excludes internally marked command requests.
- `submit_speak_tool(event, args, *, epoch)` returns JSON admission status.
- `Queue.submit(..., script: Script | None = None, translation: str = "")`;
  `None` means an existing /speak job that must still generate its own script.

### Contracts

The model supplies pure Japanese text and its complete Chinese translation.
The runtime converts text to one `ja` span and applies the existing parsers and
secret/output guards. Recommend roughly 60–90 characters and twenty seconds;
the existing thirty-second audio cap is unchanged. Language fidelity remains a
model contract, with no new classification call.

Tool and command jobs use the **same global queue and process_speak_request**:
one running, one waiting, 120-second execution, 150-second wait expiry. Prepared
tool jobs skip prompt construction/chat generation and enter the shared TTS,
record send, Chinese translation and confirmed-history path. The original event
binds the source/group/initiator; it is not rewritten into a command. Runtime
epoch/access/enrollment checks apply on admission, execution and actual dispatch.

`SEND_TOOLS={draw,speak}` separates admission receipts from read evidence:
receipts never invalidate the accepted understanding/intent/controller plan.
Controller participation restrictions still apply, though voice is not currently
exposed in its runtime enrollment. Neither sending tool is a subagent read tool.
No changes to environment settings or TTS service protocol.

### Validation / errors

| Condition | Result |
|---|---|
| Valid enabled request and capacity | `queued`; background work, not proof of delivery |
| Invalid fields, empty/invalid script or translation | `invalid_arguments`; no job |
| Disabled, private, wrong group, stale epoch or command recursion | `unavailable`; no job |
| Active plus waiting capacity occupied | `busy`; rejected, no additional waiting slot |
| Same source message already submitted | `duplicate`; no second synthesis |
| Recalled / access removed before send | Suppress stale job using existing guards |
| Synthesis failure or definite send rejection | Existing short failure notice |
| Uncertain send or missing receipt | No automatic retry or replacement notice |

Dedup keys are `(group_id, message_id)`, retained ten minutes with at most 1024
entries; currently active/waiting jobs are checked independently of expiry.
Busy submissions also consume their key, preventing a later model round from
silently retrying the same message. This is process-local, not crash persistence.

### Cases and tests

Good: the answering model calls speak with a short Japanese greeting and Chinese
translation, receives queued immediately and gives a short textual acknowledgement.
Base: /speak retains its mandatory paired voice completion and command behavior.
Bad: interpreting queued as delivered, opening voice in other groups, generating
a second script, treating an admission receipt as factual evidence, or exposing
TTS to subagents.

`tests/test_speak_tool.py` covers actual runtime tool discovery/execution,
nonblocking admission, command/tool shared capacity, post-completion dedup,
invalid arguments, private/group/command/proactive exclusions, recall/disable,
record and translation order, actual message IDs/transcript ownership, send
uncertainty and controller plan/participation. Existing command, voice, drawing,
answer, action and controller regressions remain required.

### Wrong vs correct

Wrong: set `voice_enabled=True` for every ordinary reply or start a second full
answer model to write the tool's script. Correct: keep ordinary delivery controls
unchanged; send the validated tool arguments through the existing queue owner.


## 13. All-group bilingual voice and independent group admission

### Scope / trigger

The user authorized voice in all groups, Chinese by default and Japanese on
request, then requested per-group queues matching drawing. This overrides older
language/enrollment/queue restrictions. Existing group access, private/proactive
switches, sender, archive ownership and GPU single flight remain in force.

### Signatures and contracts

- `Settings(..., all_groups=False)` and `VOICE_OUTPUT_ALL_GROUPS=false` retain a
  restricted rollback; true makes `active(group_id)` accept any positive valid
  group ID while `enabled` remains the master switch. Runtime still verifies
  allowed-group and group-access checks.
- `speak(text, language="zh", translation=optional)`: language is zh or ja. Japanese
  requires a complete Chinese translation; Chinese does not. No recipient override.
- `parse_script` accepts spans with text and optional language (default zh), at
  most 32 spans and 4000 total characters. The /speak schema uses the same default.
- `needs_translation(script)` is true for Japanese spans. Paired translation
  validation and completion repair are conditional on that result. Chinese voice
  is a complete answer without translation and sends exactly one record.
- `/speak` retains its dedicated choose_delivery completion even in controller
  groups; ordinary messages there keep the controller and may call speak as a
  side-effect tool. No new conversation protocol is introduced.
- `GroupQueues` binds one `Queue(capacity=1)` to each group; group jobs can prepare
  independently. Tool/command dedup and same-group busy status share one owner.
  A second request in that group returns busy immediately, without a waiting slot.
- `Client.synthesize(script, available=None)` serializes GPU HTTP work using a
  lock. It rechecks availability after acquiring the GPU lock, so recalled jobs
  do not synthesize after waiting. TTS timeout starts at transport; the existing
  120-second job budget bounds model work, resource waiting and delivery overall.
- `/admin/state.voice` exposes enabled, all_groups, busy, active_groups and waiting
  (always zero for group admission). This does not count GPU wait as an extra
  same-group request slot.
- The service maps zh/ja to all_zh/all_ja and warms up in Chinese. Keep existing
  audio/model/reference/gain settings and thirty-second WAV validation.

### Validation / error matrix

| Condition | Outcome |
|---|---|
| No language field | Chinese in tool and script parsing |
| Chinese, no translation | Valid; one record, no redundant text |
| Japanese, missing translation | Invalid/completion repair; no synthesis |
| Other language, malformed/empty script | Invalid; no synthesis |
| Same group busy | Busy; request ignored, key deduplicated |
| Different group busy | Independently admitted; waits only for GPU resource |
| Waiting source recalled or access removed | Suppressed before synthesis/send |
| Global voice disabled, private, disallowed group | Unavailable |
| Client cancelled while server still computing | Server retains its worker slot; no duplicate inference or automatic voice resend |

Existing uncertainty, missing-receipt and translation-send handling remains as
specified in section 10. Dedup is process-local for ten minutes, max 1024 keys per
group; idle group owners can be discarded after their dedup window expires.
Global close cancels all owners; invalidate affects only the specified group.

### Cases, tests and wrong/correct distinction

Good: two groups submit concurrently, both receive queued; GPU synthesis runs
serially and each result goes to its source group. Base: an explicit Japanese
request retains voice plus Chinese translation. Bad: a second same-group request
silently waits, or Chinese is rejected for omitting a needless translation.

`test_voice_all_groups.py` covers scope/kill switch, defaults at API and tool
boundaries, language-specific delivery, actual controller tool and command paths,
independent admission, dedup, recall, shutdown and GPU serialization. Engine
fixtures check both all_zh and all_ja. Retain ordinary answer, draw, admin, /stat,
command, voice and controller regressions.

Wrong: remove only the tool's Japanese wording while parser, completion gate or
service still rejects Chinese; allow parallel inference on the same GPU model.
Correct: share language defaults across schema/parser/completion/send and
separate per-group admission from serialized GPU access.

## 14. Language-specific synthesis parameters

The user requested Chinese model defaults while preserving Japanese settings.
This supersedes the shared pacing/gain description above. `language_parameters`
returns `(inference_parameters, leading_silence_seconds, output_gain_db)` for zh/ja.
Local `language_profiles.zh` and `.ja` independently configure speed/lead/gain;
legacy top-level values apply only to Japanese as a backward-compatible fallback.

| Parameter | Chinese | Japanese baseline |
|---|---|---|
| speed_factor | 1.0 | Existing local value, default 0.85 |
| leading_silence_seconds | 0 | Existing local value, default 0.3 |
| output_gain_db | 0 | Existing local value, default 16 |
| text_split_method | Upstream default cut1 | cut5 |
| seed | Upstream default -1 (random) | 42 |
| parallel_infer | Upstream default true | false |
| return_fragment | Upstream default false | true |

Chinese omits previous inference overrides so the installed engine owns defaults.
Batch size remains one and streaming remains false through their upstream defaults;
top_k=15, top_p=1, temperature=1 and repetition_penalty=1.35 were already inherited.
Japanese passes exactly its previous inference overrides. Model weights, reference
voice, GPU device/precision, language, limits and queue ownership are unchanged.
Inference-level parallelism does not mean concurrent group GPU jobs.

Validate each profile's speed (0.5..2), leading silence (0..2) and gain (0..24)
before loading the engine. Invalid values fail startup. Profiles are local settings,
not model tool or HTTP arguments. All-Japanese spans are amplified together as
before. Mixed scripts group adjacent equal-language spans and apply only that
language's gain; the first group's profile owns the single utterance lead-in.
Size/duration limits still cover the complete utterance.

Good: Chinese bypasses added gain/silence while Japanese retains the exact former
payload and PCM processing. Base: old config without language_profiles preserves
Japanese. Bad: apply Japanese gain to the combined mixed-language audio, or carry
Chinese's parallel/seed options into the next Japanese call. The installed engine
reselects its inference method and random seed for each run.

Tests assert full Japanese inference overrides, omitted Chinese overrides,
independent profiles, invalid bounds, exact PCM gain/lead-in across same-language
and mixed spans, and complete-wave duration bounds. Local before/after Japanese
synthesis can compare identical fixed-seed invented inputs without a QQ send.
Rollback this implementation and remove language_profiles to restore the previous
shared settings; restart only the speech service after the speech owners drain.
