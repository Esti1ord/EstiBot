# Phase-17G11AB V4 development frozen-test provenance expression-local-scope correction

## Candidate status and correction boundary

This standalone pre-access correction closes only the expression-local-scope
finding in committed Phase-17G11AA. It retains G11Z's per-alias import
projection, direct-body/order/branch/star rules, three-state header function,
and every other clause that G11AA passed.

```text
G11Z import-binding-header correction = retained as committed evidence
G11AA independent-check failure = retained
G11AB state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

G11AB changes research documentation only. It does not read or modify source,
tests, frozen blobs, artifacts, fixed inputs, Trellis context, runtime data, or
an earlier research record. It performs no code import, compile, execution,
pytest, staging, or commit operation.

## Goal, hypothesis, and scope

Goal:

```text
remove lambda/comprehension bindings from enclosing retained-scope competition
and freeze one expression-local runtime context for every Name inside those
subtrees
```

Hypothesis:

```text
excluding expression-owned parameters/targets from outer header tables while
making their complete subtrees runtime-local avoids both false outer import
competition and undefined Python-precise shadow environments
```

Scope is limited to committed G11Z/G11AA research documents and their exact Git
commit, parent, changed-path, and document-blob metadata. No implementation,
source/test content, or runtime behavior is consulted.

## Exact committed inputs and lineage

```text
G11Z import-binding-header correction commit = f6984f721f0a1b313635d349ea7b7cbc26654275
G11Z document Git blob = 73c93683d7912f52cfc01f3cb2d79ac73c3001cc

G11AA failed independent-check commit = 275f54748989626d32759b0883a52aa87a9dd6f7
G11AA document Git blob = 6dc84b469702a138ca2b1d811490f85095349709

G11AA direct parent = f6984f721f0a1b313635d349ea7b7cbc26654275
G11Z -> G11AA direct lineage = pass
```

Each input commit adds exactly its own standalone research document. G11AB does
not prewrite its future commit or document blob.

## Exact supersession and retention

G11AB supersedes only G11Z full-scope competition rows that place lambda
parameters or comprehension/generator targets into a module, function,
async-function, or class retained scope.

The corrected rule is:

```text
lambda parameter headers project into no retained evidence scope
ListComp/SetComp/DictComp/GeneratorExp target headers project into no retained
evidence scope
```

G11Z's Import/ImportFrom alias projection, exact import eligibility,
same-identifier competition for retained-scope bindings, earlier star veto,
three-state result, call-site mapping, and no module/value execution remain
unchanged.

## Corrected retained-scope competition ownership

The retained evidence scopes remain exactly:

```text
module body
function body
async-function body
class body
```

### Function and async-function ownership

Function and async-function parameters bind only the retained scope owned by
that function's body. They do not bind the enclosing module/function/class
scope where the definition statement appears.

The function or async-function definition name binds only its enclosing
retained scope. It is not projected as a local binding header into its own body
scope. The function body's own parameters, direct statements, imports, and
other retained headers determine competition inside that body.

### Class ownership

A class definition name binds only its enclosing retained scope. The class body
owns a separate retained scope whose direct statements and imports are scanned
independently. Class bases, keywords, decorators, and enclosing bindings do not
become class-body headers.

### Lambda ownership

Lambda parameters never project a binding header into the enclosing retained
scope and no separate lambda scope identity is created for the evidence model.

If a lambda expression is assigned to an outer Name, the outer assignment
target remains an ordinary retained assignment header and competes in that
outer scope. Only the lambda's parameters are excluded.

### Comprehension and generator ownership

Targets owned by `ListComp`, `SetComp`, `DictComp`, or `GeneratorExp` never
project into the enclosing retained scope. This applies to every generator
clause, repeated target spelling, tuple/list unpack targets, and nested
comprehensions.

If a comprehension/generator expression is itself assigned to an outer Name,
the outer assignment target remains a retained assignment header. Only targets
inside the expression are excluded.

## Corrected full-scope competition table

For one retained scope and identifier `N`, G11Z's complete header scan continues
to include:

```text
another exact Import or ImportFrom alias projecting N
Assign, AnnAssign, AugAssign, or NamedExpr target N
tuple/list/starred unpack target N
parameter N of the current function or async-function body scope
function, async-function, or class definition name N in its enclosing scope
every other retained same-scope local binding or reassignment header
```

It excludes, without exception:

```text
all lambda parameters
all ListComp targets
all SetComp targets
all DictComp targets
all GeneratorExp targets
```

Expression-local exclusions apply whether the expression occurs before or after
the consuming assertion, in an unrelated statement, in an assignment RHS, or
nested inside another expression. Such parameters/targets cannot change
`exact_import_source`, `import_ambiguous_runtime`, or `no_import_fact` for a
Name outside their exact expression subtree.

The retained competition status of `NamedExpr` and other non-excluded header
families is unchanged by G11AB.

## Private recursive `expression_local_runtime` context

The direct-expression classifier and whole-side `binding_rhs_classifier` gain
one private boolean recursion context:

```text
expression_local_runtime = false | true
```

The context is exact private traversal state. It is not a public field, lexical
scope identity, Python environment, header record, normalized value, or
provenance category.

### Context entry

When recursive expression traversal enters any node of exact family:

```text
Lambda
ListComp
SetComp
DictComp
GeneratorExp
```

the node's entire AST subtree is traversed with
`expression_local_runtime = true`.

The context covers all descendants without Python-position exceptions:

```text
Lambda defaults, keyword defaults, and body
comprehension outermost iterable
every comprehension target
every later iterable
every if/guard expression
ListComp/SetComp element
DictComp key and value
GeneratorExp element
nested lambda/comprehension/generator subtrees
```

This intentionally does not reproduce Python's differing evaluation scopes for
lambda defaults, comprehension outermost iterables, targets, filters, or
elements.

### Name rule inside the context

When `expression_local_runtime` is true, every encountered `ast.Name` is an
immediate terminal:

```text
runtime_dependent
```

For that Name, the classifier must not:

- call the G11Z shared import-header function;
- query or traverse an assignment RHS;
- inspect exact import, star, order, branch, or competition headers;
- resolve an enclosing, sibling, nested, or local binding;
- return a normalized scalar/container/key/member value;
- participate in hashability, exact typed equality, dict duplicate comparison,
  set collapse, or claim merge;
- add `same_blob_literal_name` or another provenance category.

Name spelling, context (`Load`/`Store`), position, target role, import spelling,
and repeated occurrence do not change the runtime state.

### Non-Name traversal and recursive precedence

The outer `Lambda`, `ListComp`, `SetComp`, `DictComp`, or `GeneratorExp` node
retains its G11U `runtime_dependent` state. Recursive traversal still visits
every non-Name expression descendant in deterministic retained AST field order.

The retained recursive precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
```

Therefore a conflicting fully literal descendant can still make the complete
expression `conflicting`. Source-referenced or derived descendants cannot lower
or replace the outer runtime state. Nested expression-local nodes use the same
context and precedence.

### Context exit and sibling isolation

The context is inherited only while an AST node has one of the listed
expression-local ancestors. On return from that subtree, traversal restores the
parent context exactly.

Names in sibling expressions outside the lambda/comprehension/generator subtree
continue to use the G11Z shared import-header function. No target, parameter,
star fact, runtime state, or context flag leaks into a sibling.

No expression-local scope table, identifier map, shadow stack, closure model,
or Python-precise field-position routing is created.

## Top-level and one-hop dispatch consequences

### Direct expected roots

An expected root whose exact family is `Lambda`, `ListComp`, `SetComp`,
`DictComp`, or `GeneratorExp` is a direct non-Name root. It enters the retained
direct-expression classifier, immediately activates the expression-local
context for its full subtree, and is runtime-dependent unless a conflicting
descendant wins. Its carrier contributes only `literal_assertion`.

### Whole-side expected Name

A whole-side expected root that is `ast.Name` continues to use the retained
G11X/G11Z one-hop dispatch. The Name node itself is not expression-local merely
because its selected assignment RHS contains a lambda or comprehension.

If its one eligible assignment RHS root or descendant enters one of the listed
expression-local families, the `binding_rhs_classifier` activates the same
context. The RHS classifies runtime-dependent unless a conflicting descendant
wins. The whole-side Name inherits that invalid state, adds no category, and
never follows a second binding hop.

### Terminal RHS and direct nested Names outside the context

A Name inside a whole-side binding RHS but outside every expression-local
subtree, and a Name nested under a direct expression but outside those subtrees,
continue to use G11Z's exact three-state import-header function. Expression-
local handling neither widens nor weakens that function.

## Import-header outcome preservation

For assertions outside expression-local subtrees, all G11Z outcomes remain
exact. In particular:

- one unique earlier direct exact import can remain `exact_import_source` even
  if an unrelated lambda parameter or comprehension/generator target uses the
  same spelling elsewhere in the retained scope;
- earlier/later exact import competition, ordinary assignment competition,
  function-body parameters, definition names in their enclosing scope,
  branch-local imports, and earlier star ambiguity remain unchanged;
- a lambda/comprehension assigned to the imported identifier still competes
  through the outer assignment target;
- a later unrelated expression-local target does not act as reassignment;
- a Name outside the expression-local subtree remains source-referenced when
  the G11Z exact-import conditions hold.

Within an expression-local subtree, the Name result is runtime without invoking
the import function, even if the same retained scope has an otherwise exact
import header.

## Coverage, value, and provenance consequences

The retained shared envelope candidate-covers the mandatory occurrence before
recursive expression classification. Expression-local context does not change
coverage.

No Name inside the context supplies a normalized value, key, set member, or
claim. It cannot enter same-blob/cross-blob equality or merge. The direct
non-Name root retains only `literal_assertion`; expression-local Names never add
`same_blob_literal_name`.

A whole-side Name whose one-hop RHS becomes runtime/conflicting through an
expression-local subtree supplies no normalized claim and no provenance
category. Only the retained complete whole-side literal-assignment case adds
`same_blob_literal_name`.

## Exhaustive invented-only test matrix

The later focused test must use invented inline bytes only and retain every
G11Z test not superseded by this scope correction.

### Outer competition exclusion matrix

With one otherwise unique earlier direct import of identifier `N`, prove the
outer assertion's Name remains exact-import source when unrelated expressions
before or after it contain:

- a lambda parameter `N`;
- multiple/repeated lambda parameters under separate lambdas;
- a ListComp target `N`;
- a SetComp target `N`;
- a DictComp target `N`;
- a GeneratorExp target `N`;
- tuple/list-unpack comprehension targets containing `N`;
- repeated targets across nested comprehensions/generators.

Then prove an outer assignment target `N` whose RHS is a lambda/comprehension
still competes and produces the retained runtime ambiguity.

### Function/class ownership matrix

Prove:

- function and async-function parameters compete only inside their own body
  retained scope;
- those parameters do not compete in the enclosing scope;
- function/async-function definition names compete only in the enclosing scope;
- class definition names compete only in the enclosing scope;
- class and function body imports remain isolated from enclosing/sibling scopes;
- decorators, defaults, annotations, bases, and class keywords project no body
  binding header.

### Expression-local position matrix

For each listed subtree family, place imported, locally assigned, unresolved,
later, repeated, and target-spelled Names in every position:

```text
Lambda positional/keyword default
Lambda body
comprehension outermost iterable
comprehension target
later comprehension iterable
comprehension if/guard
ListComp/SetComp element
DictComp key
DictComp value
GeneratorExp element
nested expression-local subtree
```

Every Name leaf must be runtime-dependent, must not call the shared header
function, and must not traverse an assignment RHS or produce a value/category.

### Context entry/exit and sibling matrix

Prove:

- a Name inside the expression-local subtree is runtime even with an exact
  outer import;
- a sibling Name immediately before or after that subtree uses the G11Z header
  function and may remain source-referenced;
- context does not leak from a lambda/comp into a containing list/tuple/dict/set
  sibling;
- nested expression-local subtrees remain runtime and restore context at each
  return;
- expressions appearing before and after an unrelated lambda/comp produce the
  same import-header outcome.

### Recursive precedence matrix

Prove:

- expression-local runtime alone gives runtime-dependent;
- imported/source and derived descendants cannot reduce runtime;
- a duplicate exact literal dict-key conflict inside a lambda default/body,
  comprehension iterable/filter/element/key/value, or nested subtree wins as
  conflicting;
- conflicting plus repeated runtime Names remains conflicting;
- deterministic non-Name AST field traversal is unchanged.

### Three classifier-entry matrix

Prove the same expression-local context through:

```text
direct expected Lambda/Comp/GeneratorExp root
Lambda/Comp/GeneratorExp nested in a direct non-Name expected expression
Lambda/Comp/GeneratorExp inside a whole-side Name's one-hop assignment RHS
```

The first two retain only `literal_assertion`; the whole-side invalid Name
retains no category. A complete whole-side Name bound to an ordinary literal
remains the positive `same_blob_literal_name` control.

## Retained G11Z and earlier pass clauses

G11AB changes none of the following:

- exact per-alias dotted/as/multi/relative/star Import/ImportFrom projection;
- direct-body earlier eligibility, control-flow branch-local rules, alias order,
  duplicate import behavior, and conservative earlier-star veto;
- three-state `exact_import_source`/`import_ambiguous_runtime`/
  `no_import_fact` function and whole-side versus terminal call-site mapping;
- root-only whole-side Name dispatch, one-hop assignment RHS classification,
  terminal nested Name no-substitution, and cycle prohibition;
- direct-expression exhaustive family fallback, deterministic AST traversal,
  and conflict/runtime/source/derived precedence;
- nested/terminal Name exclusion from normalized value, hash/equality, duplicate
  detection, set collapse, merge, and name provenance;
- Stage-5 root/path admission and sanitation, exact two owner imports, ten
  stages, positional-only API, metadata/result schemas, minimal results,
  zero/false maps, 27/26 locator inventory, schedules sharing, projection,
  privacy, and downstream separation.

G11AB changes no public field, terminal code, literal grammar, locator,
projection, fixed identity, or final-evidence requirement.

## Privacy, observability, and rollback

This document contains only exact committed research identities, abstract AST
scope/context rules, fixed classifications, and invented-test requirements. It
contains no source/test content, frozen blob bytes, artifact/fixed-input value,
runtime literal, metric/sample row, chat/private identifier, prompt, URL,
secret, search evidence, or model output.

Current G11AB operations are exactly:

```text
committed G11Z/G11AA research-document reads = 1 / 1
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

While uncommitted, rollback is deletion of this one G11AB candidate. The last
authoritative boundary remains committed G11AA fail closed.

## Candidate decision and corrected next gate

G11AB's candidate decision is:

```text
G11AA expression-local-scope finding = closed
G11Z import-header main rules and other pass clauses = retained
Python-precise expression shadowing = deliberately not modeled
pure owner implementation authority = false pending check and anchor
fixed test content authority = false
```

G11AA failed, so the G11Z document's previously anticipated `G11AB` anchor
cannot exist. This G11AB path is the required standalone correction. The
corrected topology is:

```text
G11AB standalone correction commit
  -> independent G11AC document and Git check
  -> separate G11AD correction anchor binding exact G11AB/G11AC commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

G11AC must verify exact G11Z/G11AA identities and lineage, one-path G11AB
ownership, corrected retained-scope competition, function/class ownership,
expression-local context entry/exit, all-position runtime rule, no header/RHS
lookup inside context, sibling isolation, conflict precedence, retained import
rules, exhaustive tests, and all zero-access declarations.

Until G11AD is committed:

```text
G11AB authority = draft only
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

If an independent checker finds any lambda/comprehension target leaking into
outer competition, any expression-local Name invoking the import function or
assignment traversal, any unowned shadow environment, context leakage,
precedence/category conflict, or retained-clause contradiction, G11AB must
fail closed and a new standalone correction is required. No implementation
fallback is permitted.
