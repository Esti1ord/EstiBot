"""Optional local speech synthesis; no model, disk cache or sending owner here."""
from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass, field
from contextvars import ContextVar
import io
import unicodedata
from urllib.parse import urlsplit
import wave

import httpx


ARCHIVE_TRANSCRIPT: ContextVar[tuple[int, str] | None] = ContextVar("voice_transcript", default=None)

MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_AUDIO_SECONDS = 30
COMPLETION_REMINDER = (
    "本轮必须提交语音：调用 choose_delivery，设置 output_mode=voice，"
    "同时填写纯日文 voice_script（language固定ja）和对应的完整中文 voice_translation。"
    "仅输出普通文字不能完成 /speak。保留已有资料和交流对象，不设置引用或@；"
    "口播预计20秒左右，成品含停顿不超过30秒。正文可同时输出对应中文译文。"
)
POLICY = ("本轮为 /speak 独立语音请求，在最终作答时用 choose_delivery 设置 "
          "output_mode=voice，并单独编写 voice_script 口播稿，不继承历史语音偏好。"
          "voice_script 是按朗读顺序排列的片段数组，每段只有 language（固定ja）和text。"
          "语音只说日文，不混入中文或其他语言；即使用户用中文提问，也单独生成自然的日文口播稿。"
          "外语名称等改写为日文读法。口播控制在约两三句、通常60至90个日文字符，预计20秒左右，含开头停顿不得超过30秒；内容多时只回应重点。"
          "口播稿应自然适合听，保留回答的关键事实、条件和不确定性，不额外编造内容；"
          "各段自行保留标点，不输出舞台指示、Markdown、网址、文件路径或CQ码。"
          "同时在choose_delivery填写voice_translation：最终日文口播的完整自然中文译文，保持事实、数字、称呼、条件和不确定性一致，不增加解释或新观点。修改口播时必须同时更新译文。"
          "正文可输出同一中文译文；实际中文发送以voice_translation为准。语音发送与记录以校验后的口播稿为准，"
          "只发一条语音，不设置QQ引用或@，不依赖未发送的正文、图片、代码或精确链接。"
          "语音选择不改变交流对象。")

Script = tuple[tuple[str, str], ...]


def parse_script(value: object) -> Script:
    """Only model-declared Japanese spans, bounded as one utterance."""
    if type(value) is not list or not 1 <= len(value) <= 32:
        return ()
    parts = []
    for part in value:
        if type(part) is not dict or set(part) != {"language", "text"}:
            return ()
        language, text = part["language"], part["text"]
        if type(language) is not str or language != "ja" or type(text) is not str:
            return ()
        if not text.strip() or len(text) > 4000:
            return ()
        for char in text:
            name = unicodedata.name(char, "")
            if char.isalpha() and not ("CJK" in name and "IDEOGRAPH" in name
                    or name.startswith(("HIRAGANA", "KATAKANA")) or char in "々〆〇〻ー"):
                return ()
        parts.append((language, text))
    return tuple(parts) if sum(len(text) for _, text in parts) <= 4000 else ()


def parse_translation(value: object) -> str:
    return value.strip() if type(value) is str and 0 < len(value.strip()) <= 4000 else ""


def script_payload(script: Script) -> list[dict]:
    return [{"language": language, "text": text} for language, text in script]


def script_text(script: Script) -> str:
    return "".join(text for _, text in script)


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

    async def synthesize(self, script: Script) -> Audio:
        if self.busy:
            return Audio("busy")
        if not parse_script(script_payload(script)):
            return Audio("script")
        self.busy = True
        try:
            async with asyncio.timeout(self.settings.timeout):
                async with httpx.AsyncClient(timeout=self.settings.timeout, trust_env=False,
                                             transport=self.transport, follow_redirects=False) as client:
                    async with client.stream("POST", self.settings.url + "/tts", json={"segments": script_payload(script)}) as response:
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
