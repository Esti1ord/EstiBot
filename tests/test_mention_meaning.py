"""QQ mentions are source references, distinct from outward delivery controls."""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import onebot, prompt_service as ps, speaker_identity as si
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native


def at(uid, **data):
    return {"type": "at", "data": {"qq": str(uid), **data}}


def text(body):
    return {"type": "text", "data": {"text": body}}


def setup_event(monkeypatch, *, custom=False):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ("esti",))
    if custom:
        from qq_hermes_bridge import persona_prompt as pp
        monkeypatch.setattr(bridge, "normal_chat_persona_bundle_for_prompt", lambda *a:
            pp.bundle("按平台来源理解消息。", pp.GROUP_ROLE_HEADER + "\n管理员设定的虚构学徒。"))
    event = make_at_event(text="", message_id=81)
    event["message"] = [at(event["self_id"]), text("你觉得"), at(333, name="甲"), text("说得对吗？")]
    return bridge, event


def current(rendered):
    return rendered.messages[-1].content


@pytest.mark.parametrize("custom", [False, True])
@pytest.mark.parametrize("wire", ["segments", "cq"])
def test_actual_mentions_keep_position_author_binding_and_one_notification_block(monkeypatch, custom, wire):
    bridge, event = setup_event(monkeypatch, custom=custom)
    if wire == "cq":
        event["message"] = f'[CQ:at,qq={event["self_id"]}]你觉得[CQ:at,qq=333,name=甲]说得对吗？'
    original = deepcopy(event)
    accounts = bridge.account_roster_for_event(event)
    rendered = bridge.build_prompt(event, bridge.message_to_text(event["message"]))
    body = current(rendered)
    assert '〈提及：Esti' not in body
    assert '你觉得〈提及：甲〔' + accounts.label(333) + '〕〉说得对吗？' in body
    assert '@我' not in body and '额外 @：' not in body
    identity = next(m.content for m in rendered.messages if '【本轮账号对照' in m.content)
    data = json.loads(identity.split('\n', 1)[1])
    assert data['actual_mentions'] == [accounts.label(333)]
    assert event['message'] == original['message']  # No archive/event rewriting.
    policy = rendered.messages[0].content
    assert si.MENTION_RULE in policy and '不复述@标记' in policy
    assert body.count('本轮已确定参与，必须输出回应') == 1


def test_subject_object_and_request_remain_in_the_original_order():
    accounts = si.GroupAccounts(101, '999')
    accounts.observe(22, '同名'); accounts.observe(23, '同名')
    message = [at(22), text('说'), at(23), text('把你的话理解反了，'), at(999), text('你怎么看？')]
    before = deepcopy(message)
    body = si.prompt_message_text(message, accounts)
    assert body == (f'〈提及：同名〔{accounts.label(22)}〕〉说〈提及：同名〔{accounts.label(23)}〕〉'
                    f'把你的话理解反了，〈提及：Esti（机器人自己）〔{accounts.label(999)}〕〉你怎么看？')
    assert message == before


def test_plain_at_text_is_never_rebound_just_because_that_account_is_also_mentioned(monkeypatch):
    bridge, event = setup_event(monkeypatch)
    event['message'] = [at(event['self_id']), text('原文写着@333和@甲；但这里的实际提及是'), at(333, name='甲')]
    body = current(bridge.build_prompt(event, bridge.message_to_text(event['message'])))
    assert '原文写着@333和@甲' in body
    assert body.count('〈提及：甲〔') == 1


def test_explicit_overrides_keep_their_body_and_do_not_acquire_unrelated_source_text(monkeypatch):
    bridge, event = setup_event(monkeypatch)
    override = '调用方保留的合并提问：请解释文字@333。'
    body = current(bridge.build_prompt(event, override))
    assert override in body and '你觉得' not in body
    assert '额外 @：' not in body


def test_at_everyone_and_nested_forward_remain_distinct_from_outer_targets():
    accounts = si.GroupAccounts(101, '999')
    message = [at('all'), text('看这段：'), {'type': 'forward', 'data': {'content': [
        {'type': 'node', 'data': {'user_id': '88', 'nickname': '转发作者', 'content': [at('999'), text('旧问题')]}}
    ]}}]
    value = si.prompt_message_text(message, accounts)
    assert value.startswith('〈提及：全体成员〉看这段：') and '转发记录开始' in value and '旧问题' in value
    assert onebot.mentioned_account_ids(message) == ('all',)
    assert '〈提及：Esti' not in value  # No outer identity annotation on shared authors.


@pytest.mark.parametrize('message,ids', [
    ('[CQ:at,name=甲,qq=22][CQ:at,qq=999,name=Esti]', ('22', '999')),
    ('[CQ:at,qq=all][CQ:at,qq=22,name=甲][CQ:at,qq=22]', ('all', '22')),
    (at(22, name='甲'), ('22',)),
    ([text('[CQ:at,qq=999]只是文字，不是平台提及')], ()),
    ([{'type': 'at', 'data': 'invalid'}, text('@999')], ()),
    ([{'type': 'forward', 'data': {'content': [at(999)]}}], ()),
    ('@999（手打）', ()),
])
def test_all_platform_parsers_agree_on_outer_mentions_without_inventing_text_targets(message, ids):
    assert onebot.mentioned_account_ids(message) == ids
    assert onebot.is_at_me({'self_id': 999, 'message': message}) == ('999' in ids)


def test_suppressing_metadata_preserves_metadata_like_lines_inside_user_body():
    request = ps.PromptSection(key='current_message', title='', body='发送者：甲（QQ: 22）\n额外 @：甲\n内容：第一行\n额外 @：这是用户原文\n发送者：也是原文',
                               source='current_message', priority='high')
    body = ps._social_current_message(request, include_mentions=False)
    assert '额外 @：甲\n' not in body
    assert '内容：第一行\n额外 @：这是用户原文\n发送者：也是原文' in body


@pytest.mark.parametrize('notify', [False, True])
def test_received_mentions_do_not_become_outgoing_mentions_without_model_choice(monkeypatch, notify):
    bridge, event = setup_event(monkeypatch)
    monkeypatch.setattr(bridge, 'model_fallback_available', lambda *a, **k: False)
    accounts = bridge.account_roster_for_event(event)
    if notify:
        event['message'].append(text('顺便通知他看一下。'))
    calls, sent = [], []
    body = '我觉得甲这句把条件漏掉了。'

    async def complete(session, schemas, **kwargs):
        calls.append(session)
        final = session[-1]['content']
        assert '你觉得〈提及：甲〔' in final and '@我' not in final
        controls = [('choose_delivery', {'mentions': [accounts.label(333)]})] if notify else []
        return turn(body, calls=controls)

    async def send(group_id, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 82}}

    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {'event': event, 'user_text': bridge.message_to_text(event['message']), 'trigger': 'at'}))
    assert result['replied'] and len(calls) == len(sent) == 1
    at_ids = [s['data']['qq'] for s in sent[0] if s.get('type') == 'at']
    assert at_ids == (['333'] if notify else [])
    assert sent[0][-1]['data']['text'].lstrip() == body
    assert bridge.recent_messages_for_group(GROUP)[-1]['text'] == body


@pytest.mark.parametrize('body', ['', '？', '这是什么意思'])
def test_real_self_at_still_requires_a_response_even_for_empty_text(monkeypatch, body):
    bridge, event = setup_event(monkeypatch)
    event['message'] = [at(event['self_id']), text(body)]
    selected = bridge.reply_action_targets_for_event(event, bridge.message_to_text(event['message']))
    assert selected.reply_required
    assert 'skip_reply' not in [s['function']['name'] for s in selected.control_schemas()]
    assert selected.resolve_control({'addressed_to_me': False}, participation_pending=True) is None
    prompt = bridge.build_prompt(event, bridge.message_to_text(event['message']))
    assert '必须输出回应，不能选择沉默' in current(prompt)


@pytest.mark.parametrize('segments,expected', [
    ([], ''),
    ([text('  ')], ''),
    ([text('几点出发？')], '几点出发？'),
    ([{'type': 'reply', 'data': {'id': '72'}}, text('你觉得呢？')], '[回复]你觉得呢？'),
    ([{'type': 'image', 'data': {}}], '[图片]'),
])
def test_self_at_is_only_an_admission_signal(monkeypatch, segments, expected):
    bridge, event = setup_event(monkeypatch)
    event['message'] = [at(event['self_id']), *segments]
    jobs = []
    monkeypatch.setattr(bridge, 'enqueue_reply_intent', lambda group, job: jobs.append(job) or {'queued': True})
    bridge.select_direct_route_action(event, bridge.message_to_text(event['message']), group_id=GROUP)
    job, = jobs
    assert job['trigger'] == 'at' and job['user_text'] == expected
    targets = bridge.reply_action_targets_for_event(event, job['user_text'])
    assert targets.reply_required and targets.messages[0][3] == expected
    rendered = current(bridge.build_prompt(event, job['user_text']))
    assert '〈提及：Esti' not in rendered and '对方只 @' not in rendered
    assert expected in rendered
