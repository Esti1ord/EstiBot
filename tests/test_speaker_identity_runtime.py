"""Runtime prompt seam tests with invented state and no external effects."""
import importlib.util
from pathlib import Path

import pytest

from qq_hermes_bridge import speaker_identity


@pytest.fixture
def bridge(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "speaker_identity_bridge_test", Path(__file__).resolve().parents[1] / "bridge.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ALLOWED_GROUP_IDS", {101})
    monkeypatch.setattr(module, "SPEAKER_IDENTITY_PROMPT_ENABLED", False)
    monkeypatch.setattr(module, "SPEAKER_IDENTITY_PROMPT_GROUP_IDS", frozenset({101}))
    monkeypatch.setattr(module, "PROACTIVE_NAME_TRIGGERS", ["Esti", "Lamp", "小灯"])
    monkeypatch.setattr(module, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(module, "current_date_context", lambda: "")
    monkeypatch.setattr(module, "normal_chat_persona_bundle_for_prompt", lambda *a: "")
    monkeypatch.setattr(module, "background_fact_context_for_prompt", lambda *a, **kw: "")
    monkeypatch.setattr(module, "self_learning_context_for_prompt", lambda *a: "")
    monkeypatch.setattr(module, "format_context_summaries", lambda *a: "")
    monkeypatch.setattr(module, "format_recent_context", lambda *a: "成员甲：可以用我的画笔")
    monkeypatch.setattr(module, "format_proactive_recent_context", lambda *a: "成员甲：可以用我的画笔")
    monkeypatch.setattr(module, "log", lambda *a, **kw: None)
    monkeypatch.setattr(module, "emit_perf_stat", lambda *a, **kw: None)
    module._recent_messages.clear()
    module._recent_messages_by_group.clear()

    def forbidden(*args, **kwargs):
        raise AssertionError("unexpected_external_effect")

    for name in ("generate_text_raw", "send_group_msg", "orchestrate_search"):
        monkeypatch.setattr(module, name, forbidden)
    return module


def event():
    return {
        "group_id": 101, "user_id": 2, "self_id": 99,
        "sender": {"nickname": "成员乙"},
        "message": [{"type": "text", "data": {"text": "小灯这次理解错了"}}],
    }


def build(bridge, route):
    if route == "direct":
        return bridge.build_prompt(event(), "小灯这次理解错了")
    return bridge.build_proactive_prompt(event(), ["open_question"])


@pytest.mark.parametrize("route", ["direct", "proactive"])
@pytest.mark.parametrize("renderer", ["legacy", "envelope", "social_v2"])
def test_real_prompt_entry_late_binds_aliases_and_rolls_back_exactly(bridge, monkeypatch, route, renderer):
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", renderer)
    control = build(bridge, route)
    assert "self_aliases" not in control
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", True)
    treatment = build(bridge, route)
    assert '"Lamp"' in treatment
    assert speaker_identity.ATTRIBUTION_RULE in treatment
    assert "可以用我的画笔" in treatment
    assert treatment.count("<SILENT>") == (route == "proactive")
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ["小舟", "小舟", "bot"])
    changed = build(bridge, route)
    assert '"小舟"' in changed and '"Lamp"' not in changed
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", False)
    restored = build(bridge, route)
    assert restored == control
    assert getattr(restored, "messages", ()) == getattr(control, "messages", ())


@pytest.mark.parametrize("route", ["direct", "proactive"])
@pytest.mark.parametrize("blocked", ["invalid_aliases"])
def test_disabled_scope_and_malformed_data_preserve_control(bridge, monkeypatch, route, blocked):
    control = build(bridge, route)
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", True)
    if blocked == "unlisted":
        monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_GROUP_IDS", frozenset())
    elif blocked == "disallowed":
        monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", set())
    else:
        monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ["broken\nalias"])
    assert build(bridge, route) == control


def test_identity_adapter_never_uses_bool_as_group_or_truthy_enable(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {1})
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_GROUP_IDS", frozenset({1}))
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", True)
    assert bridge.speaker_identity_context_for_prompt(True) is None
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", "true")
    assert bridge.speaker_identity_context_for_prompt(1) is None
