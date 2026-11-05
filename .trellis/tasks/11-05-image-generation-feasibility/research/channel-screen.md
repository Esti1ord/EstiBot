# GPT-channel image generation feasibility screen — 2026-11-05

## Goal and authorization

The user requested discovery and real speed testing of image-generation models
on the current GPT supplier before considering a bot feature. This is a bounded
standalone capability screen, with no application implementation or deployment.
Baseline application commit: `1853f9c`. No group messages, chat history, private
images or personal identifiers enter the requests.

Use the configured primary GPT endpoint/key, with the bridge's existing URL
normalizer. The configured root is not itself the API prefix: an initial raw
root lookup returned 403/HTML, whereas the normalized models endpoint returned
JSON successfully. The directory listed 13 models, of which four IDs matched
the image family. These IDs are supplier aliases, not verified upstream identity.

Official OpenAI documentation fetches returned HTTP 403, including the text
entry point. Therefore availability conclusions below rely on the supplier's
directory and real image results, not assumed official access or pricing.

## Frozen setup and protocol

- Four candidates: `gpt-image-2`, `gpt-image-2.5`,
  `gpt-image-2.5-sunburst`, `gpt-image-2.5-flare`.
- One shared invented Chinese illustration request with an orange cat, rainy
  window, wooden table, tea cup and warm indoor light. Exact input and arguments
  are retained in the local `plan.json`, not copied into this report.
- Requested `n=1`, `size=1024x1024`, `quality=low`, `output_format=png`.
  Prompt augmentation disabled. Sequential calls; no concurrency comparison.
- Use the existing imagegen skill CLI, without modifying it, in an isolated
  temporary environment with OpenAI SDK 3.46.0, Pillow and httpx. No application
  dependency change. A missing-httpx setup failure occurred before generation
  and was fixed only in that temporary environment.
- A 150-second outer process deadline per job; at most six image jobs. SDK
  default retries were not overridden (default 2); individual transport attempts
  were not instrumented. Six successful jobs are not proof of exactly six HTTP
  attempts, nor of provider-side cancellation/billing behavior on a timeout.
- First round tests each directory model once, in the order above. Two additional
  unchanged-prompt jobs repeat the base alias and the fastest first-round alias.
  Selection is exploratory; do not present it as a randomized performance trial.
- Measure wall time from CLI launch to exit, including request, response transfer,
  decode/save and startup overhead. Also retain CLI-reported generation duration.

## Results

Observed generation window: approximately 18:30–18:34 CST on 2026-11-05.

| Requested model | Jobs successful | Wall time samples (seconds) | Mean |
| --- | --- | --- | --- |
| gpt-image-2 | 2/2 | 23.475, 21.821 | 22.648 |
| gpt-image-2.5 | 1/1 | 23.993 | 23.993 |
| gpt-image-2.5-sunburst | 1/1 | 23.588 | 23.588 |
| gpt-image-2.5-flare | 2/2 | 21.524, 22.113 | 21.819 |

All six images decode as PNG, have distinct SHA-256 hashes, and are about
2.60–2.86 MB. Successful CLI extraction confirms usable `data[].b64_json` image
data; no separate image download URL was required. Overall mean wall time is
22.752 seconds, range 21.524–23.993. No job timed out or returned a failure.

**Size compatibility failed in all six jobs:** the request specified 1024x1024,
but actual images are 1536x1024. Successful generation must not be confused with
full parameter compliance. The provider may ignore or remap size; these tests
do not establish which. Quality was requested as low, but its effective behavior
was not independently verified. No claim about other sizes/quality modes follows.

Visual review of all six images found the requested subject, scene and style
recognizable, with no obvious broken file, watermark or unwanted text. Most
first-round cats sit on the tabletop rather than beside it; repeated examples
place the cat on a chair. This is a small subject-placement deviation, not a
systematic quality evaluation. Similar composition does not establish shared
underlying models, caching, or equivalent quality across aliases.

## Practical conclusion and limits

The channel can generate usable illustrations in roughly 22–24 seconds in this
small sequential screen. This is feasible for a user-requested background image
job, but not for blindly reusing the existing 15-second primary-text timeout.
All observed jobs exceeded that timeout. QQ delivery and its additional latency
were deliberately not tested.

Use `gpt-image-2` as a straightforward baseline if implementation is later
approved. Flare was nominally quicker by under one second on the two-sample
averages; that is insufficient to establish a reliable ranking or quality win.
Cost remains unknown: no authoritative relay pricing or per-job billing was
captured. Do not substitute official model prices or assume zero cost.

Unmeasured: complex/different prompts, image text, editing, alternative sizes,
effective quality levels, parallel jobs, busy-hour tail latency, long-run failure
rates, model identity, per-job price and end-to-end QQ sending. Parameter
compatibility and billing should be resolved before promising a production
contract. This phase does not authorize adding that feature automatically.

## Artifacts and safety boundaries

- `logs/image-generation-probe-2026-11-05/model-list.json`
- `logs/image-generation-probe-2026-11-05/plan.json`
- `logs/image-generation-probe-2026-11-05/results.json` and `summary.json`
- Sanitized CLI logs in the same directory; credentials/endpoints redacted.
- Six PNGs and contact sheets under
  `output/imagegen/channel-probe-2026-11-05/`.

No production code/configuration, model routing, databases or prompts changed;
no service restart or QQ message was performed. No live feature needs rollback.
Retain negative size-compliance evidence with the successful-image results.
