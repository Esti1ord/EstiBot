# Phase 01 Checkpoint Completion

## Checkpoint

The first approved runtime participation Shadow phase is stored at implementation
commit:

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
```

Baseline before this phase:

```text
d2209f7c6c8124412bd5e0bf719d89c43b095588
```

The checkpoint adds one default-off, explicitly allowlisted runtime branch that
compares threshold-16 A4 with revised role-only A5 from one anonymized bounded
snapshot. It does not change the production proactive object, queue, generation,
search, prompt, naturalness, or sending policy.

## Verification retained at the checkpoint

- focused and adjacent task suite: `131 passed in 7.15s` on the final main-session
  rerun;
- independent repository suite: `2766 passed, 1 skipped, 18 failed in 396.39s`;
- all 18 failures independently classified as pre-existing language-mechanics or
  package-wide subprocess-independence failures unrelated to the Shadow diff;
- compilation, Trellis validation, staged diff validation, and whitespace checks
  passed;
- independent review found and fixed two fail-open defects before commit: invalid
  non-positive allowlist values at import and failure of the first monotonic clock
  call;
- no user-owned dirty path was staged or committed.

## Current deployment and evidence boundary

The feature remains disabled by default. No service restart, private `.env`
change, opt-in group observation, real-chat research capture, or A5 production
gate was performed at this checkpoint. The only behavioral disagreement evidence
is the two-window authored replay; it is mechanics evidence, not human preference
or natural prevalence.

## Pause and next gate

Work pauses here for user review. The next phase must be separately recorded and
may only collect aggregate Shadow observations from explicitly opted-in groups.
It must not allow A5 to control sending until coverage, latency, privacy, and
independent appropriateness evidence pass a new reviewed gate.
