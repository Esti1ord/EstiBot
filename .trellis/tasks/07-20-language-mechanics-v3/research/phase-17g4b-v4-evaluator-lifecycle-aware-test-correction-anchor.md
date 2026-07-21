# Phase-17G4B V4 evaluator lifecycle-aware test correction anchor

## Anchor decision

Phase-17G5A retained the uncommitted source-freeze focused-test lifecycle failure。Phase-17G4A then froze a test-only、
non-circular correction；Phase-17G4AA independently clarified explicit authorization state and API-specific frozen next
boundaries。The corrected documentation evidence is committed, source/test rollback identities are exact, and no
source-freeze or fixed-data attempt was committed。

This anchor restores and only restores authorization for a lifecycle-aware focused-test implementation。Executable
content may change only in `tests/test_language_mechanics_v4_study.py`。Evaluator source must remain byte-identical to
`ffc35f07039ed4552775a4526c3ea62d8f4b9ce0` with four all-zero placeholders and exact
`FIXED_DEVELOPMENT_AUTHORIZED=False`。

This document does not prewrite or guess its own commit/blob。Its actual Git identity exists only after commit and is
used as ancestry/authorization evidence for the later test-only implementation；it is not one of the eventual evaluator
four source-freeze constants。

## Exact correction evidence identities

Original correction evidence：

```text
original correction evidence commit = d74d86e5753510b7b77baa1fd832c9a24baff3d4
Phase-17G5A failure Git blob = d83350791ca518c64563aff0e2caf3e38ea19d45
original Phase-17G4A correction Git blob = 0f394ed6d4903bae51a3cad299f0038a7f20ef7c
```

Corrected independent-check evidence：

```text
corrected independent-check commit = a3a6003c81c293352dd0e92e27946d420da65c18
final corrected Phase-17G4A Git blob = 804f848dc5cf207e08b98c191db826d6547c2503
Phase-17G4AA independent-check Git blob = fce93a452f61be81f04a7fb442eabce1d8654f58
```

The corrected independent-check commit contains the final G4A clarifications and G4AA check。It preserves G5A as
separate negative evidence；it does not rewrite the original correction evidence commit or failed attempt identity。

## Rollback source/test state

Named Git/source-state checks establish：

```text
qq_hermes_bridge/language_mechanics_v4_study.py Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
tests/test_language_mechanics_v4_study.py Git blob = 266bfe45c20665dc245863c73ec644bb5059ac32

EVALUATOR_IMPLEMENTATION_COMMIT = "0" * 40
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The failed uncommitted freeze blob `85e148aa79d951be4e74239658429900f6aace8f` is retained only in G5A historical
evidence。It is not the current source、an implementation base or a permitted future freeze input。

## Exact authorized test-only implementation

The only executable path authorized after this anchor commits is：

```text
tests/test_language_mechanics_v4_study.py
```

The test-only implementation may change only lifecycle setup/assertions for
`test_source_label_type_binding_syntax_anchor_precedence` and a narrowly scoped helper used solely by those assertions。
It must not change evaluator source、other test constructs、invented topology、mechanics expectations、bootstrap、gates、
governance map、privacy assertions or capability allowlists。

Every lifecycle case must explicitly monkeypatch all five state values：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
```

The test must never infer pending/frozen status from module import-time base values or pytest order。

## Required explicit lifecycle cases

### Pending

All four identities are explicitly 40 zeros and authorization is explicitly false。

```text
valid binding + valid lowercase source -> study_v4:anchor_unpinned
```

### Mixed

All four identities are explicitly assigned；at least one is a nonzero exact lowercase-40 value and at least one remains
40 zeros。Authorization is explicitly false。

```text
valid binding + valid lowercase source -> study_v4:anchor_unpinned
```

### Malformed

All four identities are explicitly assigned；at least one is wrong type、uppercase、non-hex or wrong length。
Authorization is explicitly false。

```text
valid binding + valid lowercase source -> study_v4:anchor_unpinned
```

### Frozen invented

All four identities are explicitly assigned distinct nonzero exact built-in lowercase-40 invented values。
Authorization remains explicitly false。

The frozen next-boundary assertion is API-specific and exact：

- `evaluate_development_bytes` receives valid binding/source and invented noncanonical manifest/development bytes；it
  must pass anchor state and return `study_v4:fixture_identity`；
- `validate_result_bytes` must first receive a wholly in-memory canonical、correctly signed invented result that passes
  result type/canonical/schema/signature/binding/source/governance prechecks；with invented manifest/development identities
  not admitted as official, recomputed evaluation must return `study_v4:fixture_identity`；
- frozen validator plus noncanonical `result_bytes` legitimately returns `study_v4:canonical` and is not used as
  manifest/development next-boundary evidence。

The preflight-valid invented result must be created within the same test from the existing invented bundle and temporary
expected-input monkeypatches, then those monkeypatches must be explicitly restored before the frozen validator assertion。
No fixed artifact、cross-test output、pytest-order state or module reload is allowed。

## Frozen collision precedence

The test-only delta must preserve and verify：

```text
all public exact-type failures -> study_v4:type
binding mismatch -> study_v4:binding
exact-string source syntax mismatch -> study_v4:source_identity
explicit pending/mixed/malformed prior state -> study_v4:anchor_unpinned
explicit frozen state -> fixture_identity or the API-specific earlier canonical result boundary
```

Source `str` subclass remains a type failure。Wrong binding beats malformed exact-string source。Valid binding plus
malformed exact-string source beats anchor state。No assertion may change evaluator code or reorder these boundaries。

## Standalone implementation and check sequence

After this anchor commit, the required sequence is：

```text
1. test-only implementation changes only tests/test_language_mechanics_v4_study.py
2. create a new standalone lifecycle-aware focused-test implementation record
3. run the exact focused test target and named non-fixed checks
4. commit test + standalone implementation record while source remains ffc35f...
5. create a post-commit independent check binding new implementation commit, same source blob and new test blob
6. commit the independent check
7. create and commit a new corrected implementation anchor that does not prewrite its own commit/blob
8. only then may a new source-only four-value freeze be authorized
```

Any failed focused run、checker failure or source drift requires a separate standalone record and stops progression。
Do not append implementation results to G4A、G4AA、G4B or G5A。

## Test-only implementation acceptance gates

The new implementation record and post-commit check must prove：

```text
source content changes = 0
source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
source four placeholders = all zero
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
changed executable file = tests/test_language_mechanics_v4_study.py only
pending/mixed/malformed/frozen states = explicit and order-independent
evaluator frozen next boundary = fixture_identity
validator canonical-result frozen next boundary = fixture_identity
validator noncanonical-result boundary = canonical
focused pytest = pass
fixed reads = 0
```

Named `py_compile`/AST/capability checks must remain unchanged or stronger。The test delta must not introduce filesystem、
Git/index/repository、environment、publisher、artifact-reader、runtime、network、process or future-role capability。

## Future corrected source-freeze binding

This anchor does not authorize source freeze。The later corrected implementation anchor must independently bind the new
test-only implementation lineage。Only after that new anchor commits may the source-only freeze replace the four zero
values with：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
  -> new test-only implementation commit

EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
  -> ffc35f07039ed4552775a4526c3ea62d8f4b9ce0

EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
  -> new lifecycle-aware focused-test Git blob

EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  -> new corrected implementation anchor commit
```

The source-freeze commit remains one source file、exact four values、test/docs/context/spec zero changes and
`FIXED_DEVELOPMENT_AUTHORIZED=False`。It must reconstruct from `ffc35f...`, not from failed blob `85e148...`。

## Privacy, safety, observability and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
publisher/artifact regression imports or calls = 0 / 0
source behavior changes authorized = 0
source freeze authorized = false
```

All authorized tests remain invented、offline and aggregate-only。No record/test output may contain fixture leaves、chat、
QQ identifiers、nickname、prompt、URL、secret、private path or search evidence。

Rollback：before the test-only implementation commit, restore the accepted source/test pair。After commit, rollback to
the new committed test-only lineage；never restore failed source blob `85e148...` or edit evaluator behavior to satisfy an
incorrect lifecycle assertion。

## Still unauthorized

This anchor does not authorize：

- any evaluator source change；
- source freeze；
- changing `FIXED_DEVELOPMENT_AUTHORIZED`；
- publisher implementation/CLI；
- fixed manifest/development read；
- fixed receipt/result/failure creation；
- artifact regression；
- selection/final access；
- mechanics、metrics、typed support、A0～A6、statistics、gates、result schema、privacy or zero-count changes。

## Trellis context routing

The following four documents must each occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`, with
distinct accurate reasons：

```text
Phase-17G5A = retained first freeze focused-test lifecycle failure
Phase-17G4A = final normative lifecycle-aware test correction
Phase-17G4AA = independent rollback/API-specific/non-circularity check
Phase-17G4B = narrow test-only implementation authorization
```

No existing context row may be duplicated、replaced or merged into an aggregate row。

## Named checks and next gate

This anchor phase permits only：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g4b-v4-evaluator-lifecycle-aware-test-correction-anchor.md
git diff --check -- exact G4B + implement/check context files
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named evidence identity、context uniqueness and source/test rollback-state assertions
```

No pytest、py_compile、import、source/test edit、publisher、artifact regression or fixed artifact command runs in this
anchor phase。

Named check results：

```text
anchor untracked whitespace check = pass
anchor Markdown fence parity = pass
named anchor/implement/check diff check = pass
original G5A/G4A and corrected G4A/G4AA Git identities = 4 / 4
source/test rollback blobs = ffc35f... / 266bfe..., pass
source/test worktree modifications = 0 / 0
source placeholder/authorization state = four zeros + exact false, pass
G5A/G4A/G4AA/G4B implement-context uniqueness = 4 / 4
G5A/G4A/G4AA/G4B check-context uniqueness = 4 / 4
Trellis implement context validation = 111 / 111
Trellis check context validation = 111 / 111
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, only the test-only implementation described above is authorized。

```text
correction evidence = committed and independently checked
rollback source/test state = accepted
test-only implementation = authorized only after this anchor commit
source freeze = unauthorized
development publisher = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```
