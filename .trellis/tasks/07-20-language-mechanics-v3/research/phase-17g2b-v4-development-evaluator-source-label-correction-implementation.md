# Phase-17G2B V4 development evaluator source-label correction implementation

## Phase goal, hypothesis, and scope

This phase implements only the narrow executable delta authorized by Phase-17G1A, independently checked by
Phase-17G1AA, and anchored by Phase-17G1B. It binds the committed external-source-label correction into the pure V4
evaluator result without making the evaluator predict or inspect its own future source-freeze commit.

Hypothesis: a pure evaluator can validate an exact caller-owned lowercase-40 label, execute two label-free mechanics
cores, construct two independent same-label signed results, and bind four exact correction-governance identities while
leaving repository proof to a future publisher and committed preflight.

Authorized executable scope was limited to:

```text
qq_hermes_bridge/language_mechanics_v4_study.py
tests/test_language_mechanics_v4_study.py
```

This phase also creates this standalone implementation record and retains the separate Phase-17G2B1 negative run. It
does not modify Phase-17G2 or Phase-17G2A history.

## Baseline and frozen governance identities

```text
Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G initial anchor commit = 940691dcf53ace3338584c4012cde829bb3f4306
source-label correction commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
source-label correction Git blob = 16b82b456428e06973e03da704013c43da4f5765
source-label correction anchor commit = bddba8e0b08329c458754b76b51640a74ac52d1e
source-label correction anchor Git blob = 3c31713ef68e3c2d57f322bc17703b41ec31a40d
fixed development authorization = false
```

The existing twelve `protocol_identities` fields remain unchanged. Exactly four fields were appended to the literal
governance map:

```text
phase17g_source_label_correction_commit
phase17g_source_label_correction_git_blob
phase17g_source_label_correction_anchor_commit
phase17g_source_label_correction_anchor_git_blob
```

No G3C finding key, independent-check key, evaluator self-source key, publisher key, or preflight key was added.

## Implementation delta

### Exact governance-map owner

The source now owns one literal `_EXPECTED_PROTOCOL_IDENTITIES` map and an exact built-in `PROTOCOL_IDENTITIES` working
copy. `_verified_protocol_identities()` requires:

- exact built-in `dict`, not a subclass;
- exact required source key order before canonical rendering;
- exact equality to all sixteen frozen literal key/value pairs;
- exact built-in lowercase-40 values.

This catches runtime missing, extra, swapped, wrong, uppercase, subclass, or coherently altered source maps before input
admission. The signed canonical result contains a fresh exact built-in projection. Canonical decoded map iteration order
is not treated as semantic order; exact equality and exact key set are checked instead.

### External caller-label semantics

The pure owner still does not contain an expected self source-freeze constant. Both public bytes boundaries now audit
the frozen early precedence:

```text
all argument exact types
binding
source label syntax
four prior implementation identities frozen
canonical and later boundaries
```

String subclasses fail as `study_v4:type`; exact-string uppercase, non-hex, 39-character, and 41-character values fail
as `study_v4:source_identity`; all-zero, mixed, or malformed prior identity states fail as
`study_v4:anchor_unpinned`.

An exact invented lowercase-40 label may enter the invented bytes path after tests install invented frozen prior
identities and invented expected byte identities. That behavior binds caller data only and is not described as official
Git provenance.

### Label-free core and same-label result replay

`evaluate_development_bytes` performs this auditable sequence:

1. validate early admission and expanded governance literals;
2. validate caller-owned manifest/development identities and canonical bytes;
3. invoke `_core` twice with no `source_commit` argument or field;
4. require both mechanics projections exact equal;
5. invoke `_result_unsigned` twice independently with the same exact caller label;
6. require both unsigned projections exact equal;
7. sign each independently and require canonical result bytes exact equal.

The two result constructions use separate dictionaries and separately copied input identity maps. The source label never
enters candidate scoring, typed support, A0-A6, bootstrap schedules, contrasts, metrics, or gates.

### Result validator replay

`validate_result_bytes` now performs all public exact-type checks, binding, source syntax, and prior-anchor state before
decoding result bytes. After canonical schema/signature checks it requires:

- result top-level binding equals the caller binding;
- result top-level source label equals the caller label;
- result governance map equals the sixteen literal identities;
- a fully recomputed evaluation with the same caller label renders byte-identically.

Consequently, a changed caller label, a coherently re-signed top-level label, or any coherently re-signed governance-map
mutation fails closed. `upstream_owner_identity=true` is emitted only after the expanded literal map was verified and
bound into the successful signed result.

## Variables and explicit non-changes

Changed variables:

```text
protocol identity field count = 12 -> 16
source label proof inside pure owner = exact type/shape/replay binding only
official Git equality owner = future publisher plus committed preflight
unsigned result constructions = two independent same-label constructions
```

Unchanged:

- fixture and official input byte identities;
- candidate mechanics and hard floor;
- typed support applicability;
- condition aggregates, contrasts, and A0-A6;
- complete-group and nested-session seeds, draws, and call counts;
- all 24 gate names, order, and thresholds;
- result root schema outside the explicitly corrected governance-map shape;
- aggregate privacy, zero counts, false claims, and future sealing;
- four evaluator implementation identity placeholders and `FIXED_DEVELOPMENT_AUTHORIZED=false`.

## Focused hostile tests

The focused invented-only test adds coverage for:

- the four exact correction/anchor commit/blob literals;
- retention of all twelve original keys and exact sixteen-key set;
- missing, extra, commit/blob swap, wrong correction commit, wrong correction blob, wrong anchor commit, wrong anchor
  blob, uppercase, dict-subclass, and coherently re-signed governance mutations;
- coherently re-signed top-level source-label mutation;
- changed validator caller label;
- type before binding, binding before source syntax, source syntax before anchor, and anchor before canonical decode;
- source string subclass, uppercase, non-hex, 39/41 length;
- all-zero, mixed, malformed, and invented-frozen prior identity states;
- two `_core` calls with no source label in their arguments;
- two independent `_result_unsigned` objects receiving the same caller label;
- successful 24/24 invented advancement and exact result replay.

Tests use only invented in-memory payloads, bytes, labels, and monkeypatched private admission constants. They do not read
fixed artifacts or call Git, filesystem, fixture owner, publisher, or historical regression code.

## Commands and results

Only the authorized focused checks were run:

```text
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v4_study.py \
  tests/test_language_mechanics_v4_study.py

./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_study.py
```

Run history:

```text
named py_compile before focused run = pass
first corrected focused run = 1 failed, 21 passed in 58.87s
failure cause = invalid decoded canonical-map insertion-order assertion
corrected focused run = 22 passed in 79.34s
invented development gates = 24 / 24 true
final named py_compile = pass
named AST/import/capability scan = pass, 2 files
named whitespace checks = pass, 4 files
Trellis implement/check context validation = 98 / 98 and 98 / 98
```

The first run is retained in Phase-17G2B1. No implementation behavior was weakened to correct it; only the invalid map
order assertion changed to exact equality plus exact key-set validation.

## Privacy, safety, observability, and capability boundary

```text
fixed manifest reads = 0
fixed development reads = 0
fixed receipt/result/failure creations = 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
Git/index/repository/HEAD calls = 0
filesystem/path/environment/CLI calls = 0
fixture publisher imports/calls = 0 / 0
historical artifact reader imports/calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
real chat/private input reads = 0
```

Source, tests, errors, and records contain no real chat, QQ identifier, nickname, prompt, URL, secret, private path,
search evidence, fixed fixture leaf, or bootstrap sample index. Governance values are aggregate Git identities already
committed by the authorized correction lifecycle.

## Limitations, rollback, and next gate

This implementation proves pure shape/replay binding only. It does not prove that an invented caller label is an actual
Git commit, and it does not authorize official fixed execution. A future publisher must supply its literal evaluator
source-freeze label; a committed external preflight must prove both evaluator and publisher source commits/blobs,
ancestry, authorization HEAD, and related-scope index/worktree equality.

Rollback retains Phase-17G2, Phase-17G2A, Phase-17G2B1, G3C, G1A, G1AA, and G1B. Removing the four governance fields,
restoring self-commit comparison, accepting a source subclass, weakening exact map equality, or moving repository proof
into the pure owner is forbidden.

The next gate is a corrected independent evaluator check, followed by an implementation documentation anchor and exact
four-constant evaluator source freeze. Publisher implementation and fixed reads remain unauthorized.

```text
correction implementation commit = pending
correction implementation owner Git blob = pending
correction focused-test Git blob = pending
correction implementation record commit/blob = pending
fixed development execution authorized = false
```
