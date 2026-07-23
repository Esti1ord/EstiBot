# Remove Synthetic Test Records from the Private Chat Archive

## Goal

Delete already-recorded synthetic pytest inbound events from the complete
authorized private chat-archive root without deleting real chat, changing record
format, or leaving a content-bearing cleanup backup behind.

## Requirements

- Inspect every JSONL archive under the authorized root, including retained
  cutover/migration backups and empty-result targets.
- Delete only records matching the audited synthetic predicate:
  - inbound records with an empty `message_id` whose complete observed signature
    inventory is test-only;
  - inbound records with a positive user identifier below the valid historical
    QQ-number floor, whose complete observed signature inventory is test-only;
  - one exact existing synthetic command family identified by its test-only
    dynamic/fixed message-identity shape and already-reviewed fixture fields.
- Require the pre-apply candidate inventory to equal the audited 656 rows across
  exactly eight JSONL files. Any count, schema, type, path, ownership, mode, link,
  or signature drift must abort before replacement.
- Stop the bridge before mutation and restart it after success or rollback so the
  runtime cannot append concurrently with cleanup.
- Preserve every retained line byte-for-byte and retain original file paths,
  private permissions, ownership, regular-file type, and single-link state.
- Stage all cleaned files and same-directory rollback links before replacement;
  on any failure restore every original file. On success, verify all files and
  remove all temporary/rollback names.
- Emit only aggregate counts and fixed statuses. Do not record chat text, names,
  identifiers, message identities, paths, hashes, URLs, prompts, or raw errors in
  tracked task/research artifacts.

## Acceptance Criteria

- [x] Dry-run finds exactly 656 synthetic inbound rows across eight JSONL files,
      zero outbound candidates, and zero unexplained candidate signatures.
- [x] The bridge is inactive during mutation and healthy after restart.
- [x] Exactly 656 rows are removed; all remaining bytes preserve original line
      order and content.
- [x] Post-cleanup scan finds zero empty-message-id synthetic signatures, zero
      impossible-small-user synthetic signatures, zero exact synthetic command
      signatures, and zero known test markers.
- [x] JSONL parsing, path layout, file ownership, mode `0600`, regular/single-link
      state, and absence of cleanup temporary/backup files all pass.
- [x] Aggregate before/removed/after counts reconcile for every file and globally.

## Definition of Done

- Private archive cleanup is applied and verified under a stopped service.
- Service health is restored.
- A standalone aggregate-only research record describes evidence, deletion
  predicate, safety, commands/results, limitations, and rollback outcome.
- Existing unrelated repository/worktree changes remain untouched.

## Technical Approach

Use a one-shot in-memory cleanup owner executed with explicit elevated access.
It performs complete preflight before writing, creates exclusive `0600`
same-directory cleaned temporary files and no-overwrite hard-link rollback names,
fsyncs content/directories, replaces all targets, validates the complete result,
then unlinks rollback names. Failure restores original inodes before restart.

The predicate intentionally does not match ordinary text alone. It is based on
missing transport identity, an impossible identifier range plus complete fixture
inventory review, and one exact test-only dynamic identity family. This keeps
coincidentally similar real phrases and real-user messages outside deletion.

## Decision (ADR-lite)

**Context**: Repeated pytest runs polluted multiple daily archives and retained
backups while production archiving was enabled. Some fixture text is ordinary
enough that text-only deletion could remove real chat.

**Decision**: Apply an exact audited record-class predicate with a fixed candidate
count and transactional same-directory rollback, while the bridge is stopped.

**Consequences**: Known historical test pollution is removed without retaining a
private cleanup copy. The operation cannot classify hypothetical synthetic rows
that do not match the audited classes; post-cleanup scans must disclose any such
residue rather than broadening deletion after the fact.

## Out of Scope

- Deleting real chat, outbound records, whole archive directories, or unrelated
  private runtime data.
- Text-only or timestamp-only deletion.
- Archive retention, compression, export, schema migration, or participation
  behavior changes.
- Turning the one-shot cleanup predicate into permanent production filtering.

## Technical Notes

- The prior fix already prevents future ordinary pytest writes through the
  archive public kill switch.
- The archive is live and continued receiving legitimate rows during read-only
  analysis, so service stop is mandatory before final preflight and mutation.
- Detailed aggregate-only evidence is recorded in
  `research/phase-01-private-archive-test-record-cleanup.md`.
