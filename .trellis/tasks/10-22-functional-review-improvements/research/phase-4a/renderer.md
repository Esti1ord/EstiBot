# Phase 4A / M4: transcript rollout compatibility

Entry rollout enums lacked transcript_v1 although the direct compiler/config
normalizer supported it, making otherwise valid rollout settings invalid. Add
the missing enum and typing member. Extract the existing direct transcript
construction into one runtime helper reused by live and shadow compilation, so
selecting a transcript candidate actually invokes that compiler. Existing direct
history/identity/quote/editor inputs remain owned by the same runtime ports.

115 regressions pass across renderer selection (legacy/envelope/social/transcript),
stable/shadow/rollback, invalid enum handling, real direct compiler, transcript
focus/transport, policy and rollout tests. Transcript remains a direct compiler;
this change does not add a proactive transcript product or enable proactive
speech. No provider calls, persisted changes, deployment or commit.

Stage-entry-relative implementation.patch, verification.json and reverse check
provide rollback evidence. Runtime overlaps later patches: undo later stages
first. Frozen research gates remain unchanged.
