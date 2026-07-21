# Phase-17F6 V4 fixture publisher implementation

## Phase decision

This phase implements the separate, receipt-first V4 fixture publisher and its invented temporary-root tests:

```text
qq_hermes_bridge/language_mechanics_v4_fixture_publication.py
tests/test_language_mechanics_v4_fixture_publication.py
```

The pure fixture owner remains unchanged and filesystem-inert. The public fixed command remains disabled because
`FIXED_PUBLICATION_AUTHORIZED` is exact `False`; no fixed V4 artifact was created and the valid fixed command was not
executed.

## Goal, hypothesis, and scope

### Goal

- separate fixed filesystem capability from the frozen pure fixture owner;
- pin the pure-owner source-freeze commit and blob;
- require the pure owner to report `implementation_frozen` with exact implementation identities;
- implement the exact CLI shape `--publish --source-commit <40-lowercase-hex>` without path overrides;
- implement durable receipt-first, no-replace, no-retry publication mechanics;
- validate the exact 11-event success order and fixed 10-code error order;
- exercise successful and hostile transactions only in temporary directories with invented authorization.

### Hypothesis

If fixed CLI admission, repository/source validation, receipt creation, rendering, per-target publication, result
publication, and failure retention are distinct ordered capabilities, then a future one-shot preflight can authorize a
single source-bound transaction without restoring path or CLI capability to the pure owner.

### Scope

In scope:

- publisher implementation and exact focused tests;
- temporary invented success/failure transactions;
- canonical receipt/result/failure validation;
- source/index/output capability boundaries;
- publisher implementation identity placeholders for a later constants-only freeze.

Out of scope:

- executing the fixed valid CLI;
- creating `tests/fixtures/language_mechanics_v4_*` files;
- publisher independent-check, documentation anchor, source freeze, or fixed-publication preflight;
- development mechanics, tracked selection, or final access;
- reading or deriving any v1/v2/v3 future partition.

## Baseline and frozen identities

The baseline is the committed Phase-17F5 pure-owner source freeze:

```text
fixture source-freeze commit = 04c1ba05279816104f626438de072675e5c0d13a
fixture frozen source blob = 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6
fixture implementation commit = 82b09de1714e09f2658069889df4c052b79a8b9b
fixture implementation owner blob = 7a71332b5a556e8c84c4659c14a88a37376d16c0
fixture implementation test blob = ca05108b407846e258dacea583fad73c2452ef9d
fixture implementation anchor = bf7c27a3d521172e65e5b1c39b37584040629249
```

The publisher checks that the current pure capability contains those exact identities, reports
`implementation_frozen`, and retains pure-owner `fixed_publication_authorized=False`.

## Variables, feature groups, and conditions

### Capability conditions

```text
public import/default/help/invalid CLI = inert
valid fixed CLI while authorization false = source refusal before render/path probing
private invented temporary authorization = publisher lifecycle test only
unknown authorization object = source refusal
```

### Publisher implementation lifecycle

The module reserves four exact zero-40 implementation identity placeholders:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

All-zero plus the exact false evidence claim is `publisher_implementation_pending`. Four exact nonzero lowercase-40
values plus the same exact false evidence claim are `publisher_implementation_frozen`. Mixed, malformed, uppercase,
subclass, wrong-type, or a non-false authorization claim fails as `fixture_v4_publication:source`. The implementation
phase keeps the pending state. The later four-constant source freeze makes the already implemented fixed entry
technically reachable; the separate preflight supplies the one-shot external authorization and does not require a
post-preflight code or boolean edit.

### Publication feature groups

1. Source admission: exact lowercase source label, pure-owner source freeze, implementation identities, future
   implementation/anchor ancestry, repository HEAD, frozen owner blob, and historical publisher source/test blobs.
2. Index admission: exact related path allowlist, Git index v2/v3 plus zero-or-one bounded opaque `TREE` parsing through
   the frozen Git-index owner, HEAD projection equality, and no related worktree drift.
3. Output admission: one fixed target map, component-wise no-follow opening of one shared parent, one stable directory
   descriptor held for the entire transaction, and complete target absence relative to that descriptor before receipt.
4. Receipt: canonical signed JSONL, exact prefix of the 11-event order, per-line previous-byte SHA-256 binding, exact
   intent/published identity equality, fsync, stable-descriptor/inode read-back, regular/single-link/mode checks, and
   directory fsync before rendering.
5. Artifact publication: all four artifacts rendered in memory after `attempt_started`; intent binds expected identity;
   each target uses `O_CREAT|O_EXCL|O_NOFOLLOW`, mode `0644`, fsync, directory fsync, and exact read-back.
6. Result: `result_intent`, signed no-replace result, exact artifact and receipt-prefix binding, inode-preserving
   read-back, then terminal `result_committed` whose identity must equal the actual result bytes.
7. Failure: after a durable receipt prefix and before result visibility, retain one signed content-free failure whose
   prefix identity equals the actual retained receipt; never delete already published targets and never retry the same
   root/source.

### Experimental conditions

Focused tests cover:

- full temporary success using the real frozen pure renderer;
- pre-receipt fixed-authorization refusal;
- pre-existing target refusal;
- invented render, write, read-back, result, and failure-writer faults;
- receipt truncation, reorder, duplication, unsigned mutation, and re-signed semantic drift;
- result re-signed status drift;
- pending/frozen/mixed publisher identity states and frozen-entry reachability without changing the false evidence
  claim;
- parent symlinks, parent replacement after receipt, target creation races, and stable-directory/inode read-back;
- synthetic clean/dirty Git index projection, bounded `TREE` rejection, historical blob drift, exact source-freeze
  reconstruction, preflight-HEAD binding, and subprocess error normalization;
- static absence of path/seed/retry/force/overwrite CLI arguments and predecessor fixture imports.

## Implementation changes and design decisions

### Separate owner

The publisher imports the pure V4 owner but does not modify it. The pure owner still accepts objects/bytes only and has
no filesystem or repository API. The publisher is the sole module that owns `Path`, `os`, Git process/source checks,
index bytes, and fixed target creation.

### CLI and authorization

The public CLI accepts only:

```text
--publish --source-commit <40-lowercase-hex>
```

No arguments can select root, output, partition, seed, retry, force, or overwrite. Import, no arguments, and help do not
call the fixed runner. Invalid shape emits only `fixture_v4_publication:cli`. The exact valid shape currently emits only
`fixture_v4_publication:source`, before target construction or pure rendering, because publisher identities are still
pending. After the later four-constant source freeze, repository/source checks become reachable while the evidence
claim remains exact false; only the separate preflight may authorize executing that already frozen command.

### Receipt event order

The successful order is exact:

```text
attempt_started
manifest_intent
manifest_published
development_intent
development_published
selection_intent
selection_published
final_intent
final_published
result_intent
result_committed
```

Each artifact intent binds the expected bytes/SHA-256/Git-blob identity computed after the durable attempt. Published
events must repeat the exact paired identity after descriptor- and inode-bound read-back. The result intent remains
identity-free to avoid a self-reference; the terminal event binds the actual published result identity. Result
validation requires the actual artifact bytes and complete receipt, recomputes the ten-event prefix, and rejects a
coherently re-signed but differently bound result or terminal receipt.

### Error order

The exception exposes exactly one of:

```text
fixture_v4_publication:cli
fixture_v4_publication:source
fixture_v4_publication:index
fixture_v4_publication:output
fixture_v4_publication:receipt
fixture_v4_publication:render
fixture_v4_publication:write
fixture_v4_publication:readback
fixture_v4_publication:result
fixture_v4_publication:failure
```

No public exception includes argument content, path, errno, Python exception text, fixture literal, candidate, prompt,
or private input.

### Repository source boundary

The fixed source verifier is implemented but deliberately unexecuted in this phase. Once later constants and
authorization are frozen, it requires:

- repository top-level identity and `HEAD == --source-commit`;
- pure source-freeze, publisher implementation, and publisher documentation-anchor ancestry;
- exact frozen pure-owner blob at the supplied source;
- exact historical publisher owner/test blobs at the implementation commit;
- unchanged test blob at the supplied source;
- publisher source bytes equal to the implementation source with exactly the four identity placeholders replaced;
- the supplied source is the exact commit where the fixed preflight record last changed, while the publisher blob at
  that descendant remains the exact reconstructed four-constant freeze;
- exact related Git-index projection for protocol/correction/source-freeze/implementation records and source/tests;
- no related unstaged worktree drift.

Git index bytes are parsed through `language_mechanics_v3_git_index`; opaque `TREE` payload content is never decoded or
reported.

## Privacy, safety, observability, and rollback

- Test payloads are invented, sanitized, offline-only, and written only under pytest temporary roots.
- The standalone records contain no fixture literals, candidate text, chat, QQ identifiers, prompts, URLs, secrets,
  private paths, or search evidence.
- Receipt/result/failure expose only schemas, fixed events/codes, source identities, artifact aggregate identities,
  zero counts, and false claims.
- Model, runtime, search, OCR, OneBot/QQ, network, thread, private-input, and predecessor read counts remain zero.
- Language-effect, model-generation, human-preference, runtime, production, selection, and final claims remain false.
- No existing target is deleted, renamed, repaired, overwritten, or regenerated. A post-receipt failure leaves the
  receipt prefix and already published targets in place.
- Before commit, rollback is deletion of the new publisher source/test/records. After commit, retain the implementation
  identity and create a new implementation version for semantic corrections; do not amend or hide failures.

## Tests, commands, fixtures, and results

### Exact positive allowlist

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture_publication.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v4_fixture_publication.py \
  tests/test_language_mechanics_v4_fixture_publication.py

git diff --check

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

No broad pytest root, historical artifact reader, fixed publication command, or predecessor future reader is included.

### Focused result

After retaining and correcting Phase-17F6A:

```text
20 passed in 3.59s
named py_compile = passed
Trellis implement/check = 81 / 81
```

The success test uses the actual frozen V4 renderer in a temporary directory. Failure tests replace only the renderer
boundary with small invented canonical bytes so they can isolate lifecycle stages without changing fixed artifacts.

### Invented data topology

No new benchmark dataset or fixed fixture was authored. The only publication input with benchmark topology is the
existing pure owner rendered in memory during one temporary success test:

```text
per partition = 120 cases / 10 groups / 40 sessions / 720 candidates
total = 360 cases / 30 groups / 120 sessions / 2160 candidates
```

Those temporary bytes are not fixed artifact identities and are not stored in the repository.

## Retained implementation failure

Phase-17F6A records the initial failure-injection harness defect:

```text
1 failed, 14 passed in 3.32s
```

The test-only `failure` plan did not first enter failure handling. The correction made the composite fault reachable;
it changed no fixed behavior or artifact identity. The negative history remains separate.

## Known limitations

- Fixed repository source/index verification is implemented but has not been executed because fixed authorization is
  false and the valid command is forbidden in this phase.
- Publisher implementation identities are placeholders pending commit, independent check, and documentation anchor.
- No fixed receipt/result/failure identity exists.
- A result write/read-back failure after result visibility cannot safely create a mutually exclusive failure artifact;
  such a source would remain spent with the nonterminal receipt and visible invalid result for later retained audit.
- Publication mechanics do not establish language-mechanics effects, model naturalness, human preference, runtime
  behavior, or production impact.

## Exact commit or rollback point

```text
publisher implementation commit = pending
publisher owner blob = pending
publisher test blob = pending
implementation record blob = pending
Phase-17F6A failure record blob = pending
```

## Follow-up questions and next gate

The next permitted step is an independent, post-commit review of source/test identities, exact positive allowlist,
repository verifier capability, receipt/result/failure reconstruction, and fixed-artifact absence. Only after a separate
check record may a documentation anchor authorize a constants-only publisher source freeze.

```text
publisher implementation = complete pending independent check
publisher source freeze = unauthorized
fixed publication preflight = unauthorized
fixed fixture transaction = unauthorized
development evaluator = unauthorized
selection/final = unauthorized
```
