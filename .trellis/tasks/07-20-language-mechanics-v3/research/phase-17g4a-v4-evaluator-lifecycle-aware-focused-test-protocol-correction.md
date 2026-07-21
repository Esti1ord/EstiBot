# Phase-17G4A V4 evaluator lifecycle-aware focused-test protocol correction

## Correction decision

Phase-17G5A proves the evaluator source-freeze lifecycle and the focused source-label precedence test were inconsistent：
the test relied on module base constants being all-zero, while the source freeze's purpose is to make those constants
frozen nonzero identities。The evaluator correctly changed the reachable next error from `study_v4:anchor_unpinned` to
`study_v4:fixture_identity`；the test was not explicit about lifecycle state。

This correction freezes a non-circular replacement process：first restore the uncommitted source to the accepted blob；
then commit this correction、an independent correction check and a correction anchor；only then modify the focused test
so every pending/mixed/malformed/frozen identity state is explicitly monkeypatched。The source remains byte-identical。
After a test-only implementation commit、post-commit independent check and new corrected implementation anchor, a new
source-only freeze may bind the new implementation/test lineage。

This correction changes test lifecycle control only。It does not change evaluator source behavior、error precedence、
metrics、typed support、A0～A6、statistics、24 gates、result schema、privacy、zero counters、future sealing or official
source-label semantics。

## Baseline and triggering evidence

```text
accepted implementation commit = f307500a53457e196e96cff5695069de7eaece0b
accepted source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
accepted test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
Phase-17G4 anchor commit/blob = f27152cce5e603630e712edae96e852ec085aef7 / 9597419ed278ba54b8484360aae95983307a24b3

failed uncommitted freeze source blob = 85e148aa79d951be4e74239658429900f6aace8f
failed focused result = 1 failed, 21 passed in 82.45s
failed node = test_source_label_type_binding_syntax_anchor_precedence
actual / expected = study_v4:fixture_identity / study_v4:anchor_unpinned
fixed development authorization = false
```

Phase-17G5A is retained negative evidence and must be committed with or before this correction。No source-freeze commit、
receipt、result、failure or fixed read exists。

## Hypothesis and exact variable

Hypothesis：如果 focused test自己安装 identity lifecycle state，而不读取 module import-time base state，那么同一
test可以在 pre-freeze source和 post-freeze source上保持 exact semantics：pending/mixed/malformed state始终在
`anchor_unpinned`停止，frozen state始终越过 anchor gate并到达真正的下一 admission boundary。

Only changed executable variable：

```text
test identity-state setup = implicit module base -> explicit per-case monkeypatch
```

Explicit non-changes：

```text
evaluator source behavior = unchanged
accepted source blob during test-only implementation = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
early precedence = type -> binding -> source syntax -> prior-anchor state -> fixture identity -> later boundaries
FIXED_DEVELOPMENT_AUTHORIZED = false
fixed input access = unauthorized
publisher/future capability = unauthorized
```

## Mandatory rollback before correction implementation

Before any test edit, the uncommitted four-value source attempt must be reversed exactly。Required post-rollback proof：

```text
qq_hermes_bridge/language_mechanics_v4_study.py Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
source diff from accepted implementation = empty
tests/test_language_mechanics_v4_study.py Git blob = 266bfe45c20665dc245863c73ec644bb5059ac32
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The rollback is not a source implementation change；it removes the uncommitted failed attempt。Do not commit the
rollback as a separate source commit, do not retain a partial frozen state and do not change any source line while
implementing the test correction。

## Lifecycle-aware test contract

The corrected `test_source_label_type_binding_syntax_anchor_precedence` and any helper it uses must explicitly install
all four implementation identity constants and exact `FIXED_DEVELOPMENT_AUTHORIZED=False` for every state under test。
It must not infer expected behavior from their module-import base values。

Required exact states：

### Pending

```text
implementation commit = 40 zeros
owner blob = 40 zeros
test blob = 40 zeros
documentation anchor commit = 40 zeros
expected valid-binding/valid-source result = study_v4:anchor_unpinned
```

### Mixed

At least one exact lowercase nonzero value and at least one zero placeholder, with all four assignments explicit。

```text
expected valid-binding/valid-source result = study_v4:anchor_unpinned
```

### Malformed

All assignments explicit, with at least one wrong-type、uppercase、non-hex or wrong-length identity。

```text
expected valid-binding/valid-source result = study_v4:anchor_unpinned
```

### Frozen invented state

All four assignments are exact built-in、distinct、nonzero lowercase-40 invented values。

```text
valid binding + valid lowercase source + invented noncanonical manifest/development bytes
expected next result = study_v4:fixture_identity
```

The same pending/mixed/malformed lifecycle assertions must cover both `evaluate_development_bytes` and
`validate_result_bytes`。Each case must reset/install all four constants and the exact false authorization flag so pytest
order、prior monkeypatch calls or pre-/post-freeze module base cannot affect the result。

Frozen-state next-boundary evidence is API-specific：

- `evaluate_development_bytes` with invented noncanonical manifest/development bytes must reach
  `study_v4:fixture_identity`；
- `validate_result_bytes` must receive an invented canonical、correctly signed result that already passes its own result
  type/canonical/schema/signature/binding/source/governance prechecks, then use invented manifest/development bytes whose
  identities are not monkeypatched to official values；only then must it reach `study_v4:fixture_identity` through the
  recomputed evaluation；
- passing a noncanonical `result_bytes` to the frozen validator legitimately stops earlier at `study_v4:canonical` and
  is not evidence about the next manifest/development identity boundary。

The preflight-valid invented result may be produced wholly in memory with the existing invented bundle and temporary
test-only expected-input monkeypatches, followed by explicit restoration before the frozen validator assertion。It must
not read fixed artifacts、reuse output from another test or depend on test order。

The previously frozen collision precedence remains exact：

- non-exact public argument type, including source `str` subclass, fails as `study_v4:type` before binding；
- wrong binding beats malformed exact-string source and fails as `study_v4:binding`；
- valid binding + malformed exact-string source fails as `study_v4:source_identity` before anchor state；
- valid binding/source + explicit pending/mixed/malformed anchor state fails as `study_v4:anchor_unpinned`；
- valid binding/source + explicit frozen state advances to `study_v4:fixture_identity` for evaluator invented
  noncanonical inputs and for validator preflight-valid invented result plus mismatching invented input identities。

Do not weaken the frozen-state expected result back to `anchor_unpinned` and do not change evaluator code to satisfy the
old lifecycle-coupled assertion。

## Non-circular correction and evidence sequence

The required sequence is：

```text
1. retain Phase-17G5A/G4A documents while leaving source/test otherwise untouched
2. rollback the uncommitted four-line attempt and prove source blob ffc35f..., old test blob still 266bfe...
3. commit Phase-17G5A failure + this Phase-17G4A correction as documentation evidence; source/test are clean
4. separate independent documentation check of G5A/G4A
5. separate correction documentation anchor; it must not prewrite its own commit/blob
6. test-only implementation: source blob remains ffc35f..., focused test adds only lifecycle-aware state setup/assertions
7. commit the new test-only implementation plus a standalone implementation record
8. post-commit independent check binds new implementation commit, same source blob and new test blob
9. separate corrected implementation anchor; it must not prewrite its own commit/blob
10. new source-only four-value freeze using the corrected lineage
11. separate source-freeze record and independent source-freeze check
```

Suggested standalone identities may use subsequent Phase-17G4A suffixes, but each material correction、implementation、
check、anchor、freeze and failure remains a separate document。Do not append these phases to G4、G5A or this correction。

## Test-only implementation boundary

The test-only implementation commit may change executable content only in：

```text
tests/test_language_mechanics_v4_study.py
```

It may also add its standalone research record in the same implementation evidence commit。It must prove：

```text
source file content changes = 0
source Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
test lifecycle states = explicit pending + mixed + malformed + frozen
focused pytest = pass
named py_compile/AST/capability behavior = unchanged or stronger
fixed reads = 0
```

No other test semantics、invented fixture topology、metric expectation、draw schedule、gate threshold、governance map or
capability checker may change。A failure after the authorized test delta requires another standalone record。

## Corrected implementation and new source-freeze identities

The eventual new source freeze must not reuse the old Phase-17G4 four values。Its four exact replacements must bind：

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

The new corrected implementation anchor forms only after post-commit independent check and must not write its own
identity into its bytes。After that anchor commits, the constants-only source freeze changes exactly the same four source
assignments from all-zero placeholders。It must keep `FIXED_DEVELOPMENT_AUTHORIZED=False` and every other source line
unchanged。

The source-freeze commit remains source-only：

```text
changed tracked file count = 1
changed file = qq_hermes_bridge/language_mechanics_v4_study.py
test changes in source-freeze commit = 0
test blob = exact new lifecycle-aware test blob
docs/context/spec changes in source-freeze commit = 0
```

The freeze verifier reconstructs from the same accepted source blob by exactly four replacements and binds the new
implementation/test/anchor lineage。The failed blob `85e148aa79d951be4e74239658429900f6aace8f` remains negative
attempt evidence and is not reused as the expected final frozen blob。

## Privacy, safety, observability and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
publisher/artifact regression imports or calls = 0 / 0
source behavior changes authorized by correction = 0
```

All tests remain invented、offline and aggregate-only。Records must not include fixture leaves、chat、QQ identifiers、
nickname、prompt、URL、secret、private path or search evidence。

Rollback boundary：before test-only implementation, restore source to `ffc35f...` and keep test `266bfe...`。After the
new test-only implementation commit, rollback means returning to that committed source/test identity；do not resurrect
the failed four-line worktree blob or edit source behavior。After a successful source freeze commit, its identity must be
retained and later phases may proceed only through separate records/checks。

## Still unauthorized

This correction does not authorize：

- changing source before the new corrected source-freeze phase；
- committing the current failed source blob；
- editing test before correction independent check + correction anchor；
- publisher implementation or CLI；
- fixed manifest/development reads；
- fixed receipt/result/failure creation；
- artifact regression；
- selection/final access；
- mechanics、metrics、A0～A6、statistics、gates、result schema or privacy changes。

## Named checks and next gate

This documentation-only correction phase permits only：

```text
git diff --no-index --check /dev/null <each exact new G5A/G4A document>
git diff --check -- <exact G5A/G4A document paths>
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named identity/diff/lifecycle consistency assertions over only G4, G5A and G4A
```

No pytest、py_compile、import、source/test edit、context edit、publisher、artifact regression or fixed artifact command is
authorized in this phase。

Next gate：outside this documentation-only subtask, reverse the current four-line attempt and verify exact source/test
blobs；then commit G5A/G4A and create a separate independent correction check。Only after that check and a separate
correction anchor may the test-only implementation begin。

```text
lifecycle-aware test protocol correction = pending named checks
current failed freeze commit = forbidden
source rollback = required before test implementation
test-only implementation = unauthorized until correction check + anchor
source freeze = unauthorized until corrected implementation check + anchor
development publisher = unauthorized
fixed development execution = unauthorized
```
