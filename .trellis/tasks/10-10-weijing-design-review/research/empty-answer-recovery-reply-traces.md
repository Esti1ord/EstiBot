# Empty-answer recovery and receive-to-send diagnostics

## Goal, evidence and scope

Repair the reported failed direct reply and make subsequent failures explainable
from a single local timeline. This directly improves reply reliability and
truthful conversational continuity. The incident's primary and fallback calls
both reported `empty_answer`, despite nonzero content lengths (91 and 147).
The native parser produces this cause only when content is whitespace-only and
there are no tool calls. No raw historic provider response survives, so provider
finish reason and the underlying cause of the whitespace cannot be established.
The runtime then incorrectly mapped that cause to `direct_naturalness_failed`.

The baseline is the already deployed native, model-owned speak/silence and
recipient mechanism. This change preserves its search decisions, recipient
ownership, explicit silence and absence of a waiting action. Private replies and
proactive speech remain disabled. This is a bug fix plus local diagnostics,
not a participation or language-style experiment.

## Implementation

- Preserve known transport, empty-content, schema, budget and guard causes;
  unknown failures become a generic generation failure rather than a fabricated
  naturalness failure.
- Offer the first empty completion to the agent for one explicit format repair.
  Do not insert an empty assistant turn. Preserve successful tool observations
  and the ability to choose silence. If the repaired primary still fails, the
  configured approved fallback receives the repaired session. On the final
  allowed round, use fallback directly because no repair round remains.
- Charge failed output usage to the existing aggregate token budget; retain the
  total time, token and round bounds. Successful normal replies add no requests.
- Keep a successfully sent platform failure notice in recent context, labeled
  as failed generation rather than an ordinary answer. In the chronological
  renderer, the platform note follows its assistant message and shares the
  same eviction key. This does not claim earlier answers lacked evidence.
- Add a separate `reply_trace.Store`. Each allowed group has rolling JSONL,
  associated by the existing interaction hash. Record ingress, input/quote
  resolution, routing, queue/coalescing, actual model session, model attempts,
  provider diagnostics, tool arguments/results, participation and resolved
  recipients, guards, editorial inputs/results, outbound content, send response,
  completion status and durations. Coalesced messages point to their successor;
  rejected queues and silent turns have explicit terminal records.
- Add authenticated manual admin timeline endpoints and a Chinese labeled
  management-page viewer. Trace content uses DOM `textContent`; automatic state
  refresh fetches configuration/counts only, never the full timeline.

## Local-data and resource boundaries

The trace switch defaults off in `.env.example` and shared pytest configuration.
The user explicitly authorized local chain records; this deployment enables the
switch. Trace content is isolated from passive stats/journal/metrics and from
other groups. Hidden reasoning is removed recursively; only its character count
may appear. Credentials, headers and cookies are excluded/redacted. Files use
0600 permissions, reject symlinks/nonregular files/hardlinks, and read with
`O_NOFOLLOW`. Per-group retention is 8 MiB plus three backups, with bounded record
and collection sizes and explicit truncation/incomplete-retention indicators.
Writes fail open and count errors. This is append logging without per-event
fsync, so abrupt process/power loss can lose the most recent buffered data.

A recalled group message clears that group's trace files. A group trace epoch
also suppresses later writes by already-running turns containing the old
context. Other groups are unaffected. Retention is intended for recent local
troubleshooting, not permanent archival or hidden-reasoning collection.

## Validation

All fixtures are invented. No QQ test messages or real chat replay were sent.

```sh
./venv/bin/python -m pytest -q tests/test_reply_trace.py tests/test_answer_agent.py tests/test_reply_actions.py tests/test_direct_reply_inflight.py tests/test_admin_routes.py tests/test_reply_compression.py tests/test_direct_answer_preservation.py tests/test_shared_messages_runtime.py tests/test_shared_message_improvements.py tests/test_search_answer_provenance.py tests/test_onebot_reverse_ws_runtime.py tests/test_reply_queue_module.py tests/test_runtime_stats_module.py tests/test_transcript_prompt.py tests/test_naturalness_guard_module.py
./venv/bin/python -m py_compile qq_hermes_bridge/reply_trace.py qq_hermes_bridge/answer_agent.py qq_hermes_bridge/native_chat.py qq_hermes_bridge/runtime.py qq_hermes_bridge/admin_view.py qq_hermes_bridge/transcript_prompt.py
node --check /tmp/esti-reply-trace-admin.js
git diff --check
```

Results: 354 tests passed; the only warning is an existing Starlette test-client
deprecation. Coverage includes one-time repair success and silence, repeated
empty termination, token budget, unchanged tool observations, repaired fallback,
final-round fallback, true failure reasons, transcript failure notes, full mocked
receive-to-send timelines, tool/editor/send failures, coalescing and rejection,
rotation/isolation/redaction, failed storage, recall/in-flight invalidation and
authenticated/manual admin access.

Two official-provider probes injected a synthetic initial empty completion,
then made one real request each with only invented messages. Both selected the
expected speak/silence action in the second agent round, produced complete trace
timelines, made no retrieval calls and recorded no hidden reasoning. Durations
were 0.914 and 0.551 seconds. This verifies repair compatibility, not a measured
production failure-recovery rate.

A temporary local benchmark wrote 120 records containing 33,600 characters of
invented context, including rotation. Mean/p95/max were 3.290/3.597/4.332 ms per
record. Normal tracing adds no model calls; these measurements suggest local
logging overhead is small compared with generation. Disk contention and longer
sessions can increase it, so production timings remain useful.

## Deployment and rollback

Source baseline: `df8b33e5e2967270d0ec915986db136e4b9c672a`, with existing user
work retained. No blanket staging or new commit was performed. The pre-change
working-file snapshot is `/tmp/esti-empty-trace-before-q_v_0j5l`; the isolated
review patch is `/tmp/esti-empty-trace-review.patch`. Restore only this change's
hunks when rolling back, preserving later edits. `REPLY_TRACE_ENABLED=false`
disables new recording without changing model behavior. Keep or explicitly clear
existing trace files as appropriate. Restart only `qq-bot.service` for code or
switch changes; NapCat login requires no change.

Deployment verification: only `qq-bot.service` was restarted after confirming
no queued or active replies. The service is active and healthy; OneBot is
connected and online with no pending calls or event errors. NapCat start time
is unchanged. Native actions and tracing are enabled; private replies and
proactive speech are disabled. The management page and trace-list endpoint
returned HTTP 200 with zero writer errors. No new messages had arrived at the
verification point, so production trace count was zero; the full timeline was
verified with mocked runtime fixtures and invented provider probes. The local
operational summary is `/tmp/esti-empty-trace-deployment.json`.
The new feature cannot reconstruct the reported incident's missing provider
response. Future naturally occurring failures should be checked against their
trace before adding any further retry or prompt variable. Do not relax delivery
ownership or suppress explicit silence to mask provider failures.
