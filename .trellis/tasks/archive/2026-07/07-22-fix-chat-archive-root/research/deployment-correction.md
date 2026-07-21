# Chat Archive Root Deployment Correction

## Goal and hypothesis

Correct a deployment-only path mismatch without weakening the archive security
contract. The hypothesis is that a dedicated private root under a non-group-
writable parent will allow the unchanged archive implementation to write safely.

## Baseline diagnosis

The service loaded the enabled JSONL configuration and received allowed group
events, while the formal archive remained empty and fixed archive-error events
appeared. The root directory was private, but its repository parent was group
writable, so the parent-chain safety gate rejected every append.

## Decision

Move the ignored local configuration to a dedicated absolute root outside the
repository. Keep existing owner/mode/link/inode checks unchanged. Do not relax
the code merely to accommodate a weaker deployment location.

## Privacy, rollback, and verification

No chat content, identifiers, archive paths, or environment values enter this
record. Create the new root privately, restart the bridge, inspect only fixed
service/config states, and run a temporary synthetic smoke outside the formal
archive. Rollback restores the previous root setting and restarts the service;
private archive data is never deleted automatically.

## Results and rollback record

The ignored deployment configuration now selects a dedicated absolute private
root outside the repository while retaining enabled JSONL mode and the existing
text bound. Its private parent and root are owned by the service user, mode
`0700`, non-symlinked, and accepted by the unchanged archive contract.

After restart, the user service was active and healthy. Fixed process checks
confirmed enabled mode, JSONL format, and an exact match to the corrected root
without emitting the configured value. The bounded startup journal window
contained zero archive error events.

An invented temporary-directory smoke stored one monthly JSONL record with
private directory mode `0700` and file mode `0600`; the temporary tree was
removed automatically. The formal archive was not used for the smoke. No old
root was moved or deleted and no earlier conversation was reconstructed or
backfilled.

Subsequent independent checks confirmed that the formal archive now contains
exactly one real JSONL file with one record from a later accepted message. Its
relative group/month/file layout matches the approved pattern; the decoded JSON
fields have the approved types, the group and month directories are mode `0700`,
and the file is mode `0600`. This is ordinary post-correction persistence, not
historical reconstruction. The old empty root remains untouched.

The deployment configuration change is ignored and untracked. This task changes
no code implementation.

Deployment rollback restores the previous ignored root setting and restarts the
service. Neither the old empty root nor any private archive files are deleted
automatically.

## Revision metadata

The non-sensitive task-record commit is `c4a47a3`; its task-record rollback
point is `c4a47a3^`. Deployment rollback remains restoration of the prior
ignored root configuration followed by a service restart. Private archive files
are retained. This deployment-only task contains no tracked code change.
