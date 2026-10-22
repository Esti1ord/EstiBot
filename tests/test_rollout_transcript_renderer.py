import pytest

from test_bridge_prompt_rollout import parsed, event
from qq_hermes_bridge import prompt_rollout as rollout, prompt_service
from test_direct_reply_inflight import load_bridge_module


@pytest.mark.parametrize('renderer', ['legacy', 'envelope', 'social_v2', 'transcript_v1'])
@pytest.mark.parametrize('mode', ['stable', 'shadow', 'rollback'])
def test_renderer_selection_remains_valid_with_transcript_current(renderer, mode):
    settings = parsed(PROMPT_RENDERER='transcript_v1', PROMPT_ROLLOUT_MODE=mode,
        PROMPT_ROLLOUT_TREATMENT_RENDERER=renderer, PROMPT_ROLLOUT_ROLLBACK_RENDERER=renderer)
    assert settings.policy.valid
    plan = rollout.resolve_rollout(settings.policy_for_group(123), enrolled=True,
        route=rollout.RolloutRoute.DIRECT, secret=settings.secret, group_key='123', user_key='456')
    assert plan.reason != rollout.RolloutReason.INVALID_CONFIG
    expected = 'legacy' if mode == 'shadow' else renderer
    if mode == 'shadow':
        assert plan.shadow_renderer.value == renderer
    assert plan.live_renderer.value == expected
    assert prompt_service.normalize_prompt_renderer(expected) == expected


def test_transcript_rollout_calls_real_compiler(monkeypatch):
    bridge = load_bridge_module()
    settings = parsed(PROMPT_RENDERER='transcript_v1', PROMPT_ROLLOUT_STAGE='0',
        PROMPT_ROLLOUT_TREATMENT_RENDERER='transcript_v1')
    monkeypatch.setattr(bridge, 'PROMPT_ROLLOUT_SETTINGS', settings)
    monkeypatch.setattr(bridge, 'ALLOWED_GROUP_IDS', {123})
    monkeypatch.setattr(bridge, 'recent_messages_for_group', lambda _: [])
    source = event()
    plan = bridge.rollout_plan_for_event(source, route=rollout.RolloutRoute.DIRECT)
    assert plan.live_renderer is rollout.RolloutRenderer.TRANSCRIPT_V1
    prompt = bridge.build_prompt(source, '当前问题', '无图片')
    assert prompt.messages[-1].role == 'user'
    assert '当前问题' in prompt.messages[-1].content
    assert '刚收到的消息' in prompt.messages[-1].content


def test_invalid_renderer_still_fails_closed():
    assert not parsed(PROMPT_RENDERER='not_a_renderer').policy.valid
