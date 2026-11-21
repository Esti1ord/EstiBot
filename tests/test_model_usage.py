import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
import time

import httpx
import pytest

from qq_hermes_bridge import metrics, model_client, model_usage, native_chat, openai_compat, runtime_stats, vision
from qq_hermes_bridge.media import MediaRef
from qq_hermes_bridge.media_fetch import MediaFetchResult


def payload(**extra):
    return {"choices": [{"finish_reason": "stop", "message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 100,
                      "prompt_cache_hit_tokens": 800, "prompt_cache_miss_tokens": 200, **extra}}


@pytest.fixture(autouse=True)
def ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_USAGE_PRICING_JSON", "[]")
    model_usage.configure(tmp_path / "usage.sqlite3")
    yield tmp_path / "usage.sqlite3"
    model_usage.configure(None)


def test_normalization_retains_cache_and_reasoning_without_content():
    data = payload(completion_tokens_details={"reasoning_tokens": 70}, secret="must-not-copy")
    usage = model_usage.normalize_usage(data)
    assert usage == {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1100,
                     "cached_input_tokens": 800, "uncached_input_tokens": 200,
                     "cache_status": "reported", "reasoning_tokens": 70}
    assert native_chat.parse_turn(data).diagnostics["cached_input_tokens"] == 800
    assert native_chat.parse_turn(data).output_tokens == 100


def test_daily_organization_usage_is_separate_and_counts_cache_and_cost(monkeypatch):
    monkeypatch.setenv("USAGE_TEST_KEY", "fake-key")
    def handler(request):
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"}
        assert body["max_tokens"] == 16384
        return httpx.Response(200, json=payload())
    model_client.run_openai_compatible_chat_completion("invented memory input",
        base_url="https://api.deepseek.com/v1", model="deepseek-flash", api_key_env="USAGE_TEST_KEY",
        timeout=2, usage_purpose="memory_organization", max_output_tokens=16384, json_output=True,
        transport=httpx.MockTransport(handler))
    report = model_usage.report()
    assert report["calls"] == 1
    assert report["by_purpose"]["memory_organization"]["cached_input_tokens"] == 800
    assert report["by_purpose"]["memory_organization"]["costs"]["USD"]["estimated_cost"] > 0


@pytest.mark.parametrize("usage", [
    {"prompt_tokens": 100, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 80}},
    {"input_tokens": 100, "output_tokens": 10, "input_tokens_details": {"cached_tokens": 80}},
    {"prompt_tokens": 100, "completion_tokens": 10, "prompt_cache_miss_tokens": 20},
])
def test_common_provider_cache_formats(usage):
    normalized = model_usage.normalize_usage({"usage": usage})
    assert normalized["cached_input_tokens"] == 80
    assert normalized["uncached_input_tokens"] == 20


@pytest.mark.parametrize("extra", [
    {"prompt_cache_hit_tokens": 1001}, {"prompt_cache_hit_tokens": 800, "prompt_cache_miss_tokens": 201},
])
def test_inconsistent_cache_never_creates_discount(extra):
    usage = model_usage.normalize_usage(payload(**extra))
    assert usage["cache_status"] == "invalid"
    assert "cached_input_tokens" not in usage
    assert model_usage.billing_details(usage, base_url="https://api.deepseek.com/v1", model="deepseek-flash")["pricing_status"] == "cache_unknown"


def test_missing_cache_is_unknown_but_explicit_zero_is_known():
    u = model_usage.normalize_usage({"usage": {"prompt_tokens": 10, "completion_tokens": 0}})
    assert u["cache_status"] == "unknown"
    assert "cached_input_tokens" not in u
    zero = model_usage.normalize_usage({"usage": {"prompt_tokens": 10, "prompt_cache_hit_tokens": 0}})
    assert zero["cached_input_tokens"] == 0
    assert zero["uncached_input_tokens"] == 10


def test_pricing_requires_exact_endpoint_and_never_infers_relay_prices(monkeypatch):
    u = model_usage.normalize_usage(payload())
    official = model_usage.billing_details(u, base_url="https://api.deepseek.com/v1/chat/completions", model="deepseek-flash")
    assert official["pricing_basis"] == "official_peak_upper_bound"
    assert official["estimated_cost"] == pytest.approx(0.0001848)
    assert official["estimated_input_cost"] + official["estimated_cached_input_cost"] + official["estimated_output_cost"] == official["estimated_cost"]
    relay = model_usage.billing_details(u, base_url="https://relay.example/v1", model="deepseek-flash")
    assert relay["pricing_status"] == "unconfigured"
    monkeypatch.setenv("MODEL_USAGE_PRICING_JSON", json.dumps([{
        "base_url": "https://relay.example/v1", "model": "deepseek-flash", "currency": "CNY",
        "input_per_million": 1, "cached_input_per_million": .1, "output_per_million": 2}]))
    custom = model_usage.billing_details(u, base_url="https://relay.example/v1/chat/completions", model="deepseek-flash")
    assert custom["estimated_cost"] == pytest.approx(.00048)
    assert custom["pricing_basis"] == "configured"
    assert custom["estimated_currency"] == "CNY"


def test_pricing_follows_reported_served_model_instead_of_requested_alias(monkeypatch):
    monkeypatch.setenv("MODEL_USAGE_PRICING_JSON", json.dumps([{
        "base_url": "https://relay.example/v1", "model": "served", "currency": "USD",
        "input_per_million": 1, "cached_input_per_million": .1, "output_per_million": 2}]))
    data = payload()
    data["model"] = "served"
    e = model_usage.record(data, base_url="https://relay.example/v1", model="auto-alias")
    assert e["estimated_cost"] == pytest.approx(.00048)
    assert e["model_route_hash"] != e["requested_model_route_hash"]


def test_explicit_free_route_keeps_paid_fallback_and_unknown_attempts_separate(monkeypatch):
    endpoint = "http://127.0.0.1:18890/v1"
    model = "deepseek-v4.1-flash-free"
    previous = model_usage.record(payload(), base_url=endpoint, model=model)
    assert previous["pricing_status"] == "unconfigured"
    monkeypatch.setenv("MODEL_USAGE_PRICING_JSON", json.dumps([{
        "base_url": endpoint, "model": model, "currency": "USD",
        "input_per_million": 0, "cached_input_per_million": 0, "output_per_million": 0}]))
    free = model_usage.record(payload(), base_url=endpoint, model=model)
    paid = model_usage.record(payload(), base_url="https://api.deepseek.com/v1",
                              model="deepseek-v4-pro", phase="fallback")
    unknown = model_usage.record(None, base_url=endpoint, model=model, outcome="timeout")
    assert free["pricing_status"] == "estimated" and free["estimated_cost"] == 0
    assert paid["estimated_cost"] > 0
    assert unknown["pricing_status"] == "usage_missing" and "estimated_cost" not in unknown
    report = model_usage.report()
    assert report["pricing_status_counts"]["unconfigured"] == 1  # No historical repricing.
    assert report["costs"]["USD"]["estimated_calls"] == 2
    assert report["costs"]["USD"]["estimated_cost"] == paid["estimated_cost"]
    assert report["usage_missing_calls"] == 1 and not report["billing_complete"]


def test_invalid_and_missing_cache_and_currency_fields_are_not_false_usage():
    u = model_usage.normalize_usage({"usage": {"prompt_tokens": True, "completion_tokens": -1,
        "prompt_cache_hit_tokens": "10", "cost": float("inf"), "currency": ["USD"]}})
    assert u == {"cache_status": "unknown"}
    u = model_usage.normalize_usage({"usage": {"cost": .01, "currency": ["USD"]}})
    assert u["reported_currency"] == "unknown"


def test_missing_counts_never_produce_zero_bill_or_full_coverage():
    model_usage.record(None, base_url="https://api.deepseek.com/v1", model="deepseek-flash", outcome="timeout")
    r = model_usage.report()
    assert r["calls"] == r["usage_missing_calls"] == r["failed_calls"] == 1
    assert r["cache_hit_ratio"] is None
    assert r["costs"] == {}
    assert r["billing_complete"] is False


def test_persistence_coverage_currency_separation_and_restart(ledger):
    model_usage.record(payload(cost=.001, currency="USD"), base_url="https://api.deepseek.com/v1", model="deepseek-flash", purpose="direct_reply_agent")
    model_usage.record({"usage": {"prompt_tokens": 900, "completion_tokens": 50, "cost": .02, "currency": "CNY"}}, base_url="https://relay.example/v1", model="unknown", purpose="vision_deep", kind="vision")
    model_usage.configure(None)
    model_usage.configure(ledger)
    r = model_usage.report()
    assert r["calls"] == 2
    assert r["prompt_tokens"] == 1900
    assert r["completion_tokens"] == 150
    assert r["cache_hit_ratio"] == .8  # Unknown 900-token request is excluded, not treated as a miss.
    assert r["cache_known_calls"] == 1
    assert r["costs"]["USD"]["reported_cost"] == .001
    assert r["costs"]["CNY"]["reported_cost"] == .02
    assert r["costs"]["USD"]["estimated_cost"] == pytest.approx(.0001848)
    assert r["billing_complete"] is False
    assert r["by_purpose"]["vision_deep"]["calls"] == 1


def test_transport_records_each_attempt_once_including_usage_on_bad_status(monkeypatch):
    monkeypatch.setenv("USAGE_TEST_KEY", "fake-key")
    statuses = iter([200, 429])
    transport = httpx.MockTransport(lambda request: httpx.Response(next(statuses), json=payload()))
    config = model_client.OpenAICompatibleTextConfig(base_url="https://api.deepseek.com/v1", model="deepseek-flash",
        api_key_env="USAGE_TEST_KEY", timeout=2, usage_purpose="direct_reply_agent")
    first = asyncio.run(native_chat.complete([], [], config=config, transport=transport))
    second = asyncio.run(native_chat.complete([], [], config=config, transport=transport))
    assert first.ok and second.reason == "http_status"
    r = model_usage.report()
    assert r["calls"] == 2 and r["failed_calls"] == 1
    assert r["prompt_tokens"] == 2000


@pytest.mark.parametrize("sync", [False, True])
def test_plain_text_transport_including_injected_sync_client(monkeypatch, sync):
    monkeypatch.setenv("USAGE_TEST_KEY", "fake-key")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload()))
    with httpx.Client(transport=transport) as client:
        result = model_client.run_openai_compatible_chat_completion("invented", base_url="https://api.deepseek.com/v1",
            model="deepseek-flash", api_key_env="USAGE_TEST_KEY", timeout=2,
            transport=None if sync else transport, client=client if sync else None,
            usage_purpose="background_fact_extraction")
    assert result["usage"]["cached_input_tokens"] == 800
    r = model_usage.report()
    assert r["calls"] == 1
    assert r["by_purpose"]["background_fact_extraction"]["calls"] == 1


def test_vision_tokens_recorded_without_base64_or_image_references(monkeypatch, ledger):
    monkeypatch.setenv("USAGE_TEST_KEY", "fake-key")
    provider = vision.OpenAICompatibleVisionProvider(base_url="https://api.deepseek.com/v1", model="deepseek-flash",
        api_key_env="USAGE_TEST_KEY", transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload())))
    image = MediaFetchResult(ref=MediaRef(index=0, type="image", file_id="private-image"),
        status="ok", content=b"private-bytes", content_type="image/png")
    assert provider.recognize_image(image).status == "ok"
    assert model_usage.report()["by_purpose"]["vision_ocr"]["prompt_tokens"] == 1000
    assert b"private" not in ledger.read_bytes()


def test_cancelled_request_still_records_an_unknown_attempt():
    async def handler(request):
        await asyncio.sleep(10)
    async def run():
        task = asyncio.create_task(openai_compat.post_json_with_total_deadline("https://api.example/v1/chat/completions",
            headers={}, body={"model": "model"}, timeout=5, transport=httpx.MockTransport(handler)))
        await asyncio.sleep(.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())
    assert model_usage.report()["calls"] == 1
    assert model_usage.report()["usage_missing_calls"] == 1


def test_content_safe_stat_and_metrics_strictly_allow_counts_and_fixed_labels():
    raw = {"purpose": "secret-person", "prompt_tokens": 100, "cached_input_tokens": 80,
           "prompt": "secret-body", "api_key": "secret-key", "model_route_hash": "not-a-hash",
           "reported_cost": float("nan"), "reported_currency": ["USD"]}
    clean = runtime_stats.sanitize_stat_fields("model_usage", raw)
    assert clean["prompt_tokens"] == 100
    assert clean["purpose"] == "other"
    assert "secret" not in json.dumps(clean)
    assert "reported_cost" not in clean
    metrics.reset()
    metrics.configure(enabled=True, include_group_id_label=False)
    metrics.observe_runtime_stat("model_usage", raw)
    text = metrics.generate_latest()
    assert "qq_hermes_model_usage_tokens_total" in text
    assert "secret" not in text and "not-a-hash" not in text


def test_concurrent_calls_are_not_lost_and_window_filters_old_rows(ledger):
    def add(_):
        model_usage.record(payload(), base_url="https://api.deepseek.com/v1", model="deepseek-flash")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(add, range(20)))
    assert model_usage.report()["calls"] == 20
    with sqlite3.connect(ledger) as db:
        db.execute("UPDATE usage_calls SET ts = ?", (time.time() - 7200,))
    assert model_usage.report(hours=1)["calls"] == 0
    assert model_usage.report(hours=24)["calls"] == 20


def test_broken_ledger_does_not_break_response_generation(tmp_path, monkeypatch):
    model_usage.configure(tmp_path)  # Directory cannot be a SQLite file.
    monkeypatch.setenv("USAGE_TEST_KEY", "fake-key")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload()))
    turn = asyncio.run(native_chat.complete([], [], config=model_client.OpenAICompatibleTextConfig(
        "https://api.example/v1", "model", "USAGE_TEST_KEY", 2), transport=transport))
    assert turn.ok


def test_last_successful_models_ignore_failures_auxiliary_and_invalid_images(ledger, monkeypatch):
    monkeypatch.setattr(model_usage.time, 'time', lambda: 1000)
    def add(model, purpose, *, outcome='ok', state='valid', phase='primary'):
        return model_usage.record(None, base_url='https://invented.test/v1', model=model,
            purpose=purpose, phase=phase, outcome=outcome, response_classifier=lambda _: state)
    add('chat-primary', 'direct_reply_agent')
    result = add('chat-backup', 'direct_reply_agent', phase='fallback')
    assert 'model_name' not in result
    add('failed-primary', 'direct_reply_agent', outcome='timeout')
    add('empty', 'direct_reply_agent', state='empty')
    add('polisher', 'draw_prompt')
    add('summarizer', 'memory_organization')
    add('worker', 'subagent')
    add('probe', 'test_endpoint')
    add('vision-backup', 'vision_ocr', phase='fallback')
    add('image-good', 'image_generation')
    add('image-invalid', 'image_generation', state='invalid')
    assert model_usage.last_successful_models()['models'] == {
        'text': 'chat-backup', 'vision': 'vision-backup', 'image': 'image-good'}
    model_usage.configure(None)
    model_usage.configure(ledger)
    assert model_usage.last_successful_models()['models']['text'] == 'chat-backup'
    add('deep-vision', 'vision_deep')
    assert model_usage.last_successful_models()['models']['vision'] == 'deep-vision'


def test_last_successful_models_resolve_legacy_hashes_without_claiming_config_success(ledger):
    key = model_usage.route_hash('https://invented.test', 'old-model')
    with sqlite3.connect(ledger) as db:
        db.execute('CREATE TABLE usage_calls (ts REAL NOT NULL, fields TEXT NOT NULL)')
        db.execute('INSERT INTO usage_calls VALUES (?, ?)', (1, json.dumps({
            'purpose': 'direct_reply_agent', 'outcome': 'ok', 'response_state': 'valid',
            'model_route_hash': key})))
    assert model_usage.last_successful_models([{'route_hash': key, 'model': 'old-model'}])['models'] == {'text': 'old-model'}
    assert model_usage.last_successful_models([{'route_hash': 'different', 'model': 'new-model'}])['models'] == {'text': '历史模型名称不可恢复'}


def test_last_successful_models_never_persist_sensitive_provider_name(ledger):
    data = payload()
    data['model'] = 'https://private.example/secret'
    model_usage.record(data, base_url='https://invented.test', model='requested', purpose='direct_reply_agent')
    assert b'private.example' not in ledger.read_bytes()
    assert model_usage.last_successful_models()['models']['text'] == '[redacted]'


def test_last_successful_models_missing_or_broken_database(ledger):
    assert model_usage.last_successful_models() == {'models': {}, 'ledger_unavailable': False}
    ledger.write_bytes(b'not sqlite')
    assert model_usage.last_successful_models() == {'models': {}, 'ledger_unavailable': True}


def test_last_success_duration_belongs_to_selected_model_not_later_failure():
    model_usage.record(payload(), base_url='https://invented.test', model='successful-backup',
                       purpose='direct_reply_agent', phase='fallback', duration_ms=1234)
    model_usage.record(None, base_url='https://invented.test', model='failed-primary',
                       purpose='direct_reply_agent', outcome='timeout', duration_ms=30000)
    snapshot = model_usage.last_successful_models()
    assert snapshot['models']['text'] == 'successful-backup'
    assert snapshot['durations_ms']['text'] == 1234
