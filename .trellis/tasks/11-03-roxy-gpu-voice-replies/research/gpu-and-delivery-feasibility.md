# GPU and delivery feasibility — 2026-11-03

## Goal and scope
Determine a simple GPU-first implementation path for Roxy voice output on the designated legacy group route. This is a planning checkpoint, not an implemented behavior experiment. No driver, production configuration, model service or QQ message was changed.

## Baseline and observations
- Running NapCat image: v4.18.13. Reverse WebSocket connected and online at inspection.
- Target uses the legacy reply route; the conversation-controller enrollment is a different group.
- Installed NapCat includes record/PTT construction, Silk conversion and a Linux x64 native FFmpeg addon. Its can_send_record handler returns a constant true. Actual encoding and QQ playback remain untested.
- Roxy GPT-SoVITS files: Roxy3.0.ckpt (155313312 bytes) and Roxy3.0.pth (172765299 bytes), stored via Git LFS. The resource tree includes 299 WAV files. No full weights were downloaded or loaded.
- The author's README limits use to learning and requires software/model attribution. Preserve attribution in deployment documentation.
- The Roxy3.0 filename does not establish the GPT-SoVITS architecture version. Check compatibility before selecting an engine revision.
- Attempts to fetch the training transcript did not complete; no language-distribution claim is established. Chinese quality needs listening tests.
- GPU: RTX 3060 Mobile; currently using Nouveau. NVIDIA utilities/CUDA availability have not been established.
- Ubuntu 24.04.3, kernel 7.0.0-38-generic, matching headers installed, Secure Boot enabled.
- Approximately 27 GiB disk free at inspection; reserve space before downloading Python/CUDA dependencies and base models.
- ubuntu-drivers recommends nvidia-driver-595-open. Current package candidate: 595.99.02.
- Both driver-only and driver-plus-current-kernel-module apt simulations succeeded without removals. They propose 22 and 23 new packages respectively; BOTH include nvidia-dkms-595-open. Explicitly requesting the precompiled module did not eliminate DKMS or prove that enrollment is unnecessary.
- Driver activation/reboot and signed module loading remain separate operational steps. Do not disable Secure Boot or unload the active graphics driver automatically.

## Code findings
- reply_actions.py owns choose_delivery, per-turn target resolution and Delivery.
- answer_agent.py owns delivery tool exposure/dispatch. Extend its existing decision rather than adding another classification model.
- runtime.py normalizes the final reply, applies current source guards, sends under the existing group lock, and writes successful reply text to group history.
- outbound.message_key_text currently handles only text/reply/at. Record-only payloads would collapse to an empty key without an interaction scope, and payload-length reporting would be misleading.
- runtime.send_group_msg archives the wire message. chat_archive recognizes record only as a voice placeholder, so synthesis text needs a separate trusted annotation through the existing archive owner.
- runtime traces send_start with the wire message. Base64 audio must be projected out before trace/log storage; truncation alone is not adequate.
- Existing definitely_rejected distinguishes explicit rejection from transport uncertainty. Preserve that distinction for text fallback.

## Commands and evidence
Read-only commands included systemctl service properties, selective process-environment comparisons, Docker installed-code inspection, the authenticated connection status endpoint, lspci, lsmod, mokutil --sb-state, ubuntu-drivers devices, apt-cache policy and apt-get -s install. Source inspection covered reply_actions.py, answer_agent.py, runtime.py, outbound.py, reply_trace.py and chat_archive.py.

No runtime tests, synthesis latency measurements, GPU memory measurements or actual voice sends were performed. Repository-wide pre-existing changes were left intact. This record contains no private group IDs, chat text, credentials or runtime URLs.

## Alternatives and choice
1. Separate host Python environment and user service: selected; avoids Torch dependencies in the bridge and avoids adding GPU container tooling.
2. GPU container: viable later, but requires host driver plus container runtime setup without reducing the current driver prerequisite.
3. CPU inference: optional diagnostic route, not an automatic production fallback; it can consume resources and produce unpredictable latency.

## Rollback and next gate
Planning only; no production rollback required. Implementation should have one group allowlist and one global voice switch. Complete GPU readiness and local synthetic phrase listening/latency checks before enabling group delivery. Record each actual implementation/experiment in a new standalone document. No implementation commit exists yet.
