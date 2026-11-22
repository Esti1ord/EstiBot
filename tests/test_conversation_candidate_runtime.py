"""Candidate stages through the actual scoped queue; all model/send I/O mocked."""
import asyncio
import json
from copy import deepcopy

import pytest

from qq_hermes_bridge import conversation_candidate as candidate
from qq_hermes_bridge.conversation_expression import HANDOFF, LANGUAGE
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP
from test_answer_agent import turn


def scenario(monkeypatch, stage, *, verdict=True, recheck=True, unavailable='', outside=False, revoke=False, delta=False, dense=False):
    bridge=configure(monkeypatch)
    monkeypatch.setattr(bridge,'CONVERSATION_CANDIDATE_STAGE',stage)
    if dense:
        bridge.recent_messages_for_group(GROUP).extend(
            {'message_id':str(1000+i),'user_id':222,'name':'甲',
             'text':f'已有条件{i}：'+'虚构的背景条件。'*25} for i in range(100))
    monkeypatch.setattr(bridge,'DIRECT_REPLY_COMPRESSION_ENABLED',True)
    if outside:monkeypatch.setattr(bridge,'CONVERSATION_VIEW_TEST_GROUP_ID',GROUP+1)
    calls=[];sent=[];edited=[];events=[]
    plan_done=False;checks=0
    if delta:
        arrivals=iter(['新的虚构条件：改去北馆。'])
        monkeypatch.setattr(bridge.chat_arrivals.Reader,'collect',lambda *a,**k:next(arrivals))
    async def complete(messages,schemas,**kwargs):
        nonlocal plan_done,checks
        purpose=kwargs['config'].usage_purpose
        calls.append((purpose,deepcopy(messages)))
        if purpose=='speech_consistency_check':
            checks+=1
            if revoke:monkeypatch.setattr(bridge,'CONVERSATION_CANDIDATE_STAGE','')
            if unavailable=='check':raise RuntimeError('private provider diagnostic')
            ok=verdict if checks==1 else recheck
            return turn(json.dumps({'consistent':ok,'issues':[] if ok else ['未证实的断言']}))
        if purpose=='speech_consistency_repair':
            if unavailable=='repair':raise RuntimeError('private provider diagnostic')
            return turn('修正稿仍有问题。')
        direct_count=sum(p=='direct_reply_agent' for p,_ in calls)
        if not outside and (not plan_done or (delta and direct_count==3)):
            plan_done=True
            return turn(calls=[('choose_delivery',{'turn_plan':{'point':'只谈已有信息。',
                'focus_refs':['current'],'unresolved':[], 'action':'answer',
                'addressee':{'kind':'group','ref':''}}})])
        return turn('根据新条件的正文。' if delta and direct_count==4 else '虚构的完整正文。')
    async def edit(body,*args,**kwargs):edited.append(body);return '编辑后的正文。'
    async def send(group,message):sent.append(message);return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'compress_direct_reply',edit)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    monkeypatch.setattr(bridge,'trace_reply_event',lambda event,stage,**data:events.append((stage,data)))
    result=asyncio.run(bridge.process_direct_reply_intent(GROUP,{
        'event':make_at_event(message_id=51),'user_text':'Esti怎么看','trigger':'at'}))
    return result,calls,sent,edited,events


@pytest.mark.parametrize('stage',candidate.STAGES)
def test_each_stage_uses_one_loop_one_send_and_expected_editor_review(monkeypatch,stage):
    result,calls,sent,edited,events=scenario(monkeypatch,stage)
    assert result['replied'] and len(sent)==1
    assert bool(edited)==(not candidate.unedited(stage))
    assert sum(p=='speech_consistency_check' for p,_ in calls)==int(candidate.reviewed(stage))
    model=[m for p,m in calls if p=='direct_reply_agent']
    assert len(model)==2
    body='\n'.join(m.get('content','') for m in model[-1])
    assert (HANDOFF in body)==(stage!='participation')
    assert (LANGUAGE in body)==(stage not in ('participation','context'))
    assert 'submit_speech_intent' not in str(model)


def test_dense_history_enters_context_controller_and_sends_once(monkeypatch):
    result,calls,sent,_,events=scenario(monkeypatch,'context',dense=True)
    assert result['replied'] and len(sent)==1
    model=[m for p,m in calls if p=='direct_reply_agent']
    assert len(model)==2
    assert 0 < sum(len(m.get('content','')) for m in model[0]) < 100000
    assert all(f'#{i} ' in str(model[0]) for i in range(1, 100))
    assert HANDOFF in '\n'.join(m.get('content','') for m in model[-1])
    assert any(stage=='controller_plan' for stage,_ in events)


@pytest.mark.parametrize('unavailable',['','repair'])
def test_failed_candidate_repair_uses_distinct_minimal_ack(monkeypatch,unavailable):
    result,calls,sent,edited,events=scenario(monkeypatch,'release',verdict=False,recheck=False,unavailable=unavailable)
    assert result['replied'] and len(sent)==1 and not edited
    rendered=json.dumps(sent,ensure_ascii=False)
    assert '嗯，我在。' in rendered and '修正稿' not in rendered and '完整正文' not in rendered
    assert any(s=='conversation_release' and d['kind']=='minimal_ack' for s,d in events)


def test_unavailable_first_check_keeps_safe_body_but_not_a_fake_pass(monkeypatch):
    result,_,sent,_,events=scenario(monkeypatch,'release',unavailable='check')
    assert result['replied'] and '虚构的完整正文。' in json.dumps(sent,ensure_ascii=False)
    assert any(s=='conversation_release' and d['kind']=='unchecked_reply' for s,d in events)


def test_stage_change_during_check_cancels_real_at(monkeypatch):
    result,_,sent,_,_=scenario(monkeypatch,'release',revoke=True)
    assert not sent and not result['replied']


def test_final_delta_replans_then_checks_and_sends_only_new_body(monkeypatch):
    result,calls,sent,edited,events=scenario(monkeypatch,'continuity',delta=True)
    assert result['replied'] and len(sent)==1 and not edited
    assert [p for p,_ in calls]==['direct_reply_agent']*4+['speech_consistency_check']
    assert '根据新条件的正文。' in json.dumps(sent,ensure_ascii=False)
    assert '虚构的完整正文。' not in json.dumps(sent,ensure_ascii=False)


@pytest.mark.parametrize('stage',candidate.STAGES)
def test_candidate_stage_cannot_activate_outside_single_group(monkeypatch,stage):
    result,calls,sent,edited,_=scenario(monkeypatch,stage,outside=True)
    assert result['replied'] and len(sent)==1 and edited
    assert not any(p.startswith('speech_consistency') for p,_ in calls)
    assert HANDOFF not in '\n'.join(m.get('content','') for _,messages in calls for m in messages)


@pytest.mark.parametrize('value',['unknown',' release',None,1,True,[],{}])
def test_invalid_stage_never_activates_candidate(value):
    assert candidate.parse_stage(value)==''


def test_suppressed_send_still_records_wait_measurement_without_sending(monkeypatch):
    bridge=configure(monkeypatch)
    stats=[]
    monkeypatch.setattr(bridge,'emit_perf_stat',lambda name,**fields:stats.append((name,fields)))
    monkeypatch.setattr(bridge,'MIN_SECONDS_BETWEEN_REPLIES',0)
    before=bridge._last_reply_at_by_group.get(GROUP)
    async def forbidden(*args,**kwargs):pytest.fail('suppressed source must not send')
    monkeypatch.setattr(bridge,'send_group_msg',forbidden)
    data,suppressed=asyncio.run(bridge.send_group_msg_rate_limited(GROUP,'private body',
        before_send=lambda:'controller_source_changed'))
    assert suppressed and data=={'ok':True,'suppressed_reason':'controller_source_changed'}
    assert bridge._last_reply_at_by_group.get(GROUP)==before
    assert len(stats)==1 and 'rate_limit_wait_ms' in stats[0][1]
    assert stats[0][1]['ok'] is False
    assert stats[0][1]['suppressed_before_send'] is True
    assert stats[0][1]['suppressed_duplicate'] is False
    assert 'private body' not in str(stats)
