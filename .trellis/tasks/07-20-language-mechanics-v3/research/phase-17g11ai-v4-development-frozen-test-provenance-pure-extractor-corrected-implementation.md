# Phase-17G11AI V4 development frozen-test provenance pure-extractor corrected implementation

## Decision and corrected status

This standalone implementation correction addresses all four material findings
from committed G11AH. The corrected fresh pure owner and its expanded invented-
only focused suite pass the only authorized command.

```text
G11AH findings addressed = 4 / 4
corrected focused pytest = pass
fixed test content authority = false
Git execution owner authority = false
staging/commit = 0 / 0
```

This phase does not relabel G11AG as independently passing. G11AG remains the
retained first implementation, G11AH remains the retained failed check, and the
current worktree correction requires a new independent implementation recheck.

## Goal, hypothesis, and scope

Goal:

```text
repair composite-key schema projection, enclosing function/class header
collection, sanitation exception precedence, and exhaustive AST list-field
limits without weakening any passing G11AG contract
```

Hypothesis:

```text
recursive key-position propagation, complete enclosing-header traversal,
seam-local sanitation sentinels, and uniform admitted-AST list limits close the
four counterexamples while preserving the existing API, capability, stage,
classification, privacy, and projection boundaries
```

Changed paths in this phase are exactly:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ai-v4-development-frozen-test-provenance-pure-extractor-corrected-implementation.md
```

No other project file was read or modified.

## Committed baseline and failed-check identities

```text
G11AG implementation commit = 100058d28e72f335f98cce0e93fc82f5b1c5b015
G11AG parent = 5fcdb64aef80292a0f846fa4d1b893666011d34a
G11AG owner source Git blob = d50eecdd6c8b31acb70d1a1c6c67a62fd0d30845
G11AG focused test Git blob = 82fcc4cafa475e62401453eb1bca0dff1de488d9
G11AG implementation record Git blob = 87a476d8c17e60ca5167e4df1f503f9a233dd49c

G11AH failed independent-check commit = db00c898a2d4574c8dbfe4d2f1ee4b23be682404
G11AH parent = 100058d28e72f335f98cce0e93fc82f5b1c5b015
G11AH document Git blob = 0094831ce580080875e90b578d9c06e02672cb7c
G11AH changed paths = exactly one added independent-check record
```

G11AH reported a green 100-test suite but failed the implementation because
the four counterexamples below were absent from that oracle.

## Finding 1 correction: recursive composite dict-key projection

### Root cause

`_schema_projection` retained a direct scalar dict key but reset
`key_position=False` when descending into a sequence. A recursively hashable
tuple key therefore lost exact scalar descendants, became a schema-only tuple,
and was rejected by validator replay.

### Correction

Sequence projection now propagates key position through every descendant when
the sequence is a tuple used as a dict key. Nested tuple descendants inherit the
same exact-key context. Scalar key descendants retain exact None/bool/int/
finite-float/str tags and values, including signed-zero `value_hex`.

Tuple/list/set values outside dict-key position continue to recurse with
`key_position=False` and replace non-key scalar leaves with exact
`scalar_type` descriptors. Dict mapping values remain schema-only; only mapping
keys and their recursively hashable tuple descendants are exact.

### Added oracle

The new complete all-five-group regression uses a nested aggregate dict whose
first key is an invented composite tuple containing:

```text
exact int key descendant
nested tuple key descendant
exact string key descendant
exact negative signed-zero float key descendant
```

The same record contains non-key tuple, list, and set leaf sentinels. The test
proves success, exact tagged key topology/values, `-0x0.0p+0`, validator replay,
and absence of every raw non-key sentinel from the public projection.

## Finding 2 correction: enclosing FunctionDef/ClassDef header traversal

### Root cause

The specialized function/async-function/class statement branches recorded the
definition and child scope but skipped expressions evaluated in the enclosing
retained scope. Ordinary false-context `NamedExpr` targets in those expressions
therefore failed to compete with imports and assignments.

### Correction

Function and async-function definitions now scan in the enclosing scope:

```text
all decorators
all positional defaults
all keyword defaults
every positional-only/ordinary/vararg/keyword-only/kwarg annotation
return annotation
type_params when present in the parsed AST
```

Class definitions now scan in the enclosing scope:

```text
all decorators
all base expressions
all keyword values
type_params when present in the parsed AST
```

Scanning occurs before child-body scope traversal. It uses the retained shared
expression-local ancestor logic, so NamedExpr targets inside nested Lambda/
ListComp/SetComp/DictComp/GeneratorExp subtrees remain excluded. Ordinary
header-expression targets remain complete full-scope competitors whether they
occur before or after the consuming assertion.

### Added oracle

Invented regressions cover function decorator, positional default, keyword
default, positional-only annotation, ordinary annotation, vararg annotation,
keyword-only annotation, kwarg annotation, return annotation, async-function
default, class decorator, class base, and class keyword value. They also cover
a later function header target and function/class header expressions whose
NamedExpr is nested inside an expression-local lambda/comprehension sibling.

The tests prove ordinary targets force `runtime_dependent`, later targets still
compete under the full-scope scan, and local targets leave a unique import
`source_referenced`.

## Finding 3 correction: normal sanitation versus escaping seam exception

### Root cause

The public outer boundary caught `_SanitizationError` by stage number. A seam
patched to throw the owner's private sanitation exception was therefore
indistinguishable from a normal Stage-5 or Stage-9 validation rejection.

### Correction

`_collect_and_sanitize_candidate_graph` now catches its expected internal
candidate-limit `_SanitizationError` and returns an explicit `None` sanitation
sentinel. The public stage recognizes only that normal return as minimal
sanitation.

Public validation was split into an internal check function and the exact
`_sanitize_public_result` seam. The seam catches expected validator
`_SanitizationError` and returns `None`; the public stage maps that normal
return to minimal sanitation.

The outer public exception boundary no longer contains any stage-sensitive
private sanitation exception branch. Every exception escaping a seam,
including `owner._SanitizationError`, is handled by the single generic private-
exception boundary and returns minimal `internal`. A private exception thrown
from `_build_public_result` is likewise internal.

### Added oracle

Separate hostile tests patch each of these exact seams to throw the owner's
private sanitation exception:

```text
_collect_and_sanitize_candidate_graph
_build_public_result
_sanitize_public_result
```

All three must return minimal internal with validated metadata and five
`not_evaluated` placeholders. Existing and retained controls separately prove
that a real bound Stage-5 graph-limit rejection and a normal malformed Stage-9
pending payload still return minimal sanitation.

## Finding 4 correction: uniform per-container AST list-field limit

### Root cause

The candidate limiter applied the 2048-item boundary only to Tuple/List/Set
`elts` and Dict `keys`. Other admitted exhaustive-expression list fields were
traversed but not length checked.

### Correction

Every AST list field reached while recursively traversing an admitted expected
expression or eligible whole-side Name RHS now receives the same exact
`len <= 2048` check before its children are visited. This includes literal and
non-literal families without adding a whole-module AST limit.

Operator/context records remain excluded from semantic state recursion. Their
containing list field, such as `Compare.ops`, is still bounded structurally,
while the operator records themselves do not create expression states or node
values.

### Added oracle

The focused matrix constructs each family at both boundaries:

```text
Call.args
Call.keywords
BoolOp.values
Compare comparators and ops
ListComp generators
ListComp guard/ifs
GeneratorExp generators
GeneratorExp guard/ifs
```

At exactly 2048 items, each source parses and reaches its frozen semantic
classification (`runtime_dependent` or `derived`). At 2049, each returns
minimal pre-classification sanitation with five `not_evaluated` placeholders.

## Retained implementation contracts

The correction does not change:

- the two exact first executable owner imports (`ast`, then `math`), one-item
  `__all__`, or positional-only public API;
- metadata schema/identity, evaluator-before-publisher strict parse order, or
  exact early failures;
- the ten public patch seams or stage ordering;
- root discriminator binding, canonical locator inventory, wrong/unbound path
  ignore behavior, assignment-is-binding-only, or one-hop whole-side Name rule;
- exhaustive expression classifications, nested Name no-substitution, import
  header projection, recursive precedence, coverage, merge, shared schedules,
  authority, or first-group terminal selection;
- tagged literal/path schemas, exact/schematic group projections, zero/false
  maps, empty failure contract maps, privacy limits, or downstream separation;
- the exact focused-test import boundary and invented-inline-bytes-only policy.

## Focused command, count, and result

The only executed test command was:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

Correction result:

```text
136 passed in 0.45s
exit code = 0
```

The committed G11AG suite contained 100 collected cases. G11AI adds 36
collected regression cases across composite keys, function/class header
families, private sanitation throws, and 2048/2049 exhaustive list-field
boundaries.

No broad pytest, py_compile, coverage, fixture regression, publisher,
evaluator, study, artifact, or other project test was run.

## Privacy and forbidden-access accounting

Only the committed G11AG owner/test, committed research documents, Git
metadata, and the two corrected worktree files were read. This record contains
only protocol identities, abstract invented AST shapes, fixed findings, counts,
and results.

```text
other existing project source reads = 0
other existing project test reads = 0
worktree/frozen authorized test reads = 0 / 0
superseded/adjacent test blob reads = 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
network/model/QQ operations = 0 / 0 / 0
owner process/subprocess calls = 0 / 0
authorized focused pytest runner invocations = 3
broad pytest/compile/coverage = 0 / 0 / 0
staging/commit = 0 / 0
```

No frozen content, artifact value, runtime record, chat/private identifier,
prompt, secret, search evidence, or model output appears in the implementation,
test, or this record.

## Rollback, limitations, and next gate

Before a correction commit, rollback is restoration of the two G11AG committed
Python blobs and deletion of this G11AI candidate record. The exact retained
pre-correction boundary is:

```text
db00c898a2d4574c8dbfe4d2f1ee4b23be682404
```

The green correction remains invented-only implementation evidence. It does not
prove fixed-test completeness and does not authorize an implementation anchor,
source/test freeze, Git execution owner, fixed-test preflight/read, supplement,
protocol redraft, or G12.

The sole next gate after a future correction commit is a new independent
implementation and focused-test recheck using only the corrected two files,
committed research documents, and Git metadata.

```text
next phase = independent corrected-implementation recheck
fixed test content authority = false
Git execution owner authority = false
implementation anchor/freeze authority = false pending passing recheck
```
