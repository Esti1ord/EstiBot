# Recovery Hardening: Archive Reconciliation Design

## Goal and hypothesis

This slice closes the durable gap between a successful raw archive append and
derived episodic memory. The hypothesis is that a separately gated, bounded,
asynchronous archive reconciler can make the archive and episodic store converge
after queue pressure, cancellation, or process failure without changing reply
latency, model calls, prompt inputs, participation, generation, or sending.

It also repairs the retained Stage D11 legacy-source gap. Existing structural
turns written with `episode-turn-v1` cannot be reconstructed by the strict
source reader. Reconciliation may upgrade such a turn only when the archive row
matches its opaque turn key, opaque speaker key, timestamp, and direction.

## Frozen baseline and sole variable

- Baseline: Stage C write-only structural learning plus the D11 outcome-anchored
  projector. New ingress normally stores reconstructible `episode-turn-v2`
  sources, but an archive append can survive a crash before learning is queued.
- Sole variable: a default-off archive-to-episodic reconciliation worker.
- Projection, retrieval Shadow, prompt use, Planner state, participation,
  language realization, model routing, OCR, search, validation, and sending stay
  fixed.
- The worker performs no provider, network, prompt, generation, or send call.

## Ownership and data flow

```text
private daily JSONL archive
  -> bounded strict archive batch reader
  -> reconstruct v2 EpisodeTurnCandidate
  -> atomic legacy upgrade or ordinary deterministic learning
  -> durable per-group checkpoint
  -> existing asynchronous projection scheduler when derived state changed
```

`chat_archive.py` remains the owner of archive schema and filesystem safety.
The new episodic reconciliation module owns replay policy, checkpoint
interpretation, legacy upgrade orchestration, bounded coordination, and
aggregate-only results. `EpisodicMemoryRepository` owns the atomic comparison and
mutation of existing private rows.

## Configuration and bounds

`EPISODIC_MEMORY_RECONCILIATION_ENABLED` is independent and defaults to false.
Its effective allowlist is the existing episodic allowlist intersected with the
canonical active-group registry. Initial fixed limits are:

- at most 128 complete archive records per batch;
- at most 1 MiB of archive bytes per batch;
- at most eight daily files visited per batch;
- at most one active worker per group;
- at most one queued follow-up token per group;
- bounded shutdown using the existing episodic shutdown timeout.

Each worker processes bounded batches and yields between batches. It continues
only while the reader reports more complete data, so a large backlog converges
without loading an unbounded archive into memory. Cancellation prevents later
commits through a commit predicate and leaves the last completed checkpoint.

## Checkpoint and restart contract

Each group stores one private `index_state` row under a fixed source name. The
checkpoint contains only a version, local archive day token, byte offset, device,
and inode. It is never emitted to passive logs, metrics, research output, or
prompts.

- A matching inode and nondecreasing size resumes at the last complete line.
- A replaced or truncated current file restarts that file at offset zero;
  idempotency makes the replay safe.
- A missing cursor file restarts from the earliest safe daily file.
- A partial final JSONL line is not parsed and does not advance the checkpoint.
- A newly appended line or later daily file is discovered by the next scan.
- The checkpoint advances only past records whose outcome is durable or a
  deterministic permanent skip. Storage errors stop before the failing record.

## Legacy upgrade and rejected-state recovery

For an existing turn, repository reconciliation requires all of the following:

1. same group-owned repository and exact opaque turn key;
2. exact opaque speaker key, timestamp, inbound direction, and non-bot state;
3. active turn status and no turn or episode tombstone;
4. episode lifecycle is not disabled, superseded, or deleted;
5. the archive-derived candidate uses `episode-turn-v2` and has a valid source
   digest.

An already matching v2 row is a duplicate. Any mismatch is a conflict and is
never overwritten.

A rejected episode may return to `absent` only in the same atomic transaction
that upgrades one of its legacy turns and only when, after the upgrade:

- every active turn in the episode is v2;
- lifecycle is dormant or closed;
- projection state is `rejected`;
- `active_revision_key` and `projector_version` are both null.

This identifies the retained source-reader rejection: the current projection
service checks legacy candidate versions before archive access, and source-read
failures enter `rejected` without a projector version. Validated revisions,
semantic/content rejections, disabled/deleted episodes, and tombstoned sources
cannot be reopened.

The projection service will no longer convert the recoverable `unsupported`
source status into a permanent rejection. It remains absent until reconciliation
upgrades the sources.

## Crash-gap replay

If no episodic turn exists for an eligible archive row, reconciliation passes a
single v2 candidate through the existing deterministic segmenter and repository
service. This deliberately reuses the normal lifecycle, ambiguity, capacity,
tombstone, group-isolation, and idempotency rules. Archive rows without a stable
message identifier, outbound rows, credentials, or otherwise invalid candidates
are permanent filtered outcomes and may advance the checkpoint.

The archive format does not retain a quoted message identifier. A crash-gap
candidate therefore has no explicit reply anchor and must rely on the frozen
deterministic segmentation rules. This limitation is retained for later archive
schema research and is not hidden by inventing an anchor.

## Runtime integration

When enabled, reconciliation is scheduled for every allowed group at application
startup and after an accepted successful/disabled-safe archive attempt. Scheduling
is nonblocking and coalesced. Normal Stage C learning remains unchanged and may
race safely: repository serialization plus v2 idempotency makes either order
converge to one active source.

Shutdown order is structural learning, reconciliation, then projection, so the
reconciler cannot schedule new projection work after projection shutdown.

## Privacy, safety, observability, and rollback

- Passive events contain fixed status values, bounded counts/durations, booleans,
  and `content_hidden=true` / `identifiers_hidden=true` only.
- No archive text, names, identifiers, hashes, dates, offsets, paths, SQL,
  exceptions, model identity, prompts, or URLs leave private owners.
- Unsafe roots, directories, symlinks, hard links, owners, modes, file swaps,
  oversized files/lines, duplicate JSON keys, schema drift, wrong groups, and
  malformed timestamps fail closed.
- Tombstoned, deleted, superseded, and disabled state is never resurrected.
- Rollback first disables reconciliation, then removes its runtime wiring and
  module. Existing upgraded v2 metadata and checkpoints remain private and valid;
  rollback does not delete retained memory.

## Required verification

Invented tests must cover:

- archive append followed by a simulated pre-schedule crash;
- duplicate replay and concurrent normal-learning order;
- checkpoint resume across repository/service restart;
- partial JSONL tail, append after checkpoint, file replacement, and truncation;
- v1-to-v2 upgrade and bounded recovery of legacy-source rejected episodes;
- no reopening of validated, content-rejected, disabled, superseded, deleted, or
  tombstoned state;
- cross-group rows and unsafe root/directory/symlink/hardlink/mode/owner cases;
- capacity, cancellation, shutdown, and content-safe aggregate observation;
- zero provider, network, prompt, generation, archive-write, and send calls;
- unchanged route object identity and unchanged model/send call counts.

The focused gate is compilation, all reconciliation/repository/runtime tests,
the complete episodic-memory suite, relevant archive and observability tests,
`git diff --check`, and a controlled default-off/runtime-enabled smoke using only
invented temporary data. Production enablement requires a healthy restart and
aggregate-only reconciliation evidence before Stage E begins.

