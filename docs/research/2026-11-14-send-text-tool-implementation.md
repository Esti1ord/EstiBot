# Same-turn model-owned text delivery implementation

Date: 2026-11-14. Implementation baseline: `7b20ace`.
Approved design: [send-text tool design](2026-11-14-send-text-tool-design.md).
Status: implemented and deployed to the approved single-group pilot.

## Goal, hypothesis and scope

Separate sending from ending inside an already admitted request. A model can
send an independently useful response, continue work, then add one appropriate
message or finish without another summary. Ordinary final prose remains the
one-message default. This is a scoped reversible pilot, not proof that more
messages improve conversation. Ordinary proactive speech remains disabled.

The only new behavior variable is model-owned same-turn text continuation. The
existing model routes, memory/search tools, participation owners, role prompts,
media queues and genuine-mention obligation are retained. Explicit enrollment is
required in addition to the existing native/controller/action prerequisites.
The pilot enrolls the ordinary Esti test group; other groups remain unexposed.

## Implementation and ownership

- `text_sending.py` holds request-local confirmed receipts, two-text allowance,
  duplicate detection and terminal/uncertain state. It has no model or OneBot I/O.
- `answer_agent.py` exposes `send_text` after a valid plan and `finish_reply`
  after output or pending media work. Execution of finish still requires an
  actual visible receipt. Text controls are standalone, strictly parsed and
  charged to the existing tool budget. Final prose also uses the allowance.
- `runtime.py` shares the pre-existing delivery pipeline between immediate tool
  speech and final prose: normalization, consistency review where enabled,
  target rendering, send-time checks, rate limiting, quote rejection fallback,
  context/provenance and feedback. The large diff mostly moves that pipeline
  into one closure. It does not create an alternate transport implementation.
- The same deadline and model/tool/token ledger cover both messages. Explicit
  successful end_turn, second confirmed text and finish require no extra model
  completion. Later failure cannot replay already delivered text or append a
  misleading generic total-failure notice.
- `chat_arrivals.Reader` acknowledges only the bot's confirmed message IDs.
  A bounded pre-send context deferral presents fresh arrivals before a draft is
  committed. It can defer once per turn, preventing starvation in busy groups;
  later relevance remains model judgment. It never dequeues another request.
- Media jobs share a small receipt marker, not the answer's closure/state. A
  confirmed acknowledgement or actual result permits finish; mere acceptance
  does not. Existing media owners still send confirmations and results.

## Privacy, safety, observability and rollback

Tool targets use the existing group-local directory. No destination group,
raw account IDs or arbitrary send capability is exposed. Recall, source epochs,
permissions and rollout scope remain send-time checks after rate waiting.
If source invalidation occurs during transport, confirmed delivery remains counted
but the request cannot repopulate cleared context, feedback or the outbound
archive. A request-local ContextVar carries this check across the existing
transport owner and is reset in finally; unrelated sends keep their original
behavior. Unknown delivery stops continuation without a blind retry; only a definite
platform quote rejection permits the existing unquoted fallback.

Private traces record each send/receipt through existing owners, while aggregate
turn completion occurs once. Runtime statistics expose text-send status/count;
admin state exposes enabled status, selected-group enrollment and cap. No raw
history, prompts, credentials, private identifiers or evidence are reproduced
in this report. Synthetic tests stub QQ delivery. Live provider probes use only
invented messages, stub history and simulated sends; they send no QQ messages.

Rollback: set `TEXT_SEND_TOOL_ENABLED=false` and restart only the bot after active
jobs drain. Emptying `TEXT_SEND_TOOL_GROUP_IDS` also removes enrollment. The
original final-prose path remains available. Do not restart or relogin NapCat.
No database migration is required. Defaults in `.env.example` remain disabled.

## Verification

Initial extraction regression: 143 passed. Follow-on controller regression:
183 passed. Final feature suite: 38 passed. Final related regression: **543 passed**
in 59.99 seconds, including text, controller, reply actions, rate limiting,
compression, budget recovery, drawing and voice. Syntax compilation and
`git diff --check` passed. No project lint/type-check configuration is present.

The retained full-suite run before the final invalidation fix produced **7595
passed, 63 failed, 1 skipped** in 1038.58 seconds, exit 1. All source hashes still
matched its manifest at completion. Of the failures, 18 belong to the existing
frozen research inventory; all other 45 reproduced on unchanged baseline
`7b20ace` with the existing draw switch enabled. They include stale last-prompt
assertions affected by prior drawing hints, an old replay helper referring to a
removed endpoint function, and the SQLite WAL concurrency probe. They are not
reclassified as passing, skipped, or fixed by this feature. The final source
adds send-invalidation protection and six tests; the 543-case retained run is
its verification evidence, not a claim that the final tree passed all tests.

Artifacts: `/tmp/text-tool-full-verification-20261114/` and
`/tmp/text-tool-final-related-verification/` contain same-run manifests, JUnit,
logs and results. Baseline comparison is retained in
`/tmp/text-tool-baseline-compare.xml` and its `.log` sibling. These local files
are diagnostic evidence, not committed private runtime data.

Commands:

```sh
venv/bin/python scripts/verify-tests.py --output-dir /tmp/text-tool-full-verification-20261114
venv/bin/python scripts/probe-text-send-tool.py --live --phase primary --output /tmp/text-send-primary-smoke.json
venv/bin/python scripts/probe-text-send-tool.py --live --phase fallback --output /tmp/text-send-fallback-smoke.json
```

Both provider probes met the three structural checks: ordinary greeting and
clarification produce one message; the deliberately requested two-part lookup
produces two and uses the text tool. Primary durations were 5.932, 27.217 and
6.702 seconds; fallback durations were 3.058, 9.369 and 3.601 seconds. These are
single observations, not latency estimates.

Manual review of the synthetic output confirms the primary actually sent its
useful first answer before lookup. The fallback looked up first, then split the
answer; it also initially attempted parallel reads that the existing protocol
rejected. Its greeting invented a quiet-group description absent from the
invented input, and its device answer overstated performance certainty. Retain
these negative observations: the smoke demonstrates protocol execution, not
naturalness, factual quality, first-message latency improvement or production
reliability. No prompt retuning or repeated sampling was used to erase them.

## Deployment and follow-up gate

Implementation commit: `f7420ef`; pre-feature rollback baseline: `7b20ace`.
Unrelated workspace changes, including the previously deployed watchdog, were
preserved and excluded from this commit. The final related-run source manifest
still matched the deployed tree after the restart.

At 17:33:42 CST on 2026-11-14, restarted only `qq-bot.service` after confirming
reply, draw (including retained results), voice and command jobs were idle.
Changed only the two text-tool deployment keys. Health returned `ok`; systemd
was active/running; the subsequent real heartbeat confirmed connected and online
with no stale heartbeat or event errors. The two-minute startup journal had no
traceback or error lines. Admin state confirmed the two-text cap and enrollment
in the test group, with the other inspected persona group not enrolled. Private
messaging and ordinary proactive speech remained disabled. NapCat was not
restarted; no QQ test message was sent.

These checks establish deployment health and scope, not a naturally occurring
end-to-end tool invocation or human acceptance of conversational quality.

After rollout, inspect naturally occurring requests for useful first-content
latency, second-message frequency, extra calls/tokens, duplicate or uncertain
sends, stale continuation, attribution and independent queued requests. Human
review must decide whether the extra conversational acts fit the group. Do not
expand to other personas/groups or raise the two-message cap solely because
unit tests or model self-evaluation pass.
