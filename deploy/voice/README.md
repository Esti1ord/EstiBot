# Local GPU voice output

The bridge feature defaults off. This directory describes the independent speech
service; it does not start a third bot process or change group routing.

## Pinned sources

- GPT-SoVITS: `04a44eb977586645f33594b72af13a035a2056c6`,
  https://github.com/RVC-Boss/GPT-SoVITS
- Roxy weights: `6cb63d0cfbc67d8fc6dc83cd9a1ea751871e1294`,
  https://github.com/Shinowing/Shinowing_AI_model
- Author: Bilibili 独孤欲雪 / Shinowing. The resource README says learning use
  only and requires attribution of both software and model. Retain this notice.
- Roxy3.0 is **v2ProPlus**, confirmed by its `06` file header and pickle metadata,
  not GPT-SoVITS v3. The full checkpoint pair is required.

Keep source, models, references, environment and local config in `.runtime/`,
which is excluded from Git. Do not download the whole character collection.

## GPU prerequisite

Verify `nvidia-smi`, then CUDA execution from the independent environment. On
this host Ubuntu recommends `nvidia-driver-595-open`; verify the recommendation
again at installation. Secure Boot is enabled. The dry run selects DKMS even
with the available current-kernel module, so signing/MOK enrollment may require
operator interaction. Do not disable Secure Boot or hot-unload Nouveau.

Host driver installation and the required reboot are separate maintenance steps.
They interrupt other services; code installation does not imply permission to
reboot. No automatic CPU or external-provider fallback is used by this service.

## Independent environment and assets

Use Python 3.12 and a separate environment, for example:

```sh
uv venv --python /usr/bin/python3.12 deploy/voice/.runtime/python-env
uv pip install --python deploy/voice/.runtime/python-env/bin/python --index-url https://download.pytorch.org/whl/cu124 torch==2.6.0 torchaudio==2.6.0
```

Install `deploy/voice/requirements.in` into that environment and record a resolved
lock after import validation. The prepared environment is frozen in requirements.lock and passes uv pip check and actual engine import. Do not install these packages into the bot's venv.
Source builds such as jieba-fast require Python development headers. On this host
the matching Ubuntu libpython3.12-dev package was extracted under `.runtime/`
and its include paths passed via CPATH for both C/C++; no system packages were changed.
Required model
assets include Chinese RoBERTa, Chinese HuBERT, G2PW and the ProPlus speaker
embedding checkpoint `GPT_SoVITS/pretrained_models/sv/pretrained_eres2netv2w24s4ep4.ckpt`.
The reference audio/transcript must be selected and listened to before rollout.

Actual GPU inference additionally requires `resampy==0.4.3` and the fastText
`lid.176.bin` model under the engine's
`GPT_SoVITS/pretrained_models/fast_langdetect/` directory. Create that directory
before downloading; the pinned engine overrides fast-langdetect's default cache.
The model checksum is recorded in assets.json. Prepared NLTK data must not be
group/world-writable: `chmod -R go-w deploy/voice/.runtime/nltk-data`. Otherwise
NLTK rejects the local resources and upstream may attempt downloads during inference.
Use explicit UTF-8 for discarded diagnostic streams; Japanese preprocessing can
leave later calls with a non-UTF-8 locale. The environment now has 145 packages.

Copy `config.example.json` into `.runtime/config.json` and replace its paths and
reference fields. Launch with the dedicated Python and `VOICE_ENGINE_CONFIG`
pointing to the local config. `run.py` binds only loopback, disables access logs,
warms the GPU model, and exposes `/health` plus `/tts` accepting only `segments`:
`{"segments":[{"language":"ja","text":"こんにちは。"}]}`.
Chinese, Japanese, and mixed zh/ja scripts are supported; the old text-only payload is rejected.
The service joins the spans into one WAV and rejects audio over 60 seconds.
The systemd user unit is a template; installation/enabling is explicit.

Playback pacing is fixed by local engine config, not model tool arguments:
`speed_factor` defaults to `0.85` and `leading_silence_seconds` to `0.3`, following
the first private listening feedback. The engine applies the speed to each span;
one PCM silence prefix is added to the entire utterance. Silence counts toward
the combined byte/duration bounds. Restore `1.0` and `0.0` for the original pace.
Changing these settings requires reloading a running speech worker; local smoke
loads them on each invocation. Current revised playback quality awaits feedback.

`output_gain_db` defaults to `16.0` (local range 0..24). Apply gain to the complete
utterance with a smoothed peak limiter at -1 dBFS: 5 ms anticipatory attack and
80 ms recovery. Loud transients no longer reduce the gain of the entire file.
Limiting can make measured RMS gain smaller than the configured gain. This
preserves the silence prefix and avoids hard sample clipping; it does not remove
noise or guarantee unchanged timbre. Set 0 for bit-preserving gain bypass. Noise
removal is not enabled because the reported noise source has not been identified.
Run `deploy/voice/.runtime/python-env/bin/python deploy/voice/smoke.py --long`
to generate only the longer Japanese sample in the japanese slot.
Preserve any prior sample and confirmed receipt before an explicitly requested
new attempt; never reset an uncertain send marker to retry.

Synthesis uses one worker and retains the busy slot even if a request is
cancelled. The bridge has a 30-second total deadline, 8 MiB audio cap and
30-second audio duration cap (including leading silence). The 8 MiB raw cap leaves room for base64 under
ordinary 16 MiB WebSocket bounds; actual NapCat conversion still needs testing.
Oversized /speak work produces a short retry notice rather than clipped speech.

## Bridge integration

Current rollout is **explicit /speak in the operator-designated legacy test group**.
The same group allowlist gates this command. Other groups and private conversational
replies stay disabled. Ordinary messages retain their text behavior.

Set `VOICE_OUTPUT_ENABLED=true`, enroll the intended group using
`VOICE_OUTPUT_GROUP_IDS`, and configure `VOICE_OUTPUT_URL` if needed. Keep the
flag false until CUDA, local synthesis/listening and NapCat conversion pass.

An enrolled legacy group accepts `/speak` and `/speak <content>` (whitespace
boundary, case-insensitive command). No @ is required. Attached content is the
current request and takes priority over recent context; bare `/speak` chooses
what to say from context. Plain `speak`, `/speaker` and embedded occurrences are not commands. The conversation-view route stays excluded.
The model uses this group’s current role, quote and recent context to decide the
Japanese utterance. Ordinary chat does not select voice. The same model turn also writes `voice_translation`, the Chinese translation
of the final Japanese script; no separate translation model call is required.

One global job runs from generation through sending; only one more request may
wait. Further commands receive a quoted retry-later notice. Queued context is
built when work begins. Processing times out after 120 seconds; waiting work
older than 150 seconds expires. Recall/access changes suppress stale work.
Commands and notices do not enter normal context learning. Successful spoken
text and its actual message ID are retained in the existing context/archive.
After a confirmed record receipt, send the Chinese translation quoting that voice
message. Record the translation only on its own confirmed receipt. Translation
failure/uncertainty never replays the voice; source recall/access checks apply
again before the text dispatch. The queue slot includes both sends.
Failures produce a short quoted notice; uncertain sending never triggers a retry.

The answering model writes a separate `voice_script` in `choose_delivery`, using
ordered language/text spans with language fixed to ja. It writes natural Japanese
even when asked in Chinese, with a matching complete Chinese `voice_translation`.
Aim for 60–90 Japanese characters / about 20 seconds. Actual WAV duration must
not exceed 30 seconds; reject overlength audio without clipping. It can do this after deciding participation, without
changing the recipient. Foreign names must be rendered in Japanese by
the model. The spoken candidate passes the same output/final-consistency guards;
an unsafe or later-edited script is not synthesized. The command reports a short
quoted failure notice if generation or synthesis fails. The bridge submits only the
script to the local service and sends one record through existing group locks. Successful voice
history retains its synthesis text with the outgoing message ID. Logs/traces do
not store audio/base64. Existing recall/deletion checks invalidate pending work.

Busy/failed synthesis and explicit platform rejection produce a short quoted failure notice.
Uncertain delivery or missing message receipt does not trigger another send.
Disable the voice flag to roll back; stop the speech service to release VRAM.

## Validation before enrollment

Run `tests/test_voice_output.py` and relevant answer/action/outbound/archive
regressions. Verify CUDA, checkpoint loading and short invented Japanese audio;
measure warm/cold latency and VRAM, and perform human listening. Then separately
review a single QQ voice smoke test for conversion, playback, recall and NapCat
temporary-file cleanup. Mocked tests do not prove these live properties.

`deploy/voice/.runtime/python-env/bin/python deploy/voice/smoke.py` performs the
local GPU gate with invented Japanese scripts and writes WAVs/report under
`.runtime/smoke/`. It exits with `cuda_unavailable` before loading the engine if
the driver is not ready. It never sends a QQ message. The first case includes
first-inference costs; these timings are diagnostics, not a latency study.

Prepared base-model snapshot: 8f8857563c040d542de108a2c18b0425abd6c9c5.
Asset checksums are recorded in assets.json. The current reference selection is
accepted for the current Japanese test deployment; remaining noise was not removed.

## Private playback preparation

Speech is restricted to Japanese. The earlier Chinese/mixed-language allowance
has been superseded by the operator.
The user confirmed that the model separately writes the runtime spoken script.
The old English-mixed diagnostic file is excluded from the probe's sample choices.
Private Japanese samples have been sent, heard and accepted at the current volume.
The operator subsequently authorized /speak deployment in the designated legacy group.

NapCat on this host exposes the existing reverse WebSocket, not a local OneBot
HTTP server. The bridge's operator-only `/voice/private-smoke` routes reuse that
connection. No extra NapCat listener, port mapping or event consumer is needed.
They require both a loopback client and the existing nonempty OneBot bearer token.
The recipient is read only from `.runtime/private-smoke.json` with the exact
shape `{"user_id": <operator-designated account>}` (mode 0600, never committed).
Absence/invalid configuration disables sends. Requests cannot choose a recipient,
arbitrary audio path, message body or OneBot action.

After the operator reboots and completes any MOK enrollment:

1. Verify `nvidia-smi` and CUDA execution; run the local `smoke.py` above.
2. Listen to the reference and generated samples. Confirm Japanese intelligibility,
   acceptable voice, numbers and pacing; inspect latency and VRAM report.
3. Confirm `qq-bot.service` is active and the reverse connection is online.
   The updated bridge must be loaded for the probe routes to exist. The CLI reports
   `bridge_reload_pending` on 404; preparation does not restart the live service.
4. Check preparation, then explicitly send **one** sample to the configured peer:

   ```sh
   venv/bin/python deploy/voice/private_smoke.py status
   venv/bin/python deploy/voice/private_smoke.py send --sample short
   ```

5. Have the recipient play it in QQ and report audibility, timbre and pronunciation.
   Only after listening, test recall:

   ```sh
   venv/bin/python deploy/voice/private_smoke.py recall --sample short
   ```

Other generated samples are `numbers` and `japanese`, each sent only by an explicit
command. The legacy `zh_ja` slot remains for old receipt recall; archive its old
bilingual WAV outside the active smoke directory. No new bilingual sample is generated. Status never synthesizes, sends, recalls or loads chat history. The
bridge uses the same bounded WAV validation and base64 record shape as group
delivery, without invoking the answering model or changing private-input rejection.
This checks transport/playback, not the full group answer-selection/history path.

Before dispatch, the probe exclusively creates a private per-sample receipt marker.
Timeout, cancellation, missing receipt, rejection and process restart never cause
automatic retries or replacement text. `sent` means a nonzero message ID was
received, not confirmed playback. Recall can only address the saved ID for the
configured peer. Check the QQ client before any manual marker reset; repeated
commands are blocked even after successful recall. Remove the config to disable
the probe; retain receipts until playback/recall review, then delete these local
test files and generated WAVs. QQ recall does not prove NapCat cache deletion;
inspect temporary-file retention separately during the live test.

## Resident service and deployment greeting

Install the existing esti-voice.service template as a systemd user unit, reload
the user daemon and enable/start it. Check loopback :9880/health for ready=true
and busy=false before enabling the bridge group allowlist and reloading the bot.
`/stat` reports the command's enrollment. Keep current local gain 16, speed 0.85
and leading silence 0.3. Stopping the unit releases GPU resources.

The operator-authorized one-time greeting uses `voice_group_greeting.SCRIPT` and
the local TTS client to prepare .runtime/smoke/greeting.wav. Configure exactly
{"group_id": <authorized group>} in .runtime/group-greeting.json (mode 0600),
then POST /voice/group-greeting through loopback with the existing OneBot token.
No request fields choose recipient/content. Group enrollment and access are
rechecked under the send lock; actual transcript and message ID are recorded.
The durable group-greeting-receipt.json blocks every repeat, including uncertain
sends. Remove group-greeting.json after the authorized send. Do not delete an
uncertain marker to retry. This manual operation does not enable proactive speech.

### Current per-language synthesis profiles (2026-11-08)

Chinese now uses model defaults: speed 1.0, no added leading silence or gain,
and upstream split/seed/parallel/fragment defaults. Japanese keeps the previous
speed 0.85, 0.3-second lead-in, +16 dB gain, cut5, seed 42, serial inference and
fragment return. These override the historical shared/Japanese-only descriptions
above; voice supports both languages and independent group admission.

The private engine config supports two independent local profiles:

```json
"language_profiles": {
  "zh": {"speed_factor": 1.0, "leading_silence_seconds": 0.0, "output_gain_db": 0.0},
  "ja": {"speed_factor": 0.85, "leading_silence_seconds": 0.3, "output_gain_db": 16.0}
}
```

Existing top-level pacing/gain values remain a Japanese-only fallback. Restart
the speech service to reload profiles. Model weights and reference voice remain
the same. Mixed spans receive their own language's gain, with a single lead-in
based on the first language. GPU jobs across groups still run one at a time.

For continuous short utterances, set `text_split_method: "cut0"` in the
desired language profile. Chinese spans over 120 characters instead use `cut3`
and a 0.14-second fragment interval. Optional top-level `target_rms_db` (-36
to -6) masters the joined utterance using active 50 ms frames rather than
counting pauses toward loudness. Omit it to preserve legacy audio processing.

### Optional singing

In the local engine config, `singing` takes `rvc_root`, `model_name`,
`index_path` and optionally `songs_dir`. Use a trusted local RVC v2 48 kHz checkpoint.
Each entry of `songs_dir/catalog.json` needs `song_id`, `title`, `language`,
`style` and `vocal_file`; optional `pitch_shift` is in semitones and `inst_file`
adds accompaniment instead of vocal reverb. Audio paths must stay in `songs_dir`.
`GET /songs` exposes only IDs and display metadata. `POST /sing` takes either
`{"song_id":"..."}` or `{"query":"..."}` and shares the `/tts` worker, WAV bounds and busy response.

For live queries, install PyAV and yt-dlp in the voice environment and use an RVC checkout with
`tools/pymss`. Set `singing.separator_model` and `singing.separator_config` to the matching trusted
BS-RoFormer checkpoint and YAML. The worker verifies candidate title/artist relevance, duration bounds
and separated lead-vocal presence, uses CUDA to separate a chorus (`clip_seconds`, default 35), then
converts the lead with RVC and mixes the backing at 48 kHz. `cache_dir` stores private WAVs
(`cache_limit`, default 40). NetEase and Bilibili connect directly; `singing.proxy` applies only to
the SoundCloud fallback. A search without a usable source returns HTTP 404 with `status: not_found`.

In enrolled groups, the model can select `sing_song` for an explicit song
request. The optional intro and standalone recording are separate messages.
`SPONTANEOUS_VOICE_COOLDOWN_SECONDS` limits unsolicited spoken replies per
group (default 720); explicit requests for speech do not start or wait for it.
