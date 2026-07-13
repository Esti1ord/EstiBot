import asyncio
import importlib.util
import json
from pathlib import Path

from qq_hermes_bridge import style_learning


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_under_test_style_learning", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def event(text, *, group_id=975688631, user_id=111, message_id=1):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": 3975680980,
        "message_id": message_id,
        "sender": {"nickname": "群友"},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def configure(bridge, tmp_path, *, mode=style_learning.LearningMode.INJECT, pending=8):
    group_id = 975688631
    bridge.TARGET_GROUP_ID = group_id
    bridge.ALLOWED_GROUP_IDS = {group_id, group_id + 1}
    bridge.GROUP_CONFIG_DIR = tmp_path
    bridge.SELF_LEARNING_CONFIG = bridge.self_learning.SelfLearningConfig(
        enabled=False,
        collect_enabled=False,
        inject_enabled=False,
        allowed_group_ids=set(),
        min_message_chars=2,
        max_message_chars=120,
        max_samples_per_group=20,
        retention_days=30,
        max_prompt_chars=300,
    )
    policy = style_learning.StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=0.5,
        max_card_chars=180,
    )
    bridge.STYLE_LEARNING_SERVICE = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=policy,
        default_mode=mode,
    )
    bridge.STYLE_LEARNING_MAX_PENDING_TASKS = pending
    bridge._STYLE_LEARNING_SPEAKER_SECRET = b"s" * 32
    bridge._style_learning_tasks.clear()
    bridge._style_learning_card_cache.clear()
    bridge._style_learning_card_cached_at.clear()
    bridge._style_learning_dirty_groups.clear()
    for key in bridge._style_learning_counters:
        bridge._style_learning_counters[key] = 0
    bridge._recent_messages_by_group.clear()
    bridge._recent_messages.clear()
    bridge._context_summaries_by_group.clear()
    return group_id


def test_speaker_keys_are_one_way_stable_and_cross_group_unlinkable(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)
    first = bridge.style_learning_speaker_key(group_id, 998877665544)
    same = bridge.style_learning_speaker_key(group_id, "998877665544")
    other_group = bridge.style_learning_speaker_key(group_id + 1, 998877665544)
    assert len(first) == 32
    assert first == same
    assert first != other_group
    assert "998877665544" not in first
    assert bridge.style_learning_speaker_key(group_id, object()) == ""
    assert bridge.style_learning_speaker_key(group_id, -1) == ""
    assert bridge.style_learning_speaker_key(group_id, "000123") == ""


def test_speaker_secret_rejects_symlinked_group_directory(tmp_path):
    bridge = load_bridge_module()
    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    bridge.GROUP_CONFIG_DIR = linked
    bridge._STYLE_LEARNING_SPEAKER_SECRET = None
    assert bridge.style_learning_speaker_key(1, 123) == ""
    assert not (real / ".style_learning_speaker_key").exists()


def test_runtime_collection_is_bounded_nonblocking_and_uses_no_ocr_text(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)

    async def exercise():
        for index, user_id in enumerate((111, 222, 111, 222), start=1):
            item = bridge.remember_message(
                event("笑死 兄弟们 这个 API bug 好离谱", user_id=user_id, message_id=index),
                text_override="笑死 兄弟们 这个 API bug 好离谱\n私密OCR内容",
                text_without_ocr="笑死 兄弟们 这个 API bug 好离谱",
                ocr_text_nonpersistent=True,
            )
            assert item is not None
        await bridge.wait_style_learning_tasks()
        await asyncio.sleep(0)

    asyncio.run(exercise())
    card = bridge.style_learning_card_for_prompt(group_id)
    assert "这个群平时" in card
    assert "API bug" not in card
    assert "私密OCR内容" not in card
    database = tmp_path / str(group_id) / "style_profile.sqlite3"
    assert database.exists()
    assert "私密OCR内容".encode() not in database.read_bytes()
    assert not (tmp_path / str(group_id) / "self_learning.json").exists()
    assert bridge._style_learning_counters["queued"] == 4
    assert bridge._style_learning_counters["stored"] == 4


def test_runtime_rejects_self_messages_before_extraction(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)

    async def exercise():
        self_event = event("笑死 兄弟们", group_id=group_id, user_id=3975680980)
        item = bridge.remember_message(self_event)
        assert item is not None
        await bridge.wait_style_learning_tasks()

    asyncio.run(exercise())
    assert bridge._style_learning_counters["filtered"] == 1
    assert not (tmp_path / str(group_id) / "style_profile.sqlite3").exists()


def test_observe_mode_changes_no_social_prompt_and_inject_uses_cached_abstract_card(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, mode=style_learning.LearningMode.OBSERVE)
    monkeypatch.setattr(bridge, "current_date_context", lambda: "今天")
    monkeypatch.setattr(bridge, "format_context_summaries", lambda group_id=None: "摘要")
    monkeypatch.setattr(bridge, "format_recent_context", lambda group_id=None: "最近")
    monkeypatch.setattr(bridge, "reply_context_from_event", lambda value: "引用")
    monkeypatch.setattr(bridge, "is_reply_to_me", lambda value: False)
    monkeypatch.setattr(bridge, "mentioned_people_labels", lambda value: [])
    monkeypatch.setattr(bridge, "group_people_file_for_prompt", lambda value: None)
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda value: "Esti 是群里的熟人。")
    normal = bridge.build_prompt(event("怎么看", message_id=10), "怎么看")
    assert "这个群平时" not in normal
    assert "表达像熟悉群友" in normal

    bridge.STYLE_LEARNING_SERVICE = style_learning.GroupStyleLearningService(
        tmp_path,
        policy=bridge.STYLE_LEARNING_POLICY,
        default_mode=style_learning.LearningMode.INJECT,
    )
    card = style_learning.StyleCard(
        "这个群平时偏好短句、语气随意。当前消息和这次回复目的优先，不要照搬任何人的原话。",
        active=True,
        qualified_signal_count=4,
    )
    bridge._style_learning_card_cache[group_id] = card
    bridge._style_learning_card_cached_at[group_id] = bridge.time.monotonic()
    injected = bridge.build_prompt(event("怎么看", message_id=11), "怎么看")
    assert card.text in injected
    assert injected.index("当前消息") < injected.index("表达方式")


def test_direct_and_proactive_share_the_same_abstract_card_without_search_policy_change():
    from qq_hermes_bridge import conversation_state, prompt_service

    card = "这个群平时偏好短句、语气随意。当前消息和这次回复目的优先，不要照搬任何人的原话。"
    brief_direct = conversation_state.ReplyBrief(
        mode=conversation_state.ReplyMode.ANSWER,
        addressee=conversation_state.Addressee.CURRENT_SENDER,
        topic="topic",
        stance=conversation_state.Stance.DIRECT,
        detail=conversation_state.DetailLevel.ONE_SENTENCE,
        social_risk=conversation_state.SocialRisk.LOW,
        fact_mode=conversation_state.FactMode.LOCAL_CONTEXT,
        continuity=conversation_state.Continuity.NEW_TOPIC,
        confidence=conversation_state.ConfidenceBand.HIGH,
        reasons=(conversation_state.DecisionReason.DIRECT_QUESTION,),
    )
    direct = prompt_service.build_rendered_chat_social_v2(
        group_id=1, date_context="今天", context_summaries="", recent_context="最近",
        reply_context="", reply_to_bot_note="", nick="甲", user_id=123,
        mentioned_labels="", user_text="怎么看", person_profile="", mentioned_profiles="",
        related_profiles="", persona="Esti 是群里的熟人。", max_prompt_chars=1000,
        style_hint="", reply_brief=brief_direct, reply_strategy="reply_brief",
        group_style_card=card,
    )
    brief_proactive = conversation_state.ReplyBrief(
        mode=conversation_state.ReplyMode.PROACTIVE,
        addressee=conversation_state.Addressee.GROUP,
        topic="topic",
        stance=conversation_state.Stance.NEUTRAL,
        detail=conversation_state.DetailLevel.ONE_SENTENCE,
        social_risk=conversation_state.SocialRisk.LOW,
        fact_mode=conversation_state.FactMode.LOCAL_CONTEXT,
        continuity=conversation_state.Continuity.CONTINUATION,
        confidence=conversation_state.ConfidenceBand.HIGH,
        reasons=(conversation_state.DecisionReason.PROACTIVE_INSERTION,),
    )
    proactive = prompt_service.build_rendered_proactive_social_v2(
        group_id=1, date_context="今天", context_summaries="", recent_context="最近",
        persona="Esti 是群里的熟人。", reasons=["activity"], reply_brief=brief_proactive,
        reply_strategy="reply_brief", group_style_card=card,
    )
    assert card in direct.compatibility_text and card in proactive.compatibility_text
    assert "搜索失败" not in direct.compatibility_text
    assert "搜索失败" not in proactive.compatibility_text


def test_learning_failures_and_pending_cap_never_block_message_handling(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path, pending=1)

    class FailingService:
        def mode_for_group(self, ignored):
            return style_learning.LearningMode.OBSERVE

        def observe(self, *args, **kwargs):
            raise RuntimeError("RAW_PRIVATE_MESSAGE")

    bridge.STYLE_LEARNING_SERVICE = FailingService()

    async def exercise():
        item = bridge.remember_message(event("普通消息", group_id=group_id, message_id=20))
        assert item is not None
        status = bridge.schedule_style_learning_for_item(group_id, {"user_id": 222, "text": "另一条消息"})
        assert status == "busy"
        await bridge.wait_style_learning_tasks()
        await asyncio.sleep(0)

    asyncio.run(exercise())
    assert bridge._style_learning_counters["error"] == 1
    assert bridge._style_learning_counters["busy"] == 1
    rendered = json.dumps(bridge._admin_style_learning_summary_for_group(group_id), ensure_ascii=False)
    assert "RAW_PRIVATE_MESSAGE" not in rendered
    assert str(group_id) not in rendered


def test_mode_lookup_failure_never_blocks_ingestion_prompt_or_admin_actions(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)

    class BrokenService:
        def mode_for_group(self, ignored):
            raise RuntimeError("RAW_PRIVATE_MODE_FAILURE")

        def diagnostics(self, ignored):
            raise RuntimeError("RAW_PRIVATE_DIAGNOSTIC_FAILURE")

        def backup_group(self, ignored):
            raise RuntimeError("RAW_PRIVATE_BACKUP_FAILURE")

        def reset_group(self, ignored, *, keep_controls=True):
            raise RuntimeError("RAW_PRIVATE_RESET_FAILURE")

    bridge.STYLE_LEARNING_SERVICE = BrokenService()
    monkeypatch.setattr(bridge, "current_date_context", lambda: "今天")
    monkeypatch.setattr(bridge, "format_context_summaries", lambda group_id=None: "")
    monkeypatch.setattr(bridge, "format_recent_context", lambda group_id=None: "")
    monkeypatch.setattr(bridge, "reply_context_from_event", lambda value: "")
    monkeypatch.setattr(bridge, "is_reply_to_me", lambda value: False)
    monkeypatch.setattr(bridge, "mentioned_people_labels", lambda value: [])
    monkeypatch.setattr(bridge, "group_people_file_for_prompt", lambda value: None)
    monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda value: "Esti 是群里的熟人。")

    async def exercise():
        assert bridge.remember_message(event("普通消息", group_id=group_id)) is not None
        assert bridge.build_prompt(event("怎么看", group_id=group_id), "怎么看")

        class Request:
            headers = {}

            class Client:
                host = "127.0.0.1"

            client = Client()

        payload = bridge.AdminStyleLearningResetRequest(group_id=group_id)
        backup = await bridge.admin_style_learning_backup(Request(), payload)
        reset = await bridge.admin_style_learning_reset(Request(), payload)
        return backup, reset

    backup, reset = asyncio.run(exercise())
    assert backup == {"ok": False, "content_hidden": True}
    assert reset["ok"] is False and reset["content_hidden"] is True
    rendered = json.dumps(bridge._admin_style_learning_summary_for_group(group_id), ensure_ascii=False)
    assert "RAW_PRIVATE" not in rendered
    assert bridge._style_learning_counters["error"] >= 2


def test_learning_operation_and_shutdown_wait_are_bounded(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)
    bridge.STYLE_LEARNING_OPERATION_TIMEOUT_SECONDS = 0.01

    class SlowService:
        def mode_for_group(self, ignored):
            return style_learning.LearningMode.OBSERVE

        def observe(self, *args, **kwargs):
            bridge.time.sleep(0.05)
            return style_learning.IngestionResult("stored")

    bridge.STYLE_LEARNING_SERVICE = SlowService()

    async def exercise():
        assert bridge.schedule_style_learning_for_item(group_id, {"user_id": 222, "text": "普通消息"}) == "queued"
        started = bridge.time.monotonic()
        await bridge.wait_style_learning_tasks(timeout_seconds=0.02)
        return bridge.time.monotonic() - started

    elapsed = asyncio.run(exercise())
    assert elapsed < 0.2
    assert bridge._style_learning_counters["error"] >= 1


def test_warmup_loads_existing_card_and_expiry_never_uses_stale_style(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)
    service = bridge.STYLE_LEARNING_SERVICE
    now = bridge.time.time()
    for speaker in (1, 2):
        for _ in range(2):
            assert service.observe(
                group_id,
                speaker_key=f"{speaker:032x}",
                message="笑死 兄弟们 这个 API bug 好离谱",
                now=now,
            ).status == "stored"
    bridge._style_learning_card_cache.clear()
    bridge._style_learning_card_cached_at.clear()
    asyncio.run(bridge.warm_style_learning_cards())
    assert "这个群平时" in bridge.style_learning_card_for_prompt(group_id)
    bridge._style_learning_card_cached_at[group_id] -= bridge.STYLE_LEARNING_CARD_CACHE_SECONDS + 1
    assert bridge.style_learning_card_for_prompt(group_id) == ""


def test_admin_summary_metrics_backup_and_reset_are_content_safe(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)
    repository = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id)
    observation = style_learning.extract_style_observation("笑死 兄弟们 好耶")
    assert observation is not None
    repository.observe(observation, speaker_key="1" * 32, now=1000)
    summary = bridge._admin_style_learning_summary_for_group(group_id)
    rendered = json.dumps(summary, ensure_ascii=False, sort_keys=True)
    assert summary["content_hidden"] is True
    assert "笑死" not in rendered
    assert "兄弟们" not in rendered
    assert "sqlite" not in rendered.lower()
    assert "1" * 32 not in rendered
    assert bridge.STYLE_LEARNING_SERVICE.backup_group(group_id) is True
    assert bridge.STYLE_LEARNING_SERVICE.reset_group(group_id, keep_controls=False) is True
    bridge.metrics.record_style_learning("stored", "observe")
    metrics_text = bridge.metrics.generate_latest()
    assert "style_learning_events_total" in metrics_text
    assert "笑死" not in metrics_text and "兄弟们" not in metrics_text


def test_existing_admin_self_learning_controls_bridge_to_approved_tokens(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)

    class Request:
        headers = {}

        class Client:
            host = "127.0.0.1"

        client = Client()

    async def exercise():
        added = await bridge.admin_memory_add(
            Request(),
            bridge.AdminMemoryAddRequest(
                group_id=group_id,
                entry_type="self_learning",
                text="笑死",
                weight=1.0,
            ),
        )
        strengthened = await bridge.admin_memory_strengthen(
            Request(),
            bridge.AdminMemoryStrengthenRequest(
                group_id=group_id,
                entry_id=added["entry"]["id"],
                amount=1,
            ),
        )
        return added, strengthened

    added, strengthened = asyncio.run(exercise())
    assert added["ok"] is True and strengthened["ok"] is True
    repository = bridge.STYLE_LEARNING_SERVICE.repository_for_group(group_id)
    observation = style_learning.extract_style_observation("笑死 好耶")
    assert observation is not None
    repository.observe(observation, speaker_key="1" * 32, now=1000)
    token = next(item for item in repository.load_profile(now=1001).signals if item.name == "discourse_token" and item.value == "笑死")
    assert token.pinned is True and token.qualified is True
    assert "笑死" in bridge.style_learning_card_for_prompt(group_id)


def test_active_admin_token_preserves_v1_intent_without_strengthening(tmp_path):
    bridge = load_bridge_module()
    group_id = configure(bridge, tmp_path)

    class Request:
        headers = {}

        class Client:
            host = "127.0.0.1"

        client = Client()

    async def exercise():
        return await bridge.admin_memory_add(
            Request(),
            bridge.AdminMemoryAddRequest(
                group_id=group_id,
                entry_type="self_learning",
                text="好耶",
                weight=1.0,
            ),
        )

    added = asyncio.run(exercise())
    assert added["ok"] is True
    assert "好耶" in bridge.style_learning_card_for_prompt(group_id)
