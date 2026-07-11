# Error Handling

> How errors are handled in this project.

---

## Overview

Backend error handling should keep QQ-facing output short and safe while preserving
low-cardinality runtime metadata for diagnosis. Provider/env alias resolution is
part of that contract: the bridge must resolve model/provider env aliases
predictably, fall back safely, and never log prompts, raw model output, OCR text,
provider base URLs, API key env names/values, image URLs, or full provider
responses.

---

## Error Types

- **Hermes text generation failure**: subprocess launch failure, timeout, nonzero
  exit, unknown/invalid provider identifier, missing/invalid group session, or
  empty model output.
- **OCR provider failure**: image fetch failure, external provider error, skipped
  provider, malformed provider response, missing model/base URL/API-key env name,
  or missing API key value.
- **Configuration precedence failure**: wrong alias wins, vice/fallback config is
  accidentally treated as the default primary path, or a raw API key value is
  copied instead of passing its env var name through the runtime.
- **OneBot send failure**: failed outbound HTTP response or exception while
  sending the final QQ message.

---

## Error Handling Patterns

### Scenario: Provider/env alias precedence and fallback for text and OCR

#### 1. Scope / Trigger

- Trigger: changing text/OCR env resolution, per-group text routing, Hermes CLI
  `--provider` values, OCR provider wiring, provider fallback behavior, direct
  generation failure notices, or related logging/runtime stats.
- Why: alias precedence now decides which provider/model actually runs. Wrong
  precedence silently routes traffic to the wrong provider, suppresses fallback,
  or leaks secrets during outage debugging.

#### 2. Signatures

Runtime globals in `qq_hermes_bridge/runtime.py`:

```python
TEXT_MODEL_TRANSPORT: str
HERMES_MODEL: str
HERMES_PROVIDER: str
HERMES_PROVIDER_BASE_URL: str
HERMES_API_KEY_ENV: str
HERMES_FALLBACK_ENABLED: bool
HERMES_FALLBACK_MODEL: str
HERMES_FALLBACK_PROVIDER: str
HERMES_FALLBACK_PROVIDER_BASE_URL: str
HERMES_FALLBACK_API_KEY_ENV: str
HERMES_MODEL_BY_GROUP: dict[int, str]
HERMES_PROVIDER_BY_GROUP: dict[int, str]
OCR_PROVIDER: str
OCR_MODEL: str
OCR_HERMES_PROVIDER: str
OCR_PROVIDER_BASE_URL: str
OCR_API_KEY_ENV: str
OCR_FALLBACK_ENABLED: bool
OCR_FALLBACK_PROVIDER: str
OCR_FALLBACK_MODEL: str
OCR_FALLBACK_HERMES_PROVIDER: str
OCR_FALLBACK_PROVIDER_BASE_URL: str
OCR_FALLBACK_API_KEY_ENV: str
OCR_EXTERNAL_PROVIDER_ALLOWED: bool
DIRECT_FAST_MODEL_ALIAS: str
DIRECT_STRONG_MODEL_ALIAS: str
DIRECT_CHAT_MODEL_PROVIDER: str
DIRECT_CHAT_MODEL_BASE_URL: str
DIRECT_CHAT_MODEL_API_KEY_ENV: str
DIRECT_MODEL_TIMEOUT_SECONDS: int
DIRECT_MAX_OUTPUT_CHARS: int
DIRECT_GENERATION_FAILURE_NOTICE: str
```

Runtime/config helper signatures:

```python
@dataclass(frozen=True)
class ModelRoutingConfig:
    text_model_transport: str
    primary_model: str
    primary_provider: str
    primary_base_url: str
    primary_api_key_env: str
    fallback_model: str
    fallback_provider: str
    direct_fast_model_alias: str
    direct_strong_model_alias: str
    primary_image_model: str
    primary_image_provider: str
    fallback_image_model: str
    fallback_image_provider: str
    # Additional URL/API/group/direct/Hermes-provider fields omitted here.

def load_model_routing_config() -> ModelRoutingConfig: ...
def normalize_text_model_transport(value: object) -> str: ...
def env_first(*names: str, default: str = "") -> str: ...
def env_name_if_set(*names: str) -> str: ...
def hermes_model_for_group(group_id: int | None) -> str: ...
def hermes_provider_for_group(group_id: int | None) -> str: ...
def text_model_http_config(
    *,
    provider: str,
    model: str,
    base_url: str,
    api_key_env: str,
) -> dict[str, str] | None: ...
def primary_text_http_config_for_group(group_id: int | None = None) -> dict[str, str] | None: ...
def direct_text_http_config_for_group(group_id: int | None = None, *, strong: bool = False) -> dict[str, str] | None: ...
def direct_model_for_group(group_id: int | None, *, strong: bool = False) -> str: ...
def direct_profile_for_intent(intent: dict[str, Any], *, media_context: Any = None) -> str: ...
def fallback_text_http_config() -> dict[str, str] | None: ...
def run_text_http_result(
    prompt: str,
    *,
    config: dict[str, str],
    group_id: int | None = None,
    purpose: str = "unknown",
    phase: str = "primary",
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
) -> dict[str, Any]: ...
def hermes_fallback_available(
    group_id: int | None = None,
    *,
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
) -> bool: ...
def run_hermes_fallback_result(
    prompt: str,
    group_id: int | None = None,
    *,
    purpose: str = "unknown",
    primary_reason: str = "",
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
) -> dict[str, Any] | None: ...
def run_direct_hermes_raw(
    prompt: str,
    group_id: int | None = None,
    *,
    use_group_session: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> str: ...
def run_direct_hermes_raw_result(
    prompt: str,
    group_id: int | None = None,
    *,
    use_group_session: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> dict[str, Any]: ...
def build_ocr_provider() -> vision.VisionProvider: ...
def build_ocr_fallback_provider() -> vision.VisionProvider: ...
def classify_hermes_vision_failure(stdout: str, stderr: str) -> str: ...
async def recognize_image_with_fallback(
    fetched: media_fetch.MediaFetchResult,
    primary_provider: vision.VisionProvider,
) -> media.MediaRecognition: ...
def direct_failure_notice_for_event(event: dict[str, Any]) -> str: ...
```

#### 3. Contracts

Text generation env precedence:

| Setting | Resolution order | Contract |
|---|---|---|
| Primary text model | `PRIMARY_MODEL` → `PRIMARY_CHAT_MODEL` → `HERMES_MODEL` → `deepseekv4` | Default groups use this resolved value unless `HERMES_MODEL_BY_GROUP[group_id]` overrides it |
| Primary text provider | `PRIMARY_MODEL_PROVIDER` → `PRIMARY_CHAT_MODEL_PROVIDER` → `HERMES_PROVIDER` → `custom` | OpenAI-compatible direct HTTP is allowed for supported aliases when URL/API env are configured; otherwise this is passed to Hermes CLI after safe alias normalization |
| Primary text URL | `PRIMARY_MODEL_URL` → `PRIMARY_MODEL_BASE_URL` → `PRIMARY_CHAT_MODEL_URL` → `PRIMARY_CHAT_MODEL_BASE_URL` → `CUSTOM_CHAT_MODEL_URL` → `CUSTOM_CHAT_MODEL_BASE_URL` → `CUSTOM_PROVIDER_URL` → `CUSTOM_PROVIDER_BASE_URL` → `HERMES_PROVIDER_BASE_URL` | Enables OpenAI-compatible direct HTTP for supported providers; custom-channel aliases are compatibility fallback only after canonical `PRIMARY_MODEL_*` / `PRIMARY_CHAT_*`; never log it |
| Primary text API key env name | raw primary model alias first (`PRIMARY_MODEL_APIKEY`, returning the env var name `PRIMARY_MODEL_APIKEY`), then explicit/raw primary model group (`PRIMARY_MODEL_API_KEY_ENV`, then raw-name detection on `PRIMARY_MODEL_API_KEY` / `PRIMARY_MODEL_API`), then explicit/raw primary chat group (`PRIMARY_CHAT_MODEL_API_KEY_ENV`, then raw-name detection on `PRIMARY_CHAT_MODEL_API_KEY` / `PRIMARY_CHAT_MODEL_API`) → explicit/raw custom-channel group (`CUSTOM_CHAT_MODEL_API_KEY_ENV` / `CUSTOM_PROVIDER_API_KEY_ENV` / `CUSTOM_API_KEY_ENV`, then raw-name detection on `CUSTOM_CHAT_MODEL_API_KEY` / `CUSTOM_CHAT_MODEL_API` / `CUSTOM_PROVIDER_API_KEY` / `CUSTOM_PROVIDER_API` / `CUSTOM_API_KEY` / `CUSTOM_API`) → explicit/raw legacy group (`HERMES_API_KEY_ENV`, then `HERMES_API_KEY`) | Pass the env var name into the HTTP helper; do not copy or log the secret value |
| Fallback text model | `VICE_MODEL` → `VICE_CHAT_MODEL` → `HERMES_FALLBACK_MODEL` → `deepseekv4flash` | Used only for retry after primary failure/empty output |
| Fallback text provider | `VICE_MODEL_PROVIDER` → `VICE_CHAT_MODEL_PROVIDER` → `HERMES_FALLBACK_PROVIDER` → `custom` | Default fallback uses the same local custom provider identifier; legacy display label `官方` is normalized to Hermes provider `deepseek` when explicitly configured |
| Fallback text URL | `VICE_MODEL_URL` → `VICE_MODEL_BASE_URL` → `VICE_CHAT_MODEL_URL` → `VICE_CHAT_MODEL_BASE_URL` → `HERMES_FALLBACK_PROVIDER_BASE_URL` | Enables OpenAI-compatible fallback HTTP for supported providers; never log it |
| Fallback text API key env name | explicit/raw vice model group (`VICE_MODEL_API_KEY_ENV`, then raw-name detection on `VICE_MODEL_API_KEY` / `VICE_MODEL_API`), then explicit/raw vice chat group (`VICE_CHAT_MODEL_API_KEY_ENV`, then raw-name detection on `VICE_CHAT_MODEL_API_KEY` / `VICE_CHAT_MODEL_API`) → legacy group (`HERMES_FALLBACK_API_KEY_ENV`, then raw-name detection on `HERMES_FALLBACK_API_KEY`) | Pass the env var name into the HTTP helper; do not copy or log the secret value |
| Per-group model override | `HERMES_MODEL_BY_GROUP[group_id]` | Overrides the primary text model for that group only |
| Direct fast model alias | `DIRECT_FAST_MODEL_ALIAS` → empty | Optional model override for direct replies only; empty keeps normal primary/group model routing |
| Direct strong model alias | `DIRECT_STRONG_MODEL_ALIAS` → empty | Optional model-only override for strong direct replies: reply-to-bot and media/OCR-dependent direct intents; empty keeps normal direct routing unchanged |
| Direct text provider | `DIRECT_CHAT_MODEL_PROVIDER` → primary/group provider | Optional direct-only provider override; empty inherits normal primary/group provider |
| Direct text URL | `DIRECT_CHAT_MODEL_URL` → `DIRECT_CHAT_MODEL_BASE_URL` → empty | Enables direct-only OpenAI-compatible HTTP only with supported provider and API-key env name; never log it |
| Direct text API key env name | explicit `DIRECT_CHAT_MODEL_API_KEY_ENV`, else raw-name detection on `DIRECT_CHAT_MODEL_API_KEY` / `DIRECT_CHAT_MODEL_API` | Pass the env var name into the HTTP helper; do not copy or log the secret value |
| Direct timeout/output cap | `DIRECT_MODEL_TIMEOUT_SECONDS` / `DIRECT_MAX_OUTPUT_CHARS` → `0` | `0` inherits normal `HERMES_TIMEOUT` / `MAX_REPLY_CHARS`; nonzero applies only to direct generation |

OCR env precedence:

| Setting | Resolution order | Contract |
|---|---|---|
| Primary OCR provider | `PRIMARY_IMAGE_MODEL_PROVIDER` → `PRIMARY_OCR_MODEL_PROVIDER` → `IMAGE_MODEL_PROVIDER` → `OCR_PROVIDER` → `custom` | The primary image slot is canonical; OCR/image legacy names remain compatible as fallback aliases |
| Primary OCR model | `PRIMARY_IMAGE_MODEL` → `PRIMARY_OCR_MODEL` → `IMAGE_MODEL` → `OCR_MODEL` → `mimo` | Used for model-backed OCR providers; builders never inherit the text model |
| Primary OCR Hermes inference provider | `PRIMARY_IMAGE_MODEL_HERMES_PROVIDER` → `PRIMARY_OCR_MODEL_HERMES_PROVIDER` → `IMAGE_MODEL_HERMES_PROVIDER` → `OCR_HERMES_PROVIDER` → empty | Applies only when the bridge OCR adapter is Hermes. Empty lets Hermes resolve the inference provider from the OCR model; never inherit text `HERMES_PROVIDER` implicitly |
| Primary OCR URL | `PRIMARY_IMAGE_MODEL_URL` → `PRIMARY_IMAGE_MODEL_BASE_URL` → `PRIMARY_OCR_MODEL_URL` → `PRIMARY_OCR_MODEL_BASE_URL` → `IMAGE_MODEL_URL` → `IMAGE_MODEL_BASE_URL` → `OCR_PROVIDER_BASE_URL` | Provider root or `/chat/completions` endpoint; never log it |
| Primary OCR API key env name | explicit/raw primary image group (`PRIMARY_IMAGE_MODEL_API_KEY_ENV`, then raw-name detection on `PRIMARY_IMAGE_MODEL_API_KEY` / `PRIMARY_IMAGE_MODEL_API`), then explicit/raw primary OCR group (`PRIMARY_OCR_MODEL_API_KEY_ENV`, then raw-name detection on `PRIMARY_OCR_MODEL_API_KEY` / `PRIMARY_OCR_MODEL_API`), then image/legacy group (`IMAGE_MODEL_API_KEY_ENV` / `OCR_API_KEY_ENV`, then raw-name detection on `IMAGE_MODEL_API_KEY` / `IMAGE_MODEL_API` / `OCR_API_KEY`) | Pass the env var name into the provider; do not copy or log the secret value |
| Fallback OCR provider | `VICE_IMAGE_MODEL_PROVIDER` → `VICE_OCR_MODEL_PROVIDER` → `OCR_FALLBACK_PROVIDER` → `custom` | Used only after non-`ok` primary OCR result and only when external providers are allowed |
| Fallback OCR model | `VICE_IMAGE_MODEL` → `VICE_OCR_MODEL` → `OCR_FALLBACK_MODEL` → `gpt-5.4` | Used only for OCR fallback |
| Fallback OCR Hermes inference provider | `VICE_IMAGE_MODEL_HERMES_PROVIDER` → `VICE_OCR_MODEL_HERMES_PROVIDER` → `OCR_FALLBACK_HERMES_PROVIDER` → empty | Applies only to a Hermes fallback adapter and is independent from the primary OCR and text providers |
| Fallback OCR URL | `VICE_IMAGE_MODEL_URL` → `VICE_IMAGE_MODEL_BASE_URL` → `VICE_OCR_MODEL_URL` → `VICE_OCR_MODEL_BASE_URL` → `OCR_FALLBACK_PROVIDER_BASE_URL` | Provider root or `/chat/completions` endpoint; never log it |
| Fallback OCR API key env name | explicit/raw vice image group (`VICE_IMAGE_MODEL_API_KEY_ENV`, then raw-name detection on `VICE_IMAGE_MODEL_API_KEY` / `VICE_IMAGE_MODEL_API`), then explicit/raw vice OCR group (`VICE_OCR_MODEL_API_KEY_ENV`, then raw-name detection on `VICE_OCR_MODEL_API_KEY` / `VICE_OCR_MODEL_API`), then legacy group (`OCR_FALLBACK_API_KEY_ENV`, then raw-name detection on `OCR_FALLBACK_API_KEY`) | Pass the env var name into the provider; do not copy or log the secret value |

Behavior contracts:

- `TEXT_MODEL_TRANSPORT=http` is strict: all bot text generation uses the
  configured OpenAI-compatible HTTP primary/fallback routes. Missing HTTP
  configuration returns `http_config_missing`; primary/fallback/direct/retry,
  proactive, summary, and test text paths must never execute `hermes chat`,
  bootstrap/continue a Hermes session, or compact a Hermes session.
- `TEXT_MODEL_TRANSPORT=auto` preserves compatibility: use HTTP when complete,
  otherwise the historical Hermes CLI/session path may run.
- Strict HTTP transport disables effective Hermes group sessions and session
  autocompaction in runtime and admin state. The configured raw
  session preference may be retained separately, but it is not effective while
  strict HTTP transport is active.
- Text transport does not control OCR. `PRIMARY_IMAGE_MODEL_PROVIDER=hermes`
  may continue using `HermesVisionProvider` independently.
- `qq_hermes_bridge.model_routing.load_model_routing_config()` is the only
  model-route env parser used by production runtime.
  It owns primary/fallback text, per-group overrides, direct fast/strong routing,
  and primary/fallback OCR routing. Do not repeat those `env_first()` / API-env
  resolution chains in `runtime.py`.
- Maintained `.env` files use four canonical daily model slots:
  `PRIMARY_MODEL`, `VICE_MODEL`, `PRIMARY_IMAGE_MODEL`, and
  `VICE_IMAGE_MODEL`. Their matching canonical provider/URL/API families should
  be kept in the same model-routing block. Compatibility aliases remain
  supported but should be empty when a canonical slot is maintained.
- `runtime.py` initializes `MODEL_ROUTING_CONFIG` once and copies its resolved
  values into the historical uppercase globals. Those globals remain
  monkeypatch-compatible for legacy tests and the `bridge.py` exec namespace.
- Groups not listed in `HERMES_MODEL_BY_GROUP` / `HERMES_PROVIDER_BY_GROUP`
  use the resolved primary text block. They do not inherit the vice/fallback
  block for normal traffic.
- If only one per-group text override exists, override only that field and keep
  the other field from the resolved primary text block.
- Hermes CLI provider names must be Hermes-known identifiers after safe alias
  normalization. Legacy display label `官方` maps to `deepseek`; other unknown
  labels cause a nonzero Hermes run, may trigger fallback, and must not be
  documented as valid active `*_PROVIDER` values unless Hermes is configured to
  recognize them.
- OpenAI-compatible text providers use direct HTTP only when provider is a
  supported direct alias and both provider URL and API-key env name are present.
  Missing URL/model/API config must return safe low-cardinality reasons without
  leaking prompt, URL, API env name/value, response body, or model output.
- Direct HTTP URL normalization may append `/chat/completions`; the raw provider
  base URL must never appear in logs, runtime stats, metrics, or QQ-visible
  messages.
- Direct HTTP request payloads may include the prompt and image/OCR content only
  in the outbound provider request. Logs/stats/results must contain booleans,
  lengths, status/reason, purpose/phase, and durations only.
- `run_hermes_raw_result()` attempts the active primary path first: direct HTTP
  when fully configured, otherwise Hermes CLI/session. Fallback is attempted when
  the primary path fails, times out, returns nonzero/HTTP error, has malformed
  response, or returns empty output.
- Text fallback must run with `use_group_session=False`; do not continue or
  mutate the primary group session during outage recovery.
- Text fallback is skipped when the fallback `(model, normalized provider,
  base_url, api_key_env)` matches the active primary identity after per-group
  overrides and provider normalization.
- `build_ocr_provider()` / `build_ocr_fallback_provider()` must pass API key env
  names into runtime vision providers. The bridge must not rewrite/copy secret
  values into new env vars, config fields, logs, or metrics.
- OpenAI-compatible HTTP OCR is the canonical image route and uses
  `OpenAICompatibleVisionProvider`; `ModelVisionProvider` is a temporary import
  alias only. Its model, URL, and API-key env name come exclusively from the
  resolved image configuration and never fall back to the text model/provider.
- `OCR_PROVIDER=hermes` selects the legacy Hermes CLI adapter only. It must not reuse
  the text generation `HERMES_PROVIDER`; leave `OCR_HERMES_PROVIDER` empty for
  model-based auto resolution or set the dedicated OCR override explicitly.
  Primary and fallback OCR Hermes overrides are independent and participate in
  fallback identity comparison only for Hermes adapters.
- Primary/fallback OCR provider construction must still obey
  `OCR_EXTERNAL_PROVIDER_ALLOWED`. If the gate is off, external provider builds
  return `NoopVisionProvider`.
- `recognize_image_with_fallback()` runs fallback when primary recognition
  returns any non-`ok` status, including `error` and `skipped`. If fallback also
  fails, downstream OCR context degrades to placeholders rather than fabricating
  text.
- Hermes nonzero stdout/stderr may be inspected in memory only to produce safe
  low-cardinality reasons such as `missing_credentials`,
  `provider_unavailable`, or `hermes_nonzero`. Raw diagnostics must not be
  returned, logged, persisted, or emitted to metrics.
- Hermes exit code 0 with no usable output after removing session metadata is
  `empty_output`, not success, so fallback remains available.
- The process-local OCR cache stores only successful recognition results.
  Provider errors, skipped results, and empty output must be retried rather than
  cached for `OCR_CACHE_TTL_SECONDS`.
- Direct fast-lane overrides are direct-only. Empty `DIRECT_*` values must preserve
  the legacy direct path and must not change proactive replies, summaries, commands,
  OCR, or generic Hermes calls.
- `DIRECT_STRONG_MODEL_ALIAS`, when non-empty, may override only the model for
  strong direct replies: reply-to-bot direct intents and direct intents with
  current or quoted media/OCR context. Standard @/name direct replies continue
  using the normal direct model selection. The strong lane must keep active
  provider, provider base URL, API-key env name, group-session behavior, timeout,
  output cap, and fallback config unchanged.
- Direct fast/strong runtime stats and admin state may expose safe booleans and
  low-cardinality profile labels such as `standard` / `strong`; they must not log
  model aliases, provider URLs, API-key env names, prompt text, raw chat, OCR text,
  or model outputs.

Direct visible failure contract:

```python
DIRECT_GENERATION_FAILURE_NOTICE == "没有油烧了谁给我加加油"
```

When direct generation still fails after primary + fallback + empty-output retry,
`process_direct_reply_intent()` sends `direct_failure_notice_for_event(event)`
instead of exposing provider details or rotating raw provider errors.

#### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| `TEXT_MODEL_TRANSPORT=http` and primary HTTP config is complete | Call primary HTTP directly; never invoke CLI/session helpers |
| Strict HTTP primary fails and fallback HTTP config is complete | Call fallback HTTP only |
| Strict HTTP primary or fallback URL/API config is missing | Return safe `http_config_missing`; never fall back to CLI |
| Strict HTTP direct reply produces empty output and retries | Retry through HTTP only |
| Strict HTTP mode with `HERMES_GROUP_SESSIONS_ENABLED=true` | Effective session and autocompact state is false |
| Strict HTTP text mode with Hermes OCR provider | Text uses HTTP; OCR remains Hermes-backed |
| `TEXT_MODEL_TRANSPORT=auto` with incomplete HTTP config | Preserve the legacy CLI compatibility path |
| A canonical model slot and one or more compatibility aliases are all non-empty | Use the canonical slot |
| `.env.example` is validated | Every key appears once; only the four canonical daily model slots have non-empty model defaults |
| `PRIMARY_MODEL` / `PRIMARY_CHAT_MODEL` and `HERMES_MODEL` are all set | Use `PRIMARY_MODEL` |
| `PRIMARY_MODEL_PROVIDER` / `PRIMARY_CHAT_MODEL_PROVIDER` and `HERMES_PROVIDER` are all set | Use `PRIMARY_MODEL_PROVIDER` |
| `CUSTOM_CHAT_MODEL_*` / `CUSTOM_PROVIDER_*` and `HERMES_*` text URL/API aliases are both set | Use the custom-channel aliases for primary direct HTTP config, because they are more specific than legacy Hermes aliases |
| `PRIMARY_MODEL_*` / `PRIMARY_CHAT_MODEL_*` and custom-channel text URL/API aliases are both set | Use the canonical `PRIMARY_MODEL_*` / `PRIMARY_CHAT_MODEL_*` aliases |
| `VICE_CHAT_MODEL` and `HERMES_FALLBACK_MODEL` are both set | Use `VICE_CHAT_MODEL` |
| Neither vice alias nor legacy text fallback is set | Use hard-coded text fallback defaults `deepseekv4flash` / `custom` |
| Primary text provider is direct-compatible but URL or API env is missing | Use Hermes CLI path rather than direct HTTP |
| Primary direct HTTP helper returns HTTP status / invalid JSON / malformed response / empty text | Return a safe reason, omit prompt/URL/API env/response body/output, then try fallback when enabled |
| `官方` is configured as fallback text provider | Normalize to Hermes provider `deepseek` before CLI invocation and fallback identity comparison |
| Group id is absent from both text override maps | Use the resolved primary text block |
| Group id is present only in `HERMES_MODEL_BY_GROUP` | Override model only; keep provider from the resolved primary block |
| Active text provider label is unknown to Hermes CLI | Hermes run returns nonzero; safe logs/stats only; normal fallback/visible-failure rules continue |
| Primary Hermes subprocess returns nonzero / launch error / timeout / empty output | Try fallback no-session command when available |
| Fallback text identity equals active per-group primary identity after provider/base-url/API-env normalization | Skip fallback to avoid retrying the same outage |
| Raw OCR key env like `PRIMARY_OCR_MODEL_API` is set | Store/pass the env var name `PRIMARY_OCR_MODEL_API`, not the secret value |
| Explicit `PRIMARY_OCR_MODEL_API_KEY_ENV` and raw `PRIMARY_OCR_MODEL_API` are both set | Use the explicit env-name value |
| `PRIMARY_IMAGE_MODEL_*` / `PRIMARY_OCR_MODEL_*` and legacy `OCR_*` values are both set | Use the primary image/OCR alias chain |
| `VICE_IMAGE_MODEL_*` / `VICE_OCR_MODEL_*` and legacy `OCR_FALLBACK_*` values are both set | Use the vice image/OCR alias chain |
| Hermes OCR adapter is selected and no OCR Hermes provider override is set | Omit `--provider`; do not pass text `HERMES_PROVIDER` |
| Primary/fallback use the same Hermes OCR model but different dedicated inference providers | Treat them as distinct identities and allow fallback |
| `OCR_EXTERNAL_PROVIDER_ALLOWED=false` | Build no external primary/fallback OCR provider |
| Primary OCR provider returns `ok` | Do not run OCR fallback |
| Primary OCR provider returns `error` or `skipped` | Try OCR fallback if available |
| Hermes exits nonzero with a missing-key or HTTP 503 diagnostic on stdout | Return a safe normalized category and omit raw stdout/stderr |
| Hermes exits 0 with only `session_id` metadata | Return `empty_output`, run fallback if available, and do not cache it |
| OCR returns `error` during a transient outage | Do not cache the failure; a later request retries provider execution |
| Direct fast/strong aliases are unset or `0` | Normal direct replies preserve legacy routing, timeout, and output cap semantics |
| `DIRECT_STRONG_MODEL_ALIAS` is set and direct intent replies to the bot or carries current/quoted media/OCR context | Override only the active direct model; keep provider/base-url/API-env/session/fallback unchanged |
| `DIRECT_STRONG_MODEL_ALIAS` is set but direct intent is a standard @/name text reply | Ignore the strong alias and use normal direct model selection |
| Direct fast/strong observability is emitted | Logs/runtime stats/admin state expose only configured booleans, timeout/output caps, and low-cardinality profile labels; no model alias, URL, API env name, prompt, raw chat, OCR text, or output |
| OCR provider/fallback fails | Logs/stats omit OCR text, provider URL, API key env names/values, and raw provider payloads |

#### 5. Good/Base/Bad Cases

- Good: `PRIMARY_MODEL` / `PRIMARY_MODEL_PROVIDER` and legacy
  `HERMES_*` are both present; runtime uses the primary aliases, while
  `HERMES_MODEL_BY_GROUP` changes only the targeted group.
- Good: `runtime.py` consumes one shared loader; changing
  `PRIMARY_IMAGE_MODEL` changes `OCR_MODEL` after restart.
- Good: strict HTTP primary fails, HTTP fallback succeeds, and a test makes
  `subprocess.run` raise if any CLI call is attempted.
- Good: primary text provider is `custom`, URL/API env are configured, and the
  runtime uses direct HTTP with logs containing only status/reason, booleans,
  lengths, purpose/phase, and duration.
- Good: fallback text provider is legacy label `官方`; runtime sends Hermes CLI
  `--provider deepseek` and compares fallback identity using `deepseek`.
- Good: `DIRECT_STRONG_MODEL_ALIAS` is set, a direct intent replies to the bot
  or includes current/quoted media, and runtime passes only the strong model alias
  while preserving the selected provider/session/fallback identity.
- Good: `PRIMARY_OCR_MODEL_API` exists in the environment; runtime passes the env
  name `PRIMARY_OCR_MODEL_API` into the vision provider and does not copy the
  secret value into config/log output.
- Good: `IMAGE_MODEL` / `IMAGE_MODEL_BASE_URL` / `IMAGE_MODEL_API` are present;
  runtime treats them as primary OCR aliases when canonical `PRIMARY_IMAGE_MODEL_*`
  and `PRIMARY_OCR_MODEL_*` values are unset.
- Good: primary and fallback both use the Hermes adapter with the same model but
  distinct dedicated OCR inference providers; a primary failure reaches fallback.
- Base: only legacy `HERMES_*`, `OCR_*`, and `OCR_FALLBACK_*` names are set;
  runtime stays compatible and fallback still works.
- Bad: setting `VICE_CHAT_MODEL` / `VICE_CHAT_MODEL_PROVIDER` and expecting all
  normal traffic to use them. The vice block is fallback-only.
- Bad: resolving model/provider/URL/API aliases again in `runtime.py`, or
  keeping conflicting non-empty canonical and compatibility
  model values in the maintained local `.env`.
- Bad: treating strict HTTP as “HTTP preferred” and silently starting Hermes CLI
  when a URL/API key is missing or an HTTP request fails.
- Bad: using a display/vendor label other than the supported `官方` alias as
  `PRIMARY_CHAT_MODEL_PROVIDER` or `VICE_CHAT_MODEL_PROVIDER` when Hermes CLI
  does not know that identifier.
- Bad: writing the actual secret into `OCR_API_KEY_ENV` or
  `OCR_FALLBACK_API_KEY_ENV`; those fields carry env var names only.
- Bad: passing text `HERMES_PROVIDER` into Hermes OCR by default, or treating an
  empty/session-only Hermes response as successful recognition.
- Bad: logging prompts, OCR text, provider base URLs, API key env names/values,
  or raw provider payloads while debugging precedence or fallback failures.

#### 6. Tests Required

- `tests/test_config_utils_module.py` must assert:
  - one shared `ModelRoutingConfig` loader drives runtime globals for text,
    group, direct, and OCR routes;
  - `.env.example` has unique keys and only four non-empty daily model slots;
  - tests remain deterministic with a populated local `.env` and when canonical
    route values are explicitly masked;
  - `TEXT_MODEL_TRANSPORT` normalizes to `http` / `auto`, and strict HTTP makes
    runtime group sessions ineffective.
- `tests/test_text_transport_http.py` must assert:
  - primary/fallback/direct/proactive/summary and direct empty-output retry use
    HTTP only while `subprocess.run`, session bootstrap, and compaction are
    forbidden;
  - missing primary/fallback HTTP config returns `http_config_missing`;
  - admin state reports `text_transport=http`, group sessions disabled, and
    session autocompaction disabled;
  - `auto` retains CLI compatibility;
  - strict text transport does not change Hermes OCR provider selection.
  - primary/vice text aliases win over legacy `HERMES_*` names, including
    `PRIMARY_MODEL` / `VICE_MODEL` precedence before `PRIMARY_CHAT_MODEL` /
    `VICE_CHAT_MODEL`;
  - primary/vice text URL and API env aliases resolve to direct HTTP config fields;
  - custom-channel text URL/API aliases resolve only after canonical `PRIMARY_MODEL_*` / `PRIMARY_CHAT_*` and before legacy `HERMES_*` aliases;
  - primary/vice image/OCR aliases win over legacy `OCR_*` / `OCR_FALLBACK_*` names;
  - `PRIMARY_IMAGE_MODEL_*` / `VICE_IMAGE_MODEL_*` take precedence over
    `PRIMARY_OCR_MODEL_*` / `VICE_OCR_MODEL_*`, while `IMAGE_MODEL_*` aliases feed
    the primary OCR block when canonical image/OCR aliases are unset;
  - raw text/OCR key envs resolve to env var names such as `PRIMARY_MODEL_APIKEY`, `PRIMARY_CHAT_MODEL_API`,
    `VICE_MODEL_API`, `VICE_CHAT_MODEL_API`, `PRIMARY_IMAGE_MODEL_API`, `PRIMARY_OCR_MODEL_API`,
    `VICE_IMAGE_MODEL_API`, and `VICE_OCR_MODEL_API`, not secret values;
  - explicit `*_API_KEY_ENV` aliases win over raw aliases within the same family;
  - primary/fallback dedicated OCR Hermes provider aliases resolve independently;
  - hard-coded text/OCR fallback defaults apply only when alias and legacy keys
    are both unset.
- `tests/test_hermes_group_sessions.py` must assert:
  - bridge import prefers primary/vice chat aliases;
  - default groups use the primary text block and `HERMES_*_BY_GROUP` only
    overrides targeted groups;
  - primary nonzero/empty output triggers a second command without `--continue`;
  - direct HTTP primary/fallback routing is used when URL/API env are configured;
  - direct HTTP fallback does not use group sessions;
  - `官方` is normalized to `deepseek` for Hermes CLI and fallback identity comparison;
  - matching primary/fallback model-provider/base-url/API-env skips fallback;
  - direct fast/strong aliases apply only to direct replies and keep default behavior unchanged when empty;
  - strong direct routing applies to reply-to-bot/media/OCR direct intents only and preserves provider/base-url/API-env/session/fallback behavior;
  - strong direct logs/runtime stats do not include prompt/model/provider URL/API env details.
- `tests/test_bridge_ocr.py` must assert:
  - primary OCR aliases win over legacy `OCR_*` settings;
  - vice OCR aliases win over legacy `OCR_FALLBACK_*` settings;
  - OCR fallback/provider wiring passes env names, not secret values;
  - Hermes OCR does not inherit text `HERMES_PROVIDER`;
  - primary/fallback Hermes OCR overrides are independent and affect fallback
    identity comparison;
  - failed/empty OCR results are not cached while successful results are cached;
  - `OCR_EXTERNAL_PROVIDER_ALLOWED=false` returns `NoopVisionProvider`;
  - OCR fallback logs omit provider URLs and API key env names.
- `tests/test_vision_module.py` must assert:
  - stdout-only missing-credential and provider-unavailable failures become safe
    low-cardinality categories without retaining raw diagnostics;
  - Hermes exit code 0 with only session metadata becomes `empty_output`.
- If the direct visible failure path changes,
  `tests/test_direct_reply_inflight.py` must still assert the exact notice
  `没有油烧了谁给我加加油` with reply/@ prefix behavior.
- Syntax and focused validation:
  ```bash
  ./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  ./venv/bin/python -m pytest tests/test_config_utils_module.py tests/test_hermes_runtime_module.py tests/test_hermes_group_sessions.py tests/test_bridge_ocr.py tests/test_direct_reply_inflight.py -q
  ```

#### 7. Wrong vs Correct

##### Wrong

```python
# Strict HTTP must not degrade into CLI.
if http_config is None:
    return run_hermes_cmd(build_hermes_cmd(prompt))

# Duplicates the model-routing parser and can drift from runtime behavior.
HERMES_MODEL = env_first("PRIMARY_MODEL", "PRIMARY_CHAT_MODEL", "HERMES_MODEL")
OCR_MODEL = env_first("PRIMARY_IMAGE_MODEL", "PRIMARY_OCR_MODEL", "OCR_MODEL")

# Gives legacy/fallback precedence over aliases and copies a secret value.
hermes_model = os.getenv("HERMES_MODEL", os.getenv("PRIMARY_CHAT_MODEL", ""))
hermes_provider = os.getenv("HERMES_FALLBACK_PROVIDER", os.getenv("HERMES_PROVIDER", ""))
ocr_api_key_env = os.getenv("PRIMARY_OCR_MODEL_API", os.getenv("OCR_API_KEY_ENV", ""))
```

##### Correct

```python
# Strict HTTP reports configuration failure and leaves CLI unreachable.
if http_config is not None:
    return run_text_http_result(prompt, config=http_config)
if text_model_http_only():
    return {"ok": False, "text": "", "reason": "http_config_missing"}

# Resolve every text/direct/OCR route once, then preserve compatibility names.
MODEL_ROUTING_CONFIG = model_routing.load_model_routing_config()
HERMES_MODEL = MODEL_ROUTING_CONFIG.primary_model
OCR_MODEL = MODEL_ROUTING_CONFIG.primary_image_model

# Pass resolved env names to providers. Do not copy secret values or pass the
# text provider into OCR unless explicitly configured as an OCR override.
```

---

## Scenario: Provider-neutral direct HTTP text client

### 1. Scope / Trigger

- Trigger: changing OpenAI-compatible text request construction, direct HTTP
  provider aliases, HTTP response parsing, or the boundary between generic
  model access and the legacy Hermes CLI/session adapter.
- Why: HTTP model generation is a service-owned capability. Keeping it inside
  `hermes_runtime.py` incorrectly couples ordinary provider access to Hermes and
  makes later search/OCR orchestration depend on a legacy runtime.

### 2. Signatures

```python
@dataclass(frozen=True)
class OpenAICompatibleTextConfig:
    base_url: str
    model: str
    api_key_env: str
    timeout: float
    max_reply_chars: int = 0

class OpenAICompatibleTextClient:
    def generate(
        self,
        prompt: str,
        *,
        config: OpenAICompatibleTextConfig,
    ) -> dict[str, Any]: ...

def provider_supports_direct_http(provider: str | None) -> bool: ...

def run_openai_compatible_chat_completion(...) -> dict[str, Any]: ...
```

The canonical implementation lives in `qq_hermes_bridge/model_client.py`.
`qq_hermes_bridge/hermes_runtime.py` owns Hermes CLI/session behavior only.

### 3. Contracts

- Direct HTTP provider aliases and capability checks belong to `model_client`.
- The request contains only `model`, one user `messages` item, and bounded
  `max_tokens`; NUL bytes are removed from the prompt before transport.
- `api_key_env` is an environment-variable name. The client reads its value at
  call time and never returns or logs the name/value.
- HTTP results use content-safe fields such as `ok`, `text`, `reason`, and an
  optional numeric `status_code`; they never contain prompt text, response
  bodies, URLs, headers, or credentials.
- Runtime HTTP primary/fallback/direct routes call `model_client` directly.
- Moving HTTP behavior must not change the legacy CLI/session fallback contract
  until that adapter is intentionally removed in a later migration.

### 4. Validation & Error Matrix

| Condition | Result |
|---|---|
| Missing base URL | `missing_base_url` |
| Missing model | `missing_model` |
| Missing API-key env name | `missing_api_key_env` |
| Named env has no value | `missing_api_key` |
| Timeout | `timeout` |
| HTTP transport error | `http_error` |
| Non-2xx response | `http_status` plus numeric status only |
| Invalid JSON | `invalid_json` |
| Missing usable completion text | `malformed_response` |
| Valid completion | `ok=true`, normalized text, empty reason |

### 5. Good/Base/Bad Cases

- Good: `runtime.run_text_http_result()` delegates to `model_client`, reuses the
  shared HTTP client, and emits only content-safe runtime metadata.
- Base: `hermes_runtime.build_hermes_cmd()` remains available temporarily for
  explicit legacy fallback but imports no HTTP client behavior.
- Bad: adding provider aliases, HTTP requests, or API-key lookup back into
  `hermes_runtime.py`.

### 6. Tests Required

- `tests/test_model_client_module.py` must cover provider alias ownership,
  request URL/body/header construction, root URL normalization, safe failure
  reasons, and absence of prompt/credential/response-body leakage.
- `tests/test_text_transport_http.py` must assert the runtime HTTP path delegates
  through `model_client` and strict HTTP never invokes the Hermes CLI.
- Primary/fallback/direct routing tests must monkeypatch `model_client`, not
  `hermes_runtime`, when simulating HTTP model responses.

### 7. Wrong vs Correct

#### Wrong

```python
# Generic HTTP model access hidden inside a Hermes-specific module.
result = hermes_runtime.run_openai_compatible_chat_completion(prompt, ...)
```

#### Correct

```python
# Generic provider access is independent; Hermes remains a legacy adapter only.
result = model_client.run_openai_compatible_chat_completion(prompt, ...)
```

---

## Scenario: Provider-neutral text generation service

### 1. Scope / Trigger

- Trigger: changing business-facing text generation calls for direct replies,
  proactive replies, context summaries, test endpoints, or future tool/search
  orchestration.
- Why: business logic must depend on a stable generation contract rather than
  Hermes-named functions or a specific HTTP/CLI transport.

### 2. Signatures

```python
GenerationProfile = Literal["standard", "direct", "direct_strong"]

@dataclass(frozen=True)
class GenerationRequest:
    prompt: str
    group_id: int | None = None
    purpose: str = "unknown"
    use_context: bool = True
    profile: GenerationProfile = "standard"

@dataclass(frozen=True)
class GenerationResult:
    ok: bool
    text: str
    reason: str = ""
    metadata: dict[str, Any] | None = None

class TextGenerationService:
    def generate(self, request: GenerationRequest) -> GenerationResult: ...
```

Runtime entry points are `generate_text_result()`, `generate_text_raw()`,
`generate_text()`, and `generate_direct_text_raw()`.

### 3. Contracts

- Direct, proactive, summary, and internal test business paths call neutral
  `generate_*` functions.
- `profile=standard` uses the normal primary/group route;
  `profile=direct|direct_strong` uses direct routing and preserves fast/strong
  selection rules.
- `use_context` controls legacy group-session use only while the compatibility
  adapter exists; HTTP generation remains stateless.
- `GenerationResult.from_mapping()` must never treat empty text as success and
  must preserve safe extra result fields as metadata.
- `run_hermes*` functions are temporary compatibility wrappers only. New
  business code and new tests must not introduce calls to them.

### 4. Validation & Error Matrix

| Condition | Expected behavior |
|---|---|
| Adapter returns successful non-empty text | `GenerationResult.ok=true` |
| Adapter returns `ok=true` with empty text | Normalize to `ok=false` |
| Standard profile | Use standard primary/group/fallback route |
| Direct profile | Use direct route when configured |
| Direct strong profile | Apply strong model alias without changing provider/fallback semantics |
| `use_context=false` in legacy mode | Do not continue/bootstrap a group session |
| Legacy wrapper is monkeypatched | Compatibility path must not recurse indefinitely |

### 5. Good/Base/Bad Cases

- Good: `run_proactive_reply()` calls `generate_text_raw(...,
  purpose="proactive_reply", use_context=False)`.
- Base: an older test monkeypatches `run_hermes_raw`; compatibility forwarding
  works temporarily without becoming the production business path.
- Bad: new search or reply orchestration calls `run_hermes_raw()` directly.

### 6. Tests Required

- `tests/test_generation_service_module.py` must cover request forwarding,
  result normalization, metadata preservation, and empty-output handling.
- Runtime tests must cover all generation profiles and prove active direct,
  proactive, summary, and test routes use neutral functions.
- Compatibility tests must cover wrappers around original legacy callables and
  prove no infinite recursion.
- Existing direct fast/strong, fallback, session, and strict HTTP suites remain
  required until the legacy adapter is removed.

### 7. Wrong vs Correct

#### Wrong

```python
raw = run_hermes_raw(prompt, group_id=group_id)
```

#### Correct

```python
raw = generate_text_raw(
    prompt,
    group_id=group_id,
    purpose="proactive_reply",
    use_context=False,
)
```

---

## API Error Responses

The bridge does not expose provider or env-resolution failure details directly
through a public API. For QQ-visible direct generation failures, send only the
stable notice from `direct_failure_notice_for_event()`. Internal HTTP endpoints
such as `/health` and `/metrics` must remain content-safe and low-cardinality.

---

## Common Mistakes

- Treating vice/fallback text config as the default routing path for all groups.
- Forgetting that `HERMES_MODEL_BY_GROUP` / `HERMES_PROVIDER_BY_GROUP` are
  explicit overrides only; groups without entries use the primary text block.
- Using a provider display/vendor label that Hermes CLI does not recognize, except
  the supported legacy `官方` alias that is normalized to `deepseek`.
- Assuming a direct-compatible provider always uses HTTP; direct HTTP also
  requires URL and API-key env-name configuration.
- Treating `OCR_API_KEY_ENV` / `OCR_FALLBACK_API_KEY_ENV` as API key values, or
  copying raw key values into other env/config fields.
- Logging prompts, model output, OCR text, provider base URLs, API key env
  names/values, or raw provider payloads while debugging fallback/provider
  failures.
- Documenting new alias families before `model_routing.py`, runtime, and tests
  actually wire them in.
