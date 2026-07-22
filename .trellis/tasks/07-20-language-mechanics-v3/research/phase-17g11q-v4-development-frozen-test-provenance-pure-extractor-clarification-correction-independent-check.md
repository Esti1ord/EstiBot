# Phase-17G11Q V4 development frozen-test provenance pure-extractor clarification correction independent check

## Independent-check decision

Committed Phase-17G11P fails this documentation-only independent check. It
correctly repairs the owner import allowlist, most of the terminal state
machine, and assignment-only provenance. Two material ambiguities remain at
the Stage-5 candidate boundary and at the distinction between a complete
evidence carrier and a classifiable invalid candidate.

```text
G11P independent-check decision = fail closed
G11O three findings fully closed = false
G11P modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
invented focused tests = unauthorized
fixed test content authority = false
```

The remaining choices are observable. For the same invented AST, conforming
implementations can still disagree between `sanitization`, `missing`, and one
of `runtime_dependent`, `source_referenced`, or `derived`. Invented tests would
therefore certify the implementation author's interpretation rather than one
uniquely frozen protocol.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11P closes every G11O finding and
uniquely freezes the corrected pure-extractor and invented-test behavior
```

Hypothesis:

```text
G11P is sufficient only if candidate admission, pre-resolution sanitation,
invalid expected-side classification, and every terminal transition have one
mechanically reproducible interpretation under the retained G11N contracts
```

Scope was limited to the committed G11N, G11O, and G11P research documents
and exact Git commit, parent, changed-path, document-blob, and direct-ancestry
metadata for those records. No source, test, frozen test blob, artifact, fixed
input, receipt, result, failure target, Trellis context, runtime value, or
implementation was read, imported, executed, or changed.

## Committed identity and ownership evidence

```text
G11N clarification commit = 7d86fd128e71349bd617e304cfba7480ed854612
G11N parent = bce90faff9d0812858ab9df2ffecdb269c78661c
G11N document Git blob = 23e0c357ff45724d70ddd786b1a0ba36c2340580
G11N changed paths = exactly one added clarification-decision document

G11O failed independent-check commit = 7675fa824f98abe8dfdcb2fc7ee84dc63ebee771
G11O parent = 7d86fd128e71349bd617e304cfba7480ed854612
G11O document Git blob = 6b1cfdb13a9be912c178357192cefa637ba15fff
G11O changed paths = exactly one added independent-check document

G11P correction commit = 8ccd281e19e2a68d0df8a3d44b246e5b2dcf442a
G11P parent = 7675fa824f98abe8dfdcb2fc7ee84dc63ebee771
G11P document Git blob = c5a2b55a95ed6b9108f42243599556f9ff212b07
G11P changed paths = exactly one added clarification-correction document

G11N -> G11O direct ancestry = pass
G11O -> G11P direct ancestry = pass
```

G11P is correctly isolated after the failed G11O check and does not modify an
earlier record. G11Q intentionally does not prewrite its own future commit or
document blob.

## Corrections that pass

### Exact owner import oracle

G11P removes the contradictory four-module/unqualified-absence combination.
The owner oracle now requires exactly two module-scope `ast.Import` nodes,
first unaliased `ast` and then unaliased `math`, with zero `ImportFrom`, no
nested import, and no other static or dynamic import surface. `inspect` is
explicitly test-only and is not counted as owner capability.

This closes G11O finding 1 sufficiently for the current documentation gate.

### Total terminal skeleton and minimal results

G11P supplies ten ordered stages, exact private seams, early returns for
argument/metadata/syntax failures, pre-classification internal sanitation,
all-five classification before semantic selection, public sanitation after a
pending semantic result, and a final return after which no override exists.

It also freezes exact minimal `sanitization` and `internal` roots, including
fresh `not_evaluated` group placeholders and the metadata-copy condition.
Private stage exceptions are separated from normal sanitizer rejection. This
substantially closes G11O finding 2, subject to the Stage-5 admission finding
below.

### Equality-only provenance and retained schemas

G11P correctly deletes direct assignment evidence. Assignment is binding-only,
root identity is established only by an earlier equality assertion, and the
two retained provenance categories are exactly:

```text
literal_assertion
same_blob_literal_name
```

The positional-only public API, metadata schema, finite-float and narrow-unary
rules, recursive set restrictions, 27 locator occurrences and 26 unique
locators, shared `schedules` rule, projection/privacy boundary, eight-key group
schema, zero/false maps, and pure-owner/downstream separation remain retained.

The whole-canonical-locator equality rule also removes semantic inspection of
sample intent: an equality against the entire canonical path is the mechanical
exhaustiveness claim. This is a valid correction direction, subject to the
invalid-candidate grammar finding below.

## Material finding 1: Stage-5 sanitation precedes the root-binding fact needed to recognize a candidate

G11P Stage 5 collects every equality whose actual-side shape *could become* a
whole locator after Stage-6 root binding and canonical resolution. It applies
all internal depth, node, container, string, integer, control, URL, and leakage
limits before Stage 6. A normal limit failure immediately returns the minimal
`sanitization` result.

The retained G11N locator contract, which G11P says is unchanged, instead
requires an earlier same-scope schema/event assertion before a root is bound.
It also says only syntax attached to a recognized canonical locator is a
candidate issue, that an unbound root is inadmissible, and that unrelated test
syntax is ignored.

Consider this abstract invented shape:

```text
an equality has the exact chained-string-subscript segments of one mandatory
locator, but its root has no earlier schema/event binding, and its expected
side exceeds one frozen internal sanitation limit
```

Two implementations remain possible:

```text
implementation A:
  Stage 5 treats the carrier shape as potentially canonical, normalizes the
  oversized expected graph, and returns sanitization before root resolution

implementation B:
  collection first establishes that no earlier root binding exists, treats the
  equality as unrelated/inadmissible, ignores its expected graph, and later
  classifies the affected group as missing
```

Both interpretations follow part of the committed text. G11P does not say
whether root-binding eligibility may be resolved inside Stage 5, whether an
unbound carrier-shaped equality enters the bounded graph, or whether sanitation
is allowed to observe a graph that Stage 6 would discard.

This is material because it changes the public terminal, failed group, metadata
retention context, and whether all groups remain `not_evaluated`. It also means
the otherwise total stage machine does not yet have a unique input boundary.

The correction must freeze one of these models explicitly:

1. Stage 5 performs a bounded, exact root-binding/canonical-path admission pass
   before traversing any expected graph, with all unbound roots ignored; or
2. every carrier-shaped path is deliberately sanitation-relevant even when
   later unbound, explicitly superseding G11N's unrelated-syntax rule.

It must also state the corresponding hostile oracle for unbound, later-bound,
wrong-record-kind, and noncanonical roots with oversized expected graphs.

## Material finding 2: the sole carrier grammar excludes expressions that retained classification requires the owner to classify

G11P calls this the sole recognized evidence carrier:

```text
one exact whole-canonical-locator equality whose expected side is either
one complete admitted literal tree or one eligible same-scope literal binding
```

That grammar excludes an expected-side `Call`, `Attribute`, forbidden
`Subscript`, `BinOp`, and unresolved `Name`. G11P nevertheless retains G11N's
requirement to classify those exact expected-side forms as
`runtime_dependent`, `source_referenced`, or `derived`. Its corrected category
section also says direct derived/source/runtime candidate expressions use the
`literal_assertion` carrier category, while an unresolved name is
`runtime_dependent` but receives no `same_blob_literal_name` category.

The mechanical `missing` and `partial` section adds a second undefined phrase,
`recognized carrier issue`, but never freezes its exact AST grammar or its
relationship to the sole recognized carrier. It says both that:

```text
missing = zero mandatory locators have a recognized whole-equality carrier
```

and that a forbidden expected side can control the group with a higher
classification. For an exact canonical-path equality against an unresolved
name, the text therefore permits both:

```text
not a carrier under the sole carrier grammar -> missing
recognized invalid candidate under retained G11N rules -> runtime_dependent
```

The same ambiguity affects `Attribute` and `BinOp`, and affects coverage and
`ast_provenance_categories` as well as the root terminal. Naming a hostile test
for each family does not define the mechanical admission rule that the test and
owner must share.

The correction needs two non-overlapping grammars:

```text
complete claim carrier = exact whole-locator equality plus admitted direct
literal or eligible literal binding

invalid candidate carrier = exact whole-locator equality plus one explicitly
enumerated forbidden expected-side family, with exact category, coverage, and
provenance consequences
```

It must then define `missing` as the absence of both complete carriers and
invalid candidate carriers, and define `partial` by exact mandatory-occurrence
coverage after higher-precedence invalid candidates are considered. An
unresolved name must be placed explicitly in the invalid-candidate grammar,
independent of spelling.

## Residual-risk checks that did not become separate findings

The following were actively reviewed:

- private-stage patching is compatible with the one-item public `__all__`;
  tests may address private seams through the exact owner module without
  expanding the public API;
- `inspect` remains confined to the focused test and is not an owner import;
- the optional module docstring plus first-two-executable-statement rule gives
  the import AST oracle a determinate module-body location;
- normal sanitizer rejection and thrown sanitizer exceptions have distinct
  `sanitization` and `internal` outcomes;
- the minimal result is frozen as caller-independent exact built-in data and
  does not consume the rejected graph or exception detail.

The absolute no-body-exception contract necessarily assumes ordinary Python
allocation succeeds. G11P does not authorize patching a non-seam minimal-result
constructor, and no additional ordinary, caller-controlled exception path was
identified in the document-only model. This is not a separate finding.

## Impact on G11O findings

```text
1. import oracle = closed
2. terminal precedence = stage order and minimal schemas closed, but Stage-5
   candidate admission versus sanitation remains open
3. whole-section completeness = equality marker direction closed, but the
   complete-carrier versus invalid-candidate grammar remains open
4. fixture-like spelling heuristic = closed; unresolved names are spelling-blind
```

Therefore:

```text
G11O findings fully closed = false
invented positive oracle uniquely implementable = false
invented hostile oracle uniquely implementable = false
fresh pure-owner implementation after G11P = unauthorized
```

## Privacy, observability, and rollback

This document contains only protocol labels, committed research identities,
abstract AST counterexamples, fixed terminal labels, and zero-access claims.
It contains no source/test content, frozen blob bytes, artifact/fixed-input
value, runtime literal, metric/sample row, chat/private identifier, prompt,
URL, secret, search evidence, or model output.

Observed G11Q operations are exactly:

```text
committed G11N/G11O/G11P document reads = 1 / 1 / 1
exact Git commit/parent/path/blob/ancestry metadata checks = performed
existing source/test reads = 0 / 0
authorized/superseded test blob reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test/data changes = 0 / 0 / 0
G11P changes = 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of this G11Q document only. The last
authoritative boundary remains committed G11P, whose implementation authority
is still false pending a passing check and separate anchor.

## Checks, decision, and next gate

```text
G11N commit/parent/blob/one-path ownership = pass
G11O commit/parent/blob/one-path ownership = pass
G11P commit/parent/blob/one-path ownership = pass
G11N -> G11O -> G11P direct ancestry = pass
exact two-import owner AST oracle = pass
focused-test import separation = pass
ten-stage short-circuit skeleton = pass
minimal sanitization/internal result schemas = pass
post-return non-override rule = pass
Stage-5 candidate admission before root binding = fail, material ambiguity
assignment-is-binding-only correction = pass
whole-locator equality as exhaustiveness marker = pass in direction
complete carrier versus invalid candidate grammar = fail, material ambiguity
two-category provenance schema = pass in isolation, ambiguous for invalid candidates
retained finite-float/unary/set/locator/projection/privacy/API contracts = pass
G11P independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access correction addressing both G11Q findings
required afterward = independent check and separate correction anchor
not authorized = pure-owner source/test implementation, focused pytest, or Git execution owner
forbidden = existing/frozen test reads, source reads, artifacts, fixed inputs,
            Trellis context, protocol redraft outside the correction, and G12
```

The next correction must not edit G11P. It must define the Stage-5 admission
boundary and the invalid-candidate carrier grammar before implementation can
resume. If its independent check passes, a separate anchor must bind the exact
correction and check commits/document blobs before any fresh pure-owner source
or invented focused test is created.
