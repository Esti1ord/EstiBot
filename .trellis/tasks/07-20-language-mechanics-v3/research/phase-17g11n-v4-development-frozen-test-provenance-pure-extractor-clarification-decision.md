# Phase-17G11N V4 development frozen-test provenance pure-extractor clarification decision

## Candidate status and decision boundary

This standalone pre-access decision repairs the specification gaps retained by
Phase-17G11M. It freezes a complete candidate contract for the pure AST literal
extractor without reading existing source, existing tests, either authorized
test blob, or any fixed artifact/input.

```text
G11M specification failure = retained
G11N state = draft, uncommitted, non-authoritative
pure owner implementation authority = false
fixed test content authority = false
```

G11N does not itself authorize implementation while it is a draft. It must be
committed as a standalone decision, independently checked in a later standalone
phase, and bound by a later clarification anchor. Only that committed anchor may
restore invented-only pure-owner implementation authority.

## Goal, hypothesis, and scope

Goal:

```text
freeze every observable input, output, evidence-locator, classification,
precedence, sanitization, and hostile-test rule needed to implement one pure
invented-tested AST literal extractor without fixture-specific logic
```

Hypothesis:

```text
an exact field-path evidence grammar plus deterministic literal normalization is
sufficient to distinguish complete literal provenance from missing, partial,
derived, source-referenced, runtime-dependent, and conflicting claims without
executing or importing test code
```

This phase changes documentation only. It does not create source/tests, parse
test bytes, read Git test objects, inspect worktree tests/source, import project
modules, run compile/pytest, access artifacts/fixed inputs, or modify context or
specification files.

## Frozen public owner API

The future module path is exactly:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
```

Its exact public `__all__` is the one-item tuple
`("extract_frozen_test_provenance",)`. The module owns exactly one public
callable with this positional-only signature:

```python
def extract_frozen_test_provenance(
    evaluator_blob: bytes,
    publisher_blob: bytes,
    metadata_attestation: dict,
    /,
) -> dict:
    ...
```

The `/` is normative: all three parameters are positional-only and keywords
are rejected by Python argument binding. A call that successfully binds three
arguments never raises a public exception. The body validates
`type(evaluator_blob) is bytes`, `type(publisher_blob) is bytes`, and
`type(metadata_attestation) is dict`; subclasses and wrong types return the
fixed type-failure result. Wrong arity is a Python binding failure before the
callable body and is outside the three-argument result contract.

Callbacks, readers, paths, repositories, revisions, object IDs, environment
values, clocks, loggers, serializers, keyword policy overrides, `*args`, and
`**kwargs` are not accepted.

The returned root is an exact built-in `dict` with this key order:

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

Fixed root values are:

```text
schema = phase-17g11-v2-pure-extractor-result-v1
schema_version = exact built-in int 1
protocol_identifier = phase-17g11-terminal-artifact-verification-v2
```

Success values are exactly:

```text
status = extraction_passed
terminal_code = G11L_EXTRACTION_PASSED
failed_group = None
classification = complete
metadata_attestation = fresh exact validated metadata copy
group_order = exact five-group list
groups = exact five-group result map
zero_counts = exact pure-owner zero map
false_claims = exact pure-owner false-claim map
```

Failure values are exactly:

```text
status = extraction_failed
terminal_code = one frozen G11L_EXTRACTION_FAILED:* code
failed_group = fixed group identifier, evaluator_blob, publisher_blob,
               metadata_attestation, sanitization, or internal
classification = exact failure classification
metadata_attestation = None until exact metadata validation completes; otherwise fresh validated copy
group_order = exact five-group list
groups = exact five-group result map
zero_counts = exact pure-owner zero map
false_claims = exact pure-owner false-claim map
```

No Python exception, exception text, AST node, literal value, source fragment,
name, path, or internal state crosses the public boundary. An unexpected owner
exception is caught once at the outer boundary and normalized to
`G11L_EXTRACTION_FAILED:internal`.

The pure result is the sanitized literal-provenance payload consumed by the
later frozen Git execution owner. It is not the final G11L supplement and does
not bind future pure-owner, execution-owner, preflight, content-read, Git
ancestry, or execution evidence. Those fields are added only by the later
execution owner after its separately anchored preflight.

## Exact metadata-attestation schema

The attestation is an exact built-in `dict`; subclasses are rejected before
iteration hooks can run. Its root key order is:

```text
schema
schema_version
protocol_identifier
g11j_decision_commit
g11k_independent_check_commit
g11l_anchor_commit
evaluator_test_blob
publisher_test_blob
```

Exact fixed scalar values are:

```text
schema = phase-17g11-v2-pure-extractor-metadata-attestation-v1
schema_version = exact built-in int 1
protocol_identifier = phase-17g11-terminal-artifact-verification-v2
g11j_decision_commit = 0c801dca4740e55fd11579d7e4293d47e7e35ee8
g11k_independent_check_commit = 15fb418e23e93651e0b28d2f8264671fec64f6a4
g11l_anchor_commit = e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
evaluator_test_blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
publisher_test_blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
```

Every key and non-version value is an exact built-in string. Commit/blob fields
must be exact lowercase full 40-hex, nonzero, and equal the fixed values above.
An outer dict subclass returns `G11L_EXTRACTION_FAILED:argument_type`. An exact
dict with missing, extra, reordered, subclassed or wrong-typed keys/values, or
wrong fixed values returns `G11L_EXTRACTION_FAILED:metadata_identity` before
UTF-8 decode or AST parsing. Unvalidated metadata never enters the returned
result; its `metadata_attestation` field is exact `None`.

## Decode, parse, and process order

The owner performs these stages once in this exact order:

1. exact argument-type validation in public parameter order: evaluator,
   publisher, metadata;
2. exact metadata key-order, type, and fixed-value validation;
3. evaluator `decode("utf-8", errors="strict")` once;
4. evaluator `ast.parse` once;
5. publisher `decode("utf-8", errors="strict")` once;
6. publisher `ast.parse` once;
7. evidence collection and five-group classification;
8. pure-result construction, projection, and sanitization.

The first wrong exact argument type returns
`G11L_EXTRACTION_FAILED:argument_type`, with `failed_group` equal to that
parameter name. A metadata argument whose exact type is `dict` but whose
schema, order, key type, value type, or fixed value is wrong returns
`G11L_EXTRACTION_FAILED:metadata_identity`. No decode occurs before all three
argument types and the complete metadata identity pass.

Evaluator decode or parse failure returns
`G11L_EXTRACTION_FAILED:evaluator_blob_syntax`. Publisher decode or parse
failure returns `G11L_EXTRACTION_FAILED:publisher_blob_syntax`. A publisher
failure does not cause a second evaluator parse. There is no retry or alternate
parser. Before both ASTs are valid, every group record is the exact
`not_evaluated` placeholder frozen below.

## Exact literal grammar and normalization

Admitted unsigned scalar nodes are exact `ast.Constant` nodes whose value has
exact built-in type `NoneType`, `bool`, `int`, `float`, or `str`. Type checks
are exact and ordered: bool is tested before int, so bool never enters the int
branch. Float values must satisfy `math.isfinite(value)`.

The only admitted numeric expression node is:

```text
UnaryOp(UAdd | USub, Constant(exact non-bool int | exact finite float))
```

It is normalized without `eval` or `compile` to one exact built-in int or
float. The operand must be a direct Constant; nested unary operators are
forbidden. `+True`, `-True`, bytes, complex, Ellipsis, NaN, positive/negative
infinity, and every other UnaryOp are rejected. This narrow rule permits
positive and negative metric literals without admitting general calculation.

Admitted composition nodes are exact `ast.Tuple`, `ast.List`, `ast.Dict`, and
`ast.Set`; every descendant must be admitted. Dict unpacking, missing dict keys,
starred elements, and context-dependent nodes are forbidden. Duplicate literal
dict keys are `conflicting`, because Python execution would overwrite them but
execution is forbidden.

Every set member must be recursively hashable under this closed grammar.
Admitted set members are `None`, bool, int, finite float, str, or tuple whose
every descendant is recursively hashable. List, dict, set, or a tuple containing
any unhashable descendant is forbidden as a set member.

Literal normalization preserves:

- exact scalar built-in type and value;
- exact float identity through lowercase `float.hex()` output;
- tuple versus list versus set versus dict;
- tuple/list source order;
- dict insertion order and exact key/value built-in types;
- set membership without a semantic-order claim.

Exact equality means recursive built-in type equality, dict key-order equality,
sequence order equality, and set member equality. Float equality requires exact
`float.hex()` equality, so `-0.0` and `0.0` are distinct. Python's `True == 1`
and `1 == 1.0` do not make differently tagged claims equal.

For deterministic set serialization only, members use this frozen type rank:

```text
none, bool, int, float, str, tuple
```

The within-type order is bool false before true, int mathematical ascending,
float `float.hex()` string code-point order, string code-point order, and tuple
lexicographic recursive member-key order with a shorter exact prefix first.
This order is never reported as semantic order.

## Lexical scopes and literal assignments

The module, each function/async-function, and each class body is an independent
lexical scope. Nested scopes do not inherit candidate assignments. Lambda,
comprehension, and generator scopes never supply evidence.

Each module AST is parsed exactly once and traversed in lexical source order.
Within a scope, statements and nested literal descendants use AST body/field
order; line and column numbers are never used for precedence and are never
emitted. Nested function/class bodies are collected as separate scopes when
their defining statement is reached.

An admitted assignment is exactly one `ast.Assign` with exactly one
`ast.Name` target and a complete admitted literal RHS. `AnnAssign`, `AugAssign`,
`NamedExpr`, chained/multiple targets, tuple/list unpacking, attributes, and
subscripts are not admitted assignments.

A name resolves only when exactly one assignment to that exact name exists in
the same lexical scope, its assignment precedes the assertion, and its RHS is
one complete admitted literal tree. Any reassignment anywhere in that scope,
duplicate assignment, branch-local assignment, parameter/import/function/class
binding of the same name, or assignment with a forbidden RHS makes name
resolution inadmissible. A same-spelled name in a nested or enclosing scope is
shadowed and never consulted.

Assignment identifiers never identify a group, schema, fixture, or canonical
locator. No target-name prefix/suffix, `__` convention, case folding, alias,
function/class/test name, comment, or docstring participates.

Standalone assignment evidence is admitted only when its complete literal RHS
contains a structural record discriminator:

```text
schema discriminator = exact `schema` key with a registered schema-name value
event discriminator = exact `event` key with a registered receipt-event value
root-section discriminator = an exact required result root-section key
```

Registered schema names are the committed study-result, receipt-event, and
failure-artifact schemas. Registered event values are `attempt_started`,
`evaluation_completed`, `result_intent`, `result_committed`, and
`failure_committed`. Root-section discriminators are exactly the aggregate,
fingerprint, audit, and schedules section names used by the 26 unique locators
below.

A schema discriminator establishes the record kind and owns compatible nested
root-section keys. An event discriminator establishes the receipt event kind.
Two incompatible schema/event discriminators in one literal tree are
`conflicting`. A root-section-only assignment may prove only that section and
cannot prove a schema or event field. The assignment target name is discarded.

## Exact assertion evidence and actual-side locator grammar

An admitted assertion is exactly `ast.Assert` whose test is one `ast.Compare`
with exactly one `ast.Eq` operator and exactly one comparator. Chained
comparisons and `is`, `in`, ordering, or inequality operators are not evidence.

Exactly one comparison side must be an actual-side locator and the other must be
an expected-side literal or resolvable local literal name. Both-locator,
both-literal, and ambiguous orientation assertions are not evidence.

An actual-side locator is exactly:

```text
NameRoot["segment_1"]["segment_2"]...["segment_n"]
```

with one or more exact built-in string `ast.Constant` slices. The root name is
discarded and never emitted. Attribute, call, unary, binary, boolean, conditional,
slice, non-string subscript, starred, or computed-key syntax is not a locator.
The root name is a scope-local identity only. Before any non-discriminator
assertion for that root, an earlier assertion in the same lexical scope must
bind either `root["schema"]` to one registered schema name or `root["event"]`
to one registered event name. That assertion is itself admissible with either
orientation. Later chained-subscript paths are normalized by that record kind
to one canonical locator below. No binding crosses a scope or occurs from a
later assertion.

Exactly one orientation is admitted:

```text
actual_locator == expected_literal_or_name
expected_literal_or_name == actual_locator
```

Both sides literal, both sides locator, zero/multiple `Eq` comparators, or an
unbound root are inadmissible. There is no prefix/suffix match, alias,
singular/plural normalization, call/attribute locator, or test-name inference.

Expected-side provenance categories are:

```text
complete literal tree = literal_assertion
uniquely resolved same-scope literal name = same_blob_literal_name
standalone canonical-locator assignment = literal_assignment
```

## Canonical field locators and group completeness

The five group lists contain exactly 27 locator occurrences and 26 unique
locators. `schedules` is the sole intentional overlap: it occurs once in
`nested_aggregate_schema_contracts` and once in
`schedules_serialized_contracts`. Every other locator belongs to exactly one
group.

After identical-claim collapse, every unique locator is mandatory exactly once.
One complete normalized `schedules` claim may supply the shared locator to both
groups, but each group computes completeness independently. If separate
same-blob or cross-blob `schedules` claims exist, their normalized contracts
must be exact compatible. Any mismatch classifies both groups as
`conflicting`, and conflict precedence applies before other classifications.

`schema_version_contracts`:

```text
study_result.schema_version
receipt_event.schema_version
failure_artifact.schema_version
```

`receipt_serialized_contracts`:

```text
attempt_started.details.requested_mode
attempt_started.details.requested_flags
attempt_started.details.initial_target_absence
result_intent.details.requested_mode
result_intent.details.requested_flags
```

`nested_aggregate_schema_contracts`:

```text
condition_metrics
typed_support
contrasts
bootstrap
leave_one_group_out
negative_controls
silence
schedules
```

Each of these eight expected values must be one complete literal tree for the
entire section. Partial key-list, subset, membership, length-only, or sample-
object assertions are not complete section evidence.

`aggregate_fingerprint_section_hash_contracts`:

```text
aggregate_symmetry_fingerprint.preimage
aggregate_symmetry_fingerprint.comparison
audit.aggregate_section_order
audit.section_canonical_preimage
audit.sha256_framing_domain
audit.lowercase_64_comparison
audit.root_section_hash_relationship
```

`schedules_serialized_contracts`:

```text
schedules
schedules.length_band_order
schedules.inventory_validation
schedules.schedule_validation
```

The shared normalized `schedules` contract is referenced by both group records;
it is not duplicated, counted as two unique locators, or allowed to differ by
privacy projection. The nested-aggregate group applies its schema-only public
projection, while the schedules group retains only its mandatory fixed schedule
literals. Both projections must derive from one exact compatible normalized
contract.

## Candidate issue classification

Only syntax attached to a recognized canonical locator is a candidate issue;
unrelated test syntax is ignored.

For a recognized candidate expected side:

```text
Call, Lambda, Await, Yield, YieldFrom, comprehension, generator,
unresolved runtime name, fixture-like name = runtime_dependent

Attribute, expected-side Subscript, imported/aliased name = source_referenced

UnaryOp other than the exact admitted numeric UAdd/USub form, BinOp, BoolOp,
IfExp, JoinedStr, FormattedValue, Starred = derived

admitted literal that is only a subset/sample/key list for a whole-section
locator, or a group with at least one but not all mandatory locators = partial

no candidate for any mandatory locator in a group = missing
```

Import statements never resolve a name. A name assigned from another name,
attribute, subscript, call, or expression inherits the corresponding forbidden
classification rather than becoming a local literal.

## Conflict, collapse, and precedence

Matching complete claims for one locator collapse only when recursive built-in
type, dict key order, and literal value are exact equal. Matching claims across
both blobs are admitted. Unequal complete claims for one locator are
`conflicting`.

Same-blob evidence is normalized in lexical source order. Exact-equal duplicate
claims collapse to one contract while retaining every provenance category used.
Cross-blob merge order is always evaluator then publisher. Exact-equal claims
merge with `authoritative_role = both`; unequal claims never use role
precedence, majority, or a preferred blob and are `conflicting`.

Within one group, the exact failure precedence is:

```text
conflicting
runtime_dependent
source_referenced
derived
partial
missing
```

Definitions are closed:

- `conflicting`: two admissible normalized claims for the same locator differ,
  including the shared `schedules` cross-group contract;
- `runtime_dependent`: a required claim depends on Call, fixture/runtime name,
  Await/Yield, comprehension, generator, or runtime state;
- `source_referenced`: a required claim depends on Attribute, imported alias,
  expected-side Subscript, or external name;
- `derived`: a required expected value uses a non-admitted expression,
  including non-numeric UnaryOp or computation;
- `partial`: at least one admissible locator exists but the group lacks another
  mandatory occurrence or a whole-section claim is only a sample/subset;
- `missing`: no admissible or inadmissible candidate is attached to any
  mandatory locator in the group;
- `complete`: every occurrence is supplied by compatible complete evidence.

The first group in the frozen five-group order whose resolved classification is
not `complete` determines the terminal code. Later groups are not allowed to
override it. All five groups are still classified when metadata and both ASTs
are valid, so the returned sanitized map is deterministic; only the first
non-complete group controls the root failure.

For a complete group, `authoritative_role` is `evaluator`, `publisher`, or
`both` according to contributing admitted claims. `authoritative_blob` is the
matching authorized blob string or the exact evaluator/publisher two-item list.

G11N explicitly supersedes G11L's one-value provenance field. Every group now
uses `ast_provenance_categories`, an exact built-in list filtered from
this fixed order:

```text
literal_assignment
literal_assertion
same_blob_literal_name
```

Each category appears at most once and only when at least one admitted claim in
the normalized group used it, or when a recognized but non-literal candidate
used that assertion or assignment carrier. Mixed assignment/assertion/name
provenance is therefore represented without information loss. The empty list
is used only when no recognized carrier exists, including `missing` and
`not_evaluated` groups.

## Exact group contract payload schemas

The pure result `groups` map uses the frozen five-group order. G11N supersedes
the prior G11L group record with this exact eight-key order:

```text
authoritative_role
authoritative_blob
builtin_type_contract
field_key_order_contract
literal_value_contract
ast_provenance_categories
classification
coverage
```

`classification` is exactly one of:

```text
not_evaluated
missing
partial
derived
source_referenced
runtime_dependent
conflicting
complete
```

`coverage` is exactly `not_evaluated`, `absent`, `incomplete`, or `complete`.
Before both ASTs parse it is `not_evaluated`. After both parse, `missing` maps
to `absent`; a group with candidates at fewer than all mandatory occurrences
maps to `incomplete`; and candidates at every mandatory occurrence map to
`complete`, even when their resolved classification is `conflicting`,
`runtime_dependent`, `source_referenced`, or `derived`. Root success requires
both classification and coverage to be exact `complete` for every group.

On root success, `authoritative_role` and `authoritative_blob` have the exact
values already frozen above. On every root failure they are exact `None` in
all five records. `ast_provenance_categories` remains the ordered sanitized
category list after both ASTs parse; it is empty in a `not_evaluated` or
`missing` record.

On root success the three contract maps contain every mandatory locator in the
group's exact listed order. On every root failure all three contract maps in
all five group records are fresh empty exact built-in dicts. This preserves
classification diagnostics without disclosing a partly successful literal
payload.

### Canonical literal-node encoding

Public contract payloads never contain an unordered built-in set or an
untagged float. Exact literal nodes use one of these closed dict schemas and key
orders:

```text
non-float scalar: kind, builtin_type, value
float scalar:     kind, builtin_type, value_hex
sequence:         kind, builtin_type, items
mapping:          kind, builtin_type, entries
set:              kind, builtin_type, members
mapping entry:    key, value
```

Exact tags are:

```text
kind = scalar | sequence | mapping | set
builtin_type = none | bool | int | float | str | tuple | list | dict | set
```

For `none`, `bool`, `int`, and `str`, `value` is the exact admitted built-in
value. A float has no `value` key: `value_hex` is exact lowercase
`float.hex()` output, preserving signed zero and finite binary identity.
Tuple/list `items` retain source order. Dict `entries` retain insertion order;
every `key` is itself an exact literal-node encoding restricted to the closed
recursively hashable key grammar. Set `members` are exact literal-node
encodings sorted only for serialization by the frozen rank and recursive keys
defined in the literal-normalization section. Duplicate exact typed members
collapse once; differently tagged values such as bool `True` and int `1` do
not collapse. Set order carries no semantic claim.

### Tagged paths and traversal order

`builtin_type_contract` is an exact dict keyed by mandatory locator. Each value
is a list of exact records in preorder, with record key order:

```text
path
builtin_type
```

The root path is an empty list. Every child path appends exactly one segment
whose key order is `kind`, `index`:

```text
{"kind": "tuple_index", "index": <exact nonnegative int>}
{"kind": "list_index", "index": <exact nonnegative int>}
{"kind": "dict_key", "index": <exact nonnegative int>}
{"kind": "dict_value", "index": <exact nonnegative int>}
{"kind": "set_member", "index": <exact nonnegative int>}
```

Preorder visits the current node before descendants. Tuple/list descendants
use source index order. Dict descendants use insertion order and visit each key
immediately before its value. Set descendants use the canonical serialization
order above. The type list therefore preserves container topology without line
numbers, source names, or raw AST locations.

`field_key_order_contract` is an exact dict with the same locator keys. Each
value is a list of mapping records in the same preorder, restricted to dict
nodes. Every record has exact key order:

```text
path
keys
```

`path` uses the tagged segments above. `keys` is the exact insertion-ordered
list of canonical literal-node encodings for that dict's recursively hashable
keys. A literal with no dict produces an empty list. No implementation may use
lexicographic key sorting, Python set iteration order, AST line/column order,
or repr-based ordering.

### Literal-value projection by group

`literal_value_contract` is an exact dict with the same mandatory locator keys.
For `schema_version_contracts`, `receipt_serialized_contracts`,
`aggregate_fingerprint_section_hash_contracts`, and
`schedules_serialized_contracts`, each locator value is its exact canonical
literal-node encoding. Only the mandatory target path is retained: no enclosing
record, sibling field, assignment name, root name, or assertion text is
included.

For `nested_aggregate_schema_contracts`, each of the eight locator values is a
schema-only projection. It preserves:

- every dict key and its insertion order;
- tuple/list/set/dict container type and complete topology;
- tuple/list source indices and canonical set-member positions;
- every scalar leaf's exact built-in type marker.

Every non-key scalar leaf value is replaced by this exact two-key descriptor:

```text
kind = scalar_type
builtin_type = none | bool | int | float | str
```

Thus the projection never emits a metric, sample, count, score, label, text
payload, or floating-point value from an aggregate value position. Dict keys
remain canonical tagged key encodings because they are the schema itself, but
they remain subject to all string, control-character, URL, depth, node, and
size limits. The schema-only projection is derived after exact claim matching;
projection cannot make two unequal aggregate claims appear compatible.

The shared normalized `schedules` claim is compared once before either public
projection. On success the nested group receives the schema-only projection
and the schedules group receives the exact mandatory-locator encoding. A
second incompatible claim makes both group classifications `conflicting`; it
never creates two independent schedule authorities.

## Exact pure-result construction and later supplement boundary

The pure owner constructs only the public result schema frozen at the start of
this document. It never constructs, nests, or returns a `supplement` wrapper.
`metadata_attestation` is a fresh exact reconstruction after successful
metadata validation; it is `None` for argument-type or metadata-identity
failure. Group order, group placeholders, zero counts, and false claims are
owner constants that no test or caller may redefine.

The exact `zero_counts` key order is:

```text
worktree_test_reads
source_reads
source_imports
compile_calls
execute_calls
pytest_calls
artifact_reads
fixed_input_reads
selection_final_operations
network_calls
model_calls
runtime_calls
```

Every value is exact built-in int zero. The exact `false_claims` key order is:

```text
source_provenance_extracted
artifact_provenance_extracted
runtime_provenance_extracted
old_g11_success
g12_authorized
```

Every value is exact built-in bool false.

This return value is the execution owner's sanitized input payload, not the
final G11L supplement. Only a later separately implemented, checked, anchored,
and frozen Git execution owner may add its own committed owner identities,
preflight identities, authorized-blob map, exact content-read counts, Git
ancestry evidence, execution evidence, and final supplement control fields.
Those future facts are neither accepted in metadata nor guessed by the pure
owner. The execution owner must reject rather than backfill a malformed pure
result.

The pure owner never includes source text, source/test snippets, AST dumps,
AST locations, line numbers, root variable names, assignment names,
function/class/test names, comments, docstrings, URLs, or exception text.

## Sanitization traversal

The limits below apply first to the combined internal candidate-literal graph
collected from both parsed blobs and again to the complete public result. The
owner deep-reconstructs the public result without calling conversion,
iteration, hash, equality, repr, or string hooks on untrusted subclasses.
Internal normalized literals may temporarily retain exact finite floats,
tuples, and canonical set members; the public encoding contains no raw float,
tuple, or set object.

Exact limits are:

```text
maximum depth = 32
maximum total scalar/container nodes = 20000
maximum items in one container = 2048
maximum string length = 1024 code points
maximum int magnitude = 256 bits
```

The public result contains only exact built-in `None`, bool, int, str, list,
and dict. Internal dict/set keys must be admitted recursively hashable literal
types and unique by exact recursive type/value equality. Every string in either
the internal graph or public result is at most 1024 code points and rejects
U+0000 through U+001F, U+007F through U+009F, and the substring `://`. No value
is truncated, coerced, escaped, redacted, reordered, or repr/stringified.

Exact schema validation rejects every unknown field. The required structural
record key `path` is allowed only in the tagged-path records frozen above and
never contains a filesystem path. Outside canonical literal dict keys, these
leakage-bearing field names are forbidden at every level:

```text
source_text
ast_dump
function_name
class_name
test_name
url
prompt
secret
chat
private_identifier
exception
```

A schema/type/limit/leakage failure during internal normalization, projection,
or public reconstruction returns `G11L_EXTRACTION_FAILED:sanitization` with no
offending value. A thrown or impossible owner-state error returns
`G11L_EXTRACTION_FAILED:internal`; exception class, message, traceback, and
private state are never emitted. Known candidate classifications are not
rewritten as `internal`.

## Terminal codes and exact stage precedence

The complete terminal set is:

```text
G11L_EXTRACTION_PASSED
G11L_EXTRACTION_FAILED:argument_type
G11L_EXTRACTION_FAILED:metadata_identity
G11L_EXTRACTION_FAILED:evaluator_blob_syntax
G11L_EXTRACTION_FAILED:publisher_blob_syntax
G11L_EXTRACTION_FAILED:missing
G11L_EXTRACTION_FAILED:partial
G11L_EXTRACTION_FAILED:derived
G11L_EXTRACTION_FAILED:source_referenced
G11L_EXTRACTION_FAILED:runtime_dependent
G11L_EXTRACTION_FAILED:conflicting
G11L_EXTRACTION_FAILED:sanitization
G11L_EXTRACTION_FAILED:internal
```

Exact stage precedence is first wrong argument type in evaluator/publisher/
metadata order, metadata identity, evaluator syntax, publisher syntax, first
non-complete group, sanitization, success. Root `classification` is exact
`complete` on success and otherwise the terminal suffix. Root `failed_group`
is the first wrong parameter, `metadata_attestation`, `evaluator_blob`,
`publisher_blob`, the first failed group identifier, `sanitization`, or
`internal` respectively. Internal normalization applies only when no earlier
fixed failure was already determined. Every successfully bound three-argument
call returns one exact result dict; no body exception is public.

## Capability allowlist and forbidden operations

The future owner may import only:

```text
ast
dataclasses
math
typing
```

It may use no `pathlib`, `os`, `io`, `sys`, `importlib`, `inspect`, `dis`,
`marshal`, `pickle`, `json`, `hashlib`, `subprocess`, `socket`, `asyncio`,
`threading`, network, repository, project module, or test helper.

It must not reference `open`, `compile`, `eval`, `exec`, `__import__`, dynamic
attribute loading, path operations, process creation, environment access, Git,
pytest, runtime, model, search, OneBot, QQ, or filesystem APIs. `ast.parse` is
the sole parser and is called exactly twice on a success path. `math.isfinite`
and `float.hex` are the only numeric normalization helpers that confer behavior
beyond exact built-in type checks; neither executes input.

## Invented-only test oracle

The focused test file may import only the new owner plus standard-library AST
and test support. Every source blob is an inline invented bytes literal. No
fixture path, repository path, object ID reader, subprocess, Git command,
environment credential, or existing project module/test may enter collection or
execution.

Positive coverage must prove:

- exact positional-only signature behavior: three positional arguments bind,
  while any keyword form is rejected by Python binding;
- every wrong exact argument type and bytes/dict subclass returns the fixed
  type result without decode or parse;
- all five groups through canonical standalone assignments;
- all five groups through equality assertions;
- same-scope literal-name resolution;
- exact matching evaluator/publisher dual claims;
- one complete `schedules` claim supplies both groups with their distinct
  exact and schema-only projections;
- exact metadata, pure-result root, group, zero, and false schema;
- exact built-in bool/int/float distinction, dict insertion order, tagged
  preorder paths, and list/tuple indices;
- positive and negative finite int/float unary literals, exact float-hex
  encoding, and distinct `-0.0`/`0.0` claims;
- recursively hashable set members and deterministic canonical serialization;
- nested aggregate projection retains topology and scalar type markers while
  unique invented numeric/text leaf sentinels are absent from the whole result;
- the other four groups retain exact values only at mandatory target paths;
- exactly one UTF-8 decode and one AST parse per blob;
- success code exactly `G11L_EXTRACTION_PASSED`.

Hostile coverage must independently prove:

- every forbidden expected-side AST family and locator family;
- NaN/runtime construction, positive and negative infinity, bool numeric unary,
  nested unary, and every non-UAdd/USub UnaryOp are rejected with their frozen
  classifications;
- list/dict/set and recursively unhashable tuple set members are rejected;
- duplicate dict keys, reassignment, shadow/scope isolation, unresolved names,
  ambiguous equality orientation, chained comparison, and subset/sample claims;
- every classification and terminal code;
- within-group and five-group first-failure precedence;
- matching versus conflicting dual claims;
- compatible shared `schedules` coverage and incompatible shared `schedules`
  conflict that classifies both owning groups as `conflicting`;
- metadata missing/extra/order/type/subclass/value/distinctness mutations;
- pure-result/group/classification/coverage/type/path/key-order/value/zero/false
  schema mutation;
- sanitization depth/node/container/string/int/leakage failures;
- one forced private-helper exception normalized to internal without detail;
- static import/name/call scan proving no filesystem, Git, process, import,
  compile, execution, network, runtime, model, or QQ capability, and proving
  the public callable remains positional-only.

Only this exact focused command is eligible after a later clarification anchor:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

No broad test root, existing test node, fixture reader, publisher, evaluator,
study, receipt/result regression, or compile wildcard is authorized.

## Privacy, rollback, and current operations

This document contains only protocol identifiers, committed research identities,
synthetic API/schema decisions, fixed error labels, and zero-access claims. It
contains no test/source content, fixture literal, artifact value, chat/private
identifier, prompt, URL, secret, search evidence, model output, or runtime data.

Current G11N operations:

```text
existing source reads = 0
existing test reads = 0
authorized/superseded test blob reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development/selection/final operations = 0 / 0 / 0 / 0
Trellis context/spec changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
source/test changes = 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of this candidate. The retained
pre-clarification boundary is the committed G11M specification-failure commit:

```text
bce90faff9d0812858ab9df2ffecdb269c78661c
```

## Limitations and next gate

This candidate cannot prove that the authorized evaluator/publisher tests use
the canonical locators or contain complete literals. That uncertainty is the
future extraction question and must not be resolved by reading them early.

The next non-collapsible progression is:

1. review and commit G11N as one documentation-only path;
2. independently check the committed G11N document and Git identity without
   source/test/blob access;
3. create and commit a separate clarification anchor binding the exact G11N
   commit/document blob and its exact independent-check commit/document blob;
4. only then replace the failed G11M implementation attempt with a fresh pure
   owner and invented-only focused tests governed by this clarification;
5. independently check, anchor, freeze, and freeze-check that pure owner;
6. separately implement, check, anchor, and freeze the Git execution owner;
7. only after the unchanged later preflight topology succeeds may that execution
   owner read the two authorized test blobs once each and construct the final
   G11L supplement.

The correction topology is therefore exact and one-way:

```text
G11N commit
  -> independent document/Git check
  -> clarification anchor
  -> fresh pure-owner implementation with invented tests
```

No draft, working-tree file, staged blob, future commit placeholder, or direct
G11M-to-implementation shortcut can satisfy the anchor. Fixed-test metadata may
be carried only as the exact pre-access attestation frozen here; fixed-test
content authority remains false throughout G11N, its independent check, its
anchor, pure-owner implementation, pure-owner check, and pure-owner freeze.
The later execution-owner and preflight lineage remains unchanged rather than
being collapsed into the pure owner.

Until step 3 is committed:

```text
pure owner implementation authority = false
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
protocol redraft = unauthorized
G12 = unauthorized
```
