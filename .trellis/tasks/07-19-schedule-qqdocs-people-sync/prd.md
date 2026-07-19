# Schedule QQ Docs People Synchronization

## Objective

Synchronize the user-specified Tencent Docs markdown document into the
user-specified group's private `people.md`, and run the synchronization every
thirty minutes through a user-level systemd timer.

## Current state

- A generic Python synchronizer and a target-specific shell wrapper already
  exist.
- The target-specific wrapper currently permits stale generic `.env` values to
  redirect the source and destination.
- No user-level sync service or timer is installed.
- Anonymous access requires login. After the user refreshed the local Firefox
  login, an authenticated read succeeded.

## Requirements

- The target-specific wrapper must always select its intended document, target
  `people.md`, state file, and backup directory after loading generic `.env`.
- A stale file-id override must not redirect the target-specific wrapper.
- Cookie location may remain locally configurable; if the configured database
  is missing, the wrapper may use the current Firefox profile database.
- Add tracked systemd user service and timer definitions.
- Run at minute `00` and `30` of each hour, persist missed runs across
  downtime, and use private file permissions.
- Install and enable the timer in the current user session.
- Perform one initial synchronization.
- On fetch/auth failure, preserve the existing `people.md`, state, and backups.
- Do not restart the QQ bridge; later prompt construction reloads group profiles.

## Privacy and safety

- Do not include source URL, document/file identifiers, group identifiers,
  Cookie values, local private paths, or people content in passive logs, task
  records, or status output.
- Never copy browser Cookie values into repository files or systemd units.
- Existing `people.md` must not be replaced by an error page, empty response,
  or failed request.
- Preserve unrelated worktree files and other groups.

## Acceptance criteria

- Focused tests cover target-wrapper precedence and timer cadence.
- Shell syntax, Python compilation, systemd unit verification, and focused tests
  pass.
- The user timer is enabled with a next activation every thirty minutes.
- Initial synchronization updates the target and records a private backup/state
  without exposing contents.
