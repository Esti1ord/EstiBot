# Phase-17G11R V4 development frozen-test provenance pure-extractor candidate-admission correction

## Candidate status and correction boundary

This standalone pre-access correction addresses only the two material findings
in committed Phase-17G11Q. It does not edit G11N, G11O, G11P, or G11Q and does
not reopen any G11P clause that G11Q passed.

```text
G11P correction = retained as committed evidence
G11Q independent-check failure = retained
G11R state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
invented focused test authority = false
fixed test content authority = false
```

This phase is documentation-only. It authorizes no source, test, frozen blob,
artifact, fixed input, Trellis context, import, compile, execution, or pytest
access.

## Goal, hypothesis, and scope

Goal:

```text
freeze one exact Stage-5 root-admission boundary and two mutually exclusive
whole-equality candidate grammars so every invented AST has one sanitation,
coverage, classification, provenance, and terminal outcome
```

Hypothesis:

```text
a header-only root-binding pass before expected-graph traversal, followed by
an exact complete-claim versus invalid-candidate partition, removes the last
observable implementation choices without weakening G11N/G11P privacy or
literal-provenance contracts
```

Scope is limited to committed G11P/G11Q research documents and their exact Git
identities. No implementation, existing or frozen test content, artifact,
fixed input, runtime data, or project context is used to choose this grammar.

## Exact committed inputs and lineage

```text
G11P correction commit = 8ccd281e19e2a68d0df8a3d44b246e5b2dcf442a
G11P document Git blob = c5a2b55a95ed6b9108f42243599556f9ff212b07

G11Q failed independent-check commit = f45b3006ac83f10b8c86ad32f4632a1a38c531d9
G11Q document Git blob = e3185494cc9faed11792f4eedef3daeb1b43272a

G11Q direct parent = 8ccd281e19e2a68d0df8a3d44b246e5b2dcf442a
G11P -> G11Q direct lineage = pass
```

Both inputs add exactly one standalone research record. G11R does not prewrite
its own future commit or blob.

## Normative supersession table

Only these rows supersede G11P. All unlisted G11P clauses and all retained
G11N contracts continue unchanged.

| G11Q finding | G11P text superseded | G11R replacement |
| --- | --- | --- |
| Stage-5 admission before root binding | Collection of paths that could become canonical after Stage 6, with sanitation before the binding fact is fixed | Stage 5 performs a header-only binding/index pass first; it traverses an expected graph only after the same-scope root is already bound and the exact path is canonical for that record kind |
| Complete carrier versus invalid candidate | One complete-carrier grammar plus an undefined `recognized carrier issue` | Two closed and mutually exclusive grammars: `complete_claim_carrier` and `invalid_candidate_carrier` |
| Missing and partial coverage | Counts only a loosely named recognized whole-equality carrier | Counts the union of complete and invalid candidate carriers by exact mandatory occurrence |
| Invalid-candidate provenance | Direct invalid expressions were mentioned but Name behavior and category aggregation were incomplete | Direct non-Name candidate expressions use `literal_assertion`; only eligible literal-bound Names use `same_blob_literal_name`; every other Name contributes no provenance category |
| Hostile tests | No exact unbound-root sanitation oracle or complete invalid-candidate matrix | Exact wrong/unbound/later-bound root tests and one outcome per forbidden expected-side family |

No import, public API, metadata, literal encoding, projection, group order,
terminal label, minimal-result schema, downstream gate, or privacy field is
changed.

## Correction 1: exact Stage-5 two-pass admission

### Stage order remains ten stages

G11P's ten-stage order and exact private seams remain unchanged. Stage 5 is
still `_collect_and_sanitize_candidate_graph`; G11R freezes its internal order
without creating a new public or patchable seam:

```text
Stage 5A = header-only lexical indexing and root binding
Stage 5B = bound canonical carrier admission and expected-graph sanitation
```

Stage 5A must complete before Stage 5B touches any non-binding expected graph.
Stage 5A and 5B are one call to the existing Stage-5 seam and each runs once.

### Stage 5A: header-only lexical index

Stage 5A walks each parsed module in the retained lexical source order and
builds only bounded structural headers:

- lexical scope identity and nested-scope boundaries;
- statement order within each scope;
- binding names and binding statement kinds;
- for `ast.Assign`, target count, exact `ast.Name` target spelling, and the
  top-level RHS node kind, without recursively traversing a non-scalar RHS;
- one-comparator `ast.Eq` assertion orientation and chained-string-subscript
  segment tuples, without recursively traversing a non-binding expected side;
- function/class/import/parameter/reassignment facts needed to invalidate a
  same-scope literal-name binding.

The header index stores no source fragment, line/column, comment, docstring,
AST dump, path, rejected value, or unbounded descendant graph. The retained
candidate-literal depth, total-node, container, string, integer, control, URL,
and leakage limits do not inspect an expected graph until Stage 5B admits its
locator. G11R adds no whole-module AST-node limit and does not reinterpret an
ignored expected graph as candidate data merely because `ast.parse` already
constructed its AST nodes.

### Exact root binding in Stage 5A

A root is bound only by an earlier same-scope assertion with all of these
properties:

```text
one ast.Assert
one ast.Compare
one ast.Eq and one comparator
exactly one side is root["schema"] or root["event"]
the other side is either an exact registered ast.Constant string or an exact
Name whose unique earlier same-scope assignment RHS is that exact registered
ast.Constant string
```

The binding value must establish exactly one retained record kind. A direct
non-string expression, an unregistered string, any non-Constant assignment
RHS, later assignment, reassignment, branch-local assignment, import/parameter/
function/class binding, nested/enclosing-scope name, ambiguous orientation, or
later discriminator does not bind the root.

Because every registered discriminator is one exact bounded string, Stage 5A
never needs to traverse a container or general expression to bind a root.
Assignment content cannot bind a root except when the assertion consumes the
eligible scalar-name binding. Bare assignments remain non-evidence.

If incompatible earlier discriminator assertions attempt to bind the same root
in one scope, that root is invalid and supplies no canonical candidate carrier.
No later assertion repairs or replaces it.

### Stage 5B: admission before traversal

For each non-discriminator equality, Stage 5B performs these checks in order:

1. the assertion has exactly one `Eq` and one comparator;
2. exactly one side has the exact retained chained-string-subscript shape;
3. the root was validly bound earlier in the same lexical scope by Stage 5A;
4. the segment tuple normalizes to exactly one mandatory canonical locator for
   that bound record kind;
5. the other side matches one of the two candidate grammars below.

Only after checks 1 through 4 pass may Stage 5B recursively inspect, normalize,
or sanitize the expected side or its referenced eligible assignment RHS.

An unbound root, later-bound root, wrong-record-kind path, incompatible root,
noncanonical shallower/deeper path, or cross-scope binding is ignored in full.
Its expected side is not traversed for candidate-literal sanitation and cannot
produce `sanitization`, a classification, coverage, or provenance. This
explicitly retains G11N's rule that unrelated or inadmissible syntax is ignored.

G11R adds no parsed-AST total-node ceiling. The retained total-node ceiling
applies only to the admitted combined candidate-literal graph. An expected
graph attached only to an ignored locator cannot independently cause a
candidate-graph failure.

### Exact terminal consequence

After metadata and both ASTs are valid:

```text
admitted bound canonical candidate graph limit/leakage failure = minimal sanitization
unbound/wrong-kind/noncanonical expected graph limit/leakage content = ignored
unexpected Stage-5 exception = minimal internal
```

Every normal Stage-5 sanitation return still emits five fresh
`not_evaluated` placeholders and the retained metadata copy. Stage 6 and later
stages do not run after that return.

## Correction 2: closed candidate-carrier partition

### Shared assertion envelope

Both candidate types share this exact envelope:

```text
one ast.Assert
test is one ast.Compare
exactly one ast.Eq
exactly one comparator
exactly one side is an entire mandatory canonical locator whose root was
validly bound earlier in the same lexical scope
the other side is the expected side
```

Both-locator, both-expected, non-`Eq`, chained comparison, attribute/call/
computed-key actual side, non-string slice, membership, length, key-view, and
noncanonical shallower or deeper paths match neither candidate type. They are
ignored for classification, coverage, and provenance.

### Complete claim carrier

A `complete_claim_carrier` is the shared envelope plus exactly one of:

```text
direct_literal:
  expected side is one complete admitted G11N literal tree

eligible_literal_name:
  expected side is ast.Name and resolves to exactly one earlier same-scope
  binding-only assignment whose RHS is one complete admitted G11N literal tree
```

The direct form contributes `literal_assertion`. The eligible-name form
contributes `same_blob_literal_name`. It yields a normalized claim eligible for
same-blob collapse, cross-blob merge, typed equality, and conflict detection.

### Invalid candidate carrier

An `invalid_candidate_carrier` is the shared envelope whose expected side does
not form a complete claim carrier and matches exactly one row below. Rows are
tested in this order only to make overlapping Python AST subclasses impossible;
the resulting within-group precedence remains G11P's retained classification
precedence.

| Expected-side form | Classification | Provenance category |
| --- | --- | --- |
| `ast.Name` bound by an import or import alias in the same scope | `source_referenced` | none |
| `ast.Name` whose unique earlier assignment RHS is `Attribute` or expected-side `Subscript` | `source_referenced` | none |
| `ast.Name` whose unique earlier assignment RHS is `Call`, `Lambda`, `Await`, `Yield`, `YieldFrom`, comprehension, or generator | `runtime_dependent` | none |
| unresolved `ast.Name`, later-bound Name, multiply bound Name, branch-local Name, parameter/function/class Name, or Name whose binding is outside the exact scope | `runtime_dependent` | none |
| `ast.Name` whose unique earlier assignment RHS is a non-admitted `UnaryOp`, `BinOp`, `BoolOp`, `IfExp`, `JoinedStr`, `FormattedValue`, or `Starred` expression | `derived` | none |
| direct `Attribute` or expected-side `Subscript` | `source_referenced` | `literal_assertion` |
| direct `Call`, `Lambda`, `Await`, `Yield`, `YieldFrom`, comprehension, or generator | `runtime_dependent` | `literal_assertion` |
| direct non-admitted `UnaryOp`, `BinOp`, `BoolOp`, `IfExp`, `JoinedStr`, `FormattedValue`, or `Starred` expression | `derived` | `literal_assertion` |

An assignment RHS made invalid by duplicate dict keys is a complete literal
attempt with `conflicting` classification and no name provenance category. A
direct literal with duplicate exact typed dict keys is also `conflicting` and
contributes `literal_assertion`. This retains G11N's duplicate-key rule without
pretending that the overwritten Python value was executed.

Every expected-side AST form not present in the complete grammar or table is
not a candidate carrier. It is ignored rather than guessed into a category.
No spelling, fixture/test/helper naming, comment, docstring, or size heuristic
participates.

### Exclusivity and one classification per occurrence

For one assertion occurrence:

```text
complete_claim_carrier xor invalid_candidate_carrier xor ignored
```

It can never occupy two branches. A complete claim may later conflict with
another complete claim for the same locator. An invalid candidate never
supplies a normalized value and therefore cannot itself participate in typed
value conflict comparison. If one locator has both a complete claim and an
invalid candidate, both facts enter the group; the retained within-group
precedence selects the highest present classification.

Duplicate exact-equal complete claims collapse as retained. Multiple invalid
candidates for the same locator collapse only for occurrence coverage; all
present classification families remain available to the retained precedence.

## Exact coverage, missing, partial, and precedence

Define `candidate_covered(locator occurrence)` as true when at least one
complete claim carrier or invalid candidate carrier is attached to that exact
mandatory occurrence after root/path admission. Ignored syntax never covers an
occurrence.

For the shared `schedules` locator, one admitted candidate covers its one
unique locator and the corresponding occurrence in both owning groups. Exact
complete-claim compatibility and conflict behavior remain retained.

After Stage 6 resolution and Stage 7 all-five classification:

```text
coverage = absent
  when zero mandatory occurrences in the group are candidate-covered

coverage = incomplete
  when at least one but fewer than all mandatory occurrences are candidate-covered

coverage = complete
  when every mandatory occurrence is candidate-covered

classification = missing
  when coverage is absent

classification = partial
  when coverage is incomplete and no conflicting, runtime_dependent,
  source_referenced, or derived candidate is present

classification = complete
  only when coverage is complete and every contributing carrier resolves to
  compatible complete claims
```

At any coverage level, the retained classification precedence is exact:

```text
conflicting
runtime_dependent
source_referenced
derived
partial
missing
complete
```

Thus one unresolved Name on one mandatory locator in an otherwise absent group
is `runtime_dependent` with `coverage = incomplete`, not `missing` or `partial`.
One direct `BinOp` at every mandatory occurrence is `derived` with complete
coverage. Zero admitted carriers remains `missing`.

## Exact provenance aggregation

The G11P two-category order is unchanged:

```text
literal_assertion
same_blob_literal_name
```

Aggregation is now exact:

- add `literal_assertion` when at least one admitted direct-literal complete
  carrier, direct non-Name invalid candidate, or direct duplicate-key literal
  candidate occurs in the group;
- add `same_blob_literal_name` only when at least one eligible literal-name
  complete carrier occurs in the group;
- every invalid `ast.Name`, including imported, unresolved, later, ambiguous,
  forbidden-RHS, or cross-scope Names, contributes no category;
- filter present categories through the exact order above and emit each once;
- `missing` and every pre-classification minimal placeholder use the empty list.

On any root failure all literal/type/key-order contract maps remain empty as
retained. Categories are diagnostic carrier facts only and reveal no name,
source, value, or rejected expression.

## Corrected invented-only oracle

All G11P positive and hostile tests remain required unless superseded here.

Positive tests must additionally prove:

- an earlier direct registered discriminator binds a root;
- an earlier eligible scalar-name discriminator binds a root;
- Stage 5 does not traverse an oversized expected graph on an unbound,
  later-bound, incompatible, wrong-kind, cross-scope, or noncanonical root;
- the same oversized graph on a valid bound canonical locator returns minimal
  `sanitization` before classification;
- every complete direct and eligible-name carrier produces its exact category;
- mixed direct/name complete claims retain the two-category order;
- every mandatory occurrence covered only by complete compatible claims yields
  `complete`.

Hostile tests must use invented inline bytes to prove:

- unbound/later-bound/wrong-kind/incompatible/cross-scope root plus candidate-
  graph depth, node, container, string, int, control, URL, or leakage breach is
  ignored and cannot return `sanitization`;
- the same breach after valid root/path admission returns minimal
  `sanitization` with five `not_evaluated` placeholders;
- each invalid-candidate table row has exactly its frozen classification,
  coverage, and provenance result;
- unresolved Name is always `runtime_dependent` and category-empty regardless
  spelling;
- direct Call is `runtime_dependent` plus `literal_assertion`, direct Attribute
  is `source_referenced` plus `literal_assertion`, and direct BinOp is `derived`
  plus `literal_assertion`;
- invalid Names never acquire `same_blob_literal_name`;
- both-locator, both-expected, non-`Eq`, chained, membership, length, key-view,
  and noncanonical-path assertions cover no occurrence;
- zero candidates yields `missing`, some clean complete candidates yield
  `partial`, and any present higher invalid classification overrides partial;
- complete coverage containing invalid carriers retains complete coverage but
  never produces classification `complete`;
- a complete claim plus an invalid candidate at one locator applies the frozen
  group precedence without treating the invalid candidate as a value conflict.

No test may read an existing/frozen test, import another project module, or
weaken the exact G11P owner/test import boundaries.

## G11P clauses retained without modification

The following remain exactly authoritative after this correction:

- exact owner imports: unaliased module-scope `ast`, then `math`, and zero
  `ImportFrom` or unauthorized/dynamic import capability;
- the focused-test-only `ast`, `inspect`, `pytest`, and exact-owner import
  boundary;
- one-item `__all__`, one public positional-only bytes/bytes/dict callable,
  argument-binding boundary, and no body exception disclosure;
- exact metadata identity, root result schema, group order, terminal set,
  minimal sanitation/internal schemas, metadata-copy condition, and fresh
  placeholders;
- total ten-stage short-circuit machine, private seam names, Stage-8 pending
  semantic selection, Stage-9 public sanitation, and post-return finality;
- finite scalar grammar, narrow numeric unary, `float.hex()` identity, signed
  zero, tuple/list/dict/set topology, hashability, deterministic set encoding,
  and duplicate-key conflict rule;
- lexical isolation, assignment-is-binding-only, equality orientation, exact
  canonical locator lists, 27 occurrences/26 unique locators, and shared
  `schedules` compatibility rule;
- evaluator-before-publisher merge, exact typed equality, group precedence,
  eight-key group records, tagged paths, projection, sanitation, privacy,
  zero/false maps, and no partial payload on root failure;
- pure owner versus later Git execution owner, preflight, fixed reads, final
  supplement, and G12 separation.

## Privacy, observability, and rollback

This document contains only protocol labels, committed research identities,
abstract AST grammar, fixed classification labels, and synthetic hostile-test
requirements. It contains no source/test content, frozen blob bytes, artifact
or fixed-input value, runtime literal, metric/sample row, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Current G11R operations are exactly:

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

While uncommitted, rollback is deletion of this G11R document only. The last
authoritative boundary remains committed G11Q fail-closed evidence.

## Checks and next gate

The required topology is:

```text
G11R standalone correction commit
  -> independent G11S document and Git check
  -> separate G11T correction anchor binding both exact commits and blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

The independent check must verify G11P/G11Q identities and direct lineage,
G11R one-path ownership, the exact Stage-5A/5B boundary, root-binding grammar,
the absence of a new whole-AST limit and exact candidate-graph sanitation boundary, carrier partition,
coverage/missing/partial rules, invalid-candidate classifications, provenance
aggregation, retained G11P clauses, privacy, and zero-access declarations.

Until a passing independent check and separate correction anchor are both
committed:

```text
G11R authority = draft only
pure owner implementation = false
invented focused tests = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
G12 = unauthorized
```

Any remaining disagreement over whether an AST occurrence is ignored,
sanitized, complete, invalid, covered, partial, missing, or category-bearing
must fail closed and require another standalone correction. No implementation
fallback is permitted.
