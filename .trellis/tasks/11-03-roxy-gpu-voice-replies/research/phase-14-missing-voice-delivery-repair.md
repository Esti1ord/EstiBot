# Phase 14 — Repair missing voice completion

## Incident and hypothesis

A live /speak request failed before synthesis. The primary answering request
reached its 10-second timeout; configured fallback completed two group-local
retrieval calls and then returned a plain body without choose_delivery. The
answer agent accepted default text delivery as a successful answer, but the
speech command correctly required paired voice fields and issued its failure
notice. The speech service was ready/idle; surrounding voice requests succeeded.
This was a completion-protocol gap, not GPU failure, duration overflow, Chinese
translation send failure or a model-weight problem. Source traces were inspected
locally; private content and identifiers are excluded from this record.

## Baseline, change and scope

Baseline repository head was 84ff71b, including subsequent unrelated runtime
repairs. Modify only native answer voice completion handling and its shared
instruction. Missing voice mode/script/translation can no longer terminate as
successful text. Reuse the existing single completion-repair allowance: retain
observations, close retrieval, request choose_delivery with Japanese script and
corresponding Chinese translation. Repeated absence produces the diagnostic
voice_delivery_missing. Malformed voice controls use the same reminder and repair
allowance. Legacy finish_turn cannot bypass the paired control requirement.

Keep voice control callable when retrieval closes, including the existing final
wrap-up slot. Do not add a wrap-up for missing voice on the final ordinary round,
force tool selection or raise any token/time/round/transport budget. Valid voice
answers take their original number of calls. Ordinary text, model routing,
primary timeout, group enrollment, persona, queue, TTS weights/gain/pacing,
30-second cap and actual sends remain unchanged.

## Validation

240 focused tests passed in 24.91 seconds: voice, command delivery, answer agent,
reply actions, final/empty/budget repair, context capacity and direct inflight.
New regressions cover retained retrieval evidence; absent controls; explicit text
mode; missing translation; exactly one repair; exhausted round budget; voice
control surviving the existing stale-retrieval wrap-up; and recovery through
record send followed by Chinese text. A scripted first completion plus real
model/GPU no-send diagnostic checks actual repair plumbing; results follow below.
Mocks establish contracts, not fallback-model reliability across all requests.

## Privacy, deployment and rollback

No replay or resend of the failed group message. Diagnostic input is invented;
real group prompt handling stays within its existing configured model boundary.
Only aggregate findings belong here. Traces keep existing request ownership and
no new content logging path is introduced. Restart only the bridge after checks;
the speech service is unchanged. Revert the introducing implementation commit
and restart bridge to return to the prior completion contract, preserving all
unrelated working-tree edits and recent database/runtime fixes.

## Follow-up gate

Observe normal /speak use for successful repair or persistent completion failure.
Do not interpret this repair as fixing primary provider latency or broaden model
routing/timeouts. Missing controls at an exhausted budget still fail honestly.
No automatic retry of uncertain platform delivery or group broadcast is added.

## Real repair smoke result

The local diagnostic injected one invented plain-body completion without voice
control, then resumed the configured real answering transport. It recovered a
valid 81-character Japanese script and 50-character Chinese translation;
4 completion transport attempts total (including the injected attempt),
19.189 seconds generation. GPU synthesis completed in 3.106 seconds and returned
15.800 seconds of valid audio. No platform message was sent. This demonstrates
recovery under the existing routing and budgets, not a guaranteed success rate.
Compile and diff checks passed before bridge deployment.
