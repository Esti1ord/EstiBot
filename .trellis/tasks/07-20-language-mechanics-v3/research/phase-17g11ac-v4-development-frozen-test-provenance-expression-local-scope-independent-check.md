# Phase-17G11AC V4 development frozen-test provenance expression-local-scope independent check

## Independent-check decision

Committed Phase-17G11AB fails this documentation-only independent check. It
closes G11AA's lambda-parameter and comprehension/generator-target ownership
ambiguity, but it simultaneously retains every `NamedExpr` target as an outer
competition header and prohibits any expression-local target from leaking to a
sibling. A `NamedExpr` inside the frozen expression-local subtree therefore has
two incompatible owners.

```text
G11AB independent-check decision = fail closed
G11AA expression-local-scope finding fully closed = false
G11AB modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AB gives every binding header and
Name under lambda/comprehension/generator subtrees one exact local-versus-
retained-scope owner, with deterministic context entry, exit, and sibling
isolation
```

Hypothesis:

```text
G11AB is sufficient only if every target family inside expression-local
runtime context is either explicitly excluded from outer competition or
explicitly retained there without contradicting the no-leakage guarantee
```

Scope was limited to committed G11Z, G11AA, and G11AB research documents,
retained G11N/G11P/G11R/G11U/G11X clauses referenced by them, and exact Git
commit, parent, changed-path, document-blob, and ancestry metadata. No source,
test, frozen blob, artifact, fixed input, Trellis context, code import, compile,
execution, or pytest access occurred.

## Committed identity and ownership evidence

```text
G11Z import-header correction commit = f6984f721f0a1b313635d349ea7b7cbc26654275
G11Z document Git blob = 73c93683d7912f52cfc01f3cb2d79ac73c3001cc

G11AA failed check commit = 275f54748989626d32759b0883a52aa87a9dd6f7
G11AA document Git blob = 6dc84b469702a138ca2b1d811490f85095349709

G11AB expression-local correction commit = ce8d77c68f01205b99571ec580421eebf7633aa4
G11AB parent = 275f54748989626d32759b0883a52aa87a9dd6f7
G11AB document Git blob = ea41844efe1cc78332a5773fafe2ec9ea7a9502b
G11AB changed paths = exactly one added expression-local-scope correction document

G11Z -> G11AA -> G11AB direct lineage = pass
```

G11AB is correctly isolated after G11AA and modifies no earlier record. G11AC
does not prewrite its own future commit or document blob.

## Areas that pass

### Retained-scope ownership outside the finding

Function and async-function parameters bind only their body scopes. Definition
names bind only the enclosing retained scope. Class names bind the enclosing
scope, while class-body imports and headers are independently scanned.
Decorators, defaults, annotations, bases, and keywords do not become function-
or class-body headers.

Lambda parameters and every target of `ListComp`, `SetComp`, `DictComp`, and
`GeneratorExp` are explicitly excluded from the enclosing retained competition
table. Outer assignment targets whose RHS contains those expressions remain
ordinary outer assignment headers.

### Expression-local context and Name behavior

Entering an exact `Lambda`, `ListComp`, `SetComp`, `DictComp`, or
`GeneratorExp` activates `expression_local_runtime` for the entire AST subtree,
including lambda defaults/body and every comprehension iterable, target, guard,
element, key, and value position.

Every Name under the context is terminal `runtime_dependent`, independent of
`Load`/`Store`, spelling, binding, position, or repetition. It invokes neither
the import-header function nor assignment-RHS traversal and supplies no value,
hash/equality fact, merge claim, or provenance category.

Non-Name descendants remain deterministically traversed, and conflict outranks
runtime, which outranks source and derived. Context inheritance and restoration
are explicit for nested subtrees and ordinary siblings.

### Three entry paths and retained outer rules

The same context applies to a direct expected lambda/comprehension/generator
root, one nested under another direct expression, and one inside a whole-side
Name's one-hop assignment RHS. Whole-side complete ordinary literals remain the
only positive name-provenance case.

Outside expression-local subtrees, G11Z's per-alias import projection, exact
three-state header function, order/branch/star rules, no-value behavior, API,
metadata, sanitation, projection, privacy, and anchor gate remain intact.

## Material finding: `NamedExpr` targets are both retained competitors and non-leaking local targets

G11AB's corrected full-scope table retains without qualification:

```text
Assign, AnnAssign, AugAssign, or NamedExpr target N
```

It says the competition status of `NamedExpr` is unchanged and excludes only
lambda parameters and comprehension/generator targets. Therefore a Stage-5A
implementation may project a `NamedExpr` target found anywhere below a lambda
or comprehension into the enclosing module/function/class header table.

The context-exit contract separately states:

```text
No target, parameter, star fact, runtime state, or context flag leaks into a sibling.
```

The import-preservation section also says expression-local bindings cannot
change the exact import result for a Name outside their subtree. These clauses
cannot both hold for this abstract shape:

```text
import N
an unrelated expression-local subtree contains (N := one_literal)
assert bound_root[canonical_locator] == [N]
```

Two implementations remain possible:

```text
implementation A: retained NamedExpr competition
  Stage 5A records the NamedExpr target N in the enclosing retained scope
  the exact import has a competitor
  sibling expected Name -> runtime_dependent

implementation B: expression-local no-leakage
  the NamedExpr target remains inside the expression-local subtree
  it creates no enclosing header
  sibling expected Name -> source_referenced
```

The difference is not limited to Python fidelity. G11AB deliberately avoids
Python-precise lambda/default/comprehension environments, but it does not state
which conservative rule supersedes retained `NamedExpr` competition.

The contradiction occurs in lambda bodies/defaults and every comprehension or
generator position. Python itself gives assignment expressions different
owners in lambda bodies and comprehensions, so `retained status unchanged`
cannot supply one implied answer without the precise model G11AB rejects.

This is material because the leaked header changes
`exact_import_source` to `import_ambiguous_runtime` at whole-side, binding-RHS,
and direct nested Name call sites outside the subtree. It can change group and
root terminal classification.

## Required correction

A new standalone correction must freeze `NamedExpr` ownership relative to the
expression-local context. The mechanically narrow model consistent with
G11AB's conservative whole-subtree rule is:

```text
NamedExpr target under any expression_local_runtime=true ancestor:
  project no retained-scope binding header
  remain a terminal runtime Name inside the subtree
  do not affect any sibling or later assertion outside the subtree

NamedExpr target outside every expression-local subtree:
  retain the ordinary same-scope competition rule
```

The exclusion must apply regardless of lambda default/body position,
comprehension iterable/target/guard/element/key/value position, nesting depth,
occurrence order, or whether Python would assign the value to an enclosing
scope. This preserves the explicitly chosen non-Python-precise model.

If outer Python-style NamedExpr binding is retained for any position instead,
the correction must remove the blanket no-target-leakage claim and freeze exact
field-position ownership for lambda and every comprehension form. That larger
model cannot be inferred.

The invented oracle must cover:

- `NamedExpr` in lambda positional/keyword defaults and body;
- `NamedExpr` in outermost/later comprehension iterables, target-dependent
  guards, elements, dict keys/values, and generator elements;
- nested expression-local contexts containing the same target spelling;
- an exact outer import before and after unrelated local `NamedExpr` targets;
- a `NamedExpr` outside expression-local context as the positive retained
  competition control;
- sibling context restoration at all three classifier entry paths.

## Other targeted checks

The following did not produce separate findings:

- lambda parameters and comprehension `Store` targets do not enter outer
  competition;
- function/async parameters and function/class definition-name ownership are
  explicit;
- every Name position inside expression-local subtrees maps to runtime without
  import/RHS/value/category behavior;
- lambda defaults and bodies deliberately share one conservative context;
- context exits restore ordinary sibling import classification;
- nested contexts inherit runtime and restore at each return;
- class-body and function-body retained scopes remain isolated;
- non-Name traversal and conflict-before-runtime precedence are unchanged;
- direct-root, direct-nested, and whole-side-RHS entry paths use the same
  context;
- metadata, privacy, projection, sanitation, and implementation gates remain
  intact.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract AST scope
and target shapes, fixed classifications, and zero-access claims. It contains
no source/test content, frozen bytes, artifact/fixed-input value, runtime
literal, metric/sample row, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11AC operations:

```text
committed G11Z/G11AA/G11AB and retained document reads = documentation only
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11AB changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AC only. The authoritative
boundary remains committed G11AB with implementation authority false.

## Checks, decision, and next gate

```text
G11Z/G11AA/G11AB commit/parent/blob/one-path ownership = pass
G11Z -> G11AA -> G11AB direct ancestry = pass
lambda parameter/comprehension target outer exclusion = pass
function/async/class binding ownership = pass
expression-local full-subtree Name runtime rule = pass
no import/RHS/value/category behavior inside context = pass
non-Name traversal and conflict precedence = pass
context exit and ordinary sibling isolation = pass except NamedExpr target
NamedExpr target ownership under expression-local context = fail, contradictory
three classifier-entry paths = pass except leaked NamedExpr competition
outside import/header/API/metadata/privacy/projection retention = pass
G11AB independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access expression-local NamedExpr correction
required afterward = independent check and separate correction anchor
not authorized = pure-owner source/test implementation, focused pytest, Git execution owner
forbidden = existing/frozen test reads, source, artifacts, fixed inputs,
            Trellis context, protocol implementation, and G12
```
