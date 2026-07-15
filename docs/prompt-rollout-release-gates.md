# Prompt rollout release gates

Phase 10 uses aggregate-only evidence. The tracked threshold version is
`prompt-rollout-v1`; runtime configuration cannot override it.

- The artifact declares `current_stage`; every stage from `0` through that stage
  must contain exactly one control and one treatment category, each with at least
  100 observations and at least 20 proactive candidates.
- Blind A/B needs at least 100 judgments, a treatment preference margin of at
  least 10%, a confidence lower bound above zero, at least four independent
  raters, unique cases, balanced rater load, balanced left/right order globally
  and per rater, and zero hard-rubric violations.
- AI/report phrasing and unnecessary disclaimers must each improve by at least
  two percentage points. Reply act, addressee, factual/search, privacy, safety,
  and transport failure rates may not regress.
- Inappropriate mimicry must stay at or below 2%; proactive interruption must
  stay at or below 3% of proactive candidates.
- Treatment prompt-size p95 may not be `oversize`; direct-latency p95 must stay
  below the `ge_2000` bucket.
- Rollback, reset, and migration drills must all pass.

Repository fixtures are synthetic and therefore always return
`insufficient_evidence`, even when their counters satisfy every numerical gate.
Only an explicitly approved aggregate live artifact may produce `pass`.
The artifact label alone is insufficient: the offline CLI also requires the
operator to pass `--approve-live` (or `--approve-human` for blind ratings) at the
decision boundary.

## Current gate state

The active deployment remains `insufficient_evidence`.

- Stage 0 is live as legacy control plus metadata-only social_v2 shadow.
- The final review-time snapshot contains only 23 naturally occurring direct shadow
  observations.
- All 23 shadow compositions succeeded. Live control recorded 22 accepts, one
  retry, and no direct failure; hard false-refusal/privacy/safety/artifact/
  transport outcomes remained zero.
- Prompt delta was 22 `much_smaller` and one `smaller`.
- There is no Stage 1–4 evidence, live treatment sample, approved human artifact,
  latency/prompt p95 sample, or meaningful proactive sample.

These initial counts establish deployment health only. They cannot satisfy the
100-per-variant stage minimum, blind A/B requirements, or production acceptance.
