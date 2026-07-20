# Phase-17E2 V3 typed-context selection pure-owner implementation

## Phase decision

This phase implements only the pure Phase-17E selection mechanics adapter and
invented in-memory tests. It creates no publisher, authorization manifest,
receipt, result, failure, selection locator, fixed-input reader, or final
capability.

The implementation paths are:

```text
qq_hermes_bridge/language_mechanics_v3_context_selection_study.py
tests/test_language_mechanics_v3_context_selection_study.py
```

The new owner accepts caller-supplied objects or bytes, calls the pinned base
typed-context evaluator with the exact selection binding, preserves the base
nested canonical bytes, mirrors the exact 21 mechanics gates, and computes
development-selection symmetry diagnostics. It does not compose the publisher's
outer 29-gate envelope or make receipt, operation-count, or publication claims.

## Goal, hypothesis, and scope

The goal is to establish the protocol's first capability layer before any
filesystem owner exists. The falsifiable implementation hypotheses are:

1. the module has no path, filesystem, CLI, repository, fixed-basename,
   runtime, model, search, QQ, network, thread, or process capability;
2. a new exact external source label is passed into the base evaluator's
   `selection/context_applicability_tracked_selection` binding;
3. the retained base source `7b9cd4e...` is pinned as a dependency but is
   rejected as the official new selection source;
4. the wrapper calls the base evaluator once, while the base owner remains
   responsible for its two deterministic internal core evaluations;
5. nested canonical/signature/source/binding/expected-byte validation, exact
   21-gate order, zero/false privacy fields, and symmetry diagnostics fail
   closed under hostile mutation;
6. the future caller-supplied fixed-bytes entry exists but remains locked until
   the four pure-owner implementation identities are pinned by later commits.

In scope are the pure source, invented tests, exact constants, immutable result
view, error taxonomy, and this record. Out of scope are fixed manifest/selection
bytes, Git index, development result reads, publisher implementation, outer
gates, receipt state, tracked execution, and final.

## Baseline and pinned identities

| Role | Frozen identity |
|---|---|
| Phase-17E protocol commit | `bf66c441eaf1983d748b7451e2817af8fe834b46` |
| protocol pre-anchor blob | `8dc7a498d6a231f728fe21057a6a6dff2be9147e` |
| protocol documentation anchor | `8b6bc96d69747d110daad1161e6101fe3bdb84dc` |
| base pure evaluator source | `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` |
| base pure evaluator owner blob | `ba480fe6654636f0ffc81edc33f20399164ed127` |
| development evidence commit | `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` |
| development result size | `95752` |
| development result SHA-256 | `879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac` |
| development result Git blob | `c4c2bf9cf0795aa8ee52e9862723c503f60de278` |
| development result signature | `291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9` |
| development symmetry fingerprint | `9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0` |
| development completion audit | `399d243a52538a897e3098cdbfd1875e1f736624` |

The future implementation commit, owner blob, test blob, and implementation
documentation anchor remain exact forty-zero constants. The bytes entry fails
with `selection_study:anchor_unpinned` before invoking the base dependency.

## Design and important decisions

### No extra published schema or signature domain

An early implementation draft wrapped the nested result in an additional signed
`selection-study` JSON object. Review identified that Phase-17E freezes the base
selection-binding nested signature and the later publisher outer schema, but not
an intermediate published schema/domain. The draft was removed before handoff.

The final design keeps the base nested canonical bytes as the only immutable
mechanics bytes. `SelectionStudyEvaluation` is a frozen/slotted in-memory view
containing:

- exact nested bytes, SHA-256, and Git blob;
- the external pure-owner source label;
- the ordered 21-gate mirror and all-pass boolean;
- development and selection aggregate fingerprints;
- five selection category digests and development-equality booleans;
- aggregate zero counts and false claims as immutable tuples.

The future publisher can consume these fields and independently validate the
nested bytes, but the pure owner cannot make publisher lifecycle claims.

### External source label

The source label is an exact lowercase 40-hex caller value. String subclasses,
uppercase, wrong length, null, and known spent sources fail with the fixed
`selection_study:source_identity` code. The base evaluator receives this new
label directly, so the nested mechanics source is not falsely presented as
`7b9cd4e...`.

### Base dependency and one-call boundary

`evaluate_selection_payload` calls
`language_mechanics_v3_context_study.evaluate_partition_payload` exactly once
with the selection binding. `evaluate_selection_bytes` has the corresponding
future bytes shape but is anchor-locked in this phase. No confirmation call or
second wrapper replay is added. The base owner still owns its frozen two-core
determinism check.

### Symmetry diagnostics

The overall advancement diagnostic compares the selection result's frozen
aggregate fingerprint against the committed development fingerprint. Five
development category references were computed once from the committed
development aggregate during implementation review and are pinned as constants:

```text
condition_metrics = 8d686d0faada41a96fe26b6d5a3536c915063c91663d790d829601d791bfdb1c
contrasts = a15c5f4003448105deb15958785cc3f0ecd9882d4b84aaf10044cef771e24025
bootstrap = 12f8b8f621a68fb9351c236cbd2cd4696bcb1cbc3fdc23d88be3bde8f63c4a8a
leave_one_group_out = 4e2409acfa2036201b61a23e3ae8259ff50189f9aa11a155c1e8880e819cf46b
schedule_inventory = db565ce91673b4f1b1c3ddd30f5d7207dd1769a7f907d438d10799f9c17868c6
```

Runtime selection evaluation does not read the development artifact. The
selection category digests are recomputed from the nested object. Equality is
reported per category and as `all_categories_equal`; only the separately frozen
overall aggregate fingerprint controls full-symmetry diagnosis.

### Validation and error boundary

The owner delegates canonical bytes and signatures to the sole canonical owner
and delegates nested result validation to the pinned base evaluator. It then
checks exact binding/source, gate order and booleans, aggregate fingerprint,
zero/false fields, and required symmetry categories. Errors are content-free and
follow the protocol's exact twelve-code order.

## Tests and results

Focused command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_context_selection_study.py
```

Final result after removing the unregistered wrapper schema and fixing the
independent-check identity findings:

```text
19 passed in 0.06s
```

Coverage includes:

- exact protocol/base/development pins and public API;
- static absence of filesystem, CLI, subprocess, fixed basenames, and output
  paths;
- one invented base-wrapper call with exact selection binding/source;
- future bytes entry locked before dependency invocation;
- private anchor injection proving the future bytes call shape without reading
  fixed bytes;
- exact 21-gate mirror and false-gate preservation;
- overall equal/different symmetry and single-category equality behavior;
- strict source labels and spent-source rejection;
- expected-byte mismatch, actual invalid nested signature/canonical bytes,
  gate-order mutation, privacy mutation, and missing symmetry category;
- immutable aggregate zero/false fields.
- literal, locally owned 21-gate, zero-count, and false-claim tuples rather than
  aliases to mutable base-module globals;
- a reachable base identity guard covering schema, selection binding/signature
  domain, public API, gate/privacy tuples, pure implementation commit/blob/test/
  anchor, and retained failure/spent source;
- a reachable development evidence guard covering commit, size, hash, blob,
  signature, overall fingerprint, completion audit, and all five category
  digests;
- exact base canonical/schema/signature/replay error mapping and generic nested
  error fallback;
- rejection of the Phase-16 spent tracked source
  `5a6f7e31f2c9257db8546f62dd0a2801a5a89516` in addition to the Phase-17D
  spent evaluator and publisher labels.

Final authorized verification:

```text
new focused owner tests = 19 passed in 0.06s
new source/test py_compile = exit 0
documentation consistency = 6 passed in 0.04s
Trellis validation = implement 74 valid, check 74 valid
scoped diff check = exit 0, no finding
```

### Invalid broad-verification attempt

Before the verification scope was narrowed, one combined command attempted a
broad repository suite. Its ignore list was incomplete: in particular it did
not exclude `tests/test_language_mechanics_v3_fixture_artifacts.py`. The run was
terminated by the main session after approximately 63 seconds. The highest
visible quiet-pytest progress was `27%`; the output showed several failures but
did not identify the last collected or executed test. It is therefore impossible
to prove that the omitted reader had not already run.

This command is **not evidence** for this implementation. It must not be counted
as repository-safe, selection-safe, final-safe, or regression evidence. Because
the omitted reader may access the currently sealed v3 selection/final family,
this record conservatively classifies the event as:

```text
possible_unauthorized_future_partition_read = true
selection_access_zero_for_this_session = not_proven
final_access_zero_for_this_session = not_proven
repository_safe_verification = not_reached
tracked_selection_advancement = blocked_pending_lifecycle_decision
```

The pure owner and its focused tests contain no such reader and intentionally
created no Phase-17E fixed output. No publisher or tracked selection command was
run. Those source-level facts do not erase the possible read caused by the
separate broad test command. A later audit must decide whether the sealed
selection identity is still usable or whether the research question requires a
new version; this implementation record does not decide that question.

A separate attempted dependency-focused command produced `28 passed, 1 failed`
because a historical Phase-17D test still asserted that a now-frozen
implementation identity was zero. That command is also outside the final
authorized verification set and is not used as evidence here.

## Privacy, safety, and observability

No fixed fixture, development result, selection, final, authorization, receipt,
result, or failure path is named or opened by the new source or its focused
tests. Focused tests use invented objects/bytes and private monkeypatch injection
only. They consume no old v1/v2 sealed bank, real chat, prompt, URL, group
identifier, style marker, model, runtime, search, OCR, QQ, network, process, or
private input.

The accidentally broad repository command described above had an incomplete
exclusion list. Its possible sealed future-partition read is a session-level
privacy/access-boundary incident and prevents a blanket zero-read claim for the
overall implementation session.

The in-memory result carries only aggregate digests, booleans, fixed identities,
and zero/false claims. It contains no raw case, turn, candidate, group/session/
speaker token, fact, echo phrase, or bootstrap draw.

## Rollback

Before an implementation commit, rollback deletes the new source, test, and this
record together. It does not change the Phase-17E protocol/anchor, base evaluator,
development evidence, or any retained failure/result.

After an implementation commit, rollback must revert that commit as a unit and
preserve its historical identity. No rollback authorizes publisher work, fixed
selection access, or final.

## Known limitations and next gate

- Tests validate adapter behavior with invented payloads and private dependency
  injection; they do not open the fixed selection bytes.
- The module pins the committed base source/blob as constants but, by design,
  cannot independently inspect Git or its own source blob.
- Category references are project-internal committed-aggregate digests, not an
  external oracle.
- A passing nested 21-gate view is not an outer 29-gate result and cannot
  authorize final.
- Repository-safe verification is absent, and a possible unauthorized sealed
  future-partition read occurred through an incompletely excluded broad test
  command. Tracked selection must remain blocked until that lifecycle issue is
  resolved in a separate audited decision.

Publisher implementation, authorization manifest, tracked selection, fixed
outputs, and final all remain unauthorized. The code may be reviewed as a pure
owner implementation, but progression to a source freeze or tracked publisher
requires an explicit lifecycle decision about the possible future-partition
read; this record does not silently authorize continuation.

## Commit anchors

Implementation commit: pending main-agent commit.

Owner Git blob: pending implementation commit.

Focused test Git blob: pending implementation commit.

Implementation-record pre-anchor Git blob: pending implementation commit.
