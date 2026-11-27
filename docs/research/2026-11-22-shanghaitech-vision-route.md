# ShanghaiTech vision route — 2026-11-22

User requested selecting a suitable vision model from the existing ShanghaiTech
channel. The credential-visible catalog lists DeepSeek-V4.1-Flash,
GLM-5.3-Flash, Kimi-K3.1-Pro and Qwen3.8-Flash-Next-FP8.

Using the production OpenAICompatibleVisionProvider with one invented image,
Qwen, GLM and Kimi all correctly recognized Chinese text, an alphanumeric order
ID, quantity, currency amount and three colored shapes in left-to-right order.
Observed one-shot elapsed times: Qwen 2.82s, GLM 2.67s, Kimi 6.83s. A separate
Qwen two-image comparison correctly identified changed time/location and the
unchanged order ID in 2.62s. No real chat images or QQ sends were used. This is
compatibility and basic correctness evidence, not a broad quality benchmark or
proof of the gateway's underlying model identity.

Selected Qwen3.8-Flash-Next-FP8 as primary and Kimi-K3.1-Pro as failure fallback,
both using the existing ShanghaiTech credential reference. Ordinary OCR and
model-requested deep inspection share the primary route. Existing fallback
conditions, budgets and caching policy are unchanged. No production code,
persona or main text-model route changed. Configuration loader assertions passed.

Private pre-change configuration backup: `/home/roxy/.local/state/qq-hermes-config-backups/20261122-142351-shanghaitech-vision/.env`.
Rollback only the image-route keys from this backup, then restart qq-bot.service.
Do not overwrite later unrelated configuration changes or publish the backup.

Deployment: restarted after all reply/queue/worker counters reached zero.
The service is active and the health endpoint returns `{"ok": true}`.
