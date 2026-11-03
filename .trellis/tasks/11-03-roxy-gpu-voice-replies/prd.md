# GPU-first Roxy voice replies

## Goal
Add optional Roxy speech output to the designated group's existing legacy reply route, using local GPU inference. Preserve the general legacy route and the separate conversation-controller test route.

## Requirements
- Latest user constraint: Chinese and Japanese speech only; spoken text must be separately determined. Whether this means operator-provided test scripts or independent runtime speech text is awaiting clarification. This supersedes the direct-final-reply assumption below; do not proceed to playback/enrollment until resolved.
- Local GPU-first GPT-SoVITS service, one pinned Roxy voice and one fixed reference clip/transcript.
- Separate Python environment and systemd user service bound to loopback; no Torch dependency inside the bridge.
- Current rollout: prepare manual private playback with the operator-designated account; do not enroll any group yet. Later group integration remains limited to the designated legacy route. All other groups retain their existing tool schemas and delivery behavior.
- Reuse choose_delivery with an optional output_mode=text|voice field exposed only in the enrolled route. The answering model interprets explicit current voice requests; avoid a separate classifier and brittle keyword interception.
- Default text. Voice preference is per turn, not persistent. Plain voice output contains one record segment; preserve addressee semantics in history. Requests needing QQ quote/@, images, code or exact links use text in the first version, with a short explanation when necessary.
- Synthesize the final accepted reply after normal reply processing; do not independently rewrite, summarize or truncate its meaning.
- Local GPU synthesis only. If unavailable, busy or failed, use text; do not silently send content to another provider or switch the live service to CPU.
- Reuse group sending locks, rate limits, participation/source/deletion checks and the existing one-interaction send owner.
- Keep synthesized text with the confirmed outgoing message ID in the existing group context/archive. Never treat reference/training audio text as conversation memory.
- Do not persist generated audio in a new cache or store base64 in logs. Preserve effective deletion and model/software attribution.

## Decision
Use a separate host service and the existing bot process, with a group-scoped delivery capability. No third full bot checkout, extra message consumer, extra classification model, RVC conversion chain or new memory database.

## Acceptance criteria
- [x] NVIDIA module loads with Secure Boot retained; nvidia-smi works; isolated Torch reports CUDA available and completes a small GPU tensor operation.
- [ ] Model architecture compatibility, engine revision, dependency versions and checkpoint checksums are recorded.
- [ ] Local invented short Chinese phrases, numbers and mixed-language phrases produce intelligible nonempty audio. Record warm/cold synthesis latency, duration, peak VRAM and failures; human listening confirms acceptable voice quality.
- [ ] The measured normal workload fits the configured timeout; any initial numeric limit is revisited against measurements.
- [ ] Disabled and non-enrolled routes retain the prior schemas, prompt additions and wire output.
- [ ] Voice selection follows the request, preserves silence/participation decisions, and does not create a second model call solely to classify output mode.
- [ ] Synthesis failure/busy/invalid audio falls back once to the complete text. No fallback send occurs after uncertain transport delivery.
- [ ] Record-only duplicate handling distinguishes different utterances; same-interaction retries cannot double-send or generate repeatedly.
- [ ] Final send rechecks group scope, source/deletion state and existing guards after synthesis.
- [ ] No audio bytes/base64 or private provider payloads enter runtime logs, traces or metrics; no reference text enters history.
- [ ] Successful voice messages retain a truthful local synthesis transcript bound to the same group and outgoing message ID.
- [ ] QQ playback and recall are verified in a separately reviewed single-message smoke test.
- [ ] The existing legacy route and conversation-controller route pass relevant regression tests.

## Out of scope
Speech recognition, singing/RVC, persistent voice preference, automatic unsolicited voice, general private conversational replies, multiple voice models, streaming QQ playback, third-party TTS, and changes to participation or model routing. The explicitly authorized manual private playback probe is an exception to the original private-message exclusion.

## Implementation sequence
See info.md. The immediate next executable step is the GPU prerequisite stage, followed by local synthesis. Implementation was authorized and the default-off integration is now present. GPU activation, listening and live playback remain pending; this checkpoint does not claim deployment.

## Research
See research/gpu-and-delivery-feasibility.md.

## Updated operator checkpoint
Driver installation is reported complete; the operator has deferred reboot.
Prepare private playback/recall before reboot, keeping group voice disabled.
See research/phase-2-private-playback-preparation.md. This supersedes the original
group-first smoke sequence; group enrollment requires a later user decision.
