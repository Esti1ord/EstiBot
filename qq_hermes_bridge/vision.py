"""Provider-neutral vision/OCR adapters for media recognition."""
from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass
import math
import os
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from . import openai_compat
from .media import MediaRecognition
from .media_fetch import MediaFetchResult


DEFAULT_IMAGE_PROMPT = "请对这张图片做OCR，输出可见的主要文字内容和一句简短概括。不要编造看不清的内容。"


class VisionProvider(Protocol):
    name: str

    def recognize_image(self, image: MediaFetchResult, *, prompt: str = DEFAULT_IMAGE_PROMPT) -> MediaRecognition:
        """Recognize one fetched image and return structured OCR/description text."""


@dataclass(frozen=True)
class NoopVisionProvider:
    name: str = "none"

    def recognize_image(self, image: MediaFetchResult, *, prompt: str = DEFAULT_IMAGE_PROMPT) -> MediaRecognition:
        return MediaRecognition(index=image.ref.index, type=image.ref.type, status="skipped", provider=self.name, error="ocr_disabled")


@dataclass(frozen=True)
class MockVisionProvider:
    text: str = ""
    description: str = ""
    status: str = "ok"
    name: str = "mock"

    def recognize_image(self, image: MediaFetchResult, *, prompt: str = DEFAULT_IMAGE_PROMPT) -> MediaRecognition:
        return MediaRecognition(
            index=image.ref.index,
            type=image.ref.type,
            status=self.status,
            text=self.text,
            description=self.description,
            provider=self.name,
            error="" if self.status == "ok" else self.status,
        )


@dataclass(frozen=True)
class OpenAICompatibleVisionProvider:
    """OpenAI-compatible model vision provider.

    ``api_key_env`` is the name of the environment variable containing the API
    key. The key value is read at call time and never included in return errors.
    """

    base_url: str
    model: str
    api_key_env: str
    timeout: float = 60.0
    max_result_chars: int = 1200
    transport: httpx.BaseTransport | None = None
    name: str = "openai_compatible"
    max_output_tokens: int = 0
    usage_purpose: str = "vision_ocr"
    usage_phase: str = "primary"

    def recognize_image(self, image: MediaFetchResult, *, prompt: str = DEFAULT_IMAGE_PROMPT) -> MediaRecognition:
        return self.recognize_images([image], prompt=prompt)

    def recognize_images(self, images: list[MediaFetchResult], *, prompt: str = DEFAULT_IMAGE_PROMPT) -> MediaRecognition:
        if not images:
            return MediaRecognition(index=0, type="image", status="error", provider=self.name, error="empty_image")
        image = images[0]
        for candidate in images[1:]:
            if candidate.status != "ok" or not candidate.content:
                return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="empty_image")
        if image.status != "ok":
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error=image.error or image.status)
        if not image.content:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="empty_image")

        url = normalize_chat_completions_url(self.base_url)
        if not url:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="missing_base_url")
        if not str(self.model or "").strip():
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="missing_model")
        api_key_env = str(self.api_key_env or "").strip()
        if not api_key_env:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="missing_api_key_env")
        api_key = os.getenv(api_key_env, "").strip()
        if not api_key:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="missing_api_key")

        body = build_openai_compatible_vision_request(
            model=str(self.model).strip(),
            prompt=prompt,
            image=image,
            max_result_chars=self.max_result_chars,
            max_output_tokens=self.max_output_tokens,
        )
        for extra in images[1:]:
            part = build_openai_compatible_vision_request(
                model=self.model, prompt=prompt, image=extra,
                max_result_chars=self.max_result_chars, max_output_tokens=self.max_output_tokens,
            )
            body["messages"][0]["content"].append(part["messages"][0]["content"][1])
        if urlsplit(self.base_url).hostname == "api.deepseek.com" and self.model == "deepseek-flash":
            body["thinking"] = {"type": "disabled"}
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        try:
            total_timeout = float(self.timeout)
        except (TypeError, ValueError):
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="timeout")
        if not math.isfinite(total_timeout) or total_timeout <= 0:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="timeout")

        try:
            response = asyncio.run(
                openai_compat.post_json_with_total_deadline(
                    url,
                    headers=headers,
                    body=body,
                    timeout=total_timeout,
                    transport=self.transport,
                    usage_purpose=self.usage_purpose,
                    usage_phase=self.usage_phase,
                    usage_kind="vision",
                )
            )
        except (TimeoutError, httpx.TimeoutException):
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="timeout")
        except httpx.HTTPError:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="http_error")
        except Exception:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="internal_error")

        if response.status_code < 200 or response.status_code >= 300:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="http_status")

        try:
            payload = response.json()
        except ValueError:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="invalid_json")

        text = extract_openai_compatible_text(payload)
        if not text:
            return MediaRecognition(index=image.ref.index, type=image.ref.type, status="error", provider=self.name, error="malformed_response")
        return MediaRecognition(
            index=image.ref.index,
            type=image.ref.type,
            status="ok",
            text=clip_result(text, self.max_result_chars),
            provider=self.name,
        )


OPENAI_COMPATIBLE_PROVIDER_ALIASES = {
    "model",
    "model_vision",
    "openai",
    "openai_compatible",
    "openai-gpt",
    "custom",
    "axonhub",
    "siliconflow",
    "silicon-flow",
}

def normalize_vision_provider_kind(provider: object) -> str:
    """Return the effective backend kind for routing and identity checks."""

    name = str(provider or "none").strip().lower()
    if name in OPENAI_COMPATIBLE_PROVIDER_ALIASES:
        return "openai_compatible"
    if name == "mock":
        return "mock"
    if name in {"", "none"}:
        return "none"
    return "unsupported"


def build_vision_provider(
    provider: str,
    *,
    model: str = "",
    base_url: str = "",
    api_key_env: str = "",
    timeout: float = 60.0,
    max_result_chars: int = 1200,
    max_output_tokens: int = 0,
    transport: httpx.BaseTransport | None = None,
    usage_purpose: str = "vision_ocr",
    usage_phase: str = "primary",
) -> VisionProvider:
    name = str(provider or "none").strip().lower()
    provider_kind = normalize_vision_provider_kind(name)
    if provider_kind == "openai_compatible":
        return OpenAICompatibleVisionProvider(
            base_url=base_url,
            model=model,
            api_key_env=api_key_env,
            timeout=timeout,
            max_result_chars=max_result_chars,
            max_output_tokens=max_output_tokens,
            transport=transport,
            usage_purpose=usage_purpose,
            usage_phase=usage_phase,
        )
    if provider_kind == "mock":
        return MockVisionProvider(text="mock ocr result")
    return NoopVisionProvider()


def build_openai_compatible_vision_request(
    *,
    model: str,
    prompt: str,
    image: MediaFetchResult,
    max_result_chars: int,
    max_output_tokens: int = 0,
) -> dict[str, Any]:
    content_type = _data_url_content_type(image.content_type)
    encoded = base64.b64encode(image.content).decode("ascii")
    return {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": str(prompt or DEFAULT_IMAGE_PROMPT)},
                    {"type": "image_url", "image_url": {"url": f"data:{content_type};base64,{encoded}"}},
                ],
            }
        ],
        "max_tokens": output_tokens_for_vision_request(
            max_result_chars,
            max_output_tokens,
        ),
    }


def normalize_chat_completions_url(base_url: str) -> str:
    return openai_compat.normalize_chat_completions_url(base_url)


def extract_openai_compatible_text(payload: Any) -> str:
    return openai_compat.extract_chat_text(payload)


def max_tokens_for_result_chars(max_chars: int) -> int:
    try:
        chars = int(max_chars)
    except (TypeError, ValueError):
        chars = 1200
    if chars <= 0:
        return 1024
    return max(64, min(4096, int(chars * 0.75) + 64))


def output_tokens_for_vision_request(
    max_result_chars: int,
    max_output_tokens: int = 0,
) -> int:
    """Resolve a bounded explicit budget or retain the derived default."""

    try:
        explicit = int(max_output_tokens)
    except (TypeError, ValueError, OverflowError):
        explicit = 0
    if explicit == 0:
        return max_tokens_for_result_chars(max_result_chars)
    return max(64, min(4096, explicit))


def clip_result(text: str, max_chars: int) -> str:
    clean = str(text or "").strip()
    if max_chars > 0 and len(clean) > max_chars:
        return clean[:max_chars - 1].rstrip() + "…"
    return clean


def _data_url_content_type(content_type: str) -> str:
    normalized = str(content_type or "").split(";", 1)[0].strip().lower()
    if normalized.startswith("image/"):
        return normalized
    return "image/png"


def parse_open_images_args(args: object, image_count: int) -> tuple[tuple[int, ...], str] | None:
    """Validate native open_images arguments against bounded directory indices."""
    if type(args) is not dict or set(args) != {"images", "question"}:
        return None
    ids, question = args["images"], args["question"]
    if type(ids) is not list or not ids or len(ids) > image_count:
        return None
    if any(type(i) is not int or not 1 <= i <= image_count for i in ids):
        return None
    if type(question) is not str or not question.strip() or len(question) > 2000:
        return None
    return tuple(dict.fromkeys(ids)), question.strip()
