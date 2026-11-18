# Explicit ordinary/deep vision failure recovery

The user requested an image-recognition fallback using a historically common,
stable model. Primary vision remains ShanghaiTech Qwen; primary chat remains
ShanghaiTech Kimi. No drawing or voice changes.

## Evidence and selection

Read the existing content-safe model usage ledger for the preceding60 days,
matching configured channel route hashes and filtering vision calls. No chat
content, images, private identifiers or credentials were printed.

| Model | Calls | Transport outcome ok | Confirmed valid replies | Median valid seconds |
| --- | ---: | ---: | ---: | ---: |
| Official deepseek-flash | 4932 | 4830 | 4624 | 1.87 |
| GPT5.6 Terra | 59 | 34 | 33 | 11.62 |
| GPT6.1 Terra | 18 | 18 | 18 | 9.76 |
| ShanghaiTech Qwen3.8 | 18 | 16 | 16 | 6.25 |

Choose official `deepseek-flash`: by far the largest observed sample, fast usable
responses and a separate provider from the primary. This is not a claim that
transport success proves OCR accuracy. Old records include unknown response
classification; the known past network outage is not retroactively excluded.
Official Flash valid-response p95=4.07s, p99=5.87s. Fresh invented receipt probe
returned4/4 fields in1.977s. A two-image deep probe returned2/2 fields in2.159s
within the reserved6s. No real QQ message was sent.

## Minimal implementation

The existing basic fallback was disabled by an early return whenever
`OCR_MODEL_REVIEW_ENABLED` was true. The secondary configuration was also used
as the primary deep-inspection route, so merely enabling/changing it would
silently replace Qwen deep inspection with the backup.

- Ordinary fallback now follows its explicit existing enable switch in both
  model-review modes. Success returns immediately; same-transport timeout
  suppression and existing per-provider timeouts remain.
- Deep inspection now binds the primary vision route. Its selected-image batch
  attempts that route, then at most one configured fallback on failure.
- Reuse the same already-prepared images and exact question; no second download
  or new image-selection/planning round. Both attempts share the existing
  scheduler operation and original tool deadline.
- Reserve up to6s (at most half the remaining budget) for fallback, based on the
  observed official p99. Keep the20s deep-primary cap. No fresh whole deadline
  for fallback. Cancellation and source/group boundaries are unchanged.
- Deep cache version moves tov2; existing policy keys include primary/fallback
  configuration. Usage records distinguish fallback phase and deep purpose.
- `/stat` and admin add an explicit vision fallback entry; deep primary still
  displays Qwen. The disabled test environment prevents inheriting live routing.

## Verification and rollout

Main venv with project SQLite preload:
`test_vision_review.py test_vision_module.py test_stat_command.py
 test_open_vision_all_groups.py test_bridge_ocr.py`: **199 passed in25.22s**.
Tests cover success without backup, disabled recovery, provider errors/timeouts,
both failures, preserved images/prompt/deadline, deep-primary binding and status.

Enable `OCR_FALLBACK_ENABLED`; configure `VICE_IMAGE_MODEL=deepseek-flash` with
the existing official DeepSeek endpoint and credential reference. Keep
`PRIMARY_IMAGE_MODEL=ShanghaiTech/Qwen3.8-Flash-Next-FP8` unchanged. Back up
private configuration, wait for jobs/transport to idle, restart only qq-bot and
verify live routes/readiness/health. Rollback disable switch plus restart stops
fallback; restore changed code only if returning to the former secondary-as-deep
semantics is explicitly wanted. Preserve unrelated watchdog/worktree changes.

## Activated deployment

Implementation commit: `829ab99`. Private environment backed up with0600
permissions; enabled official Flash fallback and restarted only qq-bot after
actual chat, media, local-job, OCR in-flight/task and transport counters were
zero (cache sizes/configuration limits are not activity counters).

Post-restart verification: health HTTP200, confirmed online/fresh heartbeat,
Qwen ordinary/deep primary, official `deepseek-flash` fallback enabled/available/
HTTP-ready, and Kimi chat preserved. The API status includes `vision_fallback`.
The new service invocation had zero error-priority/ERROR/CRITICAL/traceback
records. No actual outage was induced and no synthetic QQ message was sent;
physical provider tests and mocked failure-path tests cover the new route.
