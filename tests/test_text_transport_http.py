import importlib.util
import os
from pathlib import Path
import subprocess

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


def forbid_cli(*_args, **_kwargs):
    raise AssertionError("Hermes CLI must not run in strict HTTP text mode")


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


def test_text_transport_normalization_and_runtime_session_state(monkeypatch):
    assert model_routing.normalize_text_model_transport(" HTTP ") == "http"
    assert model_routing.normalize_text_model_transport("auto") == "auto"
    assert model_routing.normalize_text_model_transport("unsupported") == "auto"

    monkeypatch.setenv("TEXT_MODEL_TRANSPORT", "http")
    monkeypatch.setenv("HERMES_GROUP_SESSIONS_ENABLED", "true")
    routing = model_routing.load_model_routing_config()
    bridge = load_bridge_module()

    assert routing.text_model_transport == "http"
    assert bridge.TEXT_MODEL_TRANSPORT == "http"
    assert bridge.HERMES_GROUP_SESSIONS_ENABLED is False


def test_strict_http_primary_and_fallback_never_use_cli(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    monkeypatch.setattr(bridge.subprocess, "run", forbid_cli)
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
    monkeypatch.setattr(bridge.subprocess, "run", forbid_cli)
    monkeypatch.setattr(bridge, "compact_group_hermes_session_if_needed", forbid_cli)
    monkeypatch.setattr(bridge, "bootstrap_group_session", forbid_cli)

    primary = bridge.run_hermes_raw_result("prompt", group_id=1079839771)
    direct = bridge.run_direct_hermes_raw_result("prompt", group_id=1079839771)

    assert primary == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert direct == {"ok": False, "text": "", "reason": "http_config_missing"}


def test_strict_http_direct_proactive_and_summary_paths_use_http(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    monkeypatch.setattr(bridge.subprocess, "run", forbid_cli)
    monkeypatch.setattr(bridge, "compact_group_hermes_session_if_needed", forbid_cli)
    monkeypatch.setattr(bridge, "bootstrap_group_session", forbid_cli)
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

    monkeypatch.setattr(bridge, "run_hermes", forbid_cli)
    monkeypatch.setattr(bridge, "run_hermes_raw", forbid_cli)
    monkeypatch.setattr(bridge, "run_direct_hermes_raw", forbid_cli)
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
    monkeypatch.setattr(bridge.subprocess, "run", forbid_cli)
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


def test_auto_transport_preserves_cli_compatibility(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.TEXT_MODEL_TRANSPORT = "auto"
    bridge.HERMES_PROVIDER_BASE_URL = ""
    bridge.HERMES_API_KEY_ENV = ""
    bridge.HERMES_FALLBACK_ENABLED = False
    calls = []

    def fake_run(cmd, **_kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="cli answer", stderr="")

    monkeypatch.setattr(bridge.subprocess, "run", fake_run)

    result = bridge.run_hermes_raw_result(
        "prompt",
        group_id=1079839771,
        use_group_session=False,
    )

    assert result == {"ok": True, "text": "cli answer", "reason": ""}
    assert len(calls) == 1
    assert calls[0][0] == bridge.HERMES_BIN


def test_strict_http_does_not_change_ocr_provider_selection():
    bridge = load_bridge_module()
    bridge.TEXT_MODEL_TRANSPORT = "http"
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_PROVIDER = "hermes"
    bridge.OCR_MODEL = "ocr-model"
    bridge.OCR_HERMES_PROVIDER = ""

    provider = bridge.build_ocr_provider()

    assert provider.name == "hermes"
    assert provider.model == "ocr-model"
    assert provider.provider == ""


def test_strict_http_admin_state_disables_effective_sessions(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.HERMES_GROUP_SESSIONS_ENABLED = True
    bridge.HERMES_SESSION_AUTOCOMPACT_ENABLED = True
    bridge.ALLOWED_GROUP_IDS = {1079839771}
    bridge.TARGET_GROUP_ID = 1079839771

    state = bridge.build_admin_state(1079839771)

    assert bridge.effective_hermes_group_sessions_enabled() is False
    assert state["model_routing"]["text_transport"] == "http"
    assert state["model_routing"]["group_sessions_enabled"] is False
    assert state["model_routing"]["session_autocompact_enabled"] is False
