# Phase 3: Postboot GPU validation — 2026-11-03

## Goal and scope
Verify the operator-installed GPU driver and the prepared inference environment.
Baseline: CUDA unavailable before reboot; no actual Roxy inference completed.
This is an installation/inference readiness check with invented text, not a
quality comparison or a change to group behavior. No QQ messages were sent.

## Hardware and software evidence
- Kernel: 7.0.0-42-generic. NVIDIA driver: 595.99.02.
- Secure Boot remains enabled; NVIDIA modules are loaded, Nouveau is absent.
- GPU: RTX 3060 Laptop GPU, 6144 MiB VRAM.
- Dedicated PyTorch 2.6.0+cu124 reports CUDA available and passes an actual CUDA
  tensor calculation with synchronization. No full CUDA toolkit was required.
- The bridge recovered after reboot. NapCat required operator QR login; after
  login, the existing reverse connection and private probe report online.

## First-inference defects and fixes
1. GPU resampling lazily imports resampy. Installed and pinned 0.4.3.
2. Upstream overrides the fastText cache to a missing pretrained-model directory.
   Created it and downloaded the public fixed model with the library's published
   checksum validation; the additional SHA256 is recorded in assets.json.
3. A later inference encountered ASCII encoding in the diagnostic sink. Explicit
   UTF-8 avoids failure when upstream prints Chinese after locale changes.
4. Prepared NLTK data was present but group-writable. NLTK refused it and upstream
   attempted downloads. Removed group/world write permission only in this task's
   resource tree; all three prepared resources then resolve locally. The waiting
   diagnostic process was stopped before the corrected complete run.

## Completed diagnostic run
Command: dedicated environment Python running deploy/voice/smoke.py.
Model load: 7.499 seconds. This was after resource initialization/cache preparation,
not a pristine cold-install benchmark. The three cases share one loaded model.

| Diagnostic case | Synthesis seconds | Audio seconds | Peak allocated VRAM MiB |
|---|---:|---:|---:|
| Short Chinese | 3.859 | 2.500 | 1409 |
| Chinese number/time | 1.331 | 3.680 | 1499 |
| Chinese/English mixed | 4.020 | 3.920 | 1498 |

All three returned valid bounded WAVs. Peak figures are PyTorch allocated memory,
not total device usage. These few cases do not establish tail latency or voice
quality. Human listening and Japanese synthesis acceptance remain outstanding.
The subsequent user instruction excludes English speech, so the mixed-language
case is historical diagnostic evidence only, not an approved playback script.

Validation: 145 dependency packages pass uv pip check; 33 voice/private-probe tests
pass, including the new ASCII-default diagnostic-output regression.

## Scope correction, rollback and next checkpoint
The user now requires Chinese/Japanese only and separately determined spoken text.
Clarification of script ownership and whether Chinese/Japanese mixing is allowed
is pending. Do not send existing samples automatically. Group voice stays disabled;
no speech service installation, bridge restart or test message occurred in this
phase. GPU smoke processes exit after measurement and release their model memory.
The reference remains provisional. Retain diagnostic samples privately for review.

Code baseline: 76e1148, with preparation record 177db74. Dependency/UTF-8 fixes are
a separate checkpoint. Rollback removes those changes without changing driver
installation; disable/remove local probe config to disarm manual playback.
