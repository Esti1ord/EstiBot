"""Synthetic wire-format regressions; no private content or external I/O."""
import asyncio
import json

import pytest
import httpx

from qq_hermes_bridge import model_client, native_chat, text_sending
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_three_model_fallback import configure, GROUP


def payload(content, *, calls=None):
    return {'choices': [{'finish_reason': 'stop', 'message': {
        'content': content, **({'tool_calls': calls} if calls else {})}}],
        'usage': {'completion_tokens': 31}}


@pytest.mark.parametrize('finish,reason', [([], 'invalid_response'), ({}, 'invalid_response'),
                                         (None, 'invalid_response'), ('content_filter', 'content_filter')])
def test_terminal_failures_discard_partial_text(monkeypatch, finish, reason):
    response = payload('未完成的正文')
    response['choices'][0]['finish_reason'] = finish
    native = native_chat.parse_turn(response)
    assert not native.ok and native.reason == reason and not native.message
    assert native_chat.response_state(response) == 'invalid'
    monkeypatch.setenv('TEST_CHAT_KEY', 'test')
    result = model_client.run_openai_compatible_chat_completion(base_url='https://example.test/v1',
        model='test', api_key_env='TEST_CHAT_KEY', timeout=2,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=response)))
    assert not result['ok'] and result['reason'] == reason and not result['text']


@pytest.mark.parametrize('raw', [
    '<tool_call>\n<function=submit_reply_plan>\n<parameter=text>正文</parameter>\n</function>\n</tool_call>',
    '<|DSML|tool_calls><|DSML|invoke name="send_text">正文</|DSML|invoke>',
    '<think>内部推理</think>\n<tool_call>ignored</tool_call>',
])
def test_tool_markup_only_is_a_transport_format_failure(raw):
    result = native_chat.parse_turn(payload(raw))
    assert not result.ok and result.reason == 'invalid_tool_calls'
    assert result.output_tokens == 31
    assert native_chat.response_state(payload(raw)) == 'invalid'


@pytest.mark.parametrize('raw', [
    '正常正文。', '`<tool_call>` 是一个标记。',
    '```xml\n<tool_call>示例</tool_call>\n```',
    '> <tool_call>引用示例</tool_call>',
    '有效正文。\n<tool_call>丢弃尾部</tool_call>',
])
def test_normal_prose_and_code_examples_remain_answers(raw):
    result = native_chat.parse_turn(payload(raw))
    assert result.ok and result.message['content'] == raw


@pytest.mark.parametrize('escaped', [True, False])
def test_native_send_text_accepts_advertised_body_limit(escaped):
    text = '字' * 10000
    calls = turn(calls=[('send_text', {'text': text, 'end_turn': True})]).message['tool_calls']
    calls[0]['function']['arguments'] = json.dumps({'text': text, 'end_turn': True}, ensure_ascii=escaped)
    result = native_chat.parse_turn(payload('', calls=calls))
    assert result.ok
    assert json.loads(result.message['tool_calls'][0]['function']['arguments'])['text'] == text
    calls[0]['function']['arguments'] = ' ' * (text_sending.MAX_ARGUMENT_CHARS + 1)
    assert native_chat.parse_turn(payload('', calls=calls)).reason == 'invalid_tool_calls'


@pytest.mark.parametrize('name', [None, [], {}, True, 17])
def test_invalid_tool_name_is_a_classified_failure(name):
    calls = [{'id': 'invented', 'type': 'function', 'function': {'name': name, 'arguments': '{}'}}]
    assert native_chat.parse_turn(payload('', calls=calls)).reason == 'invalid_tool_calls'


def test_markup_failure_uses_existing_backup_without_losing_context(monkeypatch):
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'MODEL_FALLBACK_503_ONLY', False)
    seen = []
    async def complete(messages, tools, **kw):
        seen.append((kw['config'].model, messages))
        if len(seen) == 1:
            return native_chat.parse_turn(payload('<tool_call><function=unknown></function></tool_call>'))
        return turn('备用模型正常完成。')
    monkeypatch.setattr(b.native_chat, 'complete', complete)
    result, _ = asyncio.run(b.generate_direct_agent_reply('虚构请求', GROUP,
        make_at_event(text='虚构请求'), {}, '虚构请求'))
    assert result['ok'] and result['_answer_model_phase'] == 'fallback'
    assert [m for m, _ in seen] == ['first', 'second']
    assert seen[0][1] == seen[1][1]
