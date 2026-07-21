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

- The exact layout is `<root>/<group_id>/<YYYY-MM>/messages.jsonl` and/or
  `messages.txt`. Do not resolve or store group names and do not call group-info
  APIs for archive layout.
- JSONL uses one compact object per line with: ISO-8601 `ts` including an
  offset, `direction` (`inbound|outbound`), numeric `group_id` and optional
  numeric `user_id`, bounded `message_id`, bounded `name`, bounded normalized
  `text`, and a bounded `segment_types` list.
- TXT uses one escaped line shaped as
  `[YYYY-MM-DD HH:MM:SS] [收到|发出] [群:<id>] <name>(<user_id>): <text>`.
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

## Required verification and rollback

- Tests must cover configuration fail-close, schema/rendering/escaping, local
  timezone month routing, group/month isolation, bounds, hostile containers,
  permissions, unsafe paths, inode races, partial and cross-format rollback,
  concurrency, inbound deduplication/allowlist/self-echo behavior, outbound
  success/failure/suppression, disabled mode, and passive privacy.
- Run Python compilation, focused archive and relevant routing/send tests,
  documentation/privacy scans, task validation, and `git diff --check`.
- Rollback disables/removes archive wiring and leaves already-created private
  archive files untouched unless their deletion is separately authorized.
