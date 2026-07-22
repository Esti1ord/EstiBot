# Phase-17G10A5A V4 development claim-scope anchor concurrent-commit routing correction

## Correction decision

Phase-17G10A5 was committed concurrently by the `phase17g3` agent after that agent incorrectly treated its subthread as
the main committing thread. The resulting commit is documentation-only and its semantics are acceptable. Main-thread
review therefore retains it as the sole canonical G10A5 anchor:

```text
canonical Phase-17G10A5 commit = f46f72b1ddf2805cdb58dc75ad46114ec68acd40
canonical Phase-17G10A5 document Git blob = c579ca9d947dc60d3b8775d924be4fd733b068f2
canonical changed path count = 1
canonical changed path = phase-17g10a5-v4-development-receipt-first-claim-scope-correction-anchor.md
```

A separate independently authored G10A5 draft raced with that commit and subsequently appeared as an unstaged
worktree-wide replacement of the committed anchor. Its observed Git blob prefix was `a21dc3f...`; its complete identity
was not retained and is not guessed. It was never committed and has been discarded. It is not normative evidence,
supporting evidence, an alternate anchor or an acceptable rollback target.

The concurrent anchor commit did not include the required G10A–G10A5 Trellis routes. This standalone correction keeps
the committed anchor bytes unchanged, preserves the concurrency audit and adds the missing context rows. It does not
amend, replace or reinterpret the canonical anchor.

## Exact committed documentation lineage

```text
Phase-17G10A spent-source scan failure commit
  = e0ac65be0742d22d9a63e94f5b001d1c1af71a85
Phase-17G10A document Git blob
  = 531574b1309f912a20905f5c9b8078f06c2fb489

Phase-17G10A1 fixed-input worktree-diff scope failure commit
  = a4ccc70e11233591932963b192d61da4cbf4de4d
Phase-17G10A1 document Git blob
  = 2dfd95622881cf79765c42604fc90d9506d7e1a4

Phase-17G10A2 observability impact audit commit
  = 6c6d222842aefa7e554400b05bf7f03a23f3898a
Phase-17G10A2 document Git blob
  = 8d47cfa9168d35da3e209b4d37feeb4c61c07ea0

Phase-17G10A3 claim-scope correction commit
  = 083acea33ffa73712ba4ab27526e8e808a399605
Phase-17G10A3 document Git blob
  = 19a078b58aa0007becb3a9dc214944be6f8cf4e1

Phase-17G10A4 independent-check commit
  = 138180c911502741dc40c17bb05ec5962cd92da8
Phase-17G10A4 document Git blob
  = a8ad59a24f91d59695bc79797cee2bd90d1cbfd8

Phase-17G10A5 canonical anchor commit
  = f46f72b1ddf2805cdb58dc75ad46114ec68acd40
Phase-17G10A5 canonical document Git blob
  = c579ca9d947dc60d3b8775d924be4fd733b068f2
```

This A5A document does not prewrite or guess its own commit/blob. Its later committed identity will bind only the
concurrency/routing correction, not replace any identity above.

## Concurrent event reconstruction

The shared-worktree sequence was:

1. the protocol-check agent began an independent G10A5 draft and then appended six implement plus six check context
   rows;
2. before that turn completed, the `phase17g3` agent committed its own G10A5 document as `f46f72b...` without the
   context rows;
3. the independent draft became an unstaged full-file replacement relative to the new HEAD;
4. the main thread designated `f46f72b... / c579ca9...` canonical;
5. the unstaged replacement was restored to exact committed bytes using `apply_patch`;
6. the context additions were retained for completion in this correction.

```text
canonical anchor amended = false
canonical anchor content finding = false
alternate draft committed = false
alternate draft retained as evidence = false
context routing omitted from canonical commit = true
context routing correction required = true
```

## Canonical anchor semantic acceptance

The committed G10A5 anchor contains every material boundary required by G10A3/G10A4:

### Transaction-local wording

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

The anchor permanently retires session-global/first-ever claims for the current lineage and limits receipt operation
counts to the unique publisher transaction.

### G10A1 unknown disclosure

```text
G10A1 fixed input paths supplied to worktree diff = 2
G10A1 fixed content displayed/decoded = 0 / 0
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 publisher calls = 0
G10A1 durable receipt = absent
```

Unknown is not converted to zero or a proven positive read. Future publisher-local counts cannot retrospectively
classify the failed interval.

### Metadata-only fixed-input surface

Before durable receipt, the committed anchor limits fixed-input admission to:

```text
HEAD tree object identity
raw Git-index projection through the exact index owner
literal Git object ID
literal object type
literal object size
previously committed literal SHA-256 identity
```

It explicitly excludes fixed-input worktree diff/stat/lstat/open/read/hash/decode and separates source/protocol drift
into a different path tuple.

### Mandatory downstream disclosure

The committed anchor requires:

- G10 and its independent check to retain G10A1 unknown, withdraw the combined worktree diff, use the metadata-only
  surface and report corrected-interval counts;
- G11 to describe receipt counters as publisher-transaction-local and treat the publisher source as spent after its
  unique invocation;
- G14 to retain G10A1, G10A3, G10A4, G10A5, the corrected interval and retirement of session-global claims.

The shorthand `receipt-first passed` remains insufficient without the transaction-local qualifier.

### Sealing and non-change boundary

```text
selection paths/identities/reads = sealed and unauthorized
final paths/identities/reads = sealed and unauthorized
tracked-selection protocol before successful G14 = unauthorized
source/test/fixed-data changes = 0 / 0 / 0
schema/domain/binding changes = 0
metrics/statistics/bootstrap changes = 0
A0-A6 and 24-gate changes = 0
receipt/failure schema or count-map changes = 0
frozen evaluator/publisher identity changes = 0
```

The current manifest/development and frozen evaluator/publisher identities remain retained under the transaction-local
claim. A session-global first-ever requirement would still require a genuinely new versioned data lineage and protocol.

## Canonical-byte restoration evidence

The discarded replacement was removed with `apply_patch`; no checkout, reset or shell file-write command was used.

```text
restored G10A5 worktree Git blob = c579ca9d947dc60d3b8775d924be4fd733b068f2
committed G10A5 Git blob = c579ca9d947dc60d3b8775d924be4fd733b068f2
G10A5 worktree diff from HEAD = empty
discarded draft prefix = a21dc3f...
discarded draft committed/staged = false / false
```

The discarded draft's additional wording is not cited as evidence. Any useful overlap is already independently present
in G10A3, G10A4 or the canonical G10A5.

## Trellis routing correction

The canonical anchor commit omitted context routing. This correction retains the appended routes for G10A through
G10A5 and adds A5A itself. Final required uniqueness is:

```text
G10A implement/check = 1 / 1
G10A1 implement/check = 1 / 1
G10A2 implement/check = 1 / 1
G10A3 implement/check = 1 / 1
G10A4 implement/check = 1 / 1
G10A5 implement/check = 1 / 1
G10A5A implement/check = 1 / 1
```

All fourteen reasons must remain accurate and distinct. No route may replace, merge or duplicate an existing row.
Expected post-correction validation is `145 / 145` for both implement and check context files.

## Authorization and next gate

This correction does not broaden the canonical anchor. After A5A is committed, the authorized next work remains:

```text
corrected split-allowlist G10 drafting
standalone independent G10B review
commit accepted G10/G10B before any publisher invocation
```

Still unauthorized:

```text
publisher invocation/import
fixed-input worktree stat/open/read/hash/decode
receipt/result/failure creation
spent publisher/historical reader access
source/test/spec changes
selection/final access
```

Any new ambiguity, fixed-input worktree access, spent-source access or claim-scope regression requires another
standalone record and stops G10 progression.

## Privacy, observability and rollback

```text
fixed manifest/development accesses in A5A phase = 0 / 0
spent publisher/historical reader accesses in A5A phase = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
source/test/spec changes = 0 / 0 / 0
canonical G10A5 changes = 0
```

Rollback means removing only the uncommitted context/A5A correction and returning to canonical commit `f46f72b...`.
It must not restore the discarded draft, rewrite the anchor commit or erase the concurrency audit after A5A commits.

## Named checks and next gate

This correction phase permits only exact Git document identities, G10A5 committed-byte equality, context uniqueness,
Trellis validation, document/context whitespace checks, Markdown fence parity and status inspection. It does not permit
fixed/spent/source access, imports, pytest, publisher execution or source/test/spec modification.

After this correction commits, canonical G10A5 plus complete context routing authorize corrected G10/G10B drafting;
publisher and fixed execution remain unauthorized.

```text
canonical G10A5 worktree/committed blob = c579ca9... / c579ca9..., pass
canonical G10A5 worktree diff from HEAD = empty, pass
G10A/A1/A2/A3/A4/A5 document identities = 6 / 6, pass
G10A/A1/A2/A3/A4/A5/A5A implement-context uniqueness = 7 / 7
G10A/A1/A2/A3/A4/A5/A5A check-context uniqueness = 7 / 7
Trellis implement/check validation = 145 / 145 and 145 / 145
A5A untracked whitespace diagnostics = empty, pass
A5A Markdown fence parity = 26 fences, even, pass
source/test/spec changes = 0 / 0 / 0
fixed/spent/import/pytest/publisher access = not run, as required
```
