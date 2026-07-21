# Local Group-chat Archive Design and Capacity Study

## Goal, hypothesis, and scope

The goal is a minimal, reliable local record of allowed group conversations for
later research and inspection. The hypothesis is that compact normalized records
provide sufficient conversational history at well below one gigabyte per half
year, while avoiding the privacy and storage cost of raw OneBot event capture.
The archive is independent of prompt context and all learning databases.

## Observed traffic and capacity model

Content-safe inbound statistics contain 104,091 allowed messages over 48 active
days, or 2,168.6 messages per active day. Projecting that rate over 182.625 days
gives approximately 396,041 messages.

A length-only sample of 170 existing bounded context records was rendered with
the proposed fields. Compact JSONL averaged 287.1 bytes per record and escaped
plain text averaged 179.0 bytes. The nominal six-month projections are 108.5 MiB
for JSONL, 67.6 MiB for TXT, and 176.1 MiB for both. A practical reserve uses a
rough two-times margin for long-tail messages and growth: 200–300 MiB JSONL,
120–200 MiB TXT, or 350–500 MiB for both.

These numbers exclude attachments and raw event JSON. Saving full OneBot
payloads or downloaded media would increase storage materially and is explicitly
outside this simple phase.

## Alternatives

- Raw event JSON: highest fidelity but stores transport details and media URLs,
  has unstable schema, and substantially increases privacy and storage cost.
- SQLite: convenient querying but conflicts with the aggregate-only learning
  database contract and adds migration/locking complexity.
- One monolithic file: simplest path but poor isolation, backup, and inspection.
- Monthly per-group files: selected because it gives simple append-only writes,
  bounded file sizes, easy format switching, and straightforward deletion or
  compression later.

The selected layout is exactly `<root>/<group_id>/<YYYY-MM>/messages.jsonl`
and/or `messages.txt`. It uses no group-name lookup and makes no group-info API
request. JSONL uses the approved typed fields; TXT uses the approved one-line
received/sent, numeric-group, sender, and escaped-text form.

## Implementation design

A focused archive module owns configuration validation, typed bounded records,
timestamp normalization, JSONL/TXT rendering, private directory/file checks, and
locked append. Runtime supplies already-validated group events and normalized
visible text. It invokes the module once after inbound deduplication and once
after successful outbound sends. Inbound events from the bot account are skipped
to avoid echo duplication.

The archive stores message content only inside its private files. It emits no
success log per message. Failures return fixed typed outcomes so runtime can
increment a bounded counter without exposing identifiers, content, or paths.

## Privacy, safety, observability, and rollback

Archive data is intentionally sensitive and local. Directories are private,
files are private regular single-link files, media URLs and bodies are excluded,
and writes reject unsafe targets. Tests use invented messages only. Rollback
disables the feature, removes runtime wiring and tracked module/tests, and leaves
private archive files in place unless the user explicitly requests deletion.

## Verification plan

- Unit tests for configuration, record bounds, renderers, permissions, path
  safety, monthly/group isolation, partial write handling, and concurrency.
- Runtime integration tests for deduplication, allowlist, self echoes, successful
  outbound, failed outbound, and disabled mode.
- Static scans ensure archive text cannot reach normal logs, runtime stats,
  admin summaries, prompt construction, or aggregate style databases.
- Compile, focused/full pytest, shell/diff checks, service restart, and a private
  deployment smoke check.

## Next gate

Implementation now includes the focused module, thin runtime wiring, tracked
configuration/documentation, and invented-data tests. Inbound storage occurs
once after deduplication and allowlist precheck while bot echoes are skipped;
outbound storage occurs only after the central send reports success. Failed and
duplicate-suppressed sends are absent. There is no backfill or reconstruction.

The module supports fail-closed `jsonl|txt|both`, the exact group/month layout,
bounded typed fields, media placeholders without transport data, compact JSONL,
escaped one-line TXT, process locking, complete bounded `O_APPEND` writes,
partial-write rollback, cross-format rollback, and private directory/file/link/
owner/mode enforcement. Runtime failures affect neither message handling nor
reply behavior and expose only a fixed content-free event plus aggregate
operational counters; no per-message success event or archive content is
exported through passive surfaces.

Independent audit then tightened four boundaries. Configuration now catches
home expansion and integer parsing failures, rejects oversized numeric strings,
and requires an exact absolute path in direct service configuration. Every
timestamp, including aware non-local clocks, is converted to operational local
time before ISO rendering and month selection; render validation parses the
timestamp and requires the routed month to match it. Existing-file append binds
lstat to fstat device/inode metadata, new files use exclusive creation, and all
cleanup/rollback operations verify the same inode before truncating or unlinking.
Finally, CQ codes embedded inside text segments use the same placeholder
sanitizer as string messages, so media data and URLs cannot survive inside a
nominal text segment.

Scoped validation passed Python compilation and 51 focused/relevant archive,
events, handlers, outbound, and documentation tests,
including configuration, rendering, bounds, hostile containers, permissions,
group/month isolation, unsafe paths, partial and second-format write rollback,
inode swap races, local-time month boundaries, embedded-CQ privacy and bounded
mixed segment inventories, concurrency,
inbound deduplication/allowlist/self-echo behavior, outbound success/failure/
suppression, disabled mode, and passive failure privacy. The final independent
audit is clean. Privacy/static scans found no archive integration in admin,
prompt, metrics, or style-learning owners, and no group-name or group-info API
dependency. Compilation, privacy, static, diff, and Trellis validation all pass.

The stable backend archive contract now lives in
`.trellis/spec/backend/chat-archive-guidelines.md` and is linked from the backend
checklist/index. It codifies the proven ownership, schema, layout, content,
filesystem, runtime, observability, verification, and rollback rules without
point-in-time evidence or private values.

The next gate is local JSONL enablement, one service restart, and one synthetic
private smoke record. Retention, compression, export, search, or research-dataset
tooling remain outside this phase and require separate authorization.

A subsequent full-suite run reported 2510 passes and 18 failures before the
public-documentation correction. One failure was owned by this task: README used
a deployment-specific home path in its archive-root example. The example is now
a generic absolute private path and explicitly states the absolute-path
requirement. The remaining 17 failures belong to concurrent locked-state and
artifact work in a separate research lane and were not modified by this task.

## Deployment, revision, and rollback record

Local JSONL mode is enabled through ignored deployment configuration. The
private archive root is mode `0700`. After one bridge restart, the service was
active and healthy with no archive startup error.

A synthetic temporary smoke operation stored exactly one JSONL record in the
expected monthly layout at mode `0600`, then removed the temporary smoke
artifact automatically. No historical conversation was reconstructed or
backfilled; persistent real archive files begin only with subsequent accepted
inbound messages and successful outbound sends.

The final relevant verification remains 51 passing archive, routing, send, and
documentation tests. After the owned public-documentation failure was fixed,
the known full-suite remainder is 17 unrelated concurrent research failures;
those files and artifacts remain untouched.

Implementation commit: `fccca3c`. The code rollback point is `fccca3c^`.
Deployment rollback sets `CHAT_ARCHIVE_ENABLED=false` and restarts the bridge.
Existing private archive files remain in place unless the user explicitly
authorizes their deletion.
