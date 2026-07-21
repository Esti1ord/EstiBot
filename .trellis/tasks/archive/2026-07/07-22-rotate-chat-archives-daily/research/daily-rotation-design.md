# Daily Chat Archive Rotation and Legacy Migration

## Goal and hypothesis

The goal is easier daily backup, inspection, and future retention while retaining
monthly directory grouping. The hypothesis is that daily files reduce operational
file size and make date-level export/deletion simpler without changing per-record
storage cost or runtime semantics.

## Baseline

The current private archive uses one `messages.jsonl` per group/month and has
already accumulated real post-enablement records. The implementation otherwise
has approved field, privacy, append, inode, and runtime-routing behavior that
must remain unchanged.

## Design

Extend the typed record with a local calendar day derived from the same normalized
timestamp as the month. Daily filenames are data-independent trusted values
validated against the record timestamp.

A separate bounded offline migration owns legacy conversion. The bridge is
stopped first. Each legacy file is validated completely and split into private
same-month daily files through exclusive same-directory creation, complete bounded writes,
and fsync.
Only after all daily files are durable and revalidated is each unchanged legacy
source bound again by inode, metadata, and exact bytes. A same-directory no-overwrite
hard link creates the retained backup; the source path is unlinked only after the
linked pair is verified and the directory is fsynced. No chat content, identifiers, private paths, or raw errors enter
task records or passive output.

## Storage effect

Daily rotation changes filesystem organization, not the byte model. Nominal
six-month JSONL/TXT/both estimates and recommended reserves remain unchanged.
The additional filesystem allocation overhead is negligible at roughly six
months times the number of active groups.

## Privacy, rollback, and verification

Migration tests use invented data only. Runtime rollback restores monthly naming
code and the retained legacy backup; deployment rollback stops the service before
any file movement. Real migration reports only aggregate file/record counts,
modes, and fixed status. Legacy backups are never deleted automatically.

## Implementation record

The runtime record now carries validated local `month` and `day` routing metadata
derived from one timestamp normalization. JSONL public fields are unchanged.
JSONL, TXT, and both-format writes route only through the validated daily name,
while the existing append, inode binding, process lock, fsync, and rollback owners
remain unchanged.

The offline owner performs a complete bounded preflight before creating any
output. It validates private numeric-group/month paths, exact public JSON schema,
record ownership and local calendar consistency, duplicate-key rejection, conflicts,
and aggregate byte/line/record limits. It preserves ordinary visible URLs exactly, but rejects text matching the same
bounded raw CQ transport-code pattern that runtime normalization would have
replaced before archival. Accepted source line bytes are preserved
exactly. Daily files are exclusively created, repeatedly path/inode validated around fsync,
and made durable before source retirement. Each source is re-opened and compared
byte-for-byte with its preflight snapshot, then committed through a verified
no-overwrite hard link plus source unlink. Failure cleanup is identity bound and emits only a fixed aggregate result.

## Verification result

The final independent audit is clean. The bounded archive, migration, CLI, event,
handler, and outbound regression passed 88 tests. Coverage includes daily
JSONL/TXT/both routing, local date validation, byte-exact visible-URL migration,
raw CQ transport rejection, duplicate-key rejection, private path and inode
safety, no-overwrite backup linking, source and target mutation detection,
pre- and post-retirement fsync rollback, CLI privacy, and aggregate-only output.

The full suite completed with 2,567 passed, 1 skipped, and 18 failed. All 18
failures are unrelated concurrent work: 17 are language-mechanics locked-state or
fixture-artifact failures, and 1 `runtime_independence` failure comes from the
concurrent top-level `language_mechanics_v4` fixture publication importing
`subprocess`. The archive runtime and migration owners do not import `subprocess`,
and this task does not change those concurrent language-mechanics artifacts.

## Deployment and migration result

The stopped-service cutover completed and the bridge restarted healthy. A first
migration attempt encountered daily files created after the service restart and
failed closed before retiring the legacy source. Recovery stopped the service,
retained the conflicting post-cutover daily file in a separate private backup,
migrated the unchanged legacy monthly file, merged the post-cutover records by
non-empty message identity, and restarted the bridge. Rollback remains possible
from both retained backup forms; neither backup is deleted automatically.

At the final aggregate-only verification snapshot, the active archive contained
3 daily JSONL files and 70 records. There were no legacy `messages.jsonl`
sources, no duplicate non-empty message identities, no schema/routing errors,
and no path or permission findings. The 2 retained backup files contained 77
records. Replayed records included 13 timestamp-only variants represented by the
earlier active version. One additional replay reused the same non-empty message
identity with differing message metadata; the earlier active version was kept
to avoid an ambiguous duplicate, while the differing replay remains recoverable
in the private cutover backup. No content, identifiers, or private paths were
emitted during verification. The service and monitoring health endpoint were
both healthy after cutover.
