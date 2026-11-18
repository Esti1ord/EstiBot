# Explicit daily report and sticker commands

> 2026-11-14: Group-chat command entrypoints are retired. See
> [Action Tools](./action-tools-guidelines.md) for the current model-selected
> interface and all-group confirmed-output completion; underlying owners remain.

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

Reports use `FUN_COMMAND_ALL_GROUPS` (default false) or `FUN_COMMAND_GROUPS`;
stickers independently use `STICKER_COMMAND_ALL_GROUPS` or their group list.
The user authorized both features in every group, including newly joined groups.
Daily model use is separately
off by default via `FUN_DAILY_MODEL_ENABLED`. Never enable private/proactive
speech, scheduled reports, tool loops or additional models.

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

The current interface is `/贴纸` (help and numbered characters), `/贴纸 01`
(character action sheet), `/贴纸 01 02` (blank action preview), and
`/贴纸 01 02 text` (caption). No `/模板`, `/表情` or `/meme` alias.
`pjsk_stickers.parse(content) -> Request | None` validates character/action IDs,
80 codepoints and four explicit lines, preserving internal whitespace/newlines.
`render_request(Request) -> bytes` composes only pinned local assets, never URLs
or user paths. Internal `render(asset_id, text='')` retains the same renderer.
`STICKER_COMMAND_GROUPS` is a separate default-empty scoped fallback when
`STICKER_COMMAND_ALL_GROUPS` is false.

359 append-only numeric IDs map to all 26 characters in the pinned upstream
catalog. Original Miku IDs 01–13, names and images remain unchanged. Font coverage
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

## Character and action selection

- Scope: browse all 26 characters / 359 templates through `/贴纸` only.
- Signatures: `help_text() -> str`, `characters() -> dict[int, list[dict]]`,
  `Request(character_id, action_id=None, caption='')`, `reply_label(Request)`.
  Missing content returns help; one ID requests an action contact sheet; two IDs
  preview; text after both IDs is the literal caption, including numeric text.
- Contract: public role IDs 01–26 and per-role action IDs are fixed in the
  manifest. Internal original Miku asset IDs remain intact, mapped to role01
  actions01–13. The user explicitly replaced the old single-ID syntax. Help
  lists all roles; one bounded image shows numbered actions, up to16 cells.
  Sheets use the same workers, cooldown, group gate and send guard as previews.
- Error matrix: unknown role/action or missing action before a caption -> fixed
  notice; no implicit action, fuzzy interpretation or legacy fallback. Pure help
  creates no job/cooldown. A valid sheet request produces only one image.
- Good/base/bad: good is `/贴纸 02` then `/贴纸 02 01 你好`; base is the help
  directory; bad is guessing that old `/贴纸 02 你好` means a Miku template.
- Tests: all asset hashes, transparent previews, caption placements, numbered
  sheets and action-to-asset mappings; bounded help, last valid/first invalid
  IDs, numeric captions, retired aliases and existing routing/send boundaries.
- Wrong: sort IDs anew when upstream changes or burst separate action previews.
  Correct: persist both IDs and generate one local numbered contact sheet.

## All-group rollout

- Scope/signature: `fun_group_enabled(kind, group_id) -> bool` is shared by
  admission and `fun_request_available`. Known feature all-group switches OR
  their explicit group lists; unknown kinds fail closed. Both switches default
  false in source and synthetic test environments.
- Contract: `submit_fun_command` still rejects private/invalid group events
  before any work. The final send additionally checks valid group admission,
  feature switch, recall epoch and source leases. Never enumerate the current
  group registry to approximate all-group mode; new groups work immediately.
- Status: `fun_commands.all_groups` and `sticker_all_groups` explicitly expose
  mode while the existing arrays retain fallback configuration.
- Error/cases: all-group true accepts an unregistered valid group; false plus
  empty list yields a fixed unavailable notice; private events do no work.
  Turning a feature off before send suppresses pending images.
- Validation: all-group/new-group routing, independent switches, private denial,
  recall/disable guards and existing per-group daily snapshot/model tests.
- Wrong: combine group histories or enable scheduled posting during expansion.
  Correct: retain the requesting group ID throughout snapshot, provider and send,
  with current job capacity, report cooldown and sticker user cooldown unchanged.

## Local word-cloud tool (2026-11-18)

`wordcloud(period='today'|'yesterday'|'last_7_days')` is model-selected only.
There is no `/wordcloud` or `/词云` command. `WORDCLOUD_ENABLED` defaults false
and enables the tool in all admitted groups; the runtime binds the source and
recipient group. No model/provider call, drawing quota or new queue inside the
job. It reuses `Jobs` with explicit `kind='wordcloud'`, zero extra cooldown,
existing group/kind single flight and two global job/real-thread slots.

`HistoryTools.wordcloud_snapshot(since, until, blocked=(), request_id='')` reads
full eligible inbound texts from the existing synchronized per-group index,
never `daily_snapshot.samples`. Bounds are inclusive/exclusive epoch timestamps
computed in Asia/Shanghai; the seven-date period includes today. The request,
current bot, blocked senders, excluded/deleted/recalled messages, slash commands
and rich shares are omitted. Rich records are skipped because original outer
text cannot always be separated from archive expansion. Typed transport markers
are removed only when their corresponding segment type exists. URLs, numbers,
punctuation and a small grammatical stopword list do not become words.

`group_wordcloud` owns width normalization, a local default jieba tokenizer,
exact Counter frequencies and in-memory PNG rendering. No learned dictionaries,
persistent corpus, image cache or new source database. Preserve repeated real
messages; case-fold English and require at least two characters per token.
Sorted counts and a fixed seed make layout deterministic. Following the user's
2026-11-18 display update, return only the904×510 word-cloud image (up to100
words). No title, dates, counts, footer, coverage notice or surrounding poster
canvas is drawn. Snapshot statistics/partial metadata remain internal. The
accompanying message contains only the selected date/date range (`snapshot.label`),
without a feature title, message counts or member counts.

Reuse the report scan fuse (20,000 rows/four seconds after index sync), plus
four million accumulated characters (the last complete message may exceed it).
Any truncation/index incompleteness/legacy missing full body marks `partial`;
never claim complete QQ history. Reader/render budgets are20/15 seconds under
the existing120-second job lifetime. Source/database/file guards, recall epoch
and the captured block set are checked before final sending. Empty words produce
one notice; accepted jobs acknowledge and send one image; unknown delivery is
never retried automatically. Existing daily/sticker behavior is unchanged.

Install `deploy/wordcloud/requirements.txt` into the main venv; use the existing
Noto CJK typography. Tests: `test_group_wordcloud.py` and `test_action_tools.py`
cover exact long/full-corpus frequencies, periods, source ownership/deletion,
filters, no external calls/quota, source changes before send, tool admission,
confirmed-output finish and absence of slash-command ingress. Rollback:
`WORDCLOUD_ENABLED=false` and restart qq-bot; no migration or data removal.
