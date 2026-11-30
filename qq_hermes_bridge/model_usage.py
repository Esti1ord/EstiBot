"""Content-free provider usage ledger; unknown usage/cost never means zero."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
import time
from collections.abc import Callable, Iterable
from urllib.parse import urlsplit
from . import image_diagnostics

PURPOSES = frozenset({
    "direct_reply_agent", "subagent", "direct_reply",
    "atmosphere_observer",
    "direct_reply_retry", "direct_reply_fallback",
    "group_daily_report", "context_summary",
    "search_planning", "vision_planning", "vision_ocr",
    "vision_deep", "draw_prompt", "image_generation", "test_endpoint", "other",
})
SUCCESS_MODEL_PURPOSES = {
    "text": ("direct_reply_agent", "direct_reply", "direct_reply_retry", "direct_reply_fallback"),
    "vision": ("vision_ocr", "vision_deep"),
    "image": ("image_generation",),
}
TOKEN_FIELDS = frozenset({
    "prompt_tokens", "completion_tokens", "total_tokens", "cached_input_tokens",
    "uncached_input_tokens", "reasoning_tokens",
})
COST_FIELDS = frozenset({
    "reported_cost", "estimated_cost", "estimated_input_cost",
    "estimated_cached_input_cost", "estimated_output_cost",
})
RATE_FIELDS = frozenset({"input_per_million", "cached_input_per_million", "output_per_million"})
CURRENCIES = frozenset({"USD", "CNY", "EUR", "GBP", "unknown"})
# Verified 2026-10-14: https://api-docs.deepseek.com/quick_start/pricing.
# Peak prices are an estimate upper bound, not an account invoice or off-peak quote.
OFFICIAL_PEAK_PRICES = {
    "deepseek-flash": (0.3, 0.006, 1.2),
    "deepseek-v4-flash": (0.3, 0.006, 1.2),
    "deepseek-v4-flash-vision-exp": (0.3, 0.006, 1.2),
    "deepseek-v4-pro": (1.32, 0.044, 3.96),
}
_lock = threading.RLock()
_path: Path | None = None
_observer = None
_errors = 0


def _count(value: object) -> int | None:
    return value if type(value) is int and 0 <= value <= 1_000_000_000 else None


def _amount(value: object) -> float | None:
    if type(value) not in {int, float}:
        return None
    return float(value) if math.isfinite(value) and 0 <= value <= 1_000_000_000 else None


def normalize_usage(payload: object) -> dict:
    """Normalize DeepSeek and OpenAI-compatible fields, without copying responses."""
    usage = payload.get("usage") if type(payload) is dict else None
    if type(usage) is not dict:
        return {}
    result = {}
    for target, alias in (("prompt_tokens", "input_tokens"),
                          ("completion_tokens", "output_tokens"), ("total_tokens", "total_tokens")):
        value = _count(usage.get(target, usage.get(alias)))
        if value is not None:
            result[target] = value
    detail = usage.get("prompt_tokens_details", usage.get("input_tokens_details"))
    detail = detail if type(detail) is dict else {}
    cached = _count(usage.get("prompt_cache_hit_tokens", detail.get("cached_tokens")))
    missed = _count(usage.get("prompt_cache_miss_tokens"))
    prompt = result.get("prompt_tokens")
    # A malformed cache split must not create a fictitious cache discount.
    if prompt is not None and ((cached is not None and cached > prompt)
                              or (missed is not None and missed > prompt)
                              or (cached is not None and missed is not None and cached + missed != prompt)):
        result["cache_status"] = "invalid"
    elif cached is not None or (prompt is not None and missed is not None):
        cached = cached if cached is not None else prompt - missed
        result["cached_input_tokens"] = cached
        if prompt is not None:
            result["uncached_input_tokens"] = prompt - cached
        elif missed is not None:
            result["uncached_input_tokens"] = missed
            result["prompt_tokens"] = cached + missed
        result["cache_status"] = "reported"
    else:
        result["cache_status"] = "unknown"
    detail = usage.get("completion_tokens_details", usage.get("output_tokens_details"))
    reasoning = _count(detail.get("reasoning_tokens")) if type(detail) is dict else None
    if reasoning is not None:
        result["reasoning_tokens"] = reasoning  # Already part of output, never billed twice.
    if "total_tokens" not in result and "prompt_tokens" in result and "completion_tokens" in result:
        result["total_tokens"] = result["prompt_tokens"] + result["completion_tokens"]
    cost = _amount(usage.get("cost"))
    if cost is not None:
        result["reported_cost"] = cost
        currency = usage.get("cost_currency", usage.get("currency"))
        result["reported_currency"] = currency if type(currency) is str and currency in CURRENCIES else "unknown"
    return result


def _endpoint(value: str) -> str:
    parsed = urlsplit(value)
    # Match endpoint + model, so a relay never inherits official-provider prices.
    path = parsed.path.rstrip("/")
    if path.endswith("/chat/completions"):
        path = path[:-len("/chat/completions")]
    if not path:
        path = "/v1"
    return f"{parsed.scheme}://{parsed.hostname}:{parsed.port or (443 if parsed.scheme == 'https' else 80)}{path}"


def route_hash(base_url: str, model: str) -> str:
    return hashlib.sha256((_endpoint(base_url) + "\n" + model).encode()).hexdigest()[:16]


def response_state(payload: object) -> str:
    """Classify readable text; native sessions provide their own parser below."""
    if type(payload) is not dict or payload.get("error"):
        return "invalid"
    choices = payload.get("choices")
    if type(choices) is not list or not choices or type(choices[0]) is not dict:
        return "invalid"
    message = choices[0].get("message")
    content = message.get("content") if type(message) is dict else choices[0].get("text")
    if type(content) is str and content.strip():
        return "valid"
    if type(content) is list:
        for item in content:
            text = item if type(item) is str else item.get("text") if type(item) is dict else None
            text = text.get("value") if type(text) is dict else text
            if type(text) is str and text.strip():
                return "valid"
    return "empty" if type(message) is dict or "text" in choices[0] else "invalid"


def billing_details(usage: dict, *, base_url: str, model: str) -> dict:
    """Rates are explicit local configuration in currency units per million tokens."""
    result = {"pricing_status": "unconfigured", "estimated_currency": "unknown", "pricing_basis": "unknown"}
    raw = os.getenv("MODEL_USAGE_PRICING_JSON", "[]")
    try:
        if len(raw) > 65536:
            result["pricing_status"] = "invalid"
            return result
        prices = json.loads(raw)
        if type(prices) is not list or len(prices) > 64:
            result["pricing_status"] = "invalid"
            return result
        price = next((p for p in prices if type(p) is dict and p.get("model") == model
                      and type(p.get("base_url")) is str and _endpoint(p["base_url"]) == _endpoint(base_url)), None)
    except (ValueError, TypeError):
        result["pricing_status"] = "invalid"
        return result
    if price is None:
        if _endpoint(base_url) == _endpoint("https://api.deepseek.com/v1") and model in OFFICIAL_PEAK_PRICES:
            rates = OFFICIAL_PEAK_PRICES[model]
            price = dict(zip(("input_per_million", "cached_input_per_million", "output_per_million"), rates))
            price["currency"] = "USD"
            result["pricing_basis"] = "official_peak_upper_bound"
        else:
            return result
    else:
        result["pricing_basis"] = "configured"
    currency = price.get("currency")
    rates = [_amount(price.get(k)) for k in ("input_per_million", "cached_input_per_million", "output_per_million")]
    if type(currency) is not str or currency not in CURRENCIES - {"unknown"} or any(r is None for r in rates):
        result["pricing_status"] = "invalid"
        return result
    result["estimated_currency"] = currency
    result.update(zip(("input_per_million", "cached_input_per_million", "output_per_million"), rates))
    prompt, output = usage.get("prompt_tokens"), usage.get("completion_tokens")
    if prompt is None or output is None:
        result["pricing_status"] = "usage_missing"
        return result
    cached = usage.get("cached_input_tokens")
    if cached is None:
        if rates[0] != rates[1]:
            result["pricing_status"] = "cache_unknown"
            return result
        cached = 0  # No discount distinction; total input cost is still exact at this rate.
    parts = [(prompt - cached) * rates[0] / 1e6, cached * rates[1] / 1e6, output * rates[2] / 1e6]
    result.update(zip(("estimated_input_cost", "estimated_cached_input_cost", "estimated_output_cost"), parts))
    result.update(pricing_status="estimated", estimated_cost=sum(parts))
    return result


def safe_event(fields: object) -> dict:
    """Strict scalar allowlist shared by the ledger and runtime-stat sanitizer."""
    if type(fields) is not dict:
        return {}
    result = image_diagnostics.safe_fields(fields)
    for key in TOKEN_FIELDS:
        value = _count(fields.get(key))
        if value is not None:
            result[key] = value
    for key in COST_FIELDS | RATE_FIELDS:
        value = _amount(fields.get(key))
        if value is not None:
            result[key] = value
    for key, allowed in {
        "purpose": PURPOSES, "kind": {"text", "vision"}, "phase": {"primary", "fallback"},
        "cache_status": {"reported", "unknown", "invalid"},
        "pricing_status": {"estimated", "unconfigured", "invalid", "usage_missing", "cache_unknown"},
        "pricing_basis": {"configured", "official_peak_upper_bound", "unknown"},
        "reported_currency": CURRENCIES, "estimated_currency": CURRENCIES,
        "outcome": {"ok", "http_error", "timeout", "transport_error", "invalid_json", "cancelled"},
    }.items():
        value = fields.get(key)
        result[key] = value if type(value) is str and value in allowed else (
            "other" if key == "purpose" else "unknown")
    for key in ("model_route_hash", "requested_model_route_hash"):
        route = fields.get(key)
        if type(route) is str and len(route) == 16 and all(c in "0123456789abcdef" for c in route):
            result[key] = route
    duration = _amount(fields.get("duration_ms"))
    if duration is not None and duration <= 3_600_000:
        result["duration_ms"] = round(duration, 3)
    status = fields.get("http_status")
    if type(status) is int and 100 <= status <= 599:
        result["http_status"] = status
    state = fields.get("response_state")
    error_type = fields.get("error_type")
    if type(error_type) is str and error_type in {
        "dns_error", "tls_error", "connect_error", "read_error", "write_error",
        "remote_protocol_error", "connect_timeout", "read_timeout", "write_timeout",
        "pool_timeout", "timeout", "invalid_json", "transport_error",
    }:
        result["error_type"] = error_type
    if type(state) is str and state in {"valid", "empty", "invalid"}:
        result["response_state"] = state
    return result


def configure(path: Path | None, *, observer=None) -> None:
    """Called by the runtime; standalone clients/tests have no persistent side effects."""
    global _path, _observer
    with _lock:
        _path, _observer = path, observer


def record(payload: object, *, base_url: str, model: str, purpose: str = "other",
           phase: str = "primary", kind: str = "text", outcome: str = "ok",
           duration_ms: float | None = None, http_status: int | None = None,
           error_type: str | None = None,
           diagnostics: dict | None = None,
           response_classifier: Callable[[object], str] | None = None) -> dict:
    global _errors
    try:
        usage = normalize_usage(payload)
        served = payload.get("model") if type(payload) is dict else None
        served = served if type(served) is str and 0 < len(served.strip()) <= 160 else model
        if purpose not in PURPOSES and purpose.endswith("_fallback") and purpose[:-9] in PURPOSES:
            purpose = purpose[:-9]
            phase = "fallback"
        try:
            state = (response_classifier or response_state)(payload)
        except Exception:
            state = None  # An observer failure says nothing about provider availability.
        fields = safe_event({**image_diagnostics.safe_fields(diagnostics),
            **usage, **billing_details(usage, base_url=base_url, model=served),
            "purpose": purpose, "phase": phase, "kind": kind, "outcome": outcome,
            "model_route_hash": route_hash(base_url, served),
            "requested_model_route_hash": route_hash(base_url, model),
            "duration_ms": duration_ms, "http_status": http_status,
            "error_type": error_type,
            "response_state": state})
        stored = fields
        if outcome == "ok" and state == "valid" and any(purpose in p for p in SUCCESS_MODEL_PURPOSES.values()):
            # Persist the display name across configuration changes. Passive
            # events still receive only the existing content-free fields.
            from .admin_view import safe_display_value
            stored = {**fields, "model_name": safe_display_value(served)}
        with _lock:
            if _path is not None:
                try:
                    _path.parent.mkdir(parents=True, exist_ok=True)
                    with closing(sqlite3.connect(_path, timeout=2)) as db, db:
                        db.execute("CREATE TABLE IF NOT EXISTS usage_calls (ts REAL NOT NULL, fields TEXT NOT NULL)")
                        db.execute("CREATE INDEX IF NOT EXISTS usage_calls_ts ON usage_calls(ts)")
                        db.execute("INSERT INTO usage_calls VALUES (?, ?)", (time.time(), json.dumps(stored)))
                except (OSError, sqlite3.Error):
                    _errors += 1
            observer = _observer
        if observer is not None:
            observer("model_usage", fields)
        return fields
    except Exception:
        with _lock:
            _errors += 1
        return {}  # Observability must never change generation or cause a retry.


def last_successful_models(known_routes: Iterable[dict] = ()) -> dict:
    """Last valid success per public capability, including actual fallback calls."""
    result = {"models": {}, "ledger_unavailable": False}
    with _lock:
        path = _path
    if path is None or not path.exists():
        return result
    names = {r["route_hash"]: r.get("model", "") for r in known_routes}
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
            for kind, purposes in SUCCESS_MODEL_PURPOSES.items():
                row = db.execute(
                    "SELECT ts, fields FROM usage_calls WHERE ts <= ? "
                    "AND json_extract(fields, '$.outcome') = 'ok' "
                    "AND json_extract(fields, '$.response_state') = 'valid' "
                    "AND json_extract(fields, '$.purpose') IN (" + ",".join("?" for _ in purposes) + ") "
                    "ORDER BY ts DESC, rowid DESC LIMIT 1", (time.time(), *purposes)).fetchone()
                if row:
                    ts, encoded = row
                    fields = json.loads(encoded)
                    if type(ts) in (int, float) and math.isfinite(ts):
                        result.setdefault("timestamps", {})[kind] = ts
                    if fields.get("phase") in ("primary", "fallback"):
                        result.setdefault("phases", {})[kind] = fields["phase"]
                    result["models"][kind] = (fields.get("model_name") or names.get(fields.get("model_route_hash"))
                        or names.get(fields.get("requested_model_route_hash")) or "历史模型名称不可恢复")
                    if "duration_ms" in fields:
                        result.setdefault("durations_ms", {})[kind] = fields["duration_ms"]
    except (OSError, sqlite3.Error, ValueError):
        return {"models": {}, "ledger_unavailable": True}
    return result


def route_observations(route_ids: Iterable[str], *, now: float | None = None, latest_only: bool = False) -> dict:
    """Read recent calls or each route's last retained call; never probe providers."""
    end = time.time() if now is None else now
    start = end - 900
    buckets = {key: {"calls": 0, "successes": 0, "failures": 0, "unverified_calls": 0,
        "consecutive_failures": 0, "last_at": None, "last_success_at": None, "last_failure_at": None,
        "last_outcome": None, "last_response_state": None, "last_http_status": None,
        "last_duration_ms": None, "average_duration_ms": None, "p95_duration_ms": None,
        "latency_known_calls": 0, "success_rate": None} for key in set(route_ids)}
    result = {"enabled": False, "ledger_unavailable": False, "window_seconds": 0 if latest_only else 900,
              "latest_only": latest_only,
              "fresh_seconds": 300, "generated_at": end, "routes": buckets}
    with _lock:
        path = _path
    result["enabled"] = path is not None
    if path is None or not path.exists():
        return result
    durations = {key: [] for key in buckets}
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
            if latest_only:
                records = []
                for key in buckets:
                    row = db.execute("SELECT ts, fields FROM usage_calls WHERE ts <= ? AND "
                        "COALESCE(json_extract(fields, '$.requested_model_route_hash'), "
                        "json_extract(fields, '$.model_route_hash')) = ? ORDER BY ts DESC, rowid DESC LIMIT 1",
                        (end, key)).fetchone()
                    if row is not None:
                        records.append(row)
            else:
                records = db.execute("SELECT ts, fields FROM usage_calls WHERE ts >= ? AND ts <= ? ORDER BY ts, rowid", (start, end))
            for ts, raw in records:
                e = safe_event(json.loads(raw))
                key = e.get("requested_model_route_hash", e.get("model_route_hash"))
                if key not in buckets:
                    continue
                b = buckets[key]
                b["calls"] += 1
                outcome, state = e.get("outcome"), e.get("response_state")
                success = outcome == "ok" and state == "valid"
                failure = outcome not in {"ok", "cancelled", "unknown"} or (outcome == "ok" and state in {"empty", "invalid"})
                b["successes"] += int(success)
                b["failures"] += int(failure)
                b["unverified_calls"] += int(not success and not failure)
                b["last_at"], b["last_outcome"], b["last_response_state"] = ts, outcome, state
                b["last_http_status"], b["last_duration_ms"] = e.get("http_status"), e.get("duration_ms")
                if success:
                    b["last_success_at"], b["consecutive_failures"] = ts, 0
                elif failure:
                    b["last_failure_at"] = ts
                    b["consecutive_failures"] += 1
                if "duration_ms" in e:
                    durations[key].append(e["duration_ms"])
        for key, b in buckets.items():
            assessed = b["successes"] + b["failures"]
            b["success_rate"] = b["successes"] / assessed if assessed else None
            values = sorted(durations[key])
            b["latency_known_calls"] = len(values)
            if values:
                b["average_duration_ms"] = round(sum(values) / len(values), 3)
                b["p95_duration_ms"] = values[math.ceil(len(values) * .95) - 1]
    except (sqlite3.Error, ValueError, TypeError, OSError):
        result["ledger_unavailable"] = True
        # A partial read must never become a green availability signal.
    return result


def report(*, hours: int = 24, now: float | None = None) -> dict:
    hours = max(1, min(24 * 366, hours))
    end = time.time() if now is None else now
    result = {"window_hours": hours, "calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
              "usage_known_calls": 0, "cache_known_calls": 0, "cached_input_tokens": 0,
              "cache_known_prompt_tokens": 0, "cache_hit_ratio": None,
              "failed_calls": 0, "by_purpose": {}, "by_route": {}, "costs": {},
              "pricing_status_counts": {}, "pricing_basis_counts": {}, "observation_errors": _errors,
              "billing_complete": False, "usage_missing_calls": 0}
    with _lock:
        path = _path
    result["enabled"] = path is not None
    if path is None or not path.exists():
        return result
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
            result["first_record_at"] = db.execute("SELECT MIN(ts) FROM usage_calls").fetchone()[0]
            for (raw,) in db.execute("SELECT fields FROM usage_calls WHERE ts >= ? AND ts <= ?", (end - hours * 3600, end)):
                e = safe_event(json.loads(raw))
                result["calls"] += 1
                result["failed_calls"] += int(e.get("outcome") != "ok")
                known = "prompt_tokens" in e and "completion_tokens" in e
                result["usage_known_calls"] += int(known)
                result["usage_missing_calls"] += int(not known)
                result["prompt_tokens"] += e.get("prompt_tokens", 0)
                result["completion_tokens"] += e.get("completion_tokens", 0)
                if "cached_input_tokens" in e and "prompt_tokens" in e:
                    result["cache_known_calls"] += 1
                    result["cached_input_tokens"] += e["cached_input_tokens"]
                    result["cache_known_prompt_tokens"] += e["prompt_tokens"]
                for group, key in (("by_purpose", e["purpose"]), ("by_route", e.get("model_route_hash", "unknown"))):
                    bucket = result[group].setdefault(key, {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                        "cached_input_tokens": 0, "cache_known_prompt_tokens": 0, "usage_missing_calls": 0, "costs": {}})
                    bucket["calls"] += 1
                    for name in ("prompt_tokens", "completion_tokens", "cached_input_tokens"):
                        bucket[name] += e.get(name, 0)
                    bucket["usage_missing_calls"] += int(not known)
                    if "cached_input_tokens" in e:
                        bucket["cache_known_prompt_tokens"] += e.get("prompt_tokens", 0)
                status = e["pricing_status"]
                result["pricing_status_counts"][status] = result["pricing_status_counts"].get(status, 0) + 1
                basis = e["pricing_basis"]
                result["pricing_basis_counts"][basis] = result["pricing_basis_counts"].get(basis, 0) + 1
                for prefix in ("reported", "estimated"):
                    if prefix + "_cost" not in e:
                        continue
                    currency = e[prefix + "_currency"]
                    for scope in (result, result["by_purpose"][e["purpose"]],
                                  result["by_route"][e.get("model_route_hash", "unknown")]):
                        cost = scope["costs"].setdefault(currency, {"reported_cost": 0.0, "reported_calls": 0,
                            "estimated_cost": 0.0, "estimated_calls": 0, "estimated_input_cost": 0.0,
                            "estimated_cached_input_cost": 0.0, "estimated_output_cost": 0.0})
                        cost[prefix + "_cost"] += e[prefix + "_cost"]
                        cost[prefix + "_calls"] += 1
                        if prefix == "estimated":
                            for name in ("estimated_input_cost", "estimated_cached_input_cost", "estimated_output_cost"):
                                cost[name] += e.get(name, 0)
        denom = result["cache_known_prompt_tokens"]
        result["cache_hit_ratio"] = result["cached_input_tokens"] / denom if denom else None
        covered = sum(c["estimated_calls"] for c in result["costs"].values())
        result["billing_complete"] = bool(result["calls"] and covered == result["calls"])
    except (sqlite3.Error, ValueError, OSError):
        result["ledger_unavailable"] = True
    return result
