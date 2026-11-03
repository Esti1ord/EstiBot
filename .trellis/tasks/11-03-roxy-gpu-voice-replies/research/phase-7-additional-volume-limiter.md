# Phase 7: Additional gain with peak limiting — 2026-11-03

## Goal and baseline
The operator still heard noise and requested approximately another 10 dB of
volume. Baseline bdddfd5 used 6 dB gain, speed 0.85 and a 0.3-second lead-in.
Its long bilingual sample lasted 29.32 seconds, with peak -2.48 dBFS and RMS
-22.13 dBFS. A whole-file headroom cap would prevent the requested increase.

## Implementation and controlled comparison
Set the local default gain to 16 dB, bounded to 0..24. Replace whole-file gain
reduction with a sample-peak limiter at -1 dBFS, using 80 ms exponential recovery
and a backward 5 ms anticipatory attack. Each pass only reduces allowed gain.
The complete joined utterance is processed once at its actual sample rate;
zero gain bypasses processing exactly. No dependency or model was changed.

For this playback comparison, process the same previously sent +6 dB PCM with
another 10 dB and the new limiter, avoiding stochastic resynthesis. The previous
sample had not reached its peak cap, so this approximates nominal +16 dB total
apart from intermediate int16 rounding. Future synthesis uses +16 dB directly.
Keep speed, lead-in, script, duration and recipient fixed. No denoising is applied
or claimed. Limiting can alter timbre and amplification also increases noise.

## Validation and delivery
- 49 voice/private-probe tests pass. Coverage includes quiet linear gain, peak
  bounds, transient-local attenuation, smooth attack/recovery, unchanged duration,
  zero preservation, exact bypass and invalid-gain rejection.
- Same-sample RMS increased 8.30 dB to -13.83 dBFS, with peak -1.00 dBFS and
  zero clipped samples. Duration remains 29.32 s; initial 0.3 s remains zero PCM.
  These are digital sample measurements, not perceived loudness or post-QQ codec
  measurements. The configured +10 dB is reduced at peaks by limiting.
- Preserve prior WAV, config, synthesis report and confirmed receipt in ignored
  diagnostic storage. Only the confirmed sent marker was reset after the user's
  playback feedback and explicit revision request. New bytes were checked.
- Connection was online and one private send returned status sent. Do not retry
  automatically. No old message was recalled. Separate processing metrics retain
  the original synthesis report without inventing new GPU inference timings.

## Scope, rollback and next checkpoint
No group enrollment, general private replies, service restart or external provider
was introduced. Runtime identifiers, audio and receipts remain outside Git.
Human feedback must establish audibility and acceptable limiter effects; noise
remains unresolved. Next work should follow listening feedback, not infer success
from peak statistics. Revert to baseline bdddfd5 and restore local gain 6 for the
previous algorithm/volume; gain 0 bypasses all amplification. The whole voice
task remains in progress pending quality and integration review.
