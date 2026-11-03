# Phase 6: Louder long-form playback — 2026-11-03

## Goal and baseline
The operator heard the pacing-adjusted sample, requested higher volume, asked
whether noise could be removed (otherwise volume only), and requested a longer
test message. Baseline is 358a72e: speed 0.85 and 0.3-second initial silence.
The 4.36-second prior sample measured peak -12.00 dBFS and active RMS -27.54 dBFS,
with no samples at the clipping threshold. Reference peak was -10.62 dBFS and
RMS -28.11 dBFS. Neither measurement identifies the reported noise source.

## Decision and implementation
No denoising is applied: without identified noise or a listening comparison,
filtering could damage the character voice. This follows the operator's explicit
volume-only fallback. No claim is made that noise is absent or removed.
The host has no standalone ffmpeg, so no loudness-normalization result is claimed.

Add local output_gain_db=6, bounded 0..12, using one gain on the whole PCM buffer.
Reduce that gain when necessary to keep peaks at/below -1 dBFS. It preserves
silence and relative amplitudes; it is not per-span compression or hard clipping.
Gain zero bypasses processing exactly. Existing pacing and all limits stay fixed.
The --long smoke option synthesizes a longer invented Chinese/Japanese script
into the existing zh_ja sample slot, avoiding any bridge restart/new send route.

## Validation and delivery
- 48 voice/private-probe tests pass, including quiet amplification, no introduced
  clipping under high input peaks, unchanged zeros and exact zero-gain bypass.
- Actual long sample: 29.32 s; GPU synthesis 9.496 s; model load 7.428 s;
  peak allocated VRAM 1498 MiB. Whole-file peak -2.48 dBFS, RMS -22.13 dBFS,
  no samples at clipping threshold, initial 0.3 seconds verified as zero PCM.
- Different content and duration mean these RMS values are not a controlled
  loudness comparison; the implemented requested gain is 6 dB subject to headroom.
- Prior WAV/report/confirmed receipt were preserved in ignored diagnostic storage.
  The user had confirmed hearing the old sample and explicitly requested another,
  so only that confirmed marker was reset for one fresh send. The new private
  send returned a successful message ID. No old message was recalled.

## Remaining checkpoint and rollback
Human feedback on loudness, remaining noise and long-form pacing is pending.
No group voice enrollment, private auto-reply or service restart occurred here.
No new provider/model/dependency was introduced. Set output_gain_db=0 to restore
previous volume while retaining pace and lead-in. Local identifiers, receipts,
reference and generated audio remain outside Git. Code baseline: 358a72e.
