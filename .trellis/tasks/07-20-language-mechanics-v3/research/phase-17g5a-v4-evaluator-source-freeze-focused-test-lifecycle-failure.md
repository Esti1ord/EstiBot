# Phase-17G5A V4 evaluator source-freeze focused-test lifecycle failure

## Event and conclusion

The first Phase-17G5 constants-only evaluator source-freeze attempt remained uncommitted and stopped after the exact
focused test returned `1 failed, 21 passed in 82.45s`。The source diff itself was exactly the four values authorized by
Phase-17G4；historical reconstruction、named `py_compile`、external AST/capability scan and Trellis validation passed。

The failure is a focused-test lifecycle assumption, not an evaluator source-freeze reconstruction、mechanics、typed
applicability、A0～A6、statistics、24-gate、privacy、future-capability or fixed-input failure。The test implicitly assumed
the module-level four implementation constants were always all-zero. After a correct freeze, the wrapper correctly
passes the prior-anchor gate and rejects invented noncanonical bytes at the later `study_v4:fixture_identity` boundary；
the test incorrectly expected `study_v4:anchor_unpinned`。

This negative run is retained as standalone evidence. The uncommitted freeze must not be committed or silently rerun
after editing the test. The source must first return to the accepted pre-freeze blob, then a standalone lifecycle-aware
test protocol correction、independent check and anchor must authorize a new test-only implementation lineage。

## Baseline and exact identities

```text
accepted implementation commit = f307500a53457e196e96cff5695069de7eaece0b
accepted implementation source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
accepted implementation test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
independent-check commit = 39973aafc01b07ebf88ee08975cbeb9fd9d370be

Phase-17G4 anchor commit = f27152cce5e603630e712edae96e852ec085aef7
Phase-17G4 anchor blob = 9597419ed278ba54b8484360aae95983307a24b3

uncommitted attempted source blob = 85e148aa79d951be4e74239658429900f6aace8f
worktree test blob during attempt = 266bfe45c20665dc245863c73ec644bb5059ac32
source-freeze commit = absent
FIXED_DEVELOPMENT_AUTHORIZED = false
```

The independent-check commit contains the same accepted source/test blobs as the implementation commit。No test、docs、
context、spec or fixed artifact was included in a source-freeze commit because no such commit was created。

## Exact attempted diff

The uncommitted source changed one file and exactly four value expressions：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
  "0" * 40 -> "f307500a53457e196e96cff5695069de7eaece0b"

EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
  "0" * 40 -> "ffc35f07039ed4552775a4526c3ea62d8f4b9ce0"

EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
  "0" * 40 -> "266bfe45c20665dc245863c73ec644bb5059ac32"

EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40 -> "f27152cce5e603630e712edae96e852ec085aef7"
```

`FIXED_DEVELOPMENT_AUTHORIZED` remained exact built-in `False`。No import、API、metric、gate、identity map、error、
comment、formatting or other source line changed。The resulting source Git blob was exactly
`85e148aa79d951be4e74239658429900f6aace8f`。

## Commands and results

Named pre-test verification：

```text
historical four-replacement reconstruction = pass
reconstructed source blob = 85e148aa79d951be4e74239658429900f6aace8f
named source py_compile = pass
named external AST/import/capability scan = pass
Trellis implement/check validation = pass
```

The sole pytest allowlist was：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Result：

```text
1 failed, 21 passed in 82.45s
failed node = test_source_label_type_binding_syntax_anchor_precedence
expected fixed code = study_v4:anchor_unpinned
actual fixed code = study_v4:fixture_identity
source/test collection drift = none
```

No broad pytest、fixture owner/publisher、artifact regression、development artifact test or fixed artifact command ran。

## Root cause and lifecycle interpretation

The failing test correctly exercises the frozen early precedence：

```text
type -> binding -> source syntax -> prior-anchor state -> fixture identity -> later boundaries
```

Its final “valid binding + valid lowercase source + invented noncanonical bytes” assertion did not explicitly install a
pending prior-anchor state. Before source freeze, module base happened to be all-zero, so the case stopped at
`anchor_unpinned`。After the authorized four values were installed, module base correctly became frozen, so the same
call advanced to `fixture_identity`。

Therefore：

- the implementation honored the frozen precedence；
- the source freeze correctly made the prior identity state reachable；
- the test coupled an expected error to one lifecycle phase instead of declaring the phase state；
- changing evaluator code to force `anchor_unpinned` after freeze would be a regression；
- merely changing the expected error to `fixture_identity` would lose explicit pending/mixed/malformed coverage；
- the correct fix is a lifecycle-aware test protocol with explicit monkeypatched states。

## Privacy, capability and zero-operation evidence

```text
fixed manifest reads = 0
fixed development reads = 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
source-freeze commit created = false
```

The run used invented in-memory/noncanonical bytes only。Output contained a fixed error code、test node and aggregate
counts；it contained no fixture leaves、chat、QQ identifier、nickname、prompt、URL、secret、private path or search
evidence。

## Stop, rollback and no-retry gate

Immediate required state transition：

1. do not commit source blob `85e148aa79d951be4e74239658429900f6aace8f`；
2. do not edit the test and rerun under the old Phase-17G4 freeze identities；
3. reverse exactly the four uncommitted values so source returns byte-for-byte to
   `ffc35f07039ed4552775a4526c3ea62d8f4b9ce0`；
4. keep test blob `266bfe45c20665dc245863c73ec644bb5059ac32` unchanged until correction protocol、independent
   check and correction anchor commit；
5. implement only the authorized lifecycle-aware test delta in a new test-only implementation lineage；
6. independently check and anchor that corrected implementation before attempting another source freeze。

This was not a durable receipt/fixed-data attempt, so no fixed source is spent。However, Phase-17G4's exact freeze binding
to the old implementation/test/G4 anchor is no longer sufficient for a final successful freeze after the test changes。
The final freeze must use the new test-only implementation commit、same accepted source blob、new test blob and new
corrected implementation anchor commit。

## Next gate

Only the standalone Phase-17G4A lifecycle-aware focused-test protocol correction may proceed。It must preserve this
failure, freeze the non-circular correction/check/anchor/test-only-implementation sequence and keep source/publisher/
fixed access unauthorized。

```text
first G5 source-freeze attempt = failed before commit
implementation finding = false
test lifecycle protocol correction required = true
source rollback to ffc35f07039ed4552775a4526c3ea62d8f4b9ce0 = required before implementation
development publisher = unauthorized
fixed development execution = unauthorized
```
