"""Synthetic primary congestion at the actual routing/ledger boundaries."""
import asyncio
from dataclasses import replace

import pytest

from qq_hermes_bridge import model_congestion, native_chat
from test_answer_agent import turn
from test_three_model_fallback import configure, GROUP
from test_direct_reply_inflight import make_at_event


def setup(monkeypatch):
    b = configure(monkeypatch)
    now = [100.]
    gate = model_congestion.Gate(enabled=True, clock=lambda: now[0])
    monkeypatch.setattr(b, 'PRIMARY_CHAT_CONGESTION', gate)
    monkeypatch.setattr(b, 'DIRECT_PRIMARY_TIMEOUT_SECONDS', 15)
    return b, gate, now


def occupy(g):
    return [g.acquire()[0],g.acquire()[0]]


def test_native_skips_without_spending_ledger_and_preserves_tools(monkeypatch):
    b, gate, _ = setup(monkeypatch)
    leases=occupy(gate)
    monkeypatch.setattr(b,'subagent_active',lambda e:True)
    monkeypatch.setattr(b,'WEB_SEARCH_CONFIG',replace(b.WEB_SEARCH_CONFIG,enabled=True))
    ledgers=[];real=b.answer_budget.Budget
    def make_budget(*a,**kw):
        budget=real(*a,**kw);ledgers.append(budget);return budget
    monkeypatch.setattr(b.answer_budget,'Budget',make_budget)
    responses=iter([turn(calls=[('web_search',{'query':'invented'})]),turn('查到的内容是这样。')]);seen=[]
    async def complete(messages,tools,**kw):seen.append((kw['config'].model,list(messages)));return next(responses)
    async def execute(*a,**kw):return 'synthetic observation'
    monkeypatch.setattr(b.native_chat,'complete',complete)
    monkeypatch.setattr(b.answer_tools.PublicResearch,'execute',execute)
    result,_=asyncio.run(b.generate_direct_agent_reply('test',GROUP,make_at_event(text='test'),{},'test'))
    assert result['ok'] and result['_answer_model_phase']=='fallback'
    assert [m for m,_ in seen]==['second','second']
    assert any(m.get('content')=='synthetic observation' for m in seen[1][1])
    assert ledgers[0].snapshot()['model_attempts']==2
    assert gate.status()['skipped']==1
    for lease in leases:gate.finish(lease,failed=None)


def test_two_native_timeouts_cooldown_and_recovery(monkeypatch):
    b,gate,now=setup(monkeypatch);seen=[];fails=[True]
    async def complete(*a,**kw):
        model=kw['config'].model;seen.append(model)
        return native_chat.Turn(False,reason='timeout') if model=='first' and fails[0] else turn('好呀。')
    monkeypatch.setattr(b.native_chat,'complete',complete)
    async def run():
        for _ in range(3):
            result,_=await b.generate_direct_agent_reply('test',GROUP,make_at_event(text='test'),{},'test')
            assert result['ok']
        assert seen==['first','second','first','second','second']
        now[0]+=30;fails[0]=False
        result,_=await b.generate_direct_agent_reply('test',GROUP,make_at_event(text='test'),{},'test')
        assert result['ok'] and result['_answer_model_phase']=='primary'
    asyncio.run(run())
    assert seen[-1]=='first' and gate.status()['cooldown_remaining_seconds']==0
    assert gate.status()['active']==0


def test_native_cancel_releases_slot_without_recording_failure(monkeypatch):
    b,gate,_=setup(monkeypatch)
    async def cancel(*a,**kw):raise asyncio.CancelledError
    monkeypatch.setattr(b.native_chat,'complete',cancel)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(b.generate_direct_agent_reply('test',GROUP,make_at_event(text='test'),{},'test'))
    assert gate.status()['active']==0 and gate.status()['consecutive_failures']==0


def test_sync_skip_spends_only_fallback_attempt(monkeypatch):
    b,gate,_=setup(monkeypatch);leases=occupy(gate);seen=[]
    def complete(prompt,**kw):seen.append(kw['model']);return {'ok':True,'text':'好呀。'}
    monkeypatch.setattr(b.model_client,'run_openai_compatible_chat_completion',complete)
    token=b._direct_provider_attempts_remaining.set(3)
    try:
        result=b._generate_direct_text_result('test',GROUP)
        assert result['ok'] and seen==['second']
        assert b._direct_provider_attempts_remaining.get()==2
    finally:b._direct_provider_attempts_remaining.reset(token)
    for lease in leases:gate.finish(lease,failed=None)


def test_scope_no_backup_and_background_bypass(monkeypatch):
    b,gate,_=setup(monkeypatch);primary=b.primary_text_http_config_for_group(GROUP)
    assert b.primary_chat_gate(primary,'direct_reply') is gate
    assert b.primary_chat_gate(primary,'subagent') is gate
    assert b.primary_chat_gate(primary,'context_summary') is None
    assert b.primary_chat_gate(primary,'draw_prompt') is None
    assert b.primary_chat_gate(b.fallback_text_http_config(),'direct_reply') is None
    monkeypatch.setattr(b,'MODEL_FALLBACK_ENABLED',False)
    assert b.primary_chat_gate(primary,'direct_reply') is None


def test_optional_editor_keeps_accepted_draft_when_busy(monkeypatch):
    b,gate,_=setup(monkeypatch);leases=occupy(gate)
    monkeypatch.setattr(b,'DIRECT_REPLY_COMPRESSION_ENABLED',True)
    async def forbidden(*a,**kw):pytest.fail('busy primary editor should not send HTTP')
    monkeypatch.setattr(b.native_chat,'complete',forbidden)
    counters=[]
    monkeypatch.setattr(b,'increment_runtime_counter',lambda name,*a:counters.append(name))
    draft='可以先检查一下配置。'
    result=asyncio.run(b.compress_direct_reply(draft,'test',prompt='test',group_id=GROUP))
    assert result==draft and 'model_calls' not in counters
    for lease in leases:gate.finish(lease,failed=None)


def test_unused_ledger_reservation_releases_admission(monkeypatch):
    b,gate,_=setup(monkeypatch)
    monkeypatch.setattr(b,'subagent_active',lambda e:True)
    monkeypatch.setattr(b.answer_budget.Budget,'reserve',lambda *a,**kw:None)
    async def forbidden(*a,**kw):pytest.fail('exhausted ledger cannot call provider')
    monkeypatch.setattr(b.native_chat,'complete',forbidden)
    result,_=asyncio.run(b.generate_direct_agent_reply('test',GROUP,make_at_event(text='test'),{},'test'))
    assert result['generation_failed']
    assert gate.status()['active']==0 and gate.status()['consecutive_failures']==0
