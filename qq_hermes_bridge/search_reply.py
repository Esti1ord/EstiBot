"""Natural, provider-neutral rendering policy for search-backed replies.

Model-authored URLs and internal retrieval artifacts are always removed. When
the user explicitly requests a source link, this module attaches at most one
verified URL chosen from the bridge's validated evidence set.
"""
from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from .text_utils import clip_answer_text
from .search import policy as search_policy
from .search.contracts import Evidence


_EVIDENCE_ID_RE = re.compile(r"(?:\[\s*S\d+\s*\]|【\s*S\d+\s*】)", re.IGNORECASE)
_BOUNDARY_RE = re.compile(r"^[<＜]{2,}.*(?:外部搜索证据|search evidence).*[>＞]{2,}$", re.IGNORECASE)
_INLINE_BOUNDARY_RE = re.compile(
    r"[<＜]{2,}\s*(?:外部搜索证据|external search evidence|search evidence)\s*(?:开始|结束|start|end)?\s*[>＞]{2,}",
    re.IGNORECASE,
)
_MARKDOWN_LINK_RE = re.compile(r"\[([^\]\n]{1,160})\]\(https?://[^\s)]+\)", re.IGNORECASE)
_AUTOLINK_RE = re.compile(r"<https?://[^\s<>]+>", re.IGNORECASE)
_URL_RE = re.compile(
    r"https?://(?:\[[0-9a-f:.]+\]|[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?)"
    r"(?::\d{1,5})?(?:/[^\s\u4e00-\u9fff<>\]\[（）()，。！？；：、“”‘’]*)?"
    r"(?:\?[^\s\u4e00-\u9fff<>\]\[（）()，。！？；：、“”‘’]*)?"
    r"(?:#[^\s\u4e00-\u9fff<>\]\[（）()，。！？；：、“”‘’]*)?",
    re.IGNORECASE,
)
_BARE_URL_RE = re.compile(
    r"(?<![@\w])(?:www\.)?[a-z0-9](?:[a-z0-9.-]{0,120}[a-z0-9])?\."
    r"[a-z]{2,24}(?:/[^\s\u4e00-\u9fff<>\]\[（）()，。！？；：、“”‘’]*)?",
    re.IGNORECASE,
)
_LEADING_REPORT_RE = re.compile(
    r"^\s*(?:根据(?:搜索|检索)(?:结果|到的资料)?|综合(?:以上|搜索到的)?资料(?:来看)?|"
    r"以下是(?:详细)?分析|经(?:过)?搜索(?:后)?|从搜索结果来看|"
    r"作为(?:一个)?(?:ai|人工智能)(?:语言)?模型(?:，|,)?(?:我)?)[，,:：。\s-]*",
    re.IGNORECASE,
)
_SOURCE_HEADER_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:参考(?:资料|来源)|资料来源|来源(?:列表)?|引用|链接汇总|sources?|references?)\s*[：:]?\s*$",
    re.IGNORECASE,
)
_SOURCE_ITEM_RE = re.compile(
    r"^\s*(?:[-*•]|\d+[.)、])?\s*(?:来源|出处|链接|source)\s*[：:]",
    re.IGNORECASE,
)
_EMPTY_SOURCE_ITEM_RE = re.compile(
    r"^\s*(?:[-*•]|\d+[.)、])?\s*(?:来源|出处|链接|source)\s*[：:]?\s*$",
    re.IGNORECASE,
)
_INTERNAL_LINE_RE = re.compile(
    r"(?:searchplan|检索计划|搜索计划|证据编号|内部证据|排名分数|provider\s*(?:name|id)?|"
    r"由\s*(?:anysearch|searxng)\s*(?:提供|检索|搜索)|(?:anysearch|searxng)\s*provider|"
    r"(?:anysearch|searxng)\s*(?:返回|结果|检索|搜索)|(?:搜索|检索)(?:服务|提供商|provider).*?(?:anysearch|searxng))",
    re.IGNORECASE,
)
_TRACKING_KEYS = frozenset({
    "dclid", "fbclid", "gclid", "igshid", "mc_cid", "mc_eid", "msclkid",
    "ref", "ref_src", "spm", "vero_id", "yclid", "campaign", "campaign_id",
})
_SECRET_QUERY_KEY_PARTS = frozenset({
    "access_token", "apikey", "api_key", "auth", "authorization", "credential",
    "key", "password", "secret", "session", "sig", "signature", "token",
})
_MAX_TRACE_URL_CHARS = 320


@dataclass(frozen=True)
class NaturalSearchReply:
    text: str
    trace_mode: str = "none"
    trace_attached: bool = False
    artifact_stripped: bool = False
    privacy_stripped: bool = False


def _contains_private_artifact(value: object) -> bool:
    text = str(value or "")
    if _INTERNAL_LINE_RE.search(text):
        return True
    for raw_url in _URL_RE.findall(text):
        try:
            parsed = urlsplit(raw_url)
            if parsed.username or parsed.password:
                return True
            if any(
                (
                    (normalized := re.sub(r"[^a-z0-9]+", "_", key.casefold()).strip("_"))
                    in _SECRET_QUERY_KEY_PARTS
                    or any(
                        normalized.startswith(f"{part}_") or normalized.endswith(f"_{part}")
                        for part in _SECRET_QUERY_KEY_PARTS
                    )
                )
                for key, _value in parse_qsl(parsed.query, keep_blank_values=True)
            ):
                return True
        except (TypeError, ValueError):
            return True
    return False


def _clean_public_trace_url(value: object) -> str:
    raw = str(value or "").strip()
    if (
        not raw
        or len(raw) > _MAX_TRACE_URL_CHARS
        or "\\" in raw
        or re.search(r"[\s\x00-\x1f\x7f]", raw)
    ):
        return ""
    try:
        parsed = urlsplit(raw)
        scheme = parsed.scheme.casefold()
        unicode_host = (parsed.hostname or "").rstrip(".").casefold()
        if scheme not in {"http", "https"} or not unicode_host or parsed.username or parsed.password:
            return ""
        host = unicode_host.encode("idna").decode("ascii").casefold()
        if (
            not host
            or len(host) > 253
            or any(not label or len(label) > 63 for label in host.split("."))
            or host in {"localhost", "localdomain"}
            or host.endswith((".localhost", ".local", ".internal", ".home", ".lan"))
        ):
            return ""
        try:
            address = ipaddress.ip_address(host.strip("[]"))
            if not address.is_global:
                return ""
        except ValueError:
            try:
                packed_v4 = socket.inet_aton(host)
            except OSError:
                packed_v4 = None
            if packed_v4 is not None and not ipaddress.ip_address(packed_v4).is_global:
                return ""
        port = parsed.port
        if port is not None and not (
            (scheme == "http" and port == 80)
            or (scheme == "https" and port == 443)
        ):
            return ""
        netloc = f"[{host}]" if ":" in host else host
        decoded_path = unquote(parsed.path or "/")
        if re.search(r"[\x00-\x1f\x7f]", decoded_path):
            return ""
        path = quote(decoded_path, safe="/!$&'()*+,-._~:@")
        query_items: list[tuple[str, str]] = []
        for key, item in parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=24):
            normalized_key = key.casefold().strip()
            if (
                normalized_key in _TRACKING_KEYS
                or normalized_key.startswith("utm_")
                or any(part in normalized_key for part in _SECRET_QUERY_KEY_PARTS)
                or re.search(r"[\x00-\x1f\x7f]", f"{key}{item}")
            ):
                continue
            query_items.append((key[:80], item[:160]))
        query = urlencode(query_items)
        clean = urlunsplit((scheme, netloc, path or "/", query, ""))
    except (TypeError, UnicodeError, ValueError):
        return ""
    return clean if len(clean) <= _MAX_TRACE_URL_CHARS else ""


_URL_SENTINEL = "\x00URL\x00"


def _strip_artifacts(value: object) -> tuple[str, bool]:
    original = str(value or "")
    text = _MARKDOWN_LINK_RE.sub(r"\1", original)
    text = _AUTOLINK_RE.sub(_URL_SENTINEL, text)

    def remove_url(match: re.Match[str]) -> str:
        candidate = match.group(0)
        trailing = ""
        while candidate and candidate[-1] in ".,!?;:，。！？；：":
            trailing = candidate[-1] + trailing
            candidate = candidate[:-1]
        return _URL_SENTINEL + trailing

    text = _URL_RE.sub(remove_url, text)
    text = _BARE_URL_RE.sub(remove_url, text)
    text = re.sub(rf"([在去到从于])\s*{_URL_SENTINEL}\s*(?=的)", r"\1相关", text)
    text = text.replace(_URL_SENTINEL, "")
    text = _EVIDENCE_ID_RE.sub("", text)
    text = _INLINE_BOUNDARY_RE.sub("", text)
    kept: list[str] = []
    skipping_source_list = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if kept and not skipping_source_list:
                kept.append("")
            continue
        if _BOUNDARY_RE.match(line) or _INTERNAL_LINE_RE.search(line):
            continue
        if _SOURCE_HEADER_RE.match(line):
            skipping_source_list = True
            continue
        if skipping_source_list:
            if re.match(r"^\s*(?:[-*•]|\d+[.)、])", line) or _SOURCE_ITEM_RE.match(line):
                continue
            skipping_source_list = False
        if _EMPTY_SOURCE_ITEM_RE.match(line):
            continue
        kept.append(line)
    clean = "\n".join(kept).strip()
    clean = re.sub(
        r"\s*(?:参考(?:资料|来源)|资料来源|来源列表|链接汇总)\s*[：:]?\s*$",
        "",
        clean,
        flags=re.IGNORECASE,
    ).rstrip()
    while True:
        revised = _LEADING_REPORT_RE.sub("", clean, count=1).lstrip()
        if revised == clean:
            break
        clean = revised
    clean = re.sub(r"[ \t]+([，。！？；：,.!?;:])", r"\1", clean)
    clean = re.sub(r"[ \t]{2,}", " ", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip(" \n-—:：")
    return clean, clean != original.strip()


def select_trace_evidence(
    evidence: object,
) -> tuple[Evidence | None, str]:
    items = tuple(evidence if isinstance(evidence, (tuple, list)) else ())
    order = tuple(sorted(
        range(len(items)),
        key=lambda index: (
            not bool(getattr(items[index], "original_source", False)),
            getattr(getattr(items[index], "page_verification", None), "status", "") != "verified",
            index,
        ),
    ))
    for index in order:
        if index < 0 or index >= len(items):
            continue
        item = items[index]
        if not isinstance(item, Evidence):
            continue
        url = _clean_public_trace_url(item.url)
        if url:
            return item, url
    return None, ""


def render_natural_search_reply(
    reply: object,
    *,
    user_text: object,
    evidence: object,
    route: str = "direct",
    max_chars: int = 0,
) -> NaturalSearchReply:
    """Remove retrieval artifacts and optionally attach one verified trace URL."""
    privacy_stripped = _contains_private_artifact(reply)
    clean, stripped = _strip_artifacts(reply)
    artifact_only = not clean
    if not clean and route == "proactive":
        return NaturalSearchReply(text="", artifact_stripped=True, privacy_stripped=privacy_stripped)
    if not clean:
        clean = "这件事我目前还没法可靠确认。"
        stripped = True

    explicit = search_policy.explicit_source_requested(user_text)
    trace_mode = "requested" if explicit else "none"
    trace_url = ""
    if route == "direct" and not artifact_only and explicit:
        items = tuple(evidence if isinstance(evidence, (tuple, list)) else ())
        verified = tuple(e for e in items if isinstance(e, Evidence) and e.page_verification.status == "verified")
        _, trace_url = select_trace_evidence(verified)

    suffix = f"\n原文在这里：{trace_url}" if trace_url else ""
    if route == "direct" and max_chars == 0:
        return NaturalSearchReply(
            text=clean + suffix,
            trace_mode=trace_mode,
            trace_attached=bool(trace_url),
            artifact_stripped=stripped,
            privacy_stripped=privacy_stripped,
        )
    cap = max(1, int(max_chars or 1))
    if suffix and len(suffix) < cap:
        body_cap = max(1, cap - len(suffix))
        body = clip_answer_text(clean, body_cap).rstrip(" ，,;；:：-—")
        clean = f"{body}{suffix}"
    else:
        clean = clip_answer_text(clean, cap)
        trace_url = ""
    return NaturalSearchReply(
        text=clean,
        trace_mode=trace_mode,
        trace_attached=bool(trace_url),
        artifact_stripped=stripped,
        privacy_stripped=privacy_stripped,
    )
