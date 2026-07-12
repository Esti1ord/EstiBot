"""Pure deterministic evidence normalization, deduplication, and ranking.

The module consumes only typed search contracts.  Provider transports and
runtime orchestration must validate provenance/page metadata before opting into
``trust_bridge_metadata``; the default path fails closed and discards those
provider-spoofable fields before they can affect ranking.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import re
from typing import Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import policy
from .contracts import Evidence, PageVerification, RetrievalPlan


_TRACKING_QUERY_KEYS = frozenset({
    "dclid", "fbclid", "gclid", "igshid", "mc_cid", "mc_eid", "msclkid",
    "ref", "ref_src", "spm", "vero_id", "yclid",
})
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]{1,31}")
_CJK_RUN_RE = re.compile(r"[\u3400-\u9fff]{2,}")
_DATE_PREFIX_RE = re.compile(
    r"(?<!\d)((?:19|20|21)\d{2})[-/.年](\d{1,2})(?:[-/.月](\d{1,2}))?"
)
_ORIGINAL_PATH_MARKERS = (
    "/announcement", "/blog/", "/docs/", "/news/", "/press/", "/release",
    "/report", "/statistics",
)
_AGGREGATION_MARKERS = (
    "aggregator", "/amp/", "/search", "/tag/", "/topic/", "转载", "汇总", "聚合",
)
_MATCHUP_RE = re.compile(
    r"(?i)([A-Za-z0-9][A-Za-z0-9._-]{1,20})\s*(?:vs\.?|v\.?|对阵|迎战|打)\s*"
    r"([A-Za-z0-9][A-Za-z0-9._-]{1,20})"
)


def evidence_dedupe_key(item: Evidence) -> tuple[str, ...]:
    """Return the historical tracking-free URL key or bounded content key."""
    try:
        parsed = urlsplit(str(item.url or "").strip())
        hostname = (parsed.hostname or "").casefold()
        if parsed.scheme.casefold() in {"http", "https"} and hostname:
            port = parsed.port
            netloc = hostname
            if port and not (
                (parsed.scheme.casefold() == "http" and port == 80)
                or (parsed.scheme.casefold() == "https" and port == 443)
            ):
                netloc = f"{hostname}:{port}"
            path = parsed.path.rstrip("/") or "/"
            query = urlencode(sorted(
                (key, value)
                for key, value in parse_qsl(parsed.query, keep_blank_values=True)
                if key.casefold() not in _TRACKING_QUERY_KEYS
                and not key.casefold().startswith("utm_")
            ))
            normalized = urlunsplit((parsed.scheme.casefold(), netloc, path, query, ""))
            return ("url", normalized)
    except (TypeError, ValueError):
        pass
    return (
        "content",
        " ".join(str(item.title or "").split()).casefold(),
        " ".join(str(item.snippet or "").split()).casefold(),
    )


def site_key(value: object) -> str:
    try:
        host = (urlsplit(str(value or "")).hostname or "").rstrip(".").casefold()
    except (TypeError, ValueError):
        return ""
    if host.startswith("www."):
        host = host[4:]
    labels = [label for label in host.split(".") if label]
    if len(labels) <= 2:
        return host
    common_second_level = {"ac", "co", "com", "edu", "gov", "net", "org"}
    if len(labels[-1]) == 2 and labels[-2] in common_second_level and len(labels) >= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def search_terms(value: object) -> set[str]:
    try:
        text = str(value or "").casefold()
    except Exception:
        return set()
    terms = {match.group(0) for match in _WORD_RE.finditer(text)}
    for run in _CJK_RUN_RE.findall(text):
        terms.update(run[index:index + 2] for index in range(len(run) - 1))
    return {term for term in terms if term not in {"一下", "帮我", "搜索", "最新", "官方", "新闻"}}


def parse_published_date(value: object) -> date | None:
    try:
        raw = str(value or "").strip()[:80]
    except Exception:
        return None
    if not raw:
        return None
    normalized = raw.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        parsed = None
    if parsed is not None:
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        # Preserve the publisher-provided local calendar day; do not convert it
        # to UTC before taking the date.
        return parsed.date()
    match = _DATE_PREFIX_RE.search(raw)
    if match is None:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3) or 1))
    except ValueError:
        return None


def query_year_for_month_day(plan: RetrievalPlan | None, today: date) -> int | None:
    if plan is None:
        return None
    current_date = today if isinstance(today, date) else date.today()
    years = {
        int(value)
        for value in re.findall(
            r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", plan.intent.subject,
        )
    }
    if len(years) == 1:
        year = next(iter(years))
        return year if abs(year - current_date.year) <= 1 else None
    if plan.intent.target_date is not None:
        return plan.intent.target_date.year
    return current_date.year


def _page_excerpt(item: Evidence) -> str:
    verification = item.page_verification
    return verification.excerpt if isinstance(verification, PageVerification) else ""


def evidence_published_date(
    item: Evidence,
    *,
    plan: RetrievalPlan | None = None,
    today: date | None = None,
) -> date | None:
    explicit = parse_published_date(item.published_at)
    if explicit is not None:
        return explicit
    text = " ".join(
        str(value or "") for value in (item.title, item.snippet, _page_excerpt(item))
    )[:6000]
    match = policy.EXPLICIT_DAY_DATE_RE.search(text) or policy.COMPACT_DAY_DATE_RE.search(text)
    if match is None:
        current_date = today if isinstance(today, date) else date.today()
        year = query_year_for_month_day(plan, current_date)
        month_day = policy.MONTH_DAY_RE.search(text)
        if month_day is None or year is None:
            return None
        try:
            month = month_day.group(1) or month_day.group(3)
            day = month_day.group(2) or month_day.group(4)
            inferred = date(year, int(month), int(day))
        except (TypeError, ValueError):
            return None
        if (
            plan is None or plan.intent.target_date is None
        ) and not re.search(
            r"(?<!\d)(?:19|20|21)\d{2}(?!\d)",
            plan.intent.subject if plan is not None else "",
        ):
            distance = (current_date - inferred).days
            if not -2 <= distance <= 45:
                return None
        return inferred
    try:
        return date(*(int(part) for part in match.groups()))
    except (TypeError, ValueError):
        return None


def relevance_score(item: Evidence, primary_terms: set[str], expansion_terms: set[str]) -> float:
    if not primary_terms and not expansion_terms:
        return 0.5
    title_terms = search_terms(item.title)
    snippet_terms = search_terms(f"{item.snippet} {_page_excerpt(item)}")
    source_terms = search_terms(site_key(item.url).replace(".", " "))
    primary = primary_terms or expansion_terms
    expansion_only = expansion_terms - primary
    title_overlap = len(primary & title_terms) / len(primary)
    snippet_overlap = len(primary & snippet_terms) / len(primary)
    source_overlap = len(primary & source_terms) / len(primary)
    expansion_bonus = 0.0
    if expansion_only:
        combined_terms = title_terms | snippet_terms | source_terms
        expansion_bonus = 0.08 * len(expansion_only & combined_terms) / len(expansion_only)
    return min(
        1.0,
        0.65 * title_overlap
        + 0.25 * snippet_overlap
        + 0.10 * source_overlap
        + expansion_bonus,
    )


def _date_constraint_applied(item: Evidence) -> bool:
    return any(record.date_constraint_applied for record in item.provenance)


def is_time_sensitive(plan: RetrievalPlan) -> bool:
    return plan.category == "news" or plan.intent.reason in {"current", "volatile", "event_schedule"}


def freshness_score(
    item: Evidence,
    *,
    time_sensitive: bool,
    today: date,
    plan: RetrievalPlan | None = None,
) -> float:
    current_date = today if isinstance(today, date) else date.today()
    published = evidence_published_date(item, plan=plan, today=current_date)
    if published is None:
        if (
            plan is not None
            and plan.intent.reason == "event_schedule"
            and _date_constraint_applied(item)
        ):
            text = " ".join(
                str(value or "") for value in (item.title, item.snippet, _page_excerpt(item))
            )[:3000]
            if policy.contains_any(text, policy.EVENT_SCHEDULE_MARKERS) and _MATCHUP_RE.search(text):
                return 0.9
        return 0.18 if time_sensitive else 0.55
    age_days = (current_date - published).days
    if age_days < -2:
        return 0.0
    age_days = max(0, age_days)
    if time_sensitive:
        if age_days <= 1:
            return 1.0
        if age_days <= 3:
            return 0.9
        if age_days <= 7:
            return 0.75
        if age_days <= 30:
            return 0.45
        if age_days <= 365:
            return 0.15
        return 0.05
    if age_days <= 30:
        return 1.0
    if age_days <= 365:
        return 0.85
    if age_days <= 365 * 5:
        return 0.65
    return 0.4


def authority_score(item: Evidence, query_terms: set[str]) -> float:
    try:
        parsed = urlsplit(item.url)
    except (TypeError, ValueError):
        return 0.0
    host = (parsed.hostname or "").casefold()
    if not host:
        return 0.0
    site = site_key(item.url)
    score = 0.35
    if parsed.scheme.casefold() == "https":
        score += 0.08
    path = (parsed.path or "/").casefold()
    if any(marker in path for marker in _ORIGINAL_PATH_MARKERS):
        score += 0.20
    domain_terms = search_terms(site.replace(".", " ").replace("-", " "))
    public_entity_terms = {term for term in query_terms if re.search(r"[a-z0-9]", term)}
    if public_entity_terms and domain_terms & public_entity_terms:
        score += 0.27
    combined = f"{host}{path} {item.title}".casefold()
    if any(marker in combined for marker in _AGGREGATION_MARKERS):
        score -= 0.22
    if site.endswith((".gov", ".gov.cn", ".edu", ".edu.cn")):
        score += 0.10
    return max(0.0, min(1.0, score))


def completeness_score(item: Evidence) -> float:
    score = 0.0
    title = str(item.title or "").strip()
    snippet = f"{item.snippet or ''} {_page_excerpt(item)}".strip()
    title_terms = search_terms(title)
    snippet_terms = search_terms(snippet)
    if title:
        score += 0.10
    if len(title_terms) >= 2:
        score += 0.15
    if snippet:
        score += 0.08
    if len(snippet_terms) >= 5:
        score += 0.16
    if len(snippet_terms) >= 12:
        score += 0.16
    if evidence_published_date(item) is not None:
        score += 0.20
    if site_key(item.url):
        score += 0.15
    return min(1.0, score)


def _verification_key(verification: PageVerification) -> tuple[object, ...]:
    status_priority = {
        "verified": 0,
        "not_attempted": 1,
        "timeout": 2,
        "failed": 3,
        "rejected": 4,
    }
    return (
        status_priority.get(verification.status, 5),
        -len(search_terms(verification.excerpt)),
        0 if parse_published_date(verification.published_at) is not None else 1,
        verification.published_at.casefold(),
        verification.excerpt.casefold(),
        verification.error_type.casefold(),
        verification.verified_at.isoformat() if verification.verified_at is not None else "",
    )


def _evidence_tie_key(item: Evidence) -> tuple[object, ...]:
    verification = item.page_verification
    return (
        item.title.casefold(),
        item.snippet.casefold(),
        item.url.casefold(),
        item.published_at.casefold(),
        item.source.casefold(),
        _verification_key(verification),
    )


def _provenance_key(record: object) -> tuple[object, ...]:
    return (
        record.provider_key,
        record.role,
        record.query_variant_id,
        record.query_purpose,
        record.date_constraint_applied,
        record.domain_constraint_applied,
        record.cached,
        record.retrieved_at.isoformat(),
        record.provider_rank,
        record.provider_score is None,
        record.provider_score if record.provider_score is not None else 0.0,
    )


def prefer_duplicate(left: Evidence, right: Evidence) -> Evidence:
    left_quality = completeness_score(left)
    right_quality = completeness_score(right)
    if right_quality != left_quality:
        winner = right if right_quality > left_quality else left
    else:
        winner = min((left, right), key=_evidence_tie_key)
    provenance = tuple(sorted(
        dict.fromkeys((*left.provenance, *right.provenance)),
        key=_provenance_key,
    ))[:32]
    verification = min(
        (left.page_verification, right.page_verification),
        key=_verification_key,
    )
    return replace(
        winner,
        provenance=provenance,
        page_verification=verification,
        original_source=False,
    )


def is_original_evidence(item: Evidence, plan: RetrievalPlan) -> bool:
    try:
        parsed = urlsplit(item.url)
    except (TypeError, ValueError):
        return False
    site = site_key(item.url)
    path = (parsed.path or "/").casefold()
    query_terms = search_terms(plan.intent.subject)
    site_terms = search_terms(site.replace(".", " ").replace("-", " "))
    entity_terms = {term for term in query_terms if re.search(r"[a-z0-9]", term)}
    institutional = site.endswith((".gov", ".gov.cn", ".edu", ".edu.cn"))
    original_path = any(marker in path for marker in _ORIGINAL_PATH_MARKERS)
    entity_domain = bool(entity_terms and entity_terms & site_terms)
    return bool(site and (institutional or (entity_domain and original_path)))


def _admit(item: Evidence, *, trust_bridge_metadata: bool) -> Evidence:
    if trust_bridge_metadata:
        return replace(item, original_source=False)
    return replace(
        item,
        provenance=(),
        page_verification=PageVerification(),
        original_source=False,
    )


def rank_evidence(
    evidence: Iterable[Evidence],
    plan: RetrievalPlan,
    *,
    today: date | None = None,
    trust_bridge_metadata: bool = False,
) -> tuple[Evidence, ...]:
    """Rank typed evidence with historical weights and deterministic ties."""
    if not isinstance(plan, RetrievalPlan):
        return ()
    try:
        iterator = iter(evidence)
    except (TypeError, ValueError):
        return ()
    deduplicated: dict[tuple[str, ...], Evidence] = {}
    first_seen: dict[tuple[str, ...], int] = {}
    try:
        for index, raw_item in enumerate(iterator):
            if index >= 200:
                break
            if not isinstance(raw_item, Evidence):
                continue
            item = _admit(raw_item, trust_bridge_metadata=trust_bridge_metadata)
            key = evidence_dedupe_key(item)
            if key in deduplicated:
                deduplicated[key] = prefer_duplicate(deduplicated[key], item)
            else:
                deduplicated[key] = item
                first_seen[key] = index
    except Exception:
        # A hostile/custom iterable must not escape content through an error.
        return ()
    items = list(deduplicated.items())
    if not items:
        return ()
    primary_terms = search_terms(plan.intent.subject)
    expansion_terms: set[str] = set()
    for variant in plan.variants:
        expansion_terms.update(search_terms(variant.text))
    sites = [site_key(item.url) for _, item in items]
    site_counts = Counter(site for site in sites if site)
    time_sensitive = is_time_sensitive(plan)
    current_date = today if isinstance(today, date) else date.today()

    scored: list[tuple[float, str, int, Evidence]] = []
    for key, item in items:
        site = site_key(item.url)
        independence = 1.0 if site_counts.get(site, 1) <= 1 else 0.75
        score = (
            0.36 * relevance_score(item, primary_terms, expansion_terms)
            + 0.22 * freshness_score(
                item, time_sensitive=time_sensitive, today=current_date, plan=plan,
            )
            + 0.20 * authority_score(item, primary_terms)
            + 0.12 * independence
            + 0.10 * completeness_score(item)
        )
        scored.append((score, str(key), first_seen[key], item))
    scored.sort(key=lambda row: (-row[0], row[1], row[2]))

    selected: list[Evidence] = []
    remaining = list(scored)
    selected_sites: Counter[str] = Counter()
    while remaining:
        best_index = min(
            range(len(remaining)),
            key=lambda index: (
                -(
                    remaining[index][0]
                    - 0.04 * selected_sites[site_key(remaining[index][3].url)]
                ),
                remaining[index][1],
                remaining[index][2],
            ),
        )
        _, _, _, item = remaining.pop(best_index)
        selected.append(item)
        selected_sites[site_key(item.url)] += 1
    return tuple(
        replace(item, original_source=is_original_evidence(item, plan))
        for item in selected
    )
