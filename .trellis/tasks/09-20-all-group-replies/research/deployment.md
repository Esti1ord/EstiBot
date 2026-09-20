# All-group admission deployment

## Request and scope
User explicitly requested all joined and future groups may trigger replies,
with private messaging disabled. This bounded operations change does not resume
OCR or memory research or expand historical-memory external-sharing consent.

## Baseline and change
Baseline used GROUP_IDS plus the persisted registry as reply admission.
GROUP_ALLOW_ALL defaults false and is enabled in the private deployment.
First valid group message initializes missing defaults through the existing
registration owner, then adds the group to the known-group set. Existing files
are preserved. Storage failures retain default dialogue instead of blocking it.
Private messages exit before discovery. Existing trigger/model rules are intact.
Memory settings are unchanged and remain scoped to the original test group.

## Validation
Focused pytest suite: 54 passed, one existing Starlette deprecation warning.
Command: `TARGET_GROUP_ID=975688631 PROACTIVE_ENABLED=true ./venv/bin/python -m
pytest -q tests/test_all_group_admission.py tests/test_multi_group.py
tests/test_multi_group_deep.py tests/test_group_registration_module.py
tests/test_handlers_module.py tests/test_group_isolation_review.py
tests/test_onebot_reverse_ws_runtime.py`.
These environment overrides exist only in the synthetic test process. Initial
run had 52 passes and two failures because older tests assumed a historic target
and enabled proactive mode. No production values were changed to satisfy tests.
Compile and git diff whitespace checks passed.
The staged-only clean Git snapshot also passed 52 tests (the same list excluding
the pre-existing, untracked reverse-WebSocket test). The committed baseline uses
the stable HTTP entry; the working tree retains its pre-existing shared HTTP/WS
event handler with identical admission logic. No unrelated transport WIP is
included in this commit.

## Live evidence
- Authenticated current account has three joined groups, including two new groups.
- Both new groups already had all three default files; registration created zero
  files and preserved customizations.
- Bridge reloaded with a temporary runtime drop-in suppressing ExecStartPost.
  That drop-in was removed afterwards and original systemd configuration restored.
- NapCat StartedAt unchanged. After first heartbeat: connected=true, online=true,
  event_errors=0. Initial connection preceded the heartbeat (online=false), so
  online status was checked again before claiming success.
- Admin state: group_allow_all=true, private_messages_enabled=false,
  proactive_enabled=false.
- No live model calls or synthetic messages sent to QQ groups.

## Limitations and rollback
This proves admission wiring, not an end-to-end live answer in the new groups.
Future group defaults are initialized upon their first message, not join notices.
Failed disk initialization uses defaults for that process lifetime.
Set GROUP_ALLOW_ALL=false and reload only the bridge to restore registry-based
admission. Discovered groups remain registered; restoring an earlier exact
allowlist requires explicitly choosing which registered groups to remove.
Tracked changes are committed separately from pre-existing transport and memory
WIP; private deployment configuration and group data are not committed.
