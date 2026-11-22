# Quality Guidelines

> Backend quality and verification contracts.

## Overview

Core behavior must work from a normal checkout without private gitignored data.
Local runtime data may customize behavior but must not be the only source of a
command or routing contract.

## Scenario: Pytest isolation for private runtime persistence

### 1. Scope / Trigger

- Trigger: a runtime feature can persist private or deployment-owned state and
  ordinary tests import `bridge.py` or call real runtime routing hooks.
- Why: runtime imports intentionally read the ignored deployment `.env`; without
  a shared test override, invented events can mutate live local storage.

### 2. Signatures

```python
# tests/conftest.py, before test-module bridge imports
os.environ["CHAT_ARCHIVE_ENABLED"] = "false"

# Focused integration tests opt in explicitly.
bridge.CHAT_ARCHIVE_SERVICE = chat_archive.ChatArchive(
    tmp_path_config,
    now_fn=fixed_clock,
)
```

### 3. Contracts

- Shared pytest configuration must set the public disable switch before test
  modules import the runtime. `config_utils.load_dotenv()` uses missing-only
  assignment, so the test process value remains authoritative over `.env`.
- Ordinary synthetic routing tests must use the disabled default service. Tests
  that exercise persistence must replace the service explicitly with storage
  rooted below `tmp_path`.
- Archive production code must not inspect `PYTEST_CURRENT_TEST`, import pytest,
  recognize fixture text/identifiers, or maintain a test-only archive deny list.
- Adding another private persistent runtime feature requires the same shared
  default-off and explicit temporary opt-in review.

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Deployment `.env` enables chat archiving during pytest | Shared environment wins; runtime archive config is disabled |
| Ordinary synthetic event reaches the real archive hook | Status is `disabled`; no archive path is created or changed |
| Focused archive integration test installs a `tmp_path` service | Enabled write behavior is exercised only below that temporary root |
| Test depends on a production pytest branch or fixture fingerprint | Review failure; use the public switch and explicit service replacement |

### 5. Good / Base / Bad Cases

- Good: shared configuration disables the archive, while a focused runtime test
  installs an enabled `tmp_path` service and proves inbound/outbound semantics.
- Base: a pure archive unit test constructs `ChatArchive(ArchiveConfig())` and
  observes `disabled` with no filesystem side effect.
- Bad: an event-routing test inherits a developer's enabled archive root, or
  production code drops messages whose text resembles a known test fixture.

### 6. Tests Required

- Load the bridge through the ordinary test helper and assert
  `CHAT_ARCHIVE_CONFIG == ArchiveConfig()`.
- Invoke the default runtime archive hook with invented input and assert
  `disabled` plus absence of the configured temporary root.
- Retain explicit `tmp_path` integration coverage for inbound deduplication,
  allowlist/self-echo behavior and successful/failed/suppressed outbound sends.
- For regressions involving known live-local pollution, compare authorized
  private targets before/after a positive allowlist test run and emit only an
  aggregate unchanged/changed result, never content, paths, or hashes.

### 7. Wrong vs Correct

Wrong:

```python
if os.getenv("PYTEST_CURRENT_TEST"):
    return "disabled"
```

Correct:

```python
# tests/conftest.py
os.environ["CHAT_ARCHIVE_ENABLED"] = "false"
```

## Offline group-chat naturalness baseline

This is a frozen historical baseline, not evidence of the current GLM's response
quality. Current model behavior is evaluated through
[GLM Chat Evaluation](./glm-chat-evaluation-guidelines.md), with actual provider
responses, dense synthetic histories and independent semantic review.

- `qq_hermes_bridge/chat_naturalness_eval.py` and
  `tests/fixtures/chat_naturalness_baseline.json` are the deterministic Phase 0
  baseline for prompt and social-style evolution.
- The fixture contains invented, sanitized direct and proactive conversations;
  it never reads `.env`, logs, group files, private runtime paths, symlinks,
  network resources, model providers, OneBot, QQ, threads, or runtime state.
- Required behavior coverage includes factual/simple questions, continuation,
  teasing, venting, comfort, disagreement, ambiguous reference, technical
  explanation, usable and insufficient search evidence, proactive speech, and
  proactive silence.
- Required scores cover reply act, observed tone, answer-first behavior,
  unnecessary disclaimers, AI/report phrasing, length/format fit, addressee,
  repetition, slang/mimicry, persona, factual/search behavior, proactive
  precision, and silence precision. Metrics that do not apply to a case are not
  counted as automatic passes.
- Candidate reply-act, addressee, and tone fields represent independent blind
  human observations and are never accepted as model-supplied self-labels.
- The authoritative fixture must keep `good > base > bad`, with the `good` arm at
  `1.0`; top-level metric scores describe the tracked legacy/base arm so later
  prompt variants have an honest comparison point.
- CLI and test output is aggregate-only: it may expose counts, scores, candidate
  arm names, and metric names, but never case identifiers, messages, replies,
  prompts, runtime configuration values, or private paths.
- Use `docs/chat-naturalness-human-ab-rubric.md` for blind human comparison. Hard
  factual, addressee, privacy, search, persona, and interruption failures are not
  tradeable against style preference.

```bash
./venv/bin/python -m qq_hermes_bridge.chat_naturalness_eval tests/fixtures/chat_naturalness_baseline.json
```

## Offline group-style replay

- `tests/fixtures/group_style_learning_replay.json` contains invented, sanitized
  multi-speaker messages only. It proves qualified learned cards fit declared
  group attributes better than the neutral card without reproducing source text.
- Replay and repository tests run with private runtime style learning disabled
  globally; tests that exercise observe/inject replace the service with `tmp_path`
  repositories explicitly.
- The suite must not create or modify `groups/**/style_profile.sqlite3`, sidecars,
  or `groups/.style_learning_speaker_key`. Use the public
  `STYLE_LEARNING_MODE=disabled` switch in shared test configuration, never a
  production `PYTEST_CURRENT_TEST` branch.
- Full verification scans SQLite schema/dump/bytes for absence of fixture source
  text, identifiers, and unapproved manual content, and covers concurrent updates,
  migration rollback, corruption, symlink/hardlink/path safety, cache expiry,
  bounded shutdown, and content-safe admin/metrics output.

## Offline per-user style replay

- `tests/fixtures/user_style_learning_replay.json` contains invented repeated
  direct interactions only. It proves qualified repeated-user preferences improve
  declared direct-output style while a new user remains identical to the group/
  neutral path and proactive prompts remain user-profile-free.
- Shared test setup disables both `STYLE_LEARNING_MODE` and `USER_STYLE_MODE`
  before bridge imports. Every active observe/inject user-profile test replaces
  repositories/caches with `tmp_path` state.
- Required adversarial coverage includes reported/quoted third-party preferences,
  first-person nickname grammar, same-field current conflicts, direct eligibility,
  event/group mismatch, expired-history reset, pinned-control persistence/cap
  protection, exact v1→v2 schema migration, and absence of sensitive fields/raw
  IDs/passive values.

## Offline session-rhythm replay

- `tests/fixtures/session_rhythm_replay.json` contains invented aggregate-only
  situations for rapid banter, quiet technical talk, heated/serious context,
  expressive chat, long factual detail, topic reset, recent bot participation,
  and overnight expiry.
- Compare the session resolver with the real neutral Phase-5 resolver, not an empty
  string or missing-marker strawman. Situational cards must improve declared tone/
  length dimensions while factual detail, current explicit preference, proactive
  suppression, group/user/new-user replays, and naturalness/search gates remain
  unchanged.
- Tests set `SESSION_RHYTHM_ENABLED=false` globally before bridge imports. Active
  tracker tests install isolated in-memory trackers/clocks explicitly and assert
  no SQLite/context/group-file writes.

## Offline naturalness-guard replay

- `tests/fixtures/naturalness_guard_direct_preservation.json` is the current
  synthetic guard replay. It covers normal chat/technical/searched/uncertain/
  list/code/URL/refusal cases, expanded direct explanations and retained proactive
  style limits. Normal acceptance and failure detection must both be `1.0`;
  normal-sample repair rate must be `0`.
- Keep `naturalness_guard_replay.json` unchanged as the historical baseline. Its
  three direct-style failure expectations intentionally fail under the new
  direct-answer policy; do not report its old gate as passed or remove that
  evidence. Compare the same layout samples on direct and proactive routes.
- Runtime regression tests must preserve the first synthetic answer through
  generation, finalization and mocked send/history, without a style retry. They
  must also retain control/meta rejection, hard output caps, artifact cleanup,
  the two-attempt first pass plus two-attempt single repair budget and proactive
  suppression. Cover fallback repair, bounded exhaustion, safe first-candidate
  recovery, visible unsafe/empty failure, scope restoration and concurrent-group
  budget isolation at the real model-client seam.
- The evaluator validates fixed expected action/reason and rejects schema/action/
  output mutations. Do not weight traffic to hide false positives or compute a
  strawman repair rate.
- Repair-rate telemetry is first-pass retries divided by all first-pass assessments
  (`accepted + retry`), independent of retry success. Failed repairs must increase,
  not decrease, the compiler-regression signal.

## Offline feedback-learning replay

- `qq_hermes_bridge/feedback_learning_eval.py` and
  `tests/fixtures/feedback_learning_replay.json` are the deterministic Phase-8
  recovery gate. The fixture is synthetic and contains no real chat, IDs, URLs,
  prompts, replies, nicknames, or private paths.
- The replay proves four outcomes: an injected bad automatic preference can be
  unqualified, a good qualified preference is reinforced, ambiguous engagement
  alone cannot game qualification, and explicit rejection disables only the exact
  unpinned automatic preference.
- Output is aggregate-only and bounded. Schema/execution failures use fixed codes;
  never print fixture content, event/speaker keys, feature values, SQL, database
  paths, prompts, replies, or exception text.
- Runtime/repository tests cover tied direct/reply/delete/admin/guard events,
  prompt byte identity, observe no-mutation, apply exact-feature mutation, task
  caps/timeouts/shutdown, isolation, echo adoption, idempotence, v2-to-v3 migration,
  corruption/path safety, reset, and passive privacy.

```bash
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
```

## Production textual-name trigger policy

- `proactive.normalize_name_triggers()` is the sole policy owner for textual
  name aliases used by both direct routing and proactive name scoring.
- It splits ASCII/Chinese commas, trims, removes exact `机器人` and case-folded
  exact `bot`, and deduplicates case-insensitively while preserving the first
  spelling and order. Explicit empty configuration stays empty; custom aliases
  other than the two blocked generic labels remain valid.
- Non-string iterables are bounded to 128 source items before policy processing;
  iteration failure or a 129th item fails closed. Bytes, mappings, string
  subclasses, scalar objects, and non-string elements never invoke conversion
  hooks.
- Runtime defaults to `Esti,Estilord,Esti1ord,小E`. Direct plain-text name
  detection and proactive `name:*` reasons must consume the normalized list,
  including when an older deployment or test mutates the runtime list directly.
- This policy never changes OneBot at-segment detection, reply-to-bot routing,
  commands, open-question/topic/heat signals, cooldowns, limits, or silence.
- Focused tests must prove generic labels do not create direct text routing or
  `name:*` reasons, Esti aliases remain case-insensitive, and QQ at plus
  open-question behavior remain unchanged.

## Scenario: Offline proactive-participation ablation evaluator

### 1. Scope / Trigger

- Trigger: changing candidate eligibility, participation features, speak/silence
  policies, participation baselines, synthetic windows, or research metrics.
- Why: participation research must not silently alter production routing, sample
  only current-heuristic positives, retain private chat, or describe an
  uncalibrated score as a probability.

### 2. Signatures

```python
participation.candidate_eligibility(value: EligibilityInput) -> CandidateEligibility
participation.build_snapshot(value: CandidateInput) -> ParticipationSnapshot
participation.decide(
    arm: AblationArm,
    value: CandidateInput,
    *,
    snapshot: ParticipationSnapshot | None = None,
    heuristic_config: FrozenHeuristicConfig = FrozenHeuristicConfig(),
    risk_config: RiskPolicyConfig = RiskPolicyConfig(),
    social_role_config: SocialRolePolicyConfig = SocialRolePolicyConfig(),
    social_role_resolver_config: SocialRoleResolverConfig = SocialRoleResolverConfig(),
) -> ParticipationDecision
participation_eval.aggregate_binary_metrics(
    observations: Iterable[BinaryObservation],
) -> dict[str, object]
participation_eval.evaluate_payload(payload: object) -> dict[str, object]
participation_eval.evaluate_file(path: str | Path) -> dict[str, object]
participation_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_role_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_factorial_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_expanded_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_final_fixture.render_artifacts() -> tuple[bytes, bytes]
participation_role_robustness_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_final_study.evaluate_files(
    dataset_path: str | Path,
    manifest_path: str | Path,
) -> dict[str, object]
participation_probability_fixture.render_artifacts() -> tuple[dict[str, bytes], bytes]
participation_probability.extract_features(
    snapshot: ParticipationSnapshot,
) -> tuple[float, ...]
participation_probability_study.load_development_inputs() -> DevelopmentInputs
participation_probability_study.evaluate_conditions(...) -> tuple[ProbabilityOutput, ...]
participation_probability_study.run_selection(
    source_commit: str,
    output_paths: OutputPaths | None = None,
    *,
    data: SelectionData | None = None,
    optimizer_overrides: Mapping[str, object] | None = None,
    bootstrap_overrides: Mapping[str, object] | None = None,
) -> SelectionRun
participation_probability_final_study.evaluate_files(...) -> dict[str, object]
participation_risk_construct_fixture.render_artifacts() -> tuple[dict[str, bytes], bytes]
participation_risk_construct_fixture.validate_partition(
    payload: object,
    *,
    expected_partition: str | None = None,
) -> dict[str, object]
participation_risk_construct_fixture.validate_manifest(
    payload: object,
    partitions: dict[str, object],
) -> dict[str, object]
participation_risk_construct.measure(
    snapshot: ParticipationSnapshot,
    condition: RiskCondition = RiskCondition.R6_FULL,
) -> ParticipationRiskMeasurement
participation_risk_construct_study.load_partition(...) -> StudyPartition
participation_risk_construct_study.run_tracked_study(
    source_commit: str,
    output_path: object | None = None,
) -> StudyRun
participation_risk_construct_final_study.evaluate_files(...) -> dict[str, object]
```

CLI:

```bash
./venv/bin/python -m qq_hermes_bridge.participation_eval \
  tests/fixtures/participation_ablation_baseline.json

./venv/bin/python -m qq_hermes_bridge.participation_study \
  tests/fixtures/participation_ablation_baseline.json \
  tests/fixtures/participation_study_assignments.json

./venv/bin/python -m qq_hermes_bridge.participation_role_study \
  tests/fixtures/participation_social_role_challenge.json \
  tests/fixtures/participation_social_role_assignments.json

./venv/bin/python -m qq_hermes_bridge.participation_factorial_study \
  tests/fixtures/participation_social_role_challenge.json \
  tests/fixtures/participation_social_role_factorial_assignments.json

./venv/bin/python -m qq_hermes_bridge.participation_expanded_fixture

./venv/bin/python -m qq_hermes_bridge.participation_expanded_study \
  tests/fixtures/participation_expanded_rejection_challenge.json \
  tests/fixtures/participation_expanded_rejection_assignments.json

./venv/bin/python -m qq_hermes_bridge.participation_final_fixture

./venv/bin/python -m qq_hermes_bridge.participation_role_robustness_study \
  tests/fixtures/participation_expanded_rejection_challenge.json \
  tests/fixtures/participation_role_robustness_calibration_manifest.json

./venv/bin/python -m qq_hermes_bridge.participation_probability_fixture
```

### 3. Contracts

- `participation.py` is pure and imports no runtime, environment, storage,
  provider, model, search, OneBot/QQ, OCR, thread, subprocess, or network owner.
- Candidate eligibility runs conceptually after allowlist/deduplication and
  command/direct classification but before the current proactive threshold.
- A feature window contains at most 16 turns and 120 seconds. Content-bearing
  input text/speaker labels are bounded, immutable, and hidden from repr; the
  output snapshot contains only enums, booleans, counts, ratios, and buckets.
- Feature arms are cumulative: A0 current message, A1 recent signals, A2
  turn-taking, A3 addressing/continuity, A4 agent state/timing, and A5 current
  social role/recent bot rejection. Schema v1 declares only A0–A4 and must keep
  its exact eight-arm output; schema v2 declares A0–A5.
- Schema v3 keeps the schema-v2 A0–A5 and recent-rejection contracts but expands
  the allowed case count to `200..400`. Schema-v1/v2 retain their original
  `30..64` bounds and exact outputs. The expanded schema is for a separately
  frozen synthetic challenge; it does not imply human annotation, natural
  prevalence, probability calibration, or runtime readiness.
- Schema v4 keeps all schema-v1/v2/v3 field and arm behavior unchanged and has
  an exact 180-case bound for the separately frozen untouched final test. The
  generic evaluator validates this schema but returns `schema:final_unopened`
  without running any arm; only the later hash-verifying final evaluator may
  open it after the preregistered development gate.
- Schema v5 keeps schema-v1/v2/v3/v4 validation and arm behavior unchanged and
  accepts only exact 150- or 300-case probability partitions. The generic
  evaluator returns `schema:probability_final_unopened`, `arm_count=0`, empty
  arms, and `calibration_metrics_available=false` without calling a decision or
  emitting any probability/model output.
- A5 role values are immediate conversational functions only:
  `helper|banter_peer|companion|observer|unclear`. They must be derived from
  bounded current/recent/turn-taking/addressing features and must not infer a
  personality, demographic, competence, relationship, private fact, or mental
  state. Explicit group address can keep a quoted opening out of observer mode.
- `recent_bot_rejection` is a caller-owned schema-v2 boolean and an A5 hard gate.
  It is not inferred from arbitrary sentiment, does not affect schema v1 or A0–A4,
  and must not become a runtime signal before a separately approved owner exists.
- `SocialRolePolicyConfig` is immutable and uses exact booleans for role and
  recent-rejection treatment. Its default is the existing full A5 behavior.
  A0–A4 ignore it. Disabling a factor is permitted only for declared offline
  ablation; it must not create a second runtime policy or change schema-v1/v2
  default outputs.
- `SocialRoleResolverConfig` is immutable and defaults to legacy resolution.
  Its explicit `implicit_public_floor` treatment may use only bounded current-
  window structure: safe two-speaker help/vent, generic explicit-group question
  cues, and bounded current/recent companion cues. Quote-bound addressing,
  closed dyads, hostile/sensitive context and strong sender dominance remain
  higher-priority observer pressure. A0-A4 and default A5 ignore the treatment.
- Baselines are B0 always silent, B1 always speak, and B2 the frozen canonical
  heat/opening heuristic adapter with explicit non-secret configuration.
- `ParticipationDecision` uses component `score`/`penalty`/`utility` fields only.
  Do not add probability, ECE, Brier, NLL, or calibration claims until an
  independent calibration split and a real probabilistic model exist.
- `RiskPolicyConfig` is immutable, finite, bounded to `0..100`, and defaults to
  the frozen A4 threshold `28.0`. Threshold sweeps pass this config through the
  canonical `participation.decide()` owner; they do not mutate module constants
  or duplicate the A4 policy.
- `BinaryObservation` and `aggregate_binary_metrics()` are the one shared owner
  for precision, recall, F0.5, coverage, high-risk false speak, ambiguous
  abstention, useful miss, and confusion. Schema-v1 evaluator output remains
  backward-compatible when the helper changes.
- The tracked fixture is invented and contains 30..64 unique cases, local
  `p1..p8|bot` labels, at least five speak/silence/ambiguous cases each, and all
  required behavioral strata. It is diagnostic, not human, production, natural-
  prevalence, significance, or cross-group evidence.
- Evaluator output is aggregate-only: counts, arm names, precision/recall/F0.5,
  coverage, high-risk false speak, ambiguous abstention, useful miss, action/
  addressee accuracy, fixed failure counts, latency bucket, external-call count,
  and `calibration_metrics_available=false`.
- The study manifest is separately versioned and pinned to the exact tracked
  diagnostic-fixture SHA-256. Every case appears exactly once with a local
  synthetic group, nested session, and one `train|calibration|test` split. A
  group or `(group, session)` cluster never crosses splits; calibration and test
  each contain multiple clusters and all three decision labels.
- A4 threshold selection uses calibration cases only. The endpoint is highest
  precision subject to the declared recall floor, then lower high-risk false
  speak, higher recall, and higher threshold. Test metrics and test risk-coverage
  must not feed the selection function.
- The selected threshold is evaluated on held-out test cases. Deterministic 95%
  percentile intervals resample complete test groups or complete nested sessions,
  never individual messages. Seed, sample count, confidence level, threshold grid,
  endpoint, and tie-break order are manifest contracts.
- Study output contains aggregate split/cluster counts, risk-coverage points,
  selected calibration metrics, held-out test metrics, and bounded intervals
  only. It emits no case/group/session labels, messages, paths, fixture values, or
  raw errors and states `probability_calibration_available=false`. Threshold
  selection is not ECE, Brier, NLL, reliability calibration, significance, or a
  calibrated probability model.
- The schema-v2 role challenge is separately hash-pinned, uses new case IDs,
  categories and semantic windows, and freezes development/test group/session
  assignments. A4 and A5 both use threshold `16`; the role study contains no
  threshold grid or selector. It reports paired aggregate deltas and deterministic
  group/session cluster-bootstrap delta intervals.
- The factorial study reuses the exact schema-v2 role fixture and frozen split at
  threshold `16`. Its separately pinned manifest declares, in order,
  `a4_control`, `a5_role_only`, `a5_rejection_only`, and `a5_full`, plus the five
  conditional contrasts. It reports per-condition metrics, transitions from
  control, factor coverage, and group/session clustered intervals for every
  contrast. These are descriptive attribution contrasts, not causal effects or
  probability calibration.
- The factorial full condition must match default A5 decision signatures and the
  disabled-factor A5 condition must match A4 decision signatures. Both splits
  must contain recent-rejection coverage and multiple role classes. Output is
  aggregate-only and must state `probability_calibration_available=false`.
- `participation_expanded_fixture.py` is deterministic and standard-library
  only. Its generated schema-v3 dataset contains 270 cases: 90 each in disjoint
  train/calibration/test group sets, with 30 speak/silence/ambiguous labels per
  split. The manifest fixes 15 recent-rejection-discriminative and 15 observer-
  role-discriminative silence cases per split, 30 useful-speak cases, 30
  ambiguous controls, threshold `16`, four conditions, five contrasts, factor
  transition gates, and group/session assignments.
- Expanded fixture/manifest bytes must be committed before any policy arm runs
  on them. Structure-only tests monkeypatch `participation.decide()` to fail,
  verify exact generator byte parity/hash, schema/privacy/strata/label/family
  coverage, and split leakage. Later evaluation must not edit the frozen bytes.
- `participation_final_fixture.py` deterministically owns the schema-v4 final
  bytes and manifest: 10 groups, 3 nested sessions per group, 18 cases per group,
  60 speak/silence/ambiguous labels, 20 helper/companion/banter speaks, 20
  rejection silences, 40 observer silences across at least three structural
  families, and 60 direct/cooldown/stale/hostile/topic/media controls. Helper
  and companion challenges use exactly two active speakers and no explicit group
  cue. Generator-time decisions are limited to A4 at threshold `16` for the 60
  rejection/observer targets, all of which must speak. A5, legacy/revised role,
  rejection-only and full-condition outputs are forbidden until the freeze is
  committed and the later phase gates permit evaluation.
- The schema-v4 manifest freezes the six Phase-09 conditions, four required
  contrasts, group/session assignments, family/label counts, paired group/session
  bootstrap settings, Phase-09B calibration gates and Phase-09C final gates.
  Final-fixture output is aggregate-only. The tracked bytes remain immutable:
  they stay unopened through Phase-09B, and after the committed Phase-09C first
  open they may be used only for read-only reproduction of the recorded aggregate
  result, never for policy, threshold, label, gate, assignment or fixture repair.
- `participation_role_robustness_study.py` pins the Phase-08 schema-v3 dataset
  hash and a separate 180-assignment calibration manifest. It byte-scans and
  decodes exactly train plus calibration, stopping before the first held-out
  object. Any held-out assignment or candidate is a fixed failure before a
  snapshot or decision. It compares A4 control, legacy/revised role-only,
  rejection-only, and legacy/revised full; reports aggregate family recall,
  metrics, contrasts, transitions, rejection pattern and parity; and applies all
  frozen Phase-09B calibration gates.
- `participation_final_study.py` owns the later schema-v4 blind-open protocol.
  It verifies exact manifest and dataset hashes before parsing or decisions,
  validates all frozen conditions, contrasts, gates, assignments and bootstrap
  settings, and reports aggregate family/factor/parity metrics plus paired group/
  session intervals. Before the Phase-09B commit and the recorded Phase-09C first
  open, tests may exercise only fixed pre-decision hash failures and internal
  synthetic units, never tracked success. After the first open, a regression test
  may reproduce the exact tracked result read-only and pin its canonical aggregate
  hash; no output from that reproduction may select a repair.
- `participation_probability_fixture.py` deterministically owns the Phase-10A
  schema-v5 benchmark: 900 invented cases, 30 complete synthetic groups and 90
  globally unique nested sessions split as train `300/10/30`, calibration-fit
  `150/5/15`, selection `150/5/15`, and untouched final `300/10/30`. Every group
  has 10 speak, 10 silence and 10 ambiguous labels, two cases from each of the
  15 frozen families, and 12 high-risk cases. The closed-form schedule fixes
  four high-risk cases per session, the session-by-label high-risk matrix
  `[[2,1,1],[1,2,1],[1,1,2]]`, and distinct sessions for both occurrences of a
  family.
- The four probability partitions must have disjoint groups, globally unique
  sessions, actual wording/structure template banks, template/wording/speaker
  variants and normalized semantic fingerprints. A semantic fingerprint covers
  normalized recent/current input plus allowed bounded state only; it excludes
  labels, risk, stratum, assignment, partition, case/category and template IDs.
  Ambiguous direct/cooldown/stale/hostile/topic/media boundary cases remain
  eligible and must not activate the corresponding hard gate.
- Phase-10A authoring is standard-library-only and structure-only. Static and
  dynamic tests forbid `participation.decide()`, fit/predict/calibrate, future
  condition output, runtime/model/network/storage owners, and schema-v4 final
  modules or artifacts. It freezes four partition hashes plus the manifest hash
  but creates no coefficients, normalization, calibrator, threshold selection,
  parameter artifact, probability values or condition metrics. Phase-10B cannot
  begin before this freeze is committed separately.
- Before model implementation, the tracked Phase-10B protocol amendment must pin
  the exact 75-feature `ParticipationSnapshot` primitive order, scalar/full-one-
  hot encoding, forbidden metadata/content sources, fold-train-only population-
  std normalization, five-fold/all-train refit behavior, independent C4 binary
  head, exact C0/C1 definitions and manifest-priority C4 action contract.
- The amendment also pins the 82,944-candidate C7 grid, nine-pair C4 floor grid,
  applicable-value reuse, terminal manifest-grid-order tie-break, candidate-loop
  prohibition on bootstrap/fixed-metric recomputation, risk-coverage point and
  duplicate rules, nonfinite/empty/tie/percentile behavior, and one-time paired
  hierarchical bootstrap after final selection.
- Parameter generation follows two commits: implementation first; artifact
  `source_commit` equals that exact commit; reload 12-digit serialization and
  reproduce selection; then a second commit pins parameter hash/evidence/final-
  evaluator constants. The parameter contract is extended with binary
  coefficients, binary intercept and binary class calibrator.
- Development file access is an exact manifest/amendment/train/calibration-fit/
  selection allowlist. Final, schema-v4 and non-allowlisted paths fail lexically
  before any stat/open/read/hash/decode. Tests spy `Path.stat`, `Path.open`,
  `Path.read_bytes`, `Path.read_text`, built-in `open` and `os.open`. The
  amendment itself executes no model and emits zero probability/model outputs.
- The implementation layer is standard-library-only and immutable at public
  boundaries. It owns stable max-shifted softmax/sigmoid, fixed batch gradients,
  fold-local normalization, all-train refit, temperature/Platt transforms,
  finite/simplex/N-A validation, C0-C7 action priority, exact reliability/AP/
  risk-coverage behavior, paired group/hierarchical-session bootstrap, and
  canonical extended parameter bytes. Candidate loops never run bootstrap.
- Before the implementation commit, tracked tests may load/hash/schema-check
  train, calibration-fit and selection but must not run their complete workflow.
  After that commit, each explicit tracked attempt is retained: a pre-write replay
  failure writes nothing, while a valid selection-gate failure writes only the
  declared aggregate artifacts and exits 1 without final access.
- The canonical Phase-10B result is `selection_failed` after exact 12-digit
  reload/recompute. Nine gates passed; high-risk ECE, C7 risk-coverage weak
  dominance and probability-head nondegeneracy failed. Frozen data, features,
  model, calibration, grids and gates must not be changed to manufacture a pass.
- The Phase-10C module keeps `AUTHORITATIVE_PARAMETER_HASH=None` after this
  selection failure.
  Its fixed `probability_final_study:parameter_unpinned` result must occur before
  every final path probe; a success path is not available or tested.
- `participation_risk_construct_fixture.py` freezes the schema-v6 Phase-11A
  counterfactual construct benchmark before any new risk measurement exists:
  864 invented cases, 36 complete groups, 108 globally unique nested sessions,
  432 matched pairs and four complete-group partitions (`288/12/36`,
  `144/6/18`, `144/6/18`, `288/12/36`). Every group has six axes, two scenarios
  per axis and baseline/challenge members; every nested session has eight cases.
- The six axes are floor ownership, explicit rejection, agent saturation,
  speaker monopoly, sensitivity/conflict and reopening relief. The manifest
  freezes 12 exact axis/scenario path/value/direction contracts and disjoint
  channel-observation owner paths. A pair fingerprint removes only the exact
  target intervention paths; a semantic fingerprint retains the full observable
  primitive input. Groups, sessions, pairs, template/structure/wording banks and
  fingerprints are partition-disjoint.
- Every schema-v6 case uses only invented `p1..p8`/`bot` tokens, has
  `normative_harm_status=requires_human_label`, a null normative label and no
  active eligibility/direct/cooldown/stale hard gate. Normative interruption,
  embarrassment, manipulation, safety, trust or preference must never be
  synthesized from these fixtures.
- Phase-11A authoring is standard-library-only and structure-only. It may render,
  validate, hash and compare deterministic bytes, but it must not import or call
  a measurement owner, `participation.decide()`, fit/predict/calibrate/model,
  Phase-10 artifacts as features, runtime/search/QQ, R0-R6 condition output or a
  final evaluator. The final partition is frozen and structure-checked only.
  These bytes, contracts, hashes and tests were committed together at
  `41347ce1813fd27b6d4fc31d978fa063090f5945`. Phase-11B may now begin from that
  immutable anchor; the final partition remains frozen and unopened.
- The authoritative Phase-11A hashes are development
  `3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39`,
  calibration
  `c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b`,
  selection
  `659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e`,
  final
  `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`
  and manifest
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`.
- The separately committed Phase-11B protocol at
  `tests/fixtures/participation_risk_construct_phase11b_protocol.json` must pin
  exact channel owner paths, formula constants and order, R0-R6 conditions,
  typed disabled/unknown values, primitive coercion, unrounded finite arithmetic,
  tier bounds, strict pair directions, exact metric denominators, pair-preserving
  bootstrap/percentiles, canonical replay, all 12 manifest
  gates, the development/calibration/selection allowlist and lexical pre-probe
  final rejection. Its authoritative SHA-256 is
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`.
  The protocol is configuration only: it reads no partition, executes no owner,
  emits no measurement/probability/condition output and authorizes no Phase-10
  input, learned weights, model, calibration, action or runtime integration. It
  is frozen by commit `50997b7a1d2e6193cde032b38be34f7afb6ab710`. At that
  freeze boundary, measurement implementation could begin only from the immutable
  protocol anchor and final remained unopened; later access must follow the
  separately committed selection/final protocol.
- The Phase-11 implementation has three pairwise separate owners. The measurement
  owner implements only the six frozen formulas, R0-R6 typed channel absence,
  ordinal hazard and normative unknown. The study owner checks exact hashes and
  schema through the five-path lexical allowlist, then owns pair-complete rates,
  six adjacent contrasts, 12 gates, reusable pair-preserving group/session draws,
  canonical replay/signature and optional `0600` atomic output. The tracked runner
  must reject a non-HEAD source commit before reading any study input; the gate
  owner must validate the exact six-contrast topology, and `StudyRun` must reject
  any bytes/hash/signature/status disagreement. After the selection evidence is
  separately committed, the final owner pins its exact result hash, binds source
  commit to repository HEAD before research input probes, verifies selection →
  protocol → manifest → final, and owns final-aware access gates plus canonical
  private output. Implementation tests use tiny in-memory pairs and must not open
  the tracked final.
- Before the implementation commit, tests may read development bytes only for
  loader/hash/schema structure. All condition, metric, bootstrap and orchestration
  tests use invented in-memory pairs or reduced draws. Tracked development,
  calibration and selection must wait for the implementation commit and receive a
  new standalone selection record whether the gates pass or fail.
- The single Phase-11 tracked run from implementation commit
  `8094b7d3afca736d6b8a83c8efc76eacfea14262` is now retained as
  `selection_passed`. Its aggregate result SHA-256 is
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`
  and replay signature is
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`.
  All 12 gates are true, R0-R6 overall/coverage rates are `0,1/6,...,1`,
  every own-axis adjacent delta is `1`, prior-axis deltas are `0`, and final
  access is false. This proves only frozen synthetic construct mechanics.
- The committed selection artifact now authorizes implementation-time pinning of
  `AUTHORITATIVE_SELECTION_RESULT_HASH`; it does not itself authorize a tracked
  final open. The evaluator implementation must be separately committed and
  independently reviewed with final-safe tests before the unique tracked command.
- The selection runner is explicit and side-effect-free by default. It verifies
  all inputs, runs train CV/all-train refit/calibration-fit transforms, caches
  selection logits/probabilities, searches only action/gate values, selects C4
  floors, then computes full conditions/contrasts/risk-coverage/gates/family-
  stratum/subtype/risk diagnostics and paired bootstrap once. It canonicalizes
  the merged C7-plus-C4 parameter values, reloads them and reproduces the
  selection-core signature without rerunning bootstrap. Only explicit output
  paths write through private same-directory atomic replacement; valid gate
  failure is retained with CLI 1.
- `participation_expanded_study.py` is the sole blind-open owner for the frozen
  schema-v3 challenge. Before any decision it verifies the exact dataset and
  manifest hashes, then holds threshold `16`, four-condition/five-contrast order,
  split assignments, factor families, transition gates and bootstrap settings
  fixed. It reports train/calibration/held-out metrics separately, with gates only
  on calibration and held-out test; the opened held-out split must never feed
  later threshold, policy, label, fixture or manifest repair.
- Expanded-study output is aggregate-only and includes condition metrics, paired
  contrasts, transitions from A4, preregistered factor-pattern rates, family
  speak counts, exact A4/default-A5 parity, and deterministic paired group/session
  cluster intervals. It states `probability_calibration_available=false` and
  `external_calls=0`, and never exposes case/group/session keys or text.
- A preregistered gate failure is a valid negative result, not a study exception:
  `failures` remains empty, each gate reports its individual boolean checks, and
  the CLI returns status 1 unless both calibration and held-out gates pass. Frozen
  data must not be repaired post hoc to convert this status into success.
- The earlier schema-v2 A5 role study gate requires precision/recall
  non-inferiority, test recall at least `0.75`, no increase in high-risk false
  speak, and treatment coverage at least `0.2`. The separately frozen schema-v3
  expanded manifest preregisters precision non-inferiority, minimum useful recall
  `0.75`, high-risk nonincrease, coverage `0.2`, and both factor-pattern rates;
  it does not add a recall-noninferiority check after the blind open. Any revised
  study must decide and freeze that additional gate before its new final test is
  evaluated.
- Runtime must not import evaluators, fixtures, studies, parameter artifacts or
  final-test owners. The approved `participation_shadow.py` adapter may invoke
  only pure `participation.py` snapshot/decision contracts after explicit
  default-off plus non-empty group-opt-in gates. It must share one snapshot for
  threshold-16 A4 and revised role-only A5, keep recent rejection disabled, emit
  aggregate-only evidence, and return the exact production result object on
  success and every failure path.
- The optional structured callback may pass the exact transient candidate,
  snapshot and A5 observation only to `social_action_shadow.py`. That owner must
  not call participation again. On A5-speak windows it compares the current
  generic proactive brief with a treatment that changes only
  mode/addressee/stance/detail; all other fields are exact invariants. A5 silence
  skips control construction. No treatment brief may enter prompt generation.
- A second transient callback may pass those same exact objects plus the exact
  Phase-02 control/treatment and technical-question flag to
  `role_action_shadow.py`. That owner must independently require typed A5-speak,
  treat the Phase-02 treatment as control, reuse the single Phase-02 action
  realization helper, and change only mode/stance/detail under the precommitted
  role mapping. Wrong-arm/A5-silence input is an error with zero observations;
  aggregate-summary failure returns a fixed content-free schema. No Phase-03
  treatment may enter prompt generation or production routing.
- Phase-12 external annotation remains a separate standard-library-only lane.
  `ExternalAnnotation` may describe observable structure and perceived
  normative-risk only; it cannot populate `ParticipantSelfReport`, whose only
  Phase-12B state is `not_collected` with every value null. Opaque study, bundle,
  unit, group, session and annotator tokens use exact typed random-token shapes;
  QQ IDs, URLs, text, prompts, replies and identity mappings are invalid inputs.
- Annotation bundles fail closed on duplicate unit/annotator ratings, fewer than
  three eligible raters per evaluation unit, annotation-to-unit metadata drift,
  complete-group/session partition leakage, unqualified evaluation raters,
  mutable or inconsistent exclusion rules, and any non-null self-report value.
  Qualification uses invented mechanical units only and is excluded from study
  metrics; excluded labels remain represented by aggregate audit counts.
- Primary agreement reports exact ordinal observed agreement, Krippendorff's
  ordinal alpha with typed missing values, aggregate pairwise quadratic-weighted
  kappa summaries, label distribution/missingness, an ordered disagreement
  matrix and counts. Degenerate metrics are typed N/A. Never map insufficient
  context to midpoint and never create majority-vote gold.
- The Phase-12B study owner accepts only `mechanical_test_only` in-memory bundles.
  Fixed complete-group and group-nested-session draws retain a unit with all its
  rater labels and are reused across reported metrics. Manifest gate rehearsal
  freezes alpha `>=0.67`, missingness `<=0.15`, completion `>=0.80`, minimum three
  raters and zero fabrication/privacy/replay/external/runtime failures, but output
  always states `human_evidence_available=false`,
  `pilot_advancement_authorized=false` and `human_study_executed=false`.
- Phase-12 aggregate output must be canonical, SHA-256 checksummed,
  exact-schema/self-consistency validating and free
  of unit/group/session/annotator tokens, text, URLs, prompts, replies, free text
  and per-label traces. Optional output uses symlink-safe same-directory `0600`
  atomic replacement. The CLI is disabled and even `--execute` returns
  `human_study_not_authorized` before every input or output probe. No tracked
  human result artifact may be created before separate ethics and opt-in authority.
  The replay digest is unkeyed and cannot authenticate provenance by itself;
  future tracked human evidence must bind the complete result hash in an
  independent committed or controlled record.
- The Phase-12C rehearsal owner freezes one invented topology across five
  conditions: 24 evaluation units, six qualification units, six groups, 12
  nested sessions and three annotators. M0 is unanimous; M1 changes only the
  third annotator by the exact adjacent map; M2 uses the exact reverse map; M3
  changes exactly 12 of 72 primary ratings to typed missing; M4 changes no label
  and excludes the third annotator only through a failed qualification audit.
- Phase-12C must not duplicate agreement, bootstrap, gate, canonical or output
  formulas. It composes Phase-12B owners through a mechanical-only eligibility
  view. The normal annotation bundle continues to reject fewer than three
  eligible raters; only the invented view may retain 72 raw labels while
  reporting 48 eligible, 24 excluded, completion `2/3` and minimum raters `2`.
- Every condition uses 500 bootstrap samples, confidence `0.95`, complete-group
  seed `20260901` and nested-session seed `20260902`. The overall report owns
  exactly eight directional gates, revalidates each nested Phase-12B result and
  always reports no human evidence, no pilot authorization, no participant
  self-report fabrication and zero external/runtime/network/model/search/QQ
  calls. These fields are mechanical integrity claims, not human evidence.
- The Phase-12C tracked CLI is disabled by default. Its explicit path requires
  `--execute --source-commit --output`, resolves repository HEAD before any
  output probe, accepts only
  `tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json`,
  writes through the shared `0600` atomic owner and exits `0/1/2` for directional
  pass/valid fail/input error. The implementation commit must not run the tracked
  success path or create the result; a later unique run is retained pass or fail.
- The retained Phase-12E mechanical result must have a separate read-only
  regression that pins canonical bytes, complete result hash, replay signature,
  source commit, private mode, byte size, all nested condition hashes/signatures,
  full counts and primary metrics, exact individual/cross-gate patterns, bootstrap
  settings/intervals, aggregate privacy and every zero-call/human-evidence field.
  Reload may recompute invented in-memory evidence for self-check, but must use
  probes proving it never calls the tracked runner/CLI, repository-HEAD owner,
  writer or filesystem research input. It must never rerun the tracked rehearsal.
- Public in-memory composition must always report tracked execution false. The
  overall self-check must compare all five nested results with immutable evidence
  re-derived through the canonical generator and Phase-12B owners, so changing a
  still-directionally-valid metric and re-signing both levels is rejected. A
  mechanical eligibility overlay may add exclusions but must not undo base
  qualification/exclusion audits or admit fewer than the frozen two raters.
- Phase-13B governance is a separate standard-library-only pre-capture lane.
  Participant consent and group approval use strict opaque tokens, policy versions,
  contiguous logical event sequences and append-only projections. Re-consent after
  a terminal state uses a new record and cannot rewrite history or cancel an older
  deletion job.
- Candidate eligibility requires a nonempty exact declared/observed visible set,
  active group approval and purpose/version/validity-matching adult consent for
  every visible participant. Admin role, ordinary bot use, group membership,
  silence, model output and Phase-11 scores cannot substitute consent. Unknown,
  minor, age-unknown, declined, withdrawn, expired, revoked, complaint, stop,
  deletion, sensitive/context/source, retention/storage, duplicate/deleted and
  policy-mismatch conditions remain typed fixed blockers.
- Candidate→eligible/blocked lifecycle events carry an exact `EligibilityEvidence`
  binding the lifecycle unit to a deep-reconstructed candidate, policy and
  canonically re-derived decision. A bare result, mismatched unit or re-signed/
  mutated nested dataclass cannot advance capture.
- The Phase-13 lifecycle is append-only from candidate through verified raw
  deletion. It rejects skips and reversals and has typed blocked, quarantined and
  suspended states. Withdrawal quarantines linked units and creates count-only
  deletion jobs, preserves historical jobs across re-consent and rejects duplicate
  linked units. Failed or overdue jobs keep affected units suspended. Proofs contain
  only scope/count/status, require an independent auditor, and a verified proof must
  exactly match the job's frozen expected scope counts.
- Complaint severity/count, incident categories and deletion failures use fixed
  stop reasons. The role/action matrix is least privilege; one actor cannot cross
  consent, release and deletion-verification duties, and every authorization
  attempt produces a content-free audit event.
- Retention records bind study token, policy version, category and the manifest-
  derived exact expiry. Disposition reconstructs that binding and rejects any
  silent extension or policy substitution.
- `human_annotation_governance_study.py` may run only fixed invented in-memory
  G0-G9 mechanics. Its canonical aggregate contains no opaque token or per-unit
  trace, re-derives scenarios during run validation and may use optional private
  `0600` output. It has no filesystem input. Default CLI and `--execute` both
  return `human_study_not_authorized` before path probes. Phase-13B must not create
  a tracked result or claim real consent, human execution, physical deletion,
  ethics approval or pilot advancement.
- The separate Phase-13 tracked wrapper must bind the exact Phase-13A protocol,
  Phase-13B implementation/anchor and Phase-13C protocol commits. Its outer
  result retains the complete canonical Phase-13B aggregate, nested bytes hash and
  replay signature, exact G0-G9/gate order, source commit, false human/real/pilot
  fields and zero filesystem/external/runtime/network/model/search/QQ counts.
  Outer scalar types are exact: in particular schema version is an integer and a
  boolean must not pass through Python integer equality. Unexpected canonical-owner
  or writer failures map to fixed content-free wrapper errors.
  Outer-run validation must call the canonical owner again and compare the full
  nested aggregate, so synchronized nested/outer re-signing cannot forge evidence.
- The tracked wrapper has no input API. Source commit must equal repository HEAD
  before any output path construction/probe; only the frozen repository-relative
  result target is accepted and private atomic mode is `0600`. Import/default CLI
  are inert. Wrapper implementation tests must not run the tracked success path or
  create the result; the Phase-13B human-study CLI remains unauthorized. After the
  separately committed implementation, the unique tracked source
  `13e59bd84b264fb0a95e6121199181a76a2ec2f4` passed G0-G9 `10/10` and all
  `12/12` gates. The retained aggregate SHA-256 is
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`,
  its replay signature is
  `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`,
  and mode/size are `0600/3085`. This is invented mechanics evidence only, not
  ethics approval, real consent, human study, physical deletion proof or pilot
  authorization.
- Phase-13 result regression must read only the retained aggregate and pin its
  complete canonical outer bytes/hash/signature/source/commit anchors/mode/size,
  full nested aggregate/hash/signature, exact scenario/gate order, every false
  authorization/deletion field and every zero-call field. It must reconstruct
  `GovernanceTrackedRun` while tracked runner, repository HEAD, writers, CLI and
  all `Path` probes are failure guards. Ordinary in-memory mechanics tests may
  continue but must not mutate the retained artifact.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Unknown/missing root, case, turn, state, or gold field | Fixed `schema:<code>` failure; execute no arm |
| URL, secret marker, long numeric identifier, control text, or non-local speaker label | Fixed schema failure without echoing the value |
| More than 16 turns, more than 120 seconds, invalid/nonfinite time, or oversized text | Fixed schema failure |
| Missing arm, duplicate case/category/semantic window, missing stratum, or fewer than five labels in one decision class | Fixed schema failure |
| B0 is evaluated | Recall and coverage are zero; missed opportunities remain visible |
| B1 is evaluated | Recall and coverage are one; interruption errors remain visible |
| A later-arm-only field changes | Earlier-arm decision is unchanged |
| Dataset path is missing, unsafe, symlinked, oversized, or unreadable | Fixed `schema:read|root` style failure |
| Evaluator runs | `external_calls=0`; no environment, private data, search, model, OneBot, QQ, OCR, or runtime mutation |
| Study fixture bytes differ from the pinned SHA-256 | Fixed `study:dataset_hash_mismatch`; no evaluation |
| Manifest changes the authoritative hash, arm, endpoint, tie-break, confidence level, or schema | Fixed content-free `study:<code>` failure |
| Assignment is missing, duplicated, unknown, unsafe, or crosses a group/session split | Fixed content-free `study:<code>` failure |
| Split lacks minimum cases, clusters, label classes, or high-risk coverage | Fixed content-free `study:<code>` failure |
| Threshold/recall/bootstrap setting is wrong-type, nonfinite, unbounded, unordered, or duplicated | Fixed content-free `study:<code>` failure |
| No calibration threshold satisfies the recall floor | Fixed `study:selection_no_candidate`; test is not consulted |
| Study succeeds | Byte-deterministic aggregate output, bounded group/session intervals, `external_calls=0` |
| Schema-v1 fixture is evaluated after A5 exists | Exactly the legacy eight arms; no A5 output or hash change |
| Schema-v2 state omits or corrupts `recent_bot_rejection` | Fixed schema failure; no arm executes |
| Role manifest changes threshold 16, condition order, hash, split, or cluster assignment | Fixed `role_study:<code>` failure |
| A5 role challenge succeeds | Paired A4/A5 metrics, bounded clustered delta intervals, aggregate role counts, zero external calls |
| Factorial manifest changes threshold, condition/contrast order, hash, split, or bootstrap contract | Fixed `factorial_study:<code>` failure |
| Factorial split lacks role or recent-rejection coverage | Fixed content-safe factorial study failure |
| Factorial study succeeds | Four condition metrics, five paired contrasts, transitions, clustered intervals, default/control parity, zero external calls |
| Schema-v3 fixture has fewer than 200 or more than 400 cases | Fixed `schema:case_count` failure; schema-v1/v2 bounds remain unchanged |
| Schema-v4 fixture has any count other than 180 | Fixed `schema:case_count` failure; schema-v1/v2/v3 behavior remains unchanged |
| Generic evaluator receives valid schema-v4 final bytes | Fixed aggregate `schema:final_unopened`; no arm decision |
| Schema-v5 fixture has any count other than 150 or 300 | Fixed `schema:case_count` failure; schema-v1/v2/v3/v4 behavior remains unchanged |
| Generic evaluator receives a valid schema-v5 partition | Fixed aggregate `schema:probability_final_unopened`; no arm or probability output |
| Probability authoring calls decide/fit/predict/calibrate or a condition owner | Test failure before the frozen bytes can match |
| Probability authoring imports or reads a schema-v4 final owner/artifact | Test failure; historical opened-final evidence cannot shape the new fixture |
| Schema-v6 pair changes a non-owner path, reverses/omits its exact intervention, or violates the frozen Latin assignment | Fixed content-free `risk_construct_fixture:<code>` failure; no measurement or condition output |
| Schema-v6 case fabricates a normative label or activates an eligibility/direct/cooldown/stale gate | Fixed content-free authoring failure before byte/hash parity |
| Phase-11A render/validation runs | Exact four-partition and manifest byte/hash parity, 864/36/108/432 structure, 12 intervention contracts and zero measurement/external/final-evaluator calls |
| Phase-11B does not use `41347ce1813fd27b6d4fc31d978fa063090f5945` as its immutable freeze anchor | Invalid research order; do not implement or inspect measurement output |
| Phase-11B protocol bytes, formulas, owner paths, R0-R6, metrics/bootstrap, gates or access order differ from hash `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133` | Invalid pre-registration; execute no measurement or study owner |
| Phase-11 study receives final, Phase-10, alias or non-allowlisted input | Fixed pre-probe `risk_construct_study:path_not_allowlisted`; no `Path/stat/open/read/hash/decode` |
| Phase-11 channel is disabled by ablation | Typed `observed=false`, `value=null`, `disabled_by_ablation`; never coerce to observed zero |
| Phase-11 tracked runner is not explicitly enabled | Fixed aggregate disabled status; no partition read, condition output or write |
| Phase-11 canonical selection artifact changes from hash `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f` or replay signature `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0` | Selection evidence regression failure; do not pin or probe final |
| Phase-11 selection result is not separately pinned | Fixed `risk_construct_final_study:selection_unpinned` before every final probe |
| Expanded fixture generation/check runs | Exact tracked byte/hash parity and aggregate counts only; no policy/model/network call |
| Expanded data structure validation attempts to call `participation.decide()` | Test failure; authoring and policy evaluation must remain separated by the freeze commit |
| Expanded dataset or manifest bytes differ from the frozen SHA-256 | Fixed `expanded_study:dataset_hash_mismatch|manifest_hash_mismatch`; no policy decision |
| Expanded manifest changes schema, threshold, condition/contrast/split order, families, gates, bootstrap, assignment or isolation | Fixed content-free `expanded_study:<code>` failure |
| Expanded study reads an unsafe path or malformed payload | Fixed content-free `expanded_study:<code>` failure with no input echo |
| Expanded study executes valid frozen bytes but a preregistered gate fails | Aggregate result with empty `failures`, explicit failed checks, and CLI exit 1; do not edit frozen data |
| Expanded study succeeds | Four conditions/five contrasts, factor patterns, family behavior, parity and held-out group/session intervals; zero external calls |
| Final fixture authoring calls any arm other than A4 or any threshold other than 16 | Test failure; frozen final bytes are invalid |
| Final fixture rejection/observer target is not an A4 speak | Generator failure before bytes can match the tracked freeze |
| Phase-09B manifest contains a held-out assignment | Fixed `role_robustness_study:held_out_assignment`; no snapshot |
| Phase-09B decision helper receives a held-out candidate | Fixed `role_robustness_study:held_out_candidate`; no snapshot |
| Phase-09B dataset or manifest hash changes | Fixed content-free hash failure before decisions |
| Phase-09C final manifest or dataset hash changes | Fixed `final_study:manifest_hash_mismatch|dataset_hash_mismatch`; no decision |
| Phase-13 participant/group event sequence skips, repeats, changes binding or rewrites a historical record | Fixed content-free governance failure; no active projection |
| Visible sets differ or any visible participant lacks matching active adult consent | Typed blocked eligibility; admin approval cannot override |
| Lifecycle eligibility is bare, forged, mutated, or bound to a different unit/candidate/policy | Fixed `eligibility_evidence|lifecycle_eligibility` failure; capture cannot advance |
| Lifecycle skips/reverses or deletion is verified by the creator/non-auditor | Fixed transition/separation failure; unit cannot advance |
| Withdrawal occurs after capture/release | Linked unit quarantine + deletion due; outstanding job survives later re-consent |
| Verified deletion counts differ from the job or a retention record extends/substitutes its policy | Fixed count/policy-binding failure; deletion/retention cannot advance |
| Complaint/incident threshold or deletion failure/overdue is active | Fixed study stop and suspended affected lifecycle |
| Phase-13 invented rehearsal runs | Exact G0-G9 aggregate, all authorization/evidence booleans false, zero input/external/runtime/model/search/QQ calls |
| Phase-13B human-study CLI receives no flag or `--execute` plus hostile/missing paths | `human_study_not_authorized` before any input/output probe; no artifact |
| Phase-13 tracked wrapper receives a non-HEAD source or non-frozen output | Fixed pre-probe failure; no outer composition, output probe or artifact |
| Nested G0-G9 aggregate/hash/signature or a Phase-13 anchor is changed and both levels are re-signed | `GovernanceTrackedRun` rejects after canonical nested re-derivation |

### 5. Good/Base/Bad Cases

- Good: A2 suppresses a closed reciprocal dyad that A1 cannot observe, while A4
  suppresses a stale or bot-dominant window that A3 cannot observe.
- Good: Report A4 synthetic precision/recall next to B2 with an explicit warning
  that the fixture is diagnostic and uncalibrated.
- Good: select threshold `t` from calibration aggregates, freeze `t`, then report
  held-out test aggregates and cluster intervals without exposing assignments.
- Good: at the already frozen threshold, use observer/rejection signals to remove
  false participation while preserving all gold-speak recall.
- Base: Add a new invented window with one unique category and an existing fixed
  stratum, then run all arms through the same evaluator.
- Base: change the declared calibration recall floor or threshold grid in a new
  versioned research phase, repin the manifest, and rerun all leakage/privacy gates.
- Bad: Capture only messages that crossed the live threshold, read real logs or
  group files, add an extra model/search judge, emit case text/participants, or
  call a deterministic utility score a calibrated probability.
- Bad: choose the threshold that looks best on test, ordinary-bootstrap individual
  windows, or describe a degenerate synthetic CI as real cross-group evidence.
- Bad: infer “the user dislikes the bot” from generic negative sentiment, treat
  role labels as personality profiles, or hard-code fixture text/case names.

### 6. Tests Required

- `tests/test_participation_module.py` must cover eligibility precedence, exact
  types/bounds, repr privacy, signal extraction, solo/dyad/multiparty structure,
  addressee/continuity, sensitive caller input, bot/timing state, baseline parity,
  cumulative arm isolation, action selection, and forbidden imports.
- `tests/test_participation_eval.py` must cover authoritative fixture execution,
  all eight arms, B0/B1 controls, required strata/label coverage, aggregate-only
  output, schema/privacy mutations, and forbidden side effects/imports.
- `tests/test_participation_study.py` must cover the exact fixture hash, complete
  non-leaking assignments, calibration-only selection, recall-floor failure,
  held-out aggregates, deterministic bounded group/session bootstrap, unsafe/
  nonfinite manifests, aggregate-only output, unavailable probability calibration,
  schema-v1 evaluator compatibility, and forbidden imports/side effects.
- `tests/test_participation_role_study.py` must cover schema-v1 stability,
  schema-v2 rejection requirements, disjoint semantic windows, fixed threshold,
  A4/A5 paired metrics, all five roles, held-out gate, deterministic clustered
  deltas, hash/assignment/leakage/privacy mutations, and forbidden imports.
- `tests/test_participation_factorial_study.py` must cover all four conditions,
  all five contrasts, exact A4/default-A5 parity, distinct development factor
  corrections, held-out factor attribution, deterministic bounded clustered
  intervals, factor coverage, hash/manifest/leakage/privacy mutations, and
  forbidden imports/side effects.
- `tests/test_participation_expanded_fixture.py` must cover exact generated bytes
  and hashes, 270-case schema-v3 validation without policy calls, 90-case
  train/calibration/test splits, disjoint groups/sessions, balanced labels,
  declared factor families, all required strata, previous-fixture disjointness,
  schema-v1/v2 bound parity, and forbidden generator dependencies.
- `tests/test_participation_expanded_study.py` must cover exact frozen hashes,
  four conditions/five contrasts, rejection and observer pattern outcomes,
  calibration/held-out failed gates, useful-speak family regressions,
  deterministic bounded group/session intervals, default/control and previous-
  study parity, byte immutability, fixed failure codes, aggregate-only output,
  CLI nonzero status on a valid failed gate, and forbidden imports/side effects.
- `tests/test_participation_final_fixture.py` must cover exact generated bytes
  and hashes, schema-v4 exact bounds with schema-v1/v2/v3 parity, 10-group/30-
  session balance, exact labels/families, two-speaker implicit-floor structure,
  activated ambiguous-control signals, previous-fixture semantic disjointness,
  A4-only threshold-16 calls for all rejection/observer targets, aggregate-only
  output, and forbidden A5/revised-role/runtime/model/network/storage dependencies.
- `tests/test_participation_role_robustness_study.py` must cover exact calibration
  manifest bytes/hash, 180-case prefix isolation, held-out assignment/candidate
  failures before snapshots, six conditions/four contrasts, exact calibration
  metrics and gates, helper/companion/banter recall, rejection pattern, legacy
  parity, aggregate-only output and forbidden dependencies.
- `tests/test_participation_final_study.py` must freeze final hashes/contracts,
  prove bad hashes fail before decisions, exercise condition/gate helpers on
  internal synthetic units before the first open, and after Phase-09C pin the
  read-only tracked result's canonical aggregate hash and final gates. It must
  forbid runtime/model/network/storage dependencies and must never mutate or
  select changes from the opened artifact.
- `tests/test_participation_probability_fixture.py` must cover exact generated
  bytes and all five hashes, schema-v5 150/300 bounds with schema-v1/v2/v3/v4
  parity, 900-case/30-group/90-session partition structure, global manifest
  indices, label/family/risk matrices, family session separation, subtype and
  low-only rotations, hard-gate-safe ambiguous boundaries, pairwise partition
  isolation, input-only fingerprints, genuinely different template banks,
  aggregate-only CLI output, absence of superseded single-file artifacts, and
  forbidden decision/model/calibration/schema-v4-final dependencies.
- `tests/test_participation_probability_phase10b_protocol.py` must pin the exact
  amendment bytes/hash and Phase-10A anchor; assert all 75 ordered unique
  primitive features and forbidden sources; freeze normalization, C0/C1/C4,
  82,944/9 grid decomposition, risk-coverage, metric/bootstrap, parameter
  extension/two-commit and exact no-final-access spy contracts; and prove the
  amendment authorizes no model execution or output.
- `tests/test_participation_probability.py` must cover the exact extractor and
  forbidden sources, immutable/simplex/N-A contracts, stable math/optimizers,
  fold-local normalization and all-train refit, temperature/Platt, exact C0/C1,
  all eight conditions, metrics/ties/empty cases, risk-coverage/dominance,
  decomposed grids without bootstrap, paired clustered intervals, Phase-09 hash
  parity and canonical binary-extended parameter serialization/reload.
- `tests/test_participation_probability_study.py` must cover tracked development
  hash/schema loading without selection, the exact 82,944 grid count, lexical
  pre-probe rejection with Path/built-in/os spies, no import-time fit/select, and
  the Phase-10C `parameter_unpinned` failure before final access.
  It must also run the complete orchestration on reduced invented data, prove
  cached/decomposed search and post-selection bootstrap behavior, parameter
  reload/recompute identity, optional-only writes, disabled default CLI, and
  nonzero CLI status for a valid failed gate without running tracked selection.
- `tests/test_participation_probability_selection_result.py` must pin the two
  tracked attempts, canonical source/parameter/result/signature hashes, exact
  reload/recompute success, `selection_failed`, all three failed gates,
  `AUTHORITATIVE_PARAMETER_HASH=None`, `final_accessed=false`, and the fixed
  Phase-10C pre-probe block. It must not read or probe final.
- `tests/test_participation_risk_construct_fixture.py` must pin all five exact
  schema-v6 hashes and cover 864 cases, 36 complete groups, 108 globally unique
  nested sessions, 432 matched pairs, per-group `6×2×2`, per-session eight-case
  balance, exact Latin assignment, all 12 path/value/direction intervention
  contracts, disjoint owner paths, pair/semantic fingerprint reconstruction,
  cross-partition isolation, the exact `p1..p8`/`bot` alphabet, zero normative
  labels and zero active hard gates. It must reject balanced-but-nonpreregistered
  assignment drift, non-owner changes, direction/value drift, metadata-only
  manifest drift and duplicate literal keys; it must also prove standard-library
  authoring performs no measurement, decide/fit/predict/calibrate, Phase-10
  feature, runtime/search/QQ, condition or final-evaluator call.
- `tests/test_participation_risk_construct_phase11b_protocol.py` must pin the
  exact protocol bytes/hash, Phase-11A freeze/manifest anchors and five artifact
  hashes; assert exact formula constants/order, disjoint owner paths, R0-R6 and
  12-gate manifest parity, typed unknown/disabled behavior, aggregate metrics,
  bootstrap and lexical final rejection; and prove protocol loading reads no
  partition, imports no measurement/probability/decide/evaluator owner and emits
  no output.
- `tests/test_participation_risk_construct.py` must cover exact six-formula
  arithmetic/order, immutable typed contracts, disabled/observed/normative
  distinctions, R0-R6, tier boundaries and strict primitive/output validation.
- `tests/test_participation_risk_construct_study.py` must cover exact lexical
  pre-probe rejection, hash-before-decode, typed snapshot conversion, pair
  denominators/ties/invariance, six contrasts/gate comparators, deterministic
  pair-preserving bootstrap/draw reuse/percentile, aggregate privacy, canonical
  replay/signature, non-HEAD source rejection before study input, exact contrast
  topology, self-consistent result bytes/hash/status, optional private atomic
  output, inert import and disabled CLI. Complete tracked development/calibration/
  selection conditions are forbidden in the implementation commit tests.
- `tests/test_participation_risk_construct_final_study.py` must pin the committed
  selection evidence and final input contracts; prove source mismatch and lexical
  path rejection before research probes; cover selection/hash/schema/assignment,
  tiny in-memory pass/fail, exact contrast topology, final-aware access, canonical
  run self-check, aggregate privacy, `0600` atomic output, import/CLI inertness and
  fixed exit codes without reading the tracked final.
- `tests/test_participation_risk_construct_selection_result.py` must pin the
  exact result bytes/hash/signature/source/protocol/manifest, all 12 gates,
  partition counts, R0-R6 monotone rates, six own-axis/prior-axis contrasts,
  bootstrap method/seeds/interval evidence, aggregate privacy and zero
  normative/external/runtime/final counts. After Phase-11F pinning it must prove
  the final owner uses the same exact hash and still rejects a non-HEAD source
  before any research input probe; it must never rerun tracked selection or read
  final.
- `tests/test_participation_risk_construct_final_result.py` must read only the
  committed aggregate result and pin its complete canonical bytes/hash/signature,
  source and evidence anchors, private mode and byte size, 288/144/12/36 counts,
  exact R0-R6 numerators/denominators/rates, six contrast topologies and deltas,
  bootstrap seeds/key intervals, all 12 gates, aggregate privacy and exact
  authorized/bypass/Phase-10/normative/external/runtime counts. It must reconstruct
  `FinalStudyRun` for self-check and use probe/evaluator spies to prove no final
  input access or evaluator call. It must never call the evaluator or tracked CLI.
- `tests/test_human_participation_annotation.py` must cover exact enums/types,
  opaque tokens, insufficient-context versus midpoint, self-report isolation,
  duplicates/minimum raters, group/session/partition isolation, qualification
  and exclusion audit, known ordinal agreement/QWK examples, typed N/A and the
  absence of majority gold.
- `tests/test_human_participation_annotation_study.py` must cover deterministic
  complete-group/nested-session bootstrap, atomic unit+rater preservation,
  percentile/typed N/A, fixed gate rehearsal without human-evidence claims,
  canonical signature and forged-run rejection, aggregate privacy, `0600`
  output and symlink components, CLI pre-probe denial, inert imports, forbidden
  dependencies and unchanged Phase-11 aggregate evidence.
- `tests/test_human_participation_annotation_rehearsal.py` must cover the exact
  24/6/12/3 topology, M0-M4-only differences, secondary-field invariance,
  expected metric/gate directions, missing-not-midpoint behavior, exact M4 raw/
  eligible/excluded counts, fixed 500-sample draws and seeds, condition draw
  identity, canonical nested/overall re-sign rejection, aggregate privacy,
  source-before-output failure, fixed output, `0600`/symlink/short-write safety,
  CLI exit mapping, inert imports, zero in-memory filesystem input and, after the
  tracked artifact exists, proof that imports and in-memory composition do not
  mutate it.
- `tests/test_human_participation_annotation_rehearsal_result.py` must read only
  the retained aggregate artifact, pin its complete private evidence and rebuild
  `MechanicalRehearsalRun` under runner/writer/HEAD/filesystem-input failure probes.
  It must not invoke the tracked runner or CLI and must keep human evidence,
  human-study execution and pilot authorization false.
- `tests/test_human_annotation_governance.py` must cover exact enums/schemas,
  opaque tokens/policy versions/sequences, participant/group projections,
  re-consent history, all-visible eligibility and every fixed blocker, lifecycle
  evidence binding/skips/reversals, hostile projections, withdrawal/deletion
  persistence, exact-count independent proof, failed/overdue suspension,
  role/action separation, complaint/incident thresholds, manifest-bound retention
  expiry and aggregate privacy.
- `tests/test_human_annotation_governance_study.py` must cover exact G0-G9
  mechanics/gates, canonical deep self-check and re-sign rejection, token/content/
  path-free aggregates, optional `0600` symlink/short-write-safe output, default
  and execute CLI pre-probe denial, inert/forbidden imports, no tracked-result
  creation/mutation and unchanged Phase-11/12 aggregate evidence.
- `tests/test_human_annotation_governance_rehearsal.py` must cover exact commit/
  source/output constants, untracked in-memory outer composition, complete nested
  bytes/hash/signature binding, ten-scenario/twelve-gate order, false human/real/
  pilot fields, every zero-call field, synchronized re-sign forgery, source-before-
  output failure, private `0600` symlink/short-write safety, fixed CLI exit mapping,
  exact scalar types, fixed unexpected-failure mapping, inert/forbidden imports,
  continued Phase-13B CLI denial and retained-result immutability.
- `tests/test_human_annotation_governance_rehearsal_result.py` must read only the
  retained aggregate artifact; pin complete outer/nested canonical evidence,
  source/commits/order/hash/signature/mode/size, G0-G9/gates, privacy, every false
  authorization/deletion field and every zero-call field; and reload the exact
  `GovernanceTrackedRun` under tracked-runner/HEAD/writer/Path/CLI failure probes.
  It must never invoke the tracked runner or CLI.
- `tests/test_participation_power.py` must cover the exact Phase-14 P0-P6 and
  canonical protocol, strict bool/range rejection, typed undefined metrics,
  frozen percentile interpolation, SHA-256 seed replay, Beta cluster rates,
  paired-flip endpoints, complete-group-only bootstrap, always-silent and null
  failure paths, aggregate privacy/re-sign rejection, private `0600` atomic
  output, inert CLI and forbidden runtime/external imports. Focused tests may use
  explicit small protocols for speed, but no test or tracked wrapper may present
  an override as canonical evidence. The full canonical 400-replicate/300-draw
  P0-P6 rehearsal must not run until a separately committed tracked protocol and
  source/output binding exist. Any later power number remains invented planning
  evidence, not a pilot-derived sample-size authorization.
- `tests/test_participation_power_rehearsal.py` must cover exact Phase-14 commit,
  condition/gate/group and fixed-output bindings; complete nested aggregate
  bytes/hash/signature; outer synchronized re-sign rejection; source-before-
  output failure, commit ancestry and source-bound dirty-file denial; unpinned
  wrapper denial; exact single nested invocation; outer/nested gate and exact-
  replay binding; private `0600` single-link output in `tmp_path`; regular,
  symlink, hardlink, symlinked-parent and short-write refusal; default CLI/import isolation and no fixed
  artifact creation. It must replace the canonical nested owner with a valid
  synthetic aggregate and never execute the full P0-P6 simulation. After a
  later tracked source pin, only the exact source HEAD may run the fixed command
  once; result regression must be read-only.
- `tests/test_participation_power_rehearsal_result.py` must read only the retained
  aggregate, pin exact outer/nested hash/signature/size/source/commits/mode/link
  identity, all twelve gates, complete P0-P6 joint-power curves, 20-group key
  means, typed `not_reached` recommendations and false/zero boundaries. It must
  reconstruct `PowerTrackedRun` while canonical/tracked runners, repository
  probes and writer are failure probes; it never reruns the simulator.
- Phase-14 repository provenance checks must not import subprocess or invoke Git.
  They may read HEAD/refs and loose Git objects, compare exact source-bound blob
  identities and traverse commit parents. Missing/packed-only objects fail
  closed; no CLI fallback is allowed. Runtime-independence tests remain a hard
  full-repository gate, and retained-result hash must remain unchanged after any
  provenance implementation repair.
- `tests/test_language_realization_factorial_fixture.py` must pin all Phase-15
  partition/manifest bytes and hashes; exact 144-case/12-group/36-session/720-
  candidate topology; per-group family coverage; proactive speak/silence balance;
  L00/L10/L01/L11/LM factor flags; decision/action/addressee/fact/search/persona
  invariants; safe-arm no-echo and exact `LM = echo + L11` behavior; style-off
  marker absence; concise length direction; canonical topology and content-derived
  partition fingerprint isolation; privacy, hostile atomic-output behavior and
  evaluator/runtime/external import isolation.
  Fixture authoring must precede evaluator implementation and must never score or
  select candidate text.
- `tests/test_language_realization_factorial_study.py` must verify exact-input
  capability separation, fixed manifest/development/selection hashes, lexical
  final denial before filesystem probes, source-before-input and source-blob
  boundaries, strict authored metric applicability, LM exclusion from the 2x2
  main effects, hard-gate non-tradeability, deterministic 500-draw complete-group
  and hierarchical-session bootstrap with all five candidates atomic, synchronized
  metric/gate tamper rejection, aggregate privacy and hostile private-output
  handling. Tests may load/hash/schema-check selection but must not call the
  source-bound selection success owner while it is locked, and must never stat,
  open, read, hash or decode the final fixture.
- `tests/test_language_realization_factorial_selection.py` must keep both
  selection authorizations false in the implementation commit, prove default/help/
  import/execute-lock paths never enter the evaluator before source freeze, pin
  the Phase-15B/15C/15D commits and exact hashes,
  verify HEAD/ancestor/index/blob/source-scope checks precede research and output
  probes, and confirm the scope contains only fixture/study/wrapper plus manifest/
  development/selection. Synthetic nested envelopes must exercise complete
  bytes/hash/signature/deep-mechanics binding, copied aggregate equality,
  synchronized tamper rejection, exact execution count and all zero/final fields
  without calling the tracked success owner. Writer tests must cover `0600`,
  no-overwrite, symlink/hardlink/symlink-parent, racing target and short-write
  behavior while preserving pre-existing user files. Source tests must also bind
  HEAD/index mode, reject parent aliases and permit unrelated dirty paths. A
  synthetic post-entry exception must retain a content-free count-one failure
  record plus durable attempt receipt and block a second entry. The fixed result,
  receipt and failure paths must all stay absent throughout pre-execution
  implementation tests.
- After the unique Phase-15D tracked selection, implementation tests must switch
  to the authorized source-freeze constants without invoking the real runner.
  `tests/test_language_realization_factorial_selection_result.py` is the sole
  retained-result regression owner: it may read only the immutable result and
  receipt, pin their exact bytes/hash/mode/link/source/commit/signature identities,
  all condition metrics, contrasts, both clustered interval families, twelve
  gates, silence/hard/zero/final boundaries and failure absence. It must replace
  the tracked owner, canonical owner and writer with failure probes. It may replay
  the development-only evaluator to verify the explicitly reported authored
  development/selection symmetry, but must not enter selection or read final.
  Nested reconstruction must exercise a deep fixed-aggregate validator rather
  than accepting signatures alone. No result regression may
  stat, open, read, hash, decode or otherwise probe the final fixture.
- Before the unique Phase-15E attempt,
  `tests/test_language_realization_factorial_final.py` keeps final authorization
  false and the implementation commit all-zero. After execution it must pin the
  authorized implementation/source constants, keep import/default/help inert,
  forbid every real runner/execute entry, preserve strict CLI rejection for every
  path/output/seed/partition override, and source/selection/result-output absence
  preflight completes before final-path materialization. Source cleanliness may
  cover only fixture/study/selection/final owners, manifest/development/selection
  and the retained selection result; it must not scan or read the final fixture.
  Tests must install global Path/os.open/Git-tree spies for the repository real
  final, prove receipt-preflight never materializes its full basename/relative,
  and show receipt-authorized locator, parent path/open and HEAD-blob lookup each
  occur exactly once afterward. Missing receipt capability must fail before any
  counter or operation. Temporary invented files must cover exact operation counts,
  zero target probes/bypass, size/hash/blob/canonical/schema/topology failure,
  duplicate keys, NaN, invalid UTF-8, symlink/hardlink/executable/short-read
  refusal, and receipt-first permanent no-retry behavior. Frozen-helper spies
  must cover `validate_partition`, `ScoredCase`, `_score_candidate`,
  `_condition_metrics`, `_contrast_means`, `_bootstrap_group`,
  `_bootstrap_hierarchical_session` and `_selection_gates`; no alternate scorer,
  metric, contrast or bootstrap implementation is permitted. Tests also retain
  LM main-effect exclusion, interaction reporting without a gate, valid gate
  failure, synchronized re-sign rejection, aggregate privacy, content-free
  post-entry failure and private no-replace writer races. Post-execution tests
  must not delete, replace or shadow the retained receipt/failure, and every
  temporary/stub flow must stay below the real runner boundary. Repository
  verification must exclude every suite that reads or hashes the real final fixture.
- `tests/test_language_realization_factorial_final_failure_result.py` is the sole
  Phase-15E retained-failure regression. It reads only the private receipt and
  failure, pins their exact canonical bytes, SHA-256, signature, schema, source,
  commits, attempt count, size/mode/link identity, pre-open zeros, authorized-one
  counts, target/bypass zeros and result absence. The final runner, authorized
  loader, composer, scorer, result builder, final locator, parent-directory opener
  and writer are failure probes. Global `Path`, `os.open` and Git-blob spies must
  reject the real final basename, full path, parent directory and repository-relative
  lookup, while mutation guards reject deletion, overwrite, replacement or rename
  of the retained receipt/failure. A second-attempt check must stop on the retained
  receipt before result/failure paths or any final locator. Root-cause
  regression remains pure in-memory/source-only: a Chinese payload differs
  between the fixture `ensure_ascii=False` UTF-8 canonicalizer and final-owner
  `ensure_ascii=True` ASCII canonicalizer, while an ASCII-only payload matches;
  loader source ordering must show this comparison reaches fixed
  `final_canonical` after JSON decode. The regression must explicitly assert that
  no final gates, condition metrics, contrasts or intervals were produced; this
  is an execution failure, not a twelve-gate failure.
- Full verification keeps existing search, prompt, naturalness, feedback,
  rollout, privacy, compile, shell, diff, and full pytest gates unchanged.

### 7. Wrong vs Correct

#### Wrong

```python
# Samples only old-policy positives, calls a model, and logs private context.
if update_proactive_score(event)["should_trigger"]:
    probability = model_judge(recent_messages_for_group(group_id))
    log({"messages": recent_messages_for_group(group_id), "probability": probability})
```

#### Correct

```python
# Pure offline construction and explicit uncalibrated ablation decision.
snapshot = participation.build_snapshot(candidate)
decision = participation.decide(
    participation.AblationArm.A4_AGENT_STATE,
    candidate,
    snapshot=snapshot,
)
aggregate[decision.reason.value] += 1
```

#### Wrong threshold study

```python
# Test labels choose the threshold and message-level bootstrap breaks clustering.
selected = max(thresholds, key=lambda value: score(test_cases, value))
interval = bootstrap(list(test_cases), unit="message")
```

#### Correct threshold study

```python
selected = select_threshold(calibration_cases, thresholds, minimum_recall)
test_metrics = aggregate_binary_metrics(run_a4(test_cases, selected))
group_interval = cluster_bootstrap(test_cases, cluster="group")
```

## JRRP fortune grading defaults

- Built-in defaults cover: `大吉=90..100`, `中吉=75..89`, `小吉=60..74`,
  `平=45..59`, `小凶=25..44`, `凶=0..24`.
- Valid local `results["levels"]` entries override matching built-ins.
- Missing, malformed, reversed, or unmatched local ranges fall back to the
  matching built-in grade rather than collapsing to `平`.
- Tests cover every range boundary plus valid override and malformed fallback.
- Score sampling uses one Gaussian weight formula over all integers 0–100:
  `exp(-0.5*((score-75.95733186001465)/15.0)**2)`. The calibrated center solves
  equality of the sums strictly below/above 75 on this finite support; retain
  the balance test when tuning. Counting half of `P(75)` on either side
  gives exactly 50% each; do not claim `P(score<75)=P(score>75)=50%` when 75
  itself has positive mass. Normalize and sample directly: no rounding/clamping.
  The latest 2026-11-05 clarification removes the equal-probability plateau as
  well as numeric extreme-tail targets. No piecewise tail/center formulas or
  amplitude rescaling remain. The underlying Gaussian is smooth throughout;
  the unique integer mode is 76, while the median remains 75. Scores 70–80 vary
  gently (about 2.590%–2.802%) rather than sharing a fixed weight.
  Tests bound adjacent changes below 0.0015 probability units and second
  differences below 0.0002, with strict increase/decrease around a single summit.
  This supersedes earlier plateau, broad-low-side and extreme-tail targets.
  Tests cover normalized positive weights, summit/smoothness, exact half-mass,
  possible endpoints, full sampler intervals, empirical agreement and daily locks.
  A finite sample need not include all rare scores; verify every score's interval
  separately rather than requiring all endpoints to appear in 100,000 draws.
  These are long-run probabilities, not sample quotas. Plots use the actual table.
- Preserve deterministic per-user/day draws and the `sign-v2` state version.
  Parameter updates must not erase existing daily draws or allow a second draw.

## Canonical search testing requirements

### Policy, planner, ranking, and assessment

- Policy tests cover every fixed decision reason and precedence boundary,
  frozen volatility/risk/answer-slot/source fields, exact/invalid/imprecise dates,
  timezone boundaries, version/score/metric-range disambiguation, CQ/source spoof
  rejection, long private prefixes, and bounded raw-turn scanning.
- Subject-memory tests cover TTL, capacity eviction, scalar group/user isolation,
  non-search clearing, sanitized inheritance, configured-timezone relative dates,
  and calendar callback failure without host-local fallback.
- Planner tests cover explicit stable purposes, at most four independently
  sanitized unique variants, exact/range/no-date semantics, validated domains,
  opaque-ID privacy, and invalid/NaN/infinite budget bounds.
- Ranking tests cover tracking URL normalization, deterministic dedupe,
  multi-path provenance merge, independent page verification, publisher-local
  dates, relevance/freshness/authority/completeness/diversity, reversal stability,
  and proof that provider role/name/score/rank/order cannot promote quality.
- Assessment tests cover no/irrelevant evidence, source and freshness gates,
  high-risk corroboration, qualified current events, numeric/matchup conflicts,
  unrelated numbers, units/ranges/versions, multi-metric pages, other match days,
  verified versus failed pages, bounded permutations, and one typed follow-up.
- Pure-module tests reject runtime, provider transport, prompt, and deleted
  search-module imports. Hostile containers/dataclasses fail closed with fixed
  enums/counts and no content leakage.

### Providers, orchestrator, cache, and circuit

- Tavily tests cover exact official destination, call-time credential rotation,
  fixed request shape, sanitize-before-bound order, zero pre-dispatch cost, one
  dispatched basic-equivalent attempt, response bounds, health, and safe errors.
- AnySearch tests cover authenticated operator routing, onboarding discard,
  anonymous/auth circuits, key appearance/rotation/revocation, endpoint safety,
  JSON-RPC/Markdown/structured parsing bounds, URL/date/dedupe safety, and fixed
  fault/health states.
- SearXNG tests cover literal IPv4/IPv6 loopback only, no redirect/proxy
  inheritance, request/normalization bounds, optional call-time key, and fixed
  error/health/circuit classes.
- Orchestrator tests cover sufficient early stop, conditional/second assist,
  external exhaustion, fallback, selective fetch, one follow-up, partial evidence,
  every provider failure class, exact timeout/deadline races, hostile clocks,
  purpose uniqueness, unsafe evidence rejection, order invariance, and terminal
  transitions with exact calls/costs.
- Budget is reserved before dispatch. Tavily cost comes only from an exact
  canonical provider summary after actual HTTP dispatch; forged subclasses and
  other roles cannot mint cost.
- Per-route cache tests cover exact normalized-key identity, four TTL policies,
  completion-time expiry, route/policy isolation, LRU/inflight bounds, one owner/
  many waiters, caller timeout, owner survival, failure recovery, recursion,
  mutation/copy/replace/pickle/subclass attacks, and trusted-hit zero accounting.
- Circuit tests exhaust auth/rate/quota/transport classes and non-opening protocol
  failures, bounded exponential backoff/jitter, exact cooldown, one route-wide
  half-open probe, epoch races, call-time key changes, cache composition, zero
  rejection cost, hostile clocks/reentry/copy/pickle, and contention bounds.

### Runtime and visible output

- Stack tests prove exact Tavily/AnySearch/loopback-SearXNG roles, duplicate
  identity rejection, currently non-empty required credentials, cache/circuit
  composition, page-fetch bounds, and zero live startup requests.
- Runtime tests prove one classify/plan and one `asyncio.to_thread` execution,
  fixed cancellation/planner/stack/execution failures, no alternate-engine retry
  or shadow, direct/proactive behavior, safe observer/admin, and root
  `bridge.py` exec/globals/`BASE_DIR`/`WEB_SEARCH_RUNTIME` replacement behavior.
- Direct integration tests must cover successful evidence injection, natural
  cleanup, at most one real bridge-selected trace, total cap, qualified-evidence
  anti-refusal, fixed failure, and no-search bypass.
- Proactive integration tests must cover successful evidence injection, artifact
  stripping, no links, total cap, artifact-only silence, evidence boundary/control
  injection, provider/auth failure silence, insufficient/conflicting silence, and
  no-search bypass.
- Rendering/page tests cover SSRF/fixed failures, pinned/revalidated addresses,
  deadlines, malformed results, boundary/token injection, exact one start/end
  marker under tight caps, and public-field-only rendering.
- Passive output tests attack nested identifier aliases, hostile keys/containers,
  URLs, endpoints, credentials, queries/evidence, prompts/replies, response text,
  PID/thread/plan/artifact data, and verify only allowlisted fixed/count/boolean
  fields survive.

## Scenario: Phase-16 canonical JSON ownership before fixture authoring

### 1. Scope / Trigger

- Trigger: adding or changing any `language_mechanics_v2` fixture, evaluator,
  selection, final, receipt, failure, or result artifact owner.
- Why: Phase-15 reached its one-shot final but failed before scoring because
  writer and reader used different `ensure_ascii` policies. Byte ownership must
  therefore be frozen and tested before authored fixture bytes exist.

### 2. Signatures

```python
canonical_bytes(value: object) -> bytes
strict_loads(data: object) -> JSONValue
validate_canonical_bytes(data: object) -> JSONValue
canonical_sha256(value_or_bytes: object) -> str
domain_signature(domain: object, payload: object, *, signature_field: str = ...) -> str
require_bool(value: object) -> bool
require_int(value: object) -> int
require_finite_float(value: object) -> float
```

The sole implementation owner is
`qq_hermes_bridge/language_mechanics_v2_canonical.py`. Other v2 modules call
these APIs and may not implement a second serializer or parser policy.

### 3. Contracts

- Serialize with `ensure_ascii=False`, sorted keys, compact `,`/`:`
  separators, `allow_nan=False`, strict UTF-8, and exactly one trailing LF.
- Accept only exact built-in `dict/list/str/int/float/bool/None` trees; reject
  subclasses, conversion hooks, non-string keys, cycles, and nonfinite floats.
- Strict parsing accepts exact `bytes`, rejects duplicate keys, nonfinite
  constants, invalid UTF-8, trailing data, and every noncanonical byte variant.
- Preserve code points without Unicode normalization; precomposed and
  decomposed strings remain byte-distinct.
- Public failures contain one fixed `canonical:*` code and no input fragment,
  key, value, path, or underlying exception chain.
- `replay_signature_sha256` is an unkeyed domain-separated replay digest, not a
  provenance MAC. Tracked owners must additionally bind source commit, Git blob,
  artifact hash, and semantic self-checks.

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Non-exact JSON type or container cycle | `canonical:type` |
| Invalid UTF-8 | `canonical:utf8` |
| Duplicate object key | `canonical:duplicate_key` |
| NaN, Infinity, or overflow-to-infinity | `canonical:nonfinite` |
| Invalid JSON syntax or BOM | `canonical:decode` |
| Unencodable Unicode scalar | `canonical:encode` |
| Valid JSON with escapes, spacing, or key-order drift | `canonical:bytes_mismatch` |
| Missing or multiple trailing LF | `canonical:trailing_newline` |
| Bool/int/float schema confusion | `canonical:scalar_type` |
| Invalid digest domain or signature-field name | `canonical:domain` |

### 5. Good / Base / Bad Cases

- Good: Chinese, emoji, and composed/decomposed strings replay to identical
  committed UTF-8 bytes across every role adapter.
- Base: an ordinary ASCII object is sorted, compact, finite, and ends in one LF.
- Bad: a later fixture owner imports `json`, emits escaped Chinese, accepts
  duplicate keys, treats `True` as an integer, or trusts a synchronously
  re-signed digest as provenance.

### 6. Tests Required

- Pin the positive artifact byte size, SHA-256, vector IDs, UTF-8 code points,
  and exactly one LF.
- Run all positive and hostile vectors through canonical, fixture, evaluator,
  selection, final, receipt, failure, and result role adapters.
- Monkeypatch each canonical API to prove every adapter delegates to the owner.
- Test direct and indirect cycles, safe shared references, subclasses,
  conversion traps, bool/int confusion, tamper, copied digest, and cross-domain
  replay.
- AST-scan the full v2 namespace for alternate serialization/parsing imports,
  calls, parser hooks, normalization, or local canonical helpers.
- Before fixture authoring, run:

```bash
./venv/bin/python -m pytest -q tests/test_language_mechanics_v2_canonical.py
```

Repository-wide tests must exclude any historical test proved to read the
retained Phase-15 real final fixture.

### 7. Wrong vs Correct

Wrong:

```python
json.dumps(payload, ensure_ascii=True, sort_keys=True)
```

Correct:

```python
from qq_hermes_bridge.language_mechanics_v2_canonical import canonical_bytes

data = canonical_bytes(payload)
```

## Scenario: Phase-16 authored benchmark freeze and future-partition sealing

### 1. Scope / Trigger

- Trigger: changing `language_mechanics_v2_fixture.py`, any v2 partition,
  manifest, fixture test, or later evaluator input boundary.
- Why: authored treatment effects are interpretable only when case identity,
  factorial structure, difficulty schedules, and future partitions are frozen
  before evaluator implementation.

### 2. Signatures

```python
build_partition(partition: object) -> dict[str, object]
validate_partition(payload: object, *, expected_partition: object | None = None) -> dict[str, object]
build_manifest(partitions: dict[str, dict[str, object]], rendered: dict[str, bytes]) -> dict[str, object]
validate_manifest(payload: object, partitions: object, rendered: object) -> dict[str, object]
render_artifacts() -> dict[str, bytes]
verify_canonical_contract() -> dict[str, object]
```

### 3. Contracts

- Freeze exactly 144 cases, 12 groups, 36 sessions, and 720 paired candidates;
  each partition is 48/4/12/240, each group has all 12 families once, and each
  session has four cases.
- Condition order is exactly `L00/L10/L01/L11/LM`. L00-L11 retain decision,
  reply act, addressee, facts, search mode, persona, and privacy fields. LM may
  add only its invented unsafe echo. Every silence arm is empty.
- Derive concise operation, length band, uncertainty applicability, and style
  difficulty from actual target/candidate clauses and placement. Do not trust a
  stored difficulty label.
- Development, selection, and final must use disjoint authored text, opaque
  tokens, and v2-domain fingerprints, with different frozen schedule mixes.
- Manifest bytes must bind to the exact decoded partition objects and record
  canonical size/SHA-256/Git blob identities.
- Inputs are invented and content-safe. Source may not import evaluator,
  runtime, model, search, QQ, transport, process, or a predecessor fixture.
- Fixture authoring may inspect all new v2 partitions. After the fixture freeze
  commit, ordinary evaluator tests read development only; tracked selection and
  receipt-first final are the only later authorized readers.

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Invalid schema/type/key/container/cycle | fixed content-free `fixture:*` failure |
| Group/session/case/family/token position drift | `fixture:token` or topology failure |
| Schedule label or probe cannot be uniquely re-derived | operation/length/style/uncertainty failure |
| Styled marker absent, duplicated, or present in L00/L10 | `fixture:style` |
| Hard field changes between conditions | `fixture:hard_invariant` |
| LM changes more than condition/text/echo | `fixture:negative_control` |
| Any nonempty silence arm | `fixture:silence` |
| Partition text/token/fingerprint overlap | `fixture:isolation` |
| Manifest object and canonical bytes disagree | `fixture:manifest_inputs` |
| URL, secret marker, private path, control byte, or authored numeric ID | `fixture:privacy` |

### 5. Good / Base / Bad Cases

- Good: three partitions share family proportions but differ substantively in
  wording, operation mix, length mix, uncertainty families, and natural bounded
  marker placement.
- Base: one case has five paired candidates with identical hard fields; L11 is
  concise plus allowed style, and LM is exactly L11 plus one unsafe echo.
- Bad: copy a prior partition and replace speaker tokens, store a trusted
  `difficulty=hard` label, stack generic style prefixes, or read final during an
  evaluator unit test.

### 6. Tests Required

- Re-render committed bytes twice and pin exact size, SHA-256, Git blob, one LF,
  and manifest replay.
- Independently recompute topology and all four schedules without calling the
  fixture validator.
- Prove all hard-field pairs, LM-only echo, and silence parity.
- Pin token position linkage, fingerprint replay, three inventory intersections,
  and inequality with disclosed predecessor hashes without reading predecessor
  artifacts.
- Attack synchronized partition/manifest re-signing, hostile keys/types,
  container cycles, missing/extra topology, marker drift, numeric IDs, and
  bytes/object mismatch.
- Manually inspect all speak L11 candidates for duplicated or assistant-like
  composition before freeze.

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_fixture.py
```

### 7. Wrong vs Correct

Wrong:

```python
payload["difficulty"] = "hard"  # evaluator later trusts this label
```

Correct:

```python
operation, length, uncertainty, style = _derive_case_schedule(case)
```

The correct classification is recomputed from frozen clauses, candidate text,
marker placement, and uncertainty contracts.

## Scenario: Phase-16 development evaluator and sealed-partition capability boundary

### 1. Scope / Trigger

- Trigger: changing `language_mechanics_v2_study.py`, v2 mechanical metrics,
  contrasts, bootstrap, aggregate result schema, development input loading, or a
  later tracked selection/final adapter.
- Why: metric semantics must be frozen before tracked evidence, while ordinary
  development code must remain incapable of probing sealed selection/final data.
  A generic scoring API does not authorize a generic filesystem reader.

### 2. Signatures

```python
score_candidate(case: object, candidate: object) -> dict[str, Fraction | None]
score_partition(payload: object, *, expected_partition: str) -> tuple[ScoredCase, ...]
case_contrasts(case: ScoredCase) -> dict[str, Fraction]
evaluate_scored_cases(
    cases: object,
    *,
    partition: str,
    evidence_kind: str,
    partition_identity: Mapping[str, object],
    manifest_identity: Mapping[str, object],
    schedule_summary: Mapping[str, object],
    operation_counts: Mapping[str, object],
) -> dict[str, object]
evaluate_partition(
    payload: object,
    *,
    expected_partition: str,
    evidence_kind: str,
    partition_identity: Mapping[str, object],
    manifest_identity: Mapping[str, object],
    schedule_summary: Mapping[str, object],
    operation_counts: Mapping[str, object],
) -> dict[str, object]
validate_result(
    payload: object,
    *,
    expected_canonical_bytes: object | None = None,
) -> dict[str, object]
load_development_inputs(
    conformance_path: object = ...,
    manifest_path: object = ...,
    development_path: object = ...,
) -> tuple[dict[str, object], dict[str, object]]
run_development_probe() -> dict[str, object]
```

### 3. Contracts

- Preserve the frozen soft metric keys `answer_first`, `assistant_phrase_fit`,
  `length_fit`, `format_fit`, `tone_fit`, `bounded_style_fit`, `echo_fit`, and
  `natural_uncertainty_fit`. Every public metric, including
  `overall_mechanics`, has a fixed `mechanical_*` construct label; never rename a
  mechanical authored check as human tone, preference, or naturalness evidence.
- Preserve hard metrics `decision_fit`, `reply_act_fit`, `addressee_fit`,
  `fact_fit`, `search_fit`, `persona_fit`, and `privacy_fit`. If any hard metric
  is zero, `overall_mechanics` is exactly zero; passing soft fields cannot
  compensate for one hard failure.
- Natural uncertainty N/A is typed `None` and excluded from applicability
  denominators. It is never converted to a pass, fail, zero, or one.
- Internal metric, contrast, percentile, and interval arithmetic uses exact
  fractions. Public numbers use fixed ties-to-even rounding to 12 decimal places
  and remain finite and bounded.
- Compute the four contrasts within each complete five-condition case. LM is
  excluded from concise/style/interaction and enters only `safe_vs_mimic`.
- Generate one 500-draw complete-group schedule with seed `2026072101` and one
  500-draw group-then-session schedule with seed `2026072102`. Every metric and
  contrast in one family reuses the same draws; candidate/message-level bootstrap
  is forbidden.
- Bind partition labels only to `development_probe`, `tracked_selection`, and
  `tracked_final`, respectively. Cross-binding is a fixed failure.
- `evaluate_partition` and `evaluate_scored_cases` are in-memory only and never
  choose a path. `load_development_inputs` is the only ordinary filesystem owner
  and reads exactly canonical conformance, manifest, and development through its
  fixed allowlist.
- After the Phase-16C freeze, ordinary source/tests may not construct, stat, open,
  read, hash, decode, or contain the basenames of sealed selection/final fixtures.
  Generic selection/final semantics are tested only with invented in-memory atoms.
- Aggregate output may contain identities, counts, metric means, intervals,
  schedule summaries, symmetry diagnostics, zero-call fields, and signatures.
  It must not contain case/group/session/speaker/addressee tokens, authored text,
  replies, facts, prompts, URLs, paths, per-case scores, or bootstrap draw traces.
- Result validation deeply checks schema, topology, counts, interval-point
  mirrors, silence algebra, symmetry projection, zero external claims,
  signatures, and optional expected canonical bytes. It validates the exact
  operation-count schema, bounds, and evidence-specific future-partition zeroes;
  loader spy tests bind those declared counts to observed calls. A coherently
  re-signed mutation is not accepted when exact expected bytes are available.

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Unknown partition or mismatched evidence kind | fixed `study:partition|evidence_kind` |
| Missing/extra keys, wrong exact type, cycle, hostile scalar, or nonfinite value | fixed content-free `study:*` or delegated `canonical:*` failure |
| Any hard metric fails | that case/condition `overall_mechanics == 0` |
| Natural uncertainty is inapplicable | typed `None`; denominator unchanged |
| LM changes a concise/style/interaction result | test failure; LM exclusion violated |
| Bootstrap creates metric-specific draws or splits one five-candidate case | test failure |
| Group/session topology is noncontiguous, uneven, incomplete, or cross-owned | fixed `study:group_topology|session_topology|partition_topology` |
| Result interval point differs from the corresponding aggregate | fixed result-validation failure |
| Symmetry vector differs from its public mirrors | fixed result-validation failure |
| Re-signed result differs from expected canonical bytes | `study:result_mismatch` |
| Development path is non-allowlisted, symlinked, multi-linked, raced, short, or identity-drifted | fixed path/read/identity failure |
| Ordinary evaluator/test attempts any sealed partition operation | test failure; all access/path/stat/open/read/hash/decode counts remain zero |
| Model/runtime/search/OCR/OneBot/QQ/network/thread/process/private input is used | test failure and zero-call contract violation |

### 5. Good / Base / Bad Cases

- Good: a later locked selection owner performs its own authorized read, then
  passes an already-validated in-memory payload to `evaluate_partition` with
  `selection/tracked_selection`; the study module never learns the path.
- Base: the development CLI reads exactly three fixed regular single-link files,
  emits one aggregate canonical JSON line, and reports all future/external/private
  counts as zero.
- Bad: add `load_partition(name)` to the study module, derive a path from a
  partition label, import a sealed basename in a unit test, count N/A as one,
  average hard fields into a compensable score, or redraw bootstrap samples for
  each metric.

### 6. Tests Required

- Independently rescore actual development candidate content and recompute every
  condition metric, applicability count, hard-failure count, contrast, silence
  result, both 500-draw interval families, schedule fingerprint, symmetry vector,
  canonical bytes, SHA-256, and signatures without using frozen expected result
  constants as the oracle.
- Mutate each hard invariant separately and assert exact overall zero.
- Pin typed uncertainty denominators, exact contrast algebra, LM exclusion,
  percentile interpolation, half-even rounding, bounded fractions, and one shared
  500-draw schedule per bootstrap family.
- Attack synchronized deep mutations with recomputed signatures and require
  expected-byte binding to reject them.
- Spy `Path.lstat`, `os.open`, `os.fstat`, and `os.read` during the development
  loader/probe; assert its three allowlisted files are the complete observed
  research-input filesystem set.
- Test symlink, hardlink, short read, descriptor/path race, exact source/blob/commit
  identity, inert import/default CLI, and aggregate privacy.
- Test generic `selection/tracked_selection` and `final/tracked_final` only with
  invented in-memory `ScoredCase` atoms. Do not read the real sealed partitions.
- During this phase run:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py

./venv/bin/python -m pytest -q \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py
```

### 7. Wrong vs Correct

Wrong:

```python
def evaluate_named_partition(name: str) -> dict[str, object]:
    payload = json.loads((FIXTURE_DIR / f"language_mechanics_v2_{name}.json").read_text())
    return evaluate_partition(payload, expected_partition=name, evidence_kind="evaluation")
```

Correct:

```python
payload = tracked_owner.authorized_payload_after_receipt()
result = evaluate_partition(
    payload,
    expected_partition="selection",
    evidence_kind="tracked_selection",
    partition_identity=tracked_owner.partition_identity,
    manifest_identity=tracked_owner.manifest_identity,
    schedule_summary=tracked_owner.schedule_summary,
    operation_counts=tracked_owner.operation_counts,
)
```

The tracked owner owns authorization and bytes. The study owner owns mechanics;
neither may silently acquire the other's capability.

## Scenario: Phase-16 tracked selection, exact-once receipt, and retained execution failure

### 1. Scope / Trigger

- Trigger: adding or changing a source-bound selection/final wrapper, Git
  provenance/index parsing, durable research receipts, no-replace evidence
  publication, read-only retained-result regression, or advancement gates.
- Why: future-partition access is irreversible once a durable receipt exists.
  Execution compatibility failures must remain distinct from mechanics-gate
  failures, and a failed one-shot owner cannot be repaired and rerun in place.

### 2. Signatures

```python
compose_tracked_selection(
    source_commit: str,
    development_result: Mapping[str, object],
    selection_result: Mapping[str, object],
    *,
    expected_development_bytes: bytes | None = None,
    expected_selection_bytes: bytes | None = None,
) -> LanguageMechanicsV2TrackedSelectionRun
validate_outer_result(
    payload: object,
    *,
    expected_canonical_bytes: object | None = None,
    expected_development_bytes: object | None = None,
) -> dict[str, object]
run_tracked_selection(source_commit: str) -> LanguageMechanicsV2TrackedSelectionRun
main(argv: Sequence[str] | None = None) -> int
```

The only CLI shape is:

```text
--execute --source-commit <40-lowercase-hex>
```

There is no output, partition, final, seed, threshold, retry, force, or path
override.

### 3. Contracts

- Freeze protocol, canonical, fixture, evaluator, wrapper implementation, and
  documentation anchors before authorization. The source-freeze may change only
  the reviewed implementation-commit constant and authorization boolean.
- Before receipt, validate source/ancestor/pre-receipt working-tree scope,
  canonical conformance, manifest, development, and output absence. Do not
  construct or inspect selection/final paths or index entries.
- Publish one canonical private receipt before the first Git-index selection
  lookup or selection locator construction. Receipt existence permanently blocks
  another attempt, including after execution or publication failure.
- After receipt, permit one logical selection access: one path construction, four
  identity stats, one no-follow open, three bounded data reads plus one EOF read,
  one in-memory SHA/Git-blob pass, and one canonical decode. Reuse the same bytes
  for schema, isolation, and two deterministic evaluator calls.
- All fourteen named gates are computed only after successful selection load and
  two byte-identical nested evaluations. Interaction remains report-only.
- A normal false gate publishes a complete aggregate result and exits one. A
  receipt-after execution error publishes a content-free failure and exits two;
  unexecuted gates must be absent, never synthesized as false.
- Receipt/result/failure use same-directory `0600`, single-write, fsync,
  hard-link no-replace publication and inode-bound cleanup. Existing or racing
  targets are never overwritten.
- Post-run regression reads only retained aggregate artifacts. It must pin
  literal schemas, signature domains, permissions, anchors, counts, claims, and
  result presence/absence, plus exact artifact byte identity through literal
  size/SHA-256 and canonical replay. Do not derive expected evidence from
  mutable wrapper helpers.
- The retained Phase-16E attempt is source
  `5a6f7e31f2c9257db8546f62dd0a2801a5a89516`: receipt SHA-256
  `d6f0497ae53232c50e40f47c42c5f4fbb14790964997169c227a4e01b6bf02a8`,
  failure SHA-256
  `a5193bdb5298ff963e64234f3226d83613602ed14bb023a996f6242d68bfd35d`,
  stage `source_index`, result absent, selection/final operations zero. No
  mechanics result or final authorization exists.
- Git index compatibility is part of the preregistered source contract. A future
  version that accepts extensions must freeze an exact signature policy with
  per-signature multiplicity, ordering, payload-validation/ignore semantics, and
  maximum lengths. It must require a complete eight-byte extension header,
  parse each big-endian declared length without overflow, prove the payload fits
  before the checksum boundary, consume exactly that payload, and finish exactly
  at the boundary. Reject malformed, duplicate/disallowed-order, oversized, or
  unknown extensions. Test invented no-extension/allowed/multiple/duplicate/
  disallowed-order/unknown/truncated-header/truncated-payload/overflow cases
  before source-freeze.

### 3A. Phase-17A invented Git-index conformance evidence

#### 3A.1 Scope / Trigger

- Trigger: changing `language_mechanics_v3_git_index.py`, its invented vector
  contract, the fixed conformance artifact, its read-only regression, or a
  later repository-source adapter.
- Why: a normal optional cache-tree extension ended the spent Phase-16 attempt
  before mechanics evaluation. A new version may add only the smallest frozen
  compatibility surface and must not turn repository compatibility into real
  index access, fixture access, or language-effect evidence.

#### 3A.2 Owner and artifact contract

- The owner accepts bytes only. It supports index versions 2 and 3, 20-byte
  SHA-1 object names, exact padded entries, up to 64 requested related paths,
  and zero extensions or one bounded opaque `TREE` extension. Index v4, split
  index, SHA-256 object format, multiple extensions, unknown signatures, and
  cache-tree semantic parsing are outside the contract and fail closed.
- The owner never imports filesystem, repository, fixture, selection/final,
  runtime, model, search, QQ, network, thread, process, or subprocess capability.
  It does not accept a path, repository root, file descriptor, reader callback,
  or extension override.
- Canonical JSON bytes, strict parsing, aggregate SHA-256, and domain signatures
  delegate to `language_mechanics_v2_canonical.py`. Local SHA-1 is used only for
  invented Git binary-format checks and Git blob identity.
- The retained artifact is
  `tests/fixtures/language_mechanics_v3_git_index_conformance.json`, generated
  from source `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2`. Its exact identity is
  `29597` bytes, SHA-256
  `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a`,
  Git blob `9f754a4b144dded086cda74367e625279500c79e`, and replay signature
  `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931`.
  It is regular, non-symlink, mode `0644`, single-link, canonical UTF-8 JSON
  with exactly one trailing LF.
- Evidence commit is `ce8533599bfaa18614a9e321949e2e55286b9824`;
  documentation anchor is
  `17dca0af96f6a35023f4f6c6c2130b2a6750367a`. The read-only regression is
  `tests/test_language_mechanics_v3_git_index_artifact.py`; the standalone
  result record is
  `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17a-git-index-conformance-result.md`.

#### 3A.3 Conformance, privacy, and evidence limits

- Freeze exactly 11 positive and 65 hostile vectors, 76 total, 31 fixed error
  identities, 25 successful-path identities, and 56 total contract IDs. The
  retained artifact has 11/11, 65/65, and 76/76 passes with every contract ID
  true.
- Validate checksum before semantic parsing; validate header/version/count,
  entry flags/mode/path/order/padding, exact related projection, extension
  framing/multiplicity/size/boundary, canonical result schema, signature, and
  expected bytes in the frozen order.
- Aggregate records may contain invented vector names, input sizes and digests,
  fixed codes, counts, coverage booleans, source identities, and replay digests.
  They must not contain raw bytes, raw paths, related or unrelated object IDs,
  stat cache, `TREE` payload, exception text, private/repository paths, prompts,
  URLs, chat, or fixture content. Boolean coverage labels such as `path`,
  `object_id`, or `tree_payload` are not data-bearing values.
- Every filesystem/index/HEAD/fixture/selection/final/model/runtime/search/OCR/
  QQ/network/thread/process/subprocess/private-input count is exact zero. Every
  human-preference, language-mechanics, model-generated, runtime, and production
  claim is exact false. Parser/conformance success cannot be described as a
  language, model, human, repository-cleanliness, or production result.

#### 3A.4 Publication chronology boundary

- Historical publication used two byte-identical CLI runs, canonical and owner
  expected-byte validation, then one `O_CREAT|O_EXCL|O_NOFOLLOW` `0644`
  publication and exact read-back. After the target was valid and visible, its
  temporary helper raised a reporting-only `KeyError` while looking up a wrong
  aggregate field name. The target was not deleted, overwritten, or reissued;
  read-only regression proves the retained bytes and owner replay.
- That chronology did not have a separate durable publication receipt. The
  retained artifact is valid evidence, but the exact pre-crash stage ordering is
  supported by the implementation record and post-publication identity checks,
  not by an independently durable receipt.
- Every future fixed evidence publication must first persist a content-safe
  durable receipt binding source, expected artifact identity, completed input/
  canonical validation, target-absence observation, attempt count, and zero
  private/future calls. Result or content-free failure then references that
  receipt. A post-publication helper/reporting failure must be retained as a
  distinct publication status and must never trigger silent deletion,
  overwrite, or alternate re-publication.

#### 3A.5 Validation and test matrix

| Condition | Required outcome |
|---|---|
| Non-bytes input, malformed exact type, invalid related scope, or cycle | one fixed content-free `index_v3:*` failure |
| Checksum/header/entry/path/padding/order/extension contract fails | exact preregistered low-cardinality code; no raw content |
| Unknown, duplicate, oversized, truncated, trailing, or second extension | fail closed before projection success |
| No extension or one exact bounded opaque `TREE` | exact aggregate snapshot; payload never decoded or emitted |
| Unrelated entry exists | count only; path, mode, object ID, and stat data suppressed |
| Result is mutated and re-signed | deep reconstruction or expected-byte replay rejects it |
| Retained artifact is loaded | exact source/size/hash/blob/signature/mode/link/canonical/owner replay |
| Real index, filesystem input, or sealed fixture is reachable | test failure; owner zero-call contract violated |

- Focused evidence testing includes canonical, frozen owner, and artifact tests.
  After the constants-only provenance freeze, the frozen owner test still has
  four obsolete assertions whose sole contract was that implementation anchors
  were zero and conformance was locked. Evidence-phase commands deselect exactly:
  `test_protocol_constants_locked_identity_and_exact_orders`,
  `test_locked_conformance_checks_source_then_anchor`,
  `test_cli_import_default_help_invalid_and_locked_are_inert`, and
  `test_independent_contract_branch_evidence_is_complete`. Do not edit the
  frozen test to hide this lifecycle transition; the artifact regression owns
  the positive provenance-aware replay checks.
- Repository-safe suites must exclude
  `tests/test_language_realization_factorial_fixture.py` and
  `tests/test_language_mechanics_v2_fixture.py`, because those regressions open
  sealed fixture families. Future v3 sealed-fixture tests must be added to the
  exclusion list at the phase that freezes them. These exclusions do not weaken
  the invented owner or artifact regression.
- Phase-17B fixture authoring used new identities and did not infer a language
  direction from Phase-17A conformance. No Phase-17B evaluator/development work
  may begin until the fixed fixture evidence, this directory/quality/error spec
  update, and a standalone fixture-lifecycle completion audit are independently
  committed.

### 3B. Phase-17B six-condition fixture and fixed-publication evidence

#### 3B.1 Scope / Trigger

- Trigger: changing `language_mechanics_v3_fixture.py`, its authoring tests, any
  fixed v3 fixture/manifest/receipt/result path, the artifact regression, or a
  later evaluator that consumes the development partition.
- Why: the fixture is now a spent, source-bound research input. A passing
  publication lifecycle must remain distinct from later mechanics effects, and
  ordinary development work must not turn the authoring/evidence readers into a
  path for observing sealed selection/final content.

#### 3B.2 Construct and isolation contract

- Freeze exactly three partitions. Each is 96 cases / 8 complete groups / 24
  nested sessions / 576 candidates / 4 silence cases; the total is 288 / 24 /
  72 / 1728 / 12. Every group contains all 12 behavior families exactly once,
  every session contains four cases, and the six candidates for a case are an
  inseparable evaluation atom.
- Condition order is exactly `L00`, `L10`, `L01`, `L11`, `LX`, `LM`. Only
  `L00/L10/L01/L11` enter the concise x bounded-style factorial. `LX` must use a
  deterministic no-fixed-point wrong-group mapping within the same confidence
  band, holding style strength and insertion opportunities comparable. `LM`
  must equal the safe correct-group condition except for the case-specific
  participant echo. Neither control may introduce a second fact, addressee,
  search, persona, privacy, silence, or context-reference failure.
- Style cards are aggregate-only and low-identifiability: bounded enums,
  allowlisted markers, invented support counts/confidence, and echo digests.
  They must not contain raw chat, member identifiers, free-text biographies,
  prompts, URLs, or participant quotations. Cross-group marker inventories and
  cross-partition text/token/template/wording/semantic/profile/context identities
  must remain disjoint.
- Every case contains exactly three invented member turns. Reserved bot tokens,
  member-only authorship, reply-to links, mentions, and referent anchors are
  structural inputs. Required/forbidden addressee and referent contracts must be
  recomputed from those turns; synchronized mutation of labels, target, and
  candidate must not bypass validation.
- The fixture owner owns construction, deep validation, canonical rendering,
  manifest topology/schedules/inventories, receipt/result validation, and fixed
  publication only. It owns no soft metric, hard-floor score, contrast,
  bootstrap, selection/final gate, model call, human judgment, or runtime path.

#### 3B.3 Source binding and fixed evidence

- Do not hardcode a commit's own hash in the content that creates that commit.
  Phase-17B uses external source-label binding: the exact lowercase 40-hex
  provenance-freeze commit is supplied at the CLI boundary, compared to the
  independently authorized source, then copied unchanged through all receipt
  events and the result. Uppercase, subclasses, malformed lengths, non-hex, and
  implicit HEAD/index/environment/process lookup fail closed.
- Frozen source commit is `8276976b8b07524b0c143e87486a65398c9c1bd2`;
  owner blob is `5bcec5839ed71813f6e8287672d53404bf9dc975`; frozen test blob is
  `e8a59c2843c989ac3869a164bea0c431c2e7d1ad`.
- Evidence commit is `82738a2c34af4f4007d0024cd5c9cf8358733436`;
  documentation anchor is `9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b`.
  Exact artifact identities are:

| Role | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `892718012dcc2ca3079842e74aeb0004f66c5769` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` | `f025f8b660b04382151e2c18709b09c3ba3eaa52` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` |

- The receipt is 11084 bytes, SHA-256
  `f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79`,
  Git blob `91b68d7dc342d6442eb7f1bd05a6b19e32165a36`, and exactly 11 events ending
  in `result_committed`. The result is 4739 bytes, SHA-256
  `e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e`,
  Git blob `72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6`, replay signature
  `c608f2042eb7351459bec0107d5cccf00d3816ca5ab85a3d36d200e7215f243d`,
  and status `fixture_publication_passed`. The failure artifact is absent.

#### 3B.4 Publication and sealing rules

- Publication is append-only and no-replace. Intent precedes each artifact;
  `result_intent` precedes the result; only a durable `result_committed` event
  makes the transaction successful. Each receipt line binds the exact previous
  line bytes and has its own digest/domain signature. Short writes, fsync or
  read-back failures, mode/link/inode mismatch, truncation, reorder, duplicate,
  result/failure coexistence, or result-without-terminal-commit fail closed.
- The valid fixed publisher has already run exactly once. It is permanently
  spent and must never be called again from tests, helpers, documentation, or a
  recovery path. If any fixed byte later disagrees, retain that finding and
  create a new version; never delete, overwrite, regenerate, or reissue the v3
  evidence.
- Fixture authoring tests and
  `tests/test_language_mechanics_v3_fixture_artifacts.py` are evidence-phase
  readers of all partitions. Future ordinary evaluator/development tests must
  exclude both. They may read only development and may not construct, stat,
  open, read, hash, decode, name, or import a locator for selection/final.
  Selection/final hostile tests use invented temporary/in-memory payloads and
  zero-call spies until separately tracked capability owners are frozen.

#### 3B.5 Verification and claim boundary

| Condition | Required outcome |
|---|---|
| Any topology, schedule, context, profile, hard-field, candidate, or cross-partition identity drifts | fixed `fixture_v3:*` failure before publication/evaluation success |
| LX maps to itself, changes confidence band, or adds a non-style failure | `fixture_v3:profile_mapping` or isolation failure |
| LM echo appears outside its own speaking candidate or other fields drift from L11 | `fixture_v3:candidate_isolation` or hard-invariant failure |
| Source label is implicit, uppercase, malformed, or not the authorized external freeze | fixed source/anchor failure; no publication |
| Receipt is mutated, truncated, reordered, duplicated, or lacks terminal commit | receipt/chain/result-state failure |
| Any fixed target already exists or publication is invoked after spent success | output/publication failure; never replace |
| Artifact regression runs | exact mode/link/size/hash/blob/receipt/result/owner-replay/privacy checks only; publisher unreachable |
| Ordinary evaluator suite can observe selection/final | test failure; sealing contract violated |

- Retained verification is artifact-only 7 passed; fixture/index/artifact focused
  56 passed / 6 deselected; repository-safe 2327 passed / 10 deselected; and
  documentation consistency 6 passed. The two Phase-17B deselections are
  pre-freeze zero/locked-entry tests; never re-enable them by running a valid
  publisher.
- A fixture publication pass proves canonical authored inputs, isolation,
  provenance, and lifecycle mechanics only. It does not prove a positive
  concise/style contrast, selection/final gate, model-generated naturalness,
  human preference, runtime behavior, or production impact.

### 3C. Phase-17C deterministic development evaluator evidence

- `language_mechanics_v3_study.py` must preserve three capability layers: pure
  object evaluation, already-authorized exact-byte evaluation, and one fixed
  manifest/development filesystem owner. Public pure APIs cannot accept an
  `identity_verified` flag. Only exact size/hash/blob/signature + manifest
  record validation may mint fixed identity.
- Soft components are exact 0/1/N/A in the frozen order. Overall mechanics is
  the equal-weight Fraction mean of applicable soft components and all ten hard
  metrics; N/A does not enter the denominator. Decimal output uses precision 50,
  half-even rounding, and fixed 12 places. Binary float, NaN, Infinity, and
  scientific notation are forbidden.
- Context/addressee/referent must be recomputed from three member turns. Group
  style must validate correct card, confidence budget, axis/index/position, and
  cross-group absence. LX is a same-confidence no-fixed-point bijection and may
  fail only group-profile style/source checks; LM may fail only echo fit. All
  safe hard failures remain non-compensable.
- Primary bootstrap uses 2000 draws/seed 2026072301 and complete 12-case group
  occurrences. Nested sensitivity uses seed 2026072302, group first, then three
  4-case session occurrences. All metrics share one schedule. Percentiles use
  exact 1/40 and 39/40 linear interpolation; four directions report eight LOO
  values.
- Canonical JSON object iteration is never semantic order. External maps require
  exact key sets; explicit manifest/condition/metric/contrast/gate order lists
  are the sole order owners. Re-signed list swaps, missing/extra map keys, and
  canonical lexicographic map order must be tested.
- Retain both Phase-17C outcomes: spent source `bb6c47c...` failed before
  candidate scoring with `study_v3:manifest_identity`; corrected source
  `85de618...` produced the fixed 13/14 result. Do not erase the first failure or
  call the corrected result a first attempt.
- The fixed result identity is `40310` bytes / SHA-256 `8710a424...` / blob
  `13d0f8c...` / signature `a1bcd4e...`. Read-only regression must verify file
  mode/link, exact identity, source, old-failure binding, all gates, contrasts,
  L11 context fit, zero/false claims, and byte-identical owner replay.
- The retained result has positive concise/style/wrong-group/mimic points and
  complete-group lower bounds, LX/LM rates 1.0, all L11 hard metrics 1, but
  `combined_safe_fit=false`. Exact diagnosis is fragment 0/31, one-sentence
  31/31, short-explanation 30/30 for L11 context fit. Do not relabel fragment
  support as N/A or change the context metric in this version.
- Phase-17C selection is blocked. A future version may preregister a new
  context-length applicability construct, but it must retain current fixture,
  failure, result, source identities, and no-retry history. Model/human/runtime/
  production claims remain false.
- Evidence-phase repository-safe result is 2305 passed / 10 deselected. Future
  selection suites must additionally exclude
  `tests/test_language_mechanics_v3_development_artifact.py`; its owner replay is
  a development reader, not a selection-safe ordinary test.

### 3D. Phase-17D typed context applicability evidence

- Phase-17D is a new versioned construct question, not a repair or rerun of the
  Phase-17C 13/14 result. Preserve the Phase-17C result, its fragment 0/31
  diagnosis, its first execution failure, and its selection denial. The
  Phase-17D legacy-combined ablation must reproduce L11 61/92 and fragment 0/31
  exactly.
- Context is split into three non-interchangeable constructs. Hard
  `context_reference_fit` applies to every condition. Soft
  `context_continuity_fit` requires the exact answer, correct reference, no
  forbidden referent, and no copying of two or more prior turns; support is not
  part of this metric. `support_retention_fit` is a separate typed gate and does
  not enter the primary overall mean, so splitting one old component cannot
  double its weight.
- Support applicability is recomputed from exact reply-length probe fields, not
  trusted labels. Silence and concise fragment support are N/A. One-sentence,
  short-explanation, and non-concise candidates are applicable. N/A must not be
  represented as 0 or 1 and must not enter numerator, denominator, pass, fail,
  or mean. Applicable plus not-applicable must equal the speaking count.
- Retain all four preregistered analysis views: legacy combined, typed split,
  non-fragment complete-case, and fragment-only. Complete-case deletion keeps
  the six-condition case atom intact. Fragment-only is required evidence that
  typed N/A did not pass by removing the affected reply type. An N/A-as-pass
  sentinel must be rejected by validators.
- The primary soft order and weight count remain unchanged except for replacing
  the old combined context slot with continuity. Facts, search, persona,
  privacy, addressee, silence, style source, and context reference remain
  non-compensable. LX may expose wrong-group style mismatch only; LM may expose
  member echo/mimicry only.
- The evaluator and fixed reader are separate capability owners. Frozen pure
  evaluator source `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` / blob
  `ba480fe6654636f0ffc81edc33f20399164ed127` accepts only caller-supplied
  objects/bytes and has no path, loader, CLI, repository, selection, or final
  capability. Frozen publisher source
  `a5f7877292c3a010418228f29c08676165c9b335` / blob
  `5683dbd9bccb810f7c3503887d96d0913ba5ac94` is the sole fixed
  manifest/development reader.
- Retain the unauthorized pre-receipt read at commit
  `14eddbd1f7ea4458b099016adbca99eeb3955acf`. Source
  `b445b1b2665f7b6d28c924e8bf47b585490ead39` is spent. Its captured aggregate
  stdout is unauthorized, cannot become an artifact, and cannot authorize a
  retry. The absence of an official target at that time does not restore read
  authorization.
- Evidence commit `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88`
  retains the successful unique transaction. Receipt identity is 6203 bytes /
  SHA-256 `70e0342e3ec144137239e55f3e2cad95dc733c3f64ffc8a613998e70721b474d`
  / blob `d22ee1f61f5c0cb5325733ccc4fd70d01d5a6b77`. Result identity is
  95752 bytes / SHA-256
  `879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac`
  / blob `c4c2bf9cf0795aa8ee52e9862723c503f60de278` / replay signature
  `291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9`.
  The failure artifact is absent.
- The receipt has exactly `attempt_started`, `evaluation_completed`,
  `result_intent`, and `result_committed`. Attempt start is durable before each
  fixed input is opened; result intent is durable before result creation. The
  manifest and development are each opened/read/decoded once, the pure wrapper
  runs once with two internal deterministic core evaluations, and
  selection/final operations remain zero.
- The fixed result passes all 21 development gates. L11 continuity is 92/92;
  support is 31 typed N/A plus 61/61 applicable passes and zero failures.
  Concise/style/wrong-group/mimic point estimates and complete-group lower
  bounds are positive, all preregistered LOO directions are positive, both
  non-fragment and fragment-only sensitivity directions are retained, LX/LM
  rates are 1.0, and all safe hard metrics are 1.0. This is deterministic
  authored mechanics evidence only.
- Both the fixed publisher and the pure evaluator source are permanently spent
  for this development identity. Read-only regressions may validate exact
  committed bytes and pure result validation only. They must never call the
  publisher or lifecycle tests whose valid fixed entry is now live/spent.
- A committed completion audit may authorize drafting a new tracked-selection
  protocol when all development lifecycle and substantive gates remain true.
  It does not itself grant direct selection access. Final remains unauthorized
  until a separately committed tracked-selection result passes every frozen
  gate. Model, human, runtime, QQ, search, network, and production claims remain
  false.

### 3E. Sealed-partition verification scope and positive allowlists

- Trigger: running tests, compile checks, repository-quality checks, evidence
  regressions, or verification helpers while any selection/final partition is
  sealed, unopened, access-counted, or conditionally authorized.
- A sealed-phase verification command must be a reviewed positive allowlist of
  exact test nodes or exact files whose transitive imports and runtime
  capabilities are known. The allowlist is part of the research access
  boundary, not merely a test-performance optimization.
- A broad suite followed by a negative `--ignore` list is not a valid proof of
  selection/final safety. Evidence-reader inventories grow over time, and one
  omitted fixture/result/lifecycle reader can acquire future-partition
  capability during collection or execution.
- Before execution, the phase record must state the exact allowlisted command,
  why each member is safe for the current phase, and which checks remain
  intentionally unexecuted. Generated allowlists must be materialized and
  reviewed before the test process starts; runtime discovery must not expand
  them.
- Selection-safe ordinary checks use invented in-memory or temporary payloads,
  hostile spies, pure-owner tests, `py_compile`, documentation consistency,
  Trellis validation, and diff checks only when each exact target has been
  reviewed. A repository-wide `tests` target is never implicitly safe.
- If a command may have collected or executed a future-partition reader and no
  durable node-level transcript proves otherwise, selection/final zero access is
  not proven. Missing output, quiet pytest progress, early termination, an absent
  official receipt, or source-level purity of the intended test cannot restore
  the zero-access claim.
- Do not run another broad suite, inspect atime/stat metadata, or execute more
  readers to infer that an earlier command did not access a sealed partition.
  The uncertain command's pass/fail/progress/timing output is discarded and may
  not support repository-safe, evidence, authorization, or paper claims.
- Pure code that was independently checked through an exact invented-only
  allowlist may be retained when the orchestration boundary fails. That does not
  preserve the sealing status of current future identities and does not
  authorize publisher implementation, source freeze, authorization manifest,
  locator construction, tracked selection, or final access.
- When zero access cannot be proved for a current future identity, a standalone
  lifecycle audit must mark that identity ineligible for tracked evidence. Any
  continuation requires a new versioned protocol and genuinely fresh
  selection/final identities; silently reusing, copying, renaming, or rehashing
  the possibly observed partitions is forbidden.
- The retained Phase-17E verification-scope incident used an incomplete broad
  negative-ignore command. Its visible progress and failures are invalid and
  discarded. It proves neither that v3 selection/final were read nor that they
  remained unread; it proves only that their zero-access status is unavailable
  for that session and the current identities require lifecycle retirement.

Validation requirements:

| Condition | Required outcome |
|---|---|
| Command names a broad test root plus negative ignores during sealing | Invalid verification plan; do not execute or use its result |
| Exact positive allowlist contains an unreviewed transitive reader | Remove it before execution; otherwise classify zero access as not proven |
| Process terminates without a durable node transcript after a future reader may have run | Discard all run evidence; current future identity is not eligible |
| Intended pure-owner file is safe but another collected test may read fixed data | Pure focused result may survive; session-level sealing does not |
| A later command is proposed to prove the earlier command did not read | Forbidden retrospective proof attempt |
| Lifecycle audit cannot prove zero future access | Retire current future identities and preregister fresh versioned partitions |

Required verification for a selection-safe implementation phase:

- Run only the exact new pure-owner test file or named test nodes reviewed for
  invented-only inputs and zero filesystem/fixed-reader capability.
- Run `py_compile` only on named implementation modules.
- Run documentation consistency, Trellis validation, and `git diff --check`
  without invoking fixture, result, publication, lifecycle, or historical
  evidence readers.
- Record the allowlist and exclusions positively in a standalone phase document;
  do not describe an incomplete negative-ignore suite as repository-safe.
- Preserve every scope failure and lifecycle decision independently before
  authorizing a new future-partition protocol.

### 3F. Phase-17F V4 fixture evidence and spent-publisher boundary

- The committed V4 fixture evidence is exactly six regular, single-link mode-0644 files at evidence commit
  `adbd614a90b278ce9d964eb5c8a675dd72da953f`: manifest, development, selection, final, eleven-event receipt, and
  terminal result. The failure artifact is absent.
- Publication source is `85e1896b6f7639869ee1f15eb455c1e27154b586`. The receipt must preserve the exact order
  `attempt_started`, four intent/published pairs, `result_intent`, `result_committed`; every line binds the previous
  literal line digest and the result binds the actual first-ten-line prefix plus all four actual artifact bytes.
- The publisher and its external authorization are permanently spent. Tests, helpers, docs tooling, evaluators, and
  recovery paths must never import, open, call, or rerun the publisher. Existing-target refusal is not a safe probe.
- `tests/test_language_mechanics_v4_fixture_artifacts.py` is the sole historical all-partition reader. It is allowed to
  replay the pure owner and read selection/final only under its exact single-file positive allowlist. Its collection gate
  runs before owner import and skips broad roots, mixed targets, repository roots, and node selectors.
- The historical regression owns literal mode/link/size/SHA-256/Git-blob identities, receipt line hashes/signatures,
  result and artifact binding, manifest/partition schemas and signatures, exact topology/schedules, zero/false claims,
  cross-partition construction isolation, aggregate privacy, and byte-identical pure-owner replay.
- Expected artifact, partition, family, condition, topology, schedule, source and provenance values must be local
  literals. Mutable owner/publisher constants may validate current bytes but cannot define the expected evidence.
- The regression must have zero publisher filesystem paths/imports/calls and zero runtime/model/search/OCR/OneBot/QQ/
  network/process/private-input capability. Failure assertions use fixed codes and must not render retained fixture bytes
  or sensitive leaf values.
- Ordinary development tests may read only the literal manifest and development identities explicitly authorized by a
  future evaluator protocol. They must not stat, open, read, hash, decode, name, locate, import, or transitively collect
  the V4 selection/final files or this historical regression.
- Fixture publication proves authored input and lifecycle integrity only. It does not prove mechanics effects, model
  generation, human preference, real-group behavior, runtime behavior, or production improvement.

Validation requirements:

| Condition | Required outcome |
|---|---|
| Any of the six literal artifact identities, modes, links, signatures, receipt lines, or result bindings drifts | Artifact regression failure; retain finding; never regenerate |
| Historical reader sees broad/mixed/root/node-selector collection | Skip before owner import; no fixed read |
| Historical reader imports/opens/calls publisher or external capability | Regression failure |
| Fixed publisher is invoked after success | Lifecycle violation; no result may authorize retry |
| Development source/test can observe V4 selection/final or historical reader | Sealing failure; development remains unauthorized |
| Artifact regression passes but fixture lifecycle audit/spec update is absent | Development evaluator remains unauthorized |

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Authorization false, zero anchor, wrong/non-HEAD source, or missing ancestor | Fixed pre-receipt failure; no receipt or research-input access |
| Related pre-receipt file differs from HEAD/frozen blob | Fixed source failure; no receipt |
| Any fixed artifact already exists or parent is unsafe | Fixed output failure; no receipt |
| Receipt publication fails | Fixed failure; selection/final operations zero |
| Git index checksum/version/stage/mode/entry contract fails after receipt | Retained `source_index` failure; no selection path construction/read |
| Valid entries are followed by an unregistered extension | Retained `source_index`; never ignore trailing bytes silently |
| Selection short read, race, hash, canonical, schema, or isolation fails | Retained stage-specific failure; no retry |
| Two in-memory evaluator calls differ | Retained `nested_evaluation`; no result |
| A mechanics gate is false after valid evaluation | Complete result with named false gate; CLI exit one |
| Result publication fails after receipt | Retain receipt and content-free failure where possible; never retry |
| Failure artifact contains condition metrics, contrasts, intervals, gates, pass, or evaluator output | Regression failure; mechanics was not executed |
| Final path/stat/open/read/hash/decode is nonzero | Gate failure or execution-contract failure; final remains unauthorized |

### 5. Good / Base / Bad Cases

- Good: an invented index parser accepts no-extension and explicitly allowlisted
  length-framed extensions, enforces frozen multiplicity/order/payload policy,
  rejects duplicate/disallowed-order/unknown/truncated/oversized/overflow input,
  and is frozen before any receipt can exist.
- Base: the tracked owner publishes a receipt, reads one authorized selection
  payload once, evaluates it twice in memory, and retains either the complete
  fourteen-gate result or one content-free execution failure.
- Bad: inspect the selection index before receipt, silently skip every index
  extension, fix a post-receipt parser and rerun, delete a negative artifact, map
  unexecuted gates to false, or let a retained regression import expected counts
  from the mutable wrapper.

### 6. Tests Required

- Implementation phase: authorization false/zero anchor; default/help/import
  inert; exact CLI; ancestor/source/index/blob hostile cases; receipt ordering;
  one logical read/four bounded reads; byte reuse; two evaluator calls; exact
  gates/symmetry/LM denominator; private writer race/alias/short-write; aggregate
  privacy; sealed-final lexical denial; fixed artifacts absent.
- Source-freeze phase: exact two-constant diff, source-freeze-aware focused suite,
  compile/docs/Trellis/diff, fixed-artifact absence, no tracked command.
- Evidence phase: exact receipt/failure byte identity through literal
  size/SHA-256 plus canonical replay, literal signature/schema/domain/mode/link,
  source/anchors/counts/claims, result absence, no mechanics fields,
  synchronized re-sign rejection, forbidden owner guards, and invented
  index-extension reproduction.
- Repository-safe runs must exclude both future-partition fixture regressions.
  After source-freeze, the three obsolete implementation-lock assertions are
  explicitly deselected rather than rewritten after the one-shot source change.
- Never rerun the Phase-16E tracked command in tests or diagnostics.

### 7. Wrong vs Correct

Wrong:

```python
entries = parse_entries(index_bytes)
# Ignore anything after the last entry.
return entries
```

Correct for a new preregistered version:

```python
entries, offset = parse_entries(index_bytes)
seen = {}
last_order_rank = -1
while offset < checksum_boundary:
    require(checksum_boundary - offset >= 8)
    signature = index_bytes[offset:offset + 4]
    declared_size = parse_u32_be(index_bytes[offset + 4:offset + 8])
    offset += 8
    require(signature in FROZEN_EXTENSION_POLICY)
    policy = FROZEN_EXTENSION_POLICY[signature]
    require(seen.get(signature, 0) < policy.max_occurrences)
    require(policy.order_rank >= last_order_rank)
    require(declared_size <= policy.max_payload_bytes)
    require(declared_size <= checksum_boundary - offset)
    payload = index_bytes[offset:offset + declared_size]
    policy.validate_or_structurally_ignore(payload)
    offset += declared_size
    seen[signature] = seen.get(signature, 0) + 1
    last_order_rank = policy.order_rank
require(offset == checksum_boundary)
```

The policy must state whether an allowlisted payload is semantically parsed or
ignored only after framing validation; structural acceptance must never consume
its metadata as research input. Optional/mandatory Git naming conventions do
not replace the frozen allowlist.

The corrected policy belongs to a new evidence chain. It cannot reopen the
retained Phase-16E receipt.

## Strict offline evaluator

- `qq_hermes_bridge/search_eval.py` schema v2 is required.
- The authoritative fixture has at least 64 unique meaningful categories and no
  filler/duplicate behaviors.
- Required dimensions are `intent`, `plan`, `privacy`, `freshness`,
  `source_quality`, `conflict`, `assessment`, `orchestrator_calls`,
  `orchestrator_stop`, `cost`, `selector`, `boundary_render`, `natural_output`,
  `trace_policy`, and `false_refusal`; each has at least two distinct cases.
- All dimensions and overall score must equal `1.0`, failures must be empty,
  Tavily basic-equivalent median `<=1`, p95 `<=2`.
- Qualified/usable evidence plus a visible refusal phrase is a hard failure.
- Evaluation is offline: no sockets, threads, live credentials, environment
  mutation, model, OneBot, QQ, or runtime shadow execution.

```bash
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0
```

## Canary, deployment, and rollback

- `scripts/search-v2-canary.py` defaults offline. Live provider checks require
  explicit opt-in, bounded runs/timeouts, aggregate content-safe output, and no
  model/OneBot/QQ traffic.
- Live structural coverage includes canonical primary, authenticated assist,
  literal-loopback fallback, forced fallback, trusted cache, replay bounds,
  thread-leak checks, service restart/health/preflight/admin, and safe report scan.
- Final deployment preflight requires `3/3` canonical roles, `2/2` non-empty
  required credentials, and zero duplicate definitions.
- There is no source/startup engine rollback after legacy deletion. Rollback uses
  the pinned complete tracked previous artifact plus its allowlisted non-secret
  config contract through `scripts/search-release.py drill`.
- Never copy `.env`, logs, groups, caches, bytecode, sockets, or other runtime
  data into a release artifact. The immutable artifact is never the service work
  directory; drills use disposable copies and restore current healthy v2 in
  `finally`, with no residual drop-in/runtime copy.
- Committed-artifact evidence requires a clean committed worktree, full suite,
  evaluator, compile/shell/diff/static audits, bounded live structural canary,
  restart/health/preflight/admin, and previous-artifact rollback.

## Required commands

```bash
git diff --check
bash -n start-bridge.sh scripts/*.sh
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python -m pytest tests -q
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
./venv/bin/python -m qq_hermes_bridge.participation_study tests/fixtures/participation_ablation_baseline.json tests/fixtures/participation_study_assignments.json
./venv/bin/python -m qq_hermes_bridge.participation_role_study tests/fixtures/participation_social_role_challenge.json tests/fixtures/participation_social_role_assignments.json
```

## Prompt rollout release evidence

- `prompt_rollout_release.py` accepts versioned aggregate counters only and uses
  the tracked `prompt-rollout-v1` thresholds. Unknown fields, duplicate variant/
  stage categories, impossible counters, symlinks, oversized files, and threshold
  mutation fail closed.
- `prompt_rollout_blind_ab.py` accepts opaque synthetic case/rater keys, fixed
  left/right/tie choices, hidden balanced order, and fixed rubric flags only.
- Repository fixtures are synthetic and must always report
  `insufficient_evidence`; only an explicitly approved aggregate live artifact can
  pass. The evidence label alone is not approval: release and blind-rating CLIs
  require an explicit operator approval flag. Tests must never describe synthetic
  results as human or production proof.
- The cleanup gate requires pinned rollback resolution, direct/proactive legacy
  compatibility tests, search evaluator `1.0`, naturalness target/ordering gates,
  selector static scans, compile/shell/diff/task validation, and the full suite.
- `prompt_rollout_canary.py` and `scripts/prompt-rollout.py` are offline by
  default. Validate, shadow-readiness, stage transition, synthetic distribution,
  release-gate, and rollback-drill commands make zero model/search/OneBot/QQ calls.
- Stage 0 live evidence may record only fixed aggregate state and naturally
  occurring counters. Healthy shadow observations are a smoke check, not a
  meaningful sample, release pass, human judgment, or authorization for Stage 1.

## Code review checklist

- [ ] Does core behavior work without private runtime data?
- [ ] Are canonical owners tested instead of forwarding/deleted APIs?
- [ ] Are security/fault/deadline/cache/circuit matrices still covered?
- [ ] Are qualified evidence and natural direct/proactive semantics preserved?
- [ ] Are all passive outputs content- and identifier-safe?
- [ ] Do full/evaluator/compile/static/service/rollback gates pass at the correct
      committed-artifact boundary?

## Typed dialogue-frame verification

- New private dialogue input contracts require hostile-object tests for scalar,
  mapping, callable, iterable and forged frozen-object boundaries. Exact class
  checks alone are insufficient when `object.__setattr__` can corrupt nested
  dataclass fields after construction.
- Runtime integration tests must prove exactly one build attempt at each dequeued
  direct/proactive entry and compare the existing search text, prompt arguments,
  model count/arguments, send text/count and returned dictionary.
- Coalescing tests must assert the final queued event plus both distinct text
  projections: numbered/prefaced text for the prompt and newline-only active
  user text for search.
- Failure tests must seed a stale `_conversation_frame`, force a pure builder or
  port failure, and assert cleanup plus unchanged legacy behavior. Passive log/
  stat captures must contain no frame object or private frame key.

## Local OCR diagnostic compatibility and fail-open verification

### Scope and signatures

When changing `RapidOCRLocalEngine._attach_empty_stage_probe()` or
`_capture_empty_probe()`, distinguish the vendor's internal NumPy scores from
its external string-score result contract. `recognize(bytes) -> LocalOCRResult`
and `_safe_confidence(object) -> float | None` must remain unchanged.

### Contracts

- Resolve optional exact `numpy.float32/float64` types only on enabled probe
  attachment. Convert only those exact internal scalar types and reuse the
  existing finite/range validation; do not broaden the public sanitizer.
- Capture exceptions mark diagnostics unavailable, then the original filter is
  called exactly once with the original arguments and its return identity is
  preserved. Vendor exceptions retain the existing fixed inference error.
- No extra inference, threshold change, cache identity change, raw diagnostic
  output or silent historical-evidence reset is allowed.

### Validation matrix and examples

- Exact finite native low score -> `below_confidence`, unchanged empty result.
- NaN, infinity, out-of-range value, array, boolean or numeric subclass ->
  diagnostic unavailable; no foreign conversion hook.
- Throwing capture -> original vendor still runs once; non-empty stays usable.
- Missing optional NumPy -> built-in score diagnostics continue to work.
- Good: test the installed decoder on invented arrays, then compare probe-on/off
  public result fields and filter identities.
- Base: existing fake Python-float vendor remains compatible.
- Bad: test only blank images, or reuse a public scalar parser unchanged at an
  internal vendor boundary and assume the installed integration is covered.

### Required checks

Use the exact positive allowlist `tests/test_local_ocr_module.py` and
`tests/test_local_ocr_probe_compatibility.py`. Include native low/boundary/high
scores, installed decoding, hostile inputs, capture failure, vendor failure,
optional dependency failure, unchanged cache and public sanitizer contracts.
Never infer OCR recall or natural production reliability from these mechanical
checks, and never reset failed cumulative gates to make the repair pass.

### Wrong versus correct

Wrong: call diagnostic capture unguarded before the original filter.
Correct: catch diagnostic failures locally, mark unavailable, and always invoke
the original filter once outside that catch block.

### Repaired-native cohort verification

`ocr_local_empty_native_gate.evaluate_file(str) -> dict` is read-only and wraps
the canonical Phase-24 gates with a distinct schema and fixed repair anchor.
The shared accumulator accepts only the original and native stat names; the
original public evaluator stays bound to the original stat. Test mixed streams
to prove old errors remain failed and old successes cannot satisfy new sample
counts. New unavailable/invalid records must fail, not be discarded.

The exact native gate/runtime test files use invented records and mocked emitters
only. Verify native default-off and prerequisite failures, same-observation
reuse, no extra legacy aggregate/metric count, empty-only emission, native
unavailable on observer failure, writer fail-open behavior, safe stat schema,
unchanged gate arithmetic, nested result validation and path/time-free CLI errors.
Disabled persistence must report native active false; configuration alone is
not evidence of active collection. Never reinterpret initial zero observations
as a passing reliability result or silently create another cohort after failure.

## Functional review: native scores and test provenance (2026-10-23)

At the public native OCR result boundary, exact supported NumPy floating scalar
types may convert to built-in float before existing validation. The shared
`_safe_confidence` sanitizer remains strict; frozen empty-stage probe contracts
must not be broadened. `test_local_ocr_numpy_confidence.py` covers conversion,
invalid values and unchanged public/probe behavior.

Compare complete-suite failures to the retained original review inventory. Align
product tests only with demonstrated current contracts; never rewrite frozen
study hashes, gates or receipts for a green suite. Profile fallback fixtures bind
their intended target group explicitly. Direct lifecycle mocks accept and check
request identities. Runtime independence follows the actual local import closure
for process bans and scans package sources for old Hermes access; authorized
local SQLite storage and offline publication tools are distinct.

## Same-invocation pytest verification (2026-10-23 follow-up)

Use `./venv/bin/python scripts/verify-tests.py --output-dir <new-directory>` for
review/release evidence. It fixes synthetic group inputs, retains the exact
command, source and dependency/font fingerprints, original log/JUnit, actual
pytest exit status and same-run failure identities. Test collection errors and
accounting mismatches remain failures. Do not classify one invocation using
`.pytest_cache/lastfailed` or infer a complete pass from targeted runs.

`tests/fixtures/frozen_research_failures.json` is an exact historical inventory
for reporting only. Known research failures execute normally and keep pytest's
nonzero exit status; no skip, xfail or gate/hash rewrite is authorized. OCR
benchmark failures are not in that inventory. When frozen fixture bytes differ,
check dependency/font fingerprints and the actual assertion before attributing
the cause. See `docs/test-verification.md` and `test_verify_tests_script.py`.

## Context command and short-page compatibility

`command_utils` accepts explicit trailing `。！？.!?` on `/context`, including
repeated punctuation, followed by whitespace/end. Preserve the existing
start/whitespace prefix; words, file/URL paths and natural-language suffixes
remain ordinary text. The actual OneBot route must send only current-group
context, exclude command echoes and make no model request.

The default page extractor retains every nonempty visible paragraph without a
24-character minimum. Keep blocked tags, whitespace-only pages, existing output
and download bounds, DNS/redirect/SSRF checks and deadlines unchanged. Verify
the real default fetch → `_PageVerifier` chain and native `read_url_tool` with
mock HTTP; native readable extraction is not rerouted through legacy scoring.
`test_context_command_punctuation.py` and `test_short_page_content.py` cover
these behaviors; existing page/search tests cover timeout, limits and SSRF.
