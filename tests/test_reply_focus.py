"""Reply focus changes must preserve the addressed turn and delivery contract."""
import asyncio
import json

import pytest

from qq_hermes_bridge import generation_service, prompt_envelope, reply_actions, reply_compression
from test_reply_compression import bridge_for_test, turn


@pytest.mark.parametrize('structured', [True, False])
def test_tool_metadata_precedes_current_question_without_losing_quote_or_history(monkeypatch, structured):
    from test_direct_reply_inflight import make_at_event

    bridge = bridge_for_test(monkeypatch)
    monkeypatch.setattr(bridge, 'MODEL_FALLBACK_ENABLED', False)
    question = '这一款也看过了，换个没推荐过的。'
    quote = '先前推荐：虚构作品甲。'
    history = '另一个人以前问过价格，但本轮不问价格。'
    messages = (prompt_envelope.PromptMessage('system', '测试人设'),
                prompt_envelope.PromptMessage('user', history),
                prompt_envelope.PromptMessage('assistant', quote),
                prompt_envelope.PromptMessage('user', '【刚收到的消息】\n' + question))
    prompt = generation_service.StructuredPromptText('\n'.join(m.content for m in messages), messages) if structured else question
    seen = []

    async def complete(session, *args, **kwargs):
        seen.append([dict(m) for m in session])
        return turn('换成虚构作品乙，它的反差更贴。', editor=False)

    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    event = make_at_event(text=question)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, 975688631, event, {}, question))
    assert result['ok'] and len(seen) == 1
    assert sum(m['role'] == 'system' for m in seen[0]) == 1
    if structured:
        assert '测试人设' in seen[0][0]['content']
    assert seen[0][-1]['role'] == 'user'
    tail = seen[0][-1]['content']
    assert tail.partition('\n\n' + reply_actions.REQUIRED_REPLY)[0].endswith(question)
    assert tail.count(reply_actions.REQUIRED_REPLY) == 1
    assert seen[0][-2]['content'].startswith('当前时间：')
    assert not any('本轮可选图片编号' in m['content'] for m in seen[0])  # No images in this fixture.
    if structured:
        assert any(m['content'] == history for m in seen[0])
        assert any(m['role'] == 'assistant' and m['content'] == quote for m in seen[0])


def test_editor_can_remove_entire_irrelevant_branch_without_new_request_or_context():
    draft = '这个构图确实像在跳舞。\n\n顺便说之前其他人问过的硬盘购买攻略。'
    seen = []

    async def complete(messages, tools, **kwargs):
        seen.append(messages)
        assert tools == [] and kwargs['allow_tools'] is False
        assert json.loads(messages[-1]['content']) == {'question': '这姿势像跳舞哈哈', 'draft': draft, 'task': reply_compression.EDIT_TASK}
        return turn('这个构图确实像在跳舞。')

    from test_reply_compression import config
    result = asyncio.run(reply_compression.compress('这姿势像跳舞哈哈', draft, config=config(), accept=bool, complete=complete))
    assert len(seen) == 1 and result.text == '这个构图确实像在跳舞。'


@pytest.mark.parametrize('reply', ['这个构图确实像在跳舞。', reply_compression.KEEP_DRAFT])
def test_model_focus_is_consumed_without_being_sent_logged_or_guarded(reply):
    from test_reply_compression import config
    draft = '已有安全原稿'
    guarded = []

    async def complete(*args, **kwargs):
        return turn(json.dumps({'focus': '仅回应当前玩笑，不讨论旧话题。', 'reply': reply}, ensure_ascii=False), editor=False)

    result = asyncio.run(reply_compression.compress('这姿势像跳舞哈哈', draft, config=config(),
        accept=lambda body: guarded.append(body) or True, complete=complete))
    assert result.text == (draft if reply == reply_compression.KEEP_DRAFT else reply)
    assert guarded == ([] if reply == reply_compression.KEEP_DRAFT else [reply])
    assert '旧话题' not in result.text and '旧话题' not in repr(result)


@pytest.mark.parametrize('payload', ['{"focus":', {'focus': '', 'reply': '正文'},
    {'focus': '回答', 'reply': 5}, {'focus': '回答', 'reply': '正文', 'extra': '不应透出'},
    {'reply': '正文'}, '```json\n{"focus":"内部需求", "reply":"正文"}\n```',
    '编辑说明：{"focus":"内部需求", "reply":"正文"}'])
def test_invalid_focus_envelope_retains_draft(payload):
    from test_reply_compression import config

    async def complete(*args, **kwargs):
        return turn(payload if type(payload) is str else json.dumps(payload), editor=False)

    result = asyncio.run(reply_compression.compress('q', '已有安全原稿', config=config(), accept=bool, complete=complete))
    assert result.text == '已有安全原稿' and result.outcome == 'rejected_edit'
