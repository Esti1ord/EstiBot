# Reboot startup repair

## Goal and baseline

Restore reliable process startup after a laptop reboot while retaining ordinary
NapCat login and the existing private/proactive switches. This is an operational
repair, not a change to the answering model or group-chat behavior.

The existing enabled user unit and user lingering already allowed boot startup.
Docker was enabled and NapCat had an `unless-stopped` restart policy. The user
unit nevertheless required both successful NTP synchronization and `docker info`
in a 45-second `ExecStartPre` polling loop. During the observed boot, IPv6 NTP
attempts timed out before an IPv4 server synchronized the clock. The first unit
start failed; the next attempt succeeded only after clock synchronization.

The bridge then answered its health endpoint, but its reverse OneBot transport
reported disconnected/offline. NapCat was waiting for ordinary QR authentication,
with no successful-login event in the inspected startup window. These were two
different states: delayed bridge process startup and an incomplete QQ login.

The old status script always queried the retired HTTP transport, even when the
running bridge used reverse WebSocket. It could therefore report an unreachable
HTTP API without reflecting the actual transport state.

## Changes

- Added `deploy/systemd/user/qq-bot.service` as a tracked, reusable service
  template. It starts the bridge directly, without Docker, NTP or QQ-login
  preconditions. The existing reverse transport can connect when NapCat becomes
  ready. Restart remains enabled with a five-second interval; start-rate limiting
  does not permanently stop recovery attempts.
- Installed the validated template into the existing user service and retained
  its enabled state and existing lingering. No new login hook, account-selection
  job, quick-login setting or credential-recovery mechanism was introduced.
- Updated `check-status.sh` to query the authenticated bridge status endpoint in
  reverse mode and keep the existing HTTP path in legacy mode. It distinguishes
  bridge health, transport connection and QQ online state. Invalid/auth-error
  responses fail without printing credentials or response bodies.
- QR export remains a manual diagnostic action and only runs while QQ is
  offline. Online checks no longer copy a stale QR image. Exported files have
  mode `0600`; the current ordinary NapCat QR was exported locally for scanning.
- Updated the README's installation and boot/login explanation.

## Boundaries and rollback

No persona, private environment, chat archive, group permission, search/model
route or private/proactive setting changed. Their protected fingerprints were
checked during deployment. NapCat was not restarted or recreated, and its
existing container start time remained unchanged. No QQ test message or provider
request was used to verify this repair.

The prior unit and deployment manifest are in the ignored, permission-restricted
project backup directory `backups/autostart-20261014T114333/`. This recovery asset
survives a reboot, unlike a temporary-directory snapshot. To roll back the live
unit, restore `qq-bot.service.before` to the user service location, run a user
daemon reload, and restart the bridge. Restoring the old unit also restores its
blocking NTP/Docker precondition.

This shared checkout already contains extensive unrelated changes. No commit,
reset or broad staging operation was performed. The tracked template and this
independent record are the reviewable repair artifacts.

## Validation

Command:

```sh
PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m pytest -p no:cacheprovider -q \
  tests/test_boot_deployment.py tests/test_shell_env_loading.py \
  tests/test_onebot_reverse_ws.py tests/test_onebot_reverse_ws_runtime.py
```

Result: **15 passed in 1.91 seconds**; one existing Starlette/httpx deprecation
warning. The offline status checks cover reverse online/offline/disconnected,
legacy HTTP, authentication failures, proper QR export, and successful checks
without clock/Docker-info readiness. Existing reverse-transport tests remain
unchanged. Bash syntax, scoped whitespace checks and user systemd unit
verification passed.

One actual bridge service restart recovered `/health` in **1.942 seconds**.
The installed service was active, running and enabled, with zero restarts since
application of the repair, no pre/post-start commands and existing lingering.
Docker and NapCat remained running.

QQ remained disconnected/offline at the final check because ordinary login had
not yet been completed. The status script correctly returned a nonzero result
for that condition instead of declaring the complete reply chain healthy.

## Limits and follow-up

The deployment was verified with a service restart, not another laptop reboot.
The next real boot should confirm that clock synchronization no longer blocks
process startup. Completing the current QR login and observing a connected,
online reverse transport is the remaining step for QQ reply availability.
Process autostart does not assert account authentication; changing the user's
manual-login preference is outside this repair.

## Post-scan confirmation and remaining login choice

After the operator scanned the QR, the live reverse transport reported connected
and online with no pending calls or event errors. The status script returned
`OK=4 WARN=0 FAIL=0`. The installed service template remained active and enabled;
its clock/Docker precondition was absent and no restart loop was observed.
Container status matching was further narrowed to the exact configured name so
a similarly named rollback container cannot satisfy the running check.
The follow-up suite, including a stopped-current/running-rollback regression,
passed **16 tests in 2.06 seconds**; the live check still returned no failures.

Inspection of the installed NapCat source confirmed that its native quick-login
target comes from a container override or the WebUI `autoLoginAccount` field.
The container has no login override and the persisted field is empty, which
explains why process startup still requires manual account authentication.
A configuration preview changing only this field to the bridge's current
account was prepared, but not applied: restoring native login conflicts with
the operator's earlier explicit removal of all automatic-login features.
The operator was asked to choose native login restoration or continued manual
scanning. No account identifier, token or credential is recorded here.
