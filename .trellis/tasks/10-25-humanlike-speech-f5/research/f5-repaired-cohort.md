# F5 — repaired speech cohort and human acceptance boundary

## Goal, authority and conditions

The user delegated the pending choices and requested implementation to the end of
the repair plan, including its scoped restart. Prior explicit group authorization
and the accepted human criteria still apply. No further per-phase approval is
required for this execution. This phase activates F1-F4 together after their
separate implementation checkpoints; it is not an ablation isolating each fix's
individual online effect. It adds no new behavior, probability or model variable.

Chosen pending values: a committing choose_delivery turn may send its withdrawal
statement; subsequent optional candidates are blocked. Recommend 10 minutes when
the model elects withdrawal without a requested duration; omitted structured field
still does nothing. Queue age and anchor age limits are each 30 seconds. Real @
requires speech without prescribing topic/addressee. Names remain model-interpreted
optional candidates and do not bypass withdrawal, freshness or consistency.

## Review protocol and frozen baseline

Keep `reports/speech-p6/` unchanged, including its rolled-back cohort, incident
artifacts and labels. Its 35 private files are fingerprinted before this rollout.
Use separate ignored `reports/speech-f5/` for new criteria, 100 blank review slots,
a separate names sheet, private configuration backup and deployment receipts.
Identifiers and raw conversation are not committed in this record.

The previous human thresholds remain point correctness >=90%, reasonable
voluntary silence >=85%, spontaneous misparticipation <=10%, real-@ missed speech
0%, mean naturalness >=3.5/5. At least 100 distinct reviewed decisions: 50 ordinary
spontaneous sends, 30 voluntary model silences, 20 real @ cases, across >=72 hours
from the new activation. Report denominators, missing labels, exclusions and
failure notices honestly. The earliest time alone never passes acceptance.

Separate ordinary opportunities, names and real @; do not use addressed-name sends
to fill ordinary spontaneous or real-@ quotas. No invented name quota: missing
real name evidence means unverified. Lottery, withdrawal, stale and consistency
drops are control results, not voluntary model silence. Daily local review is
needed because the existing feedback probe has 24-hour process-local retention.
No assistant-filled human labels or automatic review schedule. Remove associated
local review references when source messages are deleted/recalled.

## Activation and rollback method

Precondition: same-run full suite with zero new failures/errors and exact frozen
research failures, compilation/diff checks, unchanged source fingerprints and a
separate F4 commit. Verify healthy service/OneBot and idle queue immediately before
restarting the existing qq-bot.service. Preserve the explicit single-group scope,
probabilities 0.2/0.5, native prerequisites, model routes, private-off and legacy
PROACTIVE_ENABLED=false. Enable intent, gate, passive probe and consistency only
for that scope; set the two existing freshness options to 30 explicitly.

Read-only local health/admin checks establish active flags in the selected group,
inactivity outside the scope, prerequisites unchanged, connection recovered and
service running. No synthetic QQ messages, corpus replay or provider test calls.
The cohort clock is conservatively based on the verified activation timestamp.
Preserve old evidence hashes; store complete private receipts outside Git.

On activation verification failure, close all four experiment flags and restart.
On any confirmed behavioral regression later, immediately do the same, retain
scope and preserve negative evidence; do not tune probabilities to hide it.
Restore only relevant experiment keys from the private backup when unrelated
configuration has changed. F4 can also be independently disabled, but doing so
changes this cohort's conditions and cannot silently continue its acceptance.

## Outcome and remaining gate

Preparation completed with 100 blank base slots and a separate names header.
Preflight found a healthy connected service, idle queue, all experiment features
disabled, one selected scope and private/legacy proactive speech disabled.
Activation result, exact implementation commit and verification counts follow. Human behavioral acceptance remains pending regardless of
mechanical success; new real traffic, sufficient span, human labels and every
threshold are still required. Do not mix old failed samples into the new cohort.

## Verified activation checkpoint

Activated and verified at **2026-10-25 02:25:29 +08:00**, implementation **80c89e8**.
The service restarted from an idle queue and recovered a connected OneBot.
Read-only health/admin checks passed: one selected group has intent/gate/probe/
consistency active, an outside-scope selector has all four inactive, native
prerequisites and outside understanding unchanged. Private messages and legacy
proactive remain disabled, probabilities remain 0.2/0.5 and both freshness limits
are 30 seconds. All 35 old evidence files still match their original hashes.

Mechanical release gate: **5748 passed / 18 exact frozen failures / 1 skipped**,
zero errors or new failures, reported/accounted totals equal, all 586 source
fingerprints unchanged. Pytest exit 1 is retained, not relabeled success; duration
611.676 seconds. Compilation and diff checks pass. No source changed after this
full run. F1/F2/F3 checkpoints are 8d75e97/c5bda39/b0aba2d; F4 is 80c89e8.

Earliest possible 72-hour checkpoint: **2026-10-28 02:25:29 +08:00**. This is not a
promised acceptance time: all quotas and human thresholds must also pass, with
names assessed separately. The 100 review slots are blank; no quality result is
inferred from activation. Passive reaction compatibility, actual timing, false
positives and human behavioral acceptance remain pending. No automatic follow-up
review has been scheduled.

Implementation and authorized rollout steps are complete; the live review period
is open. This record's owning commit is titled
`docs(speech): record repaired single-group trial activation`. Rollback closes all
four flags and restarts the service while keeping the group scope; the private
before.env and deployment.json retain exact configuration/activation evidence.
