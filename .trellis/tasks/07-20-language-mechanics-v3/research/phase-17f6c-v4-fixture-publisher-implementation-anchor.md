# Phase-17F6C V4 fixture publisher implementation anchor

## Anchor decision

The corrected V4 fixture publisher implementation and its independent check are now committed and may be used as the
only source for a constants-only publisher provenance freeze.

```text
publisher implementation commit = 004edf11602c03b5ab6c44d117fc4235f7465ca1
publisher implementation owner blob = 04c7bd41839056fd356a3c2627af8f44c9f133f1
publisher frozen test blob = d6e1ceadeeae8a6032ca930286fb197d0f4fb073
Phase-17F6 implementation record blob = c87bd6a300ecf40a191a9767b7dc6a07aa37f1cd
Phase-17F6A failure record blob = 1a226ba09476dd3e274c732daee96cc9d37a5b6d
Phase-17F6B1 failure record blob = 75215cc967ae4b1de5270fe0df3fa0855bfa6cee
publisher independent-check commit = 99ab7ad8293f681a7937f36e57856e12e5545548
publisher independent-check blob = b30b3aacf171b710d7c7d85bce8b6f02cf3801b2
fixture pure-owner source freeze = 04c1ba05279816104f626438de072675e5c0d13a
fixture pure-owner frozen blob = 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6
```

## Verified implementation boundary

The implementation passed the exact publisher allowlist after correction:

```text
focused publisher tests = 20 passed
named py_compile = passed
Trellis implement/check = 81 / 81
fixed V4 publication targets = absent
fixed command execution count = 0
```

The publisher is separate from the pure owner. It owns repository, Git-index, CLI and fixed-filesystem capability while
the pure owner remains object/bytes only. Stable directory descriptors, no-follow component traversal, no-replace
creation, inode-bound read-back, receipt semantic equality, result/failure byte binding and source-freeze reconstruction
were independently checked.

## Retained failures

The evidence chain retains both implementation-stage failures rather than rewriting their history:

- Phase-17F6A: `1 failed, 14 passed`, caused by an unreachable invented composite failure plan;
- Phase-17F6B1: `2 failed, 18 passed`, caused by placeholder-literal collision and applying artifact mode rules to the
  Git index.

Both corrections were included in implementation commit `004edf1...`; neither failure executed the fixed command,
created fixed artifacts or read predecessor future partitions.

## Exact source-freeze authorization

The next publisher source commit may replace exactly these four top-level values:

```text
PUBLISHER_IMPLEMENTATION_COMMIT =
  004edf11602c03b5ab6c44d117fc4235f7465ca1
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB =
  04c7bd41839056fd356a3c2627af8f44c9f133f1
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB =
  d6e1ceadeeae8a6032ca930286fb197d0f4fb073
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT =
  <this anchor commit after submission>
```

`FIXED_PUBLICATION_AUTHORIZED` must remain exact `False`. In this protocol it is a false evidence claim, not a runtime
toggle. Four frozen identities make the already implemented fixed entry technically preflight-ready; only the later
Phase-17F7 record may provide external procedural authorization for its exact HEAD source label.

## Forbidden source-freeze changes

The source-freeze commit must not modify:

- the test file or any research dataset;
- schemas, domains, CLI shape, target names, event/error order or failure taxonomy;
- source/index verification, directory-descriptor I/O, receipt/result/failure validation or no-replace behavior;
- the authorization false claim;
- the pure V4 owner or any fixed V4 artifact.

The unchanged focused test file must pass after the four replacements. Historical diff from `004edf1...` must show one
source file and exactly four value substitutions.

## Privacy, rollback and claims

This anchor contains aggregate identities only. It contains no chat, QQ identifier, prompt, URL, secret, private path,
fixture literal or search evidence. It does not establish a language effect, model-generated naturalness, human
preference, runtime effect or production improvement.

Before the source freeze, rollback is omission of the uncommitted four-value change. After the freeze commit, retain the
source identity and use a new version for any semantic correction; do not amend, overwrite or execute a fixed retry.

## Next gate

After this anchor is committed, perform one constants-only publisher source freeze and create a standalone source-freeze
record. Do not execute `--publish`, create Phase-17F7 preflight evidence, or create fixed fixture files in the freeze
phase.

```text
publisher documentation anchor commit = pending
publisher documentation anchor blob = pending
publisher source freeze = authorized only after this commit
fixed publication preflight = unauthorized
fixed fixture transaction = unauthorized
development evaluator = unauthorized
selection/final = unauthorized
```
