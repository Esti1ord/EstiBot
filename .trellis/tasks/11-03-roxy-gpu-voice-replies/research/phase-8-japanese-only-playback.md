# Phase 8: Japanese-only spoken output — 2026-11-03

## Goal and baseline
The operator replaced the Chinese/Japanese mixed-language allowance with
Japanese-only speech and accepted the current volume. Baseline is 5ed5ff6.
The sole behavior change is output language; keep gain 16 dB, peak limiting,
speed 0.85 and one 0.3-second lead-in. Ordinary written reply language is unchanged.

## Implementation and boundaries
The answering model still separately writes the spoken script in its existing
answer conversation. Policy now requests natural Japanese even for Chinese input.
Tool schema admits only language=ja; shared parsing rejects zh and mixed zh/ja
scripts before synthesis. Engine warmup and local samples also use Japanese.
The GPU engine receives all_ja. Reference conditioning language remains a model
asset property; it is not an output-language override.

Keep Japanese kanji valid. Unicode ranges cannot reliably distinguish Chinese
prose from Japanese kanji, so semantic Japanese composition remains model-owned;
no new language classifier, mandatory translation call or kana heuristic is added.
Existing guards, script consistency, text fallback and history ownership remain.

The local --long sample now writes the japanese slot. Old WAVs were archived
outside the active probe directory, with receipts retained. The legacy zh_ja
probe identifier remains for receipt compatibility, but has no active WAV.
No group enrollment, automatic private conversation or live bot restart occurred.
Future bridge loading picks up the new policy; group speech remains disabled.
The manual probe sent freshly generated Japanese audio through its existing route.

## Validation and delivery
- 117 focused voice, private-probe, delivery-tool and answer-agent tests pass.
  Assertions cover the ja-only schema, rejected zh/mixed payloads before worker
  execution, two Japanese spans, unchanged single lead-in and existing fallback.
- Compilation and diff whitespace checks pass. No project lint/type-check
  configuration applies to these Python modules.
- Actual CUDA load 7.037 s; inference 3.936 s; peak allocated VRAM 1498 MiB.
  Output 12.76 s, peak -1.00 dBFS, RMS -13.80 dBFS, zero clipped samples and
  verified initial silence. Prior bilingual RMS was -13.83 dBFS; different text
  means this is approximate level comparability, not a controlled listening result.
- Fixed peer and unchanged local gain/pacing were verified; Japanese slot had
  no prior send marker. One send returned sent. No old message was recalled.
  Audio, metrics, recipient and receipts remain in ignored local storage.

## Rollback and next checkpoint
Revert this phase to baseline 5ed5ff6 for the prior language policy while retaining
volume. Do not restore bilingual sending unless the operator changes the current
requirement. Noise remains unresolved; no denoising or quality improvement is
claimed. Await Japanese listening feedback; overall voice task remains in progress
pending quality and group-integration review.
