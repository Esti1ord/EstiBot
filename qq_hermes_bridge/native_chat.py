"""Bounded native tool transport; diagnostics belong only in local reply traces."""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import os
from urllib.parse import urlsplit

import httpx

from . import model_client, openai_compat, model_usage, reply_output, text_sending, turn_understanding


FINISH_TASK_ARGUMENT_CHARS = 16000


def is_official_deepseek_endpoint(base_url: str) -> bool:
    """Keep official-only replay inputs on the authorized API origin."""
    try:
        parsed = urlsplit(base_url)
        return (parsed.scheme == 'https' and parsed.hostname == 'api.deepseek.com'
                and parsed.port in (None, 443) and parsed.username is None and parsed.password is None)
    except ValueError:
        return False


@dataclass(frozen=True, repr=False)
class Turn:
    ok: bool
    message: dict = field(default_factory=dict)
    reason: str = ""
    output_tokens: int = 0
    truncated: bool = False
    diagnostics: dict = field(default_factory=dict)


def parse_turn(payload: object, *, batch_text: bool = False) -> Turn:
    if type(payload) is not dict:
        return Turn(False, reason="invalid_response")
    choices = payload.get("choices")
    if type(choices) is not list or not choices or type(choices[0]) is not dict:
        return Turn(False, reason="invalid_response")
    first = choices[0]
    failure = model_client.terminal_failure(first)
    if failure == "invalid_response":
        return Turn(False, reason=failure)
    raw = first.get("message")
    if type(raw) is not dict:
        return Turn(False, reason="invalid_response")
    content = raw.get("content") or ""
    if type(content) is not str or len(content) > 100000:
        return Turn(False, reason="invalid_response")
    message = {"role": "assistant", "content": model_client.safe_prompt_text(content)}
    calls = raw.get("tool_calls") or []
    if type(calls) is not list or len(calls) > 8:
        return Turn(False, reason="invalid_tool_calls")
    copied = []
    seen = set()
    for call in calls:
        if type(call) is not dict or call.get("type") != "function":
            return Turn(False, reason="invalid_tool_calls")
        ident, fn = call.get("id"), call.get("function")
        if type(ident) is not str or not ident or len(ident) > 128 or ident in seen or type(fn) is not dict:
            return Turn(False, reason="invalid_tool_calls")
        name, arguments = fn.get("name"), fn.get("arguments")
        if type(name) is not str or len(name) > 80 or type(arguments) is not str:
            return Turn(False, reason="invalid_tool_calls")
        argument_limit = (text_sending.MAX_BATCH_ARGUMENT_CHARS if name == 'send_text' and batch_text else
                          text_sending.MAX_ARGUMENT_CHARS if name in text_sending.NAMES else
                          100000 if name == "finish_turn" else turn_understanding.MAX_ARGUMENT_CHARS
                          if name == turn_understanding.NAME else FINISH_TASK_ARGUMENT_CHARS if name == "finish_task" else 6000)
        if len(arguments) > argument_limit:
            return Turn(False, reason="invalid_tool_calls")
        seen.add(ident)
        copied.append({"id": ident, "type": "function", "function": {"name": name, "arguments": arguments}})
    if copied:
        message["tool_calls"] = copied
    # Official DeepSeek requires carrying this with thinking-mode tool calls.
    # It stays solely in the transient model session and never becomes a reply.
    reasoning = raw.get("reasoning_content")
    if type(reasoning) is str:
        message["reasoning_content"] = reasoning[:100000]
    usage = payload.get("usage")
    count = usage.get("completion_tokens", 0) if type(usage) is dict else 0
    count = max(0, count) if type(count) is int else 0
    finish = first.get("finish_reason")
    diagnostics = {"finish_reason": finish if finish in {"stop", "tool_calls", "length", "content_filter"} else "unknown",
                   "content_chars": len(content), "whitespace_only": bool(content) and not content.strip(),
                   "tool_call_count": len(copied), "reasoning_chars": len(reasoning) if type(reasoning) is str else 0,
                   "completion_tokens": count,
                   "usage_reported": type(usage) is dict and type(usage.get("completion_tokens")) is int and usage["completion_tokens"] >= 0}
    diagnostics.update(model_usage.normalize_usage(payload))
    if failure:
        return Turn(False, reason=failure, output_tokens=count, diagnostics=diagnostics)
    if content.strip() and not copied:
        reviewed = reply_output.review_reply_format(content)
        if not reviewed.text and 'tool_call_tail' in reviewed.issues:
            # A tool invocation serialized into prose is not an answer. Reuse
            # transport failover before the answer loop spends its last round.
            return Turn(False, message, "invalid_tool_calls", count,
                        first.get("finish_reason") == "length", diagnostics)
    return Turn(bool(content.strip() or copied), message,
                "" if content.strip() or copied else "empty_answer", count,
                first.get("finish_reason") == "length", diagnostics)


def response_state(payload: object, *, batch_text: bool = False) -> str:
    """Use the native parser for monitoring, including its tool-call bounds."""
    turn = parse_turn(payload, batch_text=batch_text)
    return "valid" if turn.ok else "empty" if turn.reason == "empty_answer" else "invalid"


async def complete(messages: list[dict], tools: list[dict], *,
                   config: model_client.OpenAICompatibleTextConfig,
                   allow_tools: bool = True, json_output: bool = False, temperature: float | None = None, transport=None) -> Turn:
    """Called only with bridge-constructed conversation snapshots."""
    url = openai_compat.normalize_chat_completions_url(config.base_url)
    key = os.getenv(config.api_key_env, "").strip()
    if not url or not config.model or not key:
        return Turn(False, reason="http_config_missing")
    if not math.isfinite(config.timeout) or config.timeout <= 0:
        return Turn(False, reason="timeout")
    body = {"model": config.model, "messages": messages,
            "max_tokens": max(64, min(16384, config.max_output_tokens or 8192))}
    if temperature is not None:
        body["temperature"] = temperature
    batch_text = any(tool.get('function', {}).get('name') == 'send_text'
                     and 'messages' in tool['function'].get('parameters', {}).get('properties', {}) for tool in tools)
    if tools:
        body.update(tools=tools, tool_choice="auto" if allow_tools else "none", parallel_tool_calls=allow_tools and batch_text)
    if json_output:
        body["response_format"] = {"type": "json_object"}
    if urlsplit(config.base_url).hostname == "api.deepseek.com" and config.model in {"deepseek-flash", "deepseek-v4-pro"}:
        enabled = config.reasoning_effort == "low" and body["max_tokens"] >= 4096
        body["thinking"] = {"type": "enabled" if enabled else "disabled"}
        if enabled:
            body["reasoning_effort"] = "low"
    model_client.apply_text_thinking_override(body, base_url=config.base_url)
    try:
        response = await openai_compat.post_json_with_total_deadline(
            url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            body=body, timeout=config.timeout, transport=transport,
            usage_purpose=config.usage_purpose, usage_phase=config.usage_phase,
            response_classifier=lambda payload: response_state(payload, batch_text=batch_text))
        if not 200 <= response.status_code < 300:
            diagnostics = {"http_status": response.status_code}
            try:
                error = response.json().get("error")
                if type(error) is dict:
                    diagnostics["provider_error"] = str(error.get("message") or "")[:1000]
                    diagnostics["provider_error_type"] = str(error.get("type") or "")[:80]
            except (ValueError, AttributeError):
                pass
            return Turn(False, reason="http_status", diagnostics=diagnostics)
        try:
            payload = response.json()
        except ValueError:
            return Turn(False, reason="invalid_json", diagnostics={"http_status": response.status_code})
        return parse_turn(payload, batch_text=batch_text)
    except (TimeoutError, httpx.TimeoutException) as exc:
        return Turn(False, reason="timeout", diagnostics={"error_type": openai_compat.failure_type(exc)})
    except (httpx.NetworkError, httpx.RemoteProtocolError) as exc:
        return Turn(False, reason="network_error", diagnostics={"error_type": openai_compat.failure_type(exc)})
    except Exception as exc:
        return Turn(False, reason="transport_error", diagnostics={"error_type": openai_compat.failure_type(exc)})
