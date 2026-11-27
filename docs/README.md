# Documentation index

## Maintenance

- [admin-dashboard.md](admin-dashboard.md) — operational dashboard sections,
  refresh behavior, reply diagnostics and counter periods.
- [token-usage.md](token-usage.md) — cache coverage, persistent token accounting,
  reported costs, configured estimates and the admin usage panel.
- [official-deepseek-routing.md](official-deepseek-routing.md) — current official
  model routing, OpenCode retirement, verification and rollback.
- [opencode-proxy.md](opencode-proxy.md) — retired gateway deployment reference;
  historical instructions, not the current production route.
- [input-optimization-plan.md](input-optimization-plan.md) — verified WeiJing
  reference mechanisms and the staged input/cache optimization plan.

- [project-cleanup-2026-10-14.md](project-cleanup-2026-10-14.md) — project-wide
  audit, verified obsolete-file removals, retained assets and recovery steps.

## Architecture

- [structured-memory.md](structured-memory.md) — independent raw archives,
  temporal assertions, daily organization, inference and rollback.
- [codegraph.md](codegraph.md) — canonical module ownership, data flow, trust,
  persistence, external-call and rollback graph.
- [../README.md](../README.md) — project overview, deployment, configuration and
  operator-facing commands.

## Prompt, style and rollout

- [group-role-prompts.md](group-role-prompts.md) — base rules, complete per-group
  character configuration, cognition and shared generation/editing snapshots.
- [group-role-template.md](group-role-template.md) — administrator-fillable
  character structure; no concrete character is predefined.
- [esti-reply-rules.md](esti-reply-rules.md) — actual self mentions require a
  response; context priority and account-aware history retention.
- [group-chat-prompt-evolution-plan.md](group-chat-prompt-evolution-plan.md) —
  Phase 0–10 implementation manual and dependency order.
- [group-chat-prompt-evolution-implementation-audit.md](group-chat-prompt-evolution-implementation-audit.md)
  — implemented contracts, offline evidence and current Stage 0 acceptance state.
- [group-chat-style-admin-controls.md](group-chat-style-admin-controls.md) —
  authenticated style/persona administration.
- [prompt-rollout-operations.md](prompt-rollout-operations.md) — Stage 0
  deployment, inspection, promotion and rollback operations.
- [prompt-rollout-release-gates.md](prompt-rollout-release-gates.md) — tracked
  aggregate release and blind A/B thresholds.
- [chat-naturalness-human-ab-rubric.md](chat-naturalness-human-ab-rubric.md) —
  human rating rubric; synthetic fixtures are not human evidence.

## Participation research

- [paper-innovation-social-role-participation.md](paper-innovation-social-role-participation.md)
  — paper-oriented innovation memo for role-conditioned, risk-sensitive group-chat
  participation and abstention.
- `qq_hermes_bridge/participation.py` — pure candidate eligibility, A0–A5
  feature snapshots, frozen baselines and deterministic ablation arms.
- `qq_hermes_bridge/participation_shadow.py` — default-off, explicitly
  allowlisted runtime adapter that compares threshold-16 A4 with the revised
  role-only A5 treatment from one bounded snapshot. It exports aggregate-only
  admin/Prometheus evidence and never controls production routing.
- `qq_hermes_bridge/social_action_shadow.py` — independently gated fixed-A5-
  speak comparison between the current generic proactive brief and the frozen
  participation-derived mode/addressee/stance/detail treatment. It reuses the
  exact upstream objects, emits aggregates only, and never reaches prompts.
- `qq_hermes_bridge/role_action_shadow.py` — independently gated comparison
  between the exact Phase-02 action and a precommitted immediate-role constraint.
  It preserves unclear-role negative evidence, represents observer as an
  aggregate-only no-action outcome, and never changes A5 speak or production.
- `.trellis/tasks/07-22-runtime-social-role-shadow/research/` — implementation
  and independent-check records for the first approved runtime Shadow phase.
- `.trellis/tasks/07-23-runtime-social-action-shadow/research/` — implementation
  and independent-check records for the fixed-speak social-action phase.
- `.trellis/tasks/07-23-runtime-role-action-reconciliation-shadow/research/` —
  preimplementation freeze, implementation, independent-check, and checkpoint
  records for the role/action reconciliation phase.
- `qq_hermes_bridge/participation_eval.py` — strict aggregate-only evaluator for
  the tracked synthetic participation fixtures, including schema-v5 structural
  validation with a fixed unopened result and no arm execution.
- `qq_hermes_bridge/participation_role_study.py` — fixed-threshold paired A4/A5
  role challenge.
- `qq_hermes_bridge/participation_factorial_study.py` — fixed-threshold 2×2
  attribution of social-role and recent-rejection factors.
- `qq_hermes_bridge/participation_expanded_fixture.py` — deterministic byte
  generation/check for the frozen 270-case schema-v3 challenge.
- `qq_hermes_bridge/participation_expanded_study.py` — exact-hash blind-open
  evaluation with four conditions, five contrasts, factor/family diagnostics,
  failed preregistered gates and held-out group/session clustered intervals.
- `qq_hermes_bridge/participation_final_fixture.py` — deterministic generation
  and byte verification for the untouched 180-case schema-v4 final test. Its
  authoring check calls only A4 at threshold 16 for rejection/observer targets;
  the six later conditions and four contrasts remain unopened.
- `qq_hermes_bridge/participation_role_robustness_study.py` — exact-hash,
  train/calibration-only six-condition selection. Its byte-prefix loader stops
  before the Phase-08 held-out cases and fails on held-out assignments/candidates.
- `qq_hermes_bridge/participation_final_study.py` — preregistered schema-v4 hash,
  manifest, six-condition, gate and clustered-interval evaluator. Its Phase-09C
  result is now immutable read-only evidence.
- `qq_hermes_bridge/participation_probability_fixture.py` — deterministic,
  standard-library-only generation and byte verification for the four schema-v5
  probability partitions and their frozen manifest. Phase-10A executes no model,
  calibrator, condition, probability output or participation decision.
- `tests/fixtures/participation_probability_phase10b_protocol.json` — pre-model,
  hash-pinned Phase-10B amendment fixing the exact 75 primitive features,
  normalization, C4 precedence, decomposed grids, risk-coverage details,
  two-commit parameter flow and no-final-access allowlist. Its SHA-256 is
  `edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca`;
  it produces no probability or model output.
- `qq_hermes_bridge/participation_probability.py` — pure immutable probability,
  model, calibrator, action, metric, bootstrap and parameter-serialization owners
  implementing the amendment without runtime dependencies.
- `qq_hermes_bridge/participation_probability_study.py` — exact-hash development
  loader and C0-C7 orchestration restricted to manifest, amendment, train,
  calibration-fit and selection. Importing it never fits or selects.
- `qq_hermes_bridge/participation_probability_final_study.py` — Phase-10C gate
  skeleton. The valid Phase-10B negative selection keeps
  `AUTHORITATIVE_PARAMETER_HASH=None`, so it returns `parameter_unpinned` before
  any final filesystem access and Phase-10C remains blocked.
- `qq_hermes_bridge/participation_risk_construct_fixture.py` — standard-library-
  only schema-v6 Phase-11A generator/validator for 864 invented cases, 36
  complete groups, 108 globally unique nested sessions and 432 matched pairs.
  It freezes six structural axes, 12 exact axis/scenario intervention contracts,
  disjoint observation owners and zero synthetic normative labels; it executes
  no measurement, condition or final evaluator.
- `tests/fixtures/participation_risk_construct_phase11b_protocol.json` — exact
  pre-implementation Phase-11B measurement specification. Hash
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`
  freezes channel formulas/order, primitive/absence types, R0-R6, metric
  denominators, pair-preserving bootstrap/percentiles, canonical replay, gates
  and lexical final rejection without executing a
  measurement or reading a partition. Commit
  `50997b7a1d2e6193cde032b38be34f7afb6ab710` freezes this protocol separately,
  so measurement implementation may begin from that immutable anchor.
- `tests/test_participation_probability_selection_result.py` — regression pin
  for the canonical `selection_failed` hashes, two-attempt audit trail, exact
  reload/recompute state, failed gates and unopened-final boundary.
- Phase-08B found the rejection pattern at `15/15` in train, calibration and
  held-out test, while the observer pattern was `0/15` because A4 was already
  silent. Calibration failed observer/recall/coverage; held-out failed observer/
  recall. The frozen data was not repaired, and the opened held-out split is no
  longer an unbiased future final test.
- Phase-09A froze a new disjoint final fixture before revised-role development:
  10 groups, 30 nested sessions, balanced 60/60/60 labels, exact dataset hash
  `1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253`
  and manifest hash
  `2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c`.
  No A5 or full-condition output has been run on these frozen bytes.
- Phase-09B selected the explicit revised resolver on old train/calibration only.
  Calibration revised-full reached precision/recall `1.0/1.0`, helper/companion/
  banter recall `1.0/1.0/1.0`, high-risk false speak `0.0`, coverage `0.3889`,
  and rejection pattern `15/15`; every frozen advancement gate passed. The old
  held-out split and schema-v4 final test remain unopened by this phase.
- Phase-09C then performed the single committed blind open. Revised full reached
  precision/recall/F0.5 `1.0/1.0/1.0`, helper/companion/banter recall `1.0`,
  rejection/observer patterns `20/20` and `40/40`, and all 13 gates passed. The
  canonical aggregate hash is
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.
  This is synthetic final evidence only, not runtime, real-group, probability or
  human-preference evidence. The opened final artifact is now read-only forever.
- Phase-10A froze 900 new invented cases before any probability model output:
  train `300/10 groups/30 sessions`, calibration-fit `150/5/15`, selection
  `150/5/15`, and untouched final `300/10/30`. The partition SHA-256 values are
  `171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b`,
  `ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214`,
  `0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090`,
  and `ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c`;
  the manifest SHA-256 is
  `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029`.
  Authoring tests forbid fit/predict/calibrate, `participation.decide()`, and
  schema-v4 final modules/artifacts. The Phase-10B amendment was then committed
  and hash-verified separately before model execution.
- Two tracked Phase-10B attempts are retained. Source
  `79402e110e8e277fd8ff0956ee8ea6b225128fee` failed pre-write with
  `reload_recompute_mismatch` and produced no canonical evidence. Corrected
  source `da93d5c74fdd408cbb61ade3c52e8998aff907fc` canonicalized the complete
  pipeline to 12 digits before selection and reproduced it exactly after reload.
- The canonical second attempt exited `1` with `selection_failed`. Parameter,
  result and signature hashes are
  `ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8`,
  `dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff`
  and `0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830`.
  Nine gates passed; high-risk ECE (`0.105016 > 0.08`), C7 risk-coverage weak
  dominance and probability-head nondegeneracy failed. Final access is false.
- The narrow result is that the frozen synthetic risk-label distribution is not
  stably calibratable from the current primitive features. It is not evidence of
  real-group probabilistic participation failure or production behavior.
- Phase-11A therefore freezes a separate observable-construct benchmark before
  another measurement is implemented: 864 cases, 36 groups, 108 sessions, 432
  pairs, six axes, 12 exact intervention contracts and zero normative labels.
  Development/calibration/selection/final hashes are
  `3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39`,
  `c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b`,
  `659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e`
  and `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`;
  manifest hash is
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`.
  No measurement or final evaluator ran. The freeze is committed at
  `41347ce1813fd27b6d4fc31d978fa063090f5945`, so Phase-11B may begin from that
  anchor while final remains unopened.
- The separately committed Phase-11B protocol artifact freezes the exact
  deterministic measurement and ablation rules at hash
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`.
  It fixes six-channel coverage, disabled-target/invariant-output semantics and
  pair-atomic clustered resampling. It authorizes only future development/calibration/selection inputs, keeps
  normative harm typed unknown, and does not authorize a model, probability,
  action, runtime integration or final access. The protocol is committed at
  `50997b7a1d2e6193cde032b38be34f7afb6ab710`; implementation may now begin
  without opening final.
- Detailed implementation records live as separate documents under the active
  Trellis research task. The runtime currently does not import this research
  lane, and no real-message capture or challenger sending is enabled.
- `qq_hermes_bridge/human_annotation_governance_rehearsal.py` — Phase-13 tracked
  evidence envelope around the canonical invented G0–G9 governance owner. It
  binds source HEAD and Phase-13 commits, embeds the complete nested aggregate
  with its bytes hash/signature, rejects synchronized re-sign forgery, and can
  write only the fixed private result path. The unique tracked rehearsal from
  source `13e59bd84b264fb0a95e6121199181a76a2ec2f4` passed G0–G9 `10/10` and all
  `12/12` gates. The retained `0600`, 3085-byte aggregate has SHA-256
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`;
  its read-only regression pins complete outer/nested evidence without rerunning.
  This is invented mechanics evidence, not ethics approval, consent, physical
  deletion proof or pilot authorization.
- `qq_hermes_bridge/participation_power.py` and
  `qq_hermes_bridge/participation_power_rehearsal.py` — Phase-14 invented,
  complete-group power planning and its source-bound one-shot envelope. The
  retained `0600`, 73584-byte result passed 12/12 mechanical gates but every
  P0-P6 recommendation remained `not_reached`; P0 joint power at 20 groups is
  `.5725`. This is sensitivity evidence under frozen invented assumptions, not
  a pilot-derived sample-size decision or human-study authorization.

## Search

- [search-v2-final-audit-report.md](search-v2-final-audit-report.md) — final v2
  architecture and verification summary.
- [search-v2-cutover-rollback.md](search-v2-cutover-rollback.md) — deployment and
  immutable-artifact rollback procedure.
- [search-architecture-refactor-plan.md](search-architecture-refactor-plan.md) —
  historical implementation plan and design rationale.

Intermediate phase notes, the retired v1 configuration rollback, and
point-in-time canary/cutover reports are not retained here after the final audit.
The canary tool remains the canonical way to generate a fresh bounded report
when a new live verification is explicitly required.

## Maintenance and audit

- [main-delta-31cc126-to-3025017.md](main-delta-31cc126-to-3025017.md) — audited
  change report for the latest participation/direct-reply research increment.
- [improvements.md](improvements.md) — still-open deferred engineering work;
  these items remain because the repository has no tracked dependency lock and
  runtime decomposition is not complete.

Retention is based on current ownership and operational value, not file age
alone. A document may be removed when it describes only a completed intermediate
phase, has been superseded by a canonical final document or archived Trellis
record, and has no current tracked consumer. Current architecture, active
research manuals, final audits, rollback procedures, and unresolved work remain.

Major operational documents intentionally contain no live identifiers,
credentials, endpoints, prompts, replies, queries, evidence or private paths.
