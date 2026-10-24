# P6 live regression: inappropriate spontaneous participation and rollback

## Goal and trigger

On 2026-10-24 the user reported clearly ill-timed and off-topic spontaneous
speech in the approved test group. Inspect the actual local conversation traces,
preserve negative evidence and apply the previously agreed regression rollback.
Baseline implementation: 4e57870. This phase introduces no new behavioral variable
and does not restart the experiment or reinterpret the acceptance criteria.

## Evidence and findings

Read-only local admin review captured the latest 50 trace summaries and inspected
their 11 successful sends: seven ordinary speech_opportunity turns, four real
platform @ turns and zero speech_name_mention turns. This is a bounded incident
sample, not the whole experiment or an unbiased acceptance-rate estimate.

The traces establish these failure categories without requiring model replay:

1. Casual remarks and ambiguous minimal messages were expanded into unsolicited
   advice or banter. A valid point structure and a model-chosen has_point=true
   did not establish that speaking was appropriate in the current conversation.
2. A real-@ request to stop received an acknowledgement, consistent with the
   required-speech contract. Another optional reply followed about nine seconds
   later. Later context also included the bot's commitment to withdraw, yet
   optional generation continued. The problem is subsequent participation, not
   the required acknowledgement itself.
3. Optional work could wait 51.077 seconds in the queue and take 60.640 seconds
   end to end. Generation could continue a stale conversational turn while the
   group had moved on. This warrants a freshness rule for optional candidates;
   latency alone is not asserted to explain every inappropriate reply.
4. Some final bodies turned unresolved circumstances into confident assertions
   or changed a relationship between the people described. Mechanical source
   validation did not guarantee semantic fidelity.

The inspected spontaneous failures used the ordinary opportunity route. There
is no evidence in this sample attributing them to name-call lottery exemption.
No claim about all name calls or a complete false-participation rate follows.

## Code-level diagnosis and next repair boundary

answer_agent.run disables the old participation_required path in opportunity
mode because its old boolean represented invitation. The resulting path allows
plain body generation after intent, with optional skip_reply, but does not
require a distinct explicit model decision that participation is worthwhile now.
This is a concrete weakness of the implemented participation contract.

The pre-send callback revalidates switches, scope and deletion epoch and applies
the draw. It does not enforce a cross-turn withdrawal decision or expiry of an
optional turn as the conversation advances. Existing context did contain the
stop request; this cannot be explained solely by missing history.

Next work should first restore an explicit model-owned participation decision
without reinstating an invitation prerequisite. Withdrawal continuity and stale
optional work require separately testable handling. Preserve real @ speech,
semantic name review, truthful addressing and source boundaries. Do not substitute
lower probabilities, keyword vetoes or voice tuning for these behavior gaps.
No new live trial is authorized merely by this diagnosis or mechanical passes.

## Rollback, privacy and preserved records

Captured private state, feedback and trace snapshots before restarting. Closed
SPEECH_INTENT_ENABLED, SPEECH_GATE_ENABLED and REACTION_EVENT_PROBE_ENABLED in
the existing local configuration, retaining the explicit single-group scope.
The native prerequisites and other groups' configuration were not changed.
Restarted the existing service with an empty queue. Read-only admin checks confirm
all three experiment features inactive, scope count one and OneBot connected.
The legacy PROACTIVE_ENABLED flag is false. Existing baseline direct/name/@
behavior remains available; the new experimental name flow is disabled too.

Private incident evidence lives under ignored reports/speech-p6/incident-20261024/.
Criteria and deployment receipts now mark the cohort rolled back for reported
regression. Previous cohort records and existing human labels are preserved.
No private identifiers, raw messages, prompts or trace keys are recorded here.
No provider replay, new model request or QQ post was made for the investigation.

## Validation and conclusion

This change consists of local feature rollback, read-only incident inspection and
this research record; runtime source is unchanged, so no fresh full-suite claim
is made. The prior 5639-pass / 18-frozen-failure regression result remains purely
mechanical evidence and cannot establish live suitability.

The user-reported regression is confirmed by the inspected examples and triggers
the agreed rollback independently of the unfinished three-day/100-sample quota.
Human acceptance has not passed. Keep the cohort stopped and the failure evidence
intact; do not reset it to collecting or restart the clock to erase the result.
The owning documentation commit records this rollback checkpoint, with 4e57870
as the tested code baseline. P6 and the overall behavioral objective remain open.
