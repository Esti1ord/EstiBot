# Chat Archive Guidelines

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

- Store normalized visible text only. Non-text segments become fixed readable
  placeholders; CQ codes embedded inside text use the same sanitizer.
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
