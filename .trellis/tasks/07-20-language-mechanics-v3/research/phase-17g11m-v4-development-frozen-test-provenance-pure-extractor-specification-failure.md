# Phase-17G11M V4 development frozen-test provenance pure-extractor specification failure

## Decision

Phase-17G11M stops before source or test creation because the committed G11L
owner specification does not uniquely determine the pure extractor's input and
output contracts. Implementing an arbitrary completion would create protocol
facts after the authorization anchor and would make invented tests prove the
implementation's choices rather than the frozen research decision.

```text
decision = fail_closed
pure owner implementation = not created
invented focused test = not created
fixed test content authority = false
V2 extraction authority = false
```

This is a pre-access specification failure. It is not an extraction attempt,
does not consume either future content read, and does not relabel the retained
G11I provenance failure.

## Phase goal, hypothesis, and scope

Goal:

```text
implement the G11L pure AST literal-extraction owner and invented-only positive
and hostile tests without reading existing project source, existing tests,
frozen test blobs, artifacts, fixed inputs, or Trellis context
```

Hypothesis:

```text
a pure extractor can be implemented defensibly only if every externally
observable input key, output shape, classification rule, sanitization rule, and
failure precedence is uniquely frozen before implementation
```

Scope was limited to the committed G11L anchor, applicable Trellis development
and backend specifications, Git metadata for the G11L commit, and this new
standalone research record. No extractor source, test source, fixture, frozen
blob, evaluator, publisher, study, artifact, receipt, result, failure target,
manifest, development input, selection, final input, or Trellis context was
read.

## Baseline and authorization identity

The accepted implementation boundary is:

```text
G11L commit = e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
G11L parent = 15fb418e23e93651e0b28d2f8264671fec64f6a4
G11L document Git blob = 050f5cd43d4a3584df5199f949e2b17c82cc5106
G11L changed paths = exactly one added anchor document
```

The anchor authorizes pure-owner implementation with invented bytes only. It
does not authorize either eligible test blob's metadata/content extraction,
existing worktree source/test reads, artifact/fixed-input access, protocol
drafting, context changes, or G12 work.

## Variables, feature groups, and intended conditions

The intended owner would accept evaluator bytes, publisher bytes, and an exact
built-in metadata attestation; decode and parse each byte string once; admit
only the closed literal grammar; and classify these five groups in exact order:

```text
schema_version_contracts
receipt_serialized_contracts
nested_aggregate_schema_contracts
aggregate_fingerprint_section_hash_contracts
schedules_serialized_contracts
```

The planned invented conditions were:

- positive literal assignments, literal assertions, same-blob literal-name
  resolution, and matching dual-blob claims;
- hostile forbidden AST provenance and every frozen coverage classification;
- hostile metadata, root/group schema, exact-type, order, value, sanitization,
  and internal-state mutations;
- static denial of import, filesystem, Git, process, compile, execution,
  dynamic import, network, model, and runtime capability.

None of these conditions was encoded or executed because the oracle needed to
judge them is not uniquely specified.

## Specification gaps that prevent implementation

### 1. Metadata-attestation schema is not frozen

G11L requires an exact built-in metadata-attestation object and hostile coverage
for missing, extra, type, order, and value mutations. It names the identities
the attestation must bind, but it does not freeze:

- the attestation root built-in type;
- the exact root key names and order;
- whether G11J, G11K, and G11L are scalars or a nested map;
- whether authorized blob roles are fields or an ordered nested map;
- the exact public failure role for malformed metadata.

Choosing any of these in implementation would invent the contract that the
hostile tests are supposed to verify.

### 2. Assignment evidence has no canonical contract locator

G11L admits a simple local-name literal assignment, but does not define how the
name identifies a mandatory contract path or one of the five groups. It also
does not freeze scoping for duplicate names in different functions/classes,
module versus function locality, reassignment, or shadowing. A general collector
therefore cannot map an assignment to a required subcontract without
fixture-specific names or an invented naming convention.

### 3. Assertion locator and equality orientation are incomplete

G11L permits equality assertions with a fully literal expected side and states
that the actual side supplies no literal provenance. It does not freeze:

- the canonical actual-side field-path grammar;
- accepted root names and aliases;
- whether chained string subscripts are the sole locator form;
- handling when both sides are literal, both look like locators, or a comparison
  has more than one comparator;
- mapping of one asserted literal tree to multiple mandatory nested contracts.

Inferring these rules from invented fixtures would make the extractor
fixture-shaped, which G11L explicitly forbids.

### 4. Extracted group payload shapes are not frozen

The success supplement freezes each group record's seven top-level keys, but it
does not define the exact built-in schemas and key orders of:

```text
builtin_type_contract
field_key_order_contract
literal_value_contract
```

It also does not define path order, container-type representation, or set-value
serialization without invented semantic order. Exact root/group mutation tests
cannot be written against an unspecified nested schema.

### 5. Within-group classification precedence is not frozen

G11L freezes first failure by five-group order, but not resolution when one
group simultaneously contains missing, partial, derived, source-referenced,
runtime-dependent, or conflicting evidence. One deterministic classification
is required, yet no within-group precedence or combination table exists.

### 6. Provenance-category aggregation is not frozen

Each successful group record has one ast-provenance category, but a complete
group may contain many claims from assignments, assertions, and same-blob names.
G11L does not define the category when these forms are mixed within one group or
split across the two blobs.

### 7. Sanitization oracle and public result boundary are incomplete

G11L freezes terminal sanitization and internal codes but does not freeze:

- the callable's return or exception result type;
- the exact pure-owner failure payload root and key order;
- the sanitized value allowlist and traversal limits;
- the distinction between sanitization and internal failure for malformed owner
  state.

Leakage and unexpected-state hostile tests therefore lack an independent
oracle.

## Implementation changes and design decision

Changed files in this phase:

```text
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17g11m-v4-development-frozen-test-provenance-pure-extractor-specification-failure.md
```

Not created:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_extractor.py
tests/test_language_mechanics_v4_frozen_test_provenance_extractor.py
```

The design decision is to keep literal grammar, classification, schemas,
terminal codes, and sanitized keys owned by one future module, but not create
that module until a committed clarification makes its observable contract
unique.

## Privacy, safety, observability, and access accounting

This record contains only protocol identities, fixed low-cardinality labels,
gap descriptions, and zero-access statements. It contains no source/test
snippet, AST dump, fixture/candidate text, raw recovered literal, chat/private
identifier, prompt, URL, secret, search evidence, model output, or artifact
value.

Observed access and side effects:

```text
existing qq_hermes_bridge source reads = 0
existing tests reads = 0
authorized frozen test blob reads = 0 / 0
superseded or adjacent blob reads = 0
evaluator/publisher/study source reads = 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development operations = 0 / 0
selection/final operations = 0 / 0
Trellis context reads/changes = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test files created = 0 / 0
staging/commits = 0 / 0
```

Git operations were metadata-only and verified the G11L commit type, parent,
single changed path, and committed document blob. No Git object containing an
authorized or superseded test was opened.

## Verification commands and results

The only executable checks were metadata and existence checks:

```text
git cat-file -t e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
git rev-parse e9b6d174b1c9f9c66132a93dc5c397440f4f8a43^
git diff-tree --no-commit-id --name-status -r e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
git ls-tree e9b6d174b1c9f9c66132a93dc5c397440f4f8a43 -- <G11L-anchor-path>
```

Results:

```text
commit object = pass
parent identity = pass
exactly one added G11L anchor path = pass
G11L document blob identity = pass
planned owner source absent before decision = pass
planned focused test absent before decision = pass
```

The authorized focused pytest command was intentionally not run because no
valid owner/test oracle could be created. Broad pytest, existing tests,
py-compile, and project-source imports were not run.

## Rollback boundary and limitations

Because this phase adds documentation only and is uncommitted, rollback is
deletion of this record. The exact retained committed rollback point is:

```text
e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
```

This failure does not prove that either authorized test lacks complete literal
provenance. It proves only that the current pure-owner specification cannot
produce a uniquely reviewable implementation and independent invented oracle.
It grants no fixed-content access and no permission to inspect existing source
or tests for hints.

## Follow-up questions and next gate

The next eligible phase is a new standalone pre-access clarification decision,
not extractor implementation. Before implementation resumes, that decision must
freeze at minimum:

1. metadata-attestation root type, exact key names/order, nested shapes, values,
   and malformed-metadata failure role;
2. canonical evidence locator grammar for assignments and assertions, lexical
   scope, duplicate/shadow handling, equality orientation, and path
   normalization;
3. exact nested schemas/key orders for the three group contract payloads;
4. within-group classification precedence and mixed-provenance category rules;
5. the pure owner's exact success/failure API and sanitization traversal oracle;
6. invented positive and hostile examples sufficient for independent check
   without naming or observing either authorized fixture.

That clarification requires its own independent check and committed anchor.
Only after that anchor is accepted may a new implementation phase create the
owner and invented-only tests. Until then:

```text
pure owner implementation = blocked by underdetermined frozen contract
fixed test content authority = false
execution owner implementation = unauthorized
protocol redraft = unauthorized
G12 = unauthorized
```
