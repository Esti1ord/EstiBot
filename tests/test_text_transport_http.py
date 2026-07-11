import importlib.util
import os
from pathlib import Path

from qq_hermes_bridge import model_routing


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    original_environ = dict(os.environ)
    spec = importlib.util.spec_from_file_location("bridge_http_transport_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    try:
        spec.loader.exec_module(module)
    finally:
        os.environ.clear()
        os.environ.update(original_environ)
    return module


def configure_http_routes(bridge):
    bridge.TEXT_MODEL_TRANSPORT = "http"
    bridge.HERMES_MODEL = "primary-model"
    bridge.HERMES_PROVIDER = "custom"
    bridge.HERMES_PROVIDER_BASE_URL = "https://primary.invalid/v1"
    bridge.HERMES_API_KEY_ENV = "PRIMARY_TEST_KEY"
    bridge.HERMES_MODEL_BY_GROUP = {}
    bridge.HERMES_PROVIDER_BY_GROUP = {}
    bridge.HERMES_FALLBACK_ENABLED = True
    bridge.HERMES_FALLBACK_MODEL = "fallback-model"
    bridge.HERMES_FALLBACK_PROVIDER = "custom"
    bridge.HERMES_FALLBACK_PROVIDER_BASE_URL = "https://fallback.invalid/v1"
    bridge.HERMES_FALLBACK_API_KEY_ENV = "FALLBACK_TEST_KEY"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""


def test_text_transport_normalization_and_runtime_is_http_only(monkeypatch):
    assert model_routing.normalize_text_model_transport(" HTTP ") == "http"
    assert model_routing.normalize_text_model_transport("auto") == "auto"
    assert model_routing.normalize_text_model_transport("unsupported") == "auto"

    monkeypatch.setenv("TEXT_MODEL_TRANSPORT", "http")
    routing = model_routing.load_model_routing_config()
    bridge = load_bridge_module()

    assert routing.text_model_transport == "http"
    assert bridge.TEXT_MODEL_TRANSPORT == "http"
    assert bridge.text_model_http_only() is True


def test_strict_http_primary_and_fallback_never_use_cli(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    phases = []

    def fake_http(_prompt, *, config, phase, **_kwargs):
        phases.append((phase, config["model"]))
        if phase == "primary":
            return {"ok": False, "text": "", "reason": "http_status"}
        return {"ok": True, "text": "fallback answer", "reason": ""}

    monkeypatch.setattr(bridge, "run_text_http_result", fake_http)

    result = bridge.run_hermes_raw_result("prompt", group_id=1079839771)

    assert result == {"ok": True, "text": "fallback answer", "reason": ""}
    assert phases == [("primary", "primary-model"), ("fallback", "fallback-model")]


def test_runtime_http_path_uses_neutral_model_client(monkeypatch):
    bridge = load_bridge_module()
    calls = []

    def fake_generate(prompt, **kwargs):
        calls.append((prompt, kwargs))
        return {"ok": True, "text": "neutral client answer", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_generate)

    result = bridge.run_text_http_result(
        "prompt",
        config={
            "model": "test-model",
            "provider": "custom",
            "base_url": "https://chat.example.test/v1",
            "api_key_env": "TEXT_API_KEY",
        },
        group_id=1079839771,
        purpose="test",
    )

    assert result == {"ok": True, "text": "neutral client answer", "reason": ""}
    assert calls[0][0] == "prompt"
    assert calls[0][1]["model"] == "test-model"
    assert calls[0][1]["client"] is bridge.text_http_client()


def test_strict_http_missing_primary_and_fallback_config_fail_safely(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.HERMES_PROVIDER_BASE_URL = ""
    bridge.HERMES_API_KEY_ENV = ""
    bridge.HERMES_FALLBACK_PROVIDER_BASE_URL = ""
    bridge.HERMES_FALLBACK_API_KEY_ENV = ""

    primary = bridge.run_hermes_raw_result("prompt", group_id=1079839771)
    direct = bridge.run_direct_hermes_raw_result("prompt", group_id=1079839771)

    assert primary == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert direct == {"ok": False, "text": "", "reason": "http_config_missing"}


def test_strict_http_direct_proactive_and_summary_paths_use_http(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    purposes = []

    def fake_http(_prompt, *, purpose, **_kwargs):
        purposes.append(purpose)
        return {"ok": True, "text": "safe http answer", "reason": ""}

    monkeypatch.setattr(bridge, "run_text_http_result", fake_http)
    monkeypatch.setattr(bridge, "build_proactive_prompt", lambda *_args, **_kwargs: "proactive prompt")
    monkeypatch.setattr(bridge, "_proactive_output_should_suppress", lambda _text: False)
    monkeypatch.setattr(bridge, "_proactive_output_repeats_recent_bot_wording", lambda *_args: False)

    direct = bridge.run_direct_hermes_raw_result("direct prompt", group_id=1079839771)
    proactive = bridge.run_proactive_reply({"group_id": 1079839771}, ["topic"])
    summary = bridge.summarize_context_messages(
        1079839771,
        [{"name": "tester", "text": "message"}],
    )

    assert direct["text"] == "safe http answer"
    assert proactive == "safe http answer"
    assert summary == "safe http answer"
    assert purposes == ["direct_reply", "proactive_reply", "context_summary"]


def test_active_generation_callers_use_neutral_apis(monkeypatch):
    bridge = load_bridge_module()
    calls = []

    def forbid_legacy_wrapper(*_args, **_kwargs):
        raise AssertionError("active generation must use provider-neutral APIs")

    monkeypatch.setattr(bridge, "run_hermes", forbid_legacy_wrapper)
    monkeypatch.setattr(bridge, "run_hermes_raw", forbid_legacy_wrapper)
    monkeypatch.setattr(bridge, "run_direct_hermes_raw", forbid_legacy_wrapper)
    monkeypatch.setattr(
        bridge,
        "generate_direct_text_raw",
        lambda prompt, group_id=None, **kwargs: calls.append(("direct", prompt, group_id, kwargs)) or "direct answer",
    )
    monkeypatch.setattr(
        bridge,
        "generate_text_raw",
        lambda prompt, group_id=None, **kwargs: calls.append(("raw", prompt, group_id, kwargs)) or "proactive answer",
    )
    monkeypatch.setattr(
        bridge,
        "generate_text",
        lambda prompt, group_id=None, **kwargs: calls.append(("text", prompt, group_id, kwargs)) or "summary answer",
    )
    monkeypatch.setattr(bridge, "build_proactive_prompt", lambda *_args, **_kwargs: "proactive prompt")
    monkeypatch.setattr(bridge, "_proactive_output_should_suppress", lambda _text: False)
    monkeypatch.setattr(bridge, "_proactive_output_repeats_recent_bot_wording", lambda *_args: False)

    direct = bridge.generate_direct_reply("direct prompt", group_id=1079839771)
    proactive = bridge.run_proactive_reply({"group_id": 1079839771}, ["topic"])
    summary = bridge.summarize_context_messages(1079839771, [{"name": "tester", "text": "message"}])

    assert direct["reply"] == "direct answer"
    assert proactive == "proactive answer"
    assert summary == "summary answer"
    assert [call[0] for call in calls] == ["direct", "raw", "text"]
    assert calls[1][3]["purpose"] == "proactive_reply"
    assert calls[1][3]["use_context"] is False
    assert calls[2][3]["purpose"] == "context_summary"


def test_generate_text_result_routes_neutral_profiles(monkeypatch):
    bridge = load_bridge_module()
    calls = []

    monkeypatch.setattr(
        bridge,
        "_generate_standard_text_result",
        lambda prompt, group_id=None, **kwargs: calls.append(("standard", prompt, group_id, kwargs)) or {"ok": True, "text": "standard", "reason": ""},
    )
    monkeypatch.setattr(
        bridge,
        "_generate_direct_text_result",
        lambda prompt, group_id=None, **kwargs: calls.append(("direct", prompt, group_id, kwargs)) or {"ok": True, "text": "direct", "reason": ""},
    )

    standard = bridge.generate_text_result("one", 1, purpose="summary")
    strong = bridge.generate_text_result("two", 2, use_context=False, purpose="direct", profile="direct_strong")

    assert standard["text"] == "standard"
    assert strong["text"] == "direct"
    assert calls == [
        ("standard", "one", 1, {"use_context": True, "purpose": "summary"}),
        ("direct", "two", 2, {"use_context": False, "purpose": "direct", "strong": True}),
    ]


def test_neutral_apis_tolerate_legacy_wrappers_around_original_callables(monkeypatch):
    bridge = load_bridge_module()
    calls = []
    original_raw = bridge.run_hermes_raw
    original_direct = bridge.run_direct_hermes_raw
    original_text = bridge.run_hermes

    monkeypatch.setattr(
        bridge,
        "generate_text_result",
        lambda prompt, group_id=None, **kwargs: calls.append((prompt, group_id, kwargs))
        or {"ok": True, "text": "wrapped answer", "reason": ""},
    )
    monkeypatch.setattr(bridge, "run_hermes_raw", lambda *args, **kwargs: original_raw(*args, **kwargs))
    assert bridge.generate_text_raw("raw", 1, use_context=False, purpose="raw_test") == "wrapped answer"

    monkeypatch.setattr(bridge, "run_direct_hermes_raw", lambda *args, **kwargs: original_direct(*args, **kwargs))
    assert bridge.generate_direct_text_raw("direct", 2, use_group_session=False, purpose="direct_test") == "wrapped answer"

    monkeypatch.setattr(bridge, "run_hermes", lambda *args, **kwargs: original_text(*args, **kwargs))
    assert bridge.generate_text("text", 3, use_context=False, purpose="text_test") == "wrapped answer"
    assert calls == [
        ("raw", 1, {"use_context": False, "purpose": "raw_test"}),
        ("direct", 2, {"use_context": False, "purpose": "direct_test"}),
        ("text", 3, {"use_context": False, "purpose": "text_test"}),
    ]


def test_strict_http_direct_empty_output_retry_stays_on_http(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    prompts = []

    def fake_http(prompt, **_kwargs):
        prompts.append(prompt)
        if len(prompts) == 1:
            return {"ok": False, "text": "", "reason": "empty_output"}
        return {"ok": True, "text": "retry answer", "reason": ""}

    monkeypatch.setattr(bridge, "run_text_http_result", fake_http)
    bridge.HERMES_FALLBACK_ENABLED = False

    result = bridge.generate_direct_reply("direct prompt", group_id=1079839771)

    assert result["ok"] is True
    assert result["reply"] == "retry answer"
    assert len(prompts) == 2
    assert "上一轮直接回复生成了空内容" in prompts[1]


def test_auto_transport_does_not_restore_cli_fallback(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.TEXT_MODEL_TRANSPORT = "auto"
    bridge.HERMES_PROVIDER_BASE_URL = ""
    bridge.HERMES_API_KEY_ENV = ""
    bridge.HERMES_FALLBACK_ENABLED = False
    result = bridge.run_hermes_raw_result(
        "prompt",
        group_id=1079839771,
        use_group_session=False,
    )

    assert result == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert bridge.text_model_http_only() is True


def test_removed_hermes_ocr_provider_degrades_to_noop():
    bridge = load_bridge_module()
    bridge.TEXT_MODEL_TRANSPORT = "http"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_PROVIDER = "hermes"
    bridge.OCR_MODEL = "ocr-model"
    bridge.OCR_HERMES_PROVIDER = ""

    provider = bridge.build_ocr_provider()

    assert provider.name == "none"


def test_strict_http_admin_state_disables_effective_sessions(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.ALLOWED_GROUP_IDS = {1079839771}
    bridge.TARGET_GROUP_ID = 1079839771

    state = bridge.build_admin_state(1079839771)

    assert state["model_routing"]["text_transport"] == "http"
    assert state["model_routing"]["sessions_applicable"] is False
    assert state["model_routing"]["group_sessions_enabled"] is False
    assert state["model_routing"]["session_autocompact_enabled"] is False


def test_direct_http_fast_and_strong_profiles_preserve_limits_and_safe_logs(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.DIRECT_FAST_MODEL_ALIAS = "fast-direct-model"
    bridge.DIRECT_STRONG_MODEL_ALIAS = "strong-direct-model"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = "custom"
    bridge.DIRECT_CHAT_MODEL_BASE_URL = "https://direct.example.test/v1"
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = "DIRECT_TEST_KEY"
    bridge.DIRECT_MODEL_TIMEOUT_SECONDS = 7
    bridge.DIRECT_MAX_OUTPUT_CHARS = 42
    bridge.HERMES_FALLBACK_ENABLED = False
    calls = []
    logs = []

    def fake_http(prompt, **kwargs):
        calls.append((prompt, kwargs))
        return {"ok": True, "text": "direct answer", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_http)
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))

    assert bridge.run_direct_hermes_raw("PRIVATE_PROMPT", group_id=1079839771) == "direct answer"
    assert bridge.run_direct_hermes_raw("PRIVATE_PROMPT", group_id=1079839771, strong=True) == "direct answer"

    assert [call[1]["model"] for call in calls] == ["fast-direct-model", "strong-direct-model"]
    assert all(call[1]["timeout"] == 7 for call in calls)
    assert all(call[1]["max_reply_chars"] == 42 for call in calls)
    rendered_logs = repr(logs)
    assert "PRIVATE_PROMPT" not in rendered_logs
    assert "https://direct.example.test" not in rendered_logs
    assert "DIRECT_TEST_KEY" not in rendered_logs
    assert "fast-direct-model" not in rendered_logs
    assert "strong-direct-model" not in rendered_logs


def test_direct_http_skips_duplicate_fallback_after_provider_normalization(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.HERMES_PROVIDER = "官方"
    bridge.HERMES_PROVIDER_BASE_URL = ""
    bridge.HERMES_API_KEY_ENV = ""
    bridge.DIRECT_FAST_MODEL_ALIAS = "same-model"
    bridge.HERMES_FALLBACK_MODEL = "same-model"
    bridge.HERMES_FALLBACK_PROVIDER = "deepseek"
    bridge.HERMES_FALLBACK_PROVIDER_BASE_URL = ""
    bridge.HERMES_FALLBACK_API_KEY_ENV = ""
    fallback_calls = []

    monkeypatch.setattr(
        bridge,
        "run_text_http_result",
        lambda *_args, **_kwargs: fallback_calls.append(True),
    )

    result = bridge.run_direct_hermes_raw_result("prompt", group_id=1079839771)

    assert result == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert fallback_calls == []


def test_text_http_client_is_reused_and_closed(monkeypatch):
    bridge = load_bridge_module()
    clients = []

    def fake_http(_prompt, **kwargs):
        clients.append(kwargs["client"])
        return {"ok": True, "text": "answer", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_http)
    config = {
        "model": "model",
        "provider": "custom",
        "base_url": "https://chat.example.test/v1",
        "api_key_env": "TEXT_TEST_KEY",
    }

    bridge.run_text_http_result("one", config=config)
    bridge.run_text_http_result("two", config=config)
    bridge.close_text_http_client()

    assert len(clients) == 2
    assert clients[0] is clients[1]
    assert clients[0].is_closed is True
