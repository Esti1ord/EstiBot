"""Provider-neutral text model clients."""
from __future__ import annotations

import asyncio
import math
import os
from dataclasses import dataclass
from typing import Any, Iterable

import httpx

from . import openai_compat
from .prompt_envelope import PromptMessage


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
    if len(copied) > 8:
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
) -> dict[str, Any]:
    rendered_messages = safe_chat_messages(messages)
    if not rendered_messages:
        rendered_messages = [{"role": "user", "content": safe_prompt_text(prompt)}]
    return {
        "model": str(model or "").strip(),
        "messages": rendered_messages,
        "max_tokens": max_tokens_for_text_response(max_reply_chars),
    }


@dataclass(frozen=True)
class OpenAICompatibleTextConfig:
    base_url: str
    model: str
    api_key_env: str
    timeout: float
    max_reply_chars: int = 0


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

    async def _post_with_total_deadline(
        self,
        url: str,
        *,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout: float,
    ) -> httpx.Response:
        async with asyncio.timeout(timeout):
            async with httpx.AsyncClient(
                trust_env=False,
                transport=self._transport,
            ) as client:
                return await client.post(
                    url,
                    headers=headers,
                    json=body,
                    timeout=timeout,
                )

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
        )
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        try:
            total_timeout = float(config.timeout)
        except (TypeError, ValueError):
            return {"ok": False, "text": "", "reason": "timeout"}
        if not math.isfinite(total_timeout) or total_timeout <= 0:
            return {"ok": False, "text": "", "reason": "timeout"}
        try:
            if self._client is not None:
                response = self._client.post(url, headers=headers, json=body, timeout=total_timeout)
            else:
                response = asyncio.run(
                    self._post_with_total_deadline(
                        url,
                        headers=headers,
                        body=body,
                        timeout=total_timeout,
                    )
                )
        except (TimeoutError, httpx.TimeoutException):
            return {"ok": False, "text": "", "reason": "timeout"}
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
        text = openai_compat.extract_chat_text(payload)
        return {"ok": bool(text), "text": text, "reason": "" if text else "malformed_response"}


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
        ),
    )
