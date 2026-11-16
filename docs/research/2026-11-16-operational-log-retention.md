# Fifteen-day operational log retention

The user requested rotation and removal beyond fifteen days. The implemented
policy retains today plus the preceding fourteen local calendar dates. Runtime,
statistics and content-analysis logs roll by day; closed days are compressed.
Reply-chain records expire by their own timestamps while retaining the existing
size/backup bounds. Inactive legacy `.log` files expire by mtime.

The scope excludes chat archives/memory/context, daily luck and drawing quotas,
moderation settings, accounting/availability SQLite, backups and research assets.
The shared system journal is not globally vacuumed. Raw log contents and private
identifiers are absent from this report.

## Implementation

`log_retention.py` owns the fifteen-day boundary, shared writer/cleanup locks,
streaming migration, date renames, gzip publication and expiry. Runtime and
content-analysis appenders share the same lock. Trace writing and recall share
the trace directory lock with maintenance. Compression of closed daily files is
outside the live writer lock; normal maintenance does not scan large active logs.
The CLI supports `--migrate` only for initial stopped-writer cleanup. Failures
report fixed exception categories. No model call or QQ message belongs here.

The committed user-systemd service/timer invokes the CLI daily at 00:05, with
startup and missed-run handling. Partial archive publication may leave duplicate
retained records if interrupted before source replacement; it does not justify
discarding the original. Symlink/hardlink targets are rejected.

## Verification

80 applicable tests passed (3.41 s), including date boundaries, gzip round-trip,
concurrent writer progress, trace deletion, failure cleanup and business-state
preservation. Three unrelated historical reply-recovery assertions also fail
with the original committed trace implementation: they expect the repair prompt
to be the last message, whereas the existing draw-state annotation follows it.
They were excluded from the focused pass; no reply behavior was changed to make
them pass. Python compilation, diff checks and systemd unit verification pass.

## Deployment conflict observed

During this work another local operation installed a same-named **seven-day**
timer at 04:15 and changed existing log sizes before this implementation's first
cleanup. That external script pauses the service and rewrites two files. The
user's explicit fifteen-day requirement takes precedence; replace the timer and
service with this implementation rather than run both. Already-removed history
cannot be reconstructed from the remaining files. Do not attribute the earlier
space reduction to this implementation's migration.

## Release and rollback

Commit before rollout. After all reply/media jobs are idle, stop the bridge,
perform one `--migrate`, and always restart it even if migration fails. Install
the fifteen-day timer only after migration succeeds and verify health, fresh QQ
heartbeat, timer activation and retained archive dates. Existing unrelated edits
remain unstaged. To roll back, disable the retention timer and revert the scoped
code commit; existing gzip archives can be read locally. Deleted expired records
are intentionally unrecoverable, so code rollback does not restore their data.

## Completed rollout

- Implementation: `39ef3a3`. Bridge restarted at 10:56:19 CST on 2026-11-16
  after an idle-queue check and one stopped-writer migration.
- Migration scanned 445,579 lines and archived 428,704. No remaining records
  were beyond the cutoff. This implementation reduced the log directory from
  263,406,745 to 96,669,665 bytes (166,737,080 bytes reclaimed by compression).
  These numbers exclude the preceding external seven-day cleanup.
- Exact before/after content checks for recent context, daily luck, drawing
  quota, model usage and availability stores were unchanged during migration.
- Fourteen gzip archives passed full decompression; earliest remaining date is
  2026-11-09. The replacement user timer is enabled, next calendar run 00:05.
  Its actual online maintenance run exited successfully with `retention_days=15`.
- QQ online/fresh heartbeat, zero event errors and empty reply queues verified.
  NapCat and other services were not restarted. Shared system journal unchanged.
