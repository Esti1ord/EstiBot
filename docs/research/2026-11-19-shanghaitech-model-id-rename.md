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
