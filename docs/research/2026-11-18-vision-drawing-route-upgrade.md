# ShanghaiTech vision and GPT-channel drawing upgrade

## Request and baseline

The user requested a timed comparison of models on the current ShanghaiTech
channel, selecting a faster usable model for image recognition, plus the best
available latest drawing model on the original GPT channel. This is an explicit
production route change, not a default-off OCR research stage.

Baseline: primary chat `ShanghaiTech/GLM-5.3-Flash`; ordinary vision official
`deepseek-flash`; model-owned deep vision `gpt-6.1-terra`; image generation
`gpt-image-2.5`. Automatic vision fallback is disabled, independently of enabled
model-owned deep vision. Keep local OCR, triggering, history, prompts, budgets,
privacy switches and text-model fallback order unchanged.

## Frozen vision comparison

The authenticated ShanghaiTech catalog advertises image input for four models.
Reuse `scripts/compare_vision_value.py` fixtures, strict typed-field scoring and
`measure`: receipt, dense table, relationship diagram and cartoon, four expected
fields each. Two repetitions,32 calls total; sequential calls with model order
rotated by `(case_index + repeat) % 4`. Each request has512 output tokens,
30-second total deadline and the same high-detail data URL and structured
question. No automatic retries, budget changes or production chat/image inputs.
No thinking override was added to these vision requests, matching the existing
provider's lack of ShanghaiTech-specific thinking configuration.

| Model | Valid calls | Correct fields | Median seconds | Maximum seconds |
| --- | ---: | ---: | ---: | ---: |
| ShanghaiTech/DeepSeek-V4.1-Flash | 8/8 | 29/32 | 2.885 | 11.306 |
| ShanghaiTech/GLM-5.3-Flash | 8/8 | 32/32 | 4.040 | 8.014 |
| ShanghaiTech/Kimi-K3.1-Pro | 8/8 | 32/32 | 2.595 | 5.597 |
| ShanghaiTech/Qwen3.8-Flash-Next-FP8 | 8/8 | 32/32 | **2.087** | **2.866** |

Select **ShanghaiTech/Qwen3.8-Flash-Next-FP8**: fastest observed median and
maximum, with all synthetic fields correct. Raw content-safe measurements remain
in ignored `logs/model-probes/shanghaitech-vision-20261118.jsonl`.

Actual `OpenAICompatibleVisionProvider` confirmation uses the real default
request format (without the benchmark's explicit high detail), production6000
result-character budget and existing timeouts. Default single-image OCR took
2.099s and included all checked receipt identifiers/amount/note. Deep two-image
reading took2.244s and returned both requested fields correctly. The local probe
harness initially tried to mutate a frozen provider dataclass after successful
single-image inference; the harness was corrected to construct a separate deep
provider before making its one multi-image request. This was not a provider or
production failure, and the successful single-image request was not repeated.

This small synthetic comparison is not a production accuracy/latency guarantee.
The channel can queue requests differently over time; existing time fuses remain.

## Drawing selection

The original GPT channel now lists `gpt-image-2.6-flare` and
`gpt-image-2.6-sunburst`, without an unsuffixed2.6 alias. The catalog supplies no
quality ranking or meaningful release timestamps; these are channel model names,
not independently verified upstream model identities.

One call per variant used the actual `image_generation.Client.generate`, same
invented scene, same original GPT endpoint/key and current request parameters:
`n=1`, `size=1024x1024`, `quality=low`, PNG. The prompt asked for a rainy bookstore,
a sleeping ginger cat on three stacked books at left, a blue mug at right,
warm interior/cool exterior lighting and two precise Chinese/English signs.
No real group content was sent, and no test images were posted to QQ.

| Variant | Result | Seconds | Decoded image | Bytes |
| --- | --- | ---: | --- | ---: |
| gpt-image-2.6-flare | valid PNG | 29.635 | 1254×1254 | 2,607,174 |
| gpt-image-2.6-sunburst | valid PNG | 27.012 | 1254×1254 | 2,621,545 |

Both images have readable requested signs, the requested color/layout and rich
lighting/textures. Visual inspection favors **gpt-image-2.6-flare** for adherence:
its cat rests on the requested three books, while sunburst shows two. Sunburst
was slightly faster; drawing selection prioritizes the requested image quality.
One scene does not establish universal superiority. Images and aggregate results
are retained under ignored `logs/model-probes/`.

## Validation and deployment contract

`test_vision_module.py`, `test_vision_review.py`, `test_vision_value_comparison.py`
and `test_draw_command.py`: **105 passed in6.55s** using the main venv and project
SQLite preload. No production adapter code changes or added test-only branches.

Set both primary vision and deep-vision slots to the selected Qwen model,
OpenAI-compatible provider and the current ShanghaiTech endpoint/key reference.
Update both canonical URL and legacy base-URL fields consistently. Deep vision
uses the `VICE_IMAGE_MODEL` slot even though automatic fallback is disabled;
changing only primary vision would leave GPT deep vision active.

Set only `DRAW_MODEL=gpt-image-2.6-flare` for generation; preserve the separate
original GPT drawing endpoint/key, prompt-refiner GLM and drawing settings.
Back up private `.env` with0600 permissions. Verify chat/draw/voice/local jobs and
OneBot calls idle, restart only qq-bot, and verify live model names, transport
readiness, health and confirmed connection. No unsolicited QQ validation send.

Rollback only the changed image-model/provider/URL/key-reference/source-label
fields and `DRAW_MODEL` from the private backup; keep later unrelated settings.
No history migration, queue changes or additional storage cleanup is needed.

## Activated deployment

Comparison/selection record committed as `76f6e70`. Deployment completed
on2026-11-18 after a fresh idle check, a0600 private configuration backup, and a
qq-bot-only restart. The private loader asserted both visual slots resolve to
Qwen on the same ShanghaiTech endpoint/key reference and that original drawing
credentials plus all text primary/fallback routes are preserved.

Post-restart `/health` returned200; OneBot was confirmed online with a fresh
heartbeat. Both runtime visual slots show the selected Qwen model, ordinary
HTTP configuration is ready, model-owned deep vision is enabled/ready, and
`/admin/api-status` shows `gpt-image-2.6-flare`. The current service invocation
had zero error-priority/ERROR/CRITICAL/traceback journal records. Natural QQ
usage remains the end-to-end delivery validation; no synthetic test was sent
to a real group.
