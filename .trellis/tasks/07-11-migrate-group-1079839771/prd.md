# Migrate group 781423661 to 1079839771

## Goal

Replace the retired QQ group `781423661` with the new group `1079839771` across local runtime configuration, private group data, operations, tests, and examples.

## Requirements

- Replace the old group in `groups/groups.txt` so the new group is allowlisted and the old group is no longer active.
- Move `groups/781423661/` to `groups/1079839771/`, preserving persona, people, knowledge, self-learning, and backups.
- Update stored `group_id` fields in private JSON data when present.
- Remove the old QQ Docs sync state so the next sync writes state for the new target path.
- Rename the group-specific QQ Docs wrapper to `scripts/sync_people_1079839771_from_qqdocs.sh` and update its target/state/backup paths.
- Update the user crontab command and log filename to the new wrapper/group number.
- Replace old-group test fixtures and deployment examples with the new group ID.
- Preserve the primary group and all unrelated group/runtime configuration.
- Restart the bridge and verify the allowlist/admin state includes the new group and excludes the old group.

## Acceptance Criteria

- [x] `groups/1079839771/` exists with migrated files; old directory is absent.
- [x] Runtime allowed groups contain `1079839771` and not `781423661`.
- [x] QQ Docs wrapper and crontab reference only the new group.
- [x] Tracked source/tests/examples contain no active reference to the old group ID.
- [x] Full tests and syntax checks pass.
- [x] Service restarts and `/health` plus `/admin/state` confirm the new group.

## Verification

- `GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q`: 452 passed.
- Python compilation, shell syntax checks, and `git diff --check` passed.
- Runtime `/admin/state` selected `1079839771`; allowed groups are `975688631` and `1079839771`.
- Runtime model display remains text `gpt-5.6-sol` over direct HTTP and OCR `gpt-5.5`.

## Out of Scope

- Migrating recent chat-context logs from the retired group into the new group.
- Changing model/provider configuration.
- Deleting historical Trellis task/journal records that mention the old group.

## Rollback

Restore the tracked commit, move the private group directory back, restore the old group-list entry, restore the previous cron command, and restart the service.
