# Phase 4: Model-authored Chinese/Japanese script — 2026-11-03

## Goal and confirmed requirements
The user limits speech to Chinese/Japanese, allows mixing within one utterance,
and wants the answering model to separately write the spoken script. Baseline
d008bcd synthesized the normal accepted answer using automatic language detection.
This phase changes the speech representation to ordered model-authored zh/ja spans,
while group voice remains disabled and private playback remains manual.

## Representation and ownership
The existing choose_delivery accepts voice_script alongside output_mode=voice.
Each span has exactly language/text. The immutable script is limited to 32 spans
and 4000 total characters; empty/unsupported alphabetic scripts are rejected.
Model instructions require natural spoken phrasing, preservation of key facts and
uncertainty, and Chinese/Japanese renderings of foreign names. This is not a
semantic proof of faithfulness; human review remains necessary.

The model can select/revise voice/script after participation, without changing
the already chosen recipient, quote or mentions. This reuses the existing answer
conversation and budget, without a mandatory extra generation or classifier call.
Ordinary written text remains separately generated. An eligible script becomes
the actual candidate body and passes the existing output/final-consistency path.
If its local guard rejects it, preserve the accepted ordinary text and disable
voice. If final editing changes it, send the accepted text rather than stale audio.
Synthesis failure falls back to the accepted spoken candidate's text. History and
archive retain what was actually spoken/sent, not the unsent written draft.

## Service and tests
POST /tts now accepts only {segments: [{language, text}, ...]}; old text-only input
is rejected. The worker forces all_zh/all_ja per span and concatenates PCM in
order, retaining one GPU slot and combined duration/byte bounds throughout.
The probe removes the old English-mixed choice and adds Japanese and zh_ja.

291 focused/regression tests pass across voice, private probe, reply actions,
answer agent, outbound, archive, inflight replies, trace, controller and history.
Coverage includes ordinary text differing from the script, recipient locking,
late script selection, language/input rejection, ordered mixed synthesis, guard
rejection, post-generation editing, successful history, fallback and recall races.

## Local GPU diagnostic results
The four invented scripts share one model loaded in 7.041 seconds. Initialization
caches already exist; this is not a pristine install or latency benchmark.

| Case | Synthesis seconds | Audio seconds | Peak allocated VRAM MiB |
|---|---:|---:|---:|
| Chinese short | 3.747 | 2.500 | 1409 |
| Chinese numbers | 1.308 | 3.680 | 1499 |
| Japanese | 0.902 | 3.400 | 1498 |
| Chinese then Japanese | 1.212 | 3.520 | 1497 |

All WAVs validate. File validity is not evidence of pronunciation, timbre or
semantic quality. No live model-generated script or QQ playback has been tested.
The historical phase-3 English-mixed result is retained as diagnostic evidence,
but is no longer part of the supported speech scope.

## Boundaries and next checkpoint
No group enrollment, private conversation handler, extra event consumer, service
restart or QQ send. Reference selection and generated audio need human listening.
The running bridge still has the earlier private-probe sample registry until
reloaded. The old English sample was moved out of its active sample directory
into ignored diagnostic storage, so that old entry cannot send it. Code/template/tests/docs are in this
checkpoint; local models, samples and recipient config remain ignored by Git.
Rollback is to leave group voice disabled and remove private probe config; the
prior inference commit is d008bcd. Concurrent repository work advanced HEAD to
2075863 during this phase; 1fa8f4e already captured the initial runtime script-selection
and stale-script guard hunks. This checkpoint preserves that work and adds the
remaining script modules, tests and validation. Returning to d008bcd would restore the old broader
text API, so it is not a compliant rollout without the language/script restriction.
