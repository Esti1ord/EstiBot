# WeiJing-inspired image availability repair

## Scope and baseline

User resumed OCR/image improvements after memory, search and output repairs.
Baseline: `e465eac` plus retained unrelated worktree. This standalone compatibility
repair addresses media acquisition, not a new recognition-threshold experiment.
Prior failed OCR model/payload/threshold experiments and native-cohort gates stay
frozen. No gate result authorizes this repair; the new user request supplies scope.

Reference: WeiJingBot `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`,
`qqbot/core/media.py` and image-description/open-images prompt assets. WeiJing
resolves pictures on arrival, caches descriptions and can refresh expired URLs
using get_image. Its local-file and base64 fallbacks are not copied here.

Inspection confirms the bridge's downloader explicitly leaves file-ID resolution
unimplemented. Its primary and fallback semantic routes also reference absent
credentials. Never substitute a different provider's key; authenticated semantic
verification remains blocked pending operator configuration.

## Single change and boundaries

Recover file-ID-only and HTTP 401/403/404/410 image references with one read-only
get_image request and at most one fresh download. Successful URLs are unchanged;
oversize/type/scheme/redirect failures do not cause an automatic alternate fetch.
The entire sequence shares the existing download timeout and scheduler fetch
slot. Both HTTP and reverse-WebSocket OneBot transports are supported.

Use only get_image's URL, never its local file path or base64. Only opaque file
identifiers are submitted. Reuse byte, content-type, redirect and authorization
boundaries from media_fetch; credentials are never forwarded to another origin.
Cancellation propagates; timeout produces a fixed failure. Preserve original
reference identity so cache and context indexing remain consistent. No raw image,
URL, file identifier, provider response or credential is added to diagnostics.

No change to model, prompt, local OCR settings, direct prompt wait, scope,
participation, private/proactive settings or semantic dispatch policy. This fixes
image acquisition, not semantic understanding. No private image replay, QQ test
message, live protocol probe or provider call is required for the mocked tests.

## Validation and rollback

Synthetic tests must cover warm URL, missing URL, expired link, malformed/failed
resolution, identical refresh, size/type rejection, local-path exclusion, shared
deadline, cancellation, reference identity, HTTP/WS routing and runtime wiring.
Record commands and results after implementation. Revert only this task delta
and reload the bridge without restarting NapCat; do not reset the dirty tree.

Final local verification: 186 passed in 16.26 seconds, using
`venv/bin/python -m pytest tests/test_image_recovery.py tests/test_media_fetch_module.py tests/test_media_module.py tests/test_vision_module.py tests/test_bridge_ocr.py tests/test_ocr_scheduler_module.py tests/test_image_preprocess_module.py -q`
with the repository test group and reverse WS disabled in the test environment.
All protocol/download calls in new tests are mocked. `py_compile` for changed
Python files and `git diff --check` passed. No configured standalone lint/type
checker was found. This is regression evidence, not a live recognition-quality
or latency improvement measurement.

Next step requires a working operator-provided vision route, followed by an
invented-image authenticated check. On that foundation, separately design image
description versus visible text and model-owned detailed inspection. Do not claim
the full WeiJing image workflow or semantic recognition is complete here.

## Deployment checkpoint

Implementation/rollback unit: `7b2c73a`. Bridge-only reload succeeded; readiness
reported healthy and authenticated OneBot connected/online, with NapCat's start
timestamp unchanged. Existing transcript renderer, all-group memory/facts and
proactive-disabled settings remained unchanged. No QQ test sends were performed.
The semantic credential blocker remains; these checks do not prove live image
recognition or actual expired-link recovery has occurred in natural traffic.
