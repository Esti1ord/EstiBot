# Phase-17G11V V4 development frozen-test provenance exhaustive-candidate independent check

## Independent-check decision

Committed Phase-17G11U fails this documentation-only independent check. It
closes G11S's unlisted-expression gap for direct expected expressions and
preserves G11R's Stage-5 admission boundary, but it does not uniquely define
how an `ast.Name` nested inside a direct non-Name expected expression is
classified.

```text
G11U independent-check decision = fail closed
G11S exhaustive-candidate finding fully closed = false
G11U modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

The ambiguity is observable: an eligible bound Name nested in a list, tuple,
dict, set, unary operand, call argument, or other expression can either be
resolved to a complete literal or remain a forbidden non-literal descendant.
Those choices change classification, normalized value, provenance, coverage,
and possibly the root terminal.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11U gives every expected-side AST
one exact recursive classification while preserving the retained rule that a
literal-name binding is eligible only as the complete expected side
```

Hypothesis:

```text
G11U is sufficient only if direct expressions and whole-side Names are disjoint
not only at the root but throughout recursive descent, with no implicit nested
literal substitution or second binding resolution
```

Scope was limited to committed G11N, G11P, G11R, G11S, and G11U research
documents and exact Git commit, parent, path, blob, and ancestry metadata. No
source, test, frozen blob, artifact, fixed input, Trellis context, code import,
compile, execution, or pytest access occurred.

## Committed identity and ownership evidence

```text
G11R correction commit = 585a27a0b4a15a39177c1b8433e049bb3ed4b8ff
G11R document Git blob = 4b3ca7e89f864183eba352b947867907727b4158

G11S failed check commit = 281a41703b7db629444a610623bfaa84020ad654
G11S document Git blob = 71b55663137c8a8c12454c5ed70e129f5b78c0b7

G11U exhaustive correction commit = 58e34d7f53e9495225da425a80eaed57202d51e8
G11U parent = 281a41703b7db629444a610623bfaa84020ad654
G11U document Git blob = 559f4cd9a70b56b1502fed3675022fdba70684e8
G11U changed paths = exactly one added exhaustive-candidate correction document

G11R -> G11S -> G11U direct lineage = pass
```

G11U is correctly isolated after G11S and changes no earlier record. G11V does
not prewrite its own future commit or document blob.

## Areas that pass

### Retained Stage-5A/5B boundary

G11U retains G11R's exact order:

- Stage 5A performs header-only same-scope root binding;
- Stage 5B admits only a valid earlier bound root plus an exact mandatory path
  for the bound record kind;
- unbound, later-bound, incompatible, wrong-kind, cross-scope, shallower, and
  deeper noncanonical paths are ignored before expected-graph traversal;
- admitted graph sanitation precedes classification;
- normal sanitation and unexpected Stage-5 exceptions retain their distinct
  minimal `sanitization` and `internal` results.

Binder schema/event assertions remain Stage-5A identity facts and do not become
mandatory evidence carriers. No new whole-AST limit or private seam is added.

### Direct-expression totality

For a direct non-Name root, G11U supplies closed private states and recursive
precedence:

```text
conflicting
runtime_dependent
source_referenced
derived
```

It explicitly handles admitted literals, exact typed duplicate dict keys,
normal set duplicate collapse, runtime families, source families, malformed
Constants/containers/unary forms, unhashable set members, and every remaining
or future `ast.expr` through a derived fallback.

AST context and operator records do not independently contribute a state.
Expression-valued descendants are traversed in deterministic AST field order.
An invalid candidate with a conflicting descendant uses the frozen recursive
precedence rather than silently becoming a normalized claim.

### Whole-side Name one-hop behavior

When the expected-side root itself is `ast.Name`, G11U defines eligible
complete literal binding, imported/unresolved/later/reassigned/branch-local/
parameter/function/class/cross-scope behavior, and a one-hop
`binding_rhs_classifier`. Names encountered in that RHS are terminal leaves,
so no second assignment is chased and assignment cycles cannot recurse.

Direct invalid expressions use `literal_assertion`; only a complete whole-side
Name uses `same_blob_literal_name`; invalid whole-side Names use no category.

### Retained public contracts and gate

The exact two owner imports, focused-test import separation, positional-only
API, metadata/root/group schemas, ten stages, minimal results, finite-float and
unary rules, exact dict/set typed equality, 27/26 locator rule, shared
`schedules`, merge, projection, privacy, zero/false maps, and pure-owner versus
later execution-owner boundary remain unchanged.

G11U correctly requires a committed independent check and separate anchor
before any implementation or invented focused test.

## Material finding: nested Name semantics are contradictory

G11U first partitions the expected-side root into:

```text
root ast.Name -> Name classifier
every other root ast.expr -> direct expression classifier
```

It then requires the recursive classifier to visit *every* `ast.expr`
descendant and says every expression family handled as `ast.Name` uses the Name
classifier. Separately, its complete literal rules retain G11N's grammar, under
which tuple/list/dict/set descendants must themselves be admitted literal
nodes. `ast.Name` is not an admitted literal descendant; G11N permits a
resolvable local literal Name only when that Name is the complete expected
side.

Consider this abstract invented admitted carrier:

```text
EXPECTED = one eligible earlier same-scope complete literal binding
assert bound_root[canonical_locator] == [EXPECTED]
```

Two implementations follow different committed clauses:

```text
implementation A: recursive Name classification
  nested EXPECTED -> complete(normalized_literal)
  enclosing list sees a complete descendant
  whole direct expression becomes a complete normalized list
  provenance = literal_assertion

implementation B: retained literal-tree grammar
  nested ast.Name is not an admitted literal descendant
  enclosing list is a non-admitted literal attempt
  classification = runtime_dependent or derived under the invalid rules
  no normalized claim exists
```

G11U does not state that the Name classifier is root-only, nor does it state
that a nested eligible Name is substituted into a literal container. Its
`binding_rhs_classifier` prevents second-hop resolution only while classifying
the RHS of a whole-side Name; it does not resolve the direct-expression case
above.

The ambiguity also occurs in dict keys/values, set members, tuple descendants,
unary operands, and nested non-literal expressions. In dict keys and set
members it additionally changes hashability, exact typed equality, duplicate
key conflict, and set duplicate collapse. For example, substituting a bound
list into a set member can yield `derived` for unhashability, while refusing
all nested Name substitution can classify the Name itself before any value is
available.

This is material because the protocol's core hypothesis requires one literal
provenance extractor rather than arbitrary expression evaluation or macro
substitution. Invented tests cannot choose between these models after the
correction is anchored.

## Required correction

A new standalone correction must choose one model explicitly. The narrow model
consistent with retained G11N is:

```text
whole expected-side ast.Name:
  use the exact one-hop Name classifier

ast.Name encountered anywhere below a direct non-Name root:
  never resolve an assignment value
  imported/import-alias binding -> source_referenced
  every other nested Name -> runtime_dependent
  no normalized literal value and no same_blob_literal_name category
```

Under that model, the direct non-Name root still contributes
`literal_assertion`, and recursive precedence combines the nested Name state
with the other descendant states. A nested Name can never make a surrounding
literal container complete, participate as a normalized dict/set key, or
introduce a second assignment hop.

If a broader substitution model is selected instead, it must explicitly
supersede G11N's complete-literal grammar and freeze nested substitution,
provenance, hashability, duplicate equality, recursion, and cycle behavior.
That would be a materially wider protocol change and cannot be inferred from
G11U.

## Other residual-risk checks

The following targeted checks did not produce separate findings:

- non-expression AST context/operator children are excluded from state
  aggregation and do not create false derived failures;
- a whole-side Name's RHS uses a terminal-Name one-hop classifier, preventing
  assignment recursion cycles and second assignment chasing;
- the future-`ast.expr` fallback is mechanically fail-closed as `derived`;
- duplicate dict keys use retained exact recursive typed equality, while set
  duplicates retain normal collapse;
- conflicting descendants outrank runtime/source/derived invalid states;
- only assertions outside the G11R shared envelope are ignored;
- Stage-5 sanitation remains before semantic classification and cannot be
  replaced by a later group result;
- public mapping, occurrence coverage, category filtering, empty failure maps,
  and privacy projection remain internally consistent once the nested-Name
  ambiguity is excluded.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract AST shapes,
fixed classifications, and zero-access claims. It contains no source/test
content, frozen bytes, artifact or fixed-input value, runtime literal,
metric/sample row, chat/private identifier, prompt, URL, secret, search
evidence, or model output.

Observed G11V operations:

```text
committed G11N/G11P/G11R/G11S/G11U document reads = documentation only
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11U changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11V only. The authoritative
boundary remains committed G11U with implementation authority false.

## Checks, decision, and next gate

```text
G11R/G11S/G11U commit/parent/blob/one-path ownership = pass
G11R -> G11S -> G11U direct ancestry = pass
Stage-5A/5B root/path admission = pass
sanitation before classification = pass
direct non-Name ast.expr exhaustiveness = pass
literal/conflict/runtime/source/derived precedence = pass
whole-side Name one-hop classifier = pass
second assignment chase and RHS recursion-cycle prohibition = pass
nested Name inside direct non-Name expected expression = fail, material ambiguity
direct versus Name provenance mapping = fail for nested-Name case
coverage and public terminal uniqueness = fail for nested-Name case
two imports/ten stages/API/metadata/privacy/projection retention = pass
G11U independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access nested-Name clarification correction
required afterward = independent check and separate correction anchor
not authorized = pure-owner source/test implementation, focused pytest, Git execution owner
forbidden = existing/frozen test reads, source, artifacts, fixed inputs,
            Trellis context, protocol implementation, and G12
```
