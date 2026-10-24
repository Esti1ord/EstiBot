# P6 preparation: explicit experiment scope, no live activation

## Goal and current gate

P6 requires an explicitly selected test group and human acceptance criteria before
visible activation. Those inputs are still pending. This preparation on baseline
04f706a completes the independent scope wiring so activation can preserve other
groups' behavior. It is not the live experiment and does not complete P6.

## Baseline, variable and implementation

Earlier P2/P3 switches were global. Setting other groups' engage probability to
zero would suppress their legacy name/reply candidates instead of preserving the
baseline. The one new variable is optional SPEECH_EXPERIMENT_GROUP_IDS, shared by
speech intent, both lotteries and the feedback probe; it does not grant group
membership, access data, change model routing or enable native prerequisites.

The existing group-ID parser is reused. Blank means the earlier global-switch
semantics (the feature switches still default false). A supplied nonempty list
selects its valid positive IDs; an invalid nonempty list selects no groups,
never all. Admin state exposes scoped/count and effective activation for the
selected group, not the raw scope list. Shared tests force the scope blank before
imports so private deployment settings cannot select synthetic fixtures.

Runtime applies scope when constructing intent and its automatic understanding,
at opportunity admission, before send and at all feedback observation/report
boundaries. Removing a queued optional event's group from the in-memory scope
cancels it at dequeue/model availability/send wait. Out-of-scope real @ keeps the
old required reply path without the new intent stage; standalone understanding
retains its existing global switch. Out-of-scope ordinary messages retain their
legacy candidate/proactive rules. No prerequisite or old proactive switch is
turned on by this scope selector.

## Privacy, rollback and observability

No messages, raw group identifiers, prompts or criteria are recorded here. Scope
values belong in local configuration, not this research document. No new provider,
search, archive or QQ action is added. All observation data remains under P5's
bounded, group-separated, content-free contract. No service has been restarted
and no live flag/scope/probability has been changed.

Rollback closes SPEECH_GATE_ENABLED and SPEECH_INTENT_ENABLED (and the probe if
it was enabled), while retaining the explicit scope value. Clearing the scope
alone restores earlier global-switch semantics and is not a rollback procedure.
Reverting the preparation commit restores 04f706a; deployment rollback must first
close the feature switches so reverting scope cannot broaden an active experiment.

## Tests

The scope tests were installed before implementation and initially failed
(/tmp/qq-hermes-p6-red.log). After wiring, 62 boundary/regression tests passed in
11.51 seconds. Added scope-removal-during-send-wait and unchanged-prerequisite
checks brought that run to 65 passes in 11.57 seconds. Standalone-understanding
compatibility expanded the final scope module to **15 passes in 3.20 seconds**.
Python compilation and git diff --check pass. Full prescribed regression is
running. All model completions and sends are mocked, using invented groups only.

## Concrete remaining P6 procedure

1. Obtain the user's test group(s), human thresholds and minimum review sample
   size. Freeze them privately before starting; the assistant does not choose or
   auto-fill human gold/acceptance criteria. The async input request remains open.
2. Read the current nonsecret runtime readiness. Native agent/actions must already
   be available; do not enable them globally just to bypass scope. If they are
   off, group-specific prerequisite support needs its own scoped implementation
   before activation, not an unreviewed change to other groups.
3. Configure the approved explicit scope and unchanged p_engage=0.2/p_send=0.5;
   enable intent/gate only for that scope. Enable the optional feedback probe for
   the same scope when observing reactions. Restart via the existing deployment
   procedure, verify selected-group effective state and an out-of-scope control,
   and retain the prior local configuration for rollback.
4. Observe naturally arriving test-group traffic, latency, mandatory-@ responses,
   voluntary silence/sends and audit control counts. Verify whether live NapCat
   emits the supported reaction notice shape; zero samples remain no evidence.
   Do not externally replay the user-authored corpus without separate permission.
5. The user/group reviewers evaluate point accuracy, reasonable silence,
   misparticipation, missed obligatory replies and human flavor using their frozen
   criteria. Counter distributions/model self-assessments cannot replace review.
   Any demonstrated regression closes switches and preserves negative evidence.
6. Only after these steps and human acceptance may P6/the overall improvement
   document be called complete. Record real results separately from this mechanical
   preparation, without private group IDs or raw content.

The commit owning this document is the preparation checkpoint; 04f706a is its
exact baseline. Human/API latency evidence remains unmeasured, and the root
improvement objective remains unfinished until the live/human gate passes.

## Final preparation checkpoint

Full prescribed regression: **5626 passed, exactly 18 frozen failures, 1 skipped**
in 716.76 seconds, exit 1. Same-run classification confirms no unexpected failures
or errors, matching totals and unchanged Python source fingerprints. Evidence:
/tmp/qq-hermes-speech-p6-full.log, .xml, -result.json and -manifest.json.
Required compilation and git diff --check pass. Scope preparation is complete;
P6 live activation, real latency/reaction evidence and human acceptance remain
pending the user-defined group(s) and criteria. This is not overall completion.
