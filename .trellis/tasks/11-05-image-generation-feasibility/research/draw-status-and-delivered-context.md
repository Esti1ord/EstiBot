# Image status and delivered-image context

## Goal and baseline

User-approved extension on 2026-11-06: expose image generation in `/stat` and
reuse the final refined prompt as a generated image's local context description.
Baseline and rollback point: `165dae0`. The baseline already provides group-aware
five-second preparation, a global single-flight image owner, and manual resend.
It did not expose the image route in `/stat` or retain a useful image description.

This is a functional integration, not an image-quality experiment. The hypothesis
is that reusing an already available prompt gives subsequent conversation and
history lookup a useful reference without a second recognition/model request.
The delivered pixels may differ from the requested composition; descriptions
therefore explicitly identify their drawing-prompt provenance.

## Implementation

- Resolve the image route from the actual image client, with the same route hash
  as its existing content-free usage ledger. Display observed availability,
  sanitized error/latency and the feature switch using the current status card.
- Carry the refined prompt on the image request and copy it with retained bytes
  on authorized manual resend. There is no new model or preparation step.
- Scope archive metadata to the image send through a reset-in-finally ContextVar.
  Require an actual receipt before archiving; recheck source validity and group
  before supplying the prompt annotation.
- Annotate the canonical outbound image record, preserve its segment and mention
  metadata, and prevent a placeholder-only supplement from masking the description
  in history search. No archive schema change or image-byte storage.
- Remember a confirmed, still-valid image description in recent group context
  with its actual outbound message ID and provenance; persist through the existing
  context cache. Failed/unconfirmed sends and invalidated sources add no description.

## Boundaries and rollback

No provider probe, paid retry, OCR request, additional queue, proactive reply or
cross-group lookup. Five-second preparation and image-call budgets are unchanged.
Only existing private context/history storage receives descriptions; passive
logs stay content-free. Original user/group/epoch/expiry checks govern resend.
Existing archive/context text bounds, deletion and recall paths remain effective.
A send already dispatched to QQ may complete after source invalidation, but the
description is then withheld. Previous images are not retroactively annotated.

Rollback this implementation's scoped changes to the baseline, preserving
unrelated worktree changes. `DRAW_ENABLED=false` remains the feature stop switch.
No migration is necessary; existing archive rows are backward-compatible text.

## Verification

All fixtures are invented and local; no synthetic QQ message or paid generation
was sent for this extension. Tests use the existing patched SQLite runtime:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" ./venv/bin/python -m pytest -q tests/test_draw_command.py tests/test_draw_context.py tests/test_stat_command.py tests/test_history_query.py tests/test_chat_archive.py tests/test_voice_output.py tests/test_speak_command.py tests/test_admin_routes.py tests/test_outbound_module.py tests/test_model_usage.py
```

Result: **331 passed in 25.57s**. After adding two extra send-time source-change
cases, reran `tests/test_draw_command.py`: **48 passed in 5.53s**. Changed modules
pass `compileall`; `git diff --check` passes.

Coverage includes original-prompt resend identity, success-only recent context,
missing-receipt archive suppression, source recall/disable during dispatch,
cross-group metadata exclusion, ContextVar cleanup, image-byte exclusion,
mention-filtered history retrieval and source-file deletion removing indexed
descriptions. Status covers available/failed/unknown/disabled actual image routes.

The first new-test run exposed test fixture mistakes (using a different loaded
runtime instance and decoding a SQLite index as UTF-8); those fixtures were
corrected before the passing run. No production fix was inferred from them.

## Follow-up gate

Deploy after confirming no active chat/image work, retained image or transport
calls. Check service health and the configured image route after restart. Natural
use can validate conversation usefulness; these tests do not establish visual
fidelity or a measured naturalness improvement. No further model or image-quality
variable is introduced by this phase.

## Deployment verification

Implementation commit: `aaa028b`. Deployed to the existing all-group runtime at
2026-11-06 14:18:40 CST after confirming zero pending conversation/transport work,
idle image generation and no retained image. Service is active with NRestarts=0;
QQ is connected and online-confirmed after restart. The live API-status endpoint
exposes the enabled, configured `gpt-image-2` route; its older observation correctly
renders as pending confirmation (stale). No health-check image was generated.
Post-restart image ownership and conversation counters were idle. Natural image
delivery/context use remains to be observed in ordinary use.
