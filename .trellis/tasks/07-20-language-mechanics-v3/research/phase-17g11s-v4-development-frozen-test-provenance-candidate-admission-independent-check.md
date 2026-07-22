# Phase-17G11S V4 development frozen-test provenance candidate-admission independent check

## Independent-check decision

Committed Phase-17G11R fails this documentation-only independent check. Its
Stage-5A/5B root-admission correction closes G11Q finding 1, and its explicit
complete-versus-invalid carrier model closes most of G11Q finding 2. The
invalid-candidate table is not exhaustive, however, and its fallback-to-ignore
rule conflicts with retained G11N inadmissible-candidate behavior.

```text
G11R independent-check decision = fail closed
G11Q two findings fully closed = false
G11R modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11R gives every bound canonical
whole-equality one exact sanitation, carrier, classification, coverage, and
provenance outcome while preserving retained G11N/G11P behavior
```

Hypothesis:

```text
G11R is sufficient only if its complete/invalid/ignored partition covers every
possible expected-side AST without silently converting a retained inadmissible
candidate into missing or partial coverage
```

Scope was limited to the committed G11P, G11Q, and G11R research documents and
their exact Git identities and ancestry. No source, test, frozen blob,
artifact, fixed input, Trellis context, import, compile, execution, or pytest
access occurred.

## Committed identity and ownership evidence

```text
G11P correction commit = 8ccd281e19e2a68d0df8a3d44b246e5b2dcf442a
G11P document Git blob = c5a2b55a95ed6b9108f42243599556f9ff212b07

G11Q failed check commit = f45b3006ac83f10b8c86ad32f4632a1a38c531d9
G11Q document Git blob = e3185494cc9faed11792f4eedef3daeb1b43272a

G11R correction commit = 585a27a0b4a15a39177c1b8433e049bb3ed4b8ff
G11R parent = f45b3006ac83f10b8c86ad32f4632a1a38c531d9
G11R document Git blob = 4b3ca7e89f864183eba352b947867907727b4158
G11R changed paths = exactly one added correction document

G11P -> G11Q -> G11R direct lineage = pass
```

## Areas that pass

### Stage-5 root admission and sanitation

G11R uniquely orders a header-only Stage 5A before expected-graph traversal in
Stage 5B. Root binding is limited to earlier same-scope discriminator
equalities, and only a valid bound root plus exact record-kind canonical path
admits an expected graph for candidate sanitation.

Unbound, later-bound, incompatible, wrong-kind, cross-scope, shallower, and
deeper noncanonical paths are ignored without traversing their expected graphs.
No new whole-AST node limit is added. A limit failure after valid admission is
minimal `sanitization`; an unexpected Stage-5 exception is minimal `internal`.

This closes G11Q finding 1.

### Complete claims, coverage, and provenance direction

The shared assertion envelope, direct-literal and eligible-name complete
carriers, union-based occurrence coverage, exact missing/partial rules,
higher-classification precedence, and two-category aggregation are internally
consistent for the forms they cover.

Invalid Names correctly contribute no provenance category; direct non-Name
candidates contribute `literal_assertion`; only eligible complete literal-name
bindings contribute `same_blob_literal_name`.

### Retained boundaries

The exact two owner imports, test-only import boundary, positional-only API,
metadata/result schemas, ten stages, minimal results, literal normalization,
27/26 locator rule, shared `schedules`, merge/projection/privacy contracts, and
pure-owner/downstream separation remain retained.

## Material finding: invalid-candidate grammar is not exhaustive

G11R declares an exclusive partition:

```text
complete_claim_carrier xor invalid_candidate_carrier xor ignored
```

Its invalid table covers selected `Name`, `Attribute`, `Subscript`, runtime,
and derived expression families. It then says every expected-side AST form not
in the complete grammar or table is ignored.

The retained G11N literal grammar contains additional non-admitted expected
forms that can occur under an otherwise valid bound canonical equality,
including at minimum:

```text
ast.Constant containing bytes, complex, or Ellipsis
non-finite float constants
dict unpacking or a missing dict key
dict/list/tuple/set with a forbidden descendant
set with an unhashable direct or nested member
nested or otherwise non-admitted numeric UnaryOp
literal-name binding whose RHS contains any such form
other ast.expr forms not enumerated by the G11R table
```

Duplicate dict keys are handled separately by G11R, but these other forms are
not. They are neither complete carriers nor rows in the invalid table, so G11R
classifies them as ignored.

That fallback conflicts with retained G11N statements that:

- only genuinely unrelated syntax is ignored;
- an inadmissible candidate attached to a mandatory canonical locator prevents
  `missing`;
- every forbidden expected-side AST family has a hostile classification
  oracle;
- the admitted literal grammar and rejection rules remain unchanged.

For a valid bound canonical equality against a direct bytes Constant, two
interpretations therefore remain:

```text
G11R fallback = ignored, so the occurrence is uncovered and may become missing
retained G11N candidate model = recognized inadmissible candidate, so it must
receive a non-missing classification and cover that occurrence
```

The same split affects nested malformed literals and Names bound to them. It
changes group classification, coverage, provenance, and potentially the root
terminal. This is material and cannot be repaired by an implementation-specific
test fixture.

## Required correction

A new standalone correction must retain G11R's Stage-5 boundary and replace
the fallback with one exhaustive expected-side decision function.

At minimum it must freeze:

1. exact treatment of every admitted complete literal;
2. exact treatment of duplicate-key literal attempts;
3. exact treatment of every non-admitted literal-family node or descendant;
4. exact treatment of all direct non-literal `ast.expr` families;
5. exact one-hop inheritance for a Name's unique earlier assignment RHS;
6. exact behavior for unresolved, imported, ambiguous, later, and cross-scope
   Names;
7. an explicit statement that only assertions outside the shared envelope are
   ignored after root/path admission.

One mechanically simple eligible correction is to classify every direct or
name-bound expected `ast.expr` not admitted as a complete literal and not
otherwise assigned `conflicting`, `runtime_dependent`, or
`source_referenced` as `derived`. The correction must state this normatively
rather than leave it as an inference.

## Privacy, observability, and rollback

This record contains only committed research identities, abstract AST families,
fixed labels, and zero-access claims. It contains no source/test content,
frozen bytes, artifact or fixed-input value, runtime literal, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Observed operations:

```text
committed G11P/G11Q/G11R document reads = 1 / 1 / 1
exact Git commit/parent/path/blob/ancestry checks = performed
existing source/test/frozen-blob reads = 0 / 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11R changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11S only. The authoritative
boundary remains committed G11R with implementation authority false.

## Checks, decision, and next gate

```text
G11P/G11Q/G11R identities and one-path ownership = pass
direct ancestry = pass
Stage-5A/5B root-binding and traversal boundary = pass
unbound versus admitted sanitation terminal = pass
complete carrier grammar = pass
listed invalid candidate rows = pass
coverage/missing/partial and category aggregation = pass for listed rows
exhaustive expected-side partition = fail, material omission
retained G11N inadmissible-candidate behavior = fail for unlisted forms
G11R independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access exhaustive-candidate correction
required afterward = independent check and separate correction anchor
not authorized = source/test implementation, focused pytest, Git execution owner
forbidden = existing/frozen test reads, source, artifacts, fixed inputs,
            Trellis context, and G12
```
