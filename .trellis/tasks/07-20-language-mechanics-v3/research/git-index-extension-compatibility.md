# Git index extension compatibility research for language mechanics v3

## Question

How should a new source-bound tracked owner validate Git index extensions before
authorization, so a normal cache-tree extension cannot cause another one-shot
execution failure while source/index cleanliness remains fail-closed?

## Sources inspected

- Installed Git version: `2.43.0`.
- Installed official manual: `/usr/share/man/man5/gitformat-index.5.gz`.
- Retained Phase-16 failure audit and invented index regression.

No network source, real selection/final fixture, tracked runner, or private data
was used.

## Official format facts

The Git index consists of:

1. a 12-byte `DIRC` header;
2. the declared sorted entries;
3. zero or more extensions;
4. the repository-object-format checksum over all preceding bytes.

Each extension has exact framing:

```text
4-byte signature
32-bit unsigned network-order payload size
payload bytes of exactly that size
```

An extension whose first signature byte is `A` through `Z` is optional and may
be ignored by an implementation that does not understand its payload. A
lowercase-leading extension is not generically ignorable.

The official cache-tree extension signature is `TREE`. It is a normal optional
index extension used to accelerate tree reconstruction and comparison.

Index versions 2 and 3 use padded entries. Version 4 changes path encoding and
removes the padding contract, so v4 cannot be accepted by a v2/v3 parser without
a separate implementation and tests.

## Phase-16 failure mapping

The Phase-16 index was structurally valid:

- version `2`;
- 953 declared entries;
- valid checksum;
- entries ended at offset 124652;
- checksum payload ended at 133862;
- 9210 remaining bytes began with `TREE`.

The frozen parser rejected all trailing bytes through `offset != limit` before
selection path construction. The durable receipt therefore closed Phase-16
without a mechanics result.

## Feasible approaches

### Approach A: exact `TREE` allowlist (recommended for v3 MVP)

After parsing v2/v3 entries, accept zero or one structurally valid `TREE`
extension. Validate its complete 8-byte header, bounded declared length, exact
payload boundary, checksum boundary, multiplicity, and order. Treat its payload
as opaque after framing validation.

Advantages:

- smallest new attack surface;
- directly covers the retained incompatibility;
- easy to preregister and exhaustively test;
- preserves fail-closed behavior for every unreviewed extension.

Costs:

- another legitimate extension requires a new version/protocol;
- less compatible than Git's generic uppercase-optional rule.

### Approach B: spec-generic optional-extension skipping

Structurally validate and skip every uppercase-leading extension, while
rejecting lowercase-leading unknown extensions.

Advantages:

- closest to the official compatibility rule;
- better across repositories with optional extensions such as cache-tree,
  untracked-cache, fsmonitor, or end-of-index acceleration.

Costs:

- much broader accepted input before this project has hostile coverage for
  extension multiplicity, ordering, duplicate signatures, payload policy, and
  extension interactions;
- harder to claim an exact preregistered capability boundary.

### Approach C: remove index parsing from provenance

Verify HEAD blobs and working-tree bytes for exact scoped paths without reading
the index.

Advantages:

- avoids Git index format compatibility entirely;
- smaller parser.

Costs:

- staged-only changes and staged mode changes can become invisible;
- weakens the source cleanliness contract that motivated the wrapper;
- does not satisfy the retained completion-audit recommendation.

## Decision for the v3 planning baseline

Use Approach A for the first v3 tracked attempt:

- supported index versions: exactly 2 and 3;
- supported extension sequence: none or one `TREE` extension after all entries;
- full checksum validation before semantic parsing;
- `TREE` framing validation only; payload is opaque and never emitted;
- duplicate `TREE`, any other signature, incomplete header, declared-length
  underflow/overflow, payload beyond checksum boundary, trailing fragment, bad
  checksum, nonzero stage, unsupported index version, or path/mode/blob mismatch
  fails content-freely;
- extension compatibility is implemented and frozen before any v3 fixture or
  tracked authorization can be accessed.

This deliberate narrowness is a research control, not a claim that other Git
extensions are invalid.

## Required invented tests before authorization

- v2 and v3 index without extension;
- one correctly framed `TREE` extension;
- empty and nonempty opaque `TREE` payload;
- duplicate `TREE`;
- unknown uppercase signature;
- unknown lowercase signature;
- truncated 4-byte signature;
- truncated 8-byte header;
- declared size shorter/longer than payload;
- declared size overflowing the checksum boundary;
- trailing bytes after a valid extension;
- bad checksum;
- extended flag in v2;
- nonzero stage;
- unsupported v4;
- exact related-path mode/blob/index binding;
- unrelated index entries do not enter aggregate evidence.

## Evidence-chain consequence

The corrected parser cannot be patched into Phase-16E. V3 needs a new protocol,
schema/module namespace, fixtures and artifact identities, implementation commit,
source-freeze, receipt paths, and unique attempt. The Phase-16 receipt/failure
remain immutable historical evidence.
