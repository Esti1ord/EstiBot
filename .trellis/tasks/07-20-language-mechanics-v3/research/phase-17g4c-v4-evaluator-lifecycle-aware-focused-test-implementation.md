# Phase-17G4C V4 evaluator lifecycle-aware focused-test implementation

## Phase goal, hypothesis, and scope

This phase corrects only the lifecycle assumptions in
`test_source_label_type_binding_syntax_anchor_precedence`. The evaluator source is deliberately unchanged and remains
the frozen pre-source-freeze blob.

Hypothesis: each precedence assertion must explicitly install its intended evaluator identity lifecycle state instead of
depending on whichever pending or frozen constants happen to exist in the imported module. The same focused test must
therefore pass before and after a later constants-only source freeze without changing the expected production behavior.

Authorized changes:

```text
tests/test_language_mechanics_v4_study.py
one narrow identity-state helper used only by the corrected test
one narrow invented preflight-valid result helper used only by the corrected test
this standalone Phase-17G4C record
```

The source, other tests, mechanics, metrics, gates, and prior research records are outside scope.

## Baseline and identities

```text
Phase-17G4B lifecycle-aware test protocol anchor commit = 93df08b15402b5e724e789deecda6ac6e274fdb6
Phase-17G4B anchor Git blob = 34f7a3b8cae1bcf3e9b8dc4e05bf3774c531b308
evaluator source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
pre-correction focused test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
FIXED_DEVELOPMENT_AUTHORIZED = false
fixed input access = unauthorized
```

## Implementation delta

### Explicit lifecycle-state helper

`_set_invented_evaluator_identity_state` sets all four evaluator prior-identity constants and
`FIXED_DEVELOPMENT_AUTHORIZED=False` on every test subcase. It accepts one exact four-value tuple and performs no
filesystem, Git, environment, path, or publisher operation.

Every assertion uses a fresh `monkeypatch.context()`, so restoration occurs after the subcase and no later assertion
depends on mutation order, imported module constants, or a previous lifecycle state.

The explicit invented states are:

```text
pending = four zero placeholders
mixed = one lowercase-40 identity plus three zero placeholders
malformed = three lowercase-40 identities plus one uppercase/nonconforming value
frozen = four nonzero lowercase-40 identities
```

### Early precedence

For both `evaluate_development_bytes` and `validate_result_bytes`, the test separately proves:

```text
source str subclass -> study_v4:type
wrong binding plus uppercase source -> study_v4:binding
correct binding plus uppercase source -> study_v4:source_identity
pending/mixed/malformed identities plus valid source -> study_v4:anchor_unpinned
```

Additional exact-string syntax probes cover lowercase length 39, lowercase length 41, non-hex, and uppercase forms.

### Frozen-state later boundaries

The corrected test explicitly distinguishes evaluator and validator behavior after the four prior identities are frozen:

- evaluator + invented noncanonical input bytes passes the anchor boundary and fails at `study_v4:fixture_identity`;
- validator + a canonical, correctly signed, root-shape-valid invented result passes result canonical/schema/signature/
  binding/source/governance preflight, then fails on the unadmitted invented manifest/development identities with
  `study_v4:fixture_identity`;
- validator + a noncanonical invented result fails first at `study_v4:canonical`, before examining input identity.

The invented result helper contains the exact result root key set, exact schema/binding/source, exact sixteen-field
protocol identity map, and a valid canonical domain signature. Its remaining aggregate leaves are inert invented values
because the intended assertion stops at input identity admission. It is not an official mechanics result or provenance
claim.

## Explicit non-changes

- `qq_hermes_bridge/language_mechanics_v4_study.py` is byte-identical to
  `ffc35f07039ed4552775a4526c3ea62d8f4b9ce0`;
- no production error precedence changed;
- no candidate metric, typed support rule, A0-A6 view, seed, bootstrap, contrast, or 24-gate threshold changed;
- no fixed identity, authorization boolean, result schema, privacy surface, zero count, or false claim changed;
- no other focused test was edited;
- no fixture, publisher, artifact regression, repository, or fixed reader was imported or invoked.

## Commands and results

Only the authorized focused commands were run:

```text
source blob equality assertion
./venv/bin/python -m py_compile tests/test_language_mechanics_v4_study.py
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Result:

```text
source blob before focused execution = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
focused pytest = 22 passed in 78.21s
focused failures = 0
fixed reads = 0
corrected test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
final named py_compile = pass
named AST/import/capability scan = pass, 2 files
named whitespace checks = pass, test plus record
Trellis implement/check validation = 111 / 111 and 111 / 111
```

## Privacy, safety, observability, and rollback

All new inputs are invented in-memory constants and canonical JSON bytes. The test and this record contain no chat, QQ
identifier, nickname, prompt, URL, secret, private path, search evidence, fixed fixture leaf, or bootstrap sample index.

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
Git/index/repository/filesystem/environment/CLI calls from test = 0
publisher/historical-reader imports or calls = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

Rollback may restore the prior focused-test blob while retaining this record, but doing so would restore a test that
incorrectly depends on the module's current pending/frozen state. It must not modify the evaluator source or reinterpret
the earlier failed Phase-17G5 attempt as a source defect.

## Limitations and next gate

This phase proves lifecycle-aware invented test behavior only. It does not authorize a source freeze, publisher,
preflight, fixed read, receipt, result, failure, or held-out access. The future source-freeze phase must still perform its
own exact four-replacement reconstruction and use the corrected committed test blob.

```text
test-correction implementation commit = pending
corrected test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
record commit/blob = pending
source freeze authorized = false until separately reauthorized
fixed development execution authorized = false
```
