# Group admission

## 1. Scope
Applies to direct OneBot message admission and automatic group defaults.

## 2. Signatures
`is_allowed_group(event) -> bool` and
`await initialize_discovered_group(event) -> None` in the runtime.
All valid group messages received through the authenticated event transports
are admitted. Legacy `GROUP_ALLOW_ALL=false` is ignored. `GROUP_IDS`,
`ALLOWED_GROUP_IDS` and the group-list file seed a registry, not permissions.

## 3. Contracts
- All-group mode requires message_type=group and an exact integer group_id in
  `(0, group_registration.MAX_GROUP_ID)`.
- Discovery runs before downstream handlers so their known-group checks work.
- The existing registration owner creates missing `persona.md` and `knowledge.md`
  without overwriting. Handwritten `people.md` defaults are retired; existing files
  remain untouched. See [Manual Profile Retirement](manual-profile-retirement-guidelines.md).
- Private events return `ignored=not_group_message` before discovery, archives,
  model calls or sends, even if a private event carries a group_id.
- Known groups are not an admission allowlist in all-group mode. Memory access uses the same global switches in every group.
  Frozen offline research enrollments do not grant or deny product capabilities.
- Proactive speech remains governed by its own switch; deployment keeps it off.
- `/admin/state.runtime` exposes `group_allow_all` and
  `private_messages_enabled=false`.

## 4. Error matrix
- Unknown valid group: initialize once under the shared registration lock.
- Existing group: preserve files and skip disk work.
- Storage failure: fixed content-free log, admit with existing fallback text.
  Retry initialization on a subsequent process lifetime, not every message.
- Private/malformed/notice: no registration.

## 5. Cases
Good: newly joined group triggers ordinary direct reply without manual enrollment.
Base: a legacy false switch cannot disable a connected group.
Bad: treating all-group admission as permission to expand episodic sharing.

## 6. Required tests
`tests/test_all_group_admission.py`: scope isolation, idempotency, preservation,
invalid identifiers, private early exit, storage failure and pipeline ordering.
Tests verify stale legacy settings cannot restrict admission; discovery tests
replace paths with tmp_path and use invented events only.

## 7. Wrong versus correct
Wrong: remove private prechecks or dynamically rewrite memory allowed groups.
Correct: admit validated group messages and keep each data lookup bound to its group.

## Operations
Group access is unconditional for valid authenticated group events. Restart the
bridge after updating code.
Do not execute its NapCat-restarting ExecStartPost hook during this reload:
temporarily clear ExecStartPost via a dedicated runtime drop-in, restart, then
remove only that drop-in and daemon-reload. Verify NapCat container StartedAt is
unchanged, reverse transport online, proactive false and admission state true.
Rollback requires restoring the scoped source/config backup and reloading the
bridge; a legacy false switch intentionally cannot restore a permission list.
The known-group registry remains intact.
