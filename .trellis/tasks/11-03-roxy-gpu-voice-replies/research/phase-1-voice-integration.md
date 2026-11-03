# Phase 1: GPU voice integration — 2026-11-03

## Goal, hypothesis and boundary
Provide an optional on-demand Roxy output modality on the designated legacy route. Hypothesis: a local GPU worker can turn the existing accepted reply into QQ voice without changing answer ownership, participation or other group routes. This phase implements the disabled runtime path and prepares local assets; it does not claim GPU synthesis or live QQ playback.

## Baseline and sole behavior variable
Baseline: existing legacy model-generated text, existing group send guards, transport and history. Treatment: the same final text synthesized when the enrolled turn selects voice. Enrollment, source lifetime and send ownership remain authoritative. No separate classifier, RVC chain, third bot or external TTS provider.

## Implementation
- Added voice_output.Settings/Client/Audio, loopback endpoint validation, bounded streaming response reads and PCM WAV checks.
- Added a separately installed voice_service with one shielded worker. Client cancellation does not free the GPU slot; completed worker results are released instead of retained as a cache.
- Extended choose_delivery and Delivery with a scoped output_mode defaulting to text. The test controller/view route does not receive it.
- Wired final-text synthesis ahead of the existing group send lock and preserved source/recall/enrollment checks at send time.
- Added once-only text fallback for synthesis failure or explicit platform rejection. Ambiguous transport delivery and missing voice receipts cannot produce replacement sends or successful voice archives.
- Record payload identity now participates in deduplication. Traces redact binary/base64 before serialization.
- Existing archive owner accepts a trusted group/message-bound synthesis annotation; recent history keeps the accepted text. No second memory database or audio cache.
- Added deployment templates and pinned source/resource documentation. No live environment or service enablement was changed.

## Resource findings and preparation
The Roxy checkpoint hashes match the published LFS pointers. Static inspection of the SoVITS custom header and pickle opcodes identifies v2ProPlus, not v3. Both full checkpoints are present. The transcription manifest contains 290 JA-labelled rows; Chinese voice quality remains unmeasured.

Three public reference candidates were matched to transcription text and downloaded; durations are approximately 7.06, 4.91 and 6.90 seconds. A provisional local config uses one candidate, pending human listening.

CUDA-enabled PyTorch 2.6.0/cu124 and matching torchaudio are installed in a separate Python 3.12 environment. The initial environment creation lacked ensurepip; uv provided the environment without system changes. A jieba-fast build lacked Python.h; matching Ubuntu development headers were downloaded and extracted locally, and the builds then succeeded using CPATH for both C and C++. A subsequent explicit dependency resolution retained NumPy 1.26.4 with compatible matplotlib/TensorBoard versions.

HuBERT, RoBERTa and ProPlus speaker embedding assets were downloaded from a fixed public model snapshot and verified against its Git/LFS hashes. The Chinese G2PW asset was obtained from the upstream-documented source and its digest recorded locally. No group data was sent to those resource hosts.

The final independent environment contains 144 compatible packages. Its exact versions are frozen in deploy/voice/requirements.lock, and uv pip check passes. A network-offline import of the actual pinned TTS engine passes. Japanese OpenJTalk and English NLTK dictionaries are also prepared locally. The standalone GPU smoke script exits with the fixed cuda_unavailable result as expected; no synthesized Roxy audio exists yet.

## Runtime measurements
A one-second invented tone was converted by the exact native FFmpeg addon copied from the running NapCat container into an isolated host Node process. Conversion produced a 3204-byte file with a Silk header, and the native duration reader reported one second. Temporary tone files were removed. This validates that addon in the host probe; it is not proof of container dispatch, QQ upload or client playback.

The container lacks a standalone node executable. Its bundled QQ executable did not enter usable Node mode and exited with a root/sandbox error; it was not retried as a GUI client. No QQ send occurred.

Driver readiness remains blocked by host administrator access: sudo requires a password, Nouveau is loaded, Secure Boot is enabled, and torch.cuda.is_available() is false. No password was requested or stored, no driver was installed and no reboot was performed.

## Validation
- Focused combined regression run: 268 passed in 20.80 seconds, covering voice, reply actions, outbound, answer agent, archive, direct queue, trace, controller and history query.
- Earlier 69/169/115 passing runs are overlapping subsets, not additional independent cases.
- After the final timing instrumentation change, the voice and runtime-statistics suites passed 67 tests. These overlap the combined run.
- Python compilation and targeted git diff whitespace checks passed.
- systemd user unit verification passed without installing/enabling the unit.
- No model quality, CUDA latency/VRAM, end-to-end audio receipt or cleanup gate is claimed.

## Privacy, rollback and remaining gate
Audio stays transient; archive text and recent history use existing group isolation and deletion owners. Runtime counters/timings contain fixed statuses and lengths only. The separate engine is loopback-only and emits no input text to its service journal. The answering model cannot choose file paths, model weights or network destinations.

VOICE_OUTPUT_ENABLED remains false by default, and the live config was not edited. Rollback is to retain/restore that disabled state and stop the standalone worker if later started. The host driver is independent of feature rollback.

Changes are currently uncommitted; repository base at planning was 56dbcec with substantial pre-existing user changes. No exact implementation commit exists. Do not include unrelated workspace changes in a later commit.

Next gate: have the operator install/activate the signed NVIDIA driver, confirm CUDA tensor execution, then measure local invented-phrase synthesis and obtain human listening review. Only after that should the designated group's single-message playback/recall smoke test and enrollment proceed.

Final service check: the original bot remains active with the same pre-session start time. No live group enrollment, driver installation, reboot, or group message occurred.
