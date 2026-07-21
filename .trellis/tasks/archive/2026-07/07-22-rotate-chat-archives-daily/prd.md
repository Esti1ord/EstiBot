# Rotate Chat Archives Daily

## Objective

Change local chat archive rotation from one file per month to one file per day,
while retaining group ID as the first directory and year-month as the second
directory.

## Target layout

- JSONL: `<root>/<group_id>/<YYYY-MM>/<YYYY-MM-DD>.jsonl`
- TXT: `<root>/<group_id>/<YYYY-MM>/<YYYY-MM-DD>.txt`

The record schema and content boundaries remain unchanged.

## Runtime requirements

- Derive both month and day from the same operational-local timestamp.
- Validate that timestamp, month directory, and daily filename agree.
- Keep all existing config, privacy, path, inode, append, rollback, inbound,
  outbound, deduplication, and failure-isolation behavior unchanged.
- No group-name lookup or group-info API.

## Legacy migration

- Add a bounded offline migration for legacy monthly `messages.jsonl` files.
- Stop the bridge before migrating so no concurrent old/new writer exists.
- Accept only private regular single-link files under numeric-group/valid-month
  directories.
- Parse every line as the approved exact JSON object and validate timestamp,
  group ownership, and month consistency without printing content.
- Group validated records by local calendar day and atomically create private
  daily files.
- Fail before replacing any legacy file if a daily target already exists,
  parsing fails, or a path is unsafe.
- After all daily files are durable, rename the legacy file to a private
  pre-daily backup in the same month directory.
- The migration must be restart-safe: an existing migration backup or daily
  target fails closed rather than duplicating records.
- Restart the bridge after migration and verify health/new layout.
- Do not delete the legacy backup automatically.

## Documentation and deployment

Update environment comments, README, stable archive spec, tests, and the capacity
description only where layout changes. Current local JSONL configuration remains
enabled and the archive root remains unchanged.

## Acceptance criteria

- Unit/runtime tests cover exact daily routing, local-time midnight/month
  boundaries, JSONL/TXT/both, permissions, transaction rollback, path races,
  and existing privacy behavior.
- Migration tests cover multi-day split, exact record preservation, private
  modes, backup retention, unsafe paths, malformed data, group/month mismatch,
  existing target/backup, atomic failure, and no content in output/errors.
- Compile, focused/relevant tests, documentation/privacy scans, full regression,
  diff, and Trellis checks pass or unrelated concurrent failures are identified.
- Service is stopped for real migration, existing monthly data is migrated,
  legacy backup retained, service restarted healthy, and subsequent real
  messages append only to daily files.
