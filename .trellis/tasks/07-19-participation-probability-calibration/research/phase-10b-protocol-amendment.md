# Phase-10B Protocol Amendment

## Goal, hypothesis, and scope

This amendment freezes implementation details that were under-specified after
the Phase-10A benchmark commit and before any Phase-10B model fitting. The
hypothesis is that a versioned, hash-pinned machine-readable amendment can remove
feature, normalization, C4, grid, risk-coverage, artifact-commit, and final-path
ambiguities without changing the already committed benchmark or observing any
candidate model output.

This phase is protocol-only. It does not implement or execute feature extraction,
normalization, cross-validation, fitting, calibration, action selection,
bootstrap, parameter serialization, or final evaluation. Probability outputs and
model artifacts remain zero.

## Baseline and frozen inputs

- Phase-10A benchmark commit:
  `04ee21d54e6da056bf9f3d683266cc8af97be994`.
- Phase-10A benchmark manifest SHA-256:
  `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029`.
- Amendment artifact:
  `tests/fixtures/participation_probability_phase10b_protocol.json`.
- Amendment SHA-256:
  `edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca`.
- Runtime deployment point: none.
- Phase-09 canonical aggregate hash remains
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.

The Phase-10A manifest and all four partition files are immutable inputs. This
amendment neither modifies nor regenerates them.

## Frozen design decisions

### Primitive feature schema

The amendment fixes an exact 75-feature order covering every primitive field in
`ParticipationSnapshot`. Booleans and numeric values are direct scalar inputs.
All declared enum domains use full one-hot encoding without dropping a reference
level:

- `LengthBucket`: empty, short, medium, long;
- `MediaKind`: text, image, mixed, other;
- `Addressee`: current sender, quoted sender, group, unknown;
- `AddresseeConfidence`: low, medium, high;
- `Continuity`: new topic, continuation, correction, callback;
- both `TimeBucket` fields: none, immediate, recent, warm, old, stale;
- `SocialRole`: helper, banter peer, companion, observer, unclear.

The feature boundary explicitly forbids category, stratum, family, subtype, risk
stratum, high-risk assignment, gold values, assignment metadata, every ID, text,
speaker keys, prior decisions, reason codes, utility/margin/component fields,
hard-gate results, and opened schema-v4 output.

### Normalization, fitting, and conditions

Fold normalization is fit on fold-train cases only using population standard
deviation. Scales at or below `1e-12` become one after centering by the applicable
fold-train mean. The five manifest group folds select L2; all-train normalization
and all heads are refit after selection. C4 owns an independent binary logistic
head using the same selected L2.

C0 is exactly revised A5 at threshold 16 with
`implicit_public_floor=true`, role enabled, and recent rejection enabled. C1 uses
the same revised A5 component diagnostics and the manifest's frozen component
logits. For the C4 conflict, the committed manifest action contract has priority
over older PRD prose. Its binary utility and high-risk override are fixed in the
amendment, and the future parameter artifact must add binary coefficients,
binary intercept, and binary class calibrator fields.

### Grid and metric execution

C7 enumerates exactly 82,944 relevant combinations. C1, C5, and C6 reuse the
applicable selected C7 values. C4 reuses C7 risk, override, lambda-risk, and fixed
cost values and selects only among the nine binary floor pairs. C2 and C3 use the
manifest conservative top-label action. Candidate loops do not run bootstrap or
recompute probability metrics that are fixed across action candidates. The
manifest tie-break is extended with terminal manifest grid order.

Risk-coverage confidence is the maximum three-class probability. A confidence
floor adds abstention; a point risk cap replaces the selected cap while retaining
the other selected action values. Speak and silence are covered, abstain is not.
Zero coverage has typed N/A selective error. Equal-coverage duplicates retain
lower selective error, then lower high-risk false speak, then earlier manifest
grid order. Weak dominance follows the exact PRD criterion frozen in the JSON.

Metric definitions, reliability bins, risk-coverage grids, probability floors,
ties, and bootstrap seeds remain owned by the Phase-10A manifest. The amendment
fixes the remaining empty/nonfinite/tie and percentile-interpolation behavior.
Hierarchical bootstrap runs only once after final selection for the selection
report, never inside the candidate loop.

### Two-commit parameter protocol

The Phase-10B implementation must be committed before parameter generation. The
parameter artifact's `source_commit` is that exact implementation commit. After
selection, serialized 12-digit parameters are reloaded and the selection result
is recomputed before hashing. A second commit pins the parameter hash, evidence,
and final-evaluator constant. Phase-10C remains forbidden until that sequence is
complete.

## Final-access, privacy, and rollback boundary

Development input is limited to exact precomputed absolute paths corresponding
to the manifest, this amendment, train, calibration-fit, and selection. Final,
schema-v4, and every non-allowlisted path must fail lexically before any stat,
open, read, hash, or decode. Future tests must spy on `Path.stat`, `Path.open`,
`Path.read_bytes`, `Path.read_text`, built-in `open`, and `os.open`.

No final partition access occurred while authoring this amendment. No runtime,
network, provider, search, OCR, storage, environment, private message, or real
identifier source is used. Output is protocol metadata only.

Rollback is removal of the amendment JSON, its test, this research record, and
the corresponding PRD/docs/spec/task references. The Phase-10A commit and bytes
remain unchanged.

## Verification and result

Reproduction commands:

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_probability_phase10b_protocol.py
python3 ./.trellis/scripts/task.py validate \
  07-19-participation-probability-calibration
git diff --check -- \
  tests/fixtures/participation_probability_phase10b_protocol.json \
  tests/test_participation_probability_phase10b_protocol.py
```

Focused result: `4 passed`. Trellis context validation passed and the
scoped `git diff --check` passed. The amendment hash was reproduced exactly as
`edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca`.
The amendment implementation commit is pending the main session and must be
added to task metadata after commit. No training CV, calibration, selection
condition, contrast, gate, parameter hash, or final result exists in this
amendment. Final access remained false.

## Limitations and next gate

This amendment improves reproducibility but supplies no empirical evidence that
the future model will calibrate, pass selection gates, or generalize. The
synthetic benchmark remains balanced and templated. Feature completeness is a
protocol choice over current bounded primitives, not proof of causal relevance.

Phase-10B model implementation may begin only after the amendment JSON, test,
research record, PRD, task metadata, documentation, and specs are committed as a
separate protocol anchor. The implementation must verify the exact amendment
hash before training. Phase-10C must verify it again before any final access.
