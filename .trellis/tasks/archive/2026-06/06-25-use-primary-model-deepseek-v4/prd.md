# Use PRIMARY_MODEL DeepSeek V4

## Goal

Make the chatbot's primary text model use the newly added `.env` variables `PRIMARY_MODEL_APIKEY` and `PRIMARY_MODEL_URL`, with the primary model set to `deepseekv4`.

## Requirements

* Add `PRIMARY_MODEL_URL` as a primary text provider URL alias with precedence before existing `PRIMARY_CHAT_MODEL_*` URL aliases.
* Add `PRIMARY_MODEL_APIKEY` as a raw primary text API key alias; config must pass the env var name, not the secret value.
* Switch the default primary chat model from `deepseekv4flash` to `deepseekv4`.
* Preserve existing `PRIMARY_CHAT_MODEL_*`, `CUSTOM_*`, and `HERMES_*` compatibility aliases.
* Do not read, print, log, or commit `.env` secret values.

## Acceptance Criteria

* [ ] `load_config(...).hermes_model` defaults to `deepseekv4` when no model env is set.
* [ ] `PRIMARY_MODEL_URL` is used for the primary text provider URL when set.
* [ ] `PRIMARY_MODEL_APIKEY` resolves as the API key env name, not the key value.
* [ ] Existing canonical and legacy aliases continue to work.
* [ ] Focused config tests and syntax checks pass.

## Definition of Done

* Tests added/updated.
* `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
* Relevant pytest subset passes.
* No secrets printed or committed.

## Technical Approach

Update the shared env alias definitions in `qq_hermes_bridge/config_utils.py`, so both `qq_hermes_bridge/runtime.py` and `qq_hermes_bridge/config.py` inherit the same behavior. Add regression coverage in config tests.

## Decision (ADR-lite)

**Context**: The bridge already centralizes primary text env alias resolution in `config_utils.py` and both runtime/config consume those constants.

**Decision**: Extend the existing primary text alias lists instead of adding runtime-specific branching.

**Consequences**: Keeps one source of truth and avoids diverging behavior between typed config and runtime globals.

## Out of Scope

* Editing `.env` or exposing its values.
* Changing fallback/vice model behavior.
* Changing OCR model behavior.

## Technical Notes

* Relevant specs read: backend directory structure, backend error handling, shared code reuse guide.
* Existing code already supports raw API key env detection via `api_key_env_name_from_groups()`.
