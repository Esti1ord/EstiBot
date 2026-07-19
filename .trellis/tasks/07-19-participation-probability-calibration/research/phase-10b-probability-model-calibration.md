# Phase-10B Probability Model Calibration

## Phase status

This document is the standalone Phase-10B implementation and later selection
record. The current section covers the implementation-commit step only.
Tracked train/calibration-fit/selection fitting and action selection have not run.
No selected-parameter artifact or selection-result artifact exists. Final access
remains false.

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

The corrected implementation commit is pending the main session. The earlier
candidate source commit is superseded and must not be used for the next run.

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
tolerance was introduced. A second tracked attempt was not run; it must wait for
the corrected implementation commit and main-session review.

## Selection evidence placeholder

No valid selection result exists. The following remain intentionally unavailable:

- selected L2 and five-fold CV metrics;
- all-train coefficients and normalization;
- calibration-fit temperature/Platt values and before/after metrics;
- selection C0-C7 conditions, six contrasts, gates and bootstrap intervals;
- selected action values;
- parameter artifact SHA-256 and selection result;
- any Phase-10C evaluator constant or final result.

No negative or positive calibration conclusion is drawn from unit tests.

## Next gate and known limitations

After the corrected implementation commit, the next step may run the exact tracked
train/calibration-fit/selection workflow once, using that commit as parameter
`source_commit`. It must retain passing or failing gates without modifying the
benchmark, amendment, features, grids or gates. The 12-digit artifact must be
reloaded and selection recomputed before a second evidence/hash commit.

The code is deterministic and unit-tested, but unit fixtures do not establish
optimizer adequacy, calibration, selection success, synthetic generalization or
runtime usefulness. The balanced templated benchmark remains a mechanics
artifact rather than natural-prevalence or human-preference evidence.
