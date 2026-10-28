"""Round-state protocol comparison, entirely mocked."""
import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

from test_answer_agent import turn
from test_subagent import fixture, delegate, finish
from test_subagent_study import case, config

SPEC=spec_from_file_location('finish_study',Path(__file__).parents[1]/'scripts/evaluate-subagent-finish.py')
study=module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def test_round_state_changes_no_schema_budget_or_number_of_calls():
    import json
    manager,budget,seen,events,calls=fixture([
        turn(calls=[('read_url',{'url':'https://example.com/'})]),
        turn(calls=[('read_url',{'url':'https://example.com/'})]),finish(('t1:e1',))])
    result=json.loads(asyncio.run(delegate(manager,names=['read_url'])))
    assert result['status']=='completed' and len(seen)==3
    for index,(messages,schemas) in enumerate(seen):
        assert messages[-1]['content'].startswith(study.study.subagent.ROUND_MARKER)
        assert f'第 {index+1}/3 轮' in messages[-1]['content']
        if index==2:
            assert [s['function']['name'] for s in schemas]==['finish_task']
            assert '现在单独调用 finish_task' in messages[-1]['content']
    assert budget.snapshot()['model_attempts']==3
    assert budget.snapshot()['reserved_tokens']==0


def test_control_removes_only_host_round_messages():
    marker=study.study.subagent.ROUND_MARKER
    messages=[{'role':'system','content':'policy'}, {'role':'user','content':marker+'round'},
              {'role':'tool','content':marker+'quoted source'}, {'role':'user','content':'{"task":"x"}'}]
    before=deepcopy(messages)
    assert study.messages_for(messages,'legacy')==[messages[0],messages[2],messages[3]]
    assert study.messages_for(messages,'round_state')==before
    assert messages==before


@pytest.mark.parametrize('arm',study.ARMS)
def test_worker_only_comparison_counts_actual_calls(monkeypatch,arm):
    seen=[]
    async def complete(messages,schemas,**kwargs):
        seen.append(deepcopy(messages));return finish()
    monkeypatch.setattr(study.study.native_chat,'complete',complete)
    result=asyncio.run(study.run_task(case(),arm,'invented',config()))
    assert result['status']=='completed'
    assert result['ledger']['model_attempts']==1 and result['ledger']['tool_calls']==1
    assert len(seen)==1
    assert any(m.get('content','').startswith(study.study.subagent.ROUND_MARKER) for m in seen[0])==(arm=='round_state')


def test_frozen_order_and_paid_once_resume(monkeypatch,tmp_path):
    monkeypatch.setattr(study.study,'route',lambda:(object(),{'model':'mock'}))
    monkeypatch.setattr(study.study,'persona',lambda:'invented')
    monkeypatch.setattr(study,'sources',lambda:{'x':'frozen'})
    out=tmp_path/'run';study.freeze(out)
    manifest=study.validate(out)
    assert len(manifest['cases'])==48 and manifest['max_attempts']==288
    assert all(c['kind']!='chat' for c in manifest['cases'])
    for kind in ('investigation','analysis','reading'):
        ids=[c['id'] for c in manifest['cases'] if c['kind']==kind]
        assert sum(manifest['assignments'][i][0]=='legacy' for i in ids)==8
    ident=manifest['order'][0];arm=manifest['assignments'][ident][0]
    (out/'results'/f'{ident}-{arm}.started').write_text('possibly paid')
    calls=[]
    async def run_task(*args):calls.append(1);return {'status':'completed'}
    monkeypatch.setattr(study,'run_task',run_task)
    asyncio.run(study.run(out));asyncio.run(study.run(out))
    assert len(calls)==95
    assert study.study.read(out/'results'/f'{ident}-{arm}.json')['status']=='interrupted'
    monkeypatch.setattr(study,'sources',lambda:{'x':'changed'})
    with pytest.raises(ValueError,match='study_sources_changed'):study.validate(out)
