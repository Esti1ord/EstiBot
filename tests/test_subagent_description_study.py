"""Only the parent delegate description may vary; no production/schema mutation."""
import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

SPEC=spec_from_file_location('description_study',Path(__file__).parents[1]/'scripts/evaluate-subagent-description.py')
study=module_from_spec(SPEC);SPEC.loader.exec_module(study)


@pytest.mark.parametrize('arm',study.ARMS)
def test_only_description_changes_and_input_schemas_are_immutable(arm):
    original=deepcopy([*study.study.SCHEMAS,*study.study.subagent.TOOLS,study.study.subagent.FINISH])
    before=deepcopy(original)
    result=study.offered(original,arm)
    assert original==before and result is not original
    expected=deepcopy(before)
    if arm=='delegate':
        next(s for s in expected if s['function']['name']=='delegate_task')['function']['description']=study.DESCRIPTION
    assert result==expected
    assert [s['function']['parameters'] for s in result]==[s['function']['parameters'] for s in before]


def setup(monkeypatch,tmp_path):
    monkeypatch.setattr(study.study,'route',lambda:(object(),{'model':'mock'}))
    monkeypatch.setattr(study.study,'persona',lambda:'invented persona')
    monkeypatch.setattr(study,'sources',lambda:{'invented_source':'frozen'})
    out=tmp_path/'study';study.freeze(out)
    return out


def test_frozen_three_arm_schedule_balanced_and_presentation_independent(monkeypatch,tmp_path):
    out=setup(monkeypatch,tmp_path);m=study.validate(out)
    assert m['max_provider_attempts']==2376 and len(m['cases'])==72
    for kind in ('investigation','reading','analysis','chat'):
        ids=[c['id'] for c in m['cases'] if c['kind']==kind]
        for position in range(3):
            counts=[sum(m['assignments'][i]['execution'][position]==arm for i in ids) for arm in study.ARMS]
            assert max(counts)-min(counts)<=1
        assert sum(m['assignments'][i]['display'][0]=='direct' for i in ids)==len(ids)//2
    assert m['descriptions']['legacy']!=m['descriptions']['delegate']
    monkeypatch.setattr(study,'sources',lambda:{'invented_source':'changed'})
    with pytest.raises(ValueError,match='study_sources_changed'):study.validate(out)


def test_run_saves_each_arm_once_and_resume_never_repeats(monkeypatch,tmp_path):
    out=setup(monkeypatch,tmp_path);calls=[]
    async def mock_arm(case,arm,role,config,**kwargs):
        calls.append((case['id'],arm))
        return {'status':'speak','reply':'synthetic','reason':'','calls':[],'tasks':[],'delegated':False}
    monkeypatch.setattr(study.study,'run_arm',mock_arm)
    asyncio.run(study.run(out));assert len(calls)==216
    asyncio.run(study.run(out));assert len(calls)==216
    audit=study.study.read(out/'source-audit.json')
    assert audit['sources_match'] and not (out/'running.lock').exists()
    assert len(list((out/'results').glob('*.started')))==216


def test_interrupted_arm_and_parallel_process_lock(monkeypatch,tmp_path):
    out=setup(monkeypatch,tmp_path)
    (out/'running.lock').write_text('another process')
    with pytest.raises(FileExistsError):asyncio.run(study.run(out))
    (out/'running.lock').unlink()
    m=study.validate(out);ident=m['order'][0];arm=m['assignments'][ident]['execution'][0]
    (out/'results'/f'{ident}-{arm}.started').write_text('already paid or unknown')
    calls=[]
    async def mock_arm(*args,**kwargs):
        calls.append(1);return {'status':'speak','reply':'','tasks':[],'delegated':False}
    monkeypatch.setattr(study.study,'run_arm',mock_arm)
    asyncio.run(study.run(out))
    assert len(calls)==215
    assert study.study.read(out/'results'/f'{ident}-{arm}.json')['status']=='interrupted'


def test_requested_worker_probe_is_separate_from_autonomous_challenge():
    probes=study.probe.cases()
    assert len(probes)==4 and all(c['real_at'] for c in probes)
    originals=study.study.read(study.study.FIXTURE)['cases']
    assert not {c['current'] for c in probes}&{c['current'] for c in originals}
