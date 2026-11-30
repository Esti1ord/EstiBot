"""Shared OpenAI-compatible chat/completions response helpers."""
from __future__ import annotations

import asyncio
import socket
import ssl
import time
from collections.abc import Callable
from contextlib import nullcontext
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx
from . import model_usage
from .text_utils import redact_secrets


def safe_prompt_text(text: str | None) -> str:
    return str(text or "").replace("\x00", "")


def terminal_state(choice: dict) -> str:
    finish = choice.get("finish_reason", "")
    if not isinstance(finish, str):
        return "invalid_response"
    if finish == "length":
        return "truncated"
    return "content_filter" if finish == "content_filter" else ""


def http_error_diagnostics(response: httpx.Response, *, api_key: str) -> dict:
    details = {"http_status": response.status_code}
    try:
        payload = response.json()
    except ValueError:
        return details
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        for field, key, limit in (("message", "provider_error", 1000), ("type", "provider_error_type", 80),
                                  ("code", "provider_error_code", 80)):
            value = error.get(field)
            if field == "code" and value is None:
                continue
            text = str(value) if type(value) in (str, int) else ""
            details[key] = redact_secrets(text, extra_secrets=(api_key,))[:limit]
    return details


def failure_type(exc: BaseException) -> str:
    """Fixed diagnostic labels only; exception messages may contain secrets."""
    cause = exc
    for _ in range(8):
        if isinstance(cause, socket.gaierror):
            return "dns_error"
        # Nonblocking TLS uses WANT_READ/WRITE while waiting for socket I/O.
        # Cancellation can retain them as context after a successful handshake.
        if isinstance(cause, ssl.SSLError) and not isinstance(cause, (ssl.SSLWantReadError, ssl.SSLWantWriteError)):
            return "tls_error"
        cause = cause.__cause__ or cause.__context__
        if cause is None:
            break
    for cls, label in (
        (httpx.ConnectTimeout, "connect_timeout"),
        (httpx.ReadTimeout, "read_timeout"),
        (httpx.WriteTimeout, "write_timeout"),
        (httpx.PoolTimeout, "pool_timeout"),
        (httpx.TimeoutException, "timeout"),
        (TimeoutError, "timeout"),
        (httpx.ConnectError, "connect_error"),
        (httpx.ReadError, "read_error"),
        (httpx.WriteError, "write_error"),
        (httpx.RemoteProtocolError, "remote_protocol_error"),
    ):
        if isinstance(exc, cls):
            return label
    return "transport_error"


async def post_json_with_total_deadline(
    url: str,
    *,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout: float,
    transport: httpx.BaseTransport | None = None,
    usage_purpose: str = "other",
    usage_phase: str = "primary",
    usage_kind: str = "text",
    response_classifier: Callable[[object], str] | None = None,
    client: httpx.AsyncClient | None = None,
) -> httpx.Response:
    """POST JSON under one cancellable wall-clock deadline."""

    outcome = "transport_error"
    payload = None
    started = time.monotonic()
    http_status = None
    error_type = None
    try:
        async with asyncio.timeout(timeout):
            async with (nullcontext(client) if client is not None else
                        httpx.AsyncClient(trust_env=False, transport=transport)) as http_client:
                response = await http_client.post(url, headers=headers, json=body, timeout=timeout)
        http_status = response.status_code
        outcome = "ok" if 200 <= response.status_code < 300 else "http_error"
        try:
            payload = response.json()
        except ValueError:
            if outcome == "ok":
                outcome = "invalid_json"
                error_type = "invalid_json"
        return response
    except (TimeoutError, httpx.TimeoutException) as exc:
        outcome = "timeout"
        error_type = failure_type(exc)
        raise
    except asyncio.CancelledError:
        outcome = "cancelled"
        raise
    except Exception as exc:
        error_type = failure_type(exc)
        raise
    finally:
        model_usage.record(payload, base_url=url, model=str(body.get("model") or ""),
                           purpose=usage_purpose, phase=usage_phase, kind=usage_kind, outcome=outcome,
                           duration_ms=(time.monotonic() - started) * 1000, http_status=http_status,
                           error_type=error_type,
                           response_classifier=response_classifier)


def normalize_chat_completions_url(base_url: str) -> str:
    raw = str(base_url or "").strip()
    if not raw:
        return ""
    parts = urlsplit(raw)
    path = parts.path.rstrip("/")
    if not path:
        path = "/v1"
    if not path.lower().endswith("/chat/completions"):
        path = f"{path}/chat/completions" if path else "/chat/completions"
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))


def first_choice(payload: object) -> dict | None:
    if not isinstance(payload, dict):
        return None
    choices = payload.get("choices")
    return choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else None


def extract_chat_text(payload: Any) -> str:
    first = first_choice(payload)
    return choice_text(first) if first is not None else ""


def choice_text(first: dict) -> str:
    message = first.get("message")
    if isinstance(message, dict):
        return content_text(message.get("content"))
    return content_text(first.get("text"))


def content_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                value = item.strip()
            elif isinstance(item, dict):
                raw_text = item.get("text")
                if isinstance(raw_text, str):
                    value = raw_text.strip()
                elif isinstance(raw_text, dict) and isinstance(raw_text.get("value"), str):
                    value = str(raw_text.get("value") or "").strip()
                else:
                    value = ""
            else:
                value = ""
            if value:
                parts.append(value)
        return "\n".join(parts).strip()
    return ""
