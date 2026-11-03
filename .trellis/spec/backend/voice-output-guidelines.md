# Optional GPU voice output

## 1. Scope

Pending requirement revision: the user has limited speech to Chinese and Japanese
and requires separately determined spoken text. The final-reply-direct-synthesis
contract below describes the disabled implementation, not the agreed next rollout.
Resolve script ownership before further playback or enrollment.

`voice_output.py` owns the bridge's local TTS client. `voice_service.py` runs in
a separate Python environment and owns one GPT-SoVITS GPU worker. This capability
is default-off and group-scoped; the conversation-view/controller route is excluded.
It does not change participation, private-message or proactive switches.

## 2. Signatures

- `Settings.from_env(env)`, `Settings.active(group_id)`
- `Client.synthesize(text) -> Audio(status, data, duration)`
- `Targets.control_schemas(..., voice_enabled=False)`
- `Targets.resolve_control(..., voice_enabled=False)`
- `Delivery.output_mode`: `text` by default, or `voice`
- Local service: `POST /tts` with exactly `{"text": "..."}`, WAV response;
  `GET /health` returns readiness/busy flags without model inference.
- `ChatArchive.archive_outbound(..., synthesis_text="")` accepts a trusted local
  transcript only for a record-only outgoing message with a message ID.

## 3. Contracts

`VOICE_OUTPUT_ENABLED=false`, `VOICE_OUTPUT_GROUP_IDS`, `VOICE_OUTPUT_URL` and
`VOICE_OUTPUT_TIMEOUT_SECONDS=30` are the only bridge settings. The URL must be
literal HTTP loopback, without credentials/path/query/fragment; invalid settings
disable the capability. No automatic CPU or external-provider fallback exists.

Expose output_mode and the request-local policy only in enrolled legacy turns.
The answering model selects voice for an explicit current request. Other routes
retain their tool schema. Quote/@ delivery keeps text in the first version.

Synthesize the accepted final reply outside the group send lock. Recheck source
epoch, recall, group access and enrollment under the existing send guard. All
delivery goes through the existing rate-limited owner. Send one record segment
with base64 bytes; do not introduce a media server or second message consumer.

Limits are 4000 synthesis input characters, 8 MiB PCM WAV, mono 16-bit, 8–96 kHz,
and 60 seconds. Bounds cause complete text fallback, never silent cropping.
Service concurrency is one. Shield the actual worker from request cancellation
and hold the slot until it completes; release the task's retained audio afterward.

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
| Explicit OneBot rejection | Text fallback once through the same guards |
| Transport error or missing voice message receipt | No automatic replacement send |
| Recall, deletion or enrollment removed while synthesizing | Suppress send |
| GPU unavailable | Speech service cannot start; no silent CPU use |
| HTTP request cancelled while GPU still works | Keep service busy until work ends |

## 5. Cases

Good: an enrolled explicit request selects voice, receives one playable record,
and keeps synthesis input bound to its group/message ID. Base: disabled or other
group uses the original text path. Bad: synthesize from raw history, bypass the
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
playback probe. Group enrollment is deferred by the current user instruction.

## 7. Wrong versus correct

Wrong: release a semaphore as soon as an HTTP client disconnects while a thread
continues GPU inference; the next request can overlap it. Correct: the service
owns the shielded worker task and releases the slot only on its completion.

Wrong: archive only `[语音]` or store the full base64 wire payload. Correct: keep
the existing group/message-bound row with labelled synthesis text and record type,
while omitting binary media and media locations.

## 8. Manual private playback probe

`voice_private_smoke.Probe` and `/voice/private-smoke` reuse the existing reverse
WebSocket. GET returns readiness only; POST `/{send|recall}/{short|numbers|mixed}`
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

## 9. Actual engine initialization

Engine import alone does not prove inference readiness. GPU resampling needs
resampy, and automatic language segmentation needs the fixed fastText model in
the upstream-selected pretrained_models/fast_langdetect directory. NLTK rejects
group/world-writable data directories; fix local resource permissions rather than
disable that check. Discarded diagnostic streams must explicitly use UTF-8 so
Chinese upstream print calls survive locale changes during Japanese preprocessing.
Cover that behavior with an ASCII-default regression and verify actual synthesis.
