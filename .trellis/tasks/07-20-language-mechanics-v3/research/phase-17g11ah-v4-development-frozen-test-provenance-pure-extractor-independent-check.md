# Phase-17G11AH V4 development frozen-test provenance pure-extractor independent check

## Independent-check decision

Committed Phase-17G11AG fails this implementation and focused-test independent
check. The authorized focused command is green, and substantial portions of
the owner match the anchored normative stack, but four material implementation
gaps remain in schema-only projection, Stage-5A header collection, stage-
exception precedence, and candidate container sanitation.

```text
G11AG focused pytest = pass, 100 tests
G11AG independent implementation decision = fail closed
owner/test modification in this phase = forbidden and not performed
pure owner freeze authority = false
fixed test content authority = false
Git execution owner authority = false
```

The green suite does not cover the counterexamples below and therefore cannot
support a source/test freeze or later fixed-test extraction.

## Goal, hypothesis, and scope

Goal:

```text
independently verify that the committed fresh pure owner and its invented-only
focused test implement the complete G11N/P/R/U/X/Z/AB/AD anchored contract
without fixture-specific behavior, untested terminal choices, or privacy loss
```

Hypothesis:

```text
G11AG is eligible for a later implementation anchor only if both its static
source behavior and its focused oracle uniquely cover every retained literal,
scope, stage, projection, sanitation, and failure boundary
```

Permitted reads were limited to the two newly committed G11AG Python files,
the G11AG implementation record, committed normative research documents, and
exact Git metadata. No other existing source/test, frozen test blob, artifact,
fixed input, Trellis context/specification, receipt/result/failure target, or
runtime evidence was read.

## Committed identity and ownership evidence

```text
G11AF implementation-authority anchor commit = 5fcdb64aef80292a0f846fa4d1b893666011d34a

G11AG implementation commit = 100058d28e72f335f98cce0e93fc82f5b1c5b015
G11AG parent = 5fcdb64aef80292a0f846fa4d1b893666011d34a
owner source Git blob = d50eecdd6c8b31acb70d1a1c6c67a62fd0d30845
focused test Git blob = 82fcc4cafa475e62401453eb1bca0dff1de488d9
implementation record Git blob = 87a476d8c17e60ca5167e4df1f503f9a233dd49c
```

G11AG changes exactly three paths:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ag-v4-development-frozen-test-provenance-pure-extractor-implementation.md
```

Direct G11AF-to-G11AG ancestry and all three expected blobs pass. No unrelated
path is owned by the implementation commit.

## Authorized focused command and result

The only executed command was exactly:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

Observed result:

```text
........................................................................ [ 72%]
............................                                             [100%]
100 passed in 0.28s
exit code = 0
```

No broad pytest, compile command, coverage tool, or other executable check was
run.

## Passing implementation areas

The following independently inspected surfaces are materially consistent with
the anchored contract and are not findings:

- exactly two first executable unaliased owner imports, `ast` then `math`, no
  `ImportFrom`, one-item `__all__`, and the exact positional-only public API;
- exact metadata type/key-order/fixed-value validation, subclass rejection,
  evaluator-before-publisher strict parse order, and metadata-copy timing;
- exact ten named seams and normal early argument/metadata/syntax results;
- bound-root and record-kind canonical path mapping, ignored unbound/later/
  wrong-kind/cross-scope paths, and post-admission candidate traversal;
- dotted/as/multi/relative/star import projection, branch/direct/order rules,
  ordinary retained binding competition, expression-local lambda/comprehension
  exclusions, and local `NamedExpr` target suppression for scanned expressions;
- whole-side one-hop Name behavior, terminal nested Names, exhaustive direct
  expression states, conflict-before-runtime-before-source-before-derived
  precedence, and no nested value substitution;
- exact scalar tags, finite floats, narrow unary normalization, signed-zero
  float hex, exact typed dict/set equality, duplicate dict conflict, recursive
  hashability, and deterministic set ordering;
- coverage, first-group terminal selection, shared `schedules`, matching dual-
  role authority, empty failure contract maps, and ordered categories;
- root/group/metadata/zero/false public schemas, tagged paths, canonical float-
  hex validation, leakage scanning, and broad schema replay for the common
  string-key fixtures;
- focused-test import boundary and absence of fixture readers, Git/process,
  network, project helper, dynamic import, or fixed-content shortcuts.

These passing areas do not overcome the material findings below.

## Material finding 1: schema-only projection corrupts composite dict keys

The retained nested-aggregate projection requires every canonical dict key to
remain an exact tagged literal encoding because keys are part of the schema.
That includes recursively hashable tuple keys and every scalar descendant of a
tuple key.

The implementation passes `key_position=True` only to the direct dict-key
node. In `_schema_projection`, a sequence ignores that flag and recursively
projects every item with `key_position=False`:

```text
owner lines 1224-1235:
  scalar at key_position -> exact literal
  sequence -> every item projected with false
```

Therefore a valid tuple key such as an abstract `(one_int, one_str)` is changed
into a tuple of `scalar_type` descriptors rather than an exact tagged key. The
public validator then validates mapping keys with `allow_scalar_type=False`
and rejects the projected tuple key. A complete all-group input containing a
permitted tuple key in any nested aggregate section returns minimal
`sanitization` instead of success.

This is not a privacy tradeoff: retaining exact dict-key descendants is the
frozen privacy rule. The focused success fixture uses only scalar string keys,
and its leakage-key test changes only one scalar string key, so the recursive
key case is untested.

Required repair:

- propagate key position through every descendant of a composite dict key;
- retain exact tuple-key scalar values and topology;
- add complete nested-aggregate tests for tuple keys, nested tuple keys,
  float/signed-zero keys, and validator replay;
- prove non-key tuple/list/set values still receive scalar-type projection.

## Material finding 2: function/class header expressions are skipped by Stage 5A

The anchored G11AD model retains an ordinary `NamedExpr` competition header
whenever the target is outside an expression-local lambda/comprehension/
generator ancestor. Function defaults, keyword defaults, decorators,
annotations, return annotations, class bases, class keywords, and class
decorators are not function/class-body headers, but their outer expressions
must still be scanned in the enclosing retained scope.

The specialized `FunctionDef`/`AsyncFunctionDef` branch at owner lines
513-519 records the definition and child body but scans none of the function
header expressions. The `ClassDef` branch at lines 520-524 likewise skips all
class header expressions.

Consequently an abstract outer shape equivalent to:

```text
one exact earlier import N
a function default/decorator/annotation contains outer (N := literal)
a later admitted assertion expects N
```

incorrectly retains `exact_import_source`. Under G11AD, the false-context
`NamedExpr` target is a same-scope competitor and the result must be
`runtime_dependent`. The same omission affects class bases/keywords/decorators.

This also contradicts the G11AG implementation record's claim that the complete
header scan implements the anchored ordinary `NamedExpr` model. Focused tests
cover lambda-local and ordinary statement-level `NamedExpr`, but no function or
class header-expression target.

Required repair:

- scan function decorators, every default, keyword default, annotation and
  return annotation in the enclosing scope before creating/scanning the body
  scope;
- scan class decorators, bases and keyword values in the enclosing scope;
- preserve expression-local suppression for lambdas/comprehensions nested in
  those expressions;
- add earlier/later/sibling import-competition tests for all header families.

## Material finding 3: the private sanitation exception defeats thrown-exception precedence

The stage-addressed oracle distinguishes a normal sanitation rejection from a
thrown private-stage exception:

```text
normal Stage-5 graph-limit or Stage-9 public rejection -> sanitization
any thrown seam exception -> internal
```

The public function catches `_SanitizationError` globally and maps it to
`sanitization` whenever the current stage is 5 or 9 (owner lines 1608-1611).
Normal limit/validator rejection and a seam that unexpectedly throws that same
private exception are therefore indistinguishable.

If `_collect_and_sanitize_candidate_graph`, `_build_public_result`, or
`_sanitize_public_result` is patched to throw `owner._SanitizationError`, the
owner returns minimal `sanitization`; the frozen hostile oracle requires
minimal `internal` for the thrown seam exception. In particular, a thrown
exception from `_build_public_result` must never be interpreted as a normal
public sanitizer rejection.

The focused seam test is self-limiting: it patches every seam to throw only
`RuntimeError`, so it does not exercise the owner's own control exception.

Required repair:

- make expected sanitizer rejection an explicit return/tag local to the
  collecting or sanitizing seam, or catch and translate it inside that seam;
- ensure the outer seam boundary maps every escaping exception class,
  including the private sanitation class, to `internal`;
- add hostile tests that throw the private sanitation exception separately
  from normal Stage-5 and Stage-9 rejection outcomes.

## Material finding 4: per-container sanitation is limited to literal containers

The exhaustive expected-expression contract admits every expected `ast.expr`
as a candidate after the shared envelope and applies the frozen candidate-graph
limits before semantic classification. The 2048-item per-container limit must
therefore protect expression sequence fields as well as complete literal
containers.

`_scan_candidate_limits` checks item count only for `Tuple`, `List`, `Set`, and
`Dict` (owner lines 720-725). Other expression list fields are traversed but
never container-counted. Examples include:

```text
Call.args and Call.keywords
BoolOp.values
Compare.ops/comparators
ListComp/SetComp/DictComp/GeneratorExp generators and guards
```

A bound canonical equality against a `Call` with more than 2048 arguments but
fewer than 20000 total nodes reaches `runtime_dependent` instead of the required
pre-classification minimal `sanitization`. The same issue applies to other
large non-literal expression fields.

Focused resource tests cover a 2049-item literal list only, so they certify the
special-case implementation rather than the exhaustive expression graph.

Required repair:

- apply the per-container limit to every AST list field traversed within an
  admitted expected graph or eligible assignment RHS;
- retain exclusion of operator/context records from semantic state counting;
- add hostile Call, BoolOp/Compare, comprehension/generator, and keyword-list
  container tests at 2048 and 2049 boundaries.

## Focused-test adequacy assessment

The test file is invented-only and capability-bounded, but it is not yet an
adequate hostile oracle for the implementation because:

- complete projection fixtures use only scalar string dict keys;
- scope tests do not place ordinary outer `NamedExpr` targets in function/class
  header expressions;
- seam tests use only `RuntimeError`, making sanitation control flow appear
  compliant;
- the container-limit test uses only an admitted literal list;
- several assertions mirror implementation helper outputs and do not challenge
  the missing cross-family cases.

No frozen-test or fixture-shaped shortcut was found. The problem is incomplete
independent variation, not use of fixed content.

## Privacy, observability, and rollback

This record contains only committed identities, abstract invented AST shapes,
source line references within the two authorized new files, command output,
and bounded findings. It contains no frozen blob content, artifact/fixed-input
value, existing project source/test content, runtime record, chat/private
identifier, prompt, secret, search evidence, or model output.

Observed G11AH operations:

```text
new G11AG owner source reads = committed file only
new G11AG focused test reads = committed file only
committed research-document reads = normative/implementation records only
exact Git commit/parent/path/blob/ancestry checks = performed
focused pytest commands = 1
focused pytest result = 100 passed in 0.28s
other existing source/test reads = 0 / 0
frozen/superseded test blob reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
broad pytest/compile/coverage = 0 / 0 / 0
owner/test changes = 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AH only. The last reliable
implementation-authority boundary remains committed G11AF; G11AG is retained
as failed implementation evidence until corrected in a new phase.

## Checks, decision, and next gate

```text
G11AF -> G11AG direct ancestry = pass
G11AG three-path ownership and exact blobs = pass
authorized focused command = pass, 100 tests
exact owner/test import boundaries = pass
API/metadata/decode/ten-stage skeleton = pass
root/path admission and common scope/import behavior = pass
literal normalization and typed equality = pass
coverage/conflict/schedules/common authority behavior = pass
common tagged projection and canonical float validation = pass
composite dict-key schema projection = fail, valid input sanitizes
function/class header-expression binding scan = fail, retained competitor omitted
thrown private sanitation exception precedence = fail
exhaustive expression per-container limit = fail
focused hostile coverage = fail for all four findings
fixture-specific/fixed-content shortcut = not found
G11AG independent implementation decision = fail closed
```

Next gate:

```text
authorized = commit G11AH, then create a standalone implementation correction
required afterward = rerun only the exact focused command and perform a new
                     independent implementation check
not authorized = implementation anchor/freeze, fixed test reads, Git execution owner
forbidden = other existing source/tests, frozen blobs, artifacts, fixed inputs,
            Trellis context/spec, broad pytest, protocol redraft, and G12
```
