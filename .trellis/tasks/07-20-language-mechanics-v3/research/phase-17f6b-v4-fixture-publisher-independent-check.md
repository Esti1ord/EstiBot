# Phase-17F6B V4 fixture publisher independent check and correction

## Phase decision

The independent review found and corrected material publication-boundary defects in the uncommitted Phase-17F6
publisher. The corrected implementation now passes its exact positive allowlist:

```text
20 passed in 3.18s
named py_compile = passed
untracked-file diff checks = passed
Trellis implement/check = 81 / 81
fixed V4 fixture publication paths in repository status = absent
```

The fixed publication command was not executed. All fixed V4 fixture receipt, artifact, result, and failure paths remain
absent from the research change set.

## Goal, hypothesis, and scope

### Goal

- independently audit the publisher against the Phase-17F protocol and Phase-17F5 owner freeze;
- remove parent-directory and target-name TOCTOU capability;
- bind receipt semantic pairs and result/failure evidence to actual bytes;
- make the repository verifier prove an exact four-constant freeze and unchanged test;
- make the pending/frozen/preflight lifecycle executable without an unplanned later code toggle;
- add invented hostile coverage for repository, index, source, no-replace, and error normalization.

### Hypothesis

If every output operation remains relative to one stable directory descriptor, every visible file is read back through
the same descriptor and inode, receipt semantic pairs are exact, and source admission reconstructs the frozen publisher
from the historical implementation blob, then a later external preflight can authorize one exact source-bound
transaction without permitting path redirection, silent code drift, overwrite, or evidence rebinding.

### Scope

Reviewed and corrected only:

```text
qq_hermes_bridge/language_mechanics_v4_fixture_publication.py
tests/test_language_mechanics_v4_fixture_publication.py
phase-17f6*.md
```

The pure V4 owner was not modified. No broad pytest root, historical evidence reader, retired future reader, or fixed
valid publication was run.

## Baseline, variables, feature groups, and conditions

### Baseline

- Pure owner source freeze: `04c1ba05279816104f626438de072675e5c0d13a`.
- Pure owner frozen blob: `66dfbb4ecb3dec5aebd6e856ffb8593577d358a6`.
- Initial Phase-17F6 focused result: 15 passing tests.
- Publisher identities: four zero placeholders; fixed evidence claim exact false.

### Variables and feature groups

1. Filesystem anchoring: pathname reopen versus stable component-opened directory descriptor.
2. Evidence semantics: individually valid identities versus exact intent/published pair equality and byte binding.
3. Source provenance: ancestry/blob checks alone versus exact implementation-to-freeze reconstruction and exact
   preflight-HEAD binding.
4. Index projection: untested parser seam versus synthetic clean, dirty, staged, malformed `TREE`, and subprocess faults.
5. Lifecycle: false claim used as an impossible runtime toggle versus pending identities as the implementation lock and
   frozen identities as the preflight-ready entry.
6. Exact-once output: preflight absence alone versus `O_EXCL`, stable descriptor, inode read-back, and result/failure
   mutual exclusion under a racing creator.

### Conditions

- Positive: invented temporary publication with exact 11-event success order.
- Parent hostile: symlinked parent before entry and parent replacement after durable receipt.
- Target hostile: racing creator wins the target name before publication.
- Receipt hostile: re-signed intent/published mismatch and terminal result-identity drift.
- Result/failure hostile: re-signed but incorrect receipt-prefix identity.
- Repository hostile: wrong historical blob, unstaged drift, staged drift, descendant HEAD, malformed bounded `TREE`, and
  unexpected subprocess failure.
- Lifecycle hostile: pending, frozen, mixed, malformed, and non-false evidence-claim states.

## Findings and corrections

### 1. Parent-directory TOCTOU and symlink race

Finding: preflight used `Path.lstat()`, but receipt, artifacts, result, failure, parent fsync, and read-back reopened full
paths later. An attacker could replace `tests/fixtures` between admission and creation.

Correction:

- open repository root and each fixed parent component with directory/no-follow flags;
- hold the final parent descriptor for the whole transaction;
- perform absence checks, `O_EXCL` creates, stat, fsync, read-back, result/failure exclusivity, and receipt appends by
  basename plus `dir_fd` only;
- bind every read-back to the created file's device/inode, exact mode, regular type, and single link.

A parent swap after receipt now cannot redirect any byte into the replacement directory. A pre-existing parent symlink
fails before receipt and render.

### 2. Receipt semantic equality

Finding: the validator checked each artifact identity shape but accepted a re-signed published event whose identity did
not equal its preceding intent.

Correction: each of the four intent/published pairs must have identical role and identity. Sequence, prior-line hash,
source, schema, zero counts, false claims, and fixed event order remain mandatory.

### 3. Result and failure binding

Finding: result and failure validators accepted a syntactically valid receipt-prefix aggregate without receiving the
actual receipt bytes. Result validation also did not require actual artifact bytes or prove the terminal receipt identity
equaled the result bytes.

Correction:

- result validation requires actual artifact bytes and the ten- or eleven-event receipt;
- it recomputes all artifact identities, checks each receipt pair, checks the exact ten-event prefix aggregate, and for a
  terminal receipt checks `result_committed` against the actual result bytes;
- failure validation requires the actual one-to-ten-event receipt and exact prefix aggregate;
- only post-receipt stages may appear in a retained failure;
- a visible result, including a partial result created before an error, excludes failure creation.

### 4. Repository source and index verification

Finding: the source/index verifier had no executed test. It pinned historical blobs but did not prove that the supplied
HEAD publisher was only the planned four-constant freeze or require the test to remain unchanged at HEAD. The first
check correction briefly bound HEAD to the publisher file's last-change commit; final review rejected that rule because
the mandated Phase-17F7 documentation preflight is a later commit.

Correction:

- pin the exact pure implementation identities from Phase-17F5 rather than trusting mutable module constants;
- require implementation and anchor ancestry, exact pure owner blob, exact historical publisher source/test blobs, and
  the same test blob at supplied HEAD;
- load the historical and supplied publisher blobs through Git and reconstruct the latter by exactly four placeholder
  replacements;
- require the supplied source commit to be the exact last change of the fixed Phase-17F7 preflight record, while the
  publisher blob at that docs-only descendant remains byte-identical to the reconstructed four-constant freeze;
- read the Git index by stable no-follow descriptor, parse only v2/v3 plus zero-or-one bounded opaque `TREE`, validate
  exact related projection, and reject both staged and unstaged related drift;
- normalize repository and index internals to only `source` or `index` codes.

The synthetic positive repository therefore has a publisher source-freeze commit followed by a separate preflight
documentation commit. That descendant HEAD is accepted. A still later unrelated descendant is rejected because it is
not the preflight record's last-change commit.

Phase-17F6B1 separately retains the material verifier-test failure discovered while implementing this proof.

### 5. Pending, frozen, and preflight lifecycle

Finding: the initial fixed path required `FIXED_PUBLICATION_AUTHORIZED is True`, but the planned four-constant source
freeze retained exact false. A later documentation-only preflight therefore could not make the fixed command reachable
without an unplanned code change.

Correction and interpretation:

- exact false is retained as an evidence/claim boundary in both pending and frozen states;
- four zero identities are pending and block the fixed entry;
- four exact nonzero identities are frozen and make repository verification reachable;
- the later standalone preflight is the external procedural authorization for the already frozen exact source label;
- exact target absence plus receipt creation spends that source and blocks any retry.

No post-preflight boolean edit, environment switch, path token, force option, or second command shape is required.

## Privacy, safety, observability, and rollback

- All new executions used invented canonical payloads and temporary directories/repositories.
- No real chat, QQ identifier, nickname, prompt, URL, secret, private path, source-bank literal, or search evidence was
  emitted or recorded.
- No model, runtime, search, OCR, OneBot/QQ, network, thread, private-input, predecessor-fixture, selection, or final call
  occurred.
- Public errors remain one fixed code without path, errno, exception text, input fragment, or source content.
- The publisher never deletes, replaces, repairs, renames, or retries a target. A post-receipt error retains the receipt
  prefix and any already visible target.
- Before commit, rollback is removal of the Phase-17F6 publisher/test/check records. After commit, retain the identities
  and use a new versioned implementation for any later semantic correction.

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

### Final focused result

```text
20 passed in 3.18s
named py_compile = passed
```

No benchmark fixture was created. The success test renders the already frozen pure V4 bundle only into a pytest
temporary root; repository-verifier tests use small invented files and commits.

### Retained check failure

Phase-17F6B1 records:

```text
2 failed, 18 passed in 3.52s
```

The earlier six caller-update failures immediately after making validator binding arguments mandatory were mechanical
test migration, not a distinct behavioral experiment or fixed transaction. No other material executed failure occurred.

## Known limitations

- The real fixed repository verifier remains deliberately unexecuted while identities are pending.
- Publisher source constants remain placeholders until this independent-check record is committed and a separate
  documentation anchor authorizes the exact four-value freeze.
- No fixed receipt/result/failure identity exists.
- If result creation makes any result inode visible and a later write/read-back/terminal-receipt step fails, failure
  creation remains forbidden by result/failure mutual exclusion; the nonterminal receipt and visible result require a
  retained audit and no retry.
- Filesystem exactness and authored mechanical contracts do not establish model generation quality, human preference,
  runtime behavior, production impact, selection success, or final evidence.

## Exact commit or rollback point

```text
publisher implementation commit = 004edf11602c03b5ab6c44d117fc4235f7465ca1
publisher owner blob = 04c7bd41839056fd356a3c2627af8f44c9f133f1
publisher test blob = d6e1ceadeeae8a6032ca930286fb197d0f4fb073
Phase-17F6 record blob = c87bd6a300ecf40a191a9767b7dc6a07aa37f1cd
Phase-17F6A record blob = 1a226ba09476dd3e274c732daee96cc9d37a5b6d
Phase-17F6B check record blob = pending
Phase-17F6B1 failure record blob = 75215cc967ae4b1de5270fe0df3fa0855bfa6cee
```

## Follow-up questions and next gate

After this implementation and check are committed, create a separate documentation anchor that pins the implementation
source/test identities and authorizes only the exact four-constant publisher source freeze. The freeze must keep the
test unchanged and must not execute the fixed command. A later standalone preflight may then authorize exactly one
external source label after fixed-target absence and positive-allowlist review.

```text
publisher implementation = committed and independently checked
publisher documentation anchor = unauthorized until implementation/check commit
publisher source freeze = unauthorized
fixed publication preflight = unauthorized
fixed fixture transaction = unauthorized
development evaluator = unauthorized
selection/final = unauthorized
```
