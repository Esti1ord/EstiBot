# Phase-17G11Y V4 development frozen-test provenance nested-Name independent check

## Independent-check decision

Committed Phase-17G11X fails this documentation-only independent check. It
closes G11V's nested-value-substitution ambiguity and freezes root-only Name
resolution, but the new terminal nested-Name rule depends on an undefined
`Import`/`ImportFrom` binding-header identity. That omission leaves observable
`source_referenced` versus `runtime_dependent` choices.

```text
G11X independent-check decision = fail closed
G11V nested-Name finding fully closed = false
G11X modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11X gives every whole-side and
nested Name one exact header-only state without assignment substitution,
second-hop resolution, or import-binding inference
```

Hypothesis:

```text
G11X is sufficient only if Stage 5A can mechanically derive the unique binding
identifier and conflict state of every Import/ImportFrom header from a closed
AST rule, including dotted, aliased, multi-alias, star, later, and branch-local
forms
```

Scope was limited to committed G11U, G11V, and G11X research documents,
retained G11N/G11P/G11R clauses referenced by them, and exact Git commit,
parent, changed-path, document-blob, and ancestry metadata. No source, test,
frozen blob, artifact, fixed input, Trellis context, code import, compile,
execution, or pytest access occurred.

## Committed identity and ownership evidence

```text
G11U exhaustive-candidate commit = 58e34d7f53e9495225da425a80eaed57202d51e8
G11U document Git blob = 559f4cd9a70b56b1502fed3675022fdba70684e8

G11V failed check commit = 40540afd4d74375c452f5c9766bfe54b5e80c567
G11V document Git blob = f8b546aa67799c4f07ef2d14da437ef01688ecf2

G11X nested-Name correction commit = 52c96e31e1eba955558e125b8871e2498883185b
G11X parent = 40540afd4d74375c452f5c9766bfe54b5e80c567
G11X document Git blob = 09f6fb0d74664315e37acf6a45f20a8a8afe9505
G11X changed paths = exactly one added nested-Name correction document

G11U -> G11V -> G11X direct lineage = pass
```

G11X is correctly isolated after G11V and modifies no earlier record. G11Y
does not prewrite its own future commit or document blob.

## Areas that pass

### Root-only dispatch and whole-side one-hop behavior

G11X uniquely dispatches only an exact expected-root `ast.Name` to the
whole-side Name classifier. Every other `ast.expr` root uses the direct
classifier, and no descendant can redispatch into the whole-side classifier.

The whole-side classifier retains exactly one assignment-RHS hop. Every Name
inside that RHS is terminal, so Name-to-Name chains, nested Names, and cycles
cannot trigger a second assignment traversal.

### Terminal nested Names and no value participation

At every depth under a direct non-Name root, a Name is an invalid terminal
leaf. It never traverses or substitutes an assignment RHS, never yields a
normalized scalar/container/key/member/unary value, and never participates in
hashability, exact typed equality, dict duplicate detection, set collapse, or
claim merge.

The rule applies consistently to list/tuple items, dict keys and values, set
members, unary operands, calls, attributes, expected Subscripts, derived
expressions, comprehensions, and future expression families. Repeated Name
spelling does not create a duplicate dict key or set member.

### Recursive precedence, provenance, and coverage

Conflicting descendants outrank runtime/source/derived. A non-import nested
Name contributes runtime; an imported nested Name contributes source unless a
higher state exists. Direct non-Name roots contribute only
`literal_assertion`; nested Names never add `same_blob_literal_name`. Only a
complete whole-side Name contributes the name category.

The shared envelope candidate-covers the occurrence independently of the
nested result. Invalid nested Names supply no normalized claim, so they cannot
enter same-blob/cross-blob equality or merge.

### Retained boundaries

G11X does not conflict with G11U's exhaustive non-Name expression fallback,
G11R's Stage-5A/5B root/path admission and sanitation order, or G11P's exact
two imports, ten stages, positional-only API, metadata/result schemas, minimal
results, projection, privacy, and downstream implementation gate.

## Material finding: import binding-header identity is not mechanically frozen

G11X assigns a nested or binding-RHS Name exactly:

```text
one unique governing same-scope Import or ImportFrom alias binding header
  -> source_referenced

every other Name state
  -> runtime_dependent
```

It correctly forbids inspecting an import target at runtime, but it does not
define how an AST import alias produces the compared binding identifier. The
retained Stage 5A records binding names and statement kinds, yet neither G11X
nor the incorporated clauses freeze these cases:

```text
Import alias with no asname and a dotted module name
Import alias with asname
one Import node containing multiple aliases
ImportFrom alias with and without asname
ImportFrom star alias
relative ImportFrom levels
an import occurring after the consuming assertion
an import header inside a branch in the same lexical scope
```

For example, this abstract source shape has two plausible static oracles:

```text
import package.child
assert bound_root[canonical_locator] == [package]
```

One checker can use exact `ast.alias.name` equality (`package.child`) and find
no binding header for `package`, producing `runtime_dependent`. Another can use
Python's ordinary import-binding rule, where unaliased dotted `Import` binds
the first component (`package`), producing `source_referenced`.

Likewise, an `ImportFrom` star header can be interpreted either as no exact
statically known Name binding or as a possible imported binding for every Name.
The latter would require forbidden runtime module knowledge, while G11X does
not explicitly select the former. A later or branch-local import can be treated
as a lexical imported binding regardless order, or as unavailable at the
assertion and therefore runtime-dependent.

The phrase `unique governing` does not resolve these choices. It also leaves
the uniqueness/conflict count dependent on whether one multi-alias statement
is one header or one binding header per alias.

This is material because the exact same invented bytes can produce different
recursive states. Runtime outranks source, so the difference can change the
containing expression, group classification, and root terminal even though no
value is substituted.

## Required correction

A new standalone correction must retain G11X's no-substitution rule and freeze
an exact Stage-5A import-binding projection. At minimum it must state:

```text
for each ast.Import alias:
  bound identifier = alias.asname when non-None;
  otherwise the first component of alias.name before the first dot

for each ast.ImportFrom alias:
  alias.name == "*" creates no exact Name binding;
  otherwise bound identifier = alias.asname when non-None, else alias.name

each alias is one binding header, even inside a multi-alias statement
relative level and source module spelling do not change the bound identifier
```

It must additionally freeze whether source classification requires the import
header to precede the consuming expression and whether branch-contained import
headers are eligible. A conservative header-only rule consistent with literal
assignment treatment is:

```text
source_referenced only for exactly one earlier, non-branch-local same-scope
import binding header and no competing binding header of any kind;
every later, branch-local, star-only, absent, duplicate, or competing case is
runtime_dependent
```

The invented oracle must cover dotted imports, aliases, multi-alias nodes,
ImportFrom aliases, star, relative imports, earlier/later order, branch scope,
duplicate imports, and import-plus-local conflicts for both a direct nested
Name and a whole-side binding RHS nested Name.

## Other targeted checks

The following did not produce separate findings:

- the top-level exact Name versus other-root dispatch is total;
- binder schema/event assertions remain identity-only Stage-5A facts and are
  excluded from mandatory carrier classification;
- whole-side RHS nested Names cannot recurse or form assignment cycles;
- nested Names in direct expressions cannot supply normalized keys/members or
  affect exact typed duplicate equality;
- duplicate exact literal dict keys elsewhere still conflict above a nested
  runtime/source Name;
- repeated Name spelling alone creates no dict/set duplicate fact;
- G11U's future-`ast.expr` derived fallback and expression/context distinction
  remain intact;
- sanitation still precedes semantic classification;
- implementation authority remains false until a passing check and separate
  committed anchor.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract AST import
and Name shapes, fixed classifications, and zero-access claims. It contains no
source/test content, frozen blob bytes, artifact/fixed-input value, runtime
literal, metric/sample row, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11Y operations:

```text
committed G11U/G11V/G11X and retained document reads = documentation only
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11X changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11Y only. The authoritative
boundary remains committed G11X with implementation authority false.

## Checks, decision, and next gate

```text
G11U/G11V/G11X commit/parent/blob/one-path ownership = pass
G11U -> G11V -> G11X direct ancestry = pass
root-only expected Name dispatch = pass
whole-side one-hop and binding-RHS terminal Names = pass
direct any-depth Name no substitution/value/hash/equality = pass
recursive conflict/runtime/source/derived precedence = pass
direct versus name provenance and coverage = pass
same-spelling/duplicate literal behavior = pass
Stage-5A import binding-name projection = fail, undefined
later/branch/star/multi-alias import eligibility = fail, undefined
two imports/ten stages/API/metadata/privacy/projection retention = pass
G11X independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access import-header clarification correction
required afterward = independent check and separate correction anchor
not authorized = pure-owner source/test implementation, focused pytest, Git execution owner
forbidden = existing/frozen test reads, source, artifacts, fixed inputs,
            Trellis context, protocol implementation, and G12
```
