"""Optional local speech synthesis; no model, disk cache or sending owner here."""
from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass, field
from contextvars import ContextVar
import io
import re
import time
import unicodedata
from urllib.parse import urlsplit
import wave

import httpx


ARCHIVE_TRANSCRIPT: ContextVar[tuple[int, str] | None] = ContextVar("voice_transcript", default=None)

MAX_AUDIO_BYTES = 16 * 1024 * 1024
MAX_AUDIO_SECONDS = 60
COMPLETION_REMINDER = (
    "本轮必须提交语音：调用 choose_delivery，设置 output_mode=voice，填写 voice_script。"
    "未指定语言时用中文zh，明确要求日文时用ja；日文须同时填写完整中文 voice_translation。"
    "仅输出普通文字不能完成 /speak。保留已有资料和交流对象，不设置引用或@；"
    f"口播预计20秒左右，成品含停顿不超过{MAX_AUDIO_SECONDS}秒。"
)
POLICY = ("本轮为 /speak 独立语音请求，用 choose_delivery 设置 output_mode=voice，"
          "单独编写自然口语 voice_script，每段包含text和language。"
          "默认中文zh；当前请求明确指定日文时用ja，不沿用历史日文偏好。"
          f"约两三句、20秒，成品含停顿不超过{MAX_AUDIO_SECONDS}秒；保留关键事实和条件，不编造内容。"
          "不输出舞台指示、Markdown、网址、文件路径或CQ码；日文中的外语名称改为日文读法。"
          "日文口播同时填写voice_translation，提供事实、数字、称呼和语气一致的完整中文译文；"
          "修改日文口播时同时更新译文。中文口播无需译文。"
          "平台发送语音，日文语音成功后另发中文译文；中文语音不重复发文本。"
          "不设置QQ引用或@，不改变交流对象。")

Script = tuple[tuple[str, str], ...]


def explicit_voice_request(text: str) -> bool:
    return bool(re.search(r'语音|用声音|开口说|念一下|读一下|说两句|讲两句|来段台词|日语说|日文说|/speak\b', text, re.I))


def public_song(item: object) -> dict | None:
    keys = ('song_id', 'title', 'language', 'style')
    if (not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip() for key in keys)
            or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', item['song_id'])):
        return None
    return {key: item[key] for key in keys}


def parse_script(value: object) -> Script:
    """Chinese (default) or explicitly selected Japanese, bounded as one utterance."""
    if type(value) is not list or not 1 <= len(value) <= 32:
        return ()
    parts = []
    for part in value:
        if type(part) is not dict or "text" not in part or set(part) - {"language", "text"}:
            return ()
        language, text = part.get("language", "zh"), part["text"]
        if type(language) is not str or language not in {"zh", "ja"} or type(text) is not str:
            return ()
        if not text.strip() or len(text) > 4000:
            return ()
        for char in text:
            name = unicodedata.name(char, "")
            if char.isalpha() and not ("CJK" in name and "IDEOGRAPH" in name
                    or (language == "ja" and (name.startswith(("HIRAGANA", "KATAKANA")) or char in "々〆〇〻ー"))
                    or (language == "zh" and name.startswith("LATIN"))):
                return ()
        parts.append((language, text))
    return tuple(parts) if sum(len(text) for _, text in parts) <= 4000 else ()


def needs_translation(script: Script) -> bool:
    return any(language == "ja" for language, _ in script)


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
    all_groups: bool = False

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
            return cls(env.get("VOICE_OUTPUT_ENABLED", "false").lower() == "true", groups, url, timeout,
                       env.get("VOICE_OUTPUT_ALL_GROUPS", "false").lower() == "true")
        except (ValueError, TypeError):
            return cls()

    def active(self, group_id):
        return (self.enabled and type(group_id) is int and 0 < group_id < 10**15
                and (self.all_groups or group_id in self.groups))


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
            if channels != 1 or width != 2 or not 8000 <= rate <= 96000 or frames <= 0:
                return Audio("format")
            if frames > rate * MAX_AUDIO_SECONDS:
                return Audio("duration")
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
        self._gpu_lock = asyncio.Lock()
        self._songs_cache: tuple[float, list[dict]] | None = None

    async def list_songs(self) -> list[dict]:
        if not self.settings.enabled:
            return []
        if self._songs_cache and time.monotonic() < self._songs_cache[0]:
            return self._songs_cache[1]
        try:
            async with httpx.AsyncClient(timeout=min(2.5, self.settings.timeout), trust_env=False, transport=self.transport) as client:
                response = await client.get(self.settings.url + '/songs')
                response.raise_for_status()
                items = response.json()['songs']
                if not isinstance(items, list):
                    raise ValueError('voice:catalog')
                songs = [meta for item in items if (meta := public_song(item)) is not None]
                ttl = 30
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            songs, ttl = [], 5
        self._songs_cache = time.monotonic() + ttl, songs
        return songs

    async def sing(self, query_or_id: str, *, by_query: bool = False, available=None) -> Audio:
        if by_query:
            return await self.sing_query(query_or_id, available=available)
        if not isinstance(query_or_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', query_or_id):
            return Audio('input')
        if not self.settings.enabled:
            return Audio('unavailable')
        return await self._request('/sing', {'song_id': query_or_id}, available)

    async def sing_query(self, query: str, *, available=None) -> Audio:
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 100:
            return Audio('input')
        if not self.settings.enabled:
            return Audio('unavailable')
        return await self._request('/sing', {'query': query.strip()}, available)

    async def synthesize(self, script: Script, *, available=None) -> Audio:
        if not parse_script(script_payload(script)):
            return Audio("script")
        return await self._request('/tts', {'segments': script_payload(script)}, available)

    async def _request(self, path, payload, available):
        # Group admission is independent; only the GPU transport is serialized.
        async with self._gpu_lock:
            if available is not None and not available():
                return Audio("cancelled")
            return await self._stream_audio(path, payload)

    async def _stream_audio(self, path, payload) -> Audio:
        self.busy = True
        try:
            timeout = max(self.settings.timeout, 55.0) if path == '/sing' and 'query' in payload else self.settings.timeout
            async with asyncio.timeout(timeout):
                async with httpx.AsyncClient(timeout=timeout, trust_env=False,
                                             transport=self.transport, follow_redirects=False) as client:
                    async with client.stream("POST", self.settings.url + path, json=payload) as response:
                        if response.status_code != 200:
                            if path == '/sing' and response.status_code == 404:
                                await response.aread()
                                try:
                                    if response.json() == {'status': 'not_found'}:
                                        return Audio('not_found')
                                except ValueError:
                                    pass
                            if response.status_code in {413, 502}:
                                await response.aread()
                                try:
                                    result = response.json()
                                    status = result.get("status") if type(result) is dict else None
                                except ValueError:
                                    status = None
                                if type(status) is str and status in {"size", "duration", "format", "failed"}:
                                    return Audio(status)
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
