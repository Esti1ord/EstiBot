# Official DeepSeek model routing

The user retired the unstable OpenCode free model on 2026-10-26. Text calls use
the existing official `deepseek-flash` route and credential. Direct replies,
native tools, reply editing, summaries, background extraction and nightly memory
organization inherit the primary route. No direct, auxiliary or per-group model
override is needed.

Ordinary image recognition continues using official DeepSeek Flash. At the user's
explicit clarification, question-directed deep image inspection keeps the existing
`gpt-5.6-terra` route and credential. `OCR_MODEL_REVIEW_ENABLED` remains enabled;
automatic OCR error fallback remains disabled. The text-only provider migration
does not replace this independent GPT route.

```dotenv
PRIMARY_MODEL=deepseek-flash
PRIMARY_MODEL_PROVIDER=openai_compatible
PRIMARY_MODEL_URL=https://api.deepseek.com
PRIMARY_MODEL_API_KEY_ENV=DEEPSEEK_APIKEY
PRIMARY_MODEL_SOURCE_LABEL=DeepSeek official Flash
AUXILIARY_MODEL=
MODEL_FALLBACK_ENABLED=false
```

Set the referenced credential privately. `VICE_MODEL` retains the same official
Flash destination but is disabled because retrying an identical route adds no
independent fallback. Existing request deadlines, thinking settings, bounded
repairs and background scheduling remain in effect. This does not establish
official-provider outage redundancy.

The bot environment no longer contains the unused OpenCode gateway credential.
`opencode2api.service` is stopped and disabled. Historical deployment templates,
test fixtures and incident records remain available; they do not issue requests.
Do not restart the retired gateway as automatic failure recovery.

## Verification and operations

Before restarting the bot, validate the canonical loader and environment aliases,
then test short invented plain, native-tool and tool-result completions using the
existing clients and `endpoint_test` usage purpose. Never use group history or QQ
test sends for a routing smoke check. Inspect content-safe queue and in-flight
counters and wait for existing replies before restarting `qq-bot.service`.

After restart, verify `/health`, the live process route, `/admin/api-status`,
OneBot connection and unchanged private/proactive/experiment switches. A passing
provider probe demonstrates availability at that moment, not sustained quality.

Rollback uses a private mode-0600 snapshot of changed environment fields in an
ignored mode-0700 backup directory. Restore only this change's fields, preserving
newer unrelated configuration. Re-enabling OpenCode would reverse the user's
current provider choice and is not an automatic rollback action.
