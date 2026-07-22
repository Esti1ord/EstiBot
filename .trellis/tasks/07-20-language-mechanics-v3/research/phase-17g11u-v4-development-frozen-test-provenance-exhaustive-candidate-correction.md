# Phase-17G11U V4 development frozen-test provenance exhaustive-candidate correction

## Candidate status and correction boundary

This standalone pre-access correction addresses only the exhaustive-candidate
finding in committed Phase-17G11S. It retains G11R's passed Stage-5A/5B root
admission and sanitation boundary and does not edit any earlier record.

```text
G11R correction = retained as committed evidence
G11S independent-check failure = retained
G11U state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

G11U changes documentation only. It authorizes no implementation, source/test
read, frozen blob read, artifact, fixed input, context, import, compile,
execution, or pytest operation.

## Goal, hypothesis, and scope

Goal:

```text
replace G11R's unlisted-form ignore fallback with one exhaustive recursive
expected-expression classifier while preserving its bound-root admission,
coverage, provenance, privacy, and terminal contracts
```

Hypothesis:

```text
after a bound canonical whole equality is admitted, classifying every possible
ast.expr as complete, conflicting, runtime-dependent, source-referenced, or
derived gives one mechanically testable outcome for all direct and name-bound
expected expressions
```

Scope is limited to committed G11R/G11S documents and their Git identities.
No existing or frozen implementation/test content is used.

## Exact committed inputs and lineage

```text
G11R correction commit = 585a27a0b4a15a39177c1b8433e049bb3ed4b8ff
G11R document Git blob = 4b3ca7e89f864183eba352b947867907727b4158

G11S failed independent-check commit = 281a41703b7db629444a610623bfaa84020ad654
G11S document Git blob = 71b55663137c8a8c12454c5ed70e129f5b78c0b7

G11S direct parent = 585a27a0b4a15a39177c1b8433e049bb3ed4b8ff
G11R -> G11S direct lineage = pass
```

Both commits own exactly one standalone research path. G11U does not prewrite
its own future commit or blob.

## Normative supersession

G11U supersedes only these G11R clauses:

| G11R clause | G11U replacement |
| --- | --- |
| finite invalid-candidate table as the whole grammar | exhaustive direct-expression and one-hop Name decision functions below |
| every unlisted expected-side AST is ignored | after the shared envelope passes, every expected side is an admitted candidate and is never ignored |
| malformed literal families not assigned a row | recursive literal-attempt classifier with exact conflict/runtime/source/derived outcomes |

G11R's shared assertion envelope remains the sole candidate-admission boundary.
Assertions outside that envelope remain ignored. Every expression inside that
envelope is candidate-covered after normal sanitation succeeds.

## Retained Stage-5 boundary

The G11R Stage-5A/5B rules remain exact:

1. Stage 5A builds bounded lexical/binding/assertion headers and binds a root
   only through an earlier same-scope exact registered schema/event equality;
2. Stage 5B admits an expected side only after exact equality shape, unique
   orientation, valid earlier root binding, record-kind compatibility, and
   exact mandatory canonical path all pass;
3. unbound, later-bound, incompatible, wrong-kind, cross-scope, shallower, and
   deeper noncanonical paths are ignored without candidate-graph traversal;
4. after admission, the expected expression or referenced assignment RHS is
   traversed under the retained candidate-graph sanitation limits;
5. a normal limit/leakage failure returns minimal `sanitization`; a thrown
   Stage-5 exception returns minimal `internal`; later stages do not run.

G11U adds no whole-AST limit and no new private seam.

## Exhaustive expected-expression domain

Python's parsed assertion comparator is always an `ast.expr`. Once the G11R
shared assertion envelope passes, its expected side enters exactly one of:

```text
direct expression classifier
Name classifier
```

`ast.Name` uses the Name classifier. Every other `ast.expr` uses the direct
classifier. There is no third branch, unknown-form branch, fixture heuristic,
or ignore fallback after admission.

Normal candidate sanitation occurs before semantic classification is returned.
The classifier never executes, imports, compiles, evaluates, stringifies, or
performs dynamic attribute access on the AST or its values.

## Recursive expression classifier

### Closed result states

For one admitted expected expression, recursive classification returns exactly
one private state:

```text
complete(normalized_literal)
conflicting
runtime_dependent
source_referenced
derived
```

When one expression contains multiple invalid descendants, combine them using
this exact precedence:

```text
conflicting
runtime_dependent
source_referenced
derived
```

`complete` is possible only when the root and every descendant satisfy the
retained G11N literal grammar. An invalid state contains no normalized public
value.

The classifier visits every `ast.expr` descendant in deterministic AST field
order without executing it. Each node contributes its own state under the
rules below, every expression-valued child is recursively classified, and the
node plus descendant states are combined by the exact precedence above.
Non-expression context/operator records such as `Load`, `Add`, and comparison
operator nodes are inspected only to identify their owning expression form and
do not independently contribute a state.

### Complete literal nodes

The retained G11N normalizer is used unchanged for:

- exact `ast.Constant` values of built-in `NoneType`, bool, int, finite float,
  or str under the frozen limits;
- exact direct numeric `UnaryOp(UAdd|USub, Constant(non-bool int|finite
  float))`;
- `ast.Tuple`, `ast.List`, `ast.Dict`, and `ast.Set` whose complete descendants
  are admitted;
- recursively hashable dict keys and set members;
- exact typed key/member equality, dict insertion order, sequence order,
  signed-zero and `float.hex()` identity, and canonical set serialization.

These return `complete(normalized_literal)` unless a duplicate-key conflict is
found.

### Conflicting nodes

Return `conflicting` when any recursively inspected dict literal contains two
keys equal under the retained exact recursive type/value equality. This applies
even if Python execution would overwrite the first key; execution is forbidden.

If another descendant also has a runtime/source/derived failure, `conflicting`
wins by the exact recursive precedence. Set duplicate members retain G11N's
normal set-collapse behavior and are not a conflict.

### Runtime-dependent nodes

Return `runtime_dependent` for any direct or nested:

```text
ast.Call
ast.Lambda
ast.Await
ast.Yield
ast.YieldFrom
ast.ListComp
ast.SetComp
ast.DictComp
ast.GeneratorExp
```

Their descendants need not be semantically resolved after the node family is
known to establish at least `runtime_dependent`; they are still recursively
visited so a descendant `conflicting` state can win by the exact recursive
precedence. No descendant can reduce the runtime state. Candidate sanitation
checks the bounded graph representation without executing it.

### Source-referenced nodes

Return `source_referenced` for any direct or nested:

```text
ast.Attribute
ast.Subscript when it is on the expected side or nested inside the expected expression
```

Actual-side canonical chained Subscripts were already removed from the
expected-expression domain by unique orientation. No attribute or subscript is
read or resolved. Their expression-valued descendants are still recursively
classified; `conflicting` or `runtime_dependent` descendants win over the
node's source state, while source wins over derived descendants.

### Derived literal-attempt failures

Return `derived` for every literal-attempt root or descendant that is not
complete and has no higher recursive state, including:

- `ast.Constant` with bytes, complex, Ellipsis, non-finite float, a subclassed
  or otherwise non-admitted value type;
- `ast.UnaryOp` that is nested, has a non-Constant operand, uses an operator
  other than exact `UAdd`/`USub`, applies to bool or a nonnumeric/non-finite
  Constant, or otherwise misses the narrow admitted form;
- dict unpacking, a missing dict key, a non-admitted dict key, or any malformed
  literal container field;
- set members that are list, dict, set, or tuple with an unhashable descendant;
- tuple/list/dict/set containing any other derived descendant;
- `ast.Starred` anywhere in an expected expression.

If such a container also contains a conflicting/runtime/source descendant, the
higher recursive state wins.

### Exhaustive derived fallback

Every direct or nested `ast.expr` family not already classified as complete,
conflicting, runtime-dependent, source-referenced, or handled as `ast.Name`
returns `derived`. This includes, without requiring a finite Python-version
name list:

```text
BinOp, BoolOp, IfExp, JoinedStr, FormattedValue, Compare, NamedExpr,
Slice-bearing expression forms, and any future ast.expr subclass
```

The fallback is based solely on `isinstance(node, ast.expr)` after the prior
closed checks. It never uses class-name spelling, repr, source text, or dynamic
dispatch. A future expression node therefore fails closed as `derived` rather
than disappearing from coverage.

## Exact Name classifier

### Complete eligible literal binding

An expected `ast.Name` returns `complete(normalized_literal)` only when all
retained binding rules pass:

```text
exactly one ast.Assign with one exact ast.Name target
same lexical scope
assignment earlier than the consuming assertion
no reassignment or conflicting binding anywhere in that scope
not branch-local
RHS recursively classifies complete under the literal grammar
```

This carrier contributes `same_blob_literal_name`.

### Imported and source-bound Names

An expected Name returns `source_referenced` when its same-scope binding is an
import/import alias, or when its unique earlier assignment RHS recursively
classifies `source_referenced` and no higher state exists.

The assignment is followed exactly one hop through a private
`binding_rhs_classifier`. It uses the recursive direct-expression rules above
except that every `ast.Name` encountered anywhere in that RHS is a terminal
leaf and is never followed to another assignment. For each such RHS Name:

- imported/import-alias binding gives `source_referenced`;
- every other Name-to-Name chain gives `runtime_dependent`;
- it never recursively resolves a second assignment value, including when the
  Name is nested inside a tuple/list/dict/set or another expression.

### Runtime Names

Return `runtime_dependent` for an expected Name that is:

- unresolved;
- assigned later;
- multiply assigned or reassigned;
- branch-local;
- a parameter, function, class, lambda/comprehension/generator binding;
- bound only in an enclosing or nested scope;
- uniquely earlier assigned an RHS that recursively classifies
  `runtime_dependent`;
- uniquely earlier assigned another non-import Name.

Spelling, casing, prefixes, suffixes, fixture/helper resemblance, comments,
and test/function/class names never participate.

### Conflicting and derived bound Names

Return `conflicting` when the unique eligible earlier assignment RHS
recursively classifies `conflicting`. Return `derived` when that RHS recursively
classifies `derived` and no higher state exists.

No invalid Name contributes `same_blob_literal_name` or
`literal_assertion`. Only a complete eligible literal binding contributes the
name category.

## Public classification and provenance mapping

For a direct non-Name expected expression:

| Private classifier result | Candidate kind | Group fact | Provenance |
| --- | --- | --- | --- |
| `complete(value)` | complete claim | normalized claim | `literal_assertion` |
| `conflicting` | invalid candidate | conflicting | `literal_assertion` |
| `runtime_dependent` | invalid candidate | runtime-dependent | `literal_assertion` |
| `source_referenced` | invalid candidate | source-referenced | `literal_assertion` |
| `derived` | invalid candidate | derived | `literal_assertion` |

For an expected Name:

| Private classifier result | Candidate kind | Group fact | Provenance |
| --- | --- | --- | --- |
| `complete(value)` | complete claim | normalized claim | `same_blob_literal_name` |
| `conflicting` | invalid candidate | conflicting | none |
| `runtime_dependent` | invalid candidate | runtime-dependent | none |
| `source_referenced` | invalid candidate | source-referenced | none |
| `derived` | invalid candidate | derived | none |

Every row candidate-covers its exact mandatory occurrence. Invalid candidates
never supply a normalized value for claim equality. Complete claims alone enter
same-blob collapse, evaluator-before-publisher merge, and exact conflict
comparison. A duplicate-key `conflicting` state is already a conflict fact and
does not fabricate two normalized claims.

The group aggregates present provenance through the retained order:

```text
literal_assertion
same_blob_literal_name
```

Each appears at most once. `missing` and pre-classification placeholders remain
category-empty.

## Coverage and precedence retained

G11R's definitions remain exact with one clarification: after the shared
envelope passes and sanitation succeeds, every expected expression is a
candidate carrier and therefore covers that occurrence.

```text
zero covered mandatory occurrences = missing / absent
some but not all covered occurrences, with no higher issue = partial / incomplete
all covered occurrences = complete coverage
classification complete = complete coverage plus only compatible complete claims
```

The retained within-group precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
partial
missing
complete
```

Thus a malformed literal at one of several mandatory occurrences is `derived`
with incomplete coverage, not `partial` or `missing`. If every occurrence has
a malformed literal, coverage is complete and classification remains
`derived`.

## Exhaustive invented-only oracle

All G11R tests remain required except its unlisted-form ignore fallback is
deleted. Invented inline tests must now prove:

- every admitted scalar/container/unary family reaches complete normalization;
- bytes, complex, Ellipsis, non-finite float, malformed unary, dict unpacking,
  missing dict keys, forbidden descendants, and unhashable set members are
  `derived` and candidate-covered;
- duplicate exact typed dict keys are `conflicting`;
- direct and nested runtime/source families obey recursive precedence;
- Compare, NamedExpr, and at least one otherwise unlisted `ast.expr` fixture
  reach the exhaustive `derived` fallback;
- direct invalid expressions contribute `literal_assertion`;
- Names bound one hop to every classifier state inherit the exact state but no
  provenance category;
- a Name-to-imported-Name RHS is source-referenced, while every other Name-to-
  Name chain is runtime-dependent and is never recursively chased;
- unresolved, later, reassigned, branch-local, parameter/function/class, and
  cross-scope Names are runtime-dependent independent of spelling;
- malformed candidates prevent missing, count toward occurrence coverage, and
  apply the retained higher-than-partial precedence;
- only assertions failing the shared envelope are ignored.

Tests must separately retain G11R's unbound/wrong-kind/noncanonical oversized-
graph ignore oracle and bound-canonical oversized-graph sanitation oracle.

## Retained G11P/G11R contracts

G11U changes none of the following:

- exact two owner imports and separate focused-test import allowlist;
- public positional-only API, metadata/result schemas, terminal set, group
  schema, zero/false maps, and no-body-exception privacy boundary;
- ten-stage machine, exact private seams, minimal sanitation/internal results,
  metadata-copy condition, and no post-return override;
- G11R Stage-5A root binding, Stage-5B canonical admission, no whole-AST limit,
  and ignored unbound/wrong-kind/noncanonical graphs;
- retained literal normalization and public tagged encoding;
- assignment-is-binding-only, exact locators, 27 occurrences/26 unique,
  shared `schedules`, merge/conflict/group precedence, coverage, projection,
  and privacy rules;
- pure owner versus later execution owner, preflight, fixed reads, supplement,
  and G12 separation.

## Privacy, observability, and rollback

This document contains only protocol labels, exact committed research
identities, abstract AST families, fixed classifications, and invented-test
requirements. It contains no source/test content, frozen bytes, artifact or
fixed-input value, runtime literal, metric/sample row, chat/private identifier,
prompt, URL, secret, search evidence, or model output.

Current operations:

```text
existing source/test reads = 0 / 0
authorized/superseded test blob reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of this G11U document only. The last
authoritative boundary remains committed G11S fail-closed evidence.

## Checks and next gate

Required topology:

```text
G11U standalone correction commit
  -> independent G11V document and Git check
  -> separate G11W correction anchor binding both exact commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

G11V must verify G11R/G11S identities and lineage, G11U one-path ownership,
the exhaustive direct and Name classifier, recursive precedence, sanitation
ordering, complete/invalid/ignored partition, coverage, provenance, retained
Stage-5 boundary, retained API/import/privacy contracts, and zero-access claims.

Until both a passing G11V and separate G11W anchor are committed:

```text
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

Any expected `ast.expr` that can still disappear after the shared envelope,
or any Name that can be chased more than one assignment hop, is a material
failure requiring another standalone correction. No implementation fallback is
permitted.
