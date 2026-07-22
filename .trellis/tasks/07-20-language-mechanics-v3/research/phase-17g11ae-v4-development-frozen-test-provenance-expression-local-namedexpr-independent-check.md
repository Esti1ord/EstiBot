# Phase-17G11AE V4 development frozen-test provenance expression-local NamedExpr independent check

## Independent-check decision

Committed Phase-17G11AD passes this documentation-only independent check. Its
shared expression-local ancestor flag uniquely separates ordinary outer
`NamedExpr` competition from excluded local targets while preserving target
classification, value traversal, recursive precedence, context restoration,
and all retained import/provenance boundaries.

```text
G11AD independent-check decision = pass
G11AC expression-local NamedExpr finding = fully closed
additional clarification required = false
G11AD modification in this phase = forbidden and not performed
pure owner implementation authority = false pending separate anchor
invented focused test authority = false pending separate anchor
fixed test content authority = false
```

This pass authorizes only the next standalone anchor document. It does not
itself authorize source/test implementation, frozen blob access, execution, or
pytest.

## Goal, hypothesis, and scope

Goal:

```text
independently verify that committed G11AD gives every NamedExpr target and
value below or outside expression-local subtrees one exact header,
classification, traversal, context, provenance, and competition outcome
```

Hypothesis:

```text
one ancestor-derived flag shared by Stage-5A and recursive classification is
sufficient when false-context targets retain competition and true-context
targets are excluded without skipping target/value classification
```

Scope was limited to committed G11AB, G11AC, and G11AD research documents,
retained G11Z/G11U/G11R/G11P clauses incorporated by them, and exact Git
commit, parent, changed-path, document-blob, and ancestry metadata. No source,
test, frozen blob, artifact, fixed input, Trellis context, code import, compile,
execution, or pytest access occurred.

## Committed identity and ownership evidence

```text
G11AB expression-local correction commit = ce8d77c68f01205b99571ec580421eebf7633aa4
G11AB document Git blob = ea41844efe1cc78332a5773fafe2ec9ea7a9502b

G11AC failed check commit = 2e51ff6a3a4ef0d82c79620d1e4e33a49cfd17c3
G11AC document Git blob = 8157c702c172f211f00c3c7692d0e74d1c17f796

G11AD NamedExpr correction commit = e974f8795633bbbdca57c0e59aff04d1cf6421d0
G11AD parent = 2e51ff6a3a4ef0d82c79620d1e4e33a49cfd17c3
G11AD document Git blob = 8787b58106d6f3b2e32e2881643307fa65911bda
G11AD changed paths = exactly one added NamedExpr correction document

G11AB -> G11AC -> G11AD direct lineage = pass
```

G11AD is correctly isolated after the failed check and changes no earlier
record. G11AE intentionally does not prewrite its own future commit or blob.

## Shared ancestor flag

Stage-5A header collection and recursive expected-expression classification
derive the same private boolean from exact AST ancestry:

```text
inside_expression_local_subtree = false | true
```

Entering exact `Lambda`, `ListComp`, `SetComp`, `DictComp`, or `GeneratorExp`
sets the flag true for the whole subtree, including lambda defaults/body and
all comprehension iterable, target, guard, element, key, and value positions.
Nested entries remain true. Returning restores the exact parent state before a
sibling is visited.

The flag is not a public field, scope identity, value, shadow environment,
header record, or provenance category. Header projection and recursive Name
classification therefore cannot observe different local boundaries.

## False-context outer behavior

When a `NamedExpr` target has no expression-local ancestor, Stage 5A projects
one ordinary retained-scope binding header. It participates in the complete
earlier/later competition scan and retained any-reassignment rule.

This remains exact when:

- the target occurs before or after the consuming assertion;
- the value is an ordinary expression;
- the value is or contains a lambda/comprehension/generator subtree;
- a later sibling local subtree contains the same spelling;
- the outer target and a retained import/assignment compete.

Only descendants inside an entered value subtree switch to true context. The
outer target itself is not retroactively excluded. This retains G11Z's ordinary
`NamedExpr` competition outside the correction boundary.

## True-context local behavior

Every `NamedExpr` target with any expression-local ancestor projects no module,
function, async-function, or class retained-scope header. Exclusion is
independent of target spelling, order, nesting depth, Python assignment-
expression semantics, import state, branch feasibility, or exact subtree
position.

The exclusion is complete across lambda defaults/body and every
comprehension/generator iterable, target-dependent expression, guard, element,
key, value, and nested local subtree.

An excluded target cannot:

- compete with an outer import or assignment;
- create `import_ambiguous_runtime`;
- affect a sibling or later assertion;
- leak a target/header fact when context exits;
- introduce a value, hash/equality fact, merge claim, or category.

This closes G11AC's retained-competitor versus no-leakage contradiction.

## Target classification and value traversal

Header exclusion does not remove the `NamedExpr` node from recursive
classification. Under true context:

- the target Name is visited and is terminal `runtime_dependent`;
- it invokes no import-header function or assignment-RHS traversal;
- the complete value subtree is recursively visited under true context;
- every value Name is terminal runtime;
- every non-Name descendant retains deterministic AST field traversal;
- normal Stage-5 sanitation still observes the admitted candidate graph.

The retained recursive precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
```

Thus local runtime controls unless a conflicting fully literal descendant in
the value wins. Source or derived descendants cannot reduce runtime. Target
exclusion never suppresses value sanitation, classification, or a higher
conflict.

## Context restoration and sibling isolation

The correction is ancestor-derived rather than a global mutable scope marker.
After leaving one local subtree:

- an outer sibling `NamedExpr` target resumes ordinary projection;
- an outer sibling Name resumes G11Z's three-state import-header function;
- an excluded target is never added retroactively;
- nested true contexts restore true to their local parent and false only after
  the outermost local subtree exits;
- occurrence order does not turn a local target into an outer competitor.

The same identifier can therefore appear repeatedly in nested local targets
without contaminating an otherwise unique outer import.

## Three entry paths, coverage, and provenance

The same flag and split apply through all required entry paths:

```text
direct expected lambda/comprehension/generator root
expression-local subtree nested under another direct non-Name expression
expression-local subtree inside a whole-side Name's one-hop assignment RHS
```

For the first two, the direct carrier retains only `literal_assertion` unless
a conflicting descendant controls classification. For the whole-side invalid
Name, no category is added. The ordinary complete whole-side literal Name
remains the positive `same_blob_literal_name` case.

Local `NamedExpr` ownership does not alter occurrence coverage. It supplies no
normalized claim and cannot enter same-blob/cross-blob equality or merge. An
ordinary false-context target may still affect a separate assertion through
the retained full-scope competition rule.

## Targeted hostile-oracle audit

The G11AD invented-only matrix is mechanically implementable and covers:

- all lambda default/body and comprehension/generator positions;
- before/after order and repeated/import-matching target spelling;
- outer target with local value and local target with outer-looking value;
- nested local targets, exit restoration, and outer sibling positive controls;
- target runtime classification and complete value traversal;
- zero local import-header/RHS/value/hash/equality/category behavior;
- duplicate exact literal dict-key conflict outranking local runtime;
- all three classifier entry paths and provenance controls.

No test requires Python-precise assignment-expression ownership, runtime module
inspection, source/test fixture knowledge, or a second assignment hop.

## Retained-contract compatibility

No material conflict was found with:

- G11AB exclusion of lambda parameters and comprehension/generator targets
  from enclosing retained competition;
- G11Z per-alias import projection, direct/order/branch/star eligibility,
  full-scope competition outside exclusions, and three-state Name mapping;
- G11U exhaustive expression classifier and recursive precedence;
- G11R Stage-5 root/path admission and sanitation-before-classification;
- G11P exact two owner imports, ten-stage machine, positional-only API,
  metadata/result schemas, minimal results, privacy projection, and zero/false
  maps;
- retained 27/26 locator inventory, shared `schedules`, merge, downstream
  execution-owner separation, and false fixed-content authority.

The correction changes no public field, terminal code, literal grammar,
locator, projection, metadata identity, fixed blob identity, or final-evidence
requirement.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract AST context
and header rules, fixed classifications, and zero-access claims. It contains no
source/test content, frozen blob bytes, artifact/fixed-input value, runtime
literal, metric/sample row, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11AE operations:

```text
committed G11AB/G11AC/G11AD and retained document reads = documentation only
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11AD changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AE only. The authoritative
boundary remains committed G11AD with implementation authority false pending
the separate anchor.

## Checks, decision, and next gate

```text
G11AB/G11AC/G11AD commit/parent/blob/one-path ownership = pass
G11AB -> G11AC -> G11AD direct ancestry = pass
shared Stage-5A/classifier ancestor flag = pass
false-context ordinary NamedExpr competition = pass
true-context local target header exclusion = pass
target runtime and no header/RHS/value/category = pass
complete value traversal and sanitation retention = pass
conflict-before-runtime recursive precedence = pass
all local positions/nesting/order = pass
context exit and sibling isolation = pass
outer target plus local value = pass
local target plus outer-looking value = pass
three entry paths, coverage, and provenance = pass
retained import/stage/API/metadata/privacy/projection contracts = pass
additional clarification required = false
G11AD independent-check decision = pass
```

Next gate:

```text
authorized = commit G11AE, then create one separate G11AF correction anchor
G11AF must bind exact G11AD/G11AE commits and document blobs
not yet authorized = pure-owner source/test implementation or focused pytest
forbidden before anchor = existing/frozen test reads, source, artifacts, fixed
                          inputs, Trellis context, Git execution owner, and G12
```
