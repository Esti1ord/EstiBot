# Image acquisition repair — 2026-11-14

## Scope and evidence

Baseline: `ee4e7a0`. This repairs observed image acquisition and scheduling
failures, not recognition prompts/models or frozen OCR research gates.

Production journals and private reply traces showed native `open_images`
being selected correctly but downloads ending at approximately 8,000 ms.
One selected-image request made two unsuccessful downloads: deep inspection
first, followed by the existing primary fallback after deep acquisition failed.
No vision inference received those bytes. Independent recent background
semantic calls continued succeeding in roughly 2–4 seconds.

Read-only retrieval of the affected originals confirmed HTTPS sources and a
successful NapCat resolver returning the same URL. A bounded diagnostic GET
received HTTP 200 in about 0.2 seconds but required 12.22 seconds to complete
883,606 bytes. This is a slow response body, not an expired URL, missing tool
call, or demonstrated vision-model outage. No resolver/redirect workaround was
added.

Separately, successful background downloads taking 5.778 and 6.921 seconds
were immediately rejected at preprocessing as stale queue work. The five-second
queue budget was being measured from original scheduling at every stage,
incorrectly charging active download time against later queue admission.

## Implementation

- Default download deadline: 8 -> 20 seconds, including all existing acquisition
  recovery work. No new retries, endpoints or credentials.
- Native image tool cap: 22 -> 45 seconds, allowing up to 20 seconds of download
  plus the existing up-to-20-second deep inference and preparation overhead.
  It remains bounded by the original turn deadline with the eight-second answer
  reserve; other tools remain capped at 22 seconds.
- Prepare selected images concurrently under existing stage semaphores, retain
  requested image order, and cancel unfinished siblings on timeout/exception.
  Preparation and provider admission share the tool deadline.
- Keep initial background fetch age admission unchanged. Later stages measure
  their own actual queue wait; paired background/total semaphore acquisitions
  share the same stage deadline. Result freshness still uses original scheduling
  time at context publication. Concurrency and direct reservations are unchanged.

Existing fallback may retry acquisition after a deep-path failure; that behavior
is retained. Per-stage wait limits plus download/provider and overall tool bounds
remain finite. This change does not promise success under arbitrarily slow or
unavailable networks.

## Validation

All automated fixtures use invented images/text and stub providers; no QQ test
messages were sent. A bounded read-only check used the actual repaired
acquisition entry for the two affected originals, without sending them to a
model: both succeeded, 883,606 and 908,947 bytes, in 10.03 and 11.42 seconds.

Standard evidence runner:

```sh
venv/bin/python scripts/verify-tests.py --output-dir /tmp/vision-repair-verification-20261114 \
  tests/test_vision_acquisition_repair.py tests/test_ocr_scheduler_module.py \
  tests/test_bridge_ocr.py tests/test_image_recovery.py tests/test_media_fetch_module.py \
  tests/test_media_missing_content_type.py tests/test_image_preprocess_module.py \
  tests/test_vision_module.py tests/test_vision_review.py tests/test_open_vision_all_groups.py \
  tests/test_answer_agent.py tests/test_shared_messages_runtime.py \
  tests/test_shared_message_improvements.py tests/test_image_memory.py tests/test_image_memory_search.py
```

Result: 318 passed, one failed, zero skipped/errors; this invocation exits 1.
The residual failure is
`test_native_short_forward_answers_in_one_model_round_with_self_named`:
it assumes the last prompt message is the user question, but when drawing is
enabled the previous drawing-execution repair appends current-turn tool state.
An isolated export of baseline `ee4e7a0`, with `DRAW_ENABLED=true` to match the
relevant local setting, reproduces the identical assertion failure. Without
that setting the baseline test passes. No test skip, changed assertion or
production prompt workaround was introduced to conceal this unrelated failure.

Coverage includes slow successful background acquisition reaching both
preprocessing and recognition; original result expiry; reserved slots;
cancellation; parallel image ordering; deadline cancellation of all downloads;
provider-queue deadline; exception cleanup; image-only outer budget; remaining
turn reserve; cache/group isolation and existing recovery/auth limits. This is
a targeted regression run, not a full repository suite or proof of semantic
recognition accuracy. No private image was sent in a synthetic provider probe.

## Deployment and rollback

Restart only `qq-bot.service` after reply, drawing (including retained results),
voice and fun-command jobs are idle. Verify HTTP health, reverse-WS connection
and confirmed QQ online after a fresh heartbeat. NapCat need not restart.
The active local environment does not override `OCR_DOWNLOAD_TIMEOUT`, so the
new default takes effect at service restart.

Rollback only this scoped repair commit and restart the same service when idle;
`ee4e7a0` identifies the previous tracked behavior. Preserve unrelated existing
watchdog changes and operational files. No storage migration, data deletion,
proactive/private speech change or group scope expansion is involved.
