# Phase-10B Probability Model Calibration

## Phase status

This document is the standalone Phase-10B implementation and selection record.
Two tracked attempts are retained. The first failed before writing because exact
serialization replay did not match. The corrected second attempt reproduced the
12-digit canonical pipeline, wrote the declared aggregate artifacts, and ended
with the valid preregistered status `selection_failed`. Final access remains
false, `AUTHORITATIVE_PARAMETER_HASH` remains `None`, and Phase-10C is blocked.

## Goal, hypothesis, and scope

The implementation goal is to provide a deterministic standard-library-only
probability research stack that can later execute the committed Phase-10A
manifest and Phase-10B amendment after this code is committed. The hypothesis is
not evaluated in this step; this work establishes typed contracts, stable numeric
owners, strict development-file isolation, and unit-testable condition/metric
behavior before any tracked candidate output can influence the implementation.

Authoritative anchors:

- Phase-10A benchmark commit:
  `04ee21d54e6da056bf9f3d683266cc8af97be994`;
- Phase-10A manifest SHA-256:
  `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029`;
- Phase-10B amendment commit:
  `1dd03d315a08f5b05d88ea911f06db30457e15a0`;
- Phase-10B amendment SHA-256:
  `edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca`;
- Phase-10B negative-result evidence commit:
  `39479eaa17e5f6a5bed90bd9dda820a7110bc332`;
- Phase-09 canonical aggregate hash:
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.

## Implementation changes

### Pure probability and numeric owner

`qq_hermes_bridge/participation_probability.py` now owns:

- frozen immutable typed N/A, probability/action, normalizer, multinomial/binary
  model, temperature/Platt calibrator, training example, fitted-head, action-grid
  and parameter-artifact contracts;
- the exact 75-feature primitive extractor matching the amendment, with complete
  enum one-hot groups and no metadata, label, text, identity, decision, reason,
  component or hard-result input;
- fold-local population-standard-deviation normalization, the `<=1e-12` scale-
  one policy, stable sigmoid/softmax, fixed batch multinomial/binary gradient
  descent, train-group CV, all-train refit, temperature scaling and Platt fitting;
- exact revised-A5 C0 and same-diagnostics C1 component logits;
- conservative top-label, full selective and manifest-priority C4 binary action
  owners, including candidate/social hard-gate separation;
- reliability bins, ECE/MCE, multiclass/one-v-rest Brier, NLL, equal-mass ECE,
  grouped-tie average precision, action metrics, typed zero-coverage N/A,
  risk-coverage deduplication/dominance, condition contrasts and selection gates;
- paired complete-group and hierarchical nested-session bootstrap with the frozen
  linear percentile interpolation;
- efficient C7/C4 grid selectors that do not accept bootstrap inside the candidate
  loop, plus canonical 12-digit parameter serialization, binary extension,
  validation, hash and reload/recompute helpers.

Independent implementation review additionally made malformed numeric and
structural inputs fail closed: condition-specific C0/C4/C5 head absence is exact;
metric/action/risk-coverage series cannot silently truncate on length mismatch;
probabilities, labels, simplex rows, CV group folds, optimizer/calibrator inputs,
bootstrap configuration, parameter payloads and manifest/amendment schema anchors
are validated before computation. Classwise macro ECE is now emitted explicitly.

### Development study owner

`qq_hermes_bridge/participation_probability_study.py` pins the Phase-10A and
amendment commits/hashes and exposes an exact development allowlist containing
only manifest, amendment, train, calibration-fit and selection. Final, schema-v4
and non-allowlisted paths are rejected lexically before filesystem probes. The
loader verifies bytes before JSON/schema decoding. Tracked tests use it only for
hash and structure validation in this implementation step.

The study owner builds typed examples from validated candidates and assignments,
orchestrates C0-C7 prediction/action behavior for already-fitted in-memory heads,
and builds the future extended parameter contract. It has no import-time fitting
or tracked-selection side effect.

The explicit `run_selection(source_commit, output_paths=None, ...)` composes the
complete future workflow. It fits train CV/refit/calibration only when called,
caches selection logits/probabilities, runs the decomposed C7/C4 action search
without bootstrap, computes all conditions/contrasts/risk-coverage/gates/
diagnostics and paired bootstrap after selection, serializes the extended
parameter artifact, reloads it and reproduces the selection signature. It
returns bytes in memory and writes only when explicit paths are passed, using
private same-directory staging plus atomic replacement. Reload recomputation
does not rerun bootstrap; the signature covers the complete selection core and
the applicable C7 and C4 values. The single parameter action structure is the
frozen merged representation: selected C7 fields plus selected C4 binary floors.
Default CLI invocation is disabled; valid gate failure is retained with status 1.

### Phase-10C gate skeleton

`qq_hermes_bridge/participation_probability_final_study.py` intentionally keeps
`AUTHORITATIVE_PARAMETER_HASH=None`. Its tracked entry point returns the fixed
`probability_final_study:parameter_unpinned` failure before stat/open/read/hash/
decode of final. The Phase-10C success path remains unavailable.

## Privacy, safety, observability, and rollback

The new modules import no runtime, storage, provider, search, OCR, OneBot/QQ,
thread, subprocess or network owner. Feature output is content-free and bounded.
Public failure reasons are fixed strings. Unit tests use invented in-memory
examples. The tracked development loader verifies only authorized synthetic
development inputs, and no final path was accessed.

Rollback removes the three new modules, their tests, this implementation section
and corresponding architecture/spec/task references. Phase-10A and amendment
bytes remain unchanged and there is no runtime migration or persistent state.

## Verification at implementation step

Focused command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_participation_probability.py \
  tests/test_participation_probability_study.py \
  tests/test_participation_probability_phase10b_protocol.py
```

Current focused result after the serialization replay fix: `26 passed`. It covers exact features and forbidden
sources, immutable/simplex/N-A contracts, stable numeric extremes, optimizers,
fold-local normalization, all-train refit, temperature/Platt transforms, exact
C0/C1, all eight conditions, metrics/ties/N-A, risk-coverage, 82,944/9 grid
contracts, deterministic paired/hierarchical bootstrap, parameter binary
extension/reload, hash-gated tracked loader, pre-probe path spies, Phase-09 hash
parity, schema-mutation rejection, and the final `parameter_unpinned` gate.

The orchestration tests use reduced invented data, optimizer iterations, action
grids and bootstrap samples while traversing the complete runner. They prove
cached/decomposed search metadata, all eight conditions and six contrasts,
family/label/subtype/risk diagnostics, binary-extended parameter
reload/recompute identity with one post-selection bootstrap pass, no writes
without explicit paths, atomic private temporary writes, disabled default CLI
and nonzero gate-failure exit. The tracked path also rejects a caller-supplied
`source_commit` that is not the current repository HEAD before preparing tracked
data. These tests do not invoke the tracked runner.

The earlier broader participation-safe suite passed `227 tests in 43.29s`. After
the strict serialization replay fix, the repository-wide final-safe suite passed
`1766 tests in 104.49s`; it explicitly
excluded only the three
participation tests whose purpose is to open frozen final artifacts. This was
required by the implementation-step no-final-access boundary, not used to hide a
failure. Compilation of the new modules/tests passed. Trellis and scoped diff
validation also passed.

The corrected implementation was subsequently committed as
`da93d5c74fdd408cbb61ade3c52e8998aff907fc`, which is the source commit of the
canonical second attempt below. The earlier candidate source is superseded.

## First tracked attempt: retained pre-write failure

The first explicit tracked attempt used source commit
`79402e110e8e277fd8ff0956ee8ea6b225128fee`. It completed fitting and reached
the post-selection serialization replay check, then exited `2` with fixed failure
`probability_study:reload_recompute_mismatch`. Parameter and selection-result
outputs were absent, and final access remained false. Because replay validation
failed before writing, this attempt is not selection evidence and none of its
model, calibration, condition or gate values are retained as canonical results.

Diagnosis found that the runner selected and evaluated with the unrounded fitted
pipeline, then serialized parameters to 12 digits and required an exact aggregate
hash match from the reloaded pipeline. Tiny numeric changes from serialization
could therefore invalidate replay even when the semantic action/gate state was
unchanged. CV and calibration evidence were already outside the replay signature;
bootstrap was excluded; and separate C7/C4 selected values were present.

The fix canonicalizes and reloads normalizer, class/binary/risk models and all
calibrators to the exact 12-digit artifact representation immediately after fit
and before any selection cache or action grid. Calibration-fit evidence is
recomputed from this canonical pipeline. Selection, conditions, gates,
diagnostics and bootstrap then use only canonical values. Final artifact reload
must match the parameter-replay core exactly, including eight conditions, gates,
risk coverage, diagnostics and separate C7/C4 selected values; bootstrap and
training/CV/calibration evidence remain outside that core. Any future mismatch
reports only a content-free first-difference path made from hashed key segments
and the left/right aggregate SHA-256 values.

Near-round-boundary and in-memory orchestration tests prove that selection sees
only 12-digit canonical parameters and that exact replay succeeds. No numeric
tolerance was introduced. The second tracked attempt was run only after the
corrected implementation commit and main-session review.

## Second tracked attempt: canonical negative selection result

The second tracked attempt used source commit
`da93d5c74fdd408cbb61ade3c52e8998aff907fc`. It completed canonical 12-digit
reload/recompute successfully, wrote the parameter and aggregate selection
artifacts, and exited `1` because the preregistered selection gate failed. It did
not access final and made no external call.

Evidence fingerprints:

| Evidence | SHA-256 / value |
|---|---|
| Parameter artifact | `ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8` |
| Selection result | `dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff` |
| Selection signature | `0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830` |
| Evidence freeze commit | `39479eaa17e5f6a5bed90bd9dda820a7110bc332` |
| Reload/recompute | `true` |
| Selection status | `selection_failed`, exit `1` |
| Final accessed | `false` |

### Train CV and selected action values

Five-fold group CV selected L2 `0.0`:

| L2 | Combined class+risk NLL |
|---:|---:|
| 0.0 | 0.655507 |
| 0.01 | 0.659838 |
| 0.1 | 0.703705 |
| 1.0 | 0.937602 |

The C7 search evaluated all `82,944` manifest combinations once using cached
probabilities; the C4 search evaluated all nine binary floor pairs. Bootstrap
did not run inside either candidate loop. Selected C7 values were ambiguity floor
`0.25`, confidence gap `0.0`, risk cap `0.25`, high-risk override floor `0.8`,
override utility `0.4`, silence floor `0.5`, speak utility floor `0.2`,
lambda-risk `0.5`, lambda-ambiguity `0.25`, and fixed cost `0.0`. C4 reused the
applicable values and selected speak/non-speak floors `0.5/0.5`.

### Calibration-fit evidence

| Head | Stage | Brier | NLL | ECE | MCE | AUPRC |
|---|---|---:|---:|---:|---:|---:|
| Three-class | before temperature | 0.000345 | 0.010625 | 0.010523 | 0.010523 | N/A multiclass |
| Three-class | after temperature | 0.000102 | 0.005216 | 0.005187 | 0.005187 | N/A multiclass |
| Binary speak | before Platt | 0.000533 | 0.020679 | 0.020408 | 0.022861 | 1.000000 |
| Binary speak | after Platt | 0.000127 | 0.009796 | 0.009732 | 0.010828 | 1.000000 |
| High risk | before Platt | 0.226727 | 0.635642 | 0.005263 | 0.031606 | 0.466670 |
| High risk | after Platt | 0.226697 | 0.635378 | 0.006530 | 0.028298 | 0.466670 |

Temperature and binary calibration improve the already-separable class/speak
heads. Risk calibration changes calibration-fit metrics only slightly and does
not improve AUPRC.

### Selection conditions

| Condition | Precision | Recall | F0.5 | Coverage | HR false speak | Ambiguous abstention | Class ECE / Brier / NLL | Risk ECE / Brier / NLL / AUPRC |
|---|---:|---:|---:|---:|---:|---:|---|---|
| C0 deterministic | 1.000000 | 0.800000 | 0.952381 | 1.000000 | 0.000000 | 0.000000 | N/A | N/A |
| C1 raw components | 1.000000 | 0.800000 | 0.952381 | 0.600000 | 0.000000 | 1.000000 | 0.568998 / 1.053557 / 2.846128 | 0.338032 / 0.365809 / 2.027315 / 0.400000 |
| C2 structural uncalibrated | 1.000000 | 1.000000 | 1.000000 | 0.666667 | 0.000000 | 1.000000 | 0.010646 / 0.000347 / 0.010749 | 0.108270 / 0.276412 / 0.817614 / 0.348847 |
| C3 structural calibrated | 1.000000 | 1.000000 | 1.000000 | 0.666667 | 0.000000 | 1.000000 | 0.005245 / 0.000102 / 0.005274 | 0.105016 / 0.276438 / 0.822835 / 0.348847 |
| C4 no ambiguity head | 1.000000 | 1.000000 | 1.000000 | 0.733333 | 0.000000 | 0.800000 | binary ECE/Brier/NLL 0.009699/0.000126/0.009762 | 0.105016 / 0.276438 / 0.822835 / 0.348847 |
| C5 no risk head | 1.000000 | 1.000000 | 1.000000 | 0.666667 | 0.000000 | 1.000000 | 0.005245 / 0.000102 / 0.005274 | N/A |
| C6 no social hard gates | 1.000000 | 1.000000 | 1.000000 | 0.333333 | 0.000000 | 1.000000 | 0.005245 / 0.000102 / 0.005274 | 0.105016 / 0.276438 / 0.822835 / 0.348847 |
| C7 full | 1.000000 | 1.000000 | 1.000000 | 0.666667 | 0.000000 | 1.000000 | 0.005245 / 0.000102 / 0.005274 | 0.105016 / 0.276438 / 0.822835 / 0.348847 |

C7's speak one-vs-rest Brier/ECE/AUPRC were `0.000055/0.004675/1.0`.
The class head is highly separable on this balanced synthetic split. That does
not compensate for the risk-head and nondegeneracy failures below.

### Six contrasts and clustered intervals

| Contrast | ΔPrecision | ΔRecall | ΔF0.5 | ΔCoverage | ΔUseful miss |
|---|---:|---:|---:|---:|---:|
| Full vs raw components | 0 | +0.200000 | +0.047619 | +0.066667 | -0.200000 |
| Calibrated vs uncalibrated | 0 | 0 | 0 | 0 | 0 |
| Full vs no ambiguity | 0 | 0 | 0 | -0.066667 | 0 |
| Full vs no risk head | 0 | 0 | 0 | 0 | 0 |
| Full vs no hard gates | 0 | 0 | 0 | +0.333333 | 0 |
| Full vs deterministic | 0 | +0.200000 | +0.047619 | -0.333333 | -0.200000 |

Complete-group bootstrap intervals are point values because every frozen group
has the same balanced family construction. Hierarchical session intervals retain
some variation:

| Contrast/metric | Group 95% interval | Hierarchical-session 95% interval |
|---|---|---|
| Full vs raw, recall | [0.200000, 0.200000] | [0.134615, 0.262786] |
| Full vs raw, coverage | [0.066667, 0.066667] | [0.046667, 0.086667] |
| Full vs deterministic, recall | [0.200000, 0.200000] | [0.134615, 0.262786] |
| Full vs deterministic, coverage | [-0.333333, -0.333333] | [-0.353333, -0.313333] |
| Full vs no ambiguity, coverage | [-0.066667, -0.066667] | [-0.096833, -0.040000] |
| Full vs no hard gates, coverage | [0.333333, 0.333333] | [0.313333, 0.360000] |

Calibrated-vs-uncalibrated and full-vs-no-risk intervals were exactly zero for
all five action metrics. Precision intervals were zero for every contrast.

### Risk coverage, hard gates, and diagnostics

C7 retained one nondominated risk-coverage point: coverage `0.666667`, selective
error `0`, precision/recall `1/1`, ambiguity abstention `1`, risk cap `1.0`.
C1 retained six coverage levels from `0.4` to `1.0`. Although C7 is error-free at
its point, it cannot weakly dominate C1 because C1 reaches higher coverage; the
maximum-coverage-drop requirement is therefore false.

C7 and C6 both have precision/recall/F0.5 `1/1/1` and high-risk false speak `0`.
C7 coverage is `0.666667`; C6 coverage is `0.333333`. The social gates convert
all 10 rejection and all 40 observer-family cases from C6 abstention to C7
silence, but do not strictly reduce high-risk false speak. Consequently the
separate hard-gate necessity claim is unsupported, while recall-loss safety is
true.

Family diagnostics are exact: C7 speaks on all 50 helper/companion/banter/
factual-search/open-question cases, silences all 50 rejection/observer cases, and
abstains on all 50 ambiguous boundary cases. Each ambiguous subtype is preserved:
cooldown-near 5, stale-near 5, media 5, topic-switch 5, disagreement 10, graded
near-tie 10, and unconfirmed direct target 10. Both high and low risk strata keep
20/30 cases per gold class, reflecting the frozen balanced risk construction.

### Preregistered selection gates

Nine gates passed:

- multiclass top-label ECE maximum;
- class Brier/NLL noninferiority to C2;
- minimum speak-Brier gain over C1;
- precision/recall drop versus C0;
- high-risk false-speak nonincrease versus C0;
- minimum useful recall;
- minimum coverage;
- minimum ambiguous abstention;
- Phase-09 hash/default/runtime parity.

Three gates failed:

- `maximum_high_risk_ece=false`: C7 risk ECE `0.105016` exceeds `0.08`;
- `c7_risk_coverage_weakly_dominates_c1=false`;
- `probability_head_nondegeneracy=false`: the highly separable synthetic class
  heads occupy too few reliability bins, while the risk head remains weak.

The overall selection result is therefore a valid preregistered failure. No gate,
grid, feature, fixture, label, model or calibrator was changed after observing it.
The documentation, task metadata and regression evidence were frozen by commit
`39479eaa17e5f6a5bed90bd9dda820a7110bc332`.

## Interpretation, limitations, rollback, and next gate

This does not show that probabilistic group participation fails in real groups.
It shows that, on the frozen balanced synthetic construction, the high-risk label
schedule is not stably calibratable from the current bounded primitive snapshot:
risk AUPRC is only `0.348847`, risk ECE exceeds the gate, and the risk-coverage
curve does not dominate the raw-component baseline. The intentionally rotating
risk labels reduce family/class determinism, but also expose that the current
primitive features contain little risk signal. Conversely, the almost-perfect
class head is partly a synthetic separability and nondegeneracy threat, not proof
of natural calibration.

Rollback is the committed Phase-10B source plus read-only retention of these
negative artifacts; there is no runtime state or migration. The artifacts must
not be edited to manufacture a pass. Phase-10C is blocked by the preregistered
selection gate. `AUTHORITATIVE_PARAMETER_HASH` remains `None`, so the final
evaluator continues to fail with `parameter_unpinned` before any final access.

Any future attempt requires a separately preregistered phase and new evidence
boundary—for example, new opt-in human labels or a new independently frozen
benchmark/feature hypothesis. It may not reuse the untouched final or weaken the
current gates after seeing this result.
