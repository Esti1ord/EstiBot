"""Natural, provider-neutral rendering policy for search-backed replies.

Retrieval remains rigorous internally, but QQ output should read like a short
human answer.  Model-authored URLs and internal retrieval artifacts are always
removed.  When traceability is warranted, this module may append one URL chosen
from the bridge's validated evidence set.
"""
from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from .text_utils import clip_answer_text
from .search import policy as search_policy
from .search.contracts import Evidence, EvidenceAssessment


_EVIDENCE_ID_RE = re.compile(r"(?:\[\s*S\d+\s*\]|【\s*S\d+\s*】)", re.IGNORECASE)
_BOUNDARY_RE = re.compile(r"^[<＜]{2,}.*(?:外部搜索证据|search evidence).*[>＞]{2,}$", re.IGNORECASE)
_INLINE_BOUNDARY_RE = re.compile(
    r"[<＜]{2,}\s*(?:外部搜索证据|external search evidence|search evidence)\s*(?:开始|结束|start|end)?\s*[>＞]{2,}",
    re.IGNORECASE,
)
_MARKDOWN_LINK_RE = re.compile(r"\[([^\]\n]{1,160})\]\(https?://[^\s)]+\)", re.IGNORECASE)
_AUTOLINK_RE = re.compile(r"<https?://[^\s<>]+>", re.IGNORECASE)
# Keep the hostname ASCII-shaped so prose such as ``https://a.example。后续``
# cannot be swallowed into the URL token. Internationalized evidence URLs are
# handled by the structured URL validator below; this expression only removes
# untrusted model-authored prose URLs.
_URL_RE = re.compile(
    r"https?://(?:\[[0-9a-f:.]+\]|[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?)"
    r"(?::\d{1,5})?(?:/[^\s<>\]\[（）()，。！？；：、“”‘’]*)?"
    r"(?:\?[^\s<>\]\[（）()，。！？；：、“”‘’]*)?"
    r"(?:#[^\s<>\]\[（）()，。！？；：、“”‘’]*)?",
    re.IGNORECASE,
)
_BARE_URL_RE = re.compile(
    r"(?<![@\w])(?:www\.)?[a-z0-9](?:[a-z0-9.-]{0,120}[a-z0-9])?\."
    r"[a-z]{2,24}(?:/[^\s<>\]\[（）()，。！？；：、“”‘’]*)?",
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
_HIGH_RISK_NUMBER_RE = re.compile(
    r"(?<![\w.])(?:¥|￥|\$)?-?\d+(?:,\d{3})*(?:\.\d+)?\s*"
    r"(?:%|％|美元|人民币|元|万元|亿元|万|亿|倍|人|户|家|台|套|名|位)(?!\w)",
    re.IGNORECASE,
)
_FALSE_REFUSAL_PROXY_RE = re.compile(
    r"(?:没(?:有)?查到|查不到|无法|没法|不能|不敢).{0,12}(?:确认|确定|回答|判断|核实)|"
    r"(?:暂时|目前|现在).{0,8}(?:不确定|不知道|说不准)",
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


def reply_contains_high_risk_number(reply: object) -> bool:
    return bool(_HIGH_RISK_NUMBER_RE.search(str(reply or "")))


def visible_false_refusal_proxy(reply: object, assessment: EvidenceAssessment | None) -> bool:
    """Content-safe proxy: usable evidence followed by a deterministic refusal phrase."""
    status = str(getattr(assessment, "status", "") or "")
    return bool(status in {"sufficient", "qualified"} and _FALSE_REFUSAL_PROXY_RE.search(str(reply or "")))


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
            # Catch legacy numeric IPv4 spellings such as 2130706433 that
            # URL parsers may otherwise treat as an ordinary hostname.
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


def _strip_artifacts(value: object) -> tuple[str, bool]:
    original = str(value or "")
    text = _MARKDOWN_LINK_RE.sub(r"\1", original)
    text = _AUTOLINK_RE.sub("", text)
    def remove_url(match: re.Match[str]) -> str:
        candidate = match.group(0)
        trailing = ""
        while candidate and candidate[-1] in ".,!?;:，。！？；：":
            trailing = candidate[-1] + trailing
            candidate = candidate[:-1]
        return trailing

    text = _URL_RE.sub(remove_url, text)
    text = _BARE_URL_RE.sub(remove_url, text)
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
        # A bare ``来源：`` left after URL removal is retrieval furniture.  A
        # normal sentence such as ``来源：官方今天的公告`` remains useful human
        # prose and must not disappear merely because it starts with 来源.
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


def _truncate_natural_text(value: str, cap: int) -> str:
    """Bound prose without leaving a broken URL or an unexplained hard cut."""
    text = str(value or "").strip()
    limit = max(1, int(cap or 1))
    if len(text) <= limit:
        return text
    if limit == 1:
        return "…"
    window = text[:limit]
    minimum = max(1, min(limit - 1, int(limit * 0.45)))
    sentence_end = max(window.rfind(mark) for mark in ("。", "！", "？", "!", "?", "；", ";", "\n"))
    if sentence_end + 1 >= minimum:
        return window[:sentence_end + 1].strip()
    phrase_end = max(window.rfind(mark) for mark in ("，", ",", "、", " "))
    if phrase_end >= minimum:
        return f"{window[:phrase_end].rstrip(' ，,、；;：:')}…"
    return f"{window[:limit - 1].rstrip()}…"


def render_natural_search_reply(
    reply: object,
    *,
    user_text: object,
    decision_reason: str,
    assessment: EvidenceAssessment | None,
    evidence: object,
    route: str,
    max_chars: int,
    model_owned: bool = False,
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

    assessment_status = str(getattr(assessment, "status", "") or "")
    explicit = search_policy.explicit_source_requested(user_text)
    high_risk = bool(
        decision_reason == "high_risk_metric"
        and reply_contains_high_risk_number(clean)
    )
    trace_mode = "requested" if explicit else "high_risk" if high_risk else "none"
    trace_url = ""
    if (
        route == "direct"
        and not artifact_only
        and trace_mode != "none"
        and (assessment_status == "sufficient" or (model_owned and explicit))
    ):
        trace_evidence = tuple(e for e in evidence if isinstance(e, Evidence) and e.page_verification.status == "verified") if model_owned else evidence
        _, trace_url = select_trace_evidence(trace_evidence)

    cap = max(1, int(max_chars or 1))
    truncate = clip_answer_text if model_owned and route == "direct" else _truncate_natural_text
    if trace_url and trace_mode == "requested":
        suffix = f"\n原文在这里：{trace_url}"
    elif trace_url:
        suffix = f"\n这个数以这里的公开口径为准：{trace_url}"
    else:
        suffix = ""
    if route == "direct" and max_chars == 0:
        return NaturalSearchReply(text=clean + suffix, trace_mode=trace_mode,
                                  trace_attached=bool(trace_url), artifact_stripped=stripped,
                                  privacy_stripped=privacy_stripped)
    if suffix and len(suffix) < cap:
        body_cap = max(1, cap - len(suffix))
        body = truncate(clean, body_cap).rstrip(" ，,;；:：-—")
        clean = f"{body}{suffix}"
    else:
        clean = truncate(clean, cap)
        trace_url = ""
    return NaturalSearchReply(
        text=clean,
        trace_mode=trace_mode,
        trace_attached=bool(trace_url),
        artifact_stripped=stripped,
        privacy_stripped=privacy_stripped,
    )
