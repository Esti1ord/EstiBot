# Compression latency: model-selected draft reuse

2026-10-09. The user explicitly consented to enabling the extra editing request
to the configured API and asked whether it significantly increases reply time.
Baseline is the initial compression checkpoint `99c7b05` (not activated then).
The earlier blocked-activation record remains preserved.

## Hypothesis and sole behavioral variable

An already compact necessary long answer need not be generated a second time.
Let the editor choose exactly `[[KEEP_DRAFT]]` when no deletion is warranted;
consume that marker and reuse the accepted draft. The model still edits every
successful draft and decides which details are necessary. No length threshold,
shortening ratio, topical veto or new tool/planner is introduced.

The marker acts only when it is the entire trimmed output. Literal embedded
markers are ordinary text. Truncated/error/tool-call responses cannot invoke it.
Existing guard, source cleanup, CQ envelope and single-send/storage owners remain.
The accepted original is reused directly; no new draft or hidden content is exposed.

## Paired conditions and results

Four invented cases compare the initial full-echo policy and the new keep action.
Hold destination, model, credentials, question/draft bytes, thinking off, output
tokens and a 12-second request deadline fixed. Alternate ordering by case. One
call per condition/case; eight total calls. Do not replay real archives or send
QQ messages. The question/draft contains only invented prose, records and code.

| Case | Draft characters | Full-echo latency / tokens | Keep-action latency / tokens | Necessary content checks |
| --- | --- | --- | --- | --- |
| Concise | 12 | 0.97 s / 8 | 0.62 s / 6 | Passed |
| Repetitive conditions | 2910 | 0.73 s / 36 | 1.06 s / 36 | Passed; both output 60 characters |
| Necessary full code/data | 4190 | 5.43 s / 1958 | 0.82 s / 6 | Exact original code/data retained |
| Necessary independent steps | 1410 | 2.14 s / 720 | 2.75 s / 768 | Requested field/scope labels retained |

Long-code draft reuse saved 4.61 seconds and avoided 1952 generated tokens in that
case. This is not a universal speedup: the two genuinely edited cases were slower
on this run. New-condition observed latency was 0.62–2.75 seconds. Mean was 1.31 s
(baseline mean 2.32 s), but four nonrandom invented cases do not establish traffic
percentiles, reliable model preference or a production-average latency claim.
Most of the gain was in avoiding needless regeneration of required code.

The test driver is `/tmp/qq-hermes-compression-latency.py`; aggregate results are
`/tmp/qq-hermes-compression-latency-report.json`. Controls use the initial tracked
policy extracted from `99c7b05`; the driver swaps only that system policy while
using the same request/response owner. Fixture contents stay in temporary storage,
not this research record. Content checks verify scope/conditions/units/missing
information handling, exact required-code preservation, and all required step
field/scope labels. They are narrow mechanical checks, not a semantic guarantee.

## Delivery budget and validation

Separately, choose an 8-second production editing deadline to bound the user's
additional wait. No retry, tool call or reasoning request is added. Timeout cancels
the editing request and preserves the original draft. This limits the editing
network wait rather than response length; local cleanup and scheduling can add
minor overhead. Parent cancellation still propagates. Even eight seconds can be
noticeable for a simple chat reply, and network latency can vary.

Code/example/spec defaults are synchronized at 8 seconds with the unchanged
1–30-second configuration clamp. Rollout changes only the two editing keys.
The earlier three provider cases and 371-test validation remain valid baseline
evidence. New tests prove whole-output marker interpretation, unchanged long
draft reuse without regeneration and embedded-literal behavior. The focused
marker/answer/search/send regression passed 128 tests in 11.26 s; final checks
also include admin after the deadline update. Exact result is in the rollout note.
Compilation and source whitespace checks are required before activation.

## Activation, boundaries and rollback

The user's explicit consent resolves the prior automatic-review blocker; no new
permission question is necessary. Preserve unrelated configuration, existing
dirty work, group/secret/deletion boundaries and disabled private/proactive speech.
Reload only the bridge with its NapCat post hook temporarily suppressed/restored.
Verify effective compression, eight-second deadline, no character cap, health/WS,
unchanged NapCat start time and unchanged non-target configuration.

Immediate rollback is compression off. For authored code rollback first reverse
`docs/answer-compression-latency-rollback.patch`, then the initial compression
patch, checking each before application. Do not reset entire dirty modules.
Natural traffic and user feedback, rather than these four cases, must establish
whether the remaining extra wait is acceptable and whether edits preserve nuance.
