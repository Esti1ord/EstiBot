# Primary DeepSeek Flash Route Verification

## Scope

This deployment-only change switches the canonical primary text route to the
official DeepSeek OpenAI-compatible endpoint. It does not affect OCR/image
recognition, fallback routing, direct overrides, prompts, participation, or
outbound sending behavior.

## Existing Route Contract

`model_routing.load_model_routing_config()` resolves primary text configuration
from the canonical `PRIMARY_MODEL*` keys. `PRIMARY_MODEL_URL` has precedence
over `PRIMARY_MODEL_BASE_URL`; a populated historical URL must therefore be
updated or cleared when changing endpoints. The OpenAI-compatible text client
performs Bearer authentication by reading only the configured environment
variable at request time.

## Applied Configuration

The ignored local `.env` now resolves to:

* model: `deepseek-flash`
* provider: `openai_compatible`
* endpoint: `https://api.deepseek.com`
* API-key variable name: `DEEPSEEK_APIKEY`

The API-key value was never read, recorded, printed, or committed. A validation
process reported only a boolean confirming that the variable is populated.

## Validation

* An isolated configuration-loader process resolved the four settings above.
* `tests/test_config_utils_module.py`, `tests/test_model_client_module.py`, and
  `tests/test_text_transport_http.py` passed: 40 tests.
* `git diff --check` passed.
* The user service `qq-hermes-bridge.service` was inactive at verification time,
  so no restart was performed. The route will be loaded on the next start.

## Rollback

Restore the previous `PRIMARY_MODEL`, `PRIMARY_MODEL_PROVIDER`,
`PRIMARY_MODEL_URL`, and `PRIMARY_MODEL_API_KEY_ENV` values in the local
deployment `.env`, then restart the bridge if it is running.
