# Switch primary chat model to DeepSeek Flash

## Goal

Route the bot's primary conversation generation through the official DeepSeek
OpenAI-compatible endpoint using the locally supplied DeepSeek API key and the
`deepseek-flash` model.

## Requirements

* Set the primary text model to `deepseek-flash` in the ignored local `.env`.
* Use the OpenAI-compatible provider and official `https://api.deepseek.com`
  base URL.
* Pass only the environment-variable name `DEEPSEEK_APIKEY` to the routing
  layer; never copy, print, log, or commit its value.
* Leave fallback text, direct overrides, OCR/image routing, group overrides,
  prompt behavior, and reply behavior unchanged.

## Acceptance Criteria

* [ ] The resolved primary routing configuration reports model
  `deepseek-flash`, provider `openai_compatible`, the official endpoint, and
  API-key environment name `DEEPSEEK_APIKEY`.
* [ ] The API-key value is absent from diffs, logs, test output, and task
  records.
* [ ] Existing focused routing tests pass.

## Technical Approach

Use the existing `PRIMARY_MODEL*` canonical configuration keys consumed by
`model_routing.load_model_routing_config()`. No application-code change is
needed because the existing OpenAI-compatible text client already applies
Bearer authentication by looking up the configured environment variable only at
call time.

## Decision (ADR-lite)

**Context:** A DeepSeek official API key is present in the deployment-only
`.env`, while the prior primary route used another custom provider.

**Decision:** Change only the canonical primary route to `deepseek-flash` at
the official OpenAI-compatible endpoint and refer to `DEEPSEEK_APIKEY` by name.

**Consequences:** The change is immediately reversible by restoring the four
primary-route values. Existing failure and distinct-fallback behavior remains
owned by the current routing layer.

## Out of Scope

* Modifying fallback or direct model routing.
* Changing OCR/image recognition configuration.
* Adding a provider adapter, logging, or a secret to tracked files.

## Technical Notes

* `qq_hermes_bridge/model_routing.py` is the routing source of truth.
* `qq_hermes_bridge/model_client.py` already supports OpenAI-compatible text
  HTTP requests.
* The local `.env` inspection was value-redacted; only the key name
  `DEEPSEEK_APIKEY` was observed.
