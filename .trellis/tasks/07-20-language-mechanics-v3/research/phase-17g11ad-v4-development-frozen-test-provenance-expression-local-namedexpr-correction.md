# Phase-17G11AD V4 development frozen-test provenance expression-local NamedExpr correction

## Candidate status and correction boundary

This standalone pre-access correction closes only the expression-local
`NamedExpr` finding in committed Phase-17G11AC. It retains every G11AB clause
that G11AC passed, including expression-local Name runtime behavior, import
header projection, sibling isolation, and conflict precedence.

```text
G11AB expression-local-scope correction = retained as committed evidence
G11AC independent-check failure = retained
G11AD state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

G11AD changes research documentation only. It does not read or modify source,
tests, frozen blobs, artifacts, fixed inputs, Trellis context, runtime data, or
an earlier research record. It performs no code import, compile, execution,
pytest, staging, or commit operation.

## Goal, hypothesis, and scope

Goal:

```text
make NamedExpr header projection obey the same expression-local ancestor
boundary as recursive Name classification, without changing ordinary outer
NamedExpr competition
```

Hypothesis:

```text
one shared ancestor flag for Stage-5A header collection and recursive
classification contains local NamedExpr state while preserving all outer
retained-scope reassignment facts
```

Scope is limited to committed G11AB/G11AC research documents and their exact Git
commit, parent, changed-path, and document-blob metadata. No source/test/fixed
content or runtime behavior is consulted.

## Exact committed inputs and lineage

```text
G11AB expression-local-scope correction commit = ce8d77c68f01205b99571ec580421eebf7633aa4
G11AB document Git blob = ea41844efe1cc78332a5773fafe2ec9ea7a9502b

G11AC failed independent-check commit = 2e51ff6a3a4ef0d82c79620d1e4e33a49cfd17c3
G11AC document Git blob = 8157c702c172f211f00c3c7692d0e74d1c17f796

G11AC direct parent = ce8d77c68f01205b99571ec580421eebf7633aa4
G11AB -> G11AC direct lineage = pass
```

Each input commit adds exactly its own standalone research document. G11AD does
not prewrite its future commit or document blob.

## Exact supersession and retention

G11AD supersedes only G11AB's unqualified retention of every `NamedExpr` target
as a same-retained-scope competition header.

The corrected split is:

```text
NamedExpr target with inside_expression_local_subtree = false
  -> retain ordinary G11Z/G11AB same-retained-scope competition header

NamedExpr target with inside_expression_local_subtree = true
  -> project no retained-scope header
```

G11AB's exclusion of lambda parameters and comprehension/generator targets,
full-subtree terminal Name runtime rule, no import/RHS/value/category behavior,
non-Name traversal, sibling isolation, and all G11Z import rules remain exact.

## One shared ancestor flag

Stage-5A binding-header traversal and recursive expected-expression traversal
use the same private context definition:

```text
inside_expression_local_subtree = false | true
```

This is the same semantic boundary as G11AB's
`expression_local_runtime`. G11AD gives the header collector the explicit flag
name above so header projection and expression classification cannot disagree.

The flag is private traversal state only. It is not a public field, scope
identity, shadow environment, header value, normalized literal, or provenance
category.

### Exact entry and exit

On entry to any exact AST node family:

```text
Lambda
ListComp
SetComp
DictComp
GeneratorExp
```

the flag becomes true for that node's entire subtree. It remains true through:

```text
lambda positional/keyword defaults and body
comprehension outermost iterable
every target
every later iterable
every if/guard
ListComp/SetComp element
DictComp key and value
GeneratorExp element
nested expression-local subtrees
```

On return from the subtree, the exact parent flag is restored. Sibling nodes
outside the expression-local ancestor continue with their prior false/true
state. Target/header/runtime facts remain contained during exit.

## Stage-5A NamedExpr header projection

Stage 5A still performs its retained complete header-only scope scan before Name
classification. While traversing headers, it carries
`inside_expression_local_subtree` through exact AST ancestry.

### Flag false: ordinary retained competition

When Stage 5A encounters an `ast.NamedExpr` target while the flag is false, the
target retains the G11Z/G11AB ordinary binding rule:

```text
project one same-retained-scope NamedExpr binding header for the target Name
include it in the complete earlier/later competition scan
apply the retained any-reassignment rule
```

This remains true regardless of whether the `NamedExpr` occurs before or after
the consuming assertion and regardless of the shape of its value expression.

In particular, when an outer `NamedExpr` target is outside expression-local
context but its value contains a lambda/comprehension/generator subtree, the
outer target still projects its ordinary competition header. Entering the value
subtree changes the flag only for descendants inside that value.

### Flag true: no retained-scope projection

When an `ast.NamedExpr` occurs anywhere under a true expression-local ancestor,
its target projects no module/function/async-function/class retained-scope
header. This exclusion is unconditional across:

```text
lambda defaults and body
comprehension outermost and later iterables
comprehension targets and target-dependent expressions
comprehension if/guard expressions
ListComp/SetComp element
DictComp key and value
GeneratorExp element
nested expression-local subtrees
all lexical occurrence orders
```

The rule does not inspect or emulate Python's actual assignment-expression
binding destination. It does not depend on target spelling, `Load`/`Store`,
import state, branch/path feasibility, or whether the same identifier appears
outside the subtree.

An excluded target cannot create `import_ambiguous_runtime`, cannot compete with
an outer assignment/import, and cannot affect a sibling or later assertion
outside the expression-local subtree.

## Recursive classifier behavior for local NamedExpr

The `NamedExpr` node remains a retained non-admitted direct-expression family.
Inside expression-local context:

- its target Name is visited under `expression_local_runtime = true` and is an
  immediate terminal `runtime_dependent`;
- the target does not call the shared import-header function;
- the target does not traverse any assignment RHS or provide a normalized
  value, hash/equality fact, merge claim, or provenance category;
- its value is traversed recursively under the same true context;
- every Name in the value is likewise terminal runtime;
- every non-Name descendant is still traversed in deterministic retained AST
  field order.

The retained recursive precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
```

The expression-local outer lambda/comprehension/generator already supplies
runtime. A conflicting fully literal descendant inside the `NamedExpr.value`
can still win. Source or derived descendants cannot lower runtime.

The target's exclusion from Stage-5A headers does not skip its recursive Name
classification and does not skip value traversal.

## Exact outer-versus-local examples

### Outer NamedExpr with expression-local value

For a `NamedExpr` whose target is outside every expression-local ancestor and
whose value contains a lambda/comprehension/generator:

```text
target header = retained ordinary competition header
value subtree = expression_local_runtime true
value Names = terminal runtime
sibling/outside import outcome = affected by the outer target competition
```

### Expression-local NamedExpr with outer-looking value

For a `NamedExpr` inside a lambda/comprehension/generator whose target/value
spelling matches an outer import or assignment:

```text
target header = excluded
target Name = terminal runtime
value Names = terminal runtime
shared import-header calls inside subtree = 0
outside sibling/import outcome = unchanged
```

### Ordinary outer positive control

An ordinary `NamedExpr` completely outside expression-local context continues
to compete under the retained full-scope any-reassignment rule. G11AD does not
remove `NamedExpr` from retained competition generally.

## Context isolation and ordering

The header collector and recursive classifier both derive the flag from exact
AST ancestors, not from line/column numbers, source spelling, or a global
mutable scope marker.

An excluded local target remains excluded whether its subtree occurs before or
after the consuming assertion. An outer false-context target remains a retained
competitor whether earlier or later, matching the retained full-scope scan.

After leaving a local subtree:

- a following sibling outer `NamedExpr` target is projected normally;
- a preceding/following sibling Name uses the G11Z shared header function;
- no excluded target is added retroactively;
- the parent context is restored before a sibling is visited;
- no false context is incorrectly restored inside a nested local subtree.

## Whole-side and direct-entry consequences

### Direct expected expression

A direct expected lambda/comprehension/generator root, or one nested in another
direct expression, activates the shared true context. Every `NamedExpr` target
inside it is excluded from retained headers, while target/value Names classify
runtime. The direct carrier retains only `literal_assertion` unless a
conflicting descendant controls classification.

### Whole-side Name one-hop RHS

A whole-side Name continues to use the retained one-hop assignment classifier.
If its selected RHS contains a lambda/comprehension/generator, the shared true
context applies within that subtree. Every local `NamedExpr` target is excluded,
all target/value Names are runtime, and no second hop occurs. The invalid
whole-side Name adds no provenance category.

### Outside terminal Names

Names and `NamedExpr` targets outside every local subtree retain the G11Z/G11AB
header and competition rules. Local exclusion neither widens nor weakens outer
import projection.

## Coverage, value, and provenance consequences

The retained assertion envelope candidate-covers the mandatory occurrence
before recursive expression classification. Local `NamedExpr` ownership does
not change coverage.

No local target or Name supplies a normalized claim, dict/set key/member,
hash/equality fact, merge value, or `same_blob_literal_name` category. The outer
direct non-Name carrier retains `literal_assertion`; an invalid whole-side Name
retains no category.

An excluded local target cannot alter the import-header state of a separate
candidate assertion. An ordinary outer target still can.

## Exhaustive invented-only test matrix

The later focused test must use invented inline bytes only and retain every
G11AB test not superseded by this NamedExpr correction.

### Expression-local position matrix

Place a `NamedExpr` with repeated/import-matching/local/unresolved target
spelling in every position:

```text
Lambda positional default
Lambda keyword default
Lambda body
comprehension outermost iterable
comprehension target-containing expression
later comprehension iterable
comprehension if/guard
ListComp/SetComp element
DictComp key
DictComp value
GeneratorExp element
nested lambda/comprehension/generator subtree
```

For every case prove:

- no retained-scope header is projected for the target;
- target and value Names are terminal runtime;
- shared import-header calls inside the subtree are zero;
- assignment-RHS/value/hash/equality/category behavior is zero;
- a sibling outer import/Name outcome is unchanged;
- before/after assertion order does not change exclusion.

### Outer positive controls

Prove:

- a `NamedExpr` outside expression-local context projects its ordinary retained
  competition header;
- that outer target competes whether earlier or later than the assertion;
- an outer `NamedExpr` target still competes when its value is or contains a
  lambda/comprehension/generator;
- only targets inside the entered value subtree are excluded;
- a following sibling outer `NamedExpr` resumes ordinary projection after
  context exit.

### Outer-value and local-value cross matrix

Prove separately:

- outer false-context target plus expression-local value: target competes,
  value Names runtime;
- local true-context target plus a value referring to an outer exact import:
  target excluded, value Name runtime, outer import unaffected;
- nested local `NamedExpr` targets with identical spelling all remain excluded;
- local target before/after sibling candidates never changes sibling
  competition.

### Recursive traversal and precedence matrix

Prove:

- local NamedExpr runtime alone gives runtime-dependent;
- local target/value source or derived shapes cannot reduce runtime;
- duplicate exact literal dict-key conflict inside the value wins over runtime;
- non-Name value descendants are traversed in deterministic retained field
  order;
- target exclusion does not skip value sanitation or classification;
- nested context entry/exit preserves conflict-before-runtime precedence.

### Three entry-path matrix

Apply all local/outer cases through:

```text
direct expected lambda/comprehension/generator root
expression-local subtree nested in a direct non-Name expected expression
expression-local subtree in a whole-side Name's one-hop assignment RHS
```

Verify exact sibling import outcomes and provenance at each entry. The first
two retain only `literal_assertion`; the invalid whole-side Name remains
category-empty. A complete ordinary whole-side literal Name remains the
positive `same_blob_literal_name` control.

## Retained G11AB and earlier pass clauses

G11AD changes none of the following:

- lambda parameters and all comprehension/generator targets remain excluded
  from outer retained-scope competition;
- function/async parameters bind only their body scope and definition/class
  names bind only their enclosing scope;
- full expression-local subtree coverage, all-Name terminal runtime behavior,
  no shared-header/RHS/value/hash/equality/category action, and sibling context
  restoration;
- non-Name deterministic traversal and conflict/runtime/source/derived
  precedence;
- G11Z per-alias import projection, earlier/direct/branch/star rules,
  full-scope competition outside the new exclusion, three-state header result,
  and three call-site mapping;
- root-only whole-side Name dispatch, one-hop RHS classification, no second hop,
  exhaustive expression fallback, and no nested substitution;
- two owner imports, ten stages, positional-only API, metadata/result/group
  schemas, sanitation/minimal results, zero/false maps, 27/26 locators,
  schedules sharing, merge, projection, privacy, and downstream separation.

G11AD changes no public field, terminal code, literal grammar, locator,
projection, fixed identity, or final-evidence requirement.

## Privacy, observability, and rollback

This document contains only exact committed research identities, abstract AST
context/header rules, fixed classifications, and invented-test requirements. It
contains no source/test content, frozen blob bytes, artifact/fixed-input value,
runtime literal, metric/sample row, chat/private identifier, prompt, URL,
secret, search evidence, or model output.

Current G11AD operations are exactly:

```text
committed G11AB/G11AC research-document reads = 1 / 1
Git commit/parent/path/blob metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of this one G11AD candidate. The last
authoritative boundary remains committed G11AC fail closed.

## Candidate decision and corrected next gate

G11AD's candidate decision is:

```text
G11AC expression-local NamedExpr finding = closed
G11AB other pass clauses = retained
expression-local target escape = forbidden
pure owner implementation authority = false pending check and anchor
fixed test content authority = false
```

G11AC failed, so the G11AB document's previously anticipated `G11AD` anchor
cannot exist. This G11AD path is the required standalone correction. The
corrected topology is:

```text
G11AD standalone correction commit
  -> independent G11AE document and Git check
  -> separate G11AF correction anchor binding exact G11AD/G11AE commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

G11AE must verify exact G11AB/G11AC identities and lineage, one-path G11AD
ownership, shared ancestor flag, false/true NamedExpr split, all-position local
exclusion, ordinary outer competition, value traversal, context restoration,
conflict precedence, three entry paths, retained contracts, and all zero-access
declarations.

Until G11AF is committed:

```text
G11AD authority = draft only
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

If an independent checker finds any expression-local NamedExpr target projected
into retained competition, any excluded target contaminating a sibling, any outer
false-context target incorrectly excluded, any value traversal skipped, any
context/precedence/category conflict, or retained-clause contradiction, G11AD
must fail closed and a new standalone correction is required. No implementation
fallback is permitted.
