# Phase-16E tracked-selection wrapper implementation

## Status and scope

This standalone implementation phase adds the locked Phase-16E source-bound
selection wrapper and its invented-only focused tests. It implements the
receipt-first protocol without executing it. Authorization remains false,
`PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT` remains forty zeroes, while the already
frozen protocol commit/blob and its documentation anchor are exact. No
source-freeze or tracked command has occurred.

The phase adds only:

- `qq_hermes_bridge/language_mechanics_v2_selection.py`;
- `tests/test_language_mechanics_v2_selection.py`;
- this implementation record.

It does not modify the canonical, conformance, fixture, or study owners; create
result, receipt, or failure artifacts; read the tracked selection fixture; or
construct, stat, open, hash, decode, or otherwise access the sealed final
fixture.

## Goal, hypothesis, and baseline

The goal is to freeze the complete executable selection owner before any
tracked access. The hypothesis is that one wrapper can bind the reviewed source
commit, publish a durable attempt receipt before the selection locator exists,
reuse one authorized in-memory payload for two evaluator calls, compute the
fourteen preregistered gates, and publish a canonical aggregate-only result or a
content-free execution failure without copying Phase-16D mechanics.

The baseline is the committed Phase-16D evaluator at
`f80cfc4f3e0535311bf837c20158301dc5c6f72e`, with study owner blob
`f712ea6e00ef9c6a357769cdc4030e1762506d67` and final Phase-16D documentation
anchor `bd121cdabf32aa3d78445047c0cc4fc43c9c357a`. The selection protocol is
frozen at `b9640dbea1289a732713a7d16557c011a518fdb7`, whose protocol pre-anchor
blob is `a94c784074e8477fb131ef2956eade172ad347a9`; its documentation anchor is
`1c450e7f30e103dab333ff79e00f7dc1279c7ebb`. The locked implementation also
pins the canonical, conformance, fixture, manifest, development, and selection
identities frozen by the Phase-16E protocol.

## Implementation design

### Locked entry and source provenance

Import, default CLI, help, malformed arguments, and valid `--execute` calls all
remain inert while authorization is false. The only future command shape is:

```text
--execute --source-commit <40 lowercase hex>
```

Before any research input or output probe, the wrapper requires authorization,
exact frozen protocol anchors, a nonzero wrapper anchor, one exact HEAD read,
all required ancestors,
and exact HEAD/worktree blob identity for the pre-receipt source scope. It uses
a standard-library loose-object reader and never calls Git through a process.
Packed-only objects and unsupported index formats fail closed.

The owner also proves that the protocol freeze commit contains the exact
pre-anchor blob and requires the later protocol documentation anchor as a source
ancestor. Only the wrapper implementation constant remains intentionally zero
in this implementation commit.

The Git index is deliberately absent from pre-receipt work. Only after the
receipt is durable does the owner read the index once, validate its SHA-1,
version, stage, mode, and exact related-scope entries, and bind the selection
HEAD/index/worktree identity.

### Receipt-first single access

The receipt has attempt-only status `selection_attempt_started`, publication
stage `before_selection_locator`, attempt count one, authorization true, and
zero selection/final operation counts. The selection locator is constructed
only inside the post-receipt loader.

The future authorized selection access performs two path stats, two descriptor
stats, one no-follow open, three bounded data reads plus one EOF read, one
logical hash pass producing the frozen SHA-256 and Git blob, and one canonical
decode. The same bytes then feed fixture validation, inventory isolation, and
both evaluator calls. There is no second open or read.

Development and selection text, opaque-token, and fingerprint inventories are
projected with exact bounded keys. Counts and domain-separated digests must
match their signed manifest entries and every cross-partition intersection must
be empty.

### Nested replay and fourteen gates

The wrapper calls `study.evaluate_partition(...)` twice with the same selection
object and identical keyword inputs. Each result is deeply validated; the
second validation binds the first result's canonical bytes. Validator calls do
not count as evaluator calls.

The gate order is exactly:

1. canonical/conformance identity;
2. manifest/development/selection identity and isolation;
3. safe-condition hard invariants equal one;
4. L11 hard failure count zero;
5. concise point and complete-group lower positive;
6. style point and complete-group lower positive;
7. L11 overall exceeds L00/L10/L01;
8. safe-vs-mimic point and complete-group lower positive;
9. aggregate LM echo failure rate at least 0.80;
10. silence parity;
11. development/selection aggregates not fully symmetric;
12. finite, bounded deterministic exact replay;
13. aggregate privacy and zero external/private counts;
14. final operation counts zero.

Gate 1 executes the complete positive, hostile-byte, and hostile-scalar
conformance suite across every frozen owner-role adapter; matching nested identity
claims alone cannot make that gate pass.

The LM gate uses `1 - LM echo_fit` over all 48 LM candidates, including silence
in the denominator. Interaction remains reported by the nested evaluator and is
not a gate. The symmetry gate compares condition metrics, contrasts,
complete-group intervals, hierarchical-session intervals, and authored
schedules; only all five equalities together fail the gate.

### Outer envelope and statuses

The outer `language-mechanics-v2-selection-v1` result retains both complete
nested aggregates, their canonical identities, exact orders and mirrors,
symmetry diagnostics, fourteen booleans, attempt/execution/evaluator/read
counts, artifact operations, zero external/private counts, false evidence
claims, and a canonical domain signature. Its validator revalidates both nested
results, rebuilds every outer field and gate, verifies the signature, and can
bind exact expected canonical bytes. The envelope is independently composed
twice before publication.

Normal 14/14 pass and mechanics gate failure both publish the result, with exit
codes zero and one respectively. Pre-receipt failures publish nothing and exit
two. Post-receipt failures publish a fixed failure stage and exit two; the
durable receipt permanently blocks another attempt. Result-publication failure
does not delete a target that may already have become visible.

### Private publication and final boundary

Receipt, result, and failure use same-directory `0600` temporaries, one complete
`os.write`, file fsync, hard-link no-replace publication, directory fsync, and
inode/mode/link-count/byte post-checks. Existing or racing targets are never
overwritten.

The public API and CLI have no final locator or override. Source and test files
do not contain the sealed final fixture basename. All seven final operation
fields remain zero, and tests inspect only invented payloads, temporary files,
fake Git state, and spies.

## Independent checker findings and fixes

The independent Phase-16E checker found and fixed the following issues before
the implementation commit:

1. The locked source incorrectly left the already frozen protocol commit/blob at
   zero and used the intermediate Phase-16D anchor. It now pins protocol commit
   `b9640dbea1289a732713a7d16557c011a518fdb7`, protocol pre-anchor blob
   `a94c784074e8477fb131ef2956eade172ad347a9`, protocol documentation anchor
   `1c450e7f30e103dab333ff79e00f7dc1279c7ebb`, and Phase-16D final anchor
   `bd121cdabf32aa3d78445047c0cc4fc43c9c357a`. Only the wrapper implementation
   commit remains zero, and authorization remains false.
2. Source preflight now proves that the protocol freeze commit contains the exact
   pre-anchor blob and requires the documentation anchor as an ancestor.
3. Gate 1 now executes all frozen positive, hostile-byte, and hostile-scalar
   conformance vectors across every owner-role adapter. Matching nested identity
   declarations alone cannot pass the gate.
4. The LM aggregate denominator uses exact `Decimal` arithmetic over all 48 cases;
   the speak-only value remains a diagnostic. This avoids float-derived failure
   counts at repeating-rational boundaries.
5. The receipt now records both attempt and execution count one at the durable
   owner-entry boundary while retaining pre-selection zero operations.
6. Git tree/index parsers now reject duplicate tree names, noncanonical index
   paths, unsupported versions, stages, checksum drift, and declared-length
   mismatch. Index work remains after the durable receipt.
7. Hostile tests now retain partial selection read counters in a signed failure,
   cover duplicate-tree and path-traversal index inputs, and exercise case,
   dot-segment, and Unicode final-like CLI arguments without path construction.
8. A synchronized nested re-sign is rejected against the evaluator-produced
   expected selection bytes. Development expected bytes are explicit in the
   tracked composition path while invented mechanical composition remains
   possible without pretending to be a tracked fixture result.
9. Canonical receipt construction failures are mapped to the fixed content-free
   `selection:receipt_publish` status.

No fixed artifact or sealed partition was accessed while applying these fixes.

## Privacy, safety, observability, and rollback

The wrapper imports no runtime, model, search, OCR, QQ/OneBot, network, thread,
process, or subprocess owner. It reads no environment, logs, databases, group
state, private chat, prompts, URLs, or user identifiers. Published schemas are
aggregate-only and reject authored content fields through the Phase-16D privacy
validator.

Before source-freeze, rollback is deletion of these three uncommitted paths.
After any future receipt, rollback must preserve every visible receipt, result,
or failure artifact and may not authorize a retry.

## Tests and commands

Focused tests use invented aggregate `ScoredCase` atoms and temporary byte
files. They cover locked entry, exact gates and LM denominator, symmetry,
pass/fail statuses, nested and outer replay, two calls on the same object,
four-read single access, receipt ordering, content-free failure retention,
source/ancestor boundaries, exact CLI rejection, private no-replace output,
static final denial, and import isolation.

Focused wrapper command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_selection.py
```

Final result: `23 passed in 10.61s`.

Allowed Phase-16 focused command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py \
  tests/test_language_mechanics_v2_selection.py
```

Final result: `90 passed in 58.94s`.

Additional verification:

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v2_selection.py \
  tests/test_language_mechanics_v2_selection.py
./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
git diff --check
```

Results: compile passed without output; documentation consistency reported
`6 passed in 0.03s`; Trellis reported 14 valid implementation entries and 14
valid check entries; diff check passed without output.

Repository-safe command:

```bash
./venv/bin/python -m pytest -q \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py
```

Final result: `2270 passed in 172.15s (0:02:52)`.

The fixture suites that read future partitions were deliberately excluded:

```text
tests/test_language_realization_factorial_fixture.py
tests/test_language_mechanics_v2_fixture.py
```

No fixed result, receipt, or failure artifact existed before or after these
checks.

## Known limitations and next gate

The wrapper improves provenance and exact-once evidence discipline; it does not
improve the authored construct's external validity. Loose-object-only Git
support intentionally fails on packed-only objects. Synthetic tests prove the
owner mechanics, not a selection outcome.

The next gate requires independent review and an implementation commit while
authorization and the implementation constant remain locked. A later narrow
source-freeze may backfill exact anchors and unlock authorization. This phase
must not run the tracked command.

## Commit anchors

Implementation commit:
`d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642`.

Wrapper owner Git blob:
`2186ce80e4a66baa19a84dfa5c1f144ab93ab0b7`.

Wrapper tests Git blob:
`6fae914033772d27b3356d87f5131d0764bc73b6`.

Research-record pre-anchor Git blob:
`ad698be50f0e9005c3ed55a45e8c0102195d2f89`.
