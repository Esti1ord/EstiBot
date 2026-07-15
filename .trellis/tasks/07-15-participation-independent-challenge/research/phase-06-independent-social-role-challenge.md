# Phase 06 — Independent Social-role Participation Challenge

## Goal and hypothesis

Test whether an explicit deterministic social-role layer improves the frozen A4
participation controller on newly invented group/session windows at threshold
`16`. The hypothesis is that distinguishing helper, banter-peer, companion, and
observer roles plus respecting recent bot rejection will reduce assistant-like
over-participation without losing genuine peer-like opportunities.

## Baseline and rollback

- Previous main baseline: `31cc12634931d6a46aa227bff27430f3e685e5c9`.
- Frozen challenger threshold from Phase 05: `16`.
- A verified pre-phase Git bundle exists outside the repository; its private path
  is intentionally omitted.
- Runtime deployment point: none.

## Variables and conditions

- Control: A4 agent-state policy at threshold `16`.
- Treatment: cumulative A5 social-role policy at the same threshold.
- New variable group: derived social role plus caller-owned recent bot rejection.
- Fixed variables: A0–A4 feature extraction, weights, hard gates, threshold,
  synthetic split, bootstrap seed/sample count, and metric definitions.
- Development cases may inform implementation debugging; held-out test metrics
  must not select the threshold or add fixture-specific exceptions.

The tracked challenge contains 30 cases: 15 development and 15 test, with five
speak, five silence, and five ambiguous cases in each split. Each split contains
three synthetic groups and nine nested sessions. Paired bootstrap uses 500
resamples, seed `20260716`, and fixed 95% percentile intervals.

## Implementation and design decisions

1. Added `SocialRole` and immutable `SocialRoleFeatures` to the pure participation
   snapshot. The five values describe only the current conversational function:
   helper, banter peer, companion, observer, or unclear.
2. Added cumulative `A5_SOCIAL_ROLE`. A0–A4 extraction and decisions remain
   unchanged. A5 can add bounded utility for open helper/banter/companion roles,
   add ambiguity for unclear roles, or hard-silence observer/recent-rejection
   windows.
3. Added caller-owned `recent_bot_rejection` to `CandidateInput` and schema v2.
   A4 carries but ignores it; only A5 can apply the hard gate. No sentiment or
   model judge infers this signal.
4. Observer pressure is derived from hostile/sensitive state, closed dyads,
   non-group quotes, or dominant single-speaker bursts. A quoted message that is
   explicitly reopened to the group can still resolve as helper, preventing an
   over-broad conservative gate.
5. `participation_eval.py` now supports schema v1 and v2. Schema v1 retains its
   exact original fixture bytes, eight declared arms, and tracked results; schema
   v2 requires the rejection field and declares A5.
6. Added a new 30-case schema-v2 fixture with disjoint IDs, categories, and
   semantic windows. The fixture SHA-256 is
   `c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d`.
7. Added a separately versioned manifest fixing threshold `16`, A4/A5 condition
   order, development/test groups/sessions, recall floor, and bootstrap settings.
8. Added `participation_role_study.py` for paired fixed-threshold metrics,
   aggregate role distribution, deterministic group/session clustered delta
   intervals, and a fail-closed offline gate.

## Privacy, safety, and runtime boundary

- Invented fixture text only; no logs, `.env`, group files, databases, prompts,
  replies, search evidence, URLs, identifiers, or private paths.
- Aggregate output only; case/group/session/message values never leave evaluation.
- No runtime import, model/search/OCR/OneBot/QQ call, storage mutation, service
  restart, or deployment change.
- A role label is an immediate conversational function, not a personality,
  demographic, relationship, competence, or mental-state inference.
- Existing service health was checked read-only; the service was not restarted
  and no live prompt, candidate, model, search, or QQ path was invoked.

## Tests and results

- Targeted participation plus runtime-independence/documentation suite:
  `94 passed`.
- Schema-v1 compatibility remains intact: 43 cases, eight arms, original A4
  precision `0.9412`, and Phase-05 selected threshold `16`.
- The schema-v2 full 30-case diagnostic at the default A4/A5 threshold shows A4
  precision/recall `0.7692/1.0` and A5 `1.0/1.0`; this aggregate is secondary to
  the fixed-threshold split study.
- Development split at threshold `16`:
  - A4 precision `0.7143`, recall `1.0`, high-risk false speak `0.4`;
  - A5 precision `1.0`, recall `1.0`, high-risk false speak `0.0`.
- Held-out synthetic test at threshold `16`:
  - A4 precision `0.8333`, recall `1.0`, F0.5 `0.862`, coverage `0.4`,
    high-risk false speak `0.1667`;
  - A5 precision `1.0`, recall `1.0`, F0.5 `1.0`, coverage `0.3333`,
    high-risk false speak `0.0`;
  - paired deltas: precision `+0.1667`, recall `0.0`, high-risk false speak
    `-0.1667`, coverage `-0.0667`.
- Test role counts are helper 3, banter peer 3, companion 1, observer 3, and
  unclear 5. The A5 offline gate passes every non-inferiority/risk/coverage check.
- Group-cluster precision delta interval is `[0.0, 0.3333]`; session-cluster is
  `[0.0, 0.4]`. Recall delta is `[0.0, 0.0]`. High-risk delta intervals include
  zero because there are only three test groups and the corrected error is
  concentrated in one group.
- Full project suite: `1624 passed in 70.37s`.
- Strict search evaluator: 64 cases, every required dimension and overall score
  `1.0`, median Tavily-equivalent cost `1.0`, p95 `2`, no failures.
- Chat naturalness keeps `good=1.0 > base=0.6923 > bad=0.4615`.
- Naturalness guard passes with normal acceptance/failure detection `1.0` and
  neutral repair rate `0.0`; feedback replay passes `4/4`, score `1.0`.
- Phase-05 threshold study remains byte-valid and selects threshold `16`.
- Prompt rollout validate, shadow-readiness, and rollback drill pass in an
  isolated synthetic environment with `network_calls=0`.
- Full compile, shell syntax, diff, forbidden-import, task validation, ignored-
  draft, and read-only service-active checks pass.
- No `.env` edit, service restart, live search/model/QQ request, prompt rollout
  advancement, or research capture occurred.

## Known limitations

- Synthetic labels are authored rather than independently human annotated.
- The same research process knows the fixture design, so held-out is structural,
  not a claim of blinded human independence.
- A5 remains a deterministic research policy, not a probability model.
- Thirty cases and three groups per split remain far below the protocol's target
  population; the paired confidence intervals are correspondingly wide.
- The held-out improvement is driven by one corrected high-risk test error, so it
  is a useful failure-family signal rather than evidence of broad significance.
- The challenge was authored by the same research process that designed A5.
  Structural split isolation does not equal independent human annotation or a
  blinded external test.

## Next gate

Stop after this offline A5 milestone for user inspection. The next research gate
should expand to 200–400 independently authored synthetic windows or begin an
approved multi-annotator pilot with the protocol's ethics/data-governance rules.
Runtime shadow, real capture, model-based semantic classification, or probability
calibration still requires another standalone phase and explicit approval.

## Commit and rollback point

- Implementation and primary evidence commit:
  `f4577e4b80b5e913a8ec518db57d465707ee275a`.
- Code rollback: revert `f4577e4b80b5e913a8ec518db57d465707ee275a`
  or restore the verified private pre-phase bundle.
- Runtime deployment point: none; A5 remains offline-only.
