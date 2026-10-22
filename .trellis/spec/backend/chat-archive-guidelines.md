# Chat Archive Guidelines

## Native history recovery (2026-10-15)

`history_recovery.py` owns on-demand paginated `get_group_msg_history` reads.
The existing local/token-protected `POST /admin/history/recover` accepts a group,
explicit timezone-aware window and page fuse, reserves group concurrency before
the first await, and calls only the existing authenticated reverse transport.
No replay through event handlers, model/OCR/learning calls or QQ sends is allowed.

`ChatArchive.archive_history` requires the original timestamp, sender and stable
message ID; it uses the same archive instance/append lock/dedup/details owner.
Bot-authored history is outbound at its original time. Signed OneBot message IDs
remain valid identifiers. History exclusion overlays are checked before writes;
the original JSONL/TXT contract stays intact. Index warming runs after recovery,
including partial work. Daily assertion organization remains a different owner.

Native QQ databases are encrypted; don't add an ad hoc SQLite/decryption owner.
Report coverage truthfully: reaching an old message is not proof that QQ synced
every offline message. Keep good partial work on RPC errors, timeout, stalled
pagination or budget bounds. Use actual QQ sequence fields for timestamp ties,
never assume hashed short message IDs sort chronologically. Recovery is manual;
this feature does not add startup polling or automatic speech.

Tests: `tests/test_history_recovery.py`, archive, history query/runtime, admin
and daily organization regressions, all with invented records.

## Indexed history supplements (2026-10-14)

The authorized model-owned history work extends the earlier visible-only schema
without rewriting ordinary JSONL rows/digests. `message_details` and
`ChatArchive.store_details` own versioned daily `.details` supplements bound to
the original row fingerprint. They contain received visible text, completeness,
reply targets, mention accounts, segment types and reported forward-node authors,
timestamps and own text. Nested-node text belongs to its own author. Short text
identical to the immutable parent is omitted from the supplement. The 1M-character
and 8MB serialized supplement fuses mark truncation/missing structure explicitly;
they are not reply-length rules. No raw RPC wrappers or binary payloads persist.

Successful inbound/outbound JSONL storage deduplicates message ID + direction
under the existing append lock, including restarted services; no-ID records keep
the previous append contract. Supplement failure retains the parent and records
a content-free counter. Rich expansion supplements both text and author metadata.

`history_query.HistoryIndex` owns disposable per-group SQLite indexes. It reuses
archive path/file validation, source identity and tail checks, resumes incremental
reading and removes stale file-owned rows on source removal/replacement/errors.
Runtime coalesces background tasks; queries also synchronize before reading.
Existing recall overlays and memory deletions are checked afresh for every call.
Full-archive retrieval is independent of event admission, and includes successful
bot replies. All groups have identical capabilities, bound to their own sources.

Tests: `test_history_query.py`, `test_history_runtime.py`, plus existing archive,
memory, original-event and shared-message regression modules. Old missing
relationships/completeness remain unknown, and unavailable records are never
reconstructed from summaries. See `docs/history-query-tools.md` for active usage.

> Stable contracts for the optional private local group-chat archive.

## Ownership and configuration

- `qq_hermes_bridge/chat_archive.py` is the sole owner of archive configuration,
  record construction, rendering, path validation, append safety, and rollback.
- Archiving is disabled by default. Supported formats are exactly `jsonl`,
  `txt`, and `both`; invalid settings fail closed without creating files.
- The archive root must be an absolute private path. Runtime wiring stays thin
  and must not implement a second renderer, writer, or storage policy.

## Layout and record contract

- The exact layout is `<root>/<group_id>/<YYYY-MM>/<YYYY-MM-DD>.jsonl` and/or
  `<YYYY-MM-DD>.txt`. Do not resolve or store group names and do not call group-info
  APIs for archive layout.
- JSONL uses one compact object per line with: ISO-8601 `ts` including an
  offset, `direction` (`inbound|outbound`), numeric `group_id` and optional
  numeric `user_id`, bounded `message_id`, bounded `name`, bounded normalized
  `text`, and a bounded `segment_types` list.
- TXT uses one escaped line shaped as
  `[YYYY-MM-DD HH:MM:SS] [收到|发出] [群:<id>] <name>(<user_id>): <text>`.
- Runtime derives timestamp, month, and day from one operational-local datetime.
  The typed `day` field is validated routing metadata only and is not added to
  the public JSONL record schema.
- Text, identifiers, sender names, segment counts, and serialized records remain
  within fixed module bounds. Invalid or hostile containers are rejected without
  invoking conversion, mapping, path, or attribute hooks.

## Content boundary

- Store normalized visible text only. Received rich cards/forward bodies render
  with explicit source and author boundaries; unavailable bodies and media stay
  readable placeholders. CQ codes embedded inside text use the same sanitizer.
- Never store media data or locations, downloaded files, raw events, OCR output,
  prompts, model internals, search queries/evidence, provider configuration, or
  transport response bodies.
- Archive files are independent of prompt context, ordinary logs, admin state,
  metrics content, and aggregate style-learning databases.

## Filesystem and append safety

- Archive directories use mode `0700`; archive files use mode `0600`.
- Reject symlinks, multi-link files, non-regular files, unsafe owners, and
  group/world-writable archive paths.
- Existing-file append binds pre-open `lstat` to post-open `fstat` device/inode,
  type, link count, owner, and mode. New files use no-follow exclusive creation.
- Use a process lock, bounded complete `O_APPEND` writes, and fsync. Partial or
  cross-format failures roll back only the same inode; cleanup must never
  truncate or unlink a path swapped by another actor.

## Runtime integration and observability

- Archive inbound messages exactly once only after group allowlist, event
  deduplication, and message precheck succeed. Skip bot self echoes.
- Archive outbound messages only after the central send reports success. Failed,
  unattempted, and duplicate-suppressed sends are absent.
- Archive failure never rejects an inbound event, changes a reply, or blocks a
  send. Emit only fixed content-free operational counters and one fixed
  content-free error event; do not emit per-message success events.
- Passive logs, runtime stats, metrics, admin, prompts, and style SQLite must
  contain no archive text, names, identifiers, paths, or file contents.

## Offline legacy migration

- `qq_hermes_bridge/chat_archive_migration.py` solely owns conversion of legacy
  monthly `messages.jsonl`; its thin script has no runtime import or service
  lifecycle side effects. Operators must stop the bridge before invoking it.
- Complete bounded preflight precedes every write: numeric group, valid month,
  exact private directory/file modes, regular single-link ownership, exact JSON
  keys/types with duplicate-key rejection, group and operational-local timestamp
  consistency, file/line/record/byte bounds, and absence of daily targets or
  retained backup. Ordinary visible URLs remain valid; text matching the canonical
  bounded raw CQ transport-code pattern is rejected because runtime ingestion
  would have replaced that transport encoding before archival.
- Preserve each accepted JSONL line byte-for-byte, group it by validated local
  day, exclusively create `0600` daily files, and revalidate every target around
  fsync and source retirement. Re-open each unchanged source with `O_NOFOLLOW`
  and compare its exact bytes and identity metadata before using a same-directory
  no-overwrite hard link for `messages.pre-daily.jsonl`; verify the linked pair,
  unlink the legacy path, and fsync the directory.
- Any creation, fsync, source-revalidation, link, unlink, or target-swap
  failure removes only same-inode newly created daily files and restores safely
  retired legacy source paths through the verified retained inode. Existing
  targets/backups and reruns fail closed. Output is fixed aggregate status only;
  never include paths, IDs, URLs, content, or raw exceptions.

## Scenario: Authorized historical record deletion

### 1. Scope / Trigger

- Trigger: the user explicitly authorizes deletion of identified historical
  archive records, such as synthetic test contamination.
- Runtime retention, ordinary maintenance, research convenience, or a heuristic
  suspicion is not deletion authority.

### 2. Signatures

```python
cleanup_private_archive(
    root: Path,
    selector: Callable[[ArchiveRecord], bool],
    expected_counts: Mapping[str, int],
    *,
    apply: bool = False,
) -> CleanupSummary
```

This is an offline operational owner, not a runtime API. The selector and exact
inventory must be reviewed for one authorized cleanup before `apply=True`.

### 3. Contracts

- Stop the bridge and confirm it is inactive before final preflight or mutation;
  restart and health-check it after success or rollback.
- Complete preflight precedes every write: exact root/file inventory, regular
  single-link current-owner `0600` files, private `0700` directory chain, strict
  JSONL schema, exact selector inventory, and zero unexplained candidates.
- Do not delete by ordinary text or timestamp alone. Bind selection to typed
  transport/identity fields or exact pre-audited record signatures, with fixed
  per-file and global counts.
- Preserve every non-candidate raw line byte-for-byte and in original order.
- Stage exclusive same-directory cleaned files plus no-overwrite temporary
  rollback links, fsync them, revalidate original inodes/bytes, replace all
  targets, and verify the complete result before removing rollback links.
- A successful deletion leaves no content-bearing cleanup backup. Any failure
  restores every original inode before service restart.
- Output is aggregate-only and contains no paths, hashes, content, names,
  identifiers, URLs, prompts, or raw exceptions.

### 4. Validation & Error Matrix

| Condition | Required outcome |
|---|---|
| Service is active or restarts during preflight | Abort before mutation |
| File inventory, count, signature, schema, owner, mode, link, or inode differs | Abort before replacement |
| Selector would remove an outbound or unexplained record | Abort |
| Temporary write/fsync/read-back/revalidation fails | Remove staged files; originals remain |
| Replacement or final verification fails | Restore all original inodes; restart service |
| Cleanup succeeds | Exact counts reconcile, residuals/artifacts are zero, service is healthy |

### 5. Good / Base / Bad Cases

- Good: a fixed audited selector removes only synthetic inbound rows while all
  retained lines replay byte-identically and the stopped service returns healthy.
- Base: dry-run reports exact per-file/global counts and performs no filesystem
  mutation.
- Bad: delete every row containing a common phrase, rewrite while the bridge is
  appending, retain a permanent plaintext backup, or broaden the selector after a
  count mismatch.

### 6. Tests Required

- Synthetic temporary-root tests cover dry-run, exact apply, zero-candidate
  idempotence/refusal, count drift, malformed JSON, symlink/hardlink/mode/owner
  rejection, short write/fsync/replace failure, complete rollback, and no
  transaction artifacts.
- Operational verification covers inactive service during mutation, exact
  before/removed/after reconciliation, zero outbound removal, byte-identical kept
  lines, zero selector residue, private path metadata, and active healthy restart.

### 7. Wrong vs Correct

Wrong:

```python
kept = [row for row in rows if "common phrase" not in row["text"]]
```

Correct:

```python
assert actual_counts == reviewed_expected_counts
kept_raw_lines = [raw for raw, record in parsed if not audited_selector(record)]
```

## Required verification and rollback

- Tests must cover configuration fail-close, schema/rendering/escaping, local
  timezone month/day routing, group/month/day isolation, bounds, hostile
  containers, permissions, unsafe paths, inode races, partial and cross-format
  rollback, concurrency, inbound deduplication/allowlist/self-echo behavior,
  outbound success/failure/suppression, disabled mode, and passive privacy.
- Shared pytest configuration disables archiving before bridge imports;
  persistence-focused tests opt in only by installing an enabled `tmp_path`
  service. Never add pytest detection or fixture fingerprints to runtime code.
- Migration tests use invented data and cover byte-exact multi-day splitting,
  modes, schema/path conflicts, limits, retained backup, rerun, rollback, and
  aggregate-output privacy.
- Run Python compilation, focused archive and relevant routing/send tests,
  documentation/privacy scans, task validation, and `git diff --check`.
- Rollback disables/removes archive wiring and leaves already-created private
  archive files untouched unless their deletion is separately authorized.

## Source-bound shared-message enrichment (2026-10-11)

`ChatArchive.store_shared`, `enrich_shared`, `shared_texts` and `revoke_shared`
reuse the existing archive configuration, group directories, private filesystem
validation, append lock, no-follow writer and fsync rollback. Ordinary archive
rows, their schemas, digests and replay checkpoints remain immutable.

Daily `<YYYY-MM-DD>.shared` files hold decoded received text, completeness and
an exact parent-row fingerprint. They are JSONL supplements with a separate
1.3 MB byte bound and 200,000-character body bound. They deliberately do not use
the ordinary `.jsonl` suffix, so source replay never treats them as new messages.
Group-level `shared-recalled.jsonl` records revocations. Consumers first validate
current source eligibility and its original digest, then join supplements by
group, source ID and fingerprint. Recheck revocations on every read; suppression
also covers original bodies that were already inline, including warm caches.

Only received text/card data and reported author labels persist. Image URLs,
RPC response wrappers, ephemeral tool/image numbering and machine recognition
are absent from supplement bodies. Original context snapshots keep their
previous separate group-bound contract. Persistence failures do not fail a
reply; incomplete successful content remains marked. Complete supplements take
precedence over later partial attempts. Legacy source lookup and supplement
reads use a 64 MiB scan bound and a 2-second deadline.

`test_shared_message_improvements.py` covers unchanged originals, ordinary
archive replay, warm and restarted history reads, long corrections, deletion,
recall, fingerprint/group mismatches and unsafe supplement files.
