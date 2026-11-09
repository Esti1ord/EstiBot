# Explicit daily report and sticker commands

## 1. Scope / Trigger

Changes to manual daily reports and their command/send integration. The original
meme workshop was removed at the user's request; `/表情` and `/meme` are not commands.

`fun_commands` owns outer-message parsing, a typed safe input notice, bounded
background jobs and real-thread work. `daily_report` owns date/prompt/validated
model prose/poster rendering. `fun_render` owns CPU typography. Runtime only
connects existing group, archive, model, source-lifetime and confirmed-send owners.

## 2. Signatures

- `parse_event(event) -> (kind, content) | None` recognizes outer commands.
- `Jobs.submit(event, kind, content, epoch, run, failed) -> str` returns accepted,
  busy, duplicate, cooldown or unavailable.
- `HistoryTools.daily_snapshot(day, cutoff=...) -> dict` returns count, members,
  peak, samples, partial and cutoff; samples carry local IDs, names and text.
- `normalize(raw, snapshot) -> dict` validates model proposals.
- `daily_report.render(snapshot, report) -> bytes` renders a PNG poster.

## 3. Contracts

Reports are opt-in via `FUN_COMMAND_GROUPS`; daily model use is separately
off by default via `FUN_DAILY_MODEL_ENABLED`. Never enable private/proactive
speech, scheduled reports, unrelated groups, tool loops or additional models.

`HistoryTools.daily_snapshot(day, cutoff=...)` uses the same synchronized group
index, secret filter, current memory exclusions and recall overlay as historical
queries. Scan at most 20,000 rows / four seconds after synchronization, preserve
partial results, count actual eligible inbound records and unique account IDs,
then uniformly select up to 160 chronological samples of at most 300 chars.
Never derive statistics from the model or label local coverage as complete QQ
history. Samples expose names but no QQ IDs. Model quotes must be continuous
verbatim substrings of eligible non-forward/non-quote samples; derive attribution
from the source. Unknown topic references are discarded; malformed output yields
an honest statistics-only report. A valid source ID does not prove a model's
paraphrase is semantically correct: retain the normal model-summary limitation.

Source guards use `source_lifetime.watch` and `file_watch`; recall invalidates
active jobs. Recheck group, epoch and guards *inside* the existing send lock after
rate-limit waits. The shared file guard permits append but blocks unlink, replace,
truncate and same-size rewrites; offline source deletion must follow the existing
stop-service procedure. No report cache or retained old source snapshot.

Only daily and sticker jobs are admitted, one per group and kind; two jobs/two
actual threads globally, without queues. Accepted reports have a 120-second
group cooldown; sticker preview/generation has a five-second per-user cooldown.
Retired meme jobs remain unavailable. The last-admission map is capped at 1024. Dedupe
received IDs for ten minutes, bounded 1024 entries. Keep real thread capacity held
after timeout/cancellation. Shutdown cancels send work; recall invalidates the
group. No automatic resend after unknown delivery, and success requires a receipt.

## 4. Validation & Error Matrix

| Condition | Behavior |
|---|---|
| Group not enabled | Fixed notice; no history/model work |
| Removed meme command/kind | No command action or background job |
| Model switch off | No provider call; explicitly local statistics |
| No eligible daily records | Honest notice; release report cooldown |
| Model failure/malformed output | Statistics poster; no invented quote |
| Busy/cooldown | Quoted notice; no queued work |
| Recall or source change before send | Suppress old result |
| Unknown delivery/missing receipt | No automatic resend |

## 5. Good / Base / Bad Cases

Good: same-group samples produce a sourced report and a confirmed poster send.
Base: missing model support produces visibly labelled local statistics.
Bad: inventing statistics, attributing forwarded text to the sharer, or re-enabling
retired meme commands through a generic job kind.

## 6. Tests Required

Tests: `test_fun_commands.py`, `test_fun_runtime.py`, history query, command
routing, draw/speak and usage regressions. Use invented archive roots, mocked
models/transports/sends; never import live rollout settings into test scenarios.

## 7. Wrong vs Correct

Wrong: accept the model's author/quote fields and retry an uncertain send.
Correct: match continuous quote text to a valid source, derive author/time from
that source, check leases inside the send lock, and require a confirmed receipt.

## PJSK sticker addition

The user approved exactly `/贴纸` (help and numbered names), `/贴纸 01` (blank
preview), and `/贴纸 01 text` (caption). No `/模板`, `/表情` or `/meme` alias.
`pjsk_stickers.parse(content) -> (id, text) | None` validates a fixed manifest ID,
80 codepoints and four explicit lines, preserving internal whitespace/newlines.
`render(id, text='') -> bytes` composes only pinned local assets, never URLs or
user paths. `STICKER_COMMAND_GROUPS` is a separate default-empty group allowlist.

Thirteen append-only numeric IDs map to upstream Miku templates. Font coverage
comes from the checked-in cmap ranges; use original YurukaStd then the Chinese
font, reject missing glyphs instead of drawing tofu. Validate asset hashes,
retain upstream notices, and keep original font bytes/metadata unchanged.
Render at 3x 296x256 on CPU; measure actual glyph ink, outline and rotation before
placement. Prefer fewer lines, retain user breaks, do not exceed four layout
lines, and reject overflow below nominal 18px. No text is silently truncated.
Fonts and glyph lookups have bounded caches; outputs are memory-only PNGs.

The shared owner retains real thread capacity after cancellation/timeouts;
per-group sticker singleflight and per-user cooldown do not replace daily limits.
Help/invalid input never starts work. Replies use quoted command messages and
check group/epoch after rate-limit waits. Receipt loss never triggers resend.
Tests in `test_pjsk_stickers.py` exercise all assets, parsing, font fallback,
overflow, preview/help/generation, default-off/group scope, obsolete aliases,
per-user cooldown, concurrency, recall/disable-at-send and uncertain receipts.
