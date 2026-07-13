"""Aggregate-only feature extraction for sanitized group messages."""
from __future__ import annotations

import re

from .contracts import (
    APPROVED_ADDRESS_TOKENS,
    APPROVED_DISCOURSE_TOKENS,
    FeatureObservation,
    StyleLearningPolicy,
)


_CQ_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_RAW_ID_RE = re.compile(r"(?<!\d)\d{6,}(?!\d)")
_SEPARATED_ID_RE = re.compile(r"(?<!\d)(?:\d[\s._-]?){6,}(?!\d)")
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_IP_RE = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_ASCII_WORD_RE = re.compile(r"[A-Za-z]{2,}")
_EMOJI_RE = re.compile(r"[😂🤣😭😅🥺😆😁🙂🙃😋🤔😮😱👍👏🎉❤♥]")
_LAUGHTER_RE = re.compile(r"(?:哈){2,}|(?:嘿){2,}|(?:笑死|哈哈|hhh+|lol)", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"[。！？!?~～]+")
_ASCII_TECH_RE = re.compile(r"\b(?:api|sql|http|json|python|java|linux|bug|commit|cpu|gpu)\b", re.IGNORECASE)
_CJK_TECH_RE = re.compile(r"(?:模型|接口|参数|代码|版本|日志|数据库|事务|并发|回滚|调度)")
_CODE_TECH_RE = re.compile(r"`[^`]+`")

_SECRET_MARKERS = (
    "authorization", "bearer ", "api key", "api_key", "apikey", "token",
    "secret", "password", "passwd", "cookie", "密钥", "令牌", "密码",
)
_PRIVATE_MARKERS = (
    "身份证", "银行卡", "手机号", "家庭住址", "住址", "病历", "诊断结果",
    "工资", "欠款", "性取向", "私聊记录", "聊天记录截图",
)
_HARASSMENT_MARKERS = (
    "去死", "杀了你", "弄死你", "人肉", "开盒", "废物", "畜生", "贱人",
    "傻逼", "妈的", "滚你妈",
)
_FORMAL_MARKERS = ("请问", "麻烦", "劳烦", "感谢", "您好", "是否可以", "能否")
_SOFT_MARKERS = ("可能", "也许", "要不", "可以的话", "感觉", "我觉得", "方便吗")
_DIRECT_MARKERS = ("直接", "赶紧", "快点", "别", "就", "给我")
_HUMOR_MARKERS = ("笑死", "好家伙", "难绷", "离谱", "蚌埠住", "抽象", "整活")
_TEASING_MARKERS = ("你小子", "又来", "就这", "可以啊你", "真有你的")

def extract_style_observation(value: object, *, policy: StyleLearningPolicy | None = None) -> FeatureObservation | None:
    """Return bounded aggregate observations, never a retained message sample."""
    active_policy = policy if type(policy) is StyleLearningPolicy else StyleLearningPolicy()
    if type(value) is not str:
        return None
    if not value or len(value) > active_policy.max_input_chars:
        return None
    if (
        _CONTROL_RE.search(value)
        or _CQ_RE.search(value)
        or _URL_RE.search(value)
        or _RAW_ID_RE.search(value)
        or _SEPARATED_ID_RE.search(value)
        or _EMAIL_RE.search(value)
        or _IP_RE.search(value)
    ):
        return None
    compact = re.sub(r"\s+", " ", value).strip()
    if len(compact) < 2 or compact.startswith("/") or compact.lower() == "jrrp":
        return None
    lowered = compact.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        return None
    if any(marker in compact for marker in _PRIVATE_MARKERS):
        return None
    if any(marker in compact for marker in _HARASSMENT_MARKERS):
        return None

    length = len(compact)
    sentence_count = max(1, len([part for part in _SENTENCE_RE.split(compact) if part.strip()]))
    punctuation_count = sum(1 for char in compact if char in "，。！？!?、；：…~～,.:")
    emoji_count = len(_EMOJI_RE.findall(compact))
    laughter = bool(_LAUGHTER_RE.search(compact))
    cjk_count = len(_CJK_RE.findall(compact))
    ascii_words = _ASCII_WORD_RE.findall(compact)
    technical_count = (
        len(_ASCII_TECH_RE.findall(compact))
        + len(_CJK_TECH_RE.findall(compact))
        + len(_CODE_TECH_RE.findall(compact))
    )

    features = (
        ("message_length", _length_band(length)),
        ("sentence_count", "one" if sentence_count == 1 else "two" if sentence_count == 2 else "multi"),
        ("formality", "formal" if any(marker in compact for marker in _FORMAL_MARKERS) else "casual"),
        ("directness", _directness_band(compact)),
        ("humor", "present" if laughter or any(marker in compact for marker in _HUMOR_MARKERS) else "absent"),
        ("mild_teasing", "present" if any(marker in compact for marker in _TEASING_MARKERS) else "absent"),
        ("emoji_density", _density_band(emoji_count, length, low=0.015, high=0.06)),
        ("laughter", "present" if laughter else "absent"),
        ("punctuation_density", _density_band(punctuation_count, length, low=0.035, high=0.11)),
        ("code_switching", "common" if ascii_words and cjk_count >= 2 else "rare"),
        ("technical_detail", "deep" if technical_count >= 2 else "balanced" if technical_count else "minimal"),
    )
    address = _matched_tokens(compact, APPROVED_ADDRESS_TOKENS)
    discourse = _matched_tokens(compact, APPROVED_DISCOURSE_TOKENS)
    return FeatureObservation(features=features, address_tokens=address, discourse_tokens=discourse)


def _length_band(length: int) -> str:
    if length <= 8:
        return "very_short"
    if length <= 18:
        return "short"
    if length <= 40:
        return "balanced"
    return "detailed"


def _directness_band(text: str) -> str:
    if any(marker in text for marker in _SOFT_MARKERS):
        return "soft"
    if any(marker in text for marker in _DIRECT_MARKERS):
        return "blunt"
    return "direct"


def _density_band(count: int, length: int, *, low: float, high: float) -> str:
    ratio = count / max(1, length)
    if count == 0 or ratio < low:
        return "none" if count == 0 else "low"
    if ratio >= high:
        return "high"
    return "medium"


def _matched_tokens(text: str, approved: frozenset[str]) -> tuple[str, ...]:
    selected: list[str] = []
    for token in sorted(approved, key=lambda item: (-len(item), item)):
        if token not in text or any(token in existing for existing in selected):
            continue
        selected.append(token)
        if len(selected) >= 2:
            break
    return tuple(selected)
