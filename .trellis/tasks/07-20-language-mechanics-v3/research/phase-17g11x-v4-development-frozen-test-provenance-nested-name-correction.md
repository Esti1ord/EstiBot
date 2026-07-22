# Phase-17G11X V4 development frozen-test provenance nested-Name correction

## Candidate status and correction boundary

This standalone pre-access correction closes only the nested-`Name` finding in
committed Phase-17G11V. It retains every G11U clause that G11V passed and does
not edit or relabel G11U or G11V.

```text
G11U exhaustive-candidate correction = retained as committed evidence
G11V independent-check failure = retained
G11X state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

G11X changes research documentation only. It authorizes no source/test read,
frozen blob read, artifact, fixed input, Trellis context, code import, compile,
execution, pytest, staging, or commit operation.

## Goal, hypothesis, and scope

Goal:

```text
freeze root-only whole-side Name resolution and terminal nested-Name semantics
so no direct expression can gain a normalized literal through implicit Name
substitution
```

Hypothesis:

```text
dispatching only a root ast.Name to the one-hop binding classifier, while every
nested Name is a terminal runtime/source leaf, preserves literal provenance,
removes macro behavior, and gives recursive precedence one unique result
```

Scope is limited to committed G11U/G11V research documents and their exact Git
commit, parent, changed-path, and document-blob identities. G11X does not use
source, test, fixed content, or runtime evidence to choose the correction.

## Exact committed inputs and lineage

```text
G11U exhaustive-candidate correction commit = 58e34d7f53e9495225da425a80eaed57202d51e8
G11U document Git blob = 559f4cd9a70b56b1502fed3675022fdba70684e8

G11V failed independent-check commit = 40540afd4d74375c452f5c9766bfe54b5e80c567
G11V document Git blob = f8b546aa67799c4f07ef2d14da437ef01688ecf2

G11V direct parent = 58e34d7f53e9495225da425a80eaed57202d51e8
G11U -> G11V direct lineage = pass
```

Both input commits add exactly their own standalone research document. G11X
does not prewrite its future commit or document blob.

## Exact supersession

G11X supersedes only G11U prose that permits the root `Name` classifier to be
read as recursively applicable inside a direct non-Name expression.

| G11U surface | G11X replacement |
| --- | --- |
| expected-root dispatch plus ambiguous descendant-Name routing | root `ast.Name` alone uses the whole-side Name classifier; every other root uses the direct-expression classifier, whose nested Names use the terminal rule below |
| ambiguous nested eligible assignment | nested Name never traverses or substitutes an assignment RHS and never returns a normalized literal |
| ambiguous nested provenance/hash/equality | nested Name adds no name category and never participates in literal normalization, dict/set hashing, typed equality, duplicate detection, or set collapse |

G11U's whole-side one-hop Name behavior, exhaustive non-Name expression
families, recursive precedence, coverage, public mapping, Stage-5 boundary,
sanitation order, and all other passed contracts remain normative.

## Exact expected-root dispatch

After the retained shared envelope and candidate sanitation succeed, the exact
top-level dispatch is:

```text
type(expected_root) is ast.Name -> whole-side Name classifier
every other ast.expr root       -> direct-expression classifier
```

The dispatch uses the expected-side root node only. It does not depend on a
descendant, assignment target, source name, function/test name, comment,
spelling, or normalized value. There is no third branch and no redispatch from
the direct-expression classifier into the whole-side Name classifier.

`ast.Name` subclasses are not produced by the retained strict parser model;
the classifier uses the exact parsed AST family checks already frozen by G11U.

## Whole-side Name classifier retained

When and only when the expected-side root is `ast.Name`, retain G11U's exact
one-hop behavior:

- one eligible earlier same-scope assignment whose RHS classifies as one
  complete literal returns `complete(normalized_literal)` and contributes
  `same_blob_literal_name`;
- a same-scope import/import-alias binding returns `source_referenced`;
- unresolved, later, reassigned, multiply bound, branch-local, parameter,
  function, class, lambda/comprehension/generator, enclosing-scope,
  nested-scope, and cross-scope bindings return `runtime_dependent`;
- an eligible unique assignment RHS returning `conflicting`,
  `runtime_dependent`, `source_referenced`, or `derived` gives the whole-side
  Name that exact state and no provenance category.

The retained private `binding_rhs_classifier` follows the selected whole-side
Name assignment exactly one hop. Within that RHS, every encountered Name is a
terminal leaf under the same nested rule frozen below:

```text
unique same-scope Import/ImportFrom alias header -> source_referenced
every other RHS Name header/state                -> runtime_dependent
```

It never resolves a second assignment, follows a Name-to-Name value, or
recursively re-enters the whole-side Name classifier. Therefore one-hop
behavior and cycle absence remain exact.

## Direct-expression classifier nested-Name rule

Every expected root other than `ast.Name` enters the retained recursive
direct-expression classifier. When recursive descent encounters any
`ast.Name`, at any depth or container position, that node is a terminal invalid
leaf.

For that nested Name, the classifier may query only bounded same-scope header
facts already available under the retained lexical binding model. It must not:

- resolve, traverse, normalize, copy, or substitute any assignment RHS;
- follow a Name-to-Name binding;
- read an enclosing, nested, or cross-scope assignment value;
- return `complete(normalized_literal)`;
- provide a scalar, sequence, mapping, set, dict key, set member, or unary
  operand value to its parent;
- participate in recursive hashability, exact typed equality, dict duplicate
  comparison, or set duplicate collapse.

The exact terminal state is:

```text
one unique governing same-scope Import or ImportFrom alias binding header
  -> source_referenced

every other nested Name state
  -> runtime_dependent
```

The runtime row includes an otherwise eligible earlier complete-literal
assignment, unresolved name, later assignment, reassignment, multiple or
branch-local assignment, parameter, function/class definition, lambda,
comprehension/generator binding, enclosing/nested/cross-scope binding,
Name-to-Name chain, built-in-looking name, and any competing import plus local
binding. Only a unique same-scope import/import-alias header receives the source
state.

No assignment RHS is inspected to choose between these two nested states. The
query is limited to binding kind and scope/order header facts.

## Recursive state and precedence consequences

The retained direct-expression recursive states remain:

```text
complete(normalized_literal)
conflicting
runtime_dependent
source_referenced
derived
```

The exact recursive precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
```

A direct literal container or expression containing any nested Name can never
be complete because the nested Name supplies no normalized literal. A
non-import nested Name normally makes the containing expression
`runtime_dependent`; a unique same-scope imported nested Name makes it
`source_referenced` unless another descendant is conflicting or
runtime-dependent.

A conflicting descendant still wins over every nested-Name state. For example,
duplicate exact literal dict keys elsewhere in the same recursively inspected
dict remain `conflicting`, even if one value contains a runtime Name. A nested
Name itself cannot create a duplicate-key conflict because it never produces a
key value for comparison.

## Literal-container and normalization consequences

### List and tuple positions

A nested Name in any list or tuple item is terminal runtime/source evidence.
The parent list/tuple has no normalized value and cannot become a complete
claim. An eligible literal assignment behind that Name is not substituted.

### Dict keys and values

A nested Name used as a dict key or value supplies no normalized key or value.
It is never hashed or compared and cannot establish equality with another
literal or Name key. Duplicate-key conflict remains possible only from other
fully normalized exact literal keys under the retained typed equality.

### Set members

A nested Name used as a set member supplies no normalized member. Its binding
value is never tested for hashability, recursively inserted, sorted, compared,
or collapsed. Repeating the same Name node spelling does not create a set
duplicate fact; the expression remains runtime/source according to header kind.

### Unary and other expressions

A Name below `UnaryOp` is terminal runtime/source evidence. The unary node's
own non-admitted form may contribute `derived`, but runtime outranks source and
derived, and source outranks derived. The same recursive combination applies
inside calls, attributes, subscripts, binary/boolean expressions, conditionals,
formatted strings, comparisons, named expressions, comprehensions, and future
expression families.

For a `Call`, the outer runtime state already exists; nested Names are still
visited only so a conflicting descendant may outrank it. For an `Attribute` or
expected `Subscript`, the outer source state exists; a non-import nested Name
upgrades the result to runtime, while an imported nested Name leaves source.

## Not substitution, evaluation, or literal-grammar expansion

The nested rule is not macro substitution, constant folding, alias resolution,
expression evaluation, or a new admitted literal form. A Name remains outside
the retained G11N literal grammar whenever it is not the entire expected side.

No nested Name can introduce a value, so there is:

```text
no second assignment hop
no recursive binding expansion
no assignment cycle
no value-dependent nested hashability
no Name-derived dict/set equality
no Name-derived complete normalized container
```

The only binding-derived complete value remains the retained whole-side Name
one-hop case.

## Provenance-category consequences

The retained public category order remains:

```text
literal_assertion
same_blob_literal_name
```

For a direct non-Name expected root, the envelope contributes
`literal_assertion` exactly once regardless of whether recursive classification
returns complete, conflicting, runtime-dependent, source-referenced, or
derived. Nested Names never add `same_blob_literal_name` and never add a second
category.

Only a complete whole-side Name contributes `same_blob_literal_name`. An
invalid whole-side Name contributes no category, exactly as retained by G11U.
Thus a direct list containing an eligible literal-bound Name is
runtime-dependent with `literal_assertion`, not complete with a name category.

## Coverage, conflict, and public classification retained

The shared envelope already candidate-covers the mandatory occurrence before
expected classification. Nested-Name behavior does not change coverage:

- the direct expression remains a recognized candidate;
- its nested terminal state controls recursive classification under retained
  precedence;
- it supplies no normalized claim for same-blob/cross-blob equality;
- missing and partial continue to depend on occurrence coverage after higher
  issues;
- incompatible complete claims and duplicate exact literal dict keys remain
  conflicting above runtime/source/derived.

A group may therefore have complete occurrence coverage and a
runtime-dependent or source-referenced classification caused by nested Names.
No nested Name can make an occurrence disappear or make it complete.

## Exhaustive invented-only test matrix

The later focused test must use invented inline bytes only and preserve every
G11U test not superseded by the nested-Name rule.

### Top-level dispatch controls

Prove independently:

- a whole-side eligible Name bound one hop to a complete literal remains
  complete and contributes only `same_blob_literal_name`;
- whole-side imported, unresolved, later, reassigned, branch-local,
  parameter/function/class, and cross-scope Names retain the exact G11U states;
- a whole-side eligible Name whose RHS contains another Name applies the
  terminal imported-versus-other RHS rule and never follows a second hop;
- every non-Name expected root uses the direct-expression classifier even when
  its first or only child is a Name.

### Nested-position matrix

For each position below, test an otherwise eligible earlier literal-bound Name,
an unresolved Name, and a unique same-scope imported/import-alias Name:

```text
list item
tuple item
dict key
dict value
set member
allowed-looking unary operand
forbidden unary operand
call function and argument
attribute base
expected-subscript base and slice expression
binary/boolean/conditional expression child
formatted-string child
comparison/named-expression child
nested container at depth greater than one
```

Expected nested-leaf and provenance results are exact:

```text
eligible literal-bound nested Name -> runtime_dependent
unresolved/ineligible nested Name  -> runtime_dependent
unique same-scope imported Name    -> source_referenced
all direct non-Name roots          -> literal_assertion only
all such expressions               -> no normalized literal claim
```

The containing expression then combines that leaf state with its own outer
runtime/source/derived state and conflicting descendants under the retained
precedence.

### Hashability, duplicate, and equality matrix

Prove:

- eligible Name values are never substituted into dict keys, dict values, or
  set members;
- nested Name keys/members never invoke hashability or normalized typed
  equality;
- repeated nested Name spelling does not create dict duplicate or set collapse;
- two duplicate exact normalized literal dict keys still conflict when another
  value contains a nested runtime/source Name;
- a set containing a nested Name never becomes complete even if the hidden
  binding value would have been hashable;
- a nested Name bound to an unhashable list does not trigger value-based
  unhashability because its RHS is never inspected; its state is runtime;
- complete claim collapse/merge receives no value from any nested Name.

### Recursive precedence and categories matrix

Prove at minimum:

- conflicting + nested runtime -> conflicting;
- conflicting + nested imported source -> conflicting;
- outer Call + nested imported source -> runtime;
- outer Attribute + nested eligible/unresolved Name -> runtime;
- outer Attribute + nested imported Name -> source;
- derived unary/container + nested eligible/unresolved Name -> runtime;
- derived unary/container + nested imported Name -> source;
- direct root category remains only `literal_assertion` in every nested case;
- top-level complete Name remains the positive
  `same_blob_literal_name` control;
- invalid whole-side and all nested Names add no name category.

### No-substitution and cycle matrix

Prove that direct expressions containing:

- a Name bound to another Name;
- a two-name assignment cycle;
- a Name bound to a complete nested container;
- a Name bound to an imported alias;
- an enclosing- or cross-scope literal Name;

perform zero RHS traversal and terminate with the header-based runtime/source
state. Separately prove the whole-side Name classifier still follows exactly
one RHS and treats every Name inside that RHS as terminal.

## Retained G11U pass clauses

G11X changes none of the following:

- G11R Stage-5A/5B root binding, canonical-path admission, ignored unbound/
  later/wrong-kind/noncanonical syntax, and admitted-graph sanitation boundary;
- G11U exhaustive direct-expression result states, deterministic AST field
  traversal, conflict/runtime/source/derived precedence, and derived fallback;
- whole-side Name one-hop binding-RHS classifier and its no-second-hop rule;
- exact two owner imports and separate focused-test import allowlist;
- positional-only API, one-item `__all__`, metadata/result/group schemas,
  terminal set, minimal results, zero/false maps, and no post-return override;
- finite float, direct numeric unary, exact typed dict/set equality, duplicate
  dict conflict, set collapse, 27 occurrences/26 unique locators, and shared
  `schedules` behavior;
- coverage, same-blob/cross-blob merge, projection, privacy, bounded output,
  and pure-owner versus later execution-owner/preflight/fixed-read separation.

G11X changes no public key, terminal code, locator, literal encoding, projection,
metadata identity, fixed blob identity, or downstream evidence requirement.

## Privacy, observability, and rollback

This document contains only exact committed research identities, abstract AST
families, fixed classifications, and invented-test requirements. It contains no
source/test content, frozen blob bytes, artifact/fixed-input value, runtime
literal, metric/sample row, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Current G11X operations are exactly:

```text
committed G11U/G11V research-document reads = 1 / 1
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

While uncommitted, rollback is deletion of this one G11X candidate. The last
authoritative boundary remains committed G11V fail closed.

## Candidate decision and next gate

G11X's candidate decision is:

```text
G11V nested-Name finding = closed by root-only dispatch and terminal descent
G11U other pass clauses = retained
nested assignment substitution = forbidden
pure owner implementation authority = false pending check and anchor
fixed test content authority = false
```

Required topology:

```text
G11X standalone correction commit
  -> independent G11Y document and Git check
  -> separate G11Z correction anchor binding exact G11X/G11Y commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

G11Y must verify exact G11U/G11V identities and lineage, one-path G11X
ownership, root-only dispatch, terminal nested Name states, header-only binding
kind query, zero nested RHS traversal, no nested normalization/hash/equality,
recursive precedence, provenance categories, exhaustive invented matrix,
retained G11U clauses, and all zero-access declarations.

Until G11Z is committed:

```text
G11X authority = draft only
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

If an independent checker finds any nested assignment substitution, second-hop
Name resolution, nested normalized value, ambiguous import-versus-runtime
header decision, nested name category, hash/equality participation, precedence
conflict, or retained-clause contradiction, G11X must fail closed and a new
standalone correction is required. No implementation fallback is permitted.
