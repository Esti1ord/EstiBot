# Phase 9: Response-to-voice latency probe — 2026-11-03

## Goal and baseline
The operator accepted Japanese playback quality and requested approximate time
from answering to generated voice. Baseline 62d0bd8 uses Japanese-only scripts,
gain 16 dB with peak limiting, speed 0.85 and a 0.3-second lead-in. Keep these
settings fixed. Measure model response, GPU initialization, synthesis and private
send confirmation separately, rather than treating audio duration as latency.

## Method and scope
Use one invented short comfort request, no real chat history. Resolve the same
standard direct model route as the intended legacy deployment via model_routing,
including configured token/reasoning/timeout settings. Run answer_agent.run with
its real voice tool schema/policy, synthetic Targets, no data tools, a 60-second
answer deadline, at most three rounds and a 16384-token total budget. The diagnostic
wrapper uses native_chat.complete with the configured primary timeout and fallback
route; this successful run did not exercise fallback. Text acceptance was a simple
nonempty check: this probe does not measure production final guards or context work.

Time with monotonic clocks, starting immediately before answer_agent.run. After
the spoken script is available, launch the separate speech Python process, load
the real GPU engine, synthesize the accepted script and validate the complete WAV.
Use CUDA synchronization around inference. Save the first WAV to the unused short
probe slot, then invoke the existing authenticated private-send CLI exactly once.
The fixed peer and absence of any prior marker were checked before the run.

After sending, synthesize the identical script twice more in the same process.
These two warm runs are local only; they do not generate new model answers or
send more messages. Report warm end-to-end time as a sum estimate using the one
observed model phase and send phase, never as an independently measured live turn.
The warm timings benefit from the same script/cache and are not a diverse workload.

## Results
| Stage | Seconds |
|---|---:|
| Answer/script generation, two primary gpt-6.1-sol calls | 7.960 |
| First / second model call | 3.992 / 3.968 |
| GPU engine load | 7.445 |
| Speech process imports plus engine load | 8.938 |
| First synthesis and WAV validation | 3.748 |
| Warm synthesis 1 / 2 | 2.185 / 2.182 |
| Private-send CLI through successful platform receipt | 1.224 |
| Continuous cold run: answer start to WAV ready | 20.668 |
| Continuous cold run: answer start to successful send receipt | 21.893 |
| Estimated warm total: 7.960 + mean(2.185, 2.182) + 1.224 | 11.367 |

All three audio outputs were valid and 12.64 seconds long. Peak allocated VRAM
was 1498–1499 MiB. Model calls consumed 76 and 49 output tokens respectively.
The first sample was confirmed sent; no old message was recalled and no retry
was performed. GPU process exited normally after its three runs.

## Interpretation and limitations
For this short answer, once the spoken script exists, warm synthesis took about
2.2 seconds; synthesis plus observed sending takes about 3.4 seconds. The current
one-shot setup took about 22 seconds from answer invocation to send confirmation.
A resident worker is estimated around 11 seconds under the same model latency.
No resident service was installed or enabled by this measurement.

This is a component-integrated diagnostic, not QQ inbound-to-audible playback
latency. It excludes incoming event/network delay, live group queue/history and
tool retrieval, production content/finalization guards, and recipient download
or playback delay. The send number includes CLI startup, loopback request and
NapCat acknowledgement, not proof of when the recipient could first hear sound.
One model conversation and two identical warm repetitions are insufficient for
percentiles or a general latency promise. Prompt length, generation rounds,
fallback, output length and GPU contention can change results.

## Privacy, reproduction and next checkpoint
No group speech or automatic private replies were enabled; no live bot restart,
model switch, prompt optimization or runtime implementation change occurred.
Model input was invented. Credentials stayed in environment/config and were not
printed. Private identifiers, scripts, WAVs and receipts remain outside Git.
Local diagnostic sources and reports are preserved under ignored
deploy/voice/.runtime/diagnostics/latency-japanese. The temporary orchestration
entry was /tmp/esti-voice-latency-model.py, run with venv/bin/python; it invoked
the speech environment and existing private_smoke.py. The send marker prevents
repeating this dispatch. Reproduction requires a separately authorized fresh
playback attempt; never reset an uncertain marker.

No code rollback is needed; the probe processes exited. Keep the successful
receipt and local measurements. The next latency checkpoint, if requested, is a
resident-worker trial with several distinct scripts and later a scoped live-input
measurement. This phase does not authorize group enrollment or private auto-reply.
