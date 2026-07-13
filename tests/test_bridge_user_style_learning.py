import asyncio
import importlib.util
import json
from pathlib import Path

from qq_hermes_bridge import style_learning


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_user_style", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def event(text, *, group_id=975688631, user_id=111, direct=True, reply=False):
    message = []
    if reply:
        message.append({"type": "reply", "data": {"qq": "3975680980", "id": "prior"}})
    if direct:
        message.append({"type": "at", "data": {"qq": "3975680980"}})
    message.append({"type": "text", "data": {"text": text}})
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 3975680980,
        "sender": {"nickname": "群友"},
        "message": message,
    }


def configure(bridge, tmp_path, *, user_mode=style_learning.LearningMode.OBSERVE):
    group_id = 975688631
    bridge.TARGET_GROUP_ID = group_id
    bridge.ALLOWED_GROUP_IDS = {group_id, group_id + 1}
    bridge.GROUP_CONFIG_DIR = tmp_path
    policy = style_learning.StyleLearningPolicy(
        user_min_samples=3,
        user_min_span_seconds=60,
        user_confidence_threshold=0.5,
        user_expiry_days=60,
    )
    bridge.STYLE_LEARNING_SERVICE = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=policy,
        default_mode=style_learning.LearningMode.DISABLED,
        default_user_mode=user_mode,
    )
    bridge.STYLE_LEARNING_POLICY = policy
    bridge._STYLE_LEARNING_SPEAKER_SECRET = b"u" * 32
    bridge._style_learning_tasks.clear()
    bridge._style_learning_card_cache.clear()
    bridge._style_learning_card_cached_at.clear()
    bridge._style_learning_dirty_groups.clear()
    bridge._user_style_card_cache.clear()
    bridge._user_style_card_cached_at.clear()
    bridge._user_style_dirty_keys.clear()
    for counters in (bridge._style_learning_counters, bridge._user_style_counters):
        for key in counters:
            counters[key] = 0
    return group_id


def patch_prompt_context(monkeypatch, bridge):
    monkeypatch.setattr(bridge, "current_date_context", lambda: "今天")
    monkeypatch.setattr(bridge, "format_context_summaries", lambda group_id=None: "")
    monkeypatch.setattr(bridge, "format_recent_context", lambda group_id=None: "甲：刚才的话题")
    monkeypatch.setattr(bridge, "reply_context_from_event", lambda value: "")
    monkeypatch.setattr(bridge, "mentioned_people_labels", lambda value: [])
    monkeypatch.setattr(bridge, "group_people_file_for_prompt", lambda value: None)
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda value: "Esti 是群里的熟人。")
    bridge.PROMPT_RENDERER = "social_v2"


def test_current_explicit_request_enters_direct_prompt_immediately_in_observe_mode(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.OBSERVE)
    patch_prompt_context(monkeypatch, bridge)
    prompt = bridge.build_prompt(event("这次详细点，叫我阿岚", group_id=group_id), "这次详细点，叫我阿岚")
    assert "和当前群友的互动方式" in prompt
    assert "需要时给一小段解释" in prompt
    assert "称呼对方为“阿岚”" in prompt
    assert "置信" not in prompt and "样本" not in prompt and "学习记录" not in prompt
    next_prompt = bridge.build_prompt(event("怎么看", group_id=group_id), "怎么看")
    assert "和当前群友的互动方式" not in next_prompt
    assert not (tmp_path / str(group_id) / "style_profile.sqlite3").exists()


def test_only_direct_or_reply_to_bot_events_are_eligible_and_updates_are_nonblocking(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.INJECT)

    async def exercise():
        ordinary = event("普通群聊", group_id=group_id, direct=False)
        assert bridge.schedule_user_style_learning_for_event(group_id, ordinary, "普通群聊") == "filtered"
        assert bridge.schedule_user_style_learning_for_event(
            group_id, event("直接点", group_id=group_id + 1), "直接点"
        ) == "filtered"
        assert bridge.schedule_user_style_learning_for_event(
            group_id, event("直接点", group_id=group_id), "直接点"
        ) == "queued"
        assert bridge.schedule_user_style_learning_for_event(
            group_id, event("一句话就行", group_id=group_id, direct=False, reply=True), "一句话就行"
        ) == "queued"
        assert bridge.schedule_user_style_learning_for_event(
            group_id, event("直接点", group_id=group_id, user_id=3975680980), "直接点"
        ) == "filtered"
        assert bridge.schedule_user_style_learning_for_event(
            group_id, event("/context", group_id=group_id), "/context"
        ) == "filtered"
        await bridge.wait_style_learning_tasks()

    asyncio.run(exercise())
    repository = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id)
    direct_key = bridge.style_learning_speaker_key(group_id, 111)
    profile = repository.load_user_profile(speaker_key=direct_key)
    assert profile.observed_count > 0
    assert bridge._user_style_counters["filtered"] == 4
    assert bridge._user_style_counters["queued"] == 2
    assert bridge._user_style_counters["stored"] == 2


def test_runtime_cache_is_user_and_group_scoped_expires_and_never_reaches_proactive(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.INJECT)
    patch_prompt_context(monkeypatch, bridge)
    key = bridge.style_learning_speaker_key(group_id, 111)
    card = style_learning.UserStyleCard(
        text="和这位群友说话时，直接说重点；当前消息和这次回复目的优先。",
        preferences=(("directness", "direct"),),
        active=True,
        qualified_signal_count=1,
    )
    bridge._user_style_card_cache[(group_id, key)] = card
    bridge._user_style_card_cached_at[(group_id, key)] = bridge.time.monotonic()
    direct = bridge.build_prompt(event("怎么看", group_id=group_id), "怎么看")
    other_user = bridge.build_prompt(event("怎么看", group_id=group_id, user_id=222), "怎么看")
    other_group = bridge.build_prompt(event("怎么看", group_id=group_id + 1), "怎么看")
    assert "直接说重点" in direct
    assert "直接说重点" not in other_user and "直接说重点" not in other_group
    proactive = bridge.build_proactive_prompt(event("普通群聊", group_id=group_id, direct=False), ["activity"])
    assert "和当前群友的互动方式" not in proactive and "直接说重点" not in proactive
    bridge._user_style_card_cached_at[(group_id, key)] -= bridge.STYLE_LEARNING_CARD_CACHE_SECONDS + 1
    assert "直接说重点" not in bridge.build_prompt(event("怎么看", group_id=group_id), "怎么看")


def test_user_cache_warmup_works_when_group_culture_injection_is_disabled(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.INJECT)
    service = bridge.STYLE_LEARNING_SERVICE
    key = bridge.style_learning_speaker_key(group_id, 111)
    current = bridge.time.time()
    for now in (current - 120, current - 60, current):
        assert service.observe_user(
            group_id,
            speaker_key=key,
            message="以后直接点，一句话回答",
            eligible=True,
            now=now,
        ).status == "stored"
    bridge._user_style_card_cache.clear()
    bridge._user_style_card_cached_at.clear()
    asyncio.run(bridge.warm_style_learning_cards())
    assert (group_id, key) in bridge._user_style_card_cache
    assert "直接说重点" in bridge.user_style_card_for_prompt(group_id, 111, "怎么看")


def test_admin_override_disable_reset_and_summary_are_content_safe(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.INJECT)

    class Request:
        headers = {}

        class Client:
            host = "127.0.0.1"

        client = Client()

    async def exercise():
        override = await bridge.admin_user_style_override(
            Request(),
            bridge.AdminUserStyleOverrideRequest(
                group_id=group_id,
                user_id=111,
                preference="nickname",
                value="阿岚",
            ),
        )
        disabled = await bridge.admin_user_style_enable(
            Request(),
            bridge.AdminUserStyleEnableRequest(group_id=group_id, user_id=111, enabled=False),
        )
        reset = await bridge.admin_user_style_reset(
            Request(),
            bridge.AdminUserStyleResetRequest(group_id=group_id, user_id=111, keep_controls=False),
        )
        return override, disabled, reset

    override, disabled, reset = asyncio.run(exercise())
    output = json.dumps({"override": override, "disabled": disabled, "reset": reset}, ensure_ascii=False)
    assert override["ok"] is True and disabled["ok"] is True and reset["ok"] is True
    assert "阿岚" not in output and "111" not in output
    summary = bridge._admin_style_learning_summary_for_group(group_id)
    rendered = json.dumps(summary, ensure_ascii=False, sort_keys=True)
    key = bridge.style_learning_speaker_key(group_id, 111)
    assert summary["user_mode"] == "inject"
    assert summary["content_hidden"] is True
    assert "阿岚" not in rendered and key not in rendered and "sqlite" not in rendered.lower()
    bridge.metrics.record_user_style_learning("stored", "observe")
    metrics_text = bridge.metrics.generate_latest()
    assert "user_style_learning_events_total" in metrics_text
    assert "阿岚" not in metrics_text and key not in metrics_text


def test_invalid_admin_preference_fails_closed_without_echo(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, user_mode=style_learning.LearningMode.INJECT)

    class Request:
        headers = {}

        class Client:
            host = "127.0.0.1"

        client = Client()

    result = asyncio.run(bridge.admin_user_style_override(
        Request(),
        bridge.AdminUserStyleOverrideRequest(
            group_id=group_id,
            user_id=111,
            preference="private_trait",
            value="RAW_PRIVATE_VALUE",
        ),
    ))
    rendered = json.dumps(result, ensure_ascii=False)
    assert result["ok"] is False
    assert "private_trait" not in rendered and "RAW_PRIVATE_VALUE" not in rendered
