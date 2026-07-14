# Database Guidelines

> Contracts for the private per-group aggregate style database.

## Overview

The bridge uses one stdlib SQLite database per configured group for aggregate
group style, per-user interaction preferences, controls, and bounded feedback.
The canonical owner is `qq_hermes_bridge/style_learning/repository.py`.

SQLite is not a chat archive. It must never store raw messages, bot replies,
prompts, nicknames outside the explicitly allowed private user preference field,
topics, URLs, search evidence, QQ/group IDs, provider/model identity, or private
speaker secrets. Group/user ownership uses group-scoped one-way HMAC keys.

## Schema and query patterns

- Current schema version is v4. v1 owns aggregate group signals/tokens; v2 adds
  bounded per-user profiles/preferences/controls; v3 adds exact feedback event,
  aggregate, and distinct-speaker tables; v4 adds durable mode overrides, bounded
  content-safe administrator audit events, and bounded non-content snapshots.
- Every table has an exact allowlisted column shape. A partial, prepopulated,
  extra-column, missing-column, future, or malformed schema fails closed.
- Use parameterized SQL only. Repository methods own transactions, validation,
  bounds, decay, idempotence, pruning, reset, backup, and diagnostics.
- Runtime and route modules must not execute SQL or construct a parallel store.
- Feedback tables contain only opaque keys, fixed target/feature/value/signal
  enums, bounded counts/weights, repair streaks, and aggregate times.

## Migrations

- Migrations run inside one explicit transaction and advance both `schema_meta`
  and `PRAGMA user_version` only after exact source and target validation succeeds.
- v2-to-v3 migration rejects any pre-existing feedback table, including a partial
  table created by an interrupted or hostile setup. Failure leaves v2 unchanged.
- v3-to-v4 migration likewise requires the exact v3 table set and rejects partial,
  prepopulated, extra, or malformed administrator tables before version advance.
- Legacy JSON migration remains bounded, private, symlink-safe, transactional,
  idempotent, and backed up without copying raw automatic text into SQLite.
- Physical corruption, unsafe paths, symlinks, hardlinks, bad ownership/modes, and
  non-regular files degrade to neutral/unhealthy. Do not destructively recreate a
  database automatically.

## Concurrency and lifecycle

- The service serializes writes per group; SQLite also uses a bounded busy timeout,
  WAL mode, foreign keys, and explicit transactions.
- Feedback event keys are idempotent and retained with a bounded cap. Aggregate
  counts/weights and speaker observations clamp to policy bounds.
- Administrator audit rows contain fixed enums, booleans, bounded deltas, and a
  coarse day bucket only. Snapshots contain allowlisted non-content controls and
  are bounded/pruned in the same transaction as export or restore.
- Reset removes learned feedback aggregates/events together with the relevant
  learned profile while respecting the documented control-preservation option.
- Database work runs off the event loop with operation timeouts. Failure never
  blocks reply sending or prompt generation.

## Required tests

- Exact v1-to-v2, v2-to-v3, and v3-to-v4 transactional migrations.
- Partial/prepopulated/future/corrupt schemas with no version advancement.
- Parameter bounds, idempotence, concurrent updates, repair thresholds, ambiguous
  distinct-speaker gates, explicit rejection, admin precedence, reset, and path
  safety.
- SQLite schema/dump/byte scans proving no raw fixture chat, reply, nickname, ID,
  URL, prompt, key material, or private path is stored.

## Common mistakes

- Storing a raw event/reply “temporarily” for easier feedback classification.
- Treating positive engagement as permission to bypass qualification gates.
- Adding SQL to `runtime.py`, admin routes, evaluators, or metrics code.
- Advancing schema version after only some v3 tables were created.
- Logging SQL, database paths, opaque keys, feature values, or exception messages.
