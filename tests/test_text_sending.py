"""Synthetic send receipts and actual queue integration; all model/QQ I/O stubbed."""
import asyncio
import json
from copy import deepcopy

import pytest

from qq_hermes_bridge import native_chat, text_sending
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def send(text='第一条。', **kw):
    return turn(calls=[('send_text', {'text': text, **kw})])


def finish():
    return turn(calls=[('finish_reply', {})])


def scenario(monkeypatch, replies, *, transport=None, hook=None, enabled=True, stage='', setup=None):
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'TEXT_SEND_TOOL_ENABLED', enabled)
    monkeypatch.setattr(b, 'CONVERSATION_CANDIDATE_STAGE', stage)
    monkeypatch.setattr(b, 'SUBAGENT_ENABLED', False)
    monkeypatch.setattr(b, 'DIRECT_AGENT_MAX_ROUNDS', 10)
    monkeypatch.setattr(b, 'DIRECT_AGENT_TIMEOUT_SECONDS', 30)
    monkeypatch.setattr(b, 'MIN_SECONDS_BETWEEN_REPLIES', 0)
    if setup:
        setup(b)
    event = make_at_event(message_id=51)
    intent = {'event': event, 'user_text': 'Esti怎么看', 'trigger': 'at'}
    sent, seen, traces, checks = [], [], [], []
    responses = iter(replies)
    async def complete(messages, tools, **kwargs):
        # Real model I/O yields; allow independent receipt jobs to make progress.
        await asyncio.sleep(.01)
        seen.append((deepcopy(messages), deepcopy(tools)))
        if hook:
            hook(b, intent, len(seen))
        try:
            return next(responses)
        except StopIteration:
            return native_chat.Turn(False, reason='empty_answer')
    async def deliver(group, message):
        assert group == GROUP
        sent.append(deepcopy(message))
        if transport:
            return transport(len(sent))
        return {'status': 'ok', 'retcode': 0, 'data': {'message_id': 600 + len(sent)}}
    monkeypatch.setattr(b.native_chat, 'complete', complete)
    monkeypatch.setattr(b, 'send_group_msg', deliver)
    monkeypatch.setattr(b, 'trace_reply_event', lambda event, name, **data: traces.append((name, data)))
    result = asyncio.run(b.process_direct_reply_intent(GROUP, intent))
    return b, result, sent, seen, traces, checks


def bodies(sent):
    return [''.join(seg['data']['text'] for seg in message if seg['type'] == 'text')
            if isinstance(message, list) else message for message in sent]


@pytest.mark.parametrize('recipient', ['p1', '{"kind":"person","ref":"p1"}',
                                     '{"kind":"group","ref":""}'])
def test_plan_recipient_spelling_sends_without_repair(monkeypatch, recipient):
    plan = submit({'reply_to': 'm1', 'mentions': ['p1'],
                  'turn_plan': {'point': '说明情况', 'focus_refs': ['current'], 'unresolved': [],
                                'action': 'answer', 'addressee': {'kind': 'person', 'ref': 'p1'}}})
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [plan, send('正文保持原样。', addressee=recipient, end_turn=True)], stage='context')
    assert result['replied'] and bodies(sent) == ['正文保持原样。']
    assert len(seen) == 2
    assert all(s['type'] == 'text' for s in sent[0])


@pytest.mark.parametrize('recipient', [
    '{"kind":"person","ref":"acct:999999"}',
    '{"kind":"person","ref":"p2"}',
    '{"kind":"group","ref":"acct:111"}',
    '{"kind":"person","ref":""}', '{"kind":"other","ref":"acct:111"}',
    '{"kind":"person","ref":"acct:111","ref":"acct:222"}', '{broken',
])
def test_invalid_recipient_preserves_plan_and_can_retry_send(monkeypatch, recipient):
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), send('不可发送。', addressee=recipient), send('有效正文。', end_turn=True)])
    assert result['replied'] and bodies(sent) == ['有效正文。']
    feedback = json.loads([m['content'] for m in seen[2][0] if m['role'] == 'tool'][-1])
    assert feedback['reason'] == 'text_invalid_target'
    assert '不要重新提交 choose_delivery' in feedback['instruction']
    assert not any(t['function']['name'] == 'choose_delivery' for t in seen[2][1])


def test_recipient_normalization_only_changes_recipient():
    args = {'text': r'保留\u4e00', 'addressee': '{"kind":"person","ref":"acct:111"}',
            'reply_to': '51', 'mentions': ['acct:111'], 'end_turn': True}
    assert text_sending.delivery_fields(args) == {
        'addressee': 'acct:111', 'reply_to': '51', 'mentions': ['acct:111']}
    assert args['text'] == r'保留\u4e00'
    assert text_sending.delivery_fields({'text': '正文'}) == {}


@pytest.mark.parametrize('error,reason', [
    (ValueError('text_invalid_body'), 'text_invalid_body'),
    (ValueError('text_invalid_target'), 'text_invalid_target'),
    (ValueError('private secret'), 'text_protocol'),
    (KeyError('private secret'), 'text_protocol'),
])
def test_send_feedback_is_specific_and_does_not_reflect_exception(error, reason):
    result = text_sending.rejected_send(error, planned=True)
    assert result['reason'] == reason
    assert '不要重新提交 choose_delivery' in result['instruction']
    assert 'private secret' not in str(result)
    assert '尚无已接受的计划' in text_sending.rejected_send(error, planned=False)['instruction']


def test_tool_then_final_uses_same_sender_and_remembers_both(monkeypatch):
    b, result, sent, seen, traces, _ = scenario(monkeypatch, [submit(), send(), turn('补充一句。')])
    assert result['replied'] and result['text_messages_sent'] == 2
    assert bodies(sent) == ['第一条。', '补充一句。']
    assert len(seen) == 3
    remembered = [m for m in b.recent_messages_for_group(GROUP) if str(m.get('message_id')) in {'601', '602'}]
    assert [m['text'] for m in remembered] == bodies(sent)
    assert '第一条。' in str(seen[-1][0])
    assert sum(n == 'completed' for n, _ in traces) == 1


@pytest.mark.parametrize('replies,count', [
    ([submit(), send(end_turn=True)], 2),
    ([submit(), send(), finish()], 3),
    ([submit(), send(), send('补充。'), send('多余。')], 3),
])
def test_explicit_end_and_limit_never_add_final_summary(monkeypatch, replies, count):
    _, result, sent, seen, _, _ = scenario(monkeypatch, replies)
    assert result['replied'] and len(seen) == count
    assert len(sent) == (2 if count == 3 and len(replies) == 4 else 1)


def test_later_model_failure_preserves_first_without_failure_notice(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(), native_chat.Turn(False, reason='timeout')])
    assert result['replied'] and bodies(sent) == ['第一条。']
    assert not result.get('generation_failed')


@pytest.mark.parametrize('response', [
    {'error': 'timeout'}, {}, {'status': 'ok', 'data': {}},
])
def test_uncertain_delivery_stops_without_resending(monkeypatch, response):
    _, result, sent, seen, _, _ = scenario(monkeypatch, [submit(), send(), send()], transport=lambda _: response)
    assert len(sent) == 1 and len(seen) == 2
    assert result['delivery_unknown'] and not result['replied']


def test_confirmed_quote_rejection_falls_back_through_existing_sender(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(reply_to='m1', end_turn=True)],
        transport=lambda n: {'status': 'failed', 'retcode': 100} if n == 1 else
        {'status': 'ok', 'data': {'message_id': 602}})
    assert result['replied'] and len(sent) == 2
    assert sent[0][0]['type'] == 'reply' and all(s['type'] != 'reply' for s in sent[1])


def test_same_final_body_is_not_sent_twice(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(), turn('第一条。')])
    assert result['replied'] and len(sent) == 1 and result['text_messages_sent'] == 1


def test_new_context_reaches_model_before_send(monkeypatch):
    def arrival(b, intent, number):
        if number == 2:
            b.remember_message(make_at_event(text='补充一个条件', message_id=88, user_id=222))
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), send('旧条件。'), send('按新条件。', end_turn=True)], hook=arrival)
    assert result['replied'] and bodies(sent) == ['按新条件。']
    assert '补充一个条件' in str(seen[2][0])
    assert 'context_updated' in str(seen[2][0])


def test_source_recall_after_first_preserves_delivery_without_continuation(monkeypatch):
    def recall(b, intent, number):
        if number == 3:
            intent['_trigger_recalled'] = True
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(), turn('不应发出。')], hook=recall)
    assert result['replied'] and bodies(sent) == ['第一条。']


@pytest.mark.parametrize('bad', [
    turn('混合正文', calls=[('send_text', {'text': '不应发出。'})]),
    turn(calls=[('send_text', {'text': '不应发出。'}), ('draw', {'prompt': '不应执行'})]),
    send(addressee='outside'), send(mentions=['self']), send(text=''),
])
def test_invalid_send_has_no_side_effect_and_can_repair(monkeypatch, bad):
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), bad, turn('修复后的正文。')])
    assert result['replied'] and bodies(sent) == ['修复后的正文。']


def test_finish_cannot_satisfy_unanswered_real_at(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch, [finish(), submit(), turn('正常回应。')])
    assert result['replied'] and bodies(sent) == ['正常回应。']


def test_ordinary_single_answer_keeps_model_call_count(monkeypatch):
    _, result, sent, seen, _, _ = scenario(monkeypatch, [submit(), turn('普通回答。')])
    assert result['replied'] and len(seen) == 2 and bodies(sent) == ['普通回答。']
    assert not any(t['function']['name'] == 'send_text' for t in seen[0][1])
    assert any(t['function']['name'] == 'send_text' for t in seen[1][1])


@pytest.mark.parametrize('flag', [True, 'true', 'True', ' TRUE '])
def test_completion_boolean_spelling_finishes_without_extra_send(monkeypatch, flag):
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), send('正常正文。', end_turn=flag), turn('不能再发送。')])
    assert result['replied'] and bodies(sent) == ['正常正文。'] and len(seen) == 2


@pytest.mark.parametrize('flag', [False, 'false', 'False', ' FALSE '])
def test_false_completion_string_does_not_end_turn(monkeypatch, flag):
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), send('先回答。', end_turn=flag), turn('再补充。')])
    assert result['replied'] and bodies(sent) == ['先回答。', '再补充。'] and len(seen) == 3


@pytest.mark.parametrize('flag', [1, 0, '', 'yes', '0', None, [], {}])
def test_ambiguous_completion_flag_still_requires_repair(monkeypatch, flag):
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send('无效参数。', end_turn=flag), turn('修复后的正文。')])
    assert result['replied'] and bodies(sent) == ['修复后的正文。']


def test_disabled_has_no_tool_or_policy(monkeypatch):
    _, result, sent, seen, _, _ = scenario(monkeypatch, [submit(), turn('普通回答。')], enabled=False)
    assert result['replied'] and len(sent) == 1
    assert all(not any(t['function']['name'] in text_sending.NAMES for t in tools) for _, tools in seen)
    assert text_sending.POLICY not in str(seen)


def test_read_after_first_can_replan_and_continue(monkeypatch):
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send(), turn(calls=[('calculate', {'expression': '12/3'})]), submit(), turn('算得四。')])
    assert result['replied'] and bodies(sent) == ['第一条。', '算得四。']


def test_state_timeout_during_transport_is_unknown_and_never_retries():
    async def run():
        calls = []
        async def deliver(g, r):
            calls.append(1)
            state.dispatching = True
            await asyncio.Event().wait()
        state = text_sending.TextTurn(deliver, lambda: True)
        receipt = await state.send({}, {}, .01)
        assert receipt['status'] == 'delivery_unknown'
        await state.send({}, {}, .01)
        assert calls == [1]
    asyncio.run(run())


def test_new_independent_request_remains_in_its_queue(monkeypatch):
    queued = []
    def arrival(b, intent, number):
        if number == 3:
            other = {'event': make_at_event(text='一个新的独立问题', message_id=88, user_id=222),
                     'user_text': '一个新的独立问题', 'trigger': 'at', 'kind': 'direct'}
            b.remember_message(other['event'])
            b.enqueue_reply_intent(GROUP, other)
            queued.append(other['event']['message_id'])
    b, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send(), send('无关的新问题不能代答。'), finish()], hook=arrival)
    assert result['replied'] and len(sent) == 1
    assert queued == [88]
    assert any(i['event']['message_id'] == 88 for i in b._reply_queue_by_group[(GROUP, 'direct')])


def test_scope_change_before_send_prevents_side_effect(monkeypatch):
    def revoke(b, intent, number):
        if number == 2:
            monkeypatch.setattr(b, 'TEXT_SEND_TOOL_ENABLED', False)
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(end_turn=True)], hook=revoke)
    assert not result['replied'] and sent == []


def test_disabled_exposes_no_text_tools(monkeypatch):
    _, result, sent, seen, _, _ = scenario(monkeypatch, [submit(), turn('普通回复。')], enabled=False)
    assert result['replied'] and len(sent) == 1
    assert all(not any(t['function']['name'] in text_sending.NAMES for t in tools) for _, tools in seen)


def test_stale_group_scope_cannot_hide_existing_send_capability(monkeypatch):
    def stale(b):
        monkeypatch.setattr(b, 'TEXT_SEND_TOOL_GROUP_IDS', frozenset({GROUP + 1}), raising=False)
    b, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), send(), turn('核对后补充。')], setup=stale)
    assert result['text_messages_sent'] == 2 and len(sent) == 2
    assert b.build_admin_state(GROUP)['text_send_tool']['selected_group_enabled']


def test_delivery_exception_is_not_retried(monkeypatch):
    def transport(n):
        raise OSError('invented transport loss')
    _, result, sent, seen, _, _ = scenario(monkeypatch, [submit(), send()], transport=transport)
    assert result['delivery_unknown'] and len(sent) == 1 and len(seen) == 2


def test_draw_actual_ack_can_end_without_extra_model_prose(monkeypatch):
    def setup(b):
        monkeypatch.setattr(b, 'DRAW_ENABLED', True)
        def submit_draw(event, args, *, epoch):
            asyncio.create_task(b.draw_notice(event, '任务收到，生成中。', epoch=epoch))
            return json.dumps({'status': 'accepted'})
        monkeypatch.setattr(b, 'submit_draw_tool', submit_draw)
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), turn(calls=[('draw', {'description': '虚构山水'})]), finish()], setup=setup)
    assert result['replied'] and result['text_messages_sent'] == 0
    assert bodies(sent) == ['任务收到，生成中。'] and len(seen) == 3


def test_action_acceptance_alone_cannot_finish_real_at(monkeypatch):
    def setup(b):
        monkeypatch.setattr(b, 'DRAW_ENABLED', True)
        monkeypatch.setattr(b, 'submit_draw_tool', lambda *a, **kw: json.dumps({'status': 'accepted'}))
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(), turn(calls=[('draw', {'description': '虚构山水'})]), finish(), turn('已提交请求。')], setup=setup)
    assert result['replied'] and bodies(sent) == ['已提交请求。']


def test_external_receipt_requires_confirmed_message_id(monkeypatch):
    b = configure(monkeypatch)
    marker = text_sending.ExternalReceipt()
    event = {'_text_output_receipt': marker}
    b.record_text_tool_external_output(event, {'status': 'ok'}, False, '尚无送达确认')
    assert not marker.message_id
    b.record_text_tool_external_output(event, {'status': 'ok', 'data': {'message_id': 55}}, True, '被抑制')
    assert not marker.message_id
    b.record_text_tool_external_output(event, {'status': 'ok', 'data': {'message_id': 55}}, False, '已经发送')
    assert str(marker.message_id) == '55' and marker.text == '已经发送'


def test_cancellation_releases_state_and_prevents_repeating_started_send():
    async def run():
        entered = asyncio.Event()
        async def deliver(g, r):
            state.dispatching = True
            entered.set()
            await asyncio.Event().wait()
        state = text_sending.TextTurn(deliver, lambda: True)
        task = asyncio.create_task(state.send({}, {}))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not state.busy and state.uncertain and state.closed
        assert (await state.send({}, {}))['status'] == 'not_sent'
    asyncio.run(run())


def test_separate_groups_have_independent_message_allowances():
    async def run():
        async def deliver(g, r):
            return {'replied': True, '_text_receipt': {'message_id': g['id'], 'text': g['text']}}
        a = text_sending.TextTurn(deliver, lambda: True)
        b = text_sending.TextTurn(deliver, lambda: True)
        await asyncio.gather(a.send({'id': 'a', 'text': '甲群'}, {}), b.send({'id': 'b', 'text': '乙群'}, {}))
        assert a.sent_count == b.sent_count == 1
        assert a.receipts[0]['text'] == '甲群' and b.receipts[0]['text'] == '乙群'
    asyncio.run(run())


def test_invalidation_during_send_preserves_receipt_without_repopulating_context(monkeypatch):
    captured = {}
    def hook(b, intent, number):
        captured.update(b=b, intent=intent)
    def transport(number):
        b = captured['b']
        monkeypatch.setitem(b._reply_trace_epochs, GROUP, b._reply_trace_epochs.get(GROUP, 0) + 1)
        b.recent_messages_for_group(GROUP).clear()
        return {'status': 'ok', 'data': {'message_id': 601}}
    b, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(), send(), turn('不应继续。')], hook=hook, transport=transport)
    assert result['replied'] and result['text_messages_sent'] == 1
    assert len(sent) == 1 and len(seen) == 2
    assert not b.recent_messages_for_group(GROUP)


def test_invalidation_while_rate_waiting_stops_before_transport(monkeypatch):
    def hook(b, intent, number):
        if number == 2:
            monkeypatch.setattr(b, 'MIN_SECONDS_BETWEEN_REPLIES', .08)
            b._last_reply_at_by_group[GROUP] = b.time.time()
            async def recall():
                await asyncio.sleep(.01)
                intent['_trigger_recalled'] = True
            asyncio.create_task(recall())
    _, result, sent, _, _, _ = scenario(monkeypatch, [submit(), send(end_turn=True)], hook=hook)
    assert not result['replied'] and sent == []


def test_real_sender_does_not_rearchive_invalidated_turn(monkeypatch):
    b = configure(monkeypatch)
    archived = []
    permitted = True
    async def platform_call(*args, **kwargs):
        nonlocal permitted
        permitted = False
        return {'status': 'ok', 'data': {'message_id': 601}}
    monkeypatch.setattr(b, 'ONEBOT_REVERSE_WS_ENABLED', True)
    monkeypatch.setattr(b.ONEBOT_REVERSE_WS, 'call', platform_call)
    monkeypatch.setattr(b, 'archive_outbound_message', lambda *args: archived.append(args))
    async def run():
        async def deliver(g, r):
            response = await b.send_group_msg(GROUP, '已发但来源在途清除')
            return {'replied': True, '_text_receipt': {'message_id': str(response['data']['message_id']), 'text': '已发'}}
        state = text_sending.TextTurn(deliver, lambda: permitted)
        assert (await state.send({}, {}))['status'] == 'sent'
        assert text_sending.ARCHIVE_AVAILABLE.get() is None
    asyncio.run(run())
    assert archived == []


def test_escaped_unicode_text_arguments_fit_declared_schema():
    from qq_hermes_bridge import answer_agent, conversation_controller
    raw = json.dumps({'text': '字' * 10000, 'end_turn': True})
    assert len(raw) > 8000
    args = conversation_controller.parse_arguments(raw, max_chars=70000)
    assert answer_agent.valid_arguments(args, text_sending.schemas()[0])
    assert not answer_agent.valid_arguments({'text': 'a', 'end_turn': 1}, text_sending.schemas()[0])
    assert not answer_agent.valid_arguments({'text': '字' * 10001}, text_sending.schemas()[0])
    with pytest.raises(ValueError):
        conversation_controller.parse_arguments(raw)


def test_changed_addressee_does_not_inherit_quote_or_mention(monkeypatch):
    from test_conversation_controller import plan
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [submit(plan(reply_to='m1', mentions=['p1'])), send(addressee='', end_turn=True)])
    assert result['replied'] and len(sent) == 1
    assert all(segment['type'] not in {'reply', 'at'} for segment in sent[0])


def test_opt_out_real_at_allows_brief_reply_then_stops(monkeypatch):
    from test_conversation_controller import plan
    committed = []
    def setup(b):
        monkeypatch.setattr(b, 'speech_opt_out_active', lambda event: True)
        class ExitState:
            def clear(self, *args, **kwargs):
                pass
            def set(self, group, minutes, **kwargs):
                committed.append(minutes)
                return b.time.time() + minutes * 60
        monkeypatch.setattr(b, 'SPEECH_EXIT_STATE', ExitState())
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [submit(plan(opt_out_minutes=10)), send('好吧。'), turn('不应继续辩解。')], setup=setup)
    assert result['replied'] and bodies(sent) == ['好吧。']
    assert committed == [10] and len(seen) == 2


def test_context_standalone_send_finishes_by_default(monkeypatch):
    _, result, sent, seen, _, _ = scenario(monkeypatch, [send('单条带引用', reply_to='m1')], stage='context')
    assert result['replied'] and len(seen) == 1 and bodies(sent) == ['单条带引用']
    assert sent[0][0]['type'] == 'reply'


def test_context_explicit_continue(monkeypatch):
    _, _, sent, seen, _, _ = scenario(monkeypatch, [send('先说一句', end_turn=False), turn('再补一句')], stage='context')
    assert len(seen) == 2 and bodies(sent) == ['先说一句', '再补一句']
    assert '还可发 2 条' in str(seen[1][0])


def test_context_three_bubbles_one_round(monkeypatch):
    messages = [{'text': '回甲', 'reply_to': 'm1'}, {'text': '回乙'}, {'text': '补刀'}]
    bridge, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=[('send_text', {'messages': messages})])], stage='context')
    assert len(seen) == 1 and bodies(sent) == ['回甲', '回乙', '补刀']
    assert [message[0]['type'] for message in sent] == ['reply', 'text', 'text']
    assert [item['text'] for item in bridge.recent_messages_for_group(GROUP)
            if str(item.get('message_id')) in {'601', '602', '603'}] == bodies(sent)


@pytest.mark.parametrize('args', [
    {'messages': [{'text': str(index)} for index in range(4)]},
    {'messages': [{'text': '有效'}, {'text': '无效对象', 'reply_to': 'outside'}]},
    {'messages': [{'text': '重复'}, {'text': '重 复'}]},
    {'messages': [{'text': '有效'}, {'text': ''}]},
    {'messages': [{'text': '有效'}, {'text': '超' * 10001}]},
    {'text': '单条', 'messages': [{'text': '冲突'}]}, {},
])
def test_context_rejects_entire_invalid_batch(monkeypatch, args):
    _, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=[('send_text', args)]), turn('修复')], stage='context')
    assert len(seen) == 2 and bodies(sent) == ['修复']
    assert 'not_sent' in str(seen[1][0])


def test_context_recall_during_first_bubble(monkeypatch):
    captured = {}
    def transport(number):
        captured['intent']['_trigger_recalled'] = True
        return {'status': 'ok', 'data': {'message_id': 601}}
    _, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=[('send_text', {
        'messages': [{'text': '第一条'}, {'text': '不能发送'}]})])], stage='context',
        hook=lambda bridge, intent, number: captured.update(intent=intent), transport=transport)
    assert len(seen) == 1 and bodies(sent) == ['第一条']


@pytest.mark.parametrize('with_lookup', [False, True])
def test_partial_batch_reports_delivered_bubble_before_finishing(monkeypatch, with_lookup):
    calls = [('send_text', {'messages': [{'text': '第一条'}, {'text': '第二条'}]})]
    if with_lookup:
        calls.append(('calculate', {'expression': '7*8'}))
    _, result, sent, seen, traces, _ = scenario(monkeypatch, [turn(calls=calls), finish()],
        stage='context', transport=lambda number: {'status': 'ok', 'data': {'message_id': 601}}
        if number == 1 else {'status': 'failed', 'retcode': 100})
    assert result['text_messages_sent'] == 1 and bodies(sent) == ['第一条', '第二条']
    receipt = json.loads(next(msg['content'] for msg in seen[1][0] if msg.get('tool_call_id') == 'call_0'))
    assert receipt['status'] == 'partial_sent' and receipt['failed']['status'] == 'not_sent'
    assert receipt['sent_count'] == 1 and receipt['remaining_messages'] == 2
    assert [item['text'] for item in receipt['sent']] == ['第一条']
    assert not any(stage == 'tool_start' and data.get('tool') == 'calculate' for stage, data in traces)


def test_unknown_second_bubble_stops_and_preserves_tool_receipt(monkeypatch):
    def transport(number):
        if number == 2:
            raise OSError('lost acknowledgement')
        return {'status': 'ok', 'data': {'message_id': 601}}
    batch = turn(calls=[('send_text', {'messages': [{'text': '第一条'}, {'text': '第二条'}]})])
    _, result, sent, seen, traces, _ = scenario(monkeypatch, [batch], stage='context', transport=transport)
    assert result['delivery_unknown'] and len(seen) == 1 and len(sent) == 2
    receipt = next(json.loads(data['result']) for stage, data in traces if stage == 'tool_result')
    assert receipt['status'] == 'delivery_unknown'


def test_lookup_preface_reserves_last_slot_for_answer(monkeypatch):
    batch = turn(calls=[('send_text', {'messages': [{'text': '甲'}, {'text': '乙'}], 'end_turn': False})])
    lookup = turn('我算一下。', calls=[('calculate', {'expression': '7*8'})])
    _, _, sent, seen, _, _ = scenario(monkeypatch, [batch, lookup, turn('56。')], stage='context')
    assert bodies(sent) == ['甲', '乙', '56。']
    assert any(msg['role'] == 'tool' and '56' in msg['content'] for msg in seen[-1][0])


@pytest.mark.parametrize('texts,reason', [(['重复', '重 复'], 'text_duplicate'),
    (['我将保持沉默'], 'text_output_guard'), (['   '], 'text_invalid_body'),
    ([123], 'text_invalid_body'), (['字' * 10001], 'text_invalid_body')])
def test_rejected_bubble_reports_specific_repair(monkeypatch, texts, reason):
    batch = turn(calls=[('send_text', {'messages': [{'text': text} for text in texts]})])
    def setup(bridge):
        monkeypatch.setattr(bridge.model_output, 'naturalness_retry_instruction', lambda reason: '调用方的修复指引。')
    _, _, sent, seen, _, _ = scenario(monkeypatch, [batch, turn('改好了。')], stage='context', setup=setup)
    assert bodies(sent) == ['改好了。']
    receipt = json.loads(next(msg['content'] for msg in seen[1][0] if msg['role'] == 'tool'))
    assert receipt['reason'] == reason
    if reason == 'text_duplicate':
        assert 'finish_reply' in receipt['instruction']
    if reason == 'text_output_guard':
        assert '调用方的修复指引。' in receipt['instruction']


@pytest.mark.parametrize('lookup_first', [False, True])
def test_context_ack_and_lookup_share_round(monkeypatch, lookup_first):
    from dataclasses import replace
    events = []
    def setup(bridge):
        monkeypatch.setattr(bridge, 'WEB_SEARCH_CONFIG', replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
        async def execute(owner, name, args, timeout):
            events.append((name, args['query']))
            return '测试查询结果'
        monkeypatch.setattr(bridge.answer_tools.PublicResearch, 'execute', execute)
    def transport(number):
        events.append(('send', number))
        return {'status': 'ok', 'data': {'message_id': 600 + number}}
    calls = [('send_text', {'text': '等下我查查'}), ('web_search', {'query': '测试查询'})]
    if lookup_first:
        calls.reverse()
    _, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=calls), turn('查到了，结论如下。')],
        stage='context', setup=setup, transport=transport)
    assert len(seen) == 2 and bodies(sent) == ['等下我查查', '查到了，结论如下。']
    assert events == [('send', 1), ('web_search', '测试查询'), ('send', 2)]
    receipts = {item['tool_call_id']: item['content'] for item in seen[1][0] if item['role'] == 'tool'}
    assert 'sent' in receipts[f'call_{int(lookup_first)}']
    assert '测试查询结果' in receipts[f'call_{int(not lookup_first)}']


@pytest.mark.parametrize('other', [('draw', {'description': 'y'}), ('web_search', {'unknown': 'y'})])
def test_context_mixed_invalid_call_sends_nothing(monkeypatch, other):
    _, _, sent, seen, traces, _ = scenario(monkeypatch,
        [turn(calls=[('send_text', {'text': 'x'}), other]), turn('修复')], stage='context')
    assert len(seen) == 2 and bodies(sent) == ['修复']
    assert 'text_protocol' in str(seen[1][0])
    assert not any(name == 'tool_start' for name, _ in traces)


def test_context_remaining_allowance_is_checked_before_first_bubble(monkeypatch):
    batch = turn(calls=[('send_text', {'messages': [{'text': text} for text in ('甲', '乙', '丙')]})])
    _, _, sent, seen, _, _ = scenario(monkeypatch, [send('先说', end_turn=False), batch, finish()], stage='context')
    assert len(seen) == 3 and bodies(sent) == ['先说']
    assert 'text_protocol' in str(seen[-1][0])


def test_context_lookup_budget_is_checked_before_ack(monkeypatch):
    from dataclasses import replace
    def setup(bridge):
        budget = bridge.answer_budget.Budget
        monkeypatch.setattr(bridge.answer_budget, 'Budget', lambda deadline: budget(deadline, tools=1))
        monkeypatch.setattr(bridge, 'WEB_SEARCH_CONFIG', replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    calls = [('send_text', {'text': '我查查'}), ('web_search', {'query': '查询'})]
    _, _, sent, seen, _, _ = scenario(monkeypatch, [turn(calls=calls), turn('本轮不能查')], stage='context', setup=setup)
    assert len(seen) == 2 and bodies(sent) == ['本轮不能查']
    assert 'text_protocol' in str(seen[-1][0])


def test_context_native_request_allows_co_calls_and_full_escaped_batch(monkeypatch):
    import httpx
    from qq_hermes_bridge import model_client
    monkeypatch.setenv('BATCH_TEST_KEY', 'synthetic')
    bubbles = [{'text': char * 10000} for char in ('甲', '乙', '😀')]
    calls = [('send_text', {'messages': bubbles}), ('web_search', {'query': '测试'})]
    def respond(request):
        assert json.loads(request.content)['parallel_tool_calls'] is True
        return httpx.Response(200, json={'choices': [{'message': turn(calls=calls).message}]})
    result = asyncio.run(native_chat.complete([], text_sending.schemas(plan_optional=True),
        config=model_client.OpenAICompatibleTextConfig('https://example.invalid/v1', 'synthetic', 'BATCH_TEST_KEY', 2),
        transport=httpx.MockTransport(respond)))
    assert result.ok and len(result.message['tool_calls']) == 2


def test_context_first_send_skips_delta_and_followup_ignores_queued_at(monkeypatch):
    def hook(bridge, intent, number):
        if number == 1:
            bridge.remember_message(make_at_event(text='首轮旁人插话', message_id=901, user_id=222))
        elif number == 2:
            queued_ev = make_at_event(text='独立新艾特提问', message_id=902, user_id=333)
            bridge.remember_message(queued_ev)
            bridge._reply_queue_by_group.setdefault((GROUP, 'direct'), bridge.deque()).append(
                {'event': queued_ev, 'user_text': '独立新艾特提问', 'trigger': 'at', 'kind': 'direct'}
            )
            bridge.remember_message(make_at_event(text='跟原话题有关的补充', message_id=903, user_id=222))

    _, result, sent, seen, _, _ = scenario(
        monkeypatch,
        [send('首条直出', end_turn=False), send('准备补第二条'), send('结合补充后的第二条')],
        stage='context',
        hook=hook,
    )
    assert result['replied'] and bodies(sent) == ['首条直出', '结合补充后的第二条']
    assert len(seen) == 3
    assert 'context_updated' in str(seen[2][0])
    assert '跟原话题有关的补充' in str(seen[2][0])
    assert '独立新艾特提问' not in str(seen[2][0])


def test_context_multi_bubble_attaches_public_evidence_once(monkeypatch):
    from dataclasses import replace
    from test_public_evidence_followup import capsule

    def setup(bridge):
        monkeypatch.setattr(bridge, 'WEB_SEARCH_CONFIG', replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
        monkeypatch.setattr(
            bridge.answer_tools.PublicResearch,
            'outcome',
            lambda self: {'model_owned': True, 'status': 'ok', 'public_evidence': capsule()},
        )
        async def execute(owner, name, args, timeout):
            return '检索摘录'
        monkeypatch.setattr(bridge.answer_tools.PublicResearch, 'execute', execute)

    replies = [
        turn(calls=[('web_search', {'query': '测试'})]),
        turn(calls=[('send_text', {'messages': [{'text': '结论气泡'}, {'text': '补刀气泡'}]})]),
    ]
    bridge, result, sent, _, _, _ = scenario(monkeypatch, replies, stage='context', setup=setup)
    assert result['replied'] and bodies(sent) == ['结论气泡', '补刀气泡']
    saved = [m for m in bridge.recent_messages_for_group(GROUP) if str(m.get('message_id')) in {'601', '602'}]
    assert len(saved) == 2
    assert 'public_evidence' in saved[0] and 'public_evidence' not in saved[1]


def test_early_ending_sing_song_emits_tool_result(monkeypatch):
    def setup(bridge):
        monkeypatch.setattr(bridge, 'voice_output_active', lambda event: True)
        async def fake_action(event, name, args, *, targets, outputs, epoch, **kw):
            outputs.external.append(bridge.text_sending.ExternalReceipt('701', '[唱歌]'))
            return json.dumps({'status': 'sent', 'message_id': '701', 'end_turn': True})
        monkeypatch.setattr(bridge, 'execute_group_action_tool', fake_action)

    _, result, _, seen, traces, _ = scenario(
        monkeypatch,
        [turn(calls=[('sing_song', {'query': '测试曲'})])],
        stage='context',
        setup=setup,
    )
    assert result['replied'] and len(seen) == 1
    tool_events = [data for name, data in traces if name == 'tool_result' and data.get('tool') == 'sing_song']
    assert len(tool_events) == 1 and tool_events[0]['returned'] is True


def test_direct_text_reply_auto_quotes_when_intervening_group_message_arrived(monkeypatch):
    def add_msg(bridge, msg_id, uid, name, text):
        bridge.remember_message_item(GROUP, {
            'role': '群友', 'user_id': uid, 'name': name, 'text': text,
            'message_id': msg_id, 'timestamp': bridge.time.time(),
        })

    def setup_trigger(bridge):
        add_msg(bridge, '51', '20001', '群友A', '点首歌')

    _, result, sent, _, _, _ = scenario(
        monkeypatch, [turn('这首歌我不唱。')], enabled=False, stage='context', setup=setup_trigger)
    assert result['replied'] and sent == [[{'type': 'text', 'data': {'text': '这首歌我不唱。'}}]]

    def arrive_mid_turn(bridge, intent, round_num):
        if round_num == 1:
            add_msg(bridge, '52', '20002', '群友B', '唱乱世巨星')

    _, result, sent, _, _, _ = scenario(
        monkeypatch, [turn('这首歌我不唱。')], enabled=False, stage='context', setup=setup_trigger, hook=arrive_mid_turn)
    assert result['replied']
    assert sent == [[{'type': 'reply', 'data': {'id': '51'}}, {'type': 'text', 'data': {'text': '这首歌我不唱。'}}]]

    _, result, sent, _, _, _ = scenario(
        monkeypatch,
        [turn(calls=[('send_text', {'messages': [{'text': '先说结论。'}, {'text': '再补一句。'}], 'end_turn': True})])],
        stage='context',
        setup=setup_trigger,
        hook=arrive_mid_turn,
    )
    assert result['replied'] and len(sent) == 2
    assert sent[0] == [{'type': 'reply', 'data': {'id': '51'}}, {'type': 'text', 'data': {'text': '先说结论。'}}]
    assert sent[1] == [{'type': 'text', 'data': {'text': '再补一句。'}}]
