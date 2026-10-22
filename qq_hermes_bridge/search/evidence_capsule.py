"""Bounded public retrieval data; never reconstructed from assistant prose."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math

from ..background_facts_extractor import contains_authentication_secret
from . import autonomous, policy

MAX_SOURCES = 6
MAX_TEXT = 1000
PROMPT_EXCERPT = 220


def prompt_projection(value: object) -> dict:
    """Compact view only. Stored capsules remain available at original fidelity."""
    data = normalize(value)
    if not data:
        return {}
    return {**data, "saved_excerpt_tool": "read_evidence(previous, source)",
            "sources": [{**s, "source": i, "text": s["text"][:PROMPT_EXCERPT],
                         "saved_chars": len(s["text"]),
                         "projection_truncated": len(s["text"]) > PROMPT_EXCERPT}
                        for i, s in enumerate(data["sources"], 1)]}


def normalize(value: object) -> dict:
    if type(value) is not dict or type(value.get("version")) is not int or value.get("version") != 1:
        return {}
    sources = value.get("sources")
    if type(sources) is not list or len(sources) > 100:
        return {}
    clean = []
    omitted = value.get("omitted_sources", 0)
    omitted = omitted if type(omitted) is int and 0 <= omitted <= 100000 else 0
    for source in sources:
        if type(source) is not dict:
            omitted += 1
            continue
        url, text, title = (source.get(k, "") for k in ("url", "text", "title"))
        stamp = source.get("retrieved_at")
        published = source.get("published_at", "")
        if (not all(type(v) is str for v in (url, text, title, published))
                or len(url) > 2000 or not autonomous.public_url(url) or not text.strip()
                or type(stamp) not in (int, float) or not 0 < stamp <= 4102444800 or not math.isfinite(stamp)
                or contains_authentication_secret(url + " " + title + " " + text + " " + published)):
            omitted += 1
            continue
        if len(clean) >= MAX_SOURCES:
            omitted += 1
            continue
        clean.append({"url": autonomous.public_url(url), "title": title[:200],
                      "text": text[:MAX_TEXT], "published_at": published[:100],
                      "retrieved_at": stamp,
                      "truncated": source.get("truncated") is True or len(text) > MAX_TEXT})
    if not clean:
        return {}
    queries = value.get("queries", [])
    queries = queries if type(queries) is list and len(queries) <= 100 else []
    safe_queries = []
    for query in queries:
        if type(query) is str and not contains_authentication_secret(query):
            query = policy.normalize_model_query(query)
            if query and query not in safe_queries:
                safe_queries.append(query)
    result = {"version": 1, "queries": safe_queries[-3:], "sources": clean,
            "omitted_sources": omitted, "omitted_queries": max(0, len(safe_queries)-3) + (value.get("omitted_queries", 0) if type(value.get("omitted_queries", 0)) is int and 0 <= value.get("omitted_queries", 0) <= 100000 else 0)}
    while len(json.dumps(result, ensure_ascii=False)) > 9000 and result["queries"]:
        result["queries"].pop(0)
        result["omitted_queries"] += 1
    while len(json.dumps(result, ensure_ascii=False)) > 9000 and result["sources"]:
        result["sources"].pop()
        result["omitted_sources"] += 1
    return result if result["sources"] else {}


@dataclass(frozen=True, repr=False)
class PublicRecord:
    group_id: int
    index: int
    payload: str

    def data(self) -> dict:
        if type(self.payload) is not str or len(self.payload) > 9000:
            return {}
        try:
            return normalize(json.loads(self.payload))
        except (ValueError, TypeError):
            return {}


def record(group_id: int, index: int, value: object) -> PublicRecord | None:
    data = normalize(value)
    if type(group_id) is not int or group_id <= 0 or type(index) is not int or index <= 0 or not data:
        return None
    return PublicRecord(group_id, index, json.dumps(data, ensure_ascii=False))
