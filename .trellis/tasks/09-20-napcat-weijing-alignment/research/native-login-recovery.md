# Native NapCat login recovery

## Authorization, goal and baseline

The operator explicitly authorized NapCat's native login recovery after the
reboot diagnosis. This supersedes the earlier manual-only preference for native
session restoration; it does not introduce custom login scripts or password
fallback configuration.

Before this change, the repaired bridge user service was enabled and running,
Docker was enabled, and NapCat used `unless-stopped`. QQ had been manually logged
in and the reverse transport was connected/online. The persisted WebUI
`autoLoginAccount` was empty, so the next NapCat startup had no native restoration
target. There was no container environment override for that target.

## Single change

Set `autoLoginAccount` in the existing, mounted WebUI configuration to the
current bridge account. The installed NapCat implementation obtains the target
from this field and invokes its own saved-session quick-login method. No account
identifier is included in this record.

NapCat was stopped before editing its configuration to avoid a concurrent
cached-config write. The existing container was then started again, preserving
its account/session mounts and identity. The bridge service was not restarted.
The actual container configuration matched the host's persisted field.

The final JSON comparison confirmed that this was the only changed WebUI field.
Private environment, base persona, installed bridge unit and OneBot account
configuration fingerprints were unchanged. No container recreation, new login
worker, timer, startup hook, stored password or model/search route was added.

## Validation and results

- Before application: connected/online reverse transport, no pending calls and
  no event errors.
- After a real NapCat restart: connected/online restored in **55.425 seconds**,
  no pending calls and no event errors.
- Startup logs explicitly recorded a native quick-login attempt and native
  automatic quick-login success, with no quick-login failure in the bounded
  final log inspection. Raw logs, account identifiers and credentials are not
  included here.
- The operator status script reported **OK=4, WARN=0, FAIL=0**.
- The bridge remained active with an unchanged service start time, its boot
  setting enabled, and NapCat retained `unless-stopped`.
- The persisted recovery target remained present and matched the current bridge
  account after startup. No other WebUI setting changed.

No new implementation tests were needed for a single private configuration
field: validation exercised the real native restart and login path. Existing
startup/transport tests from the preceding repair had already passed. No QQ test
message or additional provider request was initiated for this verification.

## Backup and rollback

The original WebUI configuration and verification manifest are in the ignored
project directory `backups/native-login-20261014T130115/`, with a `0700` directory
and `0600` backup/manifest files. The backup is persistent across reboots.

To return to manual-only login, use NapCat's own WebUI to clear its automatic
login account. For a complete configuration rollback, stop the container,
restore `webui.before.json` to the mounted WebUI configuration, then start the
same container again. The original session/account data is not removed.

The shared checkout already contains unrelated uncommitted work. No broad
staging, reset or commit operation was performed; the private configuration
remains outside version control.

## Limits

This confirms automatic native account recovery after a container restart, not
a second full laptop reboot. Native recovery depends on QQ accepting the saved
login state; an expired or revoked state may still require ordinary scanning or
phone confirmation. The change preserves NapCat's native authentication flow.
