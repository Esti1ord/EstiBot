# Group admission

## 1. Scope
Applies to direct OneBot message admission and automatic group defaults.

## 2. Signatures
`is_allowed_group(event) -> bool` and
`await initialize_discovered_group(event) -> None` in the runtime.
`GROUP_ALLOW_ALL=false` preserves legacy admission; `true` accepts every valid
group received through the authenticated event transports.

## 3. Contracts
- All-group mode requires message_type=group and an exact integer group_id in
  `(0, group_registration.MAX_GROUP_ID)`.
- Discovery runs before downstream handlers so their known-group checks work.
- The existing registration owner creates missing defaults without overwriting.
- Private events return `ignored=not_group_message` before discovery, archives,
  model calls or sends, even if a private event carries a group_id.
- Known groups are not an admission allowlist in all-group mode. Independent
  memory and experimental enrollments are never updated by discovery.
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
Base: false retains legacy registered-group filtering.
Bad: treating all-group admission as permission to expand episodic sharing.

## 6. Required tests
`tests/test_all_group_admission.py`: scope isolation, idempotency, preservation,
invalid identifiers, private early exit, storage failure and pipeline ordering.
Ordinary tests set GROUP_ALLOW_ALL=false before runtime import; discovery tests
replace paths with tmp_path and use invented events only.

## 7. Wrong versus correct
Wrong: remove private prechecks or dynamically rewrite memory allowed groups.
Correct: admit validated group messages and leave independent scopes frozen.

## Operations
Enable GROUP_ALLOW_ALL=true in the private environment and restart the bridge.
Do not execute its NapCat-restarting ExecStartPost hook during this reload:
temporarily clear ExecStartPost via a dedicated runtime drop-in, restart, then
remove only that drop-in and daemon-reload. Verify NapCat container StartedAt is
unchanged, reverse transport online, proactive false and admission state true.
Rollback by setting GROUP_ALLOW_ALL=false and reloading the bridge the same way;
the known-group registry (including newly discovered groups) remains intact.
