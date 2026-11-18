# ShanghaiTech GLM primary route

User requested switching the primary model to GLM5.3Flash on the existing
ShanghaiTech channel. The configured channel's model catalog returned the exact
ID `ShanghaiTech/GLM-5.3-Flash`.

Using the existing native chat client, existing credentials/endpoint and only
invented input, three live probes passed:

- Native function selection with exact arguments:1.39s.
- Tool-result continuation with a normal text reply:1.46s.
- JSON-object response mode:1.58s.

No provider adapter changes are required. These short probes establish basic
compatibility, not sustained latency or real group conversation quality.

Deployment changes only the private primary model and replaces its stale
model-specific source label with a generic provider label. Preserve the same
primary endpoint/key, official `deepseek-flash` fallback followed by
`gpt-6.1-sol`,15-second primary timeout, thinking-disabled setting and existing
congestion control. There are no direct alias/group overrides. Drawing prompt
preparation inherits the primary model by the existing runtime design; the
image generation model itself is unchanged.

Back up `.env` privately, switch after checking all foreground/media/local jobs
and transport calls are idle, restart qq-bot only, and verify health and the
resolved runtime route. Rollback: restore primary model
`ShanghaiTech/DeepSeek-V4.1-Flash` and restart qq-bot when idle.

Deployment completed on2026-11-18 after the idle gate passed. Private backup
created with0600 permissions; only qq-bot restarted. Post-restart `/health`
returned200, the connection was confirmed online with a fresh heartbeat, runtime
primary and drawing-refiner model both resolved to `ShanghaiTech/GLM-5.3-Flash`,
and the current service invocation had zero error-priority/ERROR/CRITICAL/
traceback records. Primary adapter and configured fallbacks were preserved.
