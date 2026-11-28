"""Reusable text-cleanup helpers for QQ bot bridge replies.

The helpers in this module are intentionally stateless: callers pass runtime
configuration such as length limits and punctuation-style flags explicitly. This
keeps them reusable across command handlers, tests, and future bridge adapters.
"""
from __future__ import annotations

import re

from .reply_output import review_reply_format


_PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----", re.I)
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{10,}\b", re.I)
_SECRET_ASSIGNMENT_RE = re.compile(
    r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password|passwd|cookie|session(?:id)?)\s*[:=]\s*['\"]?[A-Za-z0-9._~+/=-]{6,}",
    re.I,
)
_CHINESE_SECRET_RE = re.compile(r"(?:密钥|口令|密码|验证码|访问令牌|登录态)\s*[：:=]?\s*[A-Za-z0-9._~+/=-]{4,}")
_COMMON_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{12,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9._-]{10,})\b"
)


def contains_authentication_secret(value: object) -> bool:
    if type(value) is not str:
        return False
    return any(
        pattern.search(value)
        for pattern in (
            _PRIVATE_KEY_RE,
            _BEARER_RE,
            _SECRET_ASSIGNMENT_RE,
            _CHINESE_SECRET_RE,
            _COMMON_TOKEN_RE,
        )
    )


AI_PHRASES = [
    "作为一个AI，",
    "作为一个 AI，",
    "作为AI，",
    "作为 AI，",
    "我无法真正体验。",
    "我无法真正体验",
    "希望这能帮到你。",
    "希望这能帮到你",
]


def apply_punctuation_style(text: str, enabled: bool = True) -> str:
    if not enabled:
        return text
    out = (text or "").strip()
    if not out:
        return out
    # 群聊短回复尽量像手打：去句号/引号，短句用空格替代逗号顿号。
    replacements = {
        "。": "",
        ".": "",
        "“": "",
        "”": "",
        '"': "",
        "‘": "",
        "’": "",
        "'": "",
        "、": " ",
    }
    for old, new in replacements.items():
        out = out.replace(old, new)
    if len(out) <= 80:
        out = out.replace("，", " ").replace(",", " ")
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r" *\n *", "\n", out)
    return out.strip()


def normalize_reply_linebreaks(text: str) -> str:
    """Flatten casual replies while preserving structured code/list formatting."""
    out = (text or "").strip()
    if not out:
        return out
    has_structured_format = "```" in out or re.search(r"(?m)^\s*(?:[-*+]\s+|\d+[.)、]\s+)", out)
    if has_structured_format:
        out = re.sub(r"[ \t]*\n[ \t]*", "\n", out)
        return re.sub(r"\n{3,}", "\n\n", out).strip()
    return re.sub(r"\s*\n+\s*", " ", out).strip()


def prepare_reply_text(
    text: str, punctuation_style_enabled: bool = True, *, preserve_paragraphs: bool = False,
) -> str:
    """Clean reply text without truncating it."""
    out = review_reply_format(text).text
    # Legacy prose normalization would flatten code, quotes or nested lists.
    structured = r"(?m)^(?: {0,3}(?:`{3,}|~{3,})| {4}\S|\t\S|[ \t]*(?:>|[-*+]\s+|\d+[.)、]\s+))"
    if re.search(structured, out) or "`" in out:
        return out
    for phrase in AI_PHRASES:
        out = out.replace(phrase, "")
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    if "⏱" in out or "Timeout" in out or "denying command" in out:
        out = re.sub(r"⏱\s*Timeout\s*[—-]\s*denying command", "", out, flags=re.I).strip()
        out = re.sub(r"Timeout\s*[—-]\s*denying command", "", out, flags=re.I).strip()
    if not preserve_paragraphs:
        out = normalize_reply_linebreaks(out)
    out = apply_punctuation_style(out, enabled=punctuation_style_enabled)
    return out


def finalize_reply(
    text: str,
    *,
    max_chars: int,
    empty_reply: str,
    punctuation_style_enabled: bool = True,
    preserve_paragraphs: bool = False,
) -> str:
    """Clean a normal reply and enforce the caller's hard character budget."""
    out = prepare_reply_text(
        text, punctuation_style_enabled=punctuation_style_enabled,
        preserve_paragraphs=preserve_paragraphs,
    )
    if not out:
        out = empty_reply
    return out[:max_chars]


def clip_context_text(text: str, max_chars: int) -> str:
    """Bound context while retaining both setup and the final question/conditions."""
    if len(text) <= max_chars:
        return text
    marker = "\n（中间内容因长度上限省略）\n"
    if max_chars <= len(marker):
        return marker[:max_chars]
    keep = max_chars - len(marker)
    tail = max(1, keep // 4)
    return text[:keep-tail] + marker + text[-tail:]


def clip_answer_text(text: str, max_chars: int) -> str:
    """Preserve a usable answer and disclose any omitted tail."""
    if len(text) <= max_chars:
        return text
    note = "\n（回答较长，后文因长度上限省略）"
    if max_chars <= len(note) + 20:
        return text[:max(0, max_chars - 1)] + ("…" if max_chars > 0 else "")
    keep = max_chars - len(note)
    prefix = text[:keep]
    end = max(prefix.rfind(mark) for mark in ("。", "！", "？", "\n"))
    if end >= keep - 180:
        prefix = prefix[:end + 1]
    return prefix.rstrip() + note
