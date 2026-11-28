import asyncio

import pytest

from qq_hermes_bridge import action_tools, glm_group_reply, text_sending, transcript_prompt as tp
from glm_test_helpers import plan, run
from test_answer_agent import turn
from test_glm_reply import config


def test_notes_use_adjacent_timestamps_and_actual_delivery():
    request = {'user_id': 'user', 'reply_requested': True}
    rows = [dict(request, id=1, timestamp=100),
            {'user_id': 'bot', 'role': '正在生成回复', 'timestamp': 1500},
            {'user_id': 'bot', 'id': 11, 'timestamp': 200, 'annotation': '操作员配置的定时提醒'},
            {'user_id': 'bot', 'id': 2, 'timestamp': 2000, 'delivery': {'reply_id': 'other', 'addressee_id': 'user'}},
            dict(request, id=3, timestamp='unknown'),
            {'user_id': 'bot', 'id': 4, 'timestamp': 9000, 'delivery': {'addressee_id': 'user'}},
            dict(request, id=5), {'user_id': 'bot', 'id': 6}]
    assert tp.history_context_notes(rows, bot_id='bot', current_mid='6') == {
        '2': ['[距上一条消息间隔 0 小时 30 分钟]'],
        '5': ['[注：本条当时未发出回复，原因未记录]']}


def test_overlapping_requests_are_answered_by_reply_target():
    rows = [{'user_id': user, 'id': mid, 'reply_requested': True} for mid, user in [('1', '甲'), ('2', '乙')]]
    rows.append({'user_id': 'bot', 'id': '3', 'delivery': {'reply_to': '1'}})
    assert set(tp.history_context_notes(rows, bot_id='bot')) == {'2'}
    rows.append({'user_id': 'bot', 'id': '4', 'delivery': {'reply_to': '2'}})
    assert not tp.history_context_notes(rows, bot_id='bot')


@pytest.mark.parametrize('model', ['GLM-5.3-Flash', 'other'])
def test_provider_projection_is_idempotent_and_only_annotates_history(model):
    record = {'role': 'user', 'content': '历史\n#2 {"message":"15"}'}
    session = [{'role': 'system', 'content': 'prefix\nsuffix'}, record, {'role': 'assistant', 'content': ''}, record]
    notes = {'15': ['a', 'b']}
    projected = tp.for_reply_model(session, model, 'prefix', history_notes=notes)
    rules = ([tp.CORE_REPLY] if model != 'other' else []) + [tp.dialogue_focus.FOCUS_RULE, tp.response_discipline.EVIDENCE_RULE, tp.ORTHO_RULE]
    assert projected[0]['content'] == '\n'.join(['prefix', *rules, 'suffix'])
    assert projected[1:] == [{'role': 'user', 'content': '平台时间附注（#2）：a b'}, *session[1:]]
    assert tp.for_reply_model(projected, model, 'prefix', history_notes=notes) == projected


def test_literal_finish_after_stat_sends_no_text():
    row, _, _ = run('status_finish_without_echo', [plan(), turn(calls=[('stat', {})]), turn(' finish_reply ')])
    assert row['machine_pass'] and not row['messages'] and not row['repairs']


def test_glm_literal_finish_becomes_tool_call():
    async def provider(*args, **kwargs):
        return turn('{"result":" finish_reply "}')

    result = asyncio.run(glm_group_reply.complete([], [text_sending.schemas()[1]],
        view=glm_group_reply.View({}, {}, {}, ''), config=config(), allow_tools=True, provider=provider))
    assert result.message['content'] == ''
    assert result.message['tool_calls'][0]['function'] == {'name': 'finish_reply', 'arguments': '{}'}


def test_action_descriptions_require_explicit_current_intent():
    descriptions = {tool['function']['name']: tool['function']['description'] for tool in action_tools.TOOLS}
    for name in ('stat', 'jrrp', 'show_context', 'daily_report', 'wordcloud'):
        assert descriptions[name].startswith('仅在当前发言者明确要求')
        assert descriptions[name].partition('时调用；玩笑、习语、顺口一提和引用旧请求都不触发。')[2]
