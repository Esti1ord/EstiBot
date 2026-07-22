# Phase-17G11O V4 development frozen-test provenance pure-extractor clarification independent check

## Independent-check decision

Committed Phase-17G11N fails this documentation-only independent check. It closes most Phase-17G11M specification gaps,
but three material ambiguities remain in the capability test oracle, terminal precedence, and whole-section completeness
oracle. Implementing either interpretation would create new protocol behavior after the clarification commit and make
invented tests certify the implementation author's choice.

```text
G11N independent-check decision = fail closed
G11M seven gaps fully closed = false
G11N modification in this phase = forbidden and not performed
pure owner implementation = unauthorized
fixed test content authority = false
```

This record is the required finding document. It does not repair G11N, select an interpretation or authorize source,
test, blob, artifact, fixed-input or context access.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether G11N uniquely freezes every observable pure-extractor behavior and invented-test oracle
needed to resume implementation after the retained G11M specification failure
```

Hypothesis:

```text
G11N is sufficient only if one implementation and one independent hostile-test oracle follow from its text without
choosing among conflicting precedence, undefined completeness semantics or impossible capability assertions
```

Scope is limited to committed G11M/G11N research documents, the committed G11L anchor where G11N declares
supersession, and exact Git commit/document identities. No existing source, test, frozen test blob, worktree source/test,
context, receipt, mechanics result, failure target, manifest/development, publisher/study/spent source, selection/final
or runtime artifact was read, imported, executed or modified.

## Committed identity and ownership evidence

```text
G11M specification-failure commit = bce90faff9d0812858ab9df2ffecdb269c78661c
G11M parent = e9b6d174b1c9f9c66132a93dc5c397440f4f8a43
G11M document Git blob = f1bd8563ff6d4fa2dec9859860f1c26a3dc47cbd
G11M changed paths = exactly one added specification-failure research document

G11N clarification commit = 7d86fd128e71349bd617e304cfba7480ed854612
G11N parent = bce90faff9d0812858ab9df2ffecdb269c78661c
G11N document Git blob = 23e0c357ff45724d70ddd786b1a0ba36c2340580
G11N changed paths = exactly one added clarification-decision research document

G11M -> G11N direct ancestry = pass
```

G11N is correctly ordered after the retained pre-access failure and changed no earlier document. G11O intentionally
does not prewrite its own future commit or blob.

## Areas that are sufficiently clarified

The following G11N contracts are internally specific enough and are not findings:

### Public API and argument/body boundary

```text
one-item __all__
three positional-only parameters
wrong arity/keyword rejection by Python binding
exact bytes/bytes/dict body type checks
successfully bound three-argument calls normalize body failures into one exact result dict
```

The document distinguishes a pre-body binding `TypeError` from the body result contract. Its later no-public-exception
claim can be consistently read as applying only after successful binding.

### Root and metadata schemas

G11N freezes exact pure-result and metadata-attestation dict types, key orders, fixed values, success/failure fields,
fresh metadata-copy behavior, five-group order, group records, zero-count map and false-claim map.

### Decode and parse order

Argument checks, metadata validation, evaluator decode/parse, publisher decode/parse, evidence classification and result
construction are ordered exactly. Syntax failures and not-evaluated placeholders are separately named.

### Literal grammar and normalization

The admitted exact built-in scalars, finite-float rule, narrow signed numeric unary form, bool/int separation,
`float.hex()` identity including `-0.0`, tuple/list/dict/set composition, recursive set-member hashability, duplicate
dict handling and deterministic set serialization are sufficiently explicit.

### Scope, locator, and merge rules

Lexical scopes, assignment admissibility, structural discriminators, actual-side chained-string-subscript locators,
root binding, equality orientation, 27 occurrences/26 unique locators, shared `schedules` semantics, same-blob collapse,
evaluator-before-publisher merge order and exact-equality conflict behavior are largely closed.

### Public group projection

The eight-key group schema, tagged literal encoding, tagged preorder paths, schema-only nested-aggregate projection, exact
projection for the other four groups, shared schedules projection and pure-result versus future execution-owner/
supplement/preflight boundary are explicit.

### Current authorization boundary

G11N correctly keeps implementation unauthorized until a committed independent check and separate clarification anchor.
Existing/frozen test content remains unauthorized throughout clarification, pure-owner implementation/check/anchor and
pure-owner freeze.

These passing portions do not overcome the material findings below.

## Material finding 1: capability-import test oracle is contradictory

G11N explicitly permits the future owner to import exactly:

```text
ast
dataclasses
math
typing
```

The invented hostile-test requirements later demand a static scan proving:

```text
no filesystem, Git, process, import, compile, execution, network, runtime, model, or QQ capability
```

The literal phrase `no ... import ... capability` is not qualified as `no dynamic import`, `no unauthorized import` or
`no project-module import`. A static test cannot simultaneously observe the required/allowed four import statements and
prove an unqualified absence of import capability.

The surrounding prohibition of `__import__`, dynamic loading and project modules suggests a likely intended narrower
meaning, but an implementation/checker must not infer that intent. Two incompatible hostile-test oracles are possible:

```text
oracle A = reject every Import/ImportFrom node, contradicting the allowlist
oracle B = allow the four modules and reject only every other or dynamic import, contradicting the unqualified test text
```

Because G11N's purpose is to freeze an independently testable capability oracle, this is material. The correction must
state the exact allowed static import statements/modules and the exact forbidden dynamic/unauthorized import surface.

## Material finding 2: terminal precedence omits a unique sanitization/internal rule

G11N states that sanitization limits apply first to the combined internal candidate-literal graph and again to the
public result. It also states:

```text
schema/type/limit/leakage failure during internal normalization, projection or reconstruction -> sanitization
```

Its exact terminal precedence is separately declared as:

```text
argument type
metadata identity
evaluator syntax
publisher syntax
first non-complete group
sanitization
success
```

The terminal set additionally contains `internal`, but `internal` has no exact position in that precedence list.

This leaves unresolved cases such as:

1. an early group is `missing` while a later recognized admitted literal exceeds depth/node/string/int limits;
2. two claims require normalization for conflict comparison, but normalization hits a sanitization limit;
3. a forced private-helper exception occurs while classifying a group that would otherwise be non-complete;
4. public reconstruction fails after one or more deterministic group failures are known.

The document says all five groups are still classified after valid ASTs, while internal graph sanitization is performed
first. It cannot both guarantee every classification and defer sanitization after the first non-complete group unless it
freezes a pending-error model and the placeholder/classification emitted for an unnormalizable group. No such model is
defined.

Likewise, the hostile test requiring one forced private-helper exception cannot independently determine whether
`internal` wins over a known group failure or sanitization failure. `Internal normalization applies only when no earlier
fixed failure was already determined` does not specify which operations are allowed before that determination or where
`internal` ranks when the exception prevents the determination itself.

This is material because distinct implementations can return different terminal codes and group diagnostics for the
same invented bytes while each claims textual compliance.

## Material finding 3: whole-section sample/subset completeness has no mechanical discriminator

G11N requires every one of the eight nested aggregate locators to receive one complete literal tree for the entire
section and declares these insufficient:

```text
partial key list
subset
membership-only claim
length-only claim
sample object
```

However, the extractor is designed to recover the unknown exact section contract. G11N does not supply an independent
rule that distinguishes a self-contained whole-section literal from a syntactically complete but semantically sampled
literal used in an equality assertion or discriminated assignment.

For example, both of these evidence shapes satisfy the admitted carrier grammar:

```text
actual_section_locator == fully literal dict intended as the complete expected section
actual_section_locator == fully literal dict containing only an invented sample entry
```

Without already knowing the required section schema, the AST owner cannot determine the author's intent or whether the
second literal is a sample. Literal size, key count, variable/test names, comments and fixture context are all correctly
forbidden as inference sources. The same problem applies when a structural-discriminator assignment contains one
literal root section but omits fields whose existence is the provenance question.

G11N freezes that samples must be classified `partial` but does not freeze a syntax-level whole-section marker, an exact
assertion form that guarantees exhaustive equality, or a separately committed required-key envelope. An invented
hostile test can label one fixture “sample,” but the implementation has no fixture-independent oracle that makes the
classification reproducible.

The term `fixture-like name` in the runtime-dependent classification is also undefined, but names are forbidden as
semantic locators elsewhere. Treating spelling as evidence would violate the no fixture-specific logic hypothesis;
ignoring it leaves that named classification trigger unimplemented. This reinforces, but is not required for, the
whole-section finding.

## Impact on the seven G11M gaps

G11N substantially addresses all seven headings, but the closure standard is not merely that each subject has prose.
The observable owner and test oracle must be unique.

```text
1. metadata-attestation schema = closed
2. assignment locator/scope = mostly closed; sample completeness remains open
3. assertion locator/orientation = closed
4. extracted group payload schemas = closed
5. within-group precedence = closed among six group classifications; not closed versus sanitization/internal
6. provenance-category aggregation = closed
7. sanitization/public result boundary = schemas closed; terminal precedence and import test oracle remain open
```

Therefore:

```text
G11M seven gaps fully closed = false
invented positive oracle uniquely implementable = false
invented hostile oracle uniquely implementable = false
fresh pure-owner implementation after G11N = unauthorized
```

## No repair and fail-closed boundary

Per the independent-check mandate, G11O does not edit G11N or choose corrective wording. G11N remains committed evidence
of an attempted clarification. No source/test implementation or invented pytest may begin under competing
interpretations.

The next eligible work is a new standalone pre-access clarification record that freezes at minimum:

1. exact allowed static imports and exact forbidden dynamic/unauthorized imports, plus the matching static-test oracle;
2. total precedence for group failures, internal-graph sanitization, public-result sanitization and `internal`, including
   emitted group placeholders/classifications when normalization cannot complete;
3. a fixture-independent mechanical marker or grammar proving whole-section exhaustiveness, or removal of the
   unimplementable sample/subset distinction in favor of an explicitly weaker provenance claim;
4. an exact definition or removal of `fixture-like name`.

That correction requires its own commit, independent check and anchor before pure-owner implementation becomes eligible.

## Pure-result and downstream boundaries remain closed

The finding does not alter G11N's valid separation between the pure result and later evidence. The pure owner must not
construct the final supplement or bind execution-owner/preflight/fixed-read evidence. The execution-owner and later
preflight topology remain separate and unauthorized.

```text
pure owner implementation = blocked
Git execution owner implementation = unauthorized
fixed test metadata/content extraction = unauthorized
protocol redraft = unauthorized
G12 = unauthorized
```

No fallback to existing source, existing tests, authorized frozen test blobs, artifacts or fixed inputs is permitted to
resolve the clarification gaps.

## Allowed checks and zero-access declaration

G11O used only:

```text
committed G11L/G11M/G11N research-document reads
Git commit, parent, changed-path, document-blob and ancestry metadata for G11M/G11N
text consistency searches within the committed G11N document
whitespace and Markdown-fence checks over G11O
exact-path status for G11N/G11O only
```

Observed access and side effects:

```text
existing source/test/frozen-blob content reads = 0 / 0 / 0
worktree source/test reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
manifest/development operations = 0 / 0
publisher/study/spent-source operations = 0 / 0 / 0
selection/final operations = 0 / 0
imports/compile/execute/pytest = 0 / 0 / 0 / 0
context reads/changes = 0 / 0
source/test/data/spec changes = 0 / 0 / 0 / 0
staging/commits = 0 / 0
```

This record contains protocol labels, committed research identities, abstract invented counterexamples and bounded
findings only. It contains no source/test content, frozen blob bytes, artifact values, fixed-input values,
fixture/candidate text, metric row, chat, private identifier, prompt, URL, secret, search evidence or model output.

## Checks, decision, and next gate

```text
G11N commit/parent/blob/one-path ownership = pass
G11M commit/parent/blob/one-path ownership = pass
G11M -> G11N direct ancestry = pass
positional-only API and argument/body boundary = pass
root and metadata schemas = pass
decode/parse stage order = pass
literal grammar/numeric/set normalization = pass
scope/assignment/assertion locator grammar = pass with whole-section finding
27 occurrences / 26 unique and schedules sharing = pass
classification/merge/group projection = pass with terminal-precedence finding
sanitization/code/internal boundary = fail, material ambiguity
capability/import hostile-test oracle = fail, material contradiction
invented whole-section completeness oracle = fail, not mechanically provable
pure-result/downstream boundary = pass
check+anchor implementation gate and false test-content authority = pass
G11N independent-check decision = fail closed
```

Next gate:

```text
authorized = new standalone pre-access clarification decision addressing all G11O findings
required afterward = independent check and separate clarification anchor
not authorized = pure-owner source/test implementation or pytest
forbidden = existing/frozen test reads, source, artifacts, fixed inputs, context and G12
```
