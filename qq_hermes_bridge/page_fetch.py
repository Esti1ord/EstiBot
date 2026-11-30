"""Safe, bounded page fetching for already-ranked public search results."""
from __future__ import annotations

import base64
import ipaddress
import json
import math
import re
import socket
import threading
import time
from contextlib import nullcontext
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Callable, Sequence
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
import httpcore

from .text_utils import contains_authentication_secret


_ALLOWED_CONTENT_TYPES = frozenset({"text/html", "application/xhtml+xml"})
_BLOCK_TAGS = frozenset({"script", "style", "noscript", "template", "svg", "canvas"})
_PARAGRAPH_TAGS = frozenset({"p", "li", "article", "section", "h1", "h2", "h3", "h4"})
_SPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]{1,31}")
_CJK_RUN_RE = re.compile(r"[\u3400-\u9fff]{2,}")

DEFAULT_MAX_PAGE_BYTES = 5_000_000
MAX_PAGE_BYTES = 10_000_000
MAX_SEARCH_RESPONSE_BYTES = 2 * 1024 * 1024
_FAKE_IP_NETWORK = ipaddress.ip_network("198.18.0.0/15")
_FAKE_IP_RESERVED = frozenset(ipaddress.ip_address(x) for x in ("198.18.0.0", "198.18.0.1", "198.18.0.2", "198.19.255.255"))
_DOH_RESOLVE_ENDPOINTS = ("https://223.5.5.5/resolve", "https://1.12.12.12/resolve")
_DOH_PUBLIC_CACHE: dict[str, float] = {}
_DOH_CACHE_LOCK = threading.Lock()


def bounded_search_response(method, endpoint, *, client=None, transport=None, headers, **kwargs):
    session = nullcontext(client) if client is not None else httpx.Client(trust_env=False, transport=transport)
    with session as client:
        headers = {**headers, 'Accept-Encoding': 'identity'}
        if hasattr(client, 'stream'):
            request = client.stream(method, endpoint, headers=headers, **kwargs)
        else:
            request = nullcontext(getattr(client, method.lower())(endpoint, headers=headers, **kwargs))
        with request as response:
            if not 200 <= response.status_code < 300:
                return httpx.Response(response.status_code)
            if response.headers.get('content-encoding', 'identity').lower() != 'identity':
                raise httpx.DecodingError('unsupported search response encoding')
            chunks = (response.content,) if response.is_stream_consumed else response.iter_raw()
            body = bytearray()
            for chunk in chunks:
                if len(body) + len(chunk) > MAX_SEARCH_RESPONSE_BYTES:
                    raise httpx.DecodingError('search response too large')
                body.extend(chunk)
            return httpx.Response(response.status_code, content=bytes(body))


@dataclass(frozen=True)
class PageFetchConfig:
    enabled: bool = False
    max_pages: int = 3
    max_redirects: int = 3
    max_bytes: int = DEFAULT_MAX_PAGE_BYTES
    max_excerpt_chars: int = 8000


@dataclass(frozen=True)
class PageFetchResult:
    ok: bool
    error_type: str = ""
    excerpt: str = field(default="", repr=False)
    published_at: str = field(default="", repr=False)
    next_offset: int | None = None
    total_chars: int = 0
    truncated: bool = False
    links: tuple[str, ...] = field(default=(), repr=False)
    offset: int = 0
    match_found: bool | None = None
    final_url: str = field(default="", repr=False)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._blocked_depth = 0
        self._paragraph_depth = 0
        self._current: list[str] = []
        self.paragraphs: list[str] = []
        self.date_candidates: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.casefold()
        attributes = {str(key).casefold(): str(value or "") for key, value in attrs}
        if lowered == "meta":
            marker = " ".join(
                attributes.get(name, "").casefold()
                for name in ("property", "name", "itemprop")
            )
            if any(token in marker for token in (
                "article:published_time", "datepublished", "publishdate",
                "pubdate", "dc.date", "dcterms.date", "publication_date",
            )):
                self.date_candidates.append(attributes.get("content", "")[:160])
        elif lowered == "time" and attributes.get("datetime"):
            self.date_candidates.append(attributes["datetime"][:160])
        if lowered in _BLOCK_TAGS:
            self._blocked_depth += 1
            return
        if self._blocked_depth == 0 and lowered in _PARAGRAPH_TAGS:
            if self._paragraph_depth == 0:
                self._current = []
            self._paragraph_depth += 1

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.casefold()
        if lowered in _BLOCK_TAGS:
            self._blocked_depth = max(0, self._blocked_depth - 1)
            return
        if self._blocked_depth or lowered not in _PARAGRAPH_TAGS or self._paragraph_depth <= 0:
            return
        self._paragraph_depth -= 1
        if self._paragraph_depth == 0:
            text = _SPACE_RE.sub(" ", " ".join(self._current)).strip()
            if text:
                self.paragraphs.append(text[:12000])
            self._current = []

    def handle_data(self, data: str) -> None:
        if self._blocked_depth == 0 and self._paragraph_depth > 0 and data.strip():
            self._current.append(data)


def _bounded_int(value: object, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def normalized_page_fetch_config(config: PageFetchConfig) -> PageFetchConfig:
    return PageFetchConfig(
        enabled=bool(config.enabled),
        max_pages=_bounded_int(config.max_pages, default=3, minimum=2, maximum=4),
        max_redirects=_bounded_int(config.max_redirects, default=3, minimum=0, maximum=5),
        max_bytes=_bounded_int(config.max_bytes, default=DEFAULT_MAX_PAGE_BYTES, minimum=32_768, maximum=MAX_PAGE_BYTES),
        max_excerpt_chars=_bounded_int(config.max_excerpt_chars, default=8000, minimum=240, maximum=12000),
    )


def _query_terms(value: object) -> set[str]:
    text = str(value or "").casefold()
    terms = {match.group(0) for match in _WORD_RE.finditer(text)}
    for run in _CJK_RUN_RE.findall(text):
        terms.update(run[index:index + 2] for index in range(len(run) - 1))
    return terms


def extract_relevant_text(html: str, query: object, *, max_chars: int = 1200) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(str(html or "")[:MAX_PAGE_BYTES])
        parser.close()
    except Exception:
        return ""
    query_terms = _query_terms(query)
    scored: list[tuple[float, int, str]] = []
    for index, paragraph in enumerate(parser.paragraphs[:500]):
        terms = _query_terms(paragraph)
        overlap = len(query_terms & terms) / max(1, len(query_terms))
        factual_bonus = 0.08 if re.search(r"\d", paragraph) else 0.0
        length_bonus = min(0.12, len(paragraph) / 2400)
        scored.append((overlap + factual_bonus + length_bonus, index, paragraph))
    scored.sort(key=lambda row: (-row[0], row[1]))
    selected = sorted(scored[:32], key=lambda row: row[1])
    limit = _bounded_int(max_chars, default=8000, minimum=240, maximum=12000)
    output: list[str] = []
    for _, _, paragraph in selected:
        candidate = "\n".join([*output, paragraph])
        if len(candidate) > limit:
            remaining = limit - len("\n".join(output)) - (1 if output else 0)
            if remaining >= 80:
                output.append(paragraph[:remaining].rstrip())
            break
        output.append(paragraph)
    return "\n".join(output)[:limit].strip()


_VISIBLE_DATE_RE = re.compile(
    r"(?<!\d)(20\d{2})[-/.年](0?[1-9]|1[0-2])[-/.月](0?[1-9]|[12]\d|3[01])日?(?!\d)"
)
_COMPACT_DATE_RE = re.compile(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)")


def _normalized_date(value: object) -> str:
    raw = str(value or "").strip()[:160]
    if not raw:
        return ""
    parsed: date | None = None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            parsed = parsedate_to_datetime(raw).date()
        except (TypeError, ValueError, OverflowError):
            match = _VISIBLE_DATE_RE.search(raw) or _COMPACT_DATE_RE.search(raw)
            if match:
                try:
                    parsed = date(*(int(part) for part in match.groups()))
                except ValueError:
                    parsed = None
    if parsed is None or not 2000 <= parsed.year <= 2100:
        return ""
    return parsed.isoformat()


def extract_published_date(html: str, excerpt: object = "") -> str:
    """Return one bounded explicit publication date, never a bare year/version."""
    parser = _TextExtractor()
    try:
        parser.feed(str(html or "")[:MAX_PAGE_BYTES])
        parser.close()
    except Exception:
        return ""
    for candidate in parser.date_candidates[:20]:
        normalized = _normalized_date(candidate)
        if normalized:
            return normalized
    return _normalized_date(excerpt)


def _normalized_public_url(value: object) -> tuple[str, str, int] | None:
    raw = str(value or "").strip()
    if not raw or len(raw) > 1200 or any(char.isspace() or ord(char) < 32 for char in raw):
        return None
    try:
        parsed = urlsplit(raw)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    scheme = parsed.scheme.casefold()
    if scheme not in {"http", "https"} or not hostname:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    host = hostname.rstrip(".").casefold()
    if "%" in host:
        return None
    if host == "localhost" or host.endswith(".localhost"):
        return None
    try:
        literal = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        literal = None
    if literal is not None:
        if not literal.is_global:
            return None
        host = str(literal)
    else:
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError:
            return None
    effective_port = port or (443 if scheme == "https" else 80)
    netloc = f"[{host}]" if ":" in host else host
    if port is not None and port != (443 if scheme == "https" else 80):
        netloc = f"{netloc}:{port}"
    return urlunsplit((scheme, netloc, parsed.path or "/", parsed.query, "")), host, effective_port


def public_url(value: object) -> str:
    if type(value) is not str or contains_authentication_secret(value):
        return ""
    normalized = _normalized_public_url(value)
    return normalized[0] if normalized else ""


def _is_fake_ip_candidate(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return isinstance(address, ipaddress.IPv4Address) and address in _FAKE_IP_NETWORK and address not in _FAKE_IP_RESERVED


def _verify_fake_ip_host_via_doh(
    host: str,
    *,
    transport: httpx.BaseTransport | None = None,
    deadline: float | None = None,
) -> str:
    normalized_host = host.rstrip(".").casefold()
    if "." not in normalized_host or normalized_host.endswith(".localhost"):
        return "unsafe_address"
    try:
        ipaddress.ip_address(normalized_host)
    except ValueError:
        pass
    else:
        return "unsafe_address"
    if transport is None:
        with _DOH_CACHE_LOCK:
            if _DOH_PUBLIC_CACHE.get(normalized_host, 0) > time.monotonic():
                return ""

    effective_deadline = time.monotonic() + 3.0 if deadline is None else min(deadline, time.monotonic() + 3.0)
    with httpx.Client(trust_env=False, follow_redirects=False, transport=transport) as client:
        for endpoint in _DOH_RESOLVE_ENDPOINTS:
            ttls = []
            try:
                for record_type in ("1", "28"):
                    remaining = effective_deadline - time.monotonic()
                    if not math.isfinite(remaining) or remaining <= 0:
                        return "timeout" if deadline is not None and time.monotonic() >= deadline else "dns_error"
                    response = client.get(
                        endpoint,
                        params={"name": normalized_host, "type": record_type},
                        timeout=min(1.5, max(0.05, remaining)),
                    )
                    if response.status_code != 200:
                        break
                    payload = response.json()
                    if not isinstance(payload, dict) or payload.get("TC"):
                        break
                    if payload.get("Status") == 3:
                        return "dns_error"
                    if payload.get("Status") != 0:
                        break
                    records = payload.get("Answer") or []
                    if not isinstance(records, list):
                        break
                    for record in records:
                        if not isinstance(record, dict):
                            raise ValueError("invalid DNS answer")
                        if record.get("type") not in (1, 28):
                            continue
                        data = record.get("data")
                        if not isinstance(data, str):
                            raise ValueError("invalid DNS address")
                        address = ipaddress.ip_address(data)
                        if not address.is_global or address.is_multicast:
                            return "unsafe_address"
                        ttl = record.get("TTL")
                        ttls.append(ttl if type(ttl) is int else 0)
                else:
                    if not ttls:
                        return "dns_error"
                    min_ttl = min(ttls)
                    if transport is None and min_ttl >= 30:
                        with _DOH_CACHE_LOCK:
                            if len(_DOH_PUBLIC_CACHE) >= 512 and normalized_host not in _DOH_PUBLIC_CACHE:
                                del _DOH_PUBLIC_CACHE[min(_DOH_PUBLIC_CACHE, key=_DOH_PUBLIC_CACHE.get)]
                            _DOH_PUBLIC_CACHE[normalized_host] = time.monotonic() + min(120, min_ttl)
                    return ""
            except httpx.TimeoutException:
                if deadline is not None and time.monotonic() >= deadline:
                    return "timeout"
                continue
            except (httpx.HTTPError, ValueError, OSError):
                continue
    return "timeout" if deadline is not None and time.monotonic() >= deadline else "dns_error"


def _addresses_are_public(
    host: str,
    port: int,
    resolver: Callable[..., Sequence[tuple[object, ...]]],
    *,
    doh_verifier: Callable[[str], str] | None = None,
    deadline: float | None = None,
) -> tuple[tuple[str, ...], str]:
    if deadline is not None and time.monotonic() >= deadline:
        return (), "timeout"
    try:
        rows = resolver(host, port, type=socket.SOCK_STREAM)
    except (OSError, socket.gaierror):
        return (), "dns_error"
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    for row in rows:
        try:
            raw = row[4][0]
            addresses.append(ipaddress.ip_address(str(raw).split("%", 1)[0]))
        except (IndexError, TypeError, ValueError):
            return (), "dns_error"
    if not addresses:
        return (), "dns_error"
    needs_verification = False
    for address in addresses:
        if _is_fake_ip_candidate(address):
            needs_verification = True
        elif not address.is_global or address.is_multicast:
            return (), "unsafe_address"
    if needs_verification:
        if doh_verifier is not None:
            error = doh_verifier(host)
        elif deadline is None:
            error = _verify_fake_ip_host_via_doh(host)
        else:
            error = _verify_fake_ip_host_via_doh(host, deadline=deadline)
        if error:
            return (), error
    return tuple(dict.fromkeys(str(address) for address in addresses)), ""


class _PinnedBackend(httpcore.SyncBackend):
    """Preserve TLS host identity while connecting only to verified addresses."""

    def __init__(self, pinned: dict[str, tuple[str, ...]]) -> None:
        self._pinned = pinned
        self._delegate = httpcore.SyncBackend()

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        normalized = str(host.decode("ascii") if isinstance(host, bytes) else host).rstrip(".").casefold()
        addresses = self._pinned.get(normalized, ())
        if not addresses:
            raise OSError("unpinned destination")
        last_error: Exception | None = None
        for address in addresses:
            try:
                return self._delegate.connect_tcp(
                    address,
                    port,
                    timeout=timeout,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except (OSError, httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                last_error = exc
        raise last_error or OSError("unreachable destination")


class _CoreResponseStream(httpx.SyncByteStream):
    def __init__(self, stream: Iterable[bytes]) -> None:
        self._stream = stream

    def __iter__(self):
        yield from self._stream

    def close(self) -> None:
        close = getattr(self._stream, "close", None)
        if callable(close):
            close()


class _PinnedHTTPTransport(httpx.BaseTransport):
    """Small public-API adapter around an httpcore pool with our DNS backend."""

    def __init__(self, pinned: dict[str, tuple[str, ...]]) -> None:
        self._pool = httpcore.ConnectionPool(
            network_backend=_PinnedBackend(pinned),
            retries=0,
        )

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        core_request = httpcore.Request(
            method=request.method,
            url=httpcore.URL(
                scheme=request.url.raw_scheme,
                host=request.url.raw_host,
                port=request.url.port,
                target=request.url.raw_path,
            ),
            headers=request.headers.raw,
            content=request.stream,
            extensions=request.extensions,
        )
        try:
            response = self._pool.handle_request(core_request)
        except httpcore.TimeoutException as exc:
            raise httpx.TimeoutException("page fetch timed out", request=request) from exc
        except httpcore.UnsupportedProtocol as exc:
            raise httpx.UnsupportedProtocol("unsupported page protocol", request=request) from exc
        except (httpcore.NetworkError, httpcore.ProtocolError, httpcore.ProxyError) as exc:
            raise httpx.TransportError("page fetch transport failed", request=request) from exc
        return httpx.Response(
            status_code=response.status,
            headers=response.headers,
            stream=_CoreResponseStream(response.stream),
            extensions=response.extensions,
            request=request,
        )

    def close(self) -> None:
        self._pool.close()


class _BorrowedTransport(httpx.BaseTransport):
    """Keep an injected test/caller transport reusable across fetch calls."""

    def __init__(self, delegate: httpx.BaseTransport) -> None:
        self._delegate = delegate

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        return self._delegate.handle_request(request)

    def close(self) -> None:
        return None


def _bounded_public_get(url, *, transport, resolver, deadline, max_bytes, accept, max_redirects: int = 3, reject_secrets=False):
    headers = {"Accept": accept, "Accept-Encoding": "identity", "User-Agent": "qq-hermes-search-fetch/1"}
    for hop in range(max_redirects + 1):
        if time.monotonic() >= deadline:
            raise TimeoutError
        normalized = None if reject_secrets and contains_authentication_secret(url) else _normalized_public_url(url)
        if not normalized:
            raise ValueError("unsafe_address" if hop else "invalid_url")
        safe_url, host, port = normalized
        addresses, error = _addresses_are_public(host, port, resolver, deadline=deadline)
        if not addresses:
            if error == "timeout":
                raise TimeoutError
            raise ValueError(error)
        remaining = deadline - time.monotonic()
        if not math.isfinite(remaining) or remaining <= 0:
            raise TimeoutError
        pinned = _PinnedHTTPTransport({host: addresses}) if transport is None else _BorrowedTransport(transport)
        with httpx.Client(transport=pinned, follow_redirects=False, trust_env=False, headers=headers) as client:
            with client.stream("GET", safe_url, timeout=remaining) as response:
                if time.monotonic() >= deadline:
                    raise TimeoutError
                if response.status_code in (301, 302, 303, 307, 308):
                    location = response.headers.get("location")
                    if not location:
                        raise ValueError("invalid_response")
                    url = urljoin(safe_url, location)
                    continue
                if response.status_code != 200 or response.headers.get("content-encoding", "").strip().lower() not in ("", "identity"):
                    raise ValueError("invalid_response")
                if int(response.headers.get("content-length", 0)) > max_bytes:
                    raise ValueError("too_large")
                body = bytearray()
                for chunk in ((response.content,) if response.is_stream_consumed else response.iter_raw()):
                    if time.monotonic() >= deadline:
                        raise TimeoutError
                    if len(body) + len(chunk) > max_bytes:
                        raise ValueError("too_large")
                    body.extend(chunk)
                return bytes(body)
    raise ValueError("too_many_redirects")


_VIDEO = re.compile(r"^https?://(?:www\.|m\.)?bilibili\.com/video/(?:(BV[0-9A-Za-z]{10})|av(\d+))(?:[/?#]|$)")
_GITHUB = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/(issues|pull|blob)/([^/?#]+)(?:/([^\s?#]+))?)?/?(?:[?#].*)?$")
_NON_OWNERS = frozenset("settings orgs topics trending search login pricing features marketplace explore notifications sponsors".split())


class SafePageFetcher:
    """Fetch public HTML without redirects, proxies, or unbounded bodies."""

    def __init__(
        self,
        config: PageFetchConfig,
        *,
        transport: httpx.BaseTransport | None = None,
        resolver: Callable[..., Sequence[tuple[object, ...]]] = socket.getaddrinfo,
    ) -> None:
        self.config = normalized_page_fetch_config(config)
        self._transport = transport
        self._resolver = resolver

    def _get(self, url, deadline, *, plain=False):
        raw = _bounded_public_get(url, transport=self._transport, resolver=self._resolver, deadline=deadline,
                                  max_bytes=min(self.config.max_bytes, 131072 if plain else 262144),
                                  accept="text/plain" if plain else "application/json", reject_secrets=True)
        if plain and b"\0" in raw:
            raise ValueError("binary")
        return raw.decode("utf-8") if plain else json.loads(raw)

    def _structured(self, url, deadline):
        if video := _VIDEO.match(url):
            key = "bvid=" + video[1] if video[1] else "aid=" + video[2]
            payload = self._get("https://api.bilibili.com/x/web-interface/view?" + key, deadline)
            if payload.get("code") != 0 or not isinstance(payload.get("data"), dict):
                return None
            data = payload["data"]
            stamp = data.get("pubdate")
            published = datetime.fromtimestamp(stamp, timezone(timedelta(hours=8))).date().isoformat() if type(stamp) is int else ""
            stats = data.get("stat") or {}
            counts = " / ".join(f"{label} {stats[key]}" for key, label in zip(
                ("view", "danmaku", "like", "coin", "favorite", "reply"), ("播放", "弹幕", "点赞", "投币", "收藏", "评论")) if key in stats)
            fields = [("标题", data.get("title")), ("UP主", (data.get("owner") or {}).get("name")),
                      ("视频号", data.get("bvid")), ("发布日期", published), ("时长", f"{data['duration']} 秒" if 'duration' in data else ''),
                      ("数据", counts), ("简介", data.get("desc"))]
            pages = data.get("pages") or []
            if len(pages) > 1:
                fields.append(("分P标题列表", "\n".join(page['part'] for page in pages[:10] if page.get('part'))))
        else:
            match = _GITHUB.fullmatch(url)
            if not match or match[1].lower() in _NON_OWNERS:
                return None
            owner, repo, kind, ref, path = match.groups()
            api = f"https://api.github.com/repos/{owner}/{repo}"
            if kind == "blob" and path:
                return f"文件：{owner}/{repo}/{ref}/{path}\n" + self._get(f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}", deadline, plain=True), ""
            if not kind:
                data = self._get(api, deadline)
                if not data.get('full_name'):
                    return None
                published = (data.get('pushed_at') or '')[:10]
                fields = [("仓库", data['full_name']), ("简介", data.get('description')), ("语言", data.get('language')),
                          ("Stars", data.get('stargazers_count')), ("Forks", data.get('forks_count')), ("Open issues", data.get('open_issues_count')),
                          ("License", (data.get('license') or {}).get('name') or (data.get('license') or {}).get('spdx_id')),
                          ("最后推送", published), ("Topics", ', '.join(data.get('topics') or []))]
                try:
                    readme = self._get(api + '/readme', deadline)
                    content = ''.join(readme['content'].split())
                    fields.append(('README', base64.b64decode(content, validate=True).decode('utf-8')[:12000]))
                except Exception:
                    pass
            elif kind in ('issues', 'pull') and ref.isascii() and ref.isdigit() and not path:
                data = self._get(f"{api}/{'issues' if kind == 'issues' else 'pulls'}/{ref}", deadline)
                published = (data.get('created_at') or '')[:10]
                fields = [('标题', data['title']), ('状态', data.get('state')), ('作者', (data.get('user') or {}).get('login')),
                          ('创建日期', published), ('标签', ', '.join(label['name'] for label in data.get('labels') or [])), ('正文', data.get('body'))]
            else:
                return None
        return '\n'.join(f'{label}：{value}' for label, value in fields if value not in (None, '')), published

    def _page(self, text, offset, find, *, final_url, published='', html='', truncated=False, links=()):
        match_found = None
        if find:
            at = text.find(find, offset)
            match_found = at >= 0
            if match_found:
                offset = max(offset, at - 240)
        excerpt = text[offset:offset + self.config.max_excerpt_chars]
        if not excerpt:
            return PageFetchResult(ok=False, error_type="empty_content")
        end = offset + len(excerpt)
        return PageFetchResult(ok=True, excerpt=excerpt, offset=offset, match_found=match_found, final_url=final_url,
                               next_offset=end if end < len(text) else None, total_chars=len(text), links=links,
                               truncated=truncated, published_at=published or (extract_published_date(html, excerpt) if html else ''))

    def fetch(self, url: object, query: object, *, deadline: float, allow_truncated: bool = False, readable: bool = False, offset: int = 0, find: str = "") -> PageFetchResult:
        if not self.config.enabled:
            return PageFetchResult(ok=False, error_type="disabled")
        if type(offset) is not int or not 0 <= offset <= 500000:
            return PageFetchResult(ok=False, error_type="invalid_offset")
        if type(find) is not str or len(find) > 200:
            return PageFetchResult(ok=False, error_type="invalid_find")
        current = str(url or "")
        pinned: dict[str, tuple[str, ...]] = {}
        transport = _BorrowedTransport(self._transport) if self._transport is not None else _PinnedHTTPTransport(pinned)
        try:
            with httpx.Client(
                transport=transport,
                follow_redirects=False,
                trust_env=False,
                headers={
                    "Accept": "text/html,application/xhtml+xml",
                    # Read raw bytes below. Rejecting an origin that ignores
                    # identity encoding avoids a one-chunk decompression bomb.
                    "Accept-Encoding": "identity",
                    "User-Agent": "qq-hermes-search-fetch/1",
                },
            ) as client:
                for hop in range(self.config.max_redirects + 1):
                    normalized = None if contains_authentication_secret(current) else _normalized_public_url(current)
                    if normalized is None:
                        return PageFetchResult(ok=False, error_type="invalid_url")
                    safe_url, host, port = normalized
                    addresses, error_type = _addresses_are_public(host, port, self._resolver, deadline=deadline)
                    if not addresses:
                        return PageFetchResult(ok=False, error_type=error_type)
                    pinned[host] = addresses
                    try:
                        structured = self._structured(safe_url, deadline)
                    except Exception:
                        structured = None
                    remaining = deadline - time.monotonic()
                    if not math.isfinite(remaining) or remaining <= 0:
                        return PageFetchResult(ok=False, error_type="timeout")
                    if structured:
                        return self._page(structured[0], offset, find, published=structured[1], final_url=safe_url)
                    try:
                        with client.stream("GET", safe_url, timeout=max(0.001, remaining)) as response:
                            if response.status_code in {301, 302, 303, 307, 308}:
                                if hop >= self.config.max_redirects:
                                    return PageFetchResult(ok=False, error_type="redirect_limit")
                                location = response.headers.get("location", "")
                                current = urljoin(safe_url, location)
                                continue
                            if response.status_code < 200 or response.status_code >= 300:
                                return PageFetchResult(ok=False, error_type="http_status")
                            content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().casefold()
                            if content_type not in _ALLOWED_CONTENT_TYPES:
                                return PageFetchResult(ok=False, error_type="invalid_content_type")
                            content_encoding = response.headers.get("content-encoding", "").strip().casefold()
                            if content_encoding not in {"", "identity"}:
                                return PageFetchResult(ok=False, error_type="unsupported_content_encoding")
                            content_length = response.headers.get("content-length", "")
                            if content_length:
                                try:
                                    if int(content_length) > self.config.max_bytes and not allow_truncated:
                                        return PageFetchResult(ok=False, error_type="too_large")
                                except ValueError:
                                    pass
                            body = bytearray()
                            truncated = False
                            chunks = (
                                (response.content,)
                                if response.is_stream_consumed
                                else response.iter_raw()
                            )
                            for chunk in chunks:
                                if len(body) + len(chunk) > self.config.max_bytes:
                                    if not allow_truncated:
                                        return PageFetchResult(ok=False, error_type="too_large")
                                    body.extend(chunk[:self.config.max_bytes - len(body)])
                                    truncated = True
                                    break
                                body.extend(chunk)
                                if time.monotonic() >= deadline:
                                    return PageFetchResult(ok=False, error_type="timeout")
                            encoding = response.encoding or "utf-8"
                            try:
                                html = bytes(body).decode(encoding, errors="replace")
                            except LookupError:
                                return PageFetchResult(ok=False, error_type="invalid_encoding")
                            if readable:
                                body_text, parser_truncated, raw_links = _extract_readable_page(html)
                                links = tuple(dict.fromkeys(normalized for link in raw_links
                                    if (normalized := public_url(urljoin(safe_url, link)))))[:16]
                                return self._page(body_text, offset, find, final_url=safe_url, html=html, links=links, truncated=truncated or parser_truncated)
                            excerpt = extract_relevant_text(html, query, max_chars=self.config.max_excerpt_chars)
                            if not excerpt:
                                return PageFetchResult(ok=False, error_type="empty_content")
                            if truncated:
                                note = "（网页过长，仅截取已读取部分，后续正文未读取）"
                                excerpt = note + excerpt[:max(0, self.config.max_excerpt_chars - len(note))]
                            return PageFetchResult(
                                ok=True,
                                final_url=safe_url,
                                excerpt=excerpt,
                                published_at=extract_published_date(html, excerpt),
                                truncated=truncated, offset=offset,
                            )
                    except httpx.TimeoutException:
                        return PageFetchResult(ok=False, error_type="timeout")
                    except httpx.HTTPError:
                        return PageFetchResult(ok=False, error_type="http_error")
        except Exception:
            return PageFetchResult(ok=False, error_type="internal_error")
        return PageFetchResult(ok=False, error_type="redirect_limit")


class _ReadableTextExtractor(HTMLParser):
    """Visible document order, including div/span-only pages, without scoring."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocked = 0
        self.parts = []
        self.chars = 0
        self.truncated = False
        self.links = []

    def append(self, text):
        remaining = 500000 - self.chars
        if len(text) > remaining:
            self.truncated = True
        value = text[:max(0, remaining)]
        if value:
            self.parts.append(value)
            self.chars += len(value)

    def handle_starttag(self, tag, attrs):
        if not self.blocked and tag.casefold() == "a" and len(self.links) < 64:
            href = dict(attrs).get("href")
            if type(href) is str and len(href) <= 1200 and not href.startswith("#"):
                self.links.append(href)
        if tag.casefold() in _BLOCK_TAGS:
            self.blocked += 1
        elif not self.blocked and tag.casefold() in _PARAGRAPH_TAGS | {"div", "br", "tr", "table"}:
            self.append("\n")

    def handle_endtag(self, tag):
        if tag.casefold() in _BLOCK_TAGS:
            self.blocked = max(0, self.blocked - 1)
        elif not self.blocked and tag.casefold() in _PARAGRAPH_TAGS | {"div", "tr", "table"}:
            self.append("\n")

    def handle_data(self, data):
        if not self.blocked:
            self.append(data)


def _extract_readable_page(html: str) -> tuple[str, bool, tuple[str, ...]]:
    parser = _ReadableTextExtractor()
    try:
        parser.feed(html[:MAX_PAGE_BYTES])
        parser.close()
    except Exception:
        return "", False, ()
    lines = [_SPACE_RE.sub(" ", line).strip() for line in "".join(parser.parts).splitlines()]
    return "\n".join(line for line in lines if line), parser.truncated, tuple(parser.links)

def extract_readable_text(html: str) -> tuple[str, bool]:
    text, truncated, _ = _extract_readable_page(html)
    return text, truncated
