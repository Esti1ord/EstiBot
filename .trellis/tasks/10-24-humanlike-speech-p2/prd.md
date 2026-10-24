# P2: integrate content proposals into the answer loop

## Goal and authority

Implement all of plan 30772bd P2 on baseline 47e0952. The root user goal remains
completion of the entire improvement document; this task is one stage, not a
redefinition of the final objective.

## Requirements

1. Optional SpeechIntent state in answer_agent.run, target binding and source
   invalidation protection matching Understanding.
2. POLICY injection only when the new stage is supplied.
3. Understanding -> sole intent submission -> participation/body ordering,
   invalid revisions, source refresh and stale-partial suppression.
4. Ordinary no-point results are successful silence_no_point with no body and
   content-safe counters. Real-at false proposals must be revised within existing
   budgets; exhaustion follows the existing generation-failure reply path.
   Speaking is required, but topic, target and stance are freely chosen.
5. Accepted point feeds back into the next request as local state, preserving
   existing body/delivery semantics.
6. Existing round/deadline/token/context budgets and finish paths cover the new
   stage. No added request quota.
7. native_chat accepts up to speech_intent.MAX_ARGUMENT_CHARS for the new tool,
   preserving all other tool limits.
8. Default-off SPEECH_INTENT_ENABLED configuration, runtime construction and
   health visibility. Disabled/non-agent paths preserve baseline behavior.
9. REPORT_FRAMING retry text explicitly preserves conclusions and necessary
   evidence while changing tone, using the exact wording in the plan.
10. Mock loop tests, source invalidation tests, disabled parity, budget tests,
    full compilation/regression and a separate research/rollback commit.
11. The design's 32-case human comparison and latency evidence must remain
    explicitly unverified until actual evaluation is available; no model self-score.

## Resolved decision (2026-10-24)

The user confirmed the bounded real-at revision/failure resolution and clarified
that real-at requires speaking only, without prescribing content, topic, target
or stance. Ordinary false proposals still cause immediate successful silence.
This supersedes the earlier pending question; no further approval is needed for
this branch. Existing participation/delivery controls remain unchanged.

## Acceptance

- [x] Native argument limits, including boundaries and unchanged other tools.
- [x] Retry text updated without guard logic changes.
- [x] User resolves real-at no-point conflict.
- [x] Stage ordering, invalid revisions and no-point result implemented/tested.
- [x] Runtime default-off wiring, observability, source lifecycle and parity tested.
- [x] Full required checks and stage record.
- [ ] Separate semantic/human comparison and real-provider latency evidence (not inferred from mocks).
- [x] Independent P2 commit; unrelated working-tree changes excluded.
