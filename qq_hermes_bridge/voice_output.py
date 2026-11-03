"""Optional local speech synthesis; no model, disk cache or sending owner here."""
from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass, field
from contextvars import ContextVar
import io
from urllib.parse import urlsplit
import wave

import httpx


ARCHIVE_TRANSCRIPT: ContextVar[tuple[int, str] | None] = ContextVar("voice_transcript", default=None)

MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_AUDIO_SECONDS = 60
POLICY = ("本群支持按需语音：只有当前用户明确要求用语音回答时，才在 choose_delivery 中设置 "
          "output_mode=voice；默认 text，不继承历史语音偏好。语音只发一条语音，不带QQ引用或@。"
          "需要图片、代码、精确链接或QQ引用/@时选text，必要时简短说明。直接输出要说的完整正文，"
          "不输出文件路径、音频地址或CQ码。语音选择不改变是否参与及交流对象。")


@dataclass(frozen=True, repr=False)
class Settings:
    enabled: bool = False
    groups: frozenset[int] = frozenset()
    url: str = "http://127.0.0.1:9880"
    timeout: float = 30.0

    @classmethod
    def from_env(cls, env):
        try:
            url = env.get("VOICE_OUTPUT_URL", "http://127.0.0.1:9880").rstrip("/")
            parsed = urlsplit(url)
            if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"}
                    or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment
                    or (parsed.port is not None and not 1 <= parsed.port <= 65535)):
                return cls()
            groups = frozenset(int(v.strip()) for v in env.get("VOICE_OUTPUT_GROUP_IDS", "").split(",") if v.strip())
            timeout = float(env.get("VOICE_OUTPUT_TIMEOUT_SECONDS", "30"))
            if not 1 <= timeout <= 120 or any(not 0 < g < 10**15 for g in groups):
                return cls()
            return cls(env.get("VOICE_OUTPUT_ENABLED", "false").lower() == "true", groups, url, timeout)
        except (ValueError, TypeError):
            return cls()

    def active(self, group_id):
        return self.enabled and type(group_id) is int and group_id in self.groups


@dataclass(frozen=True, repr=False)
class Audio:
    status: str
    data: bytes = field(default=b"", repr=False)
    duration: float = 0.0

    def segments(self):
        return [{"type": "record", "data": {"file": "base64://" + base64.b64encode(self.data).decode("ascii")}}]


def validate_wav(data: bytes) -> Audio:
    if not data or len(data) > MAX_AUDIO_BYTES:
        return Audio("size")
    try:
        with wave.open(io.BytesIO(data), "rb") as source:
            frames, rate = source.getnframes(), source.getframerate()
            channels, width = source.getnchannels(), source.getsampwidth()
            if channels != 1 or width != 2 or not 8000 <= rate <= 96000 or not 0 < frames <= rate * MAX_AUDIO_SECONDS:
                return Audio("format")
            if len(source.readframes(frames)) != frames * channels * width:
                return Audio("format")
            return Audio("ok", data, frames / rate)
    except (wave.Error, EOFError, ValueError):
        return Audio("format")


class Client:
    def __init__(self, settings: Settings, *, transport=None):
        self.settings = settings
        self.transport = transport
        self.busy = False

    async def synthesize(self, text: str) -> Audio:
        if self.busy:
            return Audio("busy")
        if not text.strip() or len(text) > 4000:
            return Audio("text_size")
        self.busy = True
        try:
            async with asyncio.timeout(self.settings.timeout):
                async with httpx.AsyncClient(timeout=self.settings.timeout, trust_env=False,
                                             transport=self.transport, follow_redirects=False) as client:
                    async with client.stream("POST", self.settings.url + "/tts", json={"text": text}) as response:
                        if response.status_code != 200:
                            return Audio("busy" if response.status_code == 503 else "unavailable")
                        data = bytearray()
                        async for chunk in response.aiter_bytes():
                            if len(data) + len(chunk) > MAX_AUDIO_BYTES:
                                return Audio("size")
                            data.extend(chunk)
                        return validate_wav(bytes(data))
        except (TimeoutError, httpx.TimeoutException):
            return Audio("timeout")
        except httpx.HTTPError:
            return Audio("unavailable")
        finally:
            # The server retains its own single-flight slot until GPU work ends.
            self.busy = False
