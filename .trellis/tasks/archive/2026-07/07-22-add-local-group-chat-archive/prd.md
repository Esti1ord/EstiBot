# Add Local Group-chat Archiving

## Objective

Add a simple optional local archive for all allowed QQ groups, supporting compact
JSON Lines, human-readable plain text, or both. Archive normalized chat text and
minimal message metadata without changing reply context, model prompts, learning
storage, monitoring pages, or ordinary logs.

## Scope

- Archive accepted, deduplicated inbound group messages after allowlist checks.
- Archive bot messages only after a successful OneBot send.
- Skip inbound self echoes so the same bot message is not stored twice.
- Rotate by group and calendar month.
- Use the exact two-level layout `<root>/<group_id>/<YYYY-MM>/messages.jsonl`
  and/or `messages.txt`; group names and group-info APIs are out of scope.
- Support `jsonl`, `txt`, and `both`; invalid configuration fails closed.
- Enable compact JSONL in the current local deployment.
- Do not import old logs or reconstruct earlier chat history.

## Record design

JSONL stores one compact object per line with bounded timestamp, direction,
group/user/message identifiers, sender display name, normalized visible text, and
bounded segment-type names. TXT stores one escaped line containing timestamp,
direction, numeric group identifier, sender display name/identifier, and
normalized visible text. Its exact shape is
`[YYYY-MM-DD HH:MM:SS] [收到|发出] [群:<id>] <name>(<user_id>): <escaped text>`.

Only normalized text is stored. Media bodies, image/file URLs, OCR output,
prompts, model output internals, search evidence, tokens, full OneBot events, and
Cookie/provider configuration are excluded. Non-text segments remain readable
placeholders such as image, face, reply, or other segment type.

## Storage estimate

Content-safe runtime statistics currently cover 48 active days and 104,091
allowed group messages: about 2,168.6 messages per active day with 13.2 average
text characters. At that rate, 182.625 days is about 396,041 messages.

A 170-row private cache length sample rendered through the proposed schema
averaged 287.1 bytes per JSONL record and 179.0 bytes per TXT record. Nominal
six-month storage is therefore about 108.5 MiB for JSONL, 67.6 MiB for TXT, or
176.1 MiB for both. Recommended capacity reserves are 200–300 MiB for JSONL,
120–200 MiB for TXT, and 350–500 MiB for both to cover long messages, sender
names, filesystem allocation, and traffic growth.

## Safety and privacy

- Archive root/group/month paths are derived only from trusted configuration,
  validated numeric group IDs, and validated timestamps.
- Archive directories use mode 0700 and files mode 0600.
- Reject symlink, hardlink, non-regular, unsafe-owner, or writable-by-other
  archive paths.
- Use bounded single-record append under a process lock; partial write errors do
  not enter ordinary logs with content or paths.
- Archiving failure never rejects an inbound event, blocks a reply, or changes
  model behavior.
- Passive logs and metrics expose only fixed success/error counters and never
  identifiers, names, text, archive paths, or file contents.
- Existing group profiles, recent context, style SQLite databases, and unrelated
  worktree files remain untouched.

## Configuration

- `CHAT_ARCHIVE_ENABLED=false`
- `CHAT_ARCHIVE_FORMAT=jsonl` with allowed values `jsonl|txt|both`
- `CHAT_ARCHIVE_ROOT=<private local archive root>`
- `CHAT_ARCHIVE_MAX_TEXT_CHARS=12000`

## Acceptance criteria

- Pure module tests cover configuration, JSONL/TXT rendering, escaping, monthly
  isolation, group isolation, permissions, append behavior, bounds, link/path
  rejection, malformed inputs, and write failure.
- Runtime tests prove allowed inbound messages archive once after deduplication,
  duplicate/disallowed/self-echo events do not archive, successful outbound
  replies archive once, and failed/suppressed sends do not archive.
- No archive content appears in ordinary logs, metrics, admin state, prompts, or
  task/research records.
- Python compilation, focused tests, full tests, privacy scans, and diff checks
  pass.
- Local JSONL mode is enabled, the service is restarted, and one synthetic
  offline smoke record or the next real message can create a private monthly
  file without exposing its content.
