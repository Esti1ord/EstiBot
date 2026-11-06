# Per-group drawing, main-model tool and recent errors

## Goal and baseline

On 2026-11-06 the user requested recent-error review, independent drawing
scheduling per group, and `draw` as an answering-model tool. The user explicitly
confirmed: groups may generate concurrently, but each group has one active image
and no waiting slot. Baseline/rollback point: `8487c0f` (implementation `aaa028b`).

The intended improvements are removal of cross-group admission interference and
natural-language access to the existing image-generation capability. This is a
functional integration, not a visual-quality or conversational-style experiment.

## Recent error evidence

The frozen inspection window starts at the preceding deployment, 2026-11-06
14:18:40 CST, and ends at the inspected runtime tail, 17:16:10 CST. Sources are
content-free runtime statistics and the read-only model-usage ledger. Earlier
test-time send failures were excluded from this post-deployment window.

| Stage/outcome | Count | Evidence/interpretation |
| --- | ---: | --- |
| Prompt preparation calls | 30 successful | No observed failed refinement call in this window |
| Image generation | 21 successful / 30 calls | 70% observed success, not a reliability guarantee |
| Image timeout | 3 | Approximately 90 seconds, existing image deadline |
| Image transport error | 2 | One after HTTP 200 headers, one without a status |
| Image HTTP error | 1 | HTTP 400; request-specific cause cannot be recovered from content-free logs |
| Invalid returned image | 3 | HTTP 200; old logs collapse response-shape/Base64/pixel/size failures |
| Main text timeout | 8 | Approximately 15 seconds; existing backup path, not eight final reply failures |
| Main text HTTP 408 | 1 | One actual final reply failure; old restricted policy missed server-returned timeout |

Runtime logs also contain three failed web-search operations and two image-fetch
errors. These are tool/provider failures; the inspected evidence does not establish
a separate final-answer failure for each one. They are not explained away as image
queue failures. Image transport/deadline failures are not caused by the five-second
preparation budget. Neither invalid-image subcauses nor HTTP 400 bodies were
retained; do not claim a proven provider response format or recover private bodies.

## Implementation and decisions

- `GroupFlights` owns a `SingleFlight` per group. Admission reserves synchronously;
  same-group requests get busy-drop, while other groups run independently.
  Retained pixels/prompt, dedup IDs, expiry and bounded local preparation also
  belong to that group. Recall invalidates only its group; shutdown closes all.
  Idle owners may be removed after dedup expiry only when no work or pixels remain.
- The main native answer route exposes `DRAW_TOOL` through existing tool discovery
  when drawing and group access are enabled. Its only argument is a description;
  no group, recipient or route override. The description states useful generation
  scenarios and the asynchronous admission/delivery contract.
- `submit_draw_tool` validates current switch and source epoch, then submits to
  the same command owner. It immediately returns accepted/busy/duplicate/unavailable.
  Actual generation survives normal parent-answer completion under its existing
  owned task, five-second preparation, 90-second image deadline and 145-second fuse.
- Current source event and requester are preserved. Empty descriptions use the
  existing creative preparation. The normal worker sends acknowledgment, generated
  image and requester mention, then stores the confirmed prompt description.
- Command/tool calls share source-message dedup. A tool retry for the same message
  cannot create another paid image. No automatic generation retry or waiting queue.
- The tool is not a read-only subagent/understanding tool or a proactive action.
  Optional controller turns expose it after a speaking plan; premature/mixed
  controller batches do not execute. Real-at turns already require participation.
  Drawing submission does not invalidate the plan or restart understanding as a
  new evidence read would. Existing name/at admission behavior is unchanged.
- Under the enabled direct-timeout policy, integer HTTP 408 now triggers the same
  configured backup as local timeouts. Background/image policies, other status
  handling, fallback budget and per-request route pinning remain unchanged.
- Decoder failures retain `invalid_image` and add a fixed, content-free stage:
  response shape, field, encoded/decoded size, Base64, pixels/bounds or PNG output
  size. HTTP-200 parsed JSON with invalid pixels now records an invalid response
  rather than incorrectly calling it invalid JSON. No failed image body is logged.

## Privacy, observability and rollback

Groups share provider credentials but not message context, ownership or retained
results. Existing credential filtering, receipt requirements, deletion, source
recall and URL non-fetching remain effective. Images are bounded and memory-only;
one retained image per group expires after ten minutes. Concurrent groups can
increase aggregate provider concurrency, as requested; there is no added global
wait queue. `/stat` remains concise. Protected runtime status reports aggregate
active/retained group counts, with no group identifiers or content.

Rollback the scoped implementation commit to baseline `8487c0f`, preserving
unrelated worktree changes. `DRAW_ENABLED=false` disables command and tool access.
Restart only after all group jobs, retained images and ordinary work are clear.
No database schema migration is needed.

## Verification

All fixtures are invented; model/QQ transports are mocked. No paid image probe
or synthetic group message was sent for this phase. Commands:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" ./venv/bin/python -m pytest -q tests/test_draw_group_tools.py tests/test_draw_command.py tests/test_draw_context.py tests/test_fallback_timeout_policy.py tests/test_fallback_503_policy.py tests/test_answer_agent.py tests/test_conversation_controller.py tests/test_reply_actions.py tests/test_stat_command.py tests/test_subagent.py tests/test_chat_archive.py tests/test_voice_output.py tests/test_speak_command.py tests/test_admin_routes.py tests/test_outbound_module.py tests/test_model_usage.py tests/test_history_query.py tests/test_conversation_expression.py tests/test_speech_intent.py tests/test_turn_understanding.py
```

Final same-invocation result: **683 passed in 40.35s**. Modified Python modules
pass compileall; `git diff --check` passes. Earlier new-test failures were an
outdated exact health-state expectation and incorrect calls to a no-argument
test helper; corrected before this passing run.

Assertions cover real native-tool dispatch without waiting for pixels; original
requester/image/description delivery; group concurrency, no waiting, duplicate
suppression, isolated recall/retention and shutdown; optional participation;
source/switch rechecks; invalid argument scope; decoder classification; and actual
native HTTP 408 failover. Existing chat/voice/archive/model-usage regressions pass.

## Follow-up boundary

Observe natural requests after deployment for tool choice, duplicate notices,
provider concurrency and the new fixed invalid-image stages. This phase does not
claim to fix the upstream 400, transport failures, or 90-second image timeouts.
Change provider limits/response handling only when new evidence identifies a
specific cause; no blind paid retries or extra recognition model are introduced.

## Deployment

Implementation commit: `54d0cac`. Restarted the existing all-group service at
2026-11-06 17:34:55 CST after confirming no active conversation/image work,
retained image or transport call. After restart, the service is active with
NRestarts=0, QQ is connected and online-confirmed, and the live protected state
includes `draw.active_groups=0` and `draw.retained_groups=0`, proving the new
group registry is loaded. No paid image probe or synthetic QQ send was made.
Actual natural-language selection and cross-group provider concurrency remain
for observation during ordinary use.
