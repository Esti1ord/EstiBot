# Group word-cloud adaptation for QQ Hermes

> Implementation note (2026-11-18): shipped as the simplified tool-only
> implementation described in [wordcloud-implementation.md](wordcloud-implementation.md).
> That implementation record and the executable group-fun spec supersede planned
> filenames, image dimensions and optional metadata below. No command was added.


Status: design ready for implementation; no runtime changes or deployment in this phase.
Date: 2026-11-18. Local baseline: `bc2d702`.

## 1. Reference and selected approach

Reference: [he0119/nonebot-plugin-wordcloud](https://github.com/he0119/nonebot-plugin-wordcloud),
inspected at commit [`7654455248e679ccc2fdff9688955b3c05fe7fc0`](https://github.com/he0119/nonebot-plugin-wordcloud/tree/7654455248e679ccc2fdff9688955b3c05fe7fc0).
Relevant upstream modules are `analyzer.py` and `data_source.py`; source is MIT,
Copyright (c) 2022 hemengyang.

Reuse the design of message cleanup → Chinese analysis → weighted words → local
PNG rendering. Integrate it into the existing Hermes-independent runtime rather
than loading NoneBot and its persistence/permission/scheduler dependencies.
If implementation copies or adapts upstream source, include its MIT notice in
`THIRD_PARTY_NOTICES.md`; do not copy bundled assets without checking their own
licenses. Direct dependencies `wordcloud` and `jieba` are also MIT licensed.

The main bot environment currently has Pillow, NumPy and a Noto Sans CJK font,
but does **not** have `jieba` or `wordcloud`. The voice deployment's jieba package
is in a different environment and does not satisfy this dependency. Pin compatible
versions for the main Python 3.13 environment during implementation; do not assume
that an old minimum version has a usable wheel for this interpreter.

The first implementation uses **raw token frequency**, not the upstream default
jieba TF-IDF keyword weights. A word appearing 20 times receives count 20. This
matches the intended question, “what did this group say most often?” Keyword
importance can be a later explicitly labelled mode, not a hidden weighting change.

## 2. First-release behavior

| Item | Decision |
| --- | --- |
| Entry | A main-model `wordcloud` action tool, selected from a direct user request |
| Periods | Today, yesterday, last seven calendar dates including today |
| Scope | Current group only; ordinary permitted members may request it |
| Default | Today |
| Schedule | On demand; no daily push or unsolicited speech |
| Output | One locally rendered PNG, with period, coverage label and exact top-word counts |
| Rendering | CPU/Pillow/wordcloud; no language-model or image-generation API inside the job |
| Cost/quota | No drawing API call and no consumption of the five-image drawing allowance |
| Invocation | Existing mention/name/addressee admission; no additional slash entrypoint |
| Later features | Personal scope, arbitrary dates/ranges, optional keyword weighting, user-supplied masks |

Example requests:

- `@esti 看看今天的群聊词云`
- `@esti 生成昨天的词云`
- `@esti 最近七天大家都在聊哪些词，做成词云`

The language model only chooses the tool and period. It does not select messages,
invent words/counts, rewrite the corpus or produce the image. Normal answering
inference may still be needed to recognize the request; this is not an independent
command usable when every chat model is unavailable.

## 3. Tool and delivery contract

Proposed schema:

```json
{
  "type": "function",
  "function": {
    "name": "wordcloud",
    "description": "用户明确想看当前群的词云或常用词统计图时使用。后台按本群已保存的文字记录统计并发送图片；不调用文生图。",
    "parameters": {
      "type": "object",
      "properties": {
        "period": {
          "type": "string",
          "enum": ["today", "yesterday", "last_7_days"],
          "description": "默认today；last_7_days指包含今天在内的最近七个自然日。"
        }
      },
      "additionalProperties": false
    }
  }
}
```

No group/user ID, filesystem path, SQL, arbitrary code, URL, prompt or font path is
accepted from the model. Bind group, requester, epoch and request time to the real
event. Expose it only in the main action loop; a subagent may not send the image.

Use existing `action_tools.Outputs` idempotency and `ExternalReceipt`. Submission
returns the existing `accepted|busy|duplicate|unavailable` statuses. On acceptance,
the job sends a short acknowledgement such as `正在整理今天的词云。` using the
existing confirmed-send owner, then produces the image asynchronously. A confirmed
acknowledgement can satisfy the reply obligation; `accepted` alone cannot. After
confirmed visible output the main model may use `finish_reply` without extra prose.

Example image label: `今日群聊词云 · 仅统计本群已保存的文字记录`.
Do not promise a fixed completion time before measuring it.

```mermaid
flowchart LR
    U[Group user request] --> A[Existing reply admission and main model]
    A --> T[wordcloud tool]
    T --> J[Existing background job owner]
    J --> H[Current-group indexed history]
    H --> F[Own-text filtering and token counts]
    F --> R[Local PNG renderer]
    R --> G[Recheck source and requester access]
    G --> S[Existing confirmed image send]
```

## 4. Time windows and data source

Freeze the request cutoff once at admission. Use `Asia/Shanghai` everywhere:

- Today: today's 00:00 up to the captured cutoff.
- Yesterday: yesterday's 00:00 up to today's 00:00.
- Last seven days: 00:00 six dates before today up to the captured cutoff.

For example, at a synthetic November 18, 12:00 request, last seven days means
November 12, 00:00 through November 18, 12:00. It does not mean seven completed
dates excluding today or a rolling 168-hour window. Images should print the exact
range so the meaning is visible.

Reuse `history_query.HistoryIndex` and its synchronized per-group archive index.
Add a dedicated `HistoryTools.wordcloud_snapshot(start, end, *, cutoff,
excluded_accounts=...)` reader. Keep source paths and identifiers internal.

**Do not use `daily_snapshot()['samples']`.** The existing daily report keeps at
most 160 samples and truncates each to 300 characters; counting those would be
sample statistics, not corpus word frequencies.

**Do not count `HistoryTools._text()` without projection.** It can prefer expanded
shared/forward text. That would mix other conversations and quoted authors into
this group's own-word statistics.

The snapshot returns eligible own-text entries, actual included message count,
unique included sender count, source range, total accepted text characters,
coverage/partial flags and aggregate filter counts. It does not need raw sender
names for presentation. The current request itself is excluded by message ID, so
asking for a word cloud does not add “词云” to that request's statistics.

Initial reader bounds reuse the report reader's 20,000 scanned-row / four-second
post-sync limits, with a two-million-character corpus fuse. The outer index/read
job retains the existing 20-second wait bound. These are resource boundaries,
not completeness claims. Read in chronological order and mark partial coverage
when a boundary is hit; record the actual reached timestamp. Do not extrapolate
counts to the whole requested interval. Empty or unavailable data is distinct
from an available but partial result.

## 5. Which text contributes

| Source | Treatment |
| --- | --- |
| Inbound human text | Include after ordinary source/access checks |
| Bot outbound messages and self echoes | Exclude; prevents the bot's own vocabulary dominating |
| Ordinary replies | Include the sender's own text; exclude reply metadata and any expanded quoted body |
| Text with image/voice/video/at segments | Keep recoverable own text; remove typed transport placeholders |
| Platform mentions | Do not turn mention IDs or roster names into words |
| Textual nicknames typed by a person | Count as ordinary text, if segmentation retains them |
| Forward nodes, rich cards and expanded shared messages | Exclude in v1 when own outer text cannot be separated reliably |
| OCR, voice transcripts, model summaries and memory cards | Exclude; they are not this corpus's original typed words |
| Recalled/deleted/excluded source turns | Exclude through existing history eligibility and recall overlay |
| Currently blocked senders | Exclude from this group's snapshot without modifying stored history |
| Exact bot commands / slash-command messages | Exclude; reuse current matchers for restored non-slash commands |
| URLs, CQ transport tokens, emoji and pure numbers | Exclude from token statistics |
| Different message IDs containing repeated text | Count each; do not silently apply anti-spam deduplication |
| Duplicate storage for the same message | Count once through the existing archive/index identity |

For ordinary non-rich messages, use a complete `details.text` if available,
otherwise the original row text. Never substitute the expanded `shared.text`.
Check segment types/nodes first. Remove known placeholders only where the record's
segment metadata supports that interpretation; a user's literal bracketed text
must not be blindly deleted. A JSON/XML/forward message that cannot be separated
reliably is skipped as a whole in v1, including an accompanying outer comment.
This limitation is preferable to pretending the storage retained raw segments
that it does not currently retain. No archive schema migration is required.

Run the existing authentication-secret filter before contributing text. It remains
a credential boundary, not a topic/censorship filter. Do not introduce topic-word
vetoes or an AI content-review request for the cloud.

Source truncation or unknown legacy completeness must not become a claim that
all original text was read. Keep corpus clipping and index incompleteness in
`partial`; ordinary intentional filters remain separate counters.

## 6. Chinese analysis and weighting

A new `wordcloud_report.py` owns cleanup, period validation, segmentation, counts
and rendering. Use a dedicated `jieba.Tokenizer` rather than changing jieba's
process-global dictionary. Initialize it in the bounded worker, not on the event
loop. If group-specific dictionaries are added later, isolate their tokenizers
and dictionary caches by group; global `jieba.load_userdict()` must not leak
one group's names/terms into another group's configuration.

Pipeline:

1. Normalize Unicode width and whitespace; remove URLs and known transport content.
2. Tokenize each message independently, preserving a message boundary so adjacent
   messages cannot accidentally create a compound word.
3. Case-fold Latin tokens for counting; retain a deterministic readable spelling.
4. Remove pure punctuation/numbers and a small checked-in stopword list.
5. Keep tokens of at least two characters, including mixed identifiers such as
   `GPT` or `GPT6`; do not discard all English tokens or merge semantic synonyms.
6. Accumulate exact occurrence counts with `Counter`.
7. Sort by descending count, then a stable lexical tie-breaker; show up to 100.

Start with a small reviewed stopword list of grammatical words. Do not arbitrarily
remove game names, people-mentioned nicknames, slang or laughter merely because
they are frequent; those can be the actual group vocabulary. A single surviving
word is enough to render: no minimum-message or minimum-frequency threshold.

Version 1 does not expose dictionary editing through chat or the model. A checked-in
local domain dictionary is sufficient if synthetic testing reveals a clear split
problem. Per-group custom dictionaries remain an additive later capability.

Pass frequencies directly to `WordCloud.generate_from_frequencies`, with
`collocations=False`, `repeat=False` and `relative_scaling=1.0`. Font sizes indicate
relative frequency, but layout constraints mean pixel area is not a mathematically
exact proportional chart. Print exact counts for the top five words separately.

## 7. Image layout and user-facing information

Initial layout: a 1200×900 PNG, with a light background and a legible limited
palette. Reuse `fun_render` for heading/footer typography and the installed Noto
Sans CJK font for both layout and word-cloud rendering.

- Header: `今日群聊词云`, `昨日群聊词云` or `近七天群聊词云`.
- Subtitle: exact local time range.
- Main area: up to 100 words; highest-frequency terms prominent, mostly horizontal.
- Lower strip: top five words with exact counts.
- Footer: included text-message count and sender count; `本群已保存记录`.
- If partial: a visible `部分记录` label and actual read coverage. Do not hide
  truncation only in a log.

Use a deterministic seed derived from the period and frequencies so identical
inputs produce a stable layout. Do not persist a second word-frequency database
or a persistent image cache in v1. Use in-memory PNG bytes and release them after
send/termination. This avoids an additional stale-data owner on recall/deletion.

Archive/context text accompanying the image records its purpose, interval and
aggregate count; it need not copy the word list back into conversational memory.
The output must not automatically enter the statistical corpus: outbound is
excluded. Existing `/stat` layout need not gain another line in this first release;
local admin state can expose availability and busy state alongside existing fun
jobs.

## 8. Background execution and invalidation

Extend existing `fun_commands.Jobs` with `kind='wordcloud'` and explicit dispatch.
Use its current two global jobs/two real worker slots and one active job per group
and kind. This shares bounded CPU capacity with reports/stickers while remaining
independent of the remote image-generation and voice queues.

Do not let `wordcloud` fall into the existing generic `else` branches that currently
mean either a daily report or sticker. Add explicit branches in admission,
enablement, processing and cooldown selection. Leave existing daily/sticker
cooldowns untouched. The new word-cloud job adds **no daily quota and no extra
post-completion cooldown**: active-job admission and existing request idempotency
are enough initially.

Use the existing 20-second history-read wait and an initial 15-second
segmentation/render wait. Benchmark warm/cold synthetic workloads before release.
These are independent of the draw refiner's 30-second model budget. On a thread
timeout, retain the real `BoundedWork` slot until the thread finishes, consume the
late exception/result, and prohibit late sends. No unbounded `to_thread` queue or
new per-request executor.

Reuse `source_lifetime.watch` for memory exclusions and `file_watch` for source
files. `FUN_JOBS.invalidate(group)` already participates in recall handling;
word-cloud jobs must use that same owner. Snapshot this group's blocked-account
set on the event loop, pass an immutable copy to the reader and require the same
set before sending. Do not iterate a mutable moderation store in the worker.

Before send, and again inside the existing send lock after any rate wait, check:
requester access/revision, feature/group access, source epoch, file/exclusion
guards and blocked-account snapshot. A source changed during generation discards
the old image. These guards cover generation and delivery; they do not promise
automatic retraction of an image already delivered to QQ before a later recall.

## 9. Failure behavior

| Condition | Result |
| --- | --- |
| No eligible text | `这个时间段暂时没有可用于词云的本群文字记录。` |
| Text exists but no useful tokens remain | `这些记录过滤后没有可展示的词，换个时间段试试。` |
| Partial eligible corpus | Render it with a visible partial label and actual counts |
| Job/worker capacity busy | Short busy receipt; do not create a waiting job |
| Missing dependency/font | Disable tool availability with an admin diagnostic; if invoked, return unavailable |
| Read/render timeout | Existing fixed production failure notice; no late image |
| Source recalled/access changed | Suppress stale delivery |
| Unknown image send result | Existing uncertainty notice; no blind resend or automatic rerender |

Do not fabricate filler words for an empty result. A future shape or personal-scope
request is outside the first schema; the main model can explain the available
periods instead of silently pretending to honor it.

## 10. Concrete implementation map

| File/area | Planned change |
| --- | --- |
| `qq_hermes_bridge/wordcloud_report.py` (new) | Period resolution, cleanup, token counting, typed result metadata, local PNG |
| `qq_hermes_bridge/history_query.py` | Dedicated bounded own-text word-cloud snapshot using existing synchronized index, exclusions and source observer |
| `qq_hermes_bridge/action_tools.py` | `wordcloud` schema and normal action-name membership |
| `qq_hermes_bridge/fun_commands.py` | Explicit wordcloud job kind and zero additional cooldown; retain existing global/thread limits |
| `qq_hermes_bridge/runtime.py` | Feature enablement, tool exposure, action submission, history/source guards, worker rendering and existing send owner |
| `qq_hermes_bridge/fun_render.py` | Reuse typography; expose a small font-path helper if needed by wordcloud |
| `resources/wordcloud/stopwords.txt` (new) | Small reviewed local stopword list |
| `.env.example` / runtime feature config | `WORDCLOUD_ENABLED=false` by default; all admitted groups share capability when enabled |
| `deploy/wordcloud/requirements.in` / lock (new) | Main-venv rendering dependencies pinned from verified installation |
| `tests/test_wordcloud_report.py` (new) | Token/count/period/render behavior on invented text |
| `tests/test_history_query.py` or focused sibling | Own text, rich exclusion, recall, deletion, blocked users, clipping/coverage |
| `tests/test_action_tools.py`, `test_fun_commands.py`, runtime tests | Selection, job/receipt semantics, source invalidation and thread lifetime |
| `.trellis/spec/backend/` | Wordcloud contract and action/fun/history integration updates at implementation |
| `THIRD_PARTY_NOTICES.md` | Reference/license notice for any source reuse |

No new background collector, SQL database, bot framework, model endpoint or
historical message recovery job is needed. Existing absence of archived data is
reported honestly rather than triggering a history fetch on wordcloud requests.

## 11. Staged implementation and acceptance

1. **Reader and counting:** implement the isolated snapshot and deterministic
   token counter; validate known frequencies, source ownership, time boundaries
   and current exclusions with invented archives.
2. **Renderer and dependencies:** pin/install the small main-venv dependency set,
   render a synthetic Chinese/Latin sample, visually inspect font coverage,
   clipping, one-word/no-word results and partial labels. Benchmark actual worker
   time and memory at the declared input bounds.
3. **Tool integration:** add the explicit job kind and host-bound tool, reuse
   acknowledgement, source invalidation, send receipts and finish semantics.
4. **Regression gate:** verify no draw API calls/quota use, no third-party
   transfers during the job, no unsolicited sends, no cross-group text or
   dictionary leakage, no failed/uncertain-send duplication, and no stale sends
   after cancellation/recall/blocking. Existing report, sticker and reply flows
   must retain their behavior.
5. **Rollout:** commit the implementation, record dependency versions, back up
   private configuration, enable the feature and restart only qq-bot while work
   is idle. Verify health and tool registration. Observe ordinary user requests;
   do not send unsolicited test pictures to real groups.

Primary release criteria are correct corpus/counts and a readable image. Do not
claim low latency before the local benchmark, or completeness beyond the actual
archive/index coverage. Rollback is `WORDCLOUD_ENABLED=false` plus restart; no
history migration or cleanup is necessary.
