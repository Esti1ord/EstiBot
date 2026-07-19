# QQ Docs People Sync Design Record

## Goal, hypothesis, and scope

The goal is a recoverable, private, half-hourly synchronization from one
administrator-selected Tencent Docs markdown document to one group profile.
The hypothesis is that the existing fetcher is sufficient once the dedicated
wrapper owns routing precedence and systemd owns recurrence. No bridge runtime,
prompt, model, or group-registration behavior is in scope.

## Baseline and observations

The repository already contains a tested fetch/normalize/backup script and a
target-specific wrapper. The wrapper loads generic environment values before
using default expressions, so stale settings can silently select another source
or group. There is no installed timer. Anonymous access requires login; after
the user refreshed the local Firefox session, authenticated fetch succeeded.

## Design decisions

- Keep network and document parsing in the existing Python script.
- Make the target-specific wrapper authoritative for source/destination routing;
  only browser Cookie database location remains deployment-configurable.
- Clear stale file-id configuration so it is derived from the authoritative URL.
- Use a oneshot systemd user service and a persistent calendar timer at the two
  half-hour boundaries.
- Run the service under a private umask and bounded start timeout.
- Preserve the existing file on authentication, network, schema, or empty
  content failure; timer retries provide recovery after external authorization.
- Snapshot the target and state as exact bytes only after rejecting direct
  symlink/hardlink inputs. Treat one run's backup, target replacement, and state
  replacement as a recoverable transaction: any write failure restores the two
  prior byte snapshots (or removes newly created files) and deletes only the
  backup uniquely created by that run.

## Privacy, observability, and rollback

Systemd journal output must remain content-safe and never contain Cookie values
or document contents. Repository records contain no private identifiers, URLs,
or local private paths. Rollback disables/removes the timer links and restores
the wrapper revision; profile data is restored from the last private local backup
only when explicitly needed.

## Verification plan

- Add static wrapper-precedence and systemd cadence tests.
- Run Python compile, Bash syntax, focused pytest, `systemd-analyze verify`, and
  calendar parsing.
- Enable the user timer and inspect only fixed unit state/next-run metadata.
- Perform initial sync while checking bounded counts and private file modes.

## Implementation results and next gate

The dedicated wrapper now loads generic configuration first and then replaces
all document/destination/state/backup routing with its target-specific values.
It clears any inherited file-id override. Browser Cookie database selection
remains locally configurable; a missing configured file falls back to the known
current Firefox profile database when that file exists.

Tracked user-level oneshot and timer units use network-online ordering, a
private umask, a bounded start timeout, and a persistent calendar at minute 00
and 30. They invoke only the dedicated wrapper and contain no Cookie value,
document value, local private path, bridge restart, or copied environment
secret.

The generic writer now obtains byte snapshots through no-follow descriptors and
matching lstat/fstat metadata, rejecting direct symlink and multi-link files
before content is read. State is parsed from its snapshot while the original
bytes remain available for rollback. Same-directory private temporary files,
file and directory fsync, and atomic replacement protect the target and state.
Backups use a unique per-run name and the same atomic helper at mode 0600 inside
a mode-0700 directory. If backup, target, or state writing fails, best-effort
rollback restores the exact prior target/state bytes (or unlinks files that were
previously absent), removes only that run's backup, and fsyncs the affected
directories. Unsafe targets, read/write failures, external failures, and invalid
responses produce fixed content-safe errors without response bodies, paths,
URLs, identifiers, Cookie values, or document content. State output was reduced
to the digest, timestamp, and bounded counts.

The fetch boundary validates decoded JSON containers before field access: the
root and result must be exact dictionaries, while malformed metadata normalizes
to an empty dictionary. List, string, and other malformed responses now map to
one fixed format failure instead of an attribute traceback, without echoing the
response body or malformed value.

Focused tests cover wrapper precedence, stale file-id removal, missing Cookie
database fallback, atomic rollback on replacement failure, transactional
rollback after target replacement but state failure, preservation of prior
backup sets, target symlink/hardlink rejection, state symlink rejection before
target mutation, exact-type fetch response handling, malformed metadata
normalization, private target/state/backup modes, bounded passive output,
service invocation, and persistent half-hour cadence. Verification completed
with sixteen focused tests passing. Bash syntax, Python compilation, systemd unit
verification, half-hour calendar expansion, diff checking, and Trellis task
validation also pass.

Independent review found and closed the transactional rollback and malformed
response gaps. The final scoped review reported no remaining findings.

The authenticated initial synchronization completed successfully. The remote
and local profile hashes already matched, so no target rewrite or redundant
backup was produced; the private state file was created at mode 0600. The
tracked service and timer were installed into the user manager, the oneshot
completed with status zero, and the persistent timer is active and enabled for
the next half-hour boundary. The QQ bridge was not restarted.

## Revision and rollback

The implementation and non-sensitive task record commit is `a9d6495`; the code
rollback point is `a9d6495^`. Deployment rollback disables the user timer,
removes the installed service/timer copies, reloads the user manager, and then
restores the tracked wrapper/synchronizer revision. Private profile/state/backup
