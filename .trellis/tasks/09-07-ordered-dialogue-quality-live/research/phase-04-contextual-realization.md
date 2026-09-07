# Phase 04: contextual language realization

## Goal, baseline and single variable

Baseline b0d0b1f includes focus, evidence, contribution floor and the empty-history
repair (aea006a). Participation, current task, author relations, evidence and
model are now fixed for this slice. Add only a fixed realization instruction:
answer the requested point first, avoid unnecessary paraphrase, conclude when
the point is complete, and use advice/clarification only when needed.

This is independent from the older frozen language-realization Shadow; no old
challenge, gate, model self-rating or peer-persona content is reused. The user
authorized continuous direct live evaluation without waiting at each phase.

## Design and boundaries

Extend the existing exact-boolean ResponseDiscipline with `realization`, selected
by independent default-off DIALOGUE_REALIZATION_PROMPT_ENABLED. Preserve the same
identity allowlists/rollout gate and trusted fixed-rule projection through every
compiler. No runtime content becomes policy, no examples copied from real chat,
and no additional model call, retry, persona/style learning, output truncation or
decision mutation. Explicit detailed/list/code requests and necessary factual/
safety content take precedence over short casual phrasing.

The unit avoids a mandatory sentence count, artificial slang, mandatory jokes,
reflexive suggestions and "I understand you" preambles. It cannot guarantee
naturalness or replace human assessment. The existing naturalness guard remains
unchanged, including its existing limitations on long responses.

## Verification, rollback and observation

Compile changed modules and add invented flag/independence/renderer cases.
Run bounded pure compiler configuration checks, then restart and inspect actual
enabled flags, bridge health and OneBot online status. No offline generated-output
study, artificial QQ message, sealed fixture or provider probe. Disable only the
realization switch/restart to restore the preceding three improvements.

Observe safe live prompt metadata and natural dialogue before claiming outcome
improvement. Freeze the deployed implementation checkpoints; broad semantic
thread inference, perfect factual calibration and complete social competence
remain unproven, not implicitly completed by this sequence of code changes.

## Results

Implemented the independent exact realization flag in ResponseDiscipline and
runtime gating. Static compilation and six pure combined compiler configuration
smokes passed: each active rule once, unchanged silence markers, and realization
can remain active with evidence disabled. No provider/send calls in these checks.
Invented independence cases added and syntax-checked, not run as a separate
pytest phase. No model self-rating or generated-output comparison occurred.

Enabled the private realization switch and restarted. Final running process had
identity, focus, evidence, value and realization enabled; bridge health and
OneBot online/good passed, with zero automatic restarts in the final check.
Task context validation and diff checks passed. Existing unrelated WIP remains
untouched; deployment is from the worktree, not a clean artifact claim.

A bounded two-megabyte bridge-log inspection did not find new focus/discipline
prompt records or contribution suppression records. The initial probe needed
correction to unwrap the logger's `event` object; the corrected reader parsed
8572 records but still found no target records. No startup boundary was present
in that log slice, so this is not a since-deployment zero-traffic/error-rate
estimate and cannot establish that a natural reply has used every feature.

All four planned implementation slices are now deployed. Their effect remains
unmeasured: do not claim perfect thread resolution, calibrated factual accuracy,
or human-rated naturalness. Keep natural-flow review open and the broader goal
active; any further substantive adjustment should follow observed failures.
