# Phase-17A Git-index invented conformance completion audit

## Audit decision

Phase-17A is complete as an invented-input Git-index conformance phase. All 12
gates frozen by the Phase-17A protocol have committed evidence and independently
green checks at baseline commit
`f6b37271c10e8cce4494a0a48718865a3a47cdad`.

The retained result is:

```text
status = conformance_passed
positive vectors = 11/11
hostile vectors = 65/65
total vectors = 76/76
reachable contract identities = 56/56 true
```

This decision authorizes only the authoring of a new standalone Phase-17B
fixture protocol. It does not create or authorize a v3 fixture, open any sealed
partition, authorize selection/final access, inspect a real Git index, or make a
language, model, human-preference, runtime, repository-cleanliness, or production
claim. Phase-17B fixture construction remains prohibited until its own protocol
freezes new identities, access boundaries, tests, rollback, and commit order.

## Goal, hypothesis, and scope

The audit goal is to determine whether the Phase-17A evidence chain satisfies
every prerequisite that the frozen protocol placed in front of Phase-17B. The
audited hypothesis is that the narrow invented-bytes owner:

- supports exactly Git index v2/v3 with no extension or one bounded opaque
  `TREE` extension;
- passes every frozen positive and hostile vector and every reachable contract
  branch;
- emits deterministic canonical aggregate evidence without reading private,
  repository, fixture, model, runtime, search, QQ, network, or process inputs;
- has committed protocol, implementation, provenance, artifact, documentation,
  and backend-spec identities in the frozen order.

The audit is read-only. It does not rerun the publication helper, modify the
owner, test, artifact, result, backend specs, task context, or Git history. It
uses only committed aggregate identities and previously recorded check results.
No secret, private identifier, chat, prompt, URL, search evidence, real index,
or future fixture content is included.

## Frozen evidence ledger

### Protocol and protocol anchor

| Evidence | Commit or blob |
|---|---|
| protocol freeze commit | `6f8e873f6a7610cffbdf7463b304413618649997` |
| protocol pre-anchor blob | `6a5f4fbd5337e908f9e99f5798e18d9f42c93041` |
| protocol documentation anchor | `850fa25aef49f08b2221e0ec56b92666578933e4` |
| anchored protocol blob | `17c60d270376149e148334385171bba28cf0019f` |

### Owner implementation and implementation anchor

| Evidence | Commit or blob |
|---|---|
| owner implementation commit | `f18fbec622881a7102f9bf962bbd3f911d5e4b9a` |
| implementation owner blob | `9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f` |
| frozen focused-test blob | `2e4e1e785a460bde97ac5407cdacf22d8ac8172c` |
| implementation-record pre-anchor blob | `fd9966e4388d07d5cec0a3bb4776736b3616b46b` |
| implementation documentation anchor | `c583b217ff1f4c46c3f1cfad3326fdecb437f9ed` |
| anchored implementation-record blob | `f2ab562d0c47ab9c5e7349eb1f5c54235ae26089` |

### Constants-only provenance freeze

| Evidence | Commit or blob |
|---|---|
| provenance-freeze commit and conformance source | `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2` |
| provenance-frozen owner blob | `8a0ac40aa745d628c9aa8b980a5c33f092dbd4af` |
| unchanged focused-test blob | `2e4e1e785a460bde97ac5407cdacf22d8ac8172c` |
| provenance-freeze record blob | `7932d1dc04e2e43cbda139942eb4dec10ff94d46` |

The provenance commit replaced only four previously reserved zero anchors. Its
historical source comparison reported four additions and four deletions, while
the parser, vectors, errors, schemas, bounds, aggregate, privacy, CLI, and API
semantics remained unchanged.

### Evidence publication and documentation anchor

| Evidence | Commit, blob, or identity |
|---|---|
| conformance evidence commit | `ce8533599bfaa18614a9e321949e2e55286b9824` |
| result-record pre-anchor blob | `e6f4167b248905c1d58003064b182cedaf457eee` |
| conformance documentation anchor | `17dca0af96f6a35023f4f6c6c2130b2a6750367a` |
| anchored result-record blob | `b2a5d4e8fe447b3733864b8c34d9bdfe8161e089` |
| artifact blob | `9f754a4b144dded086cda74367e625279500c79e` |
| read-only artifact regression blob | `332c1af969867a878cb0b176239997c55badd57a` |
| artifact byte count | `29597` |
| artifact SHA-256 | `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a` |
| replay signature | `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931` |

The fixed artifact path is
`tests/fixtures/language_mechanics_v3_git_index_conformance.json`. The retained
file is canonical UTF-8 JSON with one trailing LF, regular, non-symlink, mode
`0644`, and single-link at the recorded inspection boundary.

### Backend-spec freeze

| Evidence | Commit or blob |
|---|---|
| independent backend-spec commit | `f6b37271c10e8cce4494a0a48718865a3a47cdad` |
| directory-structure spec blob | `33a25ffe16c7290962e2387740d959c94bc0fe71` |
| error-handling spec blob | `084be4ae7091e80e74ab5a3703d5c4da32d2ec11` |
| quality-guidelines spec blob | `1373dbca00e8f059218191350a9329a48e6e1830` |

The spec commit records the owner boundary, artifact identities, exact
31-error taxonomy, 11/65/76 and 56-ID results, zero/false claim boundary,
historical reporting-only helper failure, and the stronger durable-receipt rule
for future publishers.

## Verification ledger

| Check family | Retained result | Interpretation |
|---|---|---|
| artifact-only regression | `5 passed in 0.16s` | exact file identity, canonical replay, owner replay, privacy and zero/false claims |
| focused canonical + owner + artifact | `29 passed, 4 deselected in 1.70s` | all live behavior passes; four frozen assertions only describe obsolete zero-anchor state |
| repository-safe suite | `2289 passed, 8 deselected in 171.26s` | excludes two sealed-fixture readers, four obsolete Phase-17A zero-anchor assertions, and four retained Phase-16 spent-selection assertions |
| compile | exit `0`, no output | owner and both focused/artifact tests compile |
| documentation consistency | `6 passed in 0.04s` | documentation paths and required consistency checks pass |
| Trellis validation | implement `11`, check `11`, all valid | task context is structurally valid |
| no-index whitespace | no finding | new artifact, artifact test, and result record have no whitespace diagnostic |
| static ownership | pass | imports are standard library plus canonical owner; filesystem, Git command, process, spent owner, runtime, and future-fixture capabilities are rejected |

The four focused deselections are exact lifecycle assertions that require the
future implementation anchors to remain zero and conformance to remain locked.
They were not edited after the implementation freeze. The read-only artifact
regression supplies the positive provenance-aware source, expected-byte,
signature, and owner-replay evidence for the published state.

The repository-safe exclusions do not hide a Phase-17A failure. The two ignored
fixture tests open sealed fixture families and are therefore outside this
invented-input phase. The remaining deselections preserve already-spent or
obsolete lifecycle assertions whose contracts cannot be simultaneously true
after the authorized provenance and evidence transitions.

## Audit of the 12 Phase-17B blocking gates

| Gate | Required evidence | Audit finding | Status |
|---:|---|---|---|
| 1 | protocol and documentation anchor | protocol commit, pre-anchor blob, documentation anchor, and anchored protocol blob are committed | **PASS** |
| 2 | owner/tests implementation and documentation anchor | implementation commit, owner blob, unchanged focused-test blob, implementation record, and later anchor are committed | **PASS** |
| 3 | constants-only conformance provenance freeze | source commit binds the four future identities; historical diff is exactly four constant replacements | **PASS** |
| 4 | canonical aggregate artifact and read-only regression | fixed artifact and read-only regression are committed in the evidence commit with exact identities | **PASS** |
| 5 | every positive and hostile vector meets its exact expectation | retained aggregate records 11/11 positive and 65/65 hostile, 76/76 total | **PASS** |
| 6 | every reachable error, mutation family, and lower/exact/upper bound is covered | independent byte oracle, boundary tests, semantic mutations, and exact 31-error coverage are retained | **PASS** |
| 7 | every frozen reachable contract branch is covered and true | all 31 error plus 25 success identities are present and true, 56/56 total | **PASS** |
| 8 | canonical replay, expected bytes, signature, aggregate privacy, and zero calls | two byte-identical CLI outputs, canonical/owner expected-byte validation, retained replay signature, artifact regression, exact zero external/private counts, and exact false effect claims pass | **PASS** |
| 9 | static checks prove forbidden owners and capabilities unreachable | AST/import/call checks reject filesystem, real index, Git command, process, spent Phase-16 owner, runtime, and selection/final owners | **PASS** |
| 10 | focused, compile, docs, Trellis, diff, and repository-safe checks pass | 29/4 focused, compile exit 0, 6 docs, 11+11 Trellis, clean no-index whitespace, and 2289/8 repository-safe results are retained | **PASS** |
| 11 | backend specs updated in an independent commit | directory, quality, and error specs are frozen together in independent commit `f6b37271...` | **PASS** |
| 12 | evidence commit and artifact identities backfilled | evidence commit, source, bytes, SHA-256, Git blob, replay signature, test blob, result pre-anchor blob, and later documentation anchor are committed | **PASS** |

All 12 gates pass. No gate is inferred from a working-tree-cleanliness claim,
private transcript, real repository index, or future fixture read.

## Publication chronology and historical-proof boundary

The publication record reports this order:

```text
provenance match
  -> first CLI validation
  -> second CLI validation
  -> byte equality
  -> O_CREAT | O_EXCL | O_NOFOLLOW publication
  -> fsync and exact no-follow read-back
  -> reporting metadata lookup
  -> KeyError and helper exit 1
```

The helper used the incorrect key `positive_passed`; the frozen result field is
`positive_passes`. The `KeyError` occurred after the exact validated artifact
was visible and read back. It is a reporting-orchestration failure, not an
`index_v3:*` owner failure and not a conformance failure. The helper was not
rerun, and the artifact was not deleted, overwritten, or republished. The
retained artifact and read-only regression independently reproduce its bytes,
canonical form, replay signature, owner output, and aggregate result.

However, the temporary helper and raw process transcripts were deleted before
independent review, and no separate durable publication receipt was persisted.
Consequently, the committed evidence independently proves the retained bytes
and replay result, but does not retrospectively prove the historical two-process
chronology, the exact `O_EXCL` syscall, or the absence of an identical-byte
replacement before independent inspection. Those details remain transparent
implementation-record claims with weaker historical provenance.

This limitation does not reopen any Phase-17A gate because the frozen protocol
did not require a separate durable receipt for this invented artifact and the
retained bytes are deterministically reproducible from the frozen source. It
does constrain later paper wording. Future fixed publishers must persist a
content-safe durable receipt before exposing the result target and retain any
writer/reporting failure as a separate publication outcome without deletion,
overwrite, retry, or alternate success publication.

## Privacy, safety, and interpretation boundary

The retained artifact contains invented vector names, invented input sizes and
SHA-256 values, fixed codes, aggregate counts, coverage booleans, frozen source
identities, and replay digests. It contains no raw index bytes, raw pathnames,
related or unrelated object IDs, stat cache, `TREE` payload, exception text,
private path, prompt, URL, chat, search evidence, or fixture content.

Every retained external/private call field is exact zero, including filesystem,
real Git index, repository HEAD, fixture, selection, final, model, runtime,
search, OCR, QQ, network, thread, process, subprocess, and private-input reads.
Every human-preference, model-generated, language-mechanics, runtime, and
production-improvement claim is exact false.

The external publication helper did start two Python child processes and query
historical Git object storage. Those orchestration actions are not represented
as zero by the execution environment; the zero fields describe the frozen
invented owner itself. The audit therefore makes no broader zero-process or
repository-cleanliness claim.

## Rollback and retention boundary

Phase-17A evidence is now historical. Rollback must not overwrite or silently
replace the protocol, implementation, provenance, artifact, result, document
anchors, or spec identities listed above. A future correction requires a new
standalone protocol and new versioned artifact identity. The reporting-only
helper failure and missing durable-receipt limitation must remain visible beside
the passing aggregate result.

Phase-16's receipt and retained `selection:source_index` failure are immutable
under this audit. Phase-17A is a new versioned question, not a retry of the spent
Phase-16 owner.

This completion audit itself is documentation-only. Before it is committed, it
may be removed without changing Phase-17A evidence. Once committed, later
corrections should append a new standalone audit or a clearly versioned
documentation correction rather than rewriting the historical evidence chain.

## Final authorization and next gate

At baseline `f6b37271c10e8cce4494a0a48718865a3a47cdad`, all 12 Phase-17A
blocking gates are satisfied. Phase-17B **standalone protocol authoring is
authorized**.

The authorization stops at protocol authoring. The next phase must first freeze:

1. new v3 fixture/schema/domain identities with no v1/v2 selection/final reuse;
2. exact development/selection/final partitions and sealed access boundaries;
3. authoring inputs, privacy limits, canonical ownership, and rollback points;
4. tests and hostile fixtures that do not read future partitions;
5. commit order and a durable content-safe publication receipt requirement;
6. the gate that later authorizes fixture construction.

No v3 fixture may be authored, opened, hashed, decoded, or inferred as part of
this completion decision.
