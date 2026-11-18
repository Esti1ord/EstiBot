# ShanghaiTech Kimi primary switch

User requested replacing GLM with Kimi on the existing ShanghaiTech channel.
Selected catalog ID: `ShanghaiTech/Kimi-K3.1-Pro`.

The existing native client passed three live invented-input probes with the
current channel credentials and thinking setting: exact function arguments
(3.92s), tool-result continuation (1.59s), and JSON-object response (1.62s).
No group content was used, no QQ messages were sent, and no adapter changes were
needed. These small probes do not establish sustained latency or chat quality.

Change only private `PRIMARY_MODEL`. Preserve endpoint/key, official
`deepseek-flash` then `gpt-6.1-sol` fallbacks,15-second primary timeout and
congestion control. Direct aliases and group overrides are empty. Drawing
prompt refinement follows the primary model by existing design and becomes
Kimi; Qwen vision and `gpt-image-2.6-flare` generation remain unchanged.

Deployment: back up private `.env` with0600 permissions, recheck chat/media/local
jobs and transport calls idle, then restart only qq-bot. Verify actual primary,
refiner, vision/drawing routes and confirmed connection. Rollback: restore
`PRIMARY_MODEL=ShanghaiTech/GLM-5.3-Flash` and restart qq-bot when idle.

Activation completed after an idle check and private backup. Runtime verified
Kimi as primary and drawing refiner, preserved both text fallbacks and Qwen/image
2.6 routes, returned health HTTP200 and confirmed online with a fresh heartbeat.
The new service invocation had zero error-priority/ERROR/CRITICAL/traceback logs.
