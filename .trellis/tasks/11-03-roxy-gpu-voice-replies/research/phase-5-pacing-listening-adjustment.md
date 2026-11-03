# Phase 5: Listening-led pace and onset adjustment — 2026-11-03

## Goal and baseline
The operator requested and received the mixed Chinese/Japanese sample in the
designated private conversation. Its successful receipt was saved locally.
Human feedback: speech is too fast and starts too abruptly; add a small lead-in.
Baseline: 3.52-second mixed sample, engine speed 1.0 and no added leading silence.
This is an operator-directed two-parameter listening adjustment, not a single-factor
causal experiment. Phrase, language spans, model, reference and seed stay fixed.

## Change
Set local engine speed_factor to 0.85 and leading_silence_seconds to 0.3, also
making these the example/default settings. Each language span uses native engine
speed control. Add exactly one PCM silence prefix to the combined utterance,
counting it within the existing byte/duration bounds. These settings are local
only; the answering model and /tts requests cannot change them.

## Validation
- 47 focused voice/private-probe tests pass. The engine fixture checks default
  and overridden pacing, exact silent frames, span order and no inter-span padding.
- Four local GPU samples produced valid WAVs: Chinese short 3.20 s, Chinese
  numbers 4.54 s, Japanese 4.22 s, Chinese/Japanese 4.36 s.
- Revised mixed sample synthesis: 1.151 s; peak allocated VRAM: 1497 MiB.
  Model load: 7.441 s. These are prepared-cache diagnostics, not broad benchmarks.
- Verified the revised mixed file differs from baseline and begins with exactly
  the added 0.3-second zero-PCM prefix. Actual audible onset may include further
  model-generated silence and must be assessed by listening.
- Preserved the original WAV/report/receipt in ignored diagnostic storage.
  Because the operator confirmed hearing the original and requested a revision,
  reset only this sample's confirmed-send marker for a fresh attempt. No uncertain
  marker was cleared. The revised private send returned a successful message ID.
  The old message was not recalled, allowing comparison.

## Limits, rollback and next checkpoint
Human feedback on the revised version is pending; generation success and duration
do not prove preferred pace or prosody. No group enrollment or private automatic
conversation was enabled. No bridge/speech service restart was performed here.
Use speed 1.0 and lead-in 0.0 to reproduce baseline, retaining the prior sample.
Code baseline: 6de8b85. This phase's commit contains only pacing/config/tests/docs;
live identifiers, receipts, model files and generated audio remain untracked.
