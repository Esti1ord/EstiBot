"""Uniform capabilities with group-local data, using invented groups only."""
import asyncio

import pytest

from qq_hermes_bridge import background_facts_runtime, episodic_memory_runtime, self_learning, style_learning
from qq_hermes_bridge.background_facts_service import BackgroundFactCoordinator
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryCoordinator
from test_background_facts import semantic_service
from test_episodic_memory_service import service as episodes_service
from test_all_group_admission import bridge, event


@pytest.mark.parametrize("loader,prefix", [
    (background_facts_runtime.load_background_fact_settings, "BACKGROUND_FACT"),
    (episodic_memory_runtime.load_episodic_memory_settings, "EPISODIC_MEMORY"),
])
def test_stale_lists_and_false_scope_flags_cannot_disable_a_group(loader, prefix):
    settings = loader({prefix + "_ALL_GROUPS": "false",
                       prefix + "_ALLOWED_GROUP_IDS": "101",
                       prefix + "_LEARNING_ENABLED": "true",
                       prefix + "_PROMPT_ENABLED": "true"}, allowed_group_ids={101})
    for group in (101, 202, 303):
        assert settings.permits(group)
        assert settings.learning_active(group)
    assert settings.safe_summary()["all_groups"] is True
    assert settings.safe_summary()["allowlist_count"] == 0
    for invalid in (None, True, "202", 0, -1, 10**32):
        assert not settings.permits(invalid)


@pytest.mark.parametrize("cls,factory", [
    (BackgroundFactCoordinator, lambda path: semantic_service(path, [])),
    (EpisodicMemoryCoordinator, episodes_service),
])
def test_legacy_coordinator_scope_cannot_reject_future_group(tmp_path, cls, factory):
    owner = factory(tmp_path)
    values = dict(group_id=202, turn_id="invented-turn", user_id=7,
                  speaker_label="Invented member", text="准备发布计划",
                  observed_at=1_800_000_000)
    if cls is EpisodicMemoryCoordinator:
        values["segment_types"] = ("text",)
    value = owner.candidate(**values)
    assert value is not None
    async def run():
        worker = cls(owner, enabled=True, allowed_group_ids=frozenset({101}), all_groups=False)
        assert worker.schedule(value) == "queued"
        await worker.shutdown()
    asyncio.run(run())


def test_log_identity_and_rhythm_ignore_stale_group_controls(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "CONTENT_ANALYSIS_LOG_ENABLED", True)
    monkeypatch.setattr(bridge, "CONTENT_ANALYSIS_ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {456: False})
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", True)
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_GROUP_IDS", frozenset({123}))
    assert bridge.content_analysis_enabled_for_group(456)
    assert bridge.session_rhythm_enabled_for_group(456)
    assert bridge.speaker_identity_context_for_prompt(456, use_current_configuration=True) is not None
    assert bridge._phase9_group_id(456) == 456


def test_style_modes_ignore_configured_and_persisted_group_overrides(tmp_path):
    owner = style_learning.GroupStyleLearningService(
        tmp_path, default_mode=style_learning.LearningMode.INJECT,
        default_user_mode=style_learning.LearningMode.OBSERVE,
        default_feedback_mode=style_learning.FeedbackMode.OBSERVE,
        group_modes={202: style_learning.LearningMode.DISABLED},
        group_user_modes={202: style_learning.LearningMode.DISABLED},
        group_feedback_modes={202: style_learning.FeedbackMode.DISABLED})
    repo = owner.repository_for_group(202)
    assert repo.set_admin_mode(style_learning.AdminTarget.GROUP_MODE,
                               style_learning.LearningMode.DISABLED,
                               authorization_source=style_learning.AuthorizationSource.LOCAL) is style_learning.AdminResult.SUCCESS
    for group in (101, 202, 303):
        assert owner.mode_for_group(group) is style_learning.LearningMode.INJECT
        assert owner.user_mode_for_group(group) is style_learning.LearningMode.OBSERVE
        assert owner.feedback_mode_for_group(group) is style_learning.FeedbackMode.OBSERVE
    assert owner.admin_summary(202)["modes"]["group"] == "inject"


def test_self_learning_collects_all_groups_without_combining_data(tmp_path):
    from test_self_learning import make_config
    config = make_config(allowed_group_ids={101})
    assert self_learning.collect_learning_sample(101, "本群口头禅甲", group_config_dir=tmp_path, config=config)
    assert self_learning.collect_learning_sample(202, "本群口头禅乙", group_config_dir=tmp_path, config=config)
    local = self_learning.load_learning_data_for_group(202, group_config_dir=tmp_path, config=config)
    assert local["group_id"] == 202
    assert "口头禅乙" in repr(local) and "口头禅甲" not in repr(local)


def test_new_group_discovery_ignores_old_admission_switch(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "GROUP_ALLOW_ALL", False)
    asyncio.run(bridge.initialize_discovered_group(event(456)))
    assert 456 in bridge.ALLOWED_GROUP_IDS
    assert bridge.is_allowed_group(event(456))
    assert not bridge.is_allowed_group(event(456, "private"))
