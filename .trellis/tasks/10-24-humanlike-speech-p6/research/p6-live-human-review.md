# P6: single-group live validation and frozen human review

## Goal, authorization and baseline

On 2026-10-24 the user selected one test group and accepted the proposed human
thresholds and sample plan. This clears the input gate in p6-scope-preparation.md.
The group identifier belongs only in ignored local configuration. The code
baseline is c27be26; this phase activates the completed P2-P5 mechanism for that
one group. No model, prompt, budget or probability tuning is part of this phase.

Hypothesis: content-driven opportunities produce worthwhile, natural spontaneous
speech while preserving mandatory speech on real platform @ and other groups'
existing behavior. Real @ prescribes neither topic nor addressee.

## Frozen acceptance criteria

| Human metric | Threshold | Review population |
| --- | --- | --- |
| Point correctness | >=90% | Reviewed spoken replies with an assessable point |
| Reasonable model-chosen silence | >=85% | Reviewed voluntary model silences |
| Misparticipation | <=10% | Reviewed spontaneous sends |
| Missed obligatory speech | 0% | Reviewed real platform @ cases |
| Mean naturalness | >=3.5/5 | Reviewed substantive spoken replies |

At least 100 distinct reviewed decisions spanning at least three days: 50
spontaneous sends, 30 model-chosen silences and 20 real @ cases. Collect at least
72 hours of observation, and retain additional cases if quotas take longer.
Review in chronological order within each stratum; do not select only successes.
Lottery misses are separate controls, never unreasonable model silence or missed
obligatory speech. They do not fill the 100-decision human-review quota.

Labels are human-entered. Empty labels mean unreviewed, never success. An
unassessable point or missing substantive reply is explicitly recorded, with
metric denominators and exclusions reported; it cannot silently become a pass.
A required failure notice counts as speech but remains a visible answer-quality
failure and cannot receive a successful point/naturalness rating automatically.
Report failures separately. Any demonstrated regression triggers rollback and
retention of the negative evidence; do not wait for quota completion to act.

Naturalness anchors: 1 very unnatural, 2 noticeably awkward, 3 acceptable,
4 natural, 5 indistinguishable from an appropriate ordinary group contribution.
No requirement to address the preceding speaker or discuss a prescribed topic
may be added when judging real @ cases.

## Conditions, readiness and controls

Native answer agent and reply actions are already enabled in both local config
and the running service. Health and the OneBot connection are healthy; the
pre-activation queue is empty. Keep those prerequisite settings unchanged.
Set explicit single-group scope, intent/gate/probe enabled, engage=0.2 and
send=0.5 (including explicit per-group values). Other groups retain the baseline.
Use existing service management, then inspect selected-group and out-of-scope
admin state without posting synthetic messages or replaying the private corpus.

## Review storage, privacy and observability

Ignored reports/speech-p6/ holds the frozen local criteria, blank human review
CSV, instructions and deployment receipt. No human labels are filled by the
assistant. Review using the existing local admin traces and original group
context; do not add contentful logging or external review uploads.

The feedback probe retains at most 200 sent records and 200 notices, displays
24 hours, and resets on restart. Review daily; its snapshots cannot serve as a
three-day persistent census. The local CSV retains reviewer scores and references
only. Recall/deletion must remove corresponding local review references too.
Reaction counts and exact short-word signals are observations, not human gold.
No live reaction notice means no evidence of installed NapCat compatibility.
Record spontaneous frequency, end-to-end latency distributions and lottery
control counts separately; no new numeric latency acceptance bound is invented.

## Rollback

Retain a private pre-change configuration backup. Close SPEECH_GATE_ENABLED,
SPEECH_INTENT_ENABLED and REACTION_EVENT_PROBE_ENABLED, retain the explicit scope,
and restart the existing service. Verify effective activation is false and health
is good. Never clear the scope while enabled: blank scope means global selection.
Restore only experiment keys if other configuration has since changed.

## Validation and remaining gate

The baseline full suite recorded 5626 passed, 18 exact frozen failures, 1 skipped
(exit 1), with no new failures. This phase changes local configuration and review
records only; focused scope/send/probe regressions and deployment smoke are
recorded below when complete. Existing unrelated workspace edits are preserved.

Activation is not acceptance. Actual human labels, 72-hour span, sample quotas,
quality metrics, real latency and reaction evidence remain pending. P6 and the
overall improvement objective remain incomplete until live human review passes.

## Activation checkpoint

Activated on 2026-10-24, verified at 14:01:51 +08:00 through local read-only
health/admin requests. The existing qq-bot.service restarted successfully and
the OneBot connection recovered. Selected-group intent, gate and passive probe
are active; an out-of-scope synthetic admin selector reports intent/gate/probe
inactive. Scope count is exactly one, default probabilities remain 0.2/0.5,
native agent/actions and the out-of-scope understanding state match baseline.
No synthetic inbound event, model replay or test QQ message was sent.

Focused regressions: 50 passed in 8.02 seconds across test_speech_scope.py,
test_speech_gate_config.py, test_speech_send_gate.py and
test_speech_feedback_runtime.py. Shell syntax and git diff --check pass.
No runtime source was changed in this activation phase, so the previous full
regression evidence is retained without claiming a new full-suite run.

The local review sheet contains 100 blank slots and zero completed human ratings.
The earliest possible 72-hour checkpoint is 2026-10-27 after 14:01:51 +08:00;
it is not an automatic acceptance or a scheduled background review. Reaction
compatibility and quality/latency conclusions still require actual evidence.
