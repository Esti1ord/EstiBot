# Stat timing, features and primary failure ratio — 2026-11-21

## Scope

The operator clarified that three model entries should retain their successful
call durations, current-group feature switches and a recent 100-message primary
failure-to-backup ratio. This supersedes removal of those card fields.

## Implementation

Return durations_ms beside models from the identical last valid successful
SQLite rows. Restore the networking/vision/voice/drawing switch line. Keep only
three model entries, with no separately listed backup routes.

Reuse the earlier rotated-log request aggregator. Select the latest 100 native
chat interaction IDs by last recorded call. The numerator requires a failed
primary call and a later actual backup call within that request. Multiple rounds
or backup tiers count once; a failed backup still counts as a switch. Cooldown
backup-only requests and primary failures without backup do not enter the
numerator. Background calls and ambient messages without a model request are
excluded. Use actual sample size below 100; missing records are unknown.

All reads use the existing two-second bounded off-loop work slot. No provider
calls, queue change, feature toggle change or production request-log writes.
Read-only production check observed 64 qualifying requests out of 100, taking
0.878 seconds to scan retained logs; this is a timestamped sample, not a constant.

## Verification and rollback

191 related tests passed in 37.55 seconds. Changed modules compile and
git diff --check passes.

Regression tests cover matching successful duration despite a later failure,
all-group command/tool cards, current-group voice switch, deduplication across
rotation, multiple rounds, ordered failure-to-fallback, backup failure,
non-switch failures and partial/missing samples. Roll back by reverting this
scoped commit and restarting at idle; no persistent schema changes are made.
