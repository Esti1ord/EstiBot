# ShanghaiTech catalog ID rename (2026-11-19)

The user reported that the channel removed its ShanghaiTech/ model prefix.
Authenticated catalog inspection confirmed exactly four unprefixed IDs:
GLM-5.3-Flash, DeepSeek-V4.1-Flash, Kimi-K3.1-Pro and
Qwen3.8-Flash-Next-FP8. Keep the existing endpoint and credential references.

Update production PRIMARY_MODEL to GLM-5.3-Flash and PRIMARY_IMAGE_MODEL to
Qwen3.8-Flash-Next-FP8. Keep GPT/official DeepSeek fallbacks, GPT drawing
preparation and the image generator unchanged. Use a secure local configuration
backup and idle restart. Do not rewrite historical ledger route hashes or
pretend old last-call status belongs to a newly named model.

Update the standalone day probe's four candidate constants and its dry-run
assertion. Stop the old service before making new calls. The old output directory
contains 96 completed trials; preserve its manifest and result bytes, mark its
report incomplete due to catalog rename, and start a fresh 24-hour comparison
in output/model-day-probe/2026-11-19-unprefixed. This preserves failed evidence
and avoids combining requests under different model IDs or changing frozen
conditions in-place. The original 48 slots, workloads and request budgets stay
unchanged in the new run.

Validation and activation details follow below. Rollback must use names actually
supported by the channel; blindly restoring removed prefixes is not a usable
provider rollback. The previous configuration backup remains an audit artifact.


## Validation and activation

Implementation commit: `4ba1702`. All 21 day-probe tests passed, including the
exact unprefixed IDs and existing manifest mismatch rejection; compilation and
whitespace checks passed. A tiny invented GLM text call succeeded in 1.640 s;
a locally generated solid-color image was correctly recognized by Qwen in
7.057 s. These are compatibility checks, not comparative latency estimates.

Production restart passed online/heartbeat checks and had zero startup error
lines in the current invocation. The running API shows the new primary and
vision IDs; fallback, vision backup, drawing prompt and generator are unchanged.

Old manifest and result bytes were hash-checked unchanged. The old summary is
marked incomplete with a catalog-rename reason; no old trial was rescored.
The new service is qq-model-day-probe-20261119-unprefixed.service, with the same
request/time/restart limits as before. Its fixed schedule is 2026-11-19T21:09:21.659080+08:00 to 2026-11-20T21:09:21.659080+08:00.
New results and report live in output/model-day-probe/2026-11-19-unprefixed/.
At activation inspection it was active with zero restarts, and 1 completed
trials had been recorded. No finished-day conclusion is claimed.
