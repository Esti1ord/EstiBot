# Phase-17G4E V4 evaluator corrected implementation anchor

## Anchor decision

Phase-17G4C lifecycle-aware focused-test implementation and Phase-17G4D post-commit independent check are committed。
The implementation changed only the focused test and its standalone record；evaluator source remained byte-identical。
The corrected suite explicitly controls pending/mixed/malformed/frozen identity states、authorization false and
API-specific next boundaries。Focused pytest、named compile、capability scan and corrected lifecycle AST assertions pass。

This anchor accepts the test-only implementation commit and only authorizes the next exact source-only four-value
freeze。It does not authorize publisher implementation、fixed manifest/development reads、receipt/result/failure creation、
artifact regression or future partition access。

This document does not prewrite or guess its own commit/blob。The actual G4E commit exists only after this anchor is
committed；that actual full commit becomes the fourth source-freeze value。G4E's own blob is not a freeze constant and
must not be written back into this file。

## Exact corrected implementation identities

```text
test-only implementation commit = 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39
unchanged evaluator source Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
new lifecycle-aware focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
Phase-17G4C implementation-record Git blob = fc312733507f41787bcf9c6a670101aca8da6ff3

post-commit independent-check commit = d9a7774e90ef7b65656870d209a71a84cb5eb404
Phase-17G4D independent-check Git blob = 956d78fcf5b6742ce3c7f6d2e403dbd9556c8612
Phase-17G4D1 checker-failure Git blob = 189ffc197679542dd50af00acf514024c98d508a
```

Correction authorization ancestry：

```text
Phase-17G4B correction anchor commit = 93df08b15402b5e724e789deecda6ac6e274fdb6
Phase-17G4B correction anchor Git blob = 34f7a3b8cae1bcf3e9b8dc4e05bf3774c531b308
```

Named Git projections confirm source/test blobs are identical at both implementation and independent-check commits。
The implementation commit is an ancestor of the independent-check commit；no later check changed source or test。

## Accepted test-only diff and lifecycle evidence

The implementation commit changed exactly：

```text
tests/test_language_mechanics_v4_study.py
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g4c-v4-evaluator-lifecycle-aware-focused-test-implementation.md
```

Source content changes were zero。The focused test now explicitly installs all five state values for every lifecycle
subcase：

```text
four implementation identities
FIXED_DEVELOPMENT_AUTHORIZED = False
```

Accepted exact lifecycle evidence：

```text
pending / mixed / malformed / frozen states = 4
explicit setup values = 5
isolated monkeypatch contexts = 8

type -> binding -> source_identity -> anchor_unpinned -> later boundary
evaluator frozen next boundary = fixture_identity
validator preflight-valid-result frozen next boundary = fixture_identity
validator noncanonical-result boundary = canonical
```

The invented validator result is canonical、signed、binding/source/governance-valid and wholly in memory。It does not
read fixed artifacts or constitute mechanics evidence。The source behavior、metrics、typed support、A0～A6、statistics、
24 gates、result schema、privacy and zero-count contracts remain unchanged。

## Focused and independent-check results

```text
focused pytest = 22 passed in 80.30s
named py_compile = pass, source + focused test
named AST/import/capability scan = pass, 2 / 2 files
corrected lifecycle-state AST assertions = pass
named commit/diff/source-state assertions = pass
fixed readers/publisher = not run
```

Phase-17G4D1 retains the first lifecycle AST checker failure：`ast.literal_eval` could not evaluate the bounded Python
expression `"0" * 40` and falsely reported pending-state mismatch。The corrected static evaluator permits only exact
constants、bounded string×non-bool-int and tuples, then passes all assertions。`implementation finding=false`；the
negative record remains required history and is not deleted or normalized away。

## Current source state before final freeze

The accepted/current evaluator source remains：

```text
source Git blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0

EVALUATOR_IMPLEMENTATION_COMMIT = "0" * 40
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The test blob is exact `f4b3ac449c9a204544441c1f76004c8d2287bc9c` and must not change in the source-freeze
commit。

## Exact next source-freeze authorization

After this anchor commits, one source-only constants freeze may replace exactly：

```text
EVALUATOR_IMPLEMENTATION_COMMIT
  zero placeholder -> 56a477eb7e59dc1bf064ac30b6a90b3e76d83d39

EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB
  zero placeholder -> ffc35f07039ed4552775a4526c3ea62d8f4b9ce0

EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB
  zero placeholder -> f4b3ac449c9a204544441c1f76004c8d2287bc9c

EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  zero placeholder -> actual committed Phase-17G4E anchor commit
```

The fourth value must be the exact lowercase full commit containing this reviewed anchor。It is obtained only after G4E
commit formation；it is not a branch、abbreviation、environment value、mutable runtime HEAD or self constant inside this
document。

`FIXED_DEVELOPMENT_AUTHORIZED` remains exact built-in `False`。No other source assignment、import、API、error、metric、
gate、identity map、replay、zero counter、false claim、comment or formatting may change。

## Exact source-only commit boundary

The final source-freeze commit must contain：

```text
changed tracked file count = 1
changed file = qq_hermes_bridge/language_mechanics_v4_study.py
changed source values = exact four replacements
test changes = 0
test blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
docs/context/spec changes = 0
FIXED_DEVELOPMENT_AUTHORIZED before/after = False / False
fixed artifact operations = 0
```

The freeze verifier reconstructs the new source from blob `ffc35f07039ed4552775a4526c3ea62d8f4b9ce0` by four
unambiguous replacements and binds implementation commit `56a477...`、same source-owner blob、new test blob and actual
G4E commit。It must reject partial、mixed、extra、duplicate、wrong、uppercase or malformed replacements。

The earlier failed uncommitted freeze blob `85e148aa79d951be4e74239658429900f6aace8f` is retained only as G5A negative
evidence and is not used as a reconstruction base or expected final blob。

## Required final G5 records and checks

The source-freeze commit contains only the source file。After it commits, create：

1. a separate Phase-17G5 final source-freeze record binding actual freeze commit/blob、four replacements、unchanged test
   blob and named focused/static results；
2. a separate independent final source-freeze check binding historical reconstruction、one-file diff、ancestry、test
   identity、False authorization and zero fixed operations。

These records/checks are later documentation commits and must not be folded into、amend or share the source-only freeze
commit。Any focused/check failure receives its own standalone failure record before progression。

## Permitted freeze checks

Only the exact positive allowlist may run：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
./venv/bin/python -m py_compile qq_hermes_bridge/language_mechanics_v4_study.py
named AST/import/capability scan over exact source + focused test
named lifecycle-state/static assertions
named four-replacement historical reconstruction from ffc35f...
git diff --check -- exact source and current standalone G5 records
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Do not run broad/root pytest、fixture owner/publisher tests、historical artifact regression、development artifact test or
any fixed input command。

## Privacy, safety, observability and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

This anchor records aggregate identities、test lifecycle counts and authorization topology only。It contains no fixture
leaves、chat、QQ identifiers、nickname、prompt、URL、secret、private path or search evidence。

Rollback：before freeze commit, reverse only the uncommitted four replacements and return to source blob `ffc35f...`。
After freeze commit, retain the exact frozen identity；a failed focused/static/reconstruction check requires a standalone
failure record and stop。Do not edit the test、add a fifth source change、set authorization true or proceed to publisher。

## Still unauthorized

This anchor does not authorize：

- any source edit except the exact four-value freeze；
- source-freeze commit containing test、docs、context or spec；
- changing the focused test blob；
- changing `FIXED_DEVELOPMENT_AUTHORIZED`；
- publisher implementation/CLI；
- fixed manifest/development read；
- fixed receipt/result/failure creation；
- artifact regression；
- selection/final access；
- mechanics、metrics、typed support、A0～A6、statistics、gates、schema、privacy or zero-count changes。

Publisher remains blocked until the source-only freeze、separate final G5 record and independent final G5 check are all
committed and audited。Fixed execution additionally requires the future publisher implementation/check/anchor/freeze and
committed dual-source preflight。

## Trellis context routing

Each document must occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`, with distinct accurate
reasons：

```text
Phase-17G4C = accepted lifecycle-aware test-only implementation
Phase-17G4D = post-commit independent implementation acceptance
Phase-17G4D1 = retained lifecycle AST checker expression failure
Phase-17G4E = exact corrected-lineage source-freeze authorization
```

Do not duplicate or replace any existing context row。

## Named checks and next gate

This anchor phase permits only：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g4e-v4-evaluator-corrected-implementation-anchor.md
git diff --check -- exact G4E + implement/check context files
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named Git identity、context uniqueness and source/test placeholder-state assertions
```

No pytest、py_compile、import、source/test edit、publisher、artifact regression or fixed artifact command runs in this
anchor phase。

Named check results：

```text
anchor untracked whitespace check = pass
anchor Markdown fence parity = pass
named anchor/implement/check diff check = pass
implementation/source/test/G4C/G4D/G4D1 identities = pass
implementation ancestry to independent check = pass
source/test worktree modifications = 0 / 0
source/test blobs = ffc35f... / f4b3ac..., pass
source placeholder/authorization state = four zeros + exact false, pass
G4C/G4D/G4D1/G4E implement-context uniqueness = 4 / 4
G4C/G4D/G4D1/G4E check-context uniqueness = 4 / 4
Trellis implement context validation = 115 / 115
Trellis check context validation = 115 / 115
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, the only next implementation is the exact source-only four-value freeze。

```text
corrected test-only implementation accepted = true
post-commit independent check passed = true
source-only four-value freeze = authorized only after this anchor commit
development publisher = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```
