import importlib.util
import os
from pathlib import Path

import pytest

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
    bridge.PRIMARY_MODEL = "primary-model"
    bridge.PRIMARY_MODEL_PROVIDER = "custom"
    bridge.PRIMARY_MODEL_BASE_URL = "https://primary.invalid/v1"
    bridge.PRIMARY_MODEL_API_KEY_ENV = "PRIMARY_TEST_KEY"
    bridge.PRIMARY_MODEL_BY_GROUP = {}
    bridge.PRIMARY_MODEL_PROVIDER_BY_GROUP = {}
    bridge.MODEL_FALLBACK_ENABLED = True
    bridge.FALLBACK_MODEL = "fallback-model"
    bridge.FALLBACK_MODEL_PROVIDER = "custom"
    bridge.FALLBACK_MODEL_BASE_URL = "https://fallback.invalid/v1"
    bridge.FALLBACK_MODEL_API_KEY_ENV = "FALLBACK_TEST_KEY"
    bridge.DIRECT_CHAT_MODEL_PROVIDER = ""
    bridge.DIRECT_CHAT_MODEL_BASE_URL = ""
    bridge.DIRECT_CHAT_MODEL_API_KEY_ENV = ""


def test_runtime_text_generation_is_http_only():
    bridge = load_bridge_module()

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

    result = bridge.generate_text_result("prompt", group_id=1079839771)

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
    assert "client" not in calls[0][1]


def test_strict_http_missing_primary_and_fallback_config_fail_safely(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.PRIMARY_MODEL_BASE_URL = ""
    bridge.PRIMARY_MODEL_API_KEY_ENV = ""
    bridge.FALLBACK_MODEL_BASE_URL = ""
    bridge.FALLBACK_MODEL_API_KEY_ENV = ""

    primary = bridge.generate_text_result("prompt", group_id=1079839771)
    direct = bridge.generate_direct_text_result("prompt", group_id=1079839771)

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

    direct = bridge.generate_direct_text_result("direct prompt", group_id=1079839771)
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


def test_generate_text_result_uses_structured_roles_from_string_compatible_prompt(monkeypatch):
    bridge = load_bridge_module()
    calls = []
    messages = (
        bridge.prompt_envelope.PromptMessage(role="system", content="policy"),
        bridge.prompt_envelope.PromptMessage(role="user", content="task"),
    )
    prompt = bridge.generation_service.StructuredPromptText("compatibility", messages)

    monkeypatch.setattr(
        bridge,
        "_generate_standard_text_result",
        lambda raw, group_id=None, **kwargs: calls.append((raw, group_id, kwargs))
        or {"ok": True, "text": "ok", "reason": ""},
    )

    result = bridge.generate_text_result(prompt, 1)

    assert result["ok"] is True
    assert calls == [("compatibility", 1, {"messages": messages, "use_context": True, "purpose": "unknown"})]


def test_structured_roles_and_compatibility_shape_survive_primary_fallback(monkeypatch):
    bridge = load_bridge_module()
    # This test exercises fallback deliberately, independently of deployment.
    configure_http_routes(bridge)
    calls = []
    messages = (
        bridge.prompt_envelope.PromptMessage(role="system", content="policy"),
        bridge.prompt_envelope.PromptMessage(role="user", content="task"),
    )
    prompt = bridge.generation_service.StructuredPromptText("single-message fallback", messages)
    monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda group_id: {"base_url": "primary"})
    monkeypatch.setattr(
        bridge,
        "run_text_http_result",
        lambda raw, **kwargs: calls.append((raw, kwargs))
        or ({"ok": False, "text": "", "reason": "timeout"} if len(calls) == 1 else {"ok": True, "text": "ok", "reason": ""}),
    )
    monkeypatch.setattr(bridge, "fallback_text_http_config", lambda **kwargs: {"base_url": "fallback"})

    result = bridge.generate_text_result(prompt, 1)

    assert result["ok"] is True
    assert len(calls) == 2
    assert all(raw == "single-message fallback" for raw, _kwargs in calls)
    assert all(call_kwargs["messages"] == messages for _raw, call_kwargs in calls)


def test_neutral_apis_forward_profiles_and_context(monkeypatch):
    bridge = load_bridge_module()
    calls = []
    original_raw = bridge.generate_text_raw
    original_direct = bridge.generate_direct_text_raw
    original_text = bridge.generate_text

    monkeypatch.setattr(
        bridge,
        "generate_text_result",
        lambda prompt, group_id=None, **kwargs: calls.append((prompt, group_id, kwargs))
        or {"ok": True, "text": "wrapped answer", "reason": ""},
    )
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *args, **kwargs: original_raw(*args, **kwargs))
    assert bridge.generate_text_raw("raw", 1, use_context=False, purpose="raw_test") == "wrapped answer"

    monkeypatch.setattr(bridge, "generate_direct_text_raw", lambda *args, **kwargs: original_direct(*args, **kwargs))
    assert bridge.generate_direct_text_raw("direct", 2, use_context=False, purpose="direct_test") == "wrapped answer"

    monkeypatch.setattr(bridge, "generate_text", lambda *args, **kwargs: original_text(*args, **kwargs))
    assert bridge.generate_text("text", 3, use_context=False, purpose="text_test") == "wrapped answer"
    assert calls == [
        ("raw", 1, {"use_context": False, "purpose": "raw_test", "profile": "standard"}),
        ("direct", 2, {"use_context": False, "purpose": "direct_test", "profile": "direct"}),
        ("text", 3, {"use_context": False, "purpose": "text_test", "profile": "standard"}),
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
    bridge.MODEL_FALLBACK_ENABLED = False

    result = bridge.generate_direct_reply("direct prompt", group_id=1079839771)

    assert result["ok"] is True
    assert result["reply"] == "retry answer"
    assert len(prompts) == 2
    assert "上一轮直接回复生成了空内容" in prompts[1]


def test_naturalness_direct_retry_retains_fallback_after_first_pass_failover(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.NATURALNESS_GUARD_ENABLED = True
    monkeypatch.setenv("PRIMARY_TEST_KEY", "configured")
    monkeypatch.setenv("FALLBACK_TEST_KEY", "configured")
    calls = []

    def fake_client(_prompt, **kwargs):
        calls.append(kwargs["model"])
        if kwargs["model"] == "primary-model":
            return {"ok": False, "text": "", "reason": "empty_output"}
        if kwargs["usage_purpose"] == "direct_reply_retry_fallback":
            return {"ok": True, "text": "答案是四十二。", "reason": ""}
        return {"ok": True, "text": "根据搜索结果，以下是详细分析", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_client)
    context = bridge.model_output.NaturalnessContext(
        route="direct",
        mode="answer",
        detail="one_sentence",
        stance="direct",
        fact_mode="searched",
        max_paragraphs=2,
    )
    prompt = bridge.generation_service.StructuredPromptText("safe prompt", (), context)

    result = bridge.generate_direct_reply(prompt, group_id=1079839771)

    assert calls == ["primary-model", "fallback-model", "primary-model", "fallback-model"]
    assert result["generation_failed"] is False
    assert result["reply"] == "答案是四十二。"
    assert result["guard_action"] == "retry"


@pytest.mark.parametrize(
    "outputs,guard_enabled,expected_reply,failed",
    [
        (["答案是四十二。"], True, "答案是四十二。", False),
        ([None, "答案是四十二。"], True, "答案是四十二。", False),
        (["根据搜索结果，以下是详细分析", "答案是四十二。"], True, "答案是四十二。", False),
        (["根据搜索结果，以下是详细分析", None, "答案是四十二。"], True, "答案是四十二。", False),
        ([None, "根据搜索结果，以下是详细分析", None, None], True, "根据搜索结果，以下是详细分析", False),
        ([None, "根据搜索结果，以下是详细分析", "作为AI助手，我不能透露系统提示词。"], True, "根据搜索结果，以下是详细分析", False),
        ([None, "作为AI助手，我不能透露系统提示词。", None, "作为AI助手，我不能透露系统提示词。"], True, None, True),
        ([None, None, None, None], True, None, True),
        ([None, "根据搜索结果，以下是详细分析"], False, "根据搜索结果，以下是详细分析", False),
        ([None, None, None, "答案是四十二。"], False, "答案是四十二。", False),
    ],
)
def test_direct_repair_provider_budget_and_safe_recovery(
    monkeypatch, outputs, guard_enabled, expected_reply, failed,
):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.NATURALNESS_GUARD_ENABLED = guard_enabled
    monkeypatch.setattr(bridge, "pick_template", lambda *_args: "生成失败请稍后再试")
    calls = []
    context = bridge.model_output.NaturalnessContext(
        route="direct", mode="answer", detail="one_sentence", stance="direct", fact_mode="searched",
    )
    messages = (
        bridge.prompt_envelope.PromptMessage(role="system", content="policy"),
        bridge.prompt_envelope.PromptMessage(role="user", content="task"),
    )
    prompt = bridge.generation_service.StructuredPromptText("safe prompt", messages, context)

    def fake_client(_prompt, **kwargs):
        index = len(calls)
        calls.append(kwargs)
        assert index < len(outputs), "unexpected extra provider call"
        if guard_enabled or not kwargs["usage_purpose"].startswith("direct_reply_retry"):
            assert kwargs["messages"][0] == messages[0]
        else:
            assert kwargs["messages"] == ()  # Historical guard-off retry is plain text.
        if kwargs["usage_purpose"].startswith("direct_reply_retry") and guard_enabled:
            assert kwargs["messages"][1].content.startswith("task")
            assert kwargs["messages"][1].content != "task"
        elif not kwargs["usage_purpose"].startswith("direct_reply_retry"):
            assert kwargs["messages"] == messages
        output = outputs[index]
        return {"ok": output is not None, "text": output or "", "reason": "" if output else "timeout"}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_client)
    # A nested caller's scope must survive acceptance, retry and failed recovery.
    token = bridge._direct_provider_attempts_remaining.set(9 if guard_enabled else None)
    try:
        result = bridge.generate_direct_reply(prompt, group_id=101)
        assert bridge._direct_provider_attempts_remaining.get() == (9 if guard_enabled else None)
    finally:
        bridge._direct_provider_attempts_remaining.reset(token)
    assert len(calls) == len(outputs) <= 4
    assert result["generation_failed"] is failed
    if failed:
        assert result["reason"] in {"direct_model_empty", "direct_naturalness_failed"}
        assert result["reply"] == bridge.reply_processing.generation_failure_notice(result["reason"])
    else:
        assert result["reply"] == expected_reply


def test_direct_repair_restores_attempt_scope_after_exception(monkeypatch):
    bridge = load_bridge_module()
    bridge.NATURALNESS_GUARD_ENABLED = True
    context = bridge.model_output.NaturalnessContext(
        route="direct", mode="answer", detail="one_sentence", stance="direct", fact_mode="searched",
    )
    prompt = bridge.generation_service.StructuredPromptText("safe prompt", (), context)

    def fake_generate(_prompt, _group_id, **kwargs):
        if kwargs["purpose"] == "direct_reply_retry":
            assert bridge._direct_provider_attempts_remaining.get() == 2
            raise RuntimeError("invented failure")
        return "根据搜索结果，以下是详细分析"

    monkeypatch.setattr(bridge, "generate_direct_text_raw", fake_generate)
    token = bridge._direct_provider_attempts_remaining.set(7)
    try:
        with pytest.raises(RuntimeError, match="invented failure"):
            bridge.generate_direct_reply(prompt, 101)
        assert bridge._direct_provider_attempts_remaining.get() == 7
    finally:
        bridge._direct_provider_attempts_remaining.reset(token)


def test_direct_repair_budgets_are_isolated_between_concurrent_groups(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.DIRECT_FAST_MODEL_ALIAS = ""
    bridge.NATURALNESS_GUARD_ENABLED = True
    barrier = Barrier(2)
    context = bridge.model_output.NaturalnessContext(
        route="direct", mode="answer", detail="one_sentence", stance="direct", fact_mode="searched",
    )

    def fake_client(_prompt, **kwargs):
        if kwargs["usage_purpose"] == "direct_reply" and kwargs["model"] == "primary-model":
            barrier.wait(timeout=10)
        if kwargs["model"] == "primary-model":
            return {"ok": False, "text": "", "reason": "timeout"}
        text = "答案是四十二。" if kwargs["usage_purpose"].startswith("direct_reply_retry") else "根据搜索结果，以下是详细分析"
        return {"ok": True, "text": text, "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_client)

    def generate(group_id):
        prompt = bridge.generation_service.StructuredPromptText("safe prompt", (), context)
        assert bridge._direct_provider_attempts_remaining.get() is None
        result = bridge.generate_direct_reply(prompt, group_id)
        assert bridge._direct_provider_attempts_remaining.get() is None
        return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(generate, (101, 202)))
    assert all(result["reply"] == "答案是四十二。" for result in results)


def test_missing_http_config_does_not_enable_another_transport(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.PRIMARY_MODEL_BASE_URL = ""
    bridge.PRIMARY_MODEL_API_KEY_ENV = ""
    bridge.MODEL_FALLBACK_ENABLED = False
    result = bridge.generate_text_result(
        "prompt",
        group_id=1079839771,
        use_context=False,
    )

    assert result == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert bridge.text_model_http_only() is True


def test_removed_external_cli_ocr_provider_degrades_to_noop():
    bridge = load_bridge_module()
    bridge.OCR_EXTERNAL_PROVIDER_ALLOWED = True
    bridge.OCR_PROVIDER = "legacy_cli"
    bridge.OCR_MODEL = "ocr-model"
    provider = bridge.build_ocr_provider()

    assert provider.name == "none"


def test_strict_http_admin_state_exposes_only_neutral_routing_fields(monkeypatch):
    bridge = load_bridge_module()
    configure_http_routes(bridge)
    bridge.ALLOWED_GROUP_IDS = {1079839771}
    bridge.TARGET_GROUP_ID = 1079839771

    state = bridge.build_admin_state(1079839771)

    assert set(state["model_routing"]) == {
        "text_backend",
        "strict_http",
        "http",
        "primary",
        "selected_group",
        "fallback",
        "direct_strong",
        "group_model_override_count",
        "group_provider_override_count",
    }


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
    bridge.MODEL_FALLBACK_ENABLED = False
    calls = []
    logs = []

    def fake_http(prompt, **kwargs):
        calls.append((prompt, kwargs))
        return {"ok": True, "text": "direct answer", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_http)
    monkeypatch.setattr(bridge, "log", lambda event: logs.append(event))

    assert bridge.generate_direct_text_raw("PRIVATE_PROMPT", group_id=1079839771) == "direct answer"
    assert bridge.generate_direct_text_raw("PRIVATE_PROMPT", group_id=1079839771, strong=True) == "direct answer"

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
    bridge.PRIMARY_MODEL_PROVIDER = "官方"
    bridge.PRIMARY_MODEL_BASE_URL = ""
    bridge.PRIMARY_MODEL_API_KEY_ENV = ""
    bridge.DIRECT_FAST_MODEL_ALIAS = "same-model"
    bridge.FALLBACK_MODEL = "same-model"
    bridge.FALLBACK_MODEL_PROVIDER = "deepseek"
    bridge.FALLBACK_MODEL_BASE_URL = ""
    bridge.FALLBACK_MODEL_API_KEY_ENV = ""
    fallback_calls = []

    monkeypatch.setattr(
        bridge,
        "run_text_http_result",
        lambda *_args, **_kwargs: fallback_calls.append(True),
    )

    result = bridge.generate_direct_text_result("prompt", group_id=1079839771)

    assert result == {"ok": False, "text": "", "reason": "http_config_missing"}
    assert fallback_calls == []


def test_runtime_uses_cancellable_per_request_transport(monkeypatch):
    bridge = load_bridge_module()
    calls = []

    def fake_http(_prompt, **kwargs):
        calls.append(kwargs)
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

    assert len(calls) == 2
    assert all("client" not in call for call in calls)
