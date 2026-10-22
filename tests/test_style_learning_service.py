from qq_hermes_bridge import style_learning
from qq_hermes_bridge.style_learning import (
    DEFAULT_STYLE_CARD,
    GroupStyleLearningService,
    LearningMode,
    StyleLearningPolicy,
)


def _key(number: int) -> str:
    return f"{number:032x}"[-32:]


def test_disabled_observe_and_inject_modes_have_exact_prompt_semantics(tmp_path):
    policy = StyleLearningPolicy(min_samples=3, min_distinct_speakers=3, confidence_threshold=0.5)
    disabled = GroupStyleLearningService(tmp_path / "disabled", policy=policy, default_mode=LearningMode.DISABLED)
    assert disabled.observe(1, speaker_key=_key(1), message="笑死 好离谱").status == "disabled"
    assert disabled.style_card(1).text == DEFAULT_STYLE_CARD
    assert not (tmp_path / "disabled" / "1").exists()

    observe = GroupStyleLearningService(tmp_path / "observe", policy=policy, default_mode=LearningMode.OBSERVE)
    inject = GroupStyleLearningService(tmp_path / "inject", policy=policy, default_mode=LearningMode.INJECT)
    for service in (observe, inject):
        for speaker in range(1, 4):
            for offset in range(3):
                assert service.observe(1, speaker_key=_key(speaker), message="笑死 兄弟们 这个 API bug 好离谱", now=1000 + offset).status == "stored"
    observe_card = observe.style_card(1, now=1003)
    inject_card = inject.style_card(1, now=1003)
    assert observe_card.text == DEFAULT_STYLE_CARD and observe_card.active is False
    assert inject_card.active is True
    assert "这个群平时" in inject_card.text
    assert "API bug" not in inject_card.text
    assert "置信" not in inject_card.text and "样本" not in inject_card.text and "来源" not in inject_card.text


def test_group_profiles_are_isolated_and_group_modes_ignored(tmp_path):
    policy = StyleLearningPolicy(min_samples=2, min_distinct_speakers=2, confidence_threshold=0.5)
    service = GroupStyleLearningService(
        tmp_path,
        policy=policy,
        default_mode=LearningMode.INJECT,
        group_modes={1: LearningMode.INJECT, 2: LearningMode.DISABLED},
    )
    for speaker in (1, 2):
        for _ in range(2):
            service.observe(1, speaker_key=_key(speaker), message="笑死 好耶", now=1000)
            service.observe(3, speaker_key=_key(speaker), message="请问能否详细说明这个技术接口", now=1000)
    assert service.style_card(1, now=1001).active is True
    assert service.style_card(2, now=1001).active is False
    assert service.style_card(3, now=1001).active is True
    assert service.mode_for_group(2) is LearningMode.INJECT
    assert service.diagnostics(1)["content_hidden"] is True
    assert "笑死" not in repr(service.diagnostics(1))


def test_card_rendering_is_deterministic_bounded_and_current_turn_first(tmp_path):
    policy = StyleLearningPolicy(
        min_samples=2,
        min_distinct_speakers=2,
        confidence_threshold=0.5,
        max_card_chars=120,
    )
    service = GroupStyleLearningService(tmp_path, policy=policy, default_mode=LearningMode.INJECT)
    for speaker in (1, 2):
        for text in ("笑死 兄弟们 好耶", "笑死 兄弟们 好耶"):
            service.observe(1, speaker_key=_key(speaker), message=text, now=1000)
    first = service.style_card(1, now=1001)
    second = service.style_card(1, now=1001)
    assert first == second
    assert len(first.text) <= 120
    assert "当前消息和这次回复目的优先" in first.text


def test_global_disabled_is_a_hard_kill_switch_over_durable_group_mode(tmp_path):
    active = GroupStyleLearningService(tmp_path, default_mode=LearningMode.OBSERVE)
    result = active.set_mode(
        1,
        target=style_learning.AdminTarget.GROUP_MODE,
        mode=LearningMode.INJECT,
        authorization_source=style_learning.AuthorizationSource.LOCAL,
    )
    assert result is style_learning.AdminResult.REJECTED
    killed = GroupStyleLearningService(tmp_path, default_mode=LearningMode.DISABLED)
    assert killed.mode_for_group(1) is LearningMode.DISABLED
    assert killed.style_card(1).active is False
