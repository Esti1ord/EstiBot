# Phase-17G11P V4 development frozen-test provenance pure-extractor clarification correction

## Candidate status and correction boundary

This standalone pre-access correction answers only the three material findings
recorded by committed Phase-17G11O. It retains every unaffected G11N contract
and does not edit or relabel G11N or G11O.

```text
G11N clarification decision = retained as committed evidence
G11O independent-check failure = retained
G11P state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
fixed test content authority = false
```

G11P is documentation-only. It authorizes no source, test, frozen-blob,
artifact, fixed-input, context, import, compile, execution, or pytest access.
Its only rollback while uncommitted is deletion of this candidate path.

## Goal, hypothesis, and scope

Goal:

```text
close the exact import oracle, total terminal stage machine, and mechanical
whole-locator evidence grammar left ambiguous by G11N, without reopening any
G11N contract that G11O passed
```

Hypothesis:

```text
an exact two-import owner allowlist, a total short-circuiting stage machine,
and one equality-only evidence carrier remove the remaining implementation
choices while preserving the frozen literal, locator, projection, privacy,
and downstream boundaries
```

Scope is limited to committed G11N/G11O research documents and their exact Git
commit/document identities. No existing source, existing test, authorized test
blob, artifact, fixed input, Trellis context, receipt, result, failure target,
manifest/development, publisher/study/spent source, selection/final output, or
runtime data is read or changed.

## Exact committed inputs and lineage

```text
G11N clarification commit = 7d86fd128e71349bd617e304cfba7480ed854612
G11N document Git blob = 23e0c357ff45724d70ddd786b1a0ba36c2340580

G11O failed independent-check commit = 7675fa824f98abe8dfdcb2fc7ee84dc63ebee771
G11O document Git blob = 6b1cfdb13a9be912c178357192cefa637ba15fff

G11O direct parent = 7d86fd128e71349bd617e304cfba7480ed854612
G11N -> G11O direct lineage = pass
```

Both commits add only their own standalone research record. G11P does not
prewrite its own future commit or document blob.

## Normative supersession table

Only the rows below supersede G11N. Every unlisted G11N clause remains
normative and is incorporated by reference.

| G11O finding | G11N text superseded | G11P replacement |
| --- | --- | --- |
| Import oracle | Four-module owner allowlist plus an unqualified static absence claim | Exactly two owner `Import` nodes, `import ast` then `import math`; reject every other, aliased, from-style, project, unauthorized, or dynamic import |
| Terminal precedence | Prior ordering lacked a total position for `internal` and both sanitation stages | Total ten-stage machine with pre-classification internal sanitation, all-five classification before semantic selection, and public sanitation overriding only a pending semantic terminal |
| Whole-section completeness | Bare assignments as evidence plus semantic sample/subset inference | Only a one-comparator whole-canonical-locator equality is a recognized carrier; assignment is binding-only; whole equality is mechanically exhaustive |
| Undefined name trigger | An undefined spelling-based runtime-name heuristic | Heuristic deleted; every unresolved expected-side name is `runtime_dependent` regardless spelling |
| Provenance categories | Prior three-value list including an assignment-derived category | Exact filtered order `literal_assertion`, `same_blob_literal_name` |
| Focused tests | Positive bare-assignment evidence oracle and ambiguous forced-helper/import checks | Equality-only positives, binding-only assignment hostiles, exact import AST oracle, and stage-addressed failure injection |

No other terminology, schema, literal encoding, locator, group order, merge
rule, privacy projection, metadata identity, or downstream gate is changed.

## Correction 1: exact owner import oracle

### Owner source import AST

The future owner source module contains exactly two `ast.Import` nodes in the
entire module AST. They are the first two executable module-body statements,
in this exact order:

```python
import ast
import math
```

Each node has exactly one `ast.alias`; its `name` is respectively `ast` or
`math`, and its `asname` is exact `None`. An optional module docstring may
precede them and is not executable capability. No import may occur in a nested
scope.

The exact owner-source static oracle is therefore:

```text
Import node count = 2
Import[0] = one unaliased ast alias at module scope
Import[1] = one unaliased math alias at module scope
ImportFrom node count = 0
all other Import nodes = 0
```

`dataclasses` and `typing` are no longer allowed owner imports. The owner may
use built-in annotations and private built-in containers without them.

### Forbidden import surface

The owner source must contain none of:

- any other `Import` module or multi-alias import;
- every `ImportFrom`, including relative import;
- any alias on `ast` or `math`;
- any project-module, test-helper, repository, plugin, or optional dependency
  import;
- `__import__`, `importlib`, loader/finder/spec APIs, dynamic module-name
  construction, or import through `eval`, `exec`, `compile`, attribute lookup,
  callbacks, or subprocesses.

The hostile capability claim is exactly `no unauthorized or dynamic import
capability`. It is not an assertion that the two required static imports are
absent. Existing G11N prohibitions on filesystem, Git, process, network,
runtime, model, search, QQ, and project capability remain unchanged.

### Focused-test import boundary

The future focused test file has a separate test-only allowlist. It may
statically import:

```text
ast
inspect
pytest
the exact new pure-owner module under test
```

It may import no other project module and may not dynamically import anything.
`inspect` is test-only and may be used solely to obtain the newly implemented
owner source for the static AST oracle. Test-file imports do not become owner
capability and are never counted in the owner two-import assertion.

## Correction 2: total terminal stage machine

### Exact stage order

Python argument binding remains outside the body contract exactly as frozen by
G11N. After three positional arguments bind, the owner executes this total
private stage machine in order:

```text
1. argument type validation
2. metadata identity validation
3. evaluator strict UTF-8 decode and AST syntax parse
4. publisher strict UTF-8 decode and AST syntax parse
5. candidate graph collection plus internal sanitation
6. evidence resolution
7. all-five group classification
8. semantic terminal selection
9. public result build plus public sanitation
10. return
```

A stage either advances once, emits the exact early/minimal result assigned
below and returns, or raises an unexpected private exception that is normalized
to the exact minimal internal result. There is no retry, fallback parser,
pending-error stack, later reclassification, or execution after return.

### Exact private stage seams

The future module owns these private call seams so invented tests can inject a
failure at an exact stage without guessing helper topology:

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

They are private, absent from `__all__`, and confer no extra public API. Each
is entered at most once per successfully bound call. An expected validation or
syntax outcome is returned through its frozen stage transition; a thrown
exception is never interpreted as that expected outcome.

### Stages 1 through 4: fixed early returns

Stage 1 validates exact types in evaluator, publisher, metadata parameter
order. The first mismatch returns the retained
`G11L_EXTRACTION_FAILED:argument_type` result. Stage 2 returns the retained
`G11L_EXTRACTION_FAILED:metadata_identity` result for an exact dict with an
invalid schema or identity.

Stage 3 maps strict evaluator decode or parse failure only to
`G11L_EXTRACTION_FAILED:evaluator_blob_syntax`. Stage 4 maps strict publisher
decode or parse failure only to
`G11L_EXTRACTION_FAILED:publisher_blob_syntax`.

Each of these four returns uses all five exact `not_evaluated` group
placeholders. Metadata is `None` until Stage 2 succeeds; evaluator/publisher
syntax returns contain the fresh validated metadata copy. Once one of these
results returns, Stages 5 through 9 do not run and cannot override it.

### Stage 5: candidate graph and internal sanitation

Stage 5 collects every syntactically eligible one-comparator equality whose
actual-side shape could become a whole chained-subscript locator after Stage-6
root binding and canonical resolution. It normalizes only the candidate literal
graphs needed by the retained G11N grammar. G11N's exact depth, total-node,
per-container, string, integer, control-character, URL, exact-type,
finite-float, recursive hashability, and duplicate-key limits apply here before
evidence resolution or any group classification.

Any expected internal graph schema, type, limit, or leakage failure returns the
minimal sanitization result. All five groups are `not_evaluated`; no group
terminal has yet been selected. Unrelated AST syntax that cannot satisfy this
syntactic carrier envelope is ignored and does not enter the candidate graph.

### Stages 6 and 7: resolution before selection

Stage 6 resolves scope-local literal-name bindings, expected-side provenance,
same-blob collapse, evaluator-then-publisher merge, and exact conflicts. Stage
7 classifies all five groups in the retained frozen order. Both stages operate
only on the already bounded Stage-5 graph.

No group terminal is fixed while either stage is incomplete. An unexpected
exception in Stage 5, 6, or 7 returns the minimal internal result with all five
groups `not_evaluated`, even if an earlier group would otherwise have been
missing or another group had already received an intermediate private
classification. Intermediate private state is never public evidence.

### Stage 8: semantic terminal selection

Only after Stage 7 produces all five classifications does Stage 8 choose a
pending semantic terminal. The retained G11N within-group precedence remains:

```text
conflicting
runtime_dependent
source_referenced
derived
partial
missing
complete
```

The first non-complete group in the retained five-group order controls the
pending group terminal. If every group is complete, the pending terminal is
success. Stage 8 does not return either result; it passes one complete pending
semantic payload to Stage 9.

### Stage 9: public build and sanitation

Stage 9 builds the exact G11N public root and applies exact public schema,
projection, type, key-order, depth, node, container, string, integer, control,
URL, and leakage validation to the complete pending payload.

If expected public validation fails, the pending group terminal or success is
discarded and the owner returns the minimal sanitization result. Public
sanitation is therefore the only expected condition that can replace a fully
selected but not-yet-returned semantic terminal. It does not preserve partial
group diagnostics or payloads.

An unexpected exception from `_select_semantic_terminal`,
`_build_public_result`, or `_sanitize_public_result` returns the minimal
internal result. A normal sanitizer rejection is `sanitization`; a thrown
exception is `internal`. After Stage 10 returns, no later stage exists and no
terminal can be overridden.

## Exact minimal sanitization and internal results

Both minimal results use the retained G11N root key order:

```text
schema
schema_version
status
terminal_code
failed_group
classification
protocol_identifier
metadata_attestation
group_order
groups
zero_counts
false_claims
```

Shared fixed values are:

```text
schema = phase-17g11-v2-pure-extractor-result-v1
schema_version = exact built-in int 1
status = extraction_failed
protocol_identifier = phase-17g11-terminal-artifact-verification-v2
group_order = exact retained five-group list
zero_counts = exact retained all-zero map
false_claims = exact retained all-false map
```

Sanitization-specific values are:

```text
terminal_code = G11L_EXTRACTION_FAILED:sanitization
failed_group = sanitization
classification = sanitization
```

Internal-specific values are:

```text
terminal_code = G11L_EXTRACTION_FAILED:internal
failed_group = internal
classification = internal
```

`metadata_attestation` is a fresh exact validated copy if and only if Stage 2
completed successfully before the failure. Otherwise it is exact `None`.

`groups` is a fresh exact dict in this retained order:

```text
schema_version_contracts
receipt_serialized_contracts
nested_aggregate_schema_contracts
aggregate_fingerprint_section_hash_contracts
schedules_serialized_contracts
```

Every group value is a fresh exact eight-key placeholder:

```text
authoritative_role = None
authoritative_blob = None
builtin_type_contract = fresh empty exact dict
field_key_order_contract = fresh empty exact dict
literal_value_contract = fresh empty exact dict
ast_provenance_categories = fresh empty exact list
classification = not_evaluated
coverage = not_evaluated
```

The minimal-result constructor consumes no candidate, AST, exception, source,
identifier, path, line, literal, or caller-controlled value. Exception class,
message, traceback, helper name, intermediate classification, and rejected
value never cross the public boundary.

## Stage-addressed hostile oracle

Invented tests must patch each exact private stage seam independently to throw
one invented exception and verify:

- exceptions before successful Stage 2 completion return minimal `internal`
  with metadata `None`;
- exceptions after successful Stage 2 completion return minimal `internal`
  with the fresh metadata copy;
- an exception during collection, resolution, or all-five classification
  returns five `not_evaluated` placeholders, never a known/pending group code;
- an exception during semantic selection, public build, or public sanitation
  returns minimal `internal` and discards the pending semantic payload;
- a normal Stage-5 graph-limit rejection returns minimal `sanitization` before
  classification;
- a deliberately malformed invented Stage-9 pending payload produces a normal
  public sanitizer rejection and minimal `sanitization`, overriding pending
  group failure and pending success in separate tests;
- no patched seam is called after an earlier stage has returned.

This replaces the ambiguous one-helper exception test. It does not authorize
reading any existing implementation or test; it freezes the oracle for a later
fresh implementation.

## Correction 3: equality-only mechanical evidence

### Assignment is binding-only

No `ast.Assign` is direct evidence for any canonical locator, group, schema,
event, root section, or contract. G11N's assignment-based structural record
mapping and direct assignment carrier are deleted.

An assignment may serve only as a same-scope expected-value binding. Its exact
retained binding grammar is:

```text
one ast.Assign
exactly one ast.Name target
one complete admitted literal RHS
same lexical scope as the consuming assertion
assignment occurs before that assertion in lexical source order
exactly one binding and no reassignment/shadow conflict in that scope
```

The assignment creates no evidence unless one later recognized whole-locator
equality uses that exact name as its expected side. An unreferenced assignment,
including one containing `schema`, `event`, or a root-section key, is ignored.
Target spelling, prefixes, suffixes, comments, function/test names, and literal
contents never map an assignment directly to a locator.

### The sole recognized complete carrier

The only recognized evidence carrier is the retained exact assertion shape:

```text
one ast.Assert
test is one ast.Compare
exactly one ast.Eq
exactly one comparator
exactly one side is an entire canonical actual-side locator
the other side is either one complete admitted literal tree or one eligible
same-scope literal binding name
```

The actual side must normalize exactly to one entire mandatory canonical
locator. A deeper or shallower path that is not itself in the frozen locator
list, or a call, attribute, computed key, slice, membership expression, length
expression, or key-view expression, is not that locator. Both permitted
orientations remain retained.

Syntactically asserting equality against the entire canonical locator is the
mechanical exhaustiveness marker. The extractor records the exact asserted
contract; it does not infer whether the author informally intended the literal
as a sample. A fully literal dict on the expected side of a whole-locator `Eq`
is therefore complete evidence for that asserted dict contract, regardless of
its size or naming context. Whether later fixed execution agrees with that
assertion is a downstream question, not a provenance classification.

### Root schema and event binding

An actual root becomes record-kind-bound only through an earlier exact
one-comparator equality assertion in the same lexical scope against
`root["schema"]` or `root["event"]`, using a registered exact value under the
retained G11N binding rules. An assignment containing the same scalar or record
never binds a root. No later assertion, enclosing scope, standalone record, or
name spelling can establish the binding retroactively.

### Mechanical missing and partial definitions

Key-list equality, membership, length, subset/descendant, and sample-object
intent are not special classifications. When they do not match the sole
whole-canonical-locator equality grammar, they are not recognized carriers for
that mandatory locator.

After valid candidate collection and evidence resolution:

```text
missing = zero mandatory locators in the group have a recognized whole-equality carrier
partial = at least one but fewer than all mandatory locator occurrences have a recognized whole-equality carrier,
          and no higher-precedence recognized carrier issue controls the group
```

If every mandatory occurrence has a recognized whole equality but an expected
side is derived, source-referenced, runtime-dependent, or conflicting, the
retained higher classification applies. There is no semantic sample/subset
inspection and no required-key envelope beyond the frozen canonical locators.

An unresolved expected-side name is always `runtime_dependent`. Spelling and
similarity to a helper, sample, or constant are irrelevant and are not
inspected.

## Corrected provenance categories and group schema

The eight group-record keys and their order remain unchanged. Only the allowed
category values are superseded. `ast_provenance_categories` is an exact list
filtered from this fixed order:

```text
literal_assertion
same_blob_literal_name
```

`literal_assertion` is present when at least one recognized whole equality for
the group has a direct expected-side expression; admitted direct literal
success and direct derived/source/runtime candidate expressions use this
carrier category. `same_blob_literal_name` is present only when at least one
recognized whole equality uses a uniquely resolved eligible literal binding.
An unresolved name does not acquire that category.

Each category appears at most once. A successful group may contain either or
both categories according to its contributing claims. The former
assignment-derived category is not allowed anywhere. Missing,
pre-classification minimal, and any group without a qualifying carrier use the
empty list.

## Corrected invented-only test oracle

All retained G11N invented tests continue unless superseded below.

Positive tests must now prove:

- all five groups through direct whole-locator equality assertions;
- all five groups through whole-locator equalities whose expected sides are
  eligible earlier same-scope literal bindings;
- mixed direct/name claims produce the exact two-category filtered order;
- a literal binding contributes nothing until referenced by a recognized
  equality;
- a whole-section literal equality is mechanically complete without inspecting
  names, comments, key count, or informal sample intent;
- root schema/event identity is established by an earlier equality assertion,
  never by assignment;
- the exact owner Import AST is two nodes: unaliased `ast`, then unaliased
  `math`, with zero `ImportFrom`;
- the total stage transitions and minimal result schemas are exact.

Hostile tests must now prove:

- bare literal assignments, record-shaped assignments, and unreferenced
  bindings provide zero locator evidence;
- assignment-only root schema/event records do not bind an actual root;
- reassigned, later, nested-scope, forbidden-RHS, or ambiguous bindings do not
  become eligible expected values;
- an unresolved expected-side name is `runtime_dependent` independent of its
  spelling;
- membership, length, key-view, noncanonical deeper-path/subset, chained
  comparison, non-`Eq`, both-locator, and both-expected expressions are not
  complete whole-locator carriers;
- partial is produced only by recognized whole equalities for some, but not
  all, mandatory occurrences after higher classifications are absent;
- every extra/aliased/multi-name/nested import, every `ImportFrom`, every
  project import, and every dynamic import surface is rejected, while the two
  exact static imports pass;
- every private stage exception and both normal sanitation positions obey the
  stage-addressed oracle above;
- no returned early failure is changed by a helper from a later stage.

The focused test file's own allowed imports are checked separately and are
never included in the owner capability count.

## G11N clauses retained without modification

The following passing contracts remain exactly as committed in G11N:

- one public callable, one-item `__all__`, exact positional-only bytes/bytes/dict
  API, and Python-binding boundary;
- exact root schema, key order, terminal-code set, metadata-attestation schema,
  fixed G11J/G11K/G11L identities, and authorized test blob identities;
- strict decode/parse once per blob after metadata validation;
- exact `None`/bool/int/finite-float/str grammar, narrow direct numeric
  `UAdd`/`USub`, `float.hex()` identity, and distinct signed zero;
- tuple/list/dict/set literal composition, duplicate dict conflict, recursive
  set-member hashability, and deterministic non-semantic set serialization;
- lexical-scope isolation, before-use unique literal binding, reassignment and
  shadow rejection, except that assignment is now binding-only;
- exact chained-string-subscript actual locator grammar and unique equality
  orientation;
- five groups, 27 locator occurrences, 26 unique locators, and `schedules` as
  the sole shared locator with conflict affecting both groups;
- evaluator-then-publisher merge, exact typed claim equality, duplicate collapse,
  conflict rules, and all retained group-classification precedence;
- exact eight-key group record, tagged literal-node encoding, tagged preorder
  paths, dict insertion order, list/tuple indices, float type tag, and canonical
  set serialization;
- nested aggregate schema-only projection with no raw value leaves, exact
  mandatory-path literals for the other four groups, and shared schedules
  projection after one compatibility decision;
- root-failure empty contract maps, exact zero/false maps, bounded sanitation,
  control/URL rejection, and prohibition on snippets, identifiers, line
  numbers, AST dumps, exception details, and sensitive runtime material;
- pure result versus later Git execution owner, preflight, fixed reads, and
  final supplement separation.

G11P does not authorize reading the frozen tests to confirm that they contain
recognized whole equalities. That remains the later fixed execution question.

## Privacy, observability, and rollback

This document contains only protocol labels, committed research identities,
abstract AST grammar, fixed terminal labels, and zero-access claims. It contains
no source/test content, frozen blob bytes, artifact/fixed-input value, runtime
literal, metric/sample row, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Current G11P operations are exactly:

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

While uncommitted, rollback is deletion of this single candidate document. The
last authoritative boundary remains the committed G11O fail-closed record.

## Checks and next gate

The required correction topology is:

```text
G11P standalone correction commit
  -> independent document and Git check
  -> separate correction anchor binding both exact commits and document blobs
  -> fresh pure-owner implementation plus invented-only focused tests
```

The independent check must verify exact G11N/G11O identities and lineage, this
document's one-path ownership, the supersession table, exact two-import AST
oracle, total terminal stage machine, minimal results, equality-only carrier,
binding-only assignment, corrected categories, retained G11N clauses, and all
zero-access declarations.

Until the separate correction anchor is committed:

```text
G11P authority = draft only
pure owner implementation = false
invented focused test implementation = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
existing source/test/blob/artifact/context access = unauthorized
protocol redraft = unauthorized
G12 = unauthorized
```

If an independent checker finds any remaining import ambiguity, stage without
a total terminal, non-mechanical evidence rule, undefined name heuristic,
provenance-category inconsistency, or retained-clause contradiction, G11P must
fail closed and a new standalone correction is required. No implementation
fallback is permitted.
