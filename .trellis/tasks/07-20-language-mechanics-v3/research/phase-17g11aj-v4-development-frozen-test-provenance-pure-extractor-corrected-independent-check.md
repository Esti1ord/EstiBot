# Phase-17G11AJ V4 development frozen-test provenance pure-extractor corrected independent check

## Independent-check decision

Committed Phase-17G11AI passes this corrected implementation and focused-test
independent check. All four material findings from committed G11AH are closed
by the committed owner changes and independently exercised by expanded
invented-only hostile tests.

```text
G11AH findings closed = 4 / 4
G11AI focused pytest = pass, 136 tests
G11AI independent corrected-implementation decision = pass
additional implementation correction required = false
owner/test modification in this phase = forbidden and not performed
fixed test content authority = false
Git execution owner authority = false
```

This pass authorizes only the later standalone corrected-implementation anchor
topology. It does not itself freeze source/tests or authorize frozen test reads,
execution-owner work, or G12.

## Goal, hypothesis, and scope

Goal:

```text
independently verify the committed G11AI owner/test correction against every
G11AH counterexample and confirm that the repair introduces no conflicting
stage, scope, projection, sanitation, API, or privacy behavior
```

Hypothesis:

```text
recursive exact-key projection, complete enclosing-header scanning,
seam-local sanitation sentinels, and one generic AST-list boundary close all
four findings without weakening the previously passing pure-owner contract
```

Permitted reads were limited to the two committed Python files at G11AI, the
committed G11AI/G11AH and normative research documents, and exact Git metadata.
No other existing project source/test, frozen test blob, fixture, artifact,
fixed input, receipt/result/failure target, manifest/development input, Trellis
context/specification, or spent-role material was read.

## Committed identity, lineage, and ownership

```text
G11AG initial implementation commit = 100058d28e72f335f98cce0e93fc82f5b1c5b015

G11AH failed independent-check commit = db00c898a2d4574c8dbfe4d2f1ee4b23be682404
G11AH parent = 100058d28e72f335f98cce0e93fc82f5b1c5b015
G11AH document Git blob = 0094831ce580080875e90b578d9c06e02672cb7c

G11AI corrected implementation commit = 53c55829fec90f3ab9b0d1c8a33ed292d87a4970
G11AI parent = db00c898a2d4574c8dbfe4d2f1ee4b23be682404
corrected owner source Git blob = 6c45ecdd4943ba0716407fee638508234e25d2f4
corrected focused test Git blob = f8558c7872a19ca004991267e3ba82fb0da3ee29
G11AI implementation record Git blob = 44f9bbc70e821ff9a5ef2daa0c8276758f53f9fe
```

G11AI changes exactly:

```text
M qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
M tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
A .trellis/tasks/07-20-language-mechanics-v3/research/
    phase-17g11ai-v4-development-frozen-test-provenance-pure-extractor-corrected-implementation.md
```

The direct G11AG-to-G11AH-to-G11AI lineage, expected parent, changed-path set,
and all three corrected blobs pass.

## Authorized focused command and result

The only executed command was exactly:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

Observed independent result:

```text
........................................................................ [ 52%]
................................................................         [100%]
136 passed in 0.46s
exit code = 0
```

No broad pytest, compile command, coverage tool, or other executable check was
run.

## Finding 1 closure: recursive exact composite dict keys

The corrected `_schema_projection` carries exact key position through every
descendant only when the key is a recursively hashable tuple. Scalar leaves of
that tuple retain their complete tagged values. Nested tuple descendants keep
the same exact-key context.

The repair is correctly narrow:

- direct scalar keys remain exact;
- tuple and nested-tuple key descendants remain exact;
- finite float keys retain canonical lowercase `value_hex`, including
  `-0x0.0p+0` for negative signed zero;
- non-key tuple/list/set/mapping values still recurse with schema-only scalar-
  type descriptors;
- unhashable list/dict/set key forms remain rejected before projection;
- type and key-order records replay successfully against the projected public
  result.

The new full-success regression places a nested tuple key containing int,
string, nested tuple, and `-0.0` in a nested aggregate section. It also places
raw sentinels in non-key tuple/list/set values and proves:

```text
root terminal = passed
composite key values/topology = exact
negative zero key = exact canonical hex
non-key raw sentinels = absent
non-key scalar descriptors = schema-only
public validator replay = pass
```

No recursive key-position reset or privacy widening remains. G11AH finding 1
is closed.

## Finding 2 closure: enclosing function/class header expressions

The corrected Stage-5A scan now explicitly traverses in the enclosing retained
scope:

- function/async-function decorators;
- positional and keyword defaults;
- positional-only, ordinary, vararg, keyword-only, and kwarg annotations;
- function return annotations;
- function/class type parameters when present in the interpreter AST;
- class decorators, bases, and keyword values.

The definition name still binds the enclosing scope, while parameters and body
statements retain their child function/class scope ownership. Header scanning
uses the existing expression-local ancestry rule: an ordinary false-context
`NamedExpr` target becomes a retained full-scope competitor, whereas a target
under lambda/comprehension/generator ancestry remains excluded.

Full-scope competition remains order-independent for reassignment facts:
ordinary header targets before or after the consuming assertion invalidate an
otherwise unique import. The AST traversal order stays deterministic without
line/column precedence.

The expanded tests cover function decorator/default/keyword-default/all
annotation forms/return, async default, class decorator/base/keyword, a later
function-header target, and expression-local exclusions nested in function and
class headers. They independently prove both positive competition and sibling
import preservation. G11AH finding 2 is closed.

## Finding 3 closure: normal sanitation versus escaping seam exception

Expected Stage-5 candidate sanitation is now caught inside
`_collect_and_sanitize_candidate_graph` and represented by a normal `None`
return. Expected Stage-9 public validation is caught inside the exact
`_sanitize_public_result` seam and likewise represented by a normal `None`
return. The public stage maps only those normal sentinel returns to minimal
`sanitization`.

The outer public boundary no longer has stage-sensitive
`_SanitizationError` handling. Every exception that escapes an exact seam is
caught by the generic exception boundary and becomes minimal `internal`,
including the owner's own private sanitation exception.

The expanded hostile oracle separately proves:

```text
normal bound Stage-5 limit rejection -> sanitization
normal malformed Stage-9 public payload -> sanitization
escaping _SanitizationError from collection seam -> internal
escaping _SanitizationError from build seam -> internal
escaping _SanitizationError from sanitation seam -> internal
```

Metadata timing and five fresh `not_evaluated` placeholders remain exact. The
normal-return sentinel does not widen the public schema or add a new seam.
G11AH finding 3 is closed.

## Finding 4 closure: every traversed AST list field is bounded

The candidate limiter now checks `len(value) <= 2048` for every Python list
encountered through recursive AST field traversal before visiting its children.
This generic position covers literal and non-literal expression lists,
including intermediate AST records, without adding a whole-module AST limit.

The existing exact literal checks remain compatible. Operator/context records
still do not create semantic states, while their containing lists remain
structurally bounded.

Independent boundary coverage exercises at exactly 2048 and 2049 items:

```text
Call.args
Call.keywords
BoolOp.values
Compare operators/comparators
ListComp generator clauses
ListComp guard lists
GeneratorExp generator clauses
GeneratorExp guard lists
```

At 2048, every source reaches its retained semantic classification. At 2049,
every source returns minimal pre-classification `sanitization` with all groups
`not_evaluated`. Because the implementation applies one generic list-field
check, eligible whole-side assignment RHSs and other traversed AST list fields
share the same boundary. G11AH finding 4 is closed.

## Retained implementation audit

No material regression was found in the previously passing surfaces:

- exactly two first executable owner imports (`ast`, `math`), no
  `ImportFrom`, one-item `__all__`, and positional-only API;
- metadata exactness/subclass rejection, evaluator-before-publisher parse, and
  early result timing;
- ten seams, root/path admission, import/star competition, expression-local
  Name/NamedExpr rules, one-hop Name behavior, and no nested substitution;
- exhaustive expression classification, finite-float/unary rules, exact typed
  dict/set equality, duplicate dict conflict, recursive hashability, and set
  ordering;
- coverage, first-group precedence, shared `schedules`, authority roles,
  category order, and empty failure payloads;
- tagged literals/paths, canonical float hex, exact/schema-only projections,
  public schema replay, leakage limits, zero/false maps, and privacy boundary;
- focused-test import boundary, invented inline bytes, and absence of fixed-
  fixture or self-fulfilling implementation shortcuts for the corrected cases.

The added tests vary inputs across the corrected mechanisms rather than merely
asserting private helper return shapes.

## Privacy, observability, and rollback

This record contains only exact committed identities, abstract invented AST
families, authorized command output, and bounded check results. It contains no
frozen blob content, artifact/fixed-input value, other existing project
source/test content, fixture text, runtime record, receipt/result, chat/private
identifier, prompt, secret, search evidence, or model output.

Observed G11AJ operations:

```text
corrected owner source reads = committed G11AI file only
corrected focused test reads = committed G11AI file only
committed research-document reads = G11AH/G11AI and normative records only
exact Git commit/parent/path/blob/ancestry checks = performed
focused pytest commands = 1
focused pytest result = 136 passed in 0.46s
other existing source/test reads = 0 / 0
frozen/superseded test blob reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development operations = 0 / 0
Trellis context/spec reads or changes = 0 / 0
broad pytest/compile/coverage = 0 / 0 / 0
owner/test changes = 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AJ only. The corrected owner/test
remain exactly the committed G11AI blobs. The pre-correction rollback boundary
is committed G11AH; the implementation-authority ancestry remains rooted in
G11AF.

## Checks, decision, and next gate

```text
G11AG -> G11AH -> G11AI lineage = pass
G11AI parent/path/blob ownership = pass
authorized focused command = pass, 136 tests
composite and nested tuple dict-key projection = pass
negative signed-zero key retention = pass
non-key value schema-only projection = pass
function/async/class header-expression scan = pass
expression-local header exclusion = pass
later full-scope header competition = pass
normal Stage-5/Stage-9 sanitation = pass
escaping private sanitation seam exception -> internal = pass
all traversed AST list fields use generic boundary = pass
2048 accept / 2049 reject matrix = pass
retained API/stage/literal/coverage/projection/privacy contracts = pass
fixture-specific or self-fulfilling corrected oracle = not found
additional correction required = false
G11AI independent corrected-implementation decision = pass
```

Next gate:

```text
authorized = commit G11AJ, then create one separate corrected-implementation anchor
anchor must bind exact G11AI/G11AJ commits and owner/test/document blobs
not yet authorized = source/test freeze, fixed test reads, Git execution owner
forbidden before later gates = other existing source/tests, frozen blobs,
                               artifacts, fixed inputs, Trellis context/spec,
                               broad pytest, protocol redraft, and G12
```
