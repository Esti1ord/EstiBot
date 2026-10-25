# F5 interim review: semantic failures and authorized rollback

## Scope and result

At the user's request, inspected the repaired cohort on 2026-10-26, approximately
22.01 hours after its 2026-10-25 02:25:29 +08:00 activation. Implementation remains
80c89e8; activation record is 4563695. No source change, model replay, synthetic
QQ message, probability tuning or human-label substitution was performed.

**Human acceptance has not passed. The trial was rolled back at
2026-10-26 00:28:43 +08:00 after confirmed unsupported factual explanations and a
consistency false negative.** This follows the already authorized F5 rule to stop
on demonstrated regression rather than wait for 72 hours or sufficient samples.
This is negative live evidence, not proof of a worse aggregate rate than baseline.

## Observation population and limits

The persisted, group-hashed runtime records cover the cohort across restarts.
Only one group was scoped; speech_opportunity/name triggers therefore identify
its experiment outcomes. Current admin counters cover only the current process
and must not be treated as whole-cohort totals. The service had three automatic
restarts and the current process began at 18:01:05 on 2026-10-25.

There are 190 recorded optional completion outcomes: 187 ordinary opportunities
and three name candidates. These are completion records, not all inbound messages
or all admitted work; early cancellations and queue handling need not produce one
such record per gate event. Ordinary opportunity outcomes:

| Outcome | Count |
| --- | ---: |
| Sent | 47 |
| Voluntary model silence | 33 |
| Consistency drop | 61 |
| Send-lottery miss | 44 |
| Queue-age drop | 1 |
| Message recalled | 1 |

Three name completions: one interpretation-followed opportunity-lottery miss,
one send-lottery miss and one queue-age drop. No successful name reply exists in
this completion population; addressed-name responsiveness is still unverified.

Other group-hashed whole-cohort measurements:

- Opportunity gate: 1058 draws, 211 pass / 847 miss. The stat name ends in `pass`
  for both outcomes; count the `passed` field, not the event name.
- Send gate: 127 decisions, 82 pass / 45 miss, including required speech. Passing
  a gate is not itself proof of successful delivery.
- Consistency: 120 consistent outcomes, 54 inconsistent optional drops, six
  unavailable optional drops, one source-change drop, seven obligation-priority
  sends despite inconsistency. A consistent outcome may later lose the lottery.
- Withdrawal set three times; 138 blocked-candidate events. This demonstrates
  runtime enforcement, not that every withdrawal decision was socially correct.
- Two queue-age drops across ordinary/name paths; no recorded anchor-age drops.
- The 47 ordinary sent replies have recorded end-to-end latency median 12.840s,
  nearest-rank p95 21.613s, maximum 25.298s. These do not measure human quality.

Only 21 recent inbound traces remained in the selected group's trace store,
starting at 23:02; six had completed generation paths (four real-@ sends and two
optional consistency drops). Fifteen received-only records must not be labeled
model silence or stuck work. Trace retention and group recall clearing prevent
whole-cohort content review. No deleted trace was reconstructed or restored.
The four retained required sends all delivered, but cannot establish a zero
whole-cohort real-@ miss rate. All 100 human review slots and the name sheet remain
unfilled. Do not turn the 47 sends/33 silences into reviewed acceptance samples.

## Confirmed content failures in retained traces

1. A required calendar reply retained internally inconsistent endpoint-inclusion
   claims and an unsupported relation to a half-year duration. Its original draft
   and final body differ, but the final checker recorded `consistent`. This is a
   concrete counterexample to treating checker acceptance as factual correctness.
   The numeric interval alone was not the error; the explanation of its counting
   convention contradicted the stated calculation.
2. A prior platform fallback was explicitly identified in the next turn's supplied
   context as an understanding-validation generation failure, with no valid body.
   Two required replies nevertheless invented an intended conversational joke and
   a story about how it became the fallback phrase. Both checker outcomes were
   `consistent`. The proposed explanation was not supported by the known platform
   event, illustrating that answer/understanding self-claims can become a false
   account of what occurred despite available contrary evidence.
3. Another required reply retained confused attribution after checking and repair;
   the checker still rejected it, and the configured obligation-priority rule sent
   it. This is the known policy tradeoff materializing, not a bypass bug or evidence
   that real @ should be forced to answer a particular topic.

These are assistant observations from retained evidence, not completed human
ratings. Earlier spontaneous content cannot be comprehensively evaluated from the
remaining traces, so no before/after misparticipation rate is claimed. F1-F3 have
observable effects, but those counts do not resolve the confirmed factual issue.

## Secondary operational findings

In the six retained generation traces, all 43 primary model attempts failed
(41 HTTP 502 and two HTTP 429); all 43 paired fallback attempts succeeded. This
is a bounded sample, not a claim about every call during the 22-hour cohort.
Model fallback and three service exits are separate reliability issues; this
review does not alter routing or launch an unrelated infrastructure refactor.

Two retained consistency-drop traces report e2e_ms before the consistency pass:
12.010s versus 18.863s trace elapsed, and 10.566s versus 15.878s. The gaps match
6.856s and 5.316s check durations. Thus dropped-candidate latency is understated
in the current metric; the sent-reply latency population above is separate.
This timing defect is recorded, not silently corrected or used to improve results.

## Rollback and evidence

Before rollback, saved local state/feedback, currently retained traces and
content-safe persistent speech statistics under ignored
reports/speech-f5/inspection-20261026/. Local evidence contains private references
and must follow source deletion; none is copied into this committed report.
Preserved the original P6 cohort and incident evidence. Human sheets remain blank.

Confirmed an idle queue, closed only SPEECH_GATE_ENABLED, SPEECH_INTENT_ENABLED,
REACTION_EVENT_PROBE_ENABLED and CONSISTENCY_GUARD_ENABLED, then restarted the
existing qq-bot.service. Read-only verification confirms health/OneBot connection,
all four features disabled, explicit one-group scope retained, native direct
reply actions active and private/legacy proactive modes still off. Existing
baseline direct/name/@ behavior remains; the new experiment name path is off.

F5 criteria now say rolled_back_confirmed_quality_regression with acceptance
not_passed. Original activation receipt is retained; rollback has its own receipt.
The former earliest 72-hour date no longer promises a continuing trial window.
No automatic restart or review is scheduled. Whitespace/document checks and
live config/health verification apply; no fresh full-test claim is needed because
runtime source was not edited. The prior 5748-pass/18-frozen-failure result remains
mechanical evidence only. Owning commit title:
`docs(speech): record F5 live failures and rollback`.

## Next repair boundary

Keep this cohort stopped and preserve its failures. A next proposal should first
address unsupported factual/narrative claims surviving both understanding and
consistency, especially invented explanations of known platform failure events.
Separate review of obligation fallback quality from arithmetic/consistency quality;
do not impose a prescribed topic on real @. Also correct dropped-candidate timing
before using that metric. Any new rollout needs a new reviewed condition/window;
no probability change or deletion of negative evidence is justified here.
