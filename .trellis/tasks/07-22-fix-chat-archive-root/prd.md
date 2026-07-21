# Fix Chat Archive Deployment Root

## Objective

Move the enabled local chat archive from the group-writable repository parent to
a dedicated private directory whose parent chain satisfies the archive safety
contract, then restart and verify the bridge.

## Cause

The archive root itself is private, but the repository directory is group
writable. The archive module intentionally validates the parent before creating
or using managed descendants, so every accepted message fails closed before a
group/month directory is created.

## Scope

- Change only the ignored local archive-root configuration.
- Create the new dedicated root at mode 0700.
- Keep JSONL enabled and all code/schema behavior unchanged.
- Restart the bridge and confirm health.
- Confirm the running process loaded the new root without printing it.
- Verify path safety and module write behavior in a temporary directory; do not
  write synthetic chat into the formal archive.
- Do not move or delete the old empty root automatically.
- Do not backfill messages that arrived before the correction.

## Acceptance criteria

- The configured archive root is absolute, private, outside the group-writable
  repository directory, and accepted by the existing safety checks.
- Service is active and health endpoint succeeds after restart.
- No archive startup error is present.
- A temporary synthetic smoke record passes at directory mode 0700/file mode
  0600 and is cleaned automatically.
- The formal archive remains ready for the next real allowed-group message.
