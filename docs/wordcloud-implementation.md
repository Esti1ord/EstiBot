# Local group word-cloud implementation

Date: 2026-11-18. Baseline design: `2074b30`.

The user's final direction was a simple implementation, direct deployment after
verification, and model-tool invocation only. This implements one feature; no
participation, proactive-speech, history-consent or model-routing changes.

## Implemented flow

A normal addressed request exposes `action_tools.wordcloud` when
`WORDCLOUD_ENABLED=true`. Its optional `period` is `today`, `yesterday` or
`last_7_days`; default today. Runtime binds the current group/requester, and
`execute_group_action_tool` submits `kind='wordcloud'` to existing `FUN_JOBS`.
The background owner sends an acknowledgement, reads the same-group history
index, segments/counts locally, renders PNG bytes and uses the normal guarded
image send with confirmed-output receipts. The model may finish after an actual
visible acknowledgement/result. Admission alone never counts as delivery.

- `history_query.HistoryTools.wordcloud_snapshot` reads full stored eligible
  text, without the report's160-message/300-character sampling.
- `group_wordcloud.py` contains date selection, cleanup, a dedicated default
  jieba tokenizer, exact occurrence counts and Pillow/wordcloud rendering.
- Same-group incoming text only; exclude bot output, the requesting message,
  blocked senders, commands, recalled/deleted/excluded turns and rich shares.
  Forward/card outer text is not reliably separable in existing archives, so
  v1 skips those records rather than counting forwarded authors as group members.
- The local PNG shows up to100 terms, top-five counts, included message/member
  counts, date range/cutoff, and visible partial coverage when applicable.
- Existing two-job/two-thread capacity, group/kind single flight, cancellation,
  source guards and uncertain-delivery behavior are reused. No extra cooldown.
  Source/block changes suppress the old image. No new waiting queue.
- No LLM/provider call in the job, drawing quota, separate persistent storage,
  personal scope, schedule or slash-command entrypoint.

## Deliberate simplifications from the design

One small module replaces the planned separate report/stopword-resource layers;
the short grammatical stopword set stays with the tokenizer. Layout is1000×930
with existing Noto CJK fonts. Use one fixed layout seed, no dynamic group
dictionaries, weighting modes, permission layer or new caching machinery.

Snapshot scan reuses20,000-row/four-second report limits after index sync, with
four million accumulated characters; the final complete message may exceed the
character threshold. Interrupted/incomplete scans retain honest partial results.
Existing archive completeness remains the upper bound; word clouds do not fetch
missing platform history. Reader/render waits are20/15 seconds under the existing
120-second background lifetime. These are CPU/data bounds, unrelated to remote
drawing timeouts.

## Dependencies and attribution

Main-venv requirements: `jieba==0.42.1`, `wordcloud==1.9.6`, pinned in
`deploy/wordcloud/requirements.txt`; reuse existing Pillow and NumPy.
Reference: `he0119/nonebot-plugin-wordcloud` at
`7654455248e679ccc2fdff9688955b3c05fe7fc0`. This is an independent implementation
using the same public libraries; no upstream source/assets were copied. Exact
frequencies replace the reference's default keyword/TF-IDF weighting.

## Validation

All fixtures use invented temporary groups/messages, mocked provider/send I/O,
and a local synthetic sample image. No real QQ test message is sent.

Command (main venv; project's SQLite preload):

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" venv/bin/python -m pytest -q \
  tests/test_group_wordcloud.py tests/test_action_tools.py tests/test_fun_commands.py \
  tests/test_fun_runtime.py tests/test_history_query.py tests/test_pjsk_stickers.py \
  tests/test_draw_command.py tests/test_text_sending.py tests/test_group_moderation.py \
  tests/test_blocking_work.py
```

Local measurement: cold sample render1.200s, PNG120,992 bytes;2.2million invented
characters segmented/counts in3.622s (600,000 kept tokens). Chinese/English glyphs,
frequency prominence, exact counts and partial footer were visually inspected.
These are local CPU measurements, not end-to-end live response guarantees.

Regression result: **1007 passed in212.24s**. After the final metadata-label
filter/footer adjustment, focused word-cloud/action-tool verification: **41 passed
in7.74s**. Named-module `py_compile` and scoped `git diff --cached --check` passed.
Deployment results are recorded below after activation.

## Deployment / rollback

Commit only this feature's files/hunks. Preserve unrelated watchdog/worktree
changes. Back up the private `.env`, set `WORDCLOUD_ENABLED=true`, wait for chat,
draw, voice, local jobs and OneBot calls to be idle, then restart only `qq-bot`.
Verify health, online heartbeat and `fun_commands.wordcloud_enabled/tools`.
Rollback uses `WORDCLOUD_ENABLED=false` and a qq-bot restart; no history migration
or cache cleanup is needed. Natural live usage remains the delivery validation.


## Activated deployment

Implementation/rollback code point: **`b217f8b`**. On2026-11-18, the private
configuration was backed up with0600 permissions; `WORDCLOUD_ENABLED=true` was
enabled. The immediate pre-restart gate showed chat/drawing/voice/fun jobs and
OneBot calls idle. Only `qq-bot` was restarted; NapCat remained running.

Post-restart checks passed: service active, `/health` HTTP200, connection online
and confirmed, heartbeat fresh, wordcloud enabled and present in the runtime
feature-tool list, fun command list empty, no pending chat/fun work. The current
service invocation had no error-priority/ERROR/CRITICAL/traceback journal records.
Actual QQ image delivery awaits a natural user request; no unsolicited test
message was posted. Example usage: address the bot and ask for today's word
cloud, yesterday's word cloud or the last seven dates' word cloud.


## Display simplification (2026-11-18)

Following the first user trial, the user requested only the word-cloud content
inside the image. The renderer now directly encodes `WordCloud.to_image()`:
904×510, without a surrounding poster, heading, date, counts, top-five list or
footer. This supersedes the annotated-poster layout described above. Counting,
period selection, tool invocation and source ownership remain unchanged.
