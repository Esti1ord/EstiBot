# Independent /draw implementation

Date: 2026-11-05. Baseline: `ddcf551` (channel feasibility screen).

## Goal and scope

Implement the approved text-to-image command. The user explicitly rejected a
waiting slot: one global active image, later requests receive a short notice and
are discarded. Send the completed image and mention the original requester.
This is a user-directed feature implementation, not a participation experiment.
Private/proactive behavior and normal text routing remain unchanged.

## Design and changes

`draw_command.py` owns exact parsing, synchronous single-flight admission,
replay suppression, timeout/shutdown, and one expiring failed-delivery result.
`image_generation.py` owns refinement and bounded image HTTP transport, pixel
validation, metadata removal, usage accounting and OneBot image segments.
`handlers.py` and `runtime.py` integrate commands before chat learning, source
revocation, guarded outbound delivery, lifecycle shutdown and detailed health.
`outbound.py` adds image digests to dedup; `model_usage.py` adds two purposes.

The image model is gpt-image-2 on the configured primary GPT supplier, using one
90-second request. DeepSeek Flash refines within five seconds; failure preserves
the original request. No full chat history, general tools, automatic image retry
or waiting queue. Quoted commands must strip top-level reply/mention headers
before recognition. Resolved quote text stays within its verified group.

## Privacy, safety and rollback

No credentials, real chat content, identifiers, provider URLs, prompts or binary
payloads appear in this report or passive logs. Responses are bounded to 16 MiB;
images to 10 MiB/16 MP and decoded/re-encoded off the event loop. No returned URLs
are fetched. Original owner/source guards run before models and sending. Source
recall invalidates late results and retained resend pixels. A pending call remains
owned until it completes; local cancellation cannot guarantee upstream abort.

Failed delivery retains at most one image in memory for ten minutes, available
only via explicit same-user/same-group `/draw 重发`. Nothing is written into a
new image cache. Success, recall, expiration and shutdown clear the slot. A later
completed image replaces an older retained failure. Uncertain sends are never
automatically retried. A send already in QQ dispatch cannot be prevented by a
later recall. Set `DRAW_ENABLED=false` and restart for feature rollback.

## Verification

All automated fixtures are invented and model/QQ transport is mocked. Tests cover
admission before scheduling, cross-group busy-drop, duplicate replay, timeout,
pre-start cancellation, shutdown, source lifetime, retention TTL/ownership,
command parsing, real webhook bypass of ordinary learning, quote isolation,
rewrite fallback, provider failures/bounds, image re-encoding, output owner,
manual resend without generation, and outbound archive/base64 privacy.

One authorized live client smoke used an invented image description, no history
or QQ send. Refinement: 0.743 seconds. Image HTTP + decode: 18.752 seconds.
Verified PNG: 2,288,732 bytes. Both calls succeeded. Artifacts are ignored below
`output/imagegen/draw-client-smoke-2026-11-05/`. This does not prove long-term
availability, exact supplier pricing/model identity, visual preference or real
QQ image delivery. The earlier six-image supplier screen remains frozen.

Final regression suite: 224 passed in 11.02 seconds, with one existing Starlette
httpx test-client deprecation warning. Command:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" ./venv/bin/python -m pytest -q \
  tests/test_draw_command.py tests/test_speak_command.py tests/test_handlers_module.py \
  tests/test_outbound_module.py tests/test_model_usage.py tests/test_stat_command.py \
  tests/test_chat_archive.py tests/test_runtime_stats_module.py \
  tests/test_app_helpers_module.py tests/test_onebot_reverse_ws_runtime.py
```

After adding the protected admin status projection, 36 focused draw/admin checks
also passed in 3.66 seconds. Changed Python files pass compileall; `git diff --check` is clean. The scoped
implementation commit is the commit introducing this document. Pre-existing
runtime loop-watchdog hunks and other unrelated local changes are excluded.
Deployment verification follows below after activation. Remaining checkpoint: observe the first real user-triggered
QQ image delivery and repeated real latency; do not automatically generate probes.

## Deployment checkpoint

Implementation commit: `a2f962c`. Enabled `DRAW_ENABLED=true` and
`DRAW_MODEL=gpt-image-2` in the ignored deployment configuration. Restarted
`qq-bot.service` at 2026-11-05 21:00:40 CST after confirming zero queued replies,
zero active reply workers and zero pending transport calls.

Post-restart `/health` succeeds. Protected admin state confirms enabled/idle
image processing, waiting=0 and no retained result. The reverse WebSocket is
connected; the first new heartbeat confirms online=true/online_confirmed=true
with fresh heartbeat, zero event errors and zero pending calls. Service is active
with NRestarts=0; journal inspection confirms application startup completion and
no traceback/ERROR lines during rollout. Private and proactive speech stay off.

No synthetic QQ image was sent. The first actual user `/draw` delivery remains
the final visual/transport acceptance check. Keep the known single-smoke latency
and supplier-dimension limitations above; do not treat deployment health as proof
of repeated delivery reliability. The feature can be disabled independently via
`DRAW_ENABLED=false`; the previous code checkpoint is `ddcf551`.
