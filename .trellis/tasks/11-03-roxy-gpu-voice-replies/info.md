# Implementation path

## 1. GPU runtime readiness
Use the Ubuntu-supported NVIDIA driver for the detected GPU and current kernel. Current recommendation is nvidia-driver-595-open, but recheck package metadata at execution time.

Before changes, record installed driver/kernel packages and boot selection for rollback. Keep the current/previous bootable kernel. Install only the required driver/module packages, without a general system upgrade or autoremove.

Secure Boot is enabled. Apt simulation still selects DKMS even when requesting the available precompiled module. Verify module signing/enrollment requirements; do not promise unattended activation. Schedule the required reboot as a distinct operational step because it interrupts the bot and other host services. Never hot-unload Nouveau or change Secure Boot automatically.

Readiness means:
- nvidia-smi reports the expected GPU, driver and memory.
- A fresh isolated Python environment with the selected official CUDA-enabled PyTorch wheel reports torch.cuda.is_available() and executes a tensor operation on CUDA.
- No full CUDA SDK installation unless the pinned engine actually needs to compile an extension.

If activation requires physical firmware/MOK interaction, report the exact step. Bridge implementation and mocked tests can proceed independently while local GPU validation waits.

## 2. Isolated Roxy synthesis service
Install the compatible GPT-SoVITS engine into its own environment, outside the bridge venv. Pin the engine revision and resolved dependencies after checking the actual checkpoint architecture. Fetch only the Roxy checkpoint pair, required base models and a small set of reference candidates; do not clone every character/training asset.

Verify the known LFS hashes before loading:
- ckpt: 68c4da0eea4658e95cf4dabb1f5fb1696f1e1af5376532a259aecb50108ddfc4
- pth: bc4c5a260245d1f7abbfa4cfc2815e373abd23ad27e8e8c282dac2eb3b8b6ae0

Choose one clean, single-speaker reference clip meeting the selected engine's duration requirements; verify its transcript and language manually. Pin it after listening. Roxy3.0 is not assumed to mean architecture v3.

Run the existing API as a loopback-only systemd user service. Configure CUDA, one process/worker and half precision if supported by the verified model. Warm up with an invented phrase at startup. Avoid per-request weight switching and repeated model loading.

Return a complete WAV via non-streaming /tts. QQ voice messages require a complete upload, so streaming adds no useful first-version interface. The bridge passes only the model-authored language-tagged spoken script, never group history or provider credentials; reference settings remain fixed in the service.

Initial operational fuses, subject to measurement:
- One active synthesis with no unbounded queue.
- 30-second total synthesis budget; release capacity only when backend work really completes, including after HTTP client cancellation.
- 8 MiB response cap. Limit audio duration to 60 seconds initially.
- Do not silently crop audio or text to satisfy limits; use complete text fallback.

If upstream cannot enforce serialized work across timeout/disconnect, add a small single-flight worker adapter. Do not let repeated timed-out client calls accumulate GPU jobs.

Use invented scripts covering Chinese, Japanese, punctuation, numerals and mixed Chinese/Japanese. English-mixed diagnostics are historical only. Report cold/warm latency, real-time factor, VRAM and listening results. No claim of an acceptable latency before measurement. Stop for voice-quality review before changing the live group.

## 3. Bridge delivery integration
Proposed module: qq_hermes_bridge/voice_output.py, owning settings, the async bounded HTTP client, audio validation and content-free status results. Avoid confusing it with conversation_voice.py, which owns text/persona expression.

Settings should remain small: enabled flag, enrolled group IDs, loopback service address and synthesis deadline. Fix the model/reference in the synthesis service rather than expose them as model-controlled paths.

Extend the existing choose_delivery schema only for the enabled legacy group with output_mode=text|voice (default text) and a separately authored voice_script of zh/ja text spans. Carry the selection through Delivery/Answer without changing participation, addressee resolution or controller behavior. Evaluate every control-dispatch branch, including participation-stage handling and tool follow-up completion. The model chooses voice only for the user's explicit request in this initial scope; it may explain text fallback for content requiring visual structure.

The separately authored script becomes the candidate body and passes existing output/final-consistency checks. Synthesize only if the final body still matches its spans; otherwise send the edited text. Attempt synthesis outside the group send lock. Recheck deletion/source epoch, group enrollment and existing send guards immediately before sending. Do not resample participation probabilities to obtain permission.

For voice use a single record segment with base64 audio over the existing authenticated reverse WebSocket. This avoids shared-volume changes or an additional file server. Validate the actual bridge/WS message-size limits against the selected audio cap. NapCat converts WAV to Silk. Test plain record delivery first; defer mixed record+quote/@ payloads and preserve existing text delivery when those features are needed.

Use the existing send owner and interaction scope. Audit and minimally extend outbound deduplication so record segments do not map to an empty text key, while retaining exact text-only behavior. Use stable interaction/transcript identity for synthesis caching within the turn and a bounded digest of the file field for generic record payload identity; never use full base64 as a log label.

Synthesis failure or an explicit platform rejection may fall back to the accepted spoken candidate's complete text once. A transport timeout/disconnect is ambiguous: do not send replacement text or retry voice blindly. Suppression/deletion remains suppression, not fallback. Do not blindly apply the existing quote-rejection retry to an audio payload.

## 4. History, cleanup and observations
Recent context already retains the accepted reply text. Add a trusted synthesis-transcript annotation to the existing outbound archive path, bound to group and successful outgoing message ID; retain actual record segment type. Label it as the text supplied for synthesis, not an independently recognized transcript. Do not add a second memory store.

Use in-memory WAV/base64 and release it after completion. Audit NapCat temporary/cache cleanup as part of the smoke test: no voice data in private persistent shared folders, and no new long-lived cache. Existing group deletion/recall must invalidate pending synthesis/send and remove local transcript data through existing owners. Remote QQ retention follows the platform's existing recall semantics.

Before tracing the wire payload, replace audio file/base64 fields with a safe record summary. Ordinary metrics include only success/failure enums, timing, duration, byte counts and existing safe group projection. No generated audio, transcript or input paths in passive logs or TTS access/error logs.

## 5. Tests and rollout
Mocked tests:
- Group/schema gating and unchanged disabled paths.
- Explicit voice selection, silence, immutable recipient selection and all delivery-tool branches.
- Busy, timeout, cancellation, invalid/oversized WAV and GPU/service failure.
- Source recall/deletion during synthesis and while waiting for the group send lock.
- Unique utterances, duplicate interactions and uncertain send outcomes.
- Trace/base64 redaction, archive transcript binding and deletion.
- Regression coverage for legacy/controller routes, reply queue/actions, outbound and archive owners.

Local runtime tests:
- CUDA execution, actual Roxy synthesis and NapCat Silk conversion.
- Human listening, measured latency/VRAM and request-size compatibility.

Current user direction supersedes group-first rollout: keep the group flag off,
then use the manual private probe with the operator-designated recipient to verify
playback, receipt and recall. This external send is a distinct action, never a
health-check side effect. No group enrollment is planned at this checkpoint.

Rollback: disable the voice flag to restore the prior text path; stop the independent service to free VRAM. Driver rollback is separate host maintenance and should not be needed to roll back the feature.

## Execution checkpoint status
The default-off bridge integration, separate synthesis worker, tests and service/smoke templates are implemented. Roxy is confirmed as v2ProPlus; its verified weights, fixed base assets and provisional reference candidates are prepared. The isolated CUDA PyTorch environment has 145 compatible packages and passes actual GPU inference. A copied NapCat native addon converts an invented WAV to Silk locally.

The operator rebooted: NVIDIA 595.99.02 and CUDA tensor execution pass with Secure Boot enabled.
Chinese, Japanese and mixed-language WAV generation pass; human listening remains pending. The manual private probe is prepared;
the production environment and running service have not been changed or restarted,
and no QQ test message has been sent. See research/phase-2-private-playback-preparation.md
for the updated sequence; phase-1 evidence remains the historical checkpoint.
