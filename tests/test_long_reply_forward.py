"""Long replies use the existing sender; all QQ/model I/O is mocked."""
import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import outbound
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_text_sending import scenario, send, bodies
from test_reply_actions import GROUP

BODY = '\n'.join(f'{i}：完整的虚构说明，保留全部文字、标点和段落。' for i in range(45))


@pytest.mark.parametrize('length,forwarded', [(200, False), (201, True)])
def test_threshold_retains_original_envelope_and_dedup_key(length, forwarded):
    text = '文' * length
    message = [{'type': 'reply', 'data': {'id': '51'}},
               {'type': 'at', 'data': {'qq': '222'}},
               {'type': 'text', 'data': {'text': text}}]
    value = outbound.forward_long_reply(message, text=text, self_id='999', nickname='角色')
    assert outbound.is_forward_reply(value) is forwarded
    assert outbound.message_key_text(value) == outbound.message_key_text(message)
    if forwarded:
        assert value[0]['data'] == {'user_id': '999', 'nickname': '角色', 'content': message}
    else:
        assert value is message


def test_media_unchanged_and_distinct_long_answers_have_distinct_keys():
    for kind in ('image', 'record'):
        message = [{'type': kind, 'data': {'file': 'file:///invented'}}]
        assert outbound.forward_long_reply(message, text=BODY, self_id='999') is message
    wrap = lambda text: outbound.forward_long_reply(text, text=text, self_id='999')
    assert outbound.outbound_key(wrap(BODY)) == outbound.outbound_key(BODY)
    assert outbound.outbound_key(wrap(BODY)) != outbound.outbound_key(wrap(BODY + '补充。'))


def test_http_forward_uses_napcat_action_and_preserves_receipt():
    calls = []
    message = outbound.forward_long_reply(BODY, text=BODY, self_id='999')
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={'status': 'ok', 'data': {'message_id': 81}})
    result = asyncio.run(outbound.send_group_msg(101, message, onebot_http_url='http://onebot.invalid',
        access_token='test-token', transport=httpx.MockTransport(handler)))
    assert result['data']['message_id'] == 81 and len(calls) == 1
    assert calls[0].url.path == '/send_group_forward_msg'
    assert json.loads(calls[0].content) == {'group_id': 101, 'messages': message, 'news': [{'text': '查看完整回复'}]}
    assert calls[0].headers['authorization'] == 'Bearer test-token'


@pytest.mark.parametrize('receipt,archived', [
    ({'status': 'ok', 'data': {'message_id': 81}}, True),
    ({'status': 'ok', 'data': {}}, False),
    ({'status': 'failed', 'retcode': 100}, False),
])
def test_ws_routes_and_archives_original_only_after_receipt(monkeypatch, receipt, archived):
    b = configure(monkeypatch)
    calls, stored = [], []
    class WS:
        async def call(self, action, params):
            calls.append((action, params))
            return receipt
    monkeypatch.setattr(b, 'ONEBOT_REVERSE_WS_ENABLED', True)
    monkeypatch.setattr(b, 'ONEBOT_REVERSE_WS', WS())
    monkeypatch.setattr(b, 'archive_outbound_message', lambda *args: stored.append(args))
    message = outbound.forward_long_reply(BODY, text=BODY, self_id='999')
    result = asyncio.run(b.send_group_msg(101, message))
    assert calls == [('send_group_forward_msg', {'group_id': 101, 'messages': message, 'news': [{'text': '查看完整回复'}]})]
    assert bool(stored) is archived
    if archived:
        assert stored == [(101, BODY, receipt)]
    else:
        assert not b.send_group_msg_succeeded(result)


@pytest.mark.parametrize('via_tool', [False, True])
def test_both_model_paths_forward_once_and_retain_body_in_context(monkeypatch, via_tool):
    output = send(BODY, end_turn=True) if via_tool else turn(BODY)
    b, result, sent, _, _, _ = scenario(monkeypatch, [submit(), output])
    assert result['replied'] and len(sent) == 1 and outbound.is_forward_reply(sent[0])
    assert bodies([sent[0][0]['data']['content']]) == [BODY]
    assert sent[0][0]['data']['user_id'] == '3975680980'
    remembered = [m for m in b.recent_messages_for_group(GROUP) if str(m.get('message_id')) == '601']
    assert remembered and remembered[-1]['text'] == BODY


def test_quote_retry_stays_forwarded_and_uncertain_delivery_does_not_retry(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send(BODY, reply_to='m1', end_turn=True)],
        transport=lambda n: {'status': 'failed', 'retcode': 100} if n == 1 else
                            {'status': 'ok', 'data': {'message_id': 602}})
    assert result['replied'] and len(sent) == 2
    assert all(outbound.is_forward_reply(m) for m in sent)
    assert all(s['type'] != 'reply' for s in sent[1][0]['data']['content'])
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send(BODY, reply_to='m1', end_turn=True)], transport=lambda _: {'error': 'TimeoutError'})
    assert not result.get('replied') and len(sent) == 1


@pytest.mark.parametrize('via_tool', [False, True])
@pytest.mark.parametrize('long', [False, True])
def test_escaped_newlines_are_normalized_before_send_and_history(monkeypatch, via_tool, long):
    body = '第一段。' + r'\n\n' + ('必要的说明。' * (35 if long else 1))
    expected = body.replace(r'\n\n', '\n')
    output = send(body, end_turn=True) if via_tool else turn(body)
    b, result, sent, _, _, _ = scenario(monkeypatch, [submit(), output])
    assert result['replied'] and len(sent) == 1
    assert outbound.is_forward_reply(sent[0]) is long
    message = sent[0][0]['data']['content'] if long else sent[0]
    assert bodies([message]) == [expected]
    remembered = [m for m in b.recent_messages_for_group(GROUP) if str(m.get('message_id')) == '601']
    assert remembered[-1]['text'] == expected


@pytest.mark.parametrize('retcode', [1200, 200])
def test_missing_forward_confirmation_temporarily_uses_text_in_same_group(monkeypatch, retcode):
    b = configure(monkeypatch)
    now = [100.0]
    monkeypatch.setattr(b.time, 'monotonic', lambda: now[0])
    calls, stored = [], []
    class WS:
        async def call(self, action, params):
            calls.append((action, params))
            if len(calls) == 1:
                return {'status': 'failed', 'retcode': retcode, 'data': None,
                        'message': '发送转发消息（res_id：invented 失败'}
            return {'status': 'ok', 'data': {'message_id': len(calls)}}
    monkeypatch.setattr(b, 'ONEBOT_REVERSE_WS_ENABLED', True)
    monkeypatch.setattr(b, 'ONEBOT_REVERSE_WS', WS())
    monkeypatch.setattr(b, 'archive_outbound_message', lambda *args: stored.append(args))
    card = outbound.forward_long_reply(BODY, text=BODY, self_id='999')
    async def run():
        unknown = await b.send_group_msg(101, card)
        assert not b.send_group_msg_succeeded(unknown)
        assert not outbound.definitely_rejected(unknown)
        assert not stored
        await b.send_group_msg(101, card)
        assert calls[-1] == ('send_group_msg', {'group_id': 101, 'message': BODY})
        assert stored[-1] == (101, BODY, {'status': 'ok', 'data': {'message_id': 2}})
        await b.send_group_msg(102, card)
        now[0] += 301
        await b.send_group_msg(101, card)
        assert [action for action, _ in calls] == [
            'send_group_forward_msg', 'send_group_msg', 'send_group_forward_msg', 'send_group_forward_msg']
    asyncio.run(run())


def test_unconfirmed_card_notifies_direct_request_without_replaying_body(monkeypatch):
    _, result, sent, _, traces, _ = scenario(monkeypatch,
        [submit(), send(BODY, end_turn=True)],
        transport=lambda n: {'error': 'forward_receipt_missing'} if n == 1 else
                            {'status': 'ok', 'data': {'message_id': 602}})
    assert len(sent) == 2 and outbound.is_forward_reply(sent[0])
    assert sent[1] == '刚才那张聊天记录没收到 QQ 的送达确认。'
    assert not result.get('replied') and result.get('delivery_unknown')
    assert ('forward_delivery_notice', {'suppressed': False, 'confirmed': True}) in traces
