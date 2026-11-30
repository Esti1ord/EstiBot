"""Provider-neutral text model clients."""
from __future__ import annotations

import asyncio
import math
import os
import time
from dataclasses import dataclass
from typing import Any, Iterable
from urllib.parse import urlsplit

import httpx

from . import openai_compat, model_usage
from .prompt_envelope import MAX_PROMPT_MESSAGES, PromptMessage


OPENAI_COMPATIBLE_TEXT_PROVIDER_ALIASES = {
    "model",
    "openai",
    "openai_compatible",
    "openai-gpt",
    "custom",
    "axonhub",
    "siliconflow",
    "silicon-flow",
}


def provider_supports_direct_http(provider: str | None) -> bool:
    """Return whether a configured provider uses the direct HTTP client."""
    return str(provider or "").strip().lower() in OPENAI_COMPATIBLE_TEXT_PROVIDER_ALIASES


def safe_prompt_text(text: str | None) -> str:
    """Remove NUL bytes that cannot safely cross all provider transports."""
    return str(text or "").replace("\x00", "")


def terminal_failure(choice: dict) -> str:
    finish = choice.get("finish_reason", "")
    if not isinstance(finish, str):
        return "invalid_response"
    return "content_filter" if finish == "content_filter" else ""


def apply_text_thinking_override(body: dict[str, Any], *, base_url: str = "") -> None:
    """Disable thinking using the configured endpoint's supported wire format."""
    glm_effort = os.getenv('GLM_REASONING_EFFORT', '').strip().lower()
    if str(body.get('model', '')).upper().startswith('GLM-') and glm_effort in {'none', 'low', 'medium', 'high'}:
        # An explicit model setting overrides the legacy global disable switch.
        body.pop('thinking', None)
        body['reasoning_effort'] = glm_effort
        return
    if os.getenv("TEXT_MODEL_THINKING_DISABLED", "false").strip().lower() in {"1", "true", "yes"}:
        strata_url = os.getenv("STRATA_BASE_URL", "").strip()
        if (strata_url and openai_compat.normalize_chat_completions_url(base_url)
                == openai_compat.normalize_chat_completions_url(strata_url)):
            body.pop("thinking", None)
            body["reasoning_effort"] = "none"
        else:
            body["thinking"] = {"type": "disabled"}
            body.pop("reasoning_effort", None)
        if body.get("model") == "GLM-5.3-Flash":
            # This relay accepts `thinking` but still spends the output budget
            # on reasoning. Its supported OpenAI control is reasoning_effort.
            body.pop("thinking", None)
            body["reasoning_effort"] = "none"


def max_tokens_for_text_response(max_reply_chars: int = 0) -> int:
    try:
        chars = int(max_reply_chars)
    except (TypeError, ValueError):
        chars = 0
    if chars <= 0:
        return 1024
    return max(64, min(4096, int(chars * 0.75) + 128))


def safe_chat_messages(messages: Iterable[PromptMessage] | None) -> list[dict[str, str]]:
    """Validate and copy provider-neutral roles into transport-safe mappings."""
    if messages is None:
        copied: tuple[PromptMessage, ...] = ()
    elif type(messages) in {tuple, list}:
        copied = tuple(messages)
    else:
        raise TypeError("messages must be a tuple or list")
    if len(copied) > MAX_PROMPT_MESSAGES:
        raise ValueError("too many messages")
    result: list[dict[str, str]] = []
    for message in copied:
        if type(message) is not PromptMessage:
            raise TypeError("messages must contain PromptMessage values")
        result.append({"role": message.role, "content": safe_prompt_text(message.content)})
    return result


def build_openai_compatible_chat_request(
    *,
    model: str,
    prompt: str = "",
    messages: Iterable[PromptMessage] | None = None,
    max_reply_chars: int = 0,
    max_output_tokens: int = 0,
    json_output: bool = False,
) -> dict[str, Any]:
    rendered_messages = safe_chat_messages(messages)
    if not rendered_messages:
        rendered_messages = [{"role": "user", "content": safe_prompt_text(prompt)}]
    body = {
        "model": str(model or "").strip(),
        "messages": rendered_messages,
        "max_tokens": min(16384, max(64, max_output_tokens)) if max_output_tokens else max_tokens_for_text_response(max_reply_chars),
    }
    if json_output:
        body["response_format"] = {"type": "json_object"}
    return body


@dataclass(frozen=True)
class OpenAICompatibleTextConfig:
    base_url: str
    model: str
    api_key_env: str
    timeout: float
    max_reply_chars: int = 0
    max_output_tokens: int = 0
    reasoning_effort: str = "off"
    usage_purpose: str = "other"
    usage_phase: str = "primary"
    json_output: bool = False


class OpenAICompatibleTextClient:
    """Synchronous facade over bounded OpenAI-compatible HTTP requests."""

    def __init__(
        self,
        *,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._transport = transport
        self._client = client

    def generate(
        self,
        prompt: str = "",
        *,
        messages: Iterable[PromptMessage] | None = None,
        config: OpenAICompatibleTextConfig,
    ) -> dict[str, Any]:
        url = openai_compat.normalize_chat_completions_url(config.base_url)
        if not url:
            return {"ok": False, "text": "", "reason": "missing_base_url"}
        if not str(config.model or "").strip():
            return {"ok": False, "text": "", "reason": "missing_model"}
        api_key_env = str(config.api_key_env or "").strip()
        if not api_key_env:
            return {"ok": False, "text": "", "reason": "missing_api_key_env"}
        api_key = os.getenv(api_key_env, "").strip()
        if not api_key:
            return {"ok": False, "text": "", "reason": "missing_api_key"}

        body = build_openai_compatible_chat_request(
            model=config.model,
            prompt=prompt,
            messages=messages,
            max_reply_chars=config.max_reply_chars,
            max_output_tokens=config.max_output_tokens,
            json_output=config.json_output,
        )
        # Thinking and answer share the output budget; enable only with room for both.
        if (urlsplit(config.base_url).hostname == "api.deepseek.com"
                and config.model in {"deepseek-flash", "deepseek-v4-pro"}):
            enabled = config.reasoning_effort == "low" and body["max_tokens"] >= 4096
            body["thinking"] = {"type": "enabled" if enabled else "disabled"}
            if enabled:
                body["reasoning_effort"] = "low"
        apply_text_thinking_override(body, base_url=config.base_url)
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        try:
            total_timeout = float(config.timeout)
        except (TypeError, ValueError):
            return {"ok": False, "text": "", "reason": "timeout"}
        if not math.isfinite(total_timeout) or total_timeout <= 0:
            return {"ok": False, "text": "", "reason": "timeout"}
        try:
            if self._client is not None:
                outcome, payload = "transport_error", None
                error_type = None
                started, http_status = time.monotonic(), None
                try:
                    response = self._client.post(url, headers=headers, json=body, timeout=total_timeout)
                    http_status = response.status_code
                    outcome = "ok" if 200 <= response.status_code < 300 else "http_error"
                    try:
                        payload = response.json()
                    except ValueError:
                        if outcome == "ok":
                            outcome = "invalid_json"
                            error_type = "invalid_json"
                except (TimeoutError, httpx.TimeoutException) as exc:
                    outcome = "timeout"
                    error_type = openai_compat.failure_type(exc)
                    raise
                except Exception as exc:
                    error_type = openai_compat.failure_type(exc)
                    raise
                finally:
                    model_usage.record(payload, base_url=url, model=config.model,
                                       purpose=config.usage_purpose, phase=config.usage_phase, outcome=outcome,
                                       duration_ms=(time.monotonic() - started) * 1000, http_status=http_status,
                                       error_type=error_type)
            else:
                response = asyncio.run(
                    openai_compat.post_json_with_total_deadline(
                        url,
                        headers=headers,
                        body=body,
                        timeout=total_timeout,
                        transport=self._transport,
                        usage_purpose=config.usage_purpose,
                        usage_phase=config.usage_phase,
                    )
                )
        except (TimeoutError, httpx.TimeoutException):
            return {"ok": False, "text": "", "reason": "timeout"}
        except (httpx.NetworkError, httpx.RemoteProtocolError) as exc:
            return {"ok": False, "text": "", "reason": "network_error",
                    "error_type": openai_compat.failure_type(exc)}
        except httpx.HTTPError:
            return {"ok": False, "text": "", "reason": "http_error"}
        except Exception as exc:
            return {"ok": False, "text": "", "reason": type(exc).__name__}

        if response.status_code < 200 or response.status_code >= 300:
            return {"ok": False, "text": "", "reason": "http_status", "status_code": response.status_code}
        try:
            payload = response.json()
        except ValueError:
            return {"ok": False, "text": "", "reason": "invalid_json"}
        choices = payload.get("choices") if isinstance(payload, dict) else None
        failure = terminal_failure(choices[0]) if isinstance(choices, list) and choices and isinstance(choices[0], dict) else "malformed_response"
        text = "" if failure else openai_compat.extract_chat_text(payload)
        result = {"ok": bool(text), "text": text, "reason": failure or ("" if text else "malformed_response")}
        usage = model_usage.normalize_usage(payload)
        if usage:
            result["usage"] = usage
        return result


def run_openai_compatible_chat_completion(
    prompt: str = "",
    *,
    messages: Iterable[PromptMessage] | None = None,
    base_url: str,
    model: str,
    api_key_env: str,
    timeout: float,
    max_reply_chars: int = 0,
    transport: httpx.BaseTransport | None = None,
    client: httpx.Client | None = None,
    max_output_tokens: int = 0,
    reasoning_effort: str = "off",
    usage_purpose: str = "other",
    usage_phase: str = "primary",
    json_output: bool = False,
) -> dict[str, Any]:
    """Compatibility-shaped functional entry point around the neutral client."""
    return OpenAICompatibleTextClient(transport=transport, client=client).generate(
        prompt,
        messages=messages,
        config=OpenAICompatibleTextConfig(
            base_url=base_url,
            model=model,
            api_key_env=api_key_env,
            timeout=timeout,
            max_reply_chars=max_reply_chars,
            max_output_tokens=max_output_tokens,
            reasoning_effort=reasoning_effort,
            usage_purpose=usage_purpose,
            usage_phase=usage_phase,
            json_output=json_output,
        ),
    )
