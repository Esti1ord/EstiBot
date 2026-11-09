# Explicit group fun commands

## 1. Scope / Trigger

Changes to manual daily reports, local memes or their command/send integration.

`fun_commands` owns outer-message parsing, a typed safe input notice, bounded
background jobs and real-thread work. `daily_report` owns date/prompt/validated
model prose/poster rendering; `meme_workshop` owns original local templates and
binary acquisition. `fun_render` shares CPU typography. Runtime only connects
existing group, archive, model, quote, source-lifetime and confirmed-send owners.

## 2. Signatures

- `parse_event(event) -> (kind, content) | None` recognizes outer commands.
- `Jobs.submit(event, kind, content, epoch, run, failed) -> str` returns accepted,
  busy, duplicate, cooldown or unavailable.
- `HistoryTools.daily_snapshot(day, cutoff=...) -> dict` returns count, members,
  peak, samples, partial and cutoff; samples carry local IDs, names and text.
- `normalize(raw, snapshot) -> dict` validates model proposals.
- `render(name, text, raw=None) -> (bytes, extension)` renders local memes.

## 3. Contracts

Both features are opt-in via `FUN_COMMAND_GROUPS`; daily model use is separately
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

Meme operands come from received attached images, strictly same-group quotes or
numeric QQ avatars. Resolve only opaque image IDs; never use `get_image` local
paths/base64. Binary GET reuses `page_fetch` URL validation, public DNS checks and
pinned HTTP transport. No redirects, credentials or compressed downloads; cap
8 MiB, 12-second download, 16M decoded pixels. Decode first frame, apply EXIF
orientation, strip metadata and locally render bounded PNG/GIF. No remote asset
packs, executable templates or external model calls for memes.

One active job per group and feature; two jobs/two actual threads globally,
without queues. Accepted report and meme cooldowns are 120 / 5 seconds. Dedupe
received IDs for ten minutes, bounded 1024 entries. Keep real thread capacity held
after timeout/cancellation. Shutdown cancels send work; recall invalidates the
group. No automatic resend after unknown delivery, and success requires a receipt.

## 4. Validation & Error Matrix

| Condition | Behavior |
|---|---|
| Group not enabled | Fixed notice; no history/model/image work |
| Model switch off | No provider call; explicitly local statistics |
| No eligible daily records | Honest notice; release report cooldown |
| Model failure/malformed output | Statistics poster; no invented quote |
| Busy/cooldown | Quoted notice; no queued work |
| Recall or source change before send | Suppress old result |
| Cross-group/private quoted message | Reject quote |
| Unsafe address, redirect, decode/size failure | Fixed input notice or bounded failure |
| Unknown delivery/missing receipt | No automatic resend |

## 5. Good / Base / Bad Cases

Good: same-group samples produce a sourced report and a confirmed poster send.
Base: missing model support produces visibly labelled local statistics.
Bad: inventing statistics, attributing forwarded text to the sharer, or fetching
a quoted private message based only on a global message ID.

## 6. Tests Required

Tests: `test_fun_commands.py`, `test_fun_runtime.py`, history query, command
routing, draw/speak and usage regressions. Use invented archive roots, mocked
models/transports/sends; never import live rollout settings into test scenarios.

## 7. Wrong vs Correct

Wrong: accept the model's author/quote fields and retry an uncertain send.
Correct: match continuous quote text to a valid source, derive author/time from
that source, check leases inside the send lock, and require a confirmed receipt.
