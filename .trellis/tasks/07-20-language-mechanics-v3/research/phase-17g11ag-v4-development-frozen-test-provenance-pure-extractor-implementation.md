# Phase-17G11AG V4 development frozen-test provenance pure-extractor implementation

## Decision and implementation status

The G11AF-authorized fresh pure AST literal extractor owner and its invented-
only focused test are implemented. The final focused suite passes without
reading any existing project source/test, frozen test blob, artifact, fixed
input, Trellis context/specification, or runtime data.

```text
implementation status = focused invented-only pass
owner source created fresh = yes
focused test created fresh = yes
authorized frozen test content read = false
Git execution owner authority = false
staging/commit = 0 / 0
```

This phase is implementation evidence only. It does not independently check,
anchor, or freeze the owner/test and does not authorize fixed-test extraction.

## Phase goal, hypothesis, and scope

Goal:

```text
implement the complete ordered G11N/P/R/U/X/Z/AB/AD normative stack as one
capability-minimal pure AST owner and prove it with invented inline bytes only
```

Hypothesis:

```text
the frozen root-binding, exhaustive expression, one-hop Name, import-header,
expression-local, projection, sanitation, and terminal-stage contracts can be
implemented without importing or executing tested code and without adapting to
either fixed test fixture
```

Authorized changed paths are exactly:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11ag-v4-development-frozen-test-provenance-pure-extractor-implementation.md
```

Only committed research documents and Git metadata were read before creation.
After creation, only these two new Python files were reread and edited.

## Authorization identity and normative baseline

Implementation authority is the committed standalone G11AF anchor:

```text
G11AF anchor commit = 5fcdb64aef80292a0f846fa4d1b893666011d34a
G11AF parent = 60238e782a2c42e1fd767f5a80c2f6d458aa84ca
G11AF document Git blob = e2a471cffdb2dd2a1309067558c66b2c3f7c1a0a
G11AF changed paths = exactly one added clarification-anchor document
```

The ordered normative implementation stack is:

```text
G11AD > G11AB > G11Z > G11X > G11U > G11R > G11P > G11N
passing verification = G11AE
activation anchor = G11AF
```

Later documents supersede only their explicit correction surfaces. All
unaffected earlier API, schema, locator, classification, projection, privacy,
and capability clauses remain implemented.

## Owner design and implementation

### Capability and public boundary

The owner source begins with exactly two executable imports:

```python
import ast
import math
```

There are no `ImportFrom` nodes, aliases, nested imports, project imports, or
dynamic import surfaces. `__all__` is the exact one-item tuple containing only
`extract_frozen_test_provenance`.

The public callable has the exact positional-only bytes/bytes/dict signature.
Wrong bound argument types return the first parameter-ordered fixed result.
Wrong arity or keyword use remains Python argument-binding behavior outside the
three-argument body contract. Every successfully bound three-argument call
normalizes private exceptions and returns one content-safe exact dict.

### Exact ten-stage machine

The implementation owns and calls each frozen private seam at most once:

```text
_validate_argument_types
_validate_metadata_attestation
_decode_and_parse_evaluator
_decode_and_parse_publisher
_collect_and_sanitize_candidate_graph
_resolve_evidence
_classify_all_groups
_select_semantic_terminal
_build_public_result
_sanitize_public_result
```

Metadata completes before decode. Evaluator decode/parse precedes publisher.
Stage-5 sanitation precedes evidence resolution. All five groups classify
before the semantic terminal is selected. Public sanitation can replace a
pending semantic result with minimal sanitation. Unexpected exceptions at any
seam return the minimal internal result with metadata only after Stage 2.

### Stage-5A lexical and import headers

The header owner models module, function, async-function, and class retained
scopes without line/column precedence. It records deterministic occurrence
order, assertions, direct/branch-local bindings, parameters, definition names,
Assign/AnnAssign/AugAssign/Delete/unpack targets, For/AsyncFor targets,
With/AsyncWith targets, exception targets, match-pattern targets, ordinary
NamedExpr targets, and Import/ImportFrom aliases.

Import projection implements dotted first-component binding, aliases,
multi-alias competition, relative ImportFrom aliases, direct-body earlier
eligibility, branch-local ambiguity, full-scope competition, and conservative
earlier-star ambiguity. It never imports or examines a module value.

Lambda parameters, comprehension/generator targets, and every NamedExpr target
under an expression-local Lambda/ListComp/SetComp/DictComp/GeneratorExp ancestor
are excluded from enclosing retained-scope competition. The same ancestor
context is used by recursive classification, restores on exit, and cannot leak
into siblings.

### Stage-5B root and candidate admission

Roots bind only through earlier exact same-scope one-comparator equalities for
registered `schema` or `event` discriminators. Direct registered strings and
eligible earlier scalar-name bindings are admitted. Later, incompatible,
cross-scope, wrong-kind, noncanonical, shallower, and deeper paths are ignored
without traversing the expected expression.

After valid binding, the exact chained-string-subscript path must normalize to
one of 26 unique mandatory locators. Only then does candidate-graph sanitation
traverse the direct expected expression or one eligible whole-side Name RHS.
Combined depth, node, container, string, int, control-character, and URL limits
return minimal sanitation before classification.

### Literal and exhaustive expression classification

The complete grammar implements exact None/bool/int/finite-float/str scalars,
direct numeric UAdd/USub, tuple/list/dict/set topology, exact typed equality,
dict insertion order, duplicate exact typed dict-key conflict, recursive
hashability, signed-zero and lowercase float-hex identity, and deterministic
non-semantic set serialization.

Every admitted expected expression is exhaustively classified as complete,
conflicting, runtime-dependent, source-referenced, or derived. Recursive
precedence is conflict before runtime before source before derived. AST
intermediary records are traversed so Call keyword values, Lambda defaults,
comprehension targets/iterables/guards/elements, and nested expression fields
cannot disappear from classification.

Only a whole expected-side Name may follow one eligible same-scope assignment
RHS, exactly one hop. Names inside that RHS and Names under direct non-Name
roots are terminal import-header leaves and never substitute assignment values,
participate in hash/equality, or contribute name provenance. Every Name inside
an expression-local subtree is immediately runtime-dependent and invokes no
import or assignment lookup.

### Resolution, coverage, and group classification

The resolver collapses exact-equal same-blob claims, merges evaluator before
publisher, retains both-role authority for matching dual claims, and reports
typed conflicts without role preference. Direct carriers contribute
`literal_assertion`; only complete eligible whole-side Names contribute
`same_blob_literal_name`.

Coverage counts all admitted complete and invalid candidates by mandatory
occurrence. Classification uses the exact precedence:

```text
conflicting
runtime_dependent
source_referenced
derived
partial
missing
complete
```

All five groups classify before the first group-order terminal is selected.
The shared `schedules` locator is resolved once, supplies both owning groups,
and makes both conflicting when incompatible.

### Public projection and sanitation

Success emits the exact root, metadata, group, zero, and false schemas. Literal
nodes are fully tagged; float values use only `value_hex`; paths use tagged
preorder indices; dict key order is retained. Four groups retain only mandatory
target values. Nested aggregate sections receive schema-only projection with
keys/topology/type markers but no non-key scalar values.

Public sanitation validates exact root/group/key order, metadata, terminal
coherence, first-failed group, authority/blob values, tagged literal schemas,
tagged paths, type/key-order records, literal-derived record replay, scalar and
container limits, URL/control policy, zero/false maps, and leakage fields.
Canonical literal dict keys remain data-schema keys and are not confused with
owner control fields.

Every root failure empties all three contract maps and all authority fields in
all five groups. Post-parse group classification and provenance categories may
remain, but no partial literal payload is disclosed.

## Focused invented-only test design

The focused test imports exactly:

```text
ast
inspect
pytest
the exact new pure-owner module
```

All evaluator/publisher sources are constructed as inline invented bytes.
There are no file paths, fixture loaders, Git readers, subprocesses,
credentials, external project imports, or existing test imports.

The final 100-test matrix covers:

- complete all-five-group direct literal, same-blob Name, mixed provenance,
  scalar-name discriminator, matching dual-blob, and shared-schedules paths;
- exact root/group/zero/false schemas, tagged values/paths, dict order,
  bool/int/float distinctions, signed zero, exact versus schema-only projection,
  and absence of invented aggregate leaf sentinels;
- positional-only API, exact argument types, metadata missing/extra/order/type/
  value/key-subclass/value-subclass mutations, syntax order, and parse counts;
- missing, partial, derived, source-referenced, runtime-dependent, conflicting,
  success, sanitation, internal, coverage, provenance, and group precedence;
- exhaustive direct expression families, malformed literal/unary/container
  forms, duplicate keys, recursive keyword/default/comprehension conflicts,
  whole-side Name states, nested no-substitution, and imported nested controls;
- dotted/aliased/relative imports, duplicates, later imports, branch imports,
  star behavior, assignment/NamedExpr/control-binding competition, function
  parameter ownership, and expression-local exclusion/restoration;
- unbound/later/wrong-kind/incompatible/cross-scope ignore behavior versus bound
  depth/node/container/string/int/control/URL sanitation;
- every exact private seam throwing, metadata-copy timing, minimal placeholders,
  public-sanitation override of pending failure/success, and deep tagged-schema
  mutation rejection;
- static owner imports/capabilities/private seams/public surface and exact
  focused-test import boundary.

## Authorized command and test chronology

The only executed test command was repeated as authorized:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

Observed iterations:

```text
iteration 1 = 59 passed, 6 failed
iteration 2 = 66 passed
iteration 3 = 77 passed
iteration 4 = 99 passed
iteration 5 = 99 passed, final confirmation after G11AG record creation
iteration 6 = 100 passed, main-thread review after canonical float-hex hardening
```

The six first-iteration failures were test-oracle construction corrections,
not implementation contract relaxations:

1. an exact empty dict is metadata-identity failure, while argument-type hostile
   coverage requires a dict subclass;
2. direct Attribute/Subscript expressions with unresolved nested base Names are
   runtime-dependent under G11X precedence; imported-base controls retain
   source-referenced behavior;
3. BoolOp and IfExp expected expressions require parentheses so the outer
   assertion remains the frozen one-comparator equality envelope.

After the first green run, implementation audit added recursive AST-intermediary
coverage, retained control-binding headers, exact metadata key type ordering,
literal-key leakage context, deep tagged public schema validation, replay of
type/key-order records, and semantic terminal coherence. Each addition received
new hostile regression tests before the 99-test pass.

Main-thread review then found that the public float-tag validator checked only
lowercase shape, prefix and exponent-marker presence. That was weaker than the
frozen requirement that `value_hex` be exact canonical finite `float.hex()`
output. Before staging or independent review, the implementation was tightened
to parse with exact built-in `float.fromhex`, require a finite value, and
require lowercase round-trip equality with `float.hex()`. A new public-
sanitizer hostile mutation proves that a shaped but noncanonical float string
fails closed. The exact focused command then passed 100 / 100.

No broad pytest, py_compile, coverage, fixture reader, publisher, evaluator,
study, artifact regression, or existing project test was run.

## Privacy, observability, and forbidden-access accounting

The source and test contain only protocol constants, abstract AST rules, and
invented inline data. The research record contains no source/test snippet from
an existing file, frozen content, artifact value, raw runtime record, chat or
private identifier, prompt, URL from runtime evidence, secret, search evidence,
or model output.

Observed implementation-phase operations:

```text
committed research-document reads = G11N/P/R/U/X/Z/AB/AD/AE/AF and one schema-name research reference
Git metadata checks = G11AF commit/parent/path/blob and committed research paths
existing project source reads = 0
existing project test reads = 0
worktree/frozen authorized test reads = 0 / 0
superseded/adjacent test blob reads = 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
network/model/QQ operations = 0 / 0 / 0
owner process/subprocess calls = 0 / 0
authorized focused pytest runner invocations = 6
broad pytest/py_compile/coverage = 0 / 0 / 0
staging/commit = 0 / 0
```

The only project import executed by pytest was the newly created owner imported
by its newly created focused test. The owner itself imports only `ast` and
`math`.

## Known limitations and claim boundary

The focused pass proves the invented normative contract implementation only.
It does not prove that either authorized frozen test contains every canonical
locator, that fixed extraction will pass, that an execution owner is correct,
or that any terminal artifact, protocol, model, human, runtime, or production
claim succeeds.

The implementation has not been independently checked or source/test frozen.
No fixed test content read, Git execution owner, preflight, supplement, protocol
redraft, or G12 work is authorized by this pass.

## Rollback and next gate

Before an implementation commit, rollback is deletion of exactly the three
G11AG changed paths while retaining committed G11AF. No destructive repository
rollback is required or authorized.

The exact retained pre-implementation rollback point is:

```text
5fcdb64aef80292a0f846fa4d1b893666011d34a
```

The sole next gate is an independent implementation check after the future
G11AG implementation commit. That checker may read only the two new files,
committed research documents, and Git metadata; it must not modify the owner or
test, read fixed content, or collapse the later implementation-anchor and
source/test-freeze phases.

```text
next phase = independent pure-owner implementation and focused-test check
current fixed test content authority = false
Git execution owner authority = false
protocol redraft = unauthorized
G12 = unauthorized
```
