# Deep vision model upgrade — 2026-11-07

The user requested the newest image-understanding model on the existing channel.
The channel's authenticated model catalog lists `gpt-6.1-terra`, the newer
version of the deployed `gpt-5.6-terra` alias. Catalog creation timestamps are
identical across entries, so they do not establish release order or upstream
model identity. Selection follows the versioned Terra family and a real vision
compatibility check, not an assumed official release date.

## Deployment change

Only the private deployment setting changed:

```dotenv
VICE_IMAGE_MODEL=gpt-6.1-terra
```

`runtime.deep_vision_provider()` consumes this setting for question-directed
`open_images` inspection. The existing URL, credential reference, provider,
20-second maximum deep-inspection deadline and output limits are retained.
Ordinary image recognition remains `deepseek-flash`; the primary chat model
remains `gpt-6.1-sol`; drawing remains `gpt-image-2`. The automatic image-fallback
switch, private-message restrictions and proactive-speech switches are unchanged.

## Validation

Two synthetic calls used the existing
`vision.OpenAICompatibleVisionProvider.recognize_images()` adapter, the existing
deep-vision channel, `usage_purpose=endpoint_test`, a 20-second deadline and a
1,600-character result limit. No group images or history were replayed, and no QQ
messages were sent.

Fixtures: two white 640×400 RGB PNGs, each with a red square at the left and a
blue circle at the right. Their top labels are respectively `CEDAR 27` and
`MAPLE 42`, drawn with 40-pixel DejaVu Sans. The first request asks for the first
image's word, integer, left/right shape and color; the second asks for both
images' words and numbers, plus the second number minus the first.

| Check | Result | Duration |
|---|---|---:|
| Single-image OCR, shapes and colors | 6/6 exact typed fields | 2,910 ms |
| Two-image ordering, OCR and difference | 5/5 exact typed fields | 2,720 ms |

These two calls establish compatibility and observed availability, not a
general quality or latency improvement over the old model. No comparative
quality claim is made.

Existing regression checks:

```bash
venv/bin/python -m pytest -q tests/test_config_utils_module.py tests/test_vision_module.py tests/test_vision_review.py
```

Result: **60 passed**. The canonical loader resolves the new model. The service
was restarted after confirming idle reply and drawing owners; `/health` returned
200 and `/admin/api-status` reported the new `vision_review` model with the other
model routes unchanged. The OneBot reverse WebSocket reconnected.

## Rollback

Restore only `VICE_IMAGE_MODEL=gpt-5.6-terra` in the private deployment environment
and restart `qq-bot.service` after checking active work. Do not restore an entire
old environment file over unrelated newer settings. A private field-only backup
and content-safe validation results are retained under ignored `logs/`.

The deployment configuration is intentionally not committed; this record and
the routing contract are versioned. No runtime source change was required.
