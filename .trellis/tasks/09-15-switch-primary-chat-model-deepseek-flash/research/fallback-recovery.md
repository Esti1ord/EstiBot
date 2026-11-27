# DeepSeek Fallback Recovery

## Trigger and Scope

After the primary route was moved to DeepSeek Flash, the live service showed
intermittent `malformed_response` results for non-visible background/context
tasks. The existing fallback route then returned `http_status`, leaving no
recovery path for a primary empty response. This recovery changes only the
text fallback route; Flash remains the primary conversation model.

## Root Cause

The running service correctly loaded the primary official DeepSeek route and
used the configured DeepSeek key variable. Direct-reply telemetry contained a
successful primary result. The failures were instead the existing distinct
fallback route still targeting its old provider identity. A provider model-list
query established that both `deepseek-flash` and `deepseek-v4-pro` are valid
models for the supplied official key.

## Resolution

The local ignored deployment configuration now has a distinct fallback route:

* model: `deepseek-v4-pro`
* provider: `openai_compatible`
* endpoint: `https://api.deepseek.com`
* API-key variable name: `DEEPSEEK_APIKEY`

The historical raw fallback-key alias was preserved but the canonical explicit
key-variable setting was added, so the routing loader deterministically selects
`DEEPSEEK_APIKEY`. No key value, chat content, prompt, or model output was
recorded.

## Verification

* One bounded fixed-prompt probe returned a nonempty result from v4 Pro.
* `qq-bot.service` (the live bridge unit) was restarted and passed `/health`.
* A post-restart process inspection confirmed both route identities, their
  official endpoint predicate, distinctness, and selected key-variable name.
* Focused routing tests passed: 40 tests.

## Rollback

Restore the previous `VICE_MODEL`, `VICE_MODEL_PROVIDER`, `VICE_MODEL_URL`,
and `VICE_MODEL_API_KEY_ENV` deployment values, then restart `qq-bot.service`.
The primary Flash route is independent and remains unchanged by that rollback.
