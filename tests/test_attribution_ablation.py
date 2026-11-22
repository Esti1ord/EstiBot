"""Protocol/isolation checks; fake responses are not attribution evidence."""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import attribution_ablation as ab, glm_chat_eval as ev, native_chat
from test_glm_chat_eval import config
from test_answer_agent import turn


def fixture(case_id='diagnostic_same_name_0'):
    suite=ev.load_suite(ab.FIXTURES)
    case=next(c for c in suite['cases'] if c['id']==case_id)
    return suite,case,ev.prepare(suite,case)


def test_fixture_pairs_only_change_request_author_and_never_expose_oracle():
    suite=ev.load_suite(ab.FIXTURES)
    assert len(suite['cases'])==16
    for split in ('diagnostic','holdout'):
        for kind in ('same_name','rename','quote','report'):
            a,b=[c for c in suite['cases'] if c['pair']==f'{split}_{kind}']
            assert a['history']==b['history'] and a['oracle']['target']!=b['oracle']['target']
            assert a['sender']!=b['sender']
            for c in (a,b):
                p=ev.prepare(suite,c)
                data=json.dumps(p.messages,ensure_ascii=False)
                assert '"oracle"' not in data and c['review_criteria'][0] not in data
                for row in c['history']:
                    assert row['text'] in [r['text'] for r in ab.Adapter('baseline',p).records]


@pytest.mark.parametrize('arm',ab.ARMS)
def test_projection_preserves_originals_and_only_changes_its_variable(arm):
    _,_,p=fixture();adapter=ab.Adapter(arm,p)
    before=deepcopy(p.messages);tools=deepcopy(p.tools)
    messages,schema=adapter.project(p.messages,p.tools)
    assert p.messages==before and p.tools==tools
    if arm in ('baseline','evidence_first'):assert messages==before and schema==tools
    if arm=='short_labels':
        reverse={v:k for k,v in adapter.aliases.items()}
        assert ab.mapped(messages,reverse)==before and ab.mapped(schema,reverse)==tools
    if arm=='native_names':
        assert [{k:v for k,v in m.items() if k!='name'} for m in messages]==before
        assert schema==tools
        rows=[m for m in messages if ab.history_record(m)]
        assert all(m['name']==adapter.aliases[ab.history_record(m)['author']] for m in rows)
        assert len({m['name'] for m in rows if ab.history_record(m)['name']=='青石'})==2
    if arm=='author_index':
        extra=[m for m in messages if m not in before]
        assert len(extra)==1 and [m for m in messages if m not in extra]==before
        index=json.loads(extra[0]['content'].split('：',1)[1])
        for author,ids in index['messages_by_author'].items():
            assert ids==[r['message'] for r in adapter.records if r['author']==author]


def test_short_labels_round_trip_tool_targets_and_do_not_rewrite_body():
    _,_,p=fixture();seen=[]
    async def complete(messages,tools,**kwargs):
        seen.append(messages)
        return turn(calls=[('choose_delivery',{'addressee':adapter.aliases[adapter.current_author]})])
    adapter=ab.Adapter('short_labels',p,complete=complete)
    result=asyncio.run(adapter(p.messages,p.tools,config=config(),allow_tools=True))
    args=json.loads(result.message['tool_calls'][0]['function']['arguments'])
    assert args['addressee']==adapter.current_author
    assert adapter.current_author not in json.dumps(seen)


@pytest.mark.parametrize('arm', ['evidence_first', 'clean_locator'])
@pytest.mark.parametrize('reply,valid', [('{"message_ids":["710"]}',True),
    ('{"message_ids":["foreign"]}',False),('{"message_ids":["710"],"answer":"invented"}',False),
    ('not json',False)])
def test_locator_selects_originals_only_and_charges_tokens_once(reply,valid,arm):
    _,_,p=fixture();calls=[]
    async def complete(messages,tools,**kwargs):
        calls.append(deepcopy(messages))
        if kwargs.get('json_output'):
            assert not tools and not kwargs['allow_tools']
            return native_chat.Turn(True,{'role':'assistant','content':reply},output_tokens=30)
        return native_chat.Turn(True,{'role':'assistant','content':'回答'},output_tokens=20)
    adapter=ab.Adapter(arm,p,complete=complete)
    async def run():
        one=await adapter(p.messages,p.tools,config=config(),allow_tools=True)
        two=await adapter(p.messages,p.tools,config=config(),allow_tools=True)
        return one,two
    one,two=asyncio.run(run())
    assert one.output_tokens==50 and two.output_tokens==20 and len(calls)==3
    assert adapter.selection_ok is valid
    assert adapter.selected==([next(r for r in adapter.records if r['message']=='710')] if valid else [])
    assert all(m in calls[1] for m in p.messages)
    assert 'invented' not in json.dumps(calls[1])


def test_pipeline_uses_all_original_tools_without_real_side_effects():
    suite,case,p=fixture()
    async def complete(messages,tools,**kwargs):
        return turn('K7P2。')
    for arm in ab.ARMS[:-1]:
        p=ev.prepare(suite,case);adapter=ab.Adapter(arm,p,complete=complete)
        row,_=asyncio.run(ev.evaluate(case,p,config(),complete=adapter))
        row.update(api_calls=adapter.calls,selection_ok=adapter.selection_ok)
        assert all(ab.attribution_checks(case,row).values())
        assert row['messages'][0]['delivery']['addressee_id']==case['sender']


def test_proxy_does_not_count_wrong_owner_leaks_or_timeouts_as_success():
    _,case,_=fixture()
    row={'reason':'','messages':[{'text':case['oracle']['target']}],'api_calls':[{'ok':True}],'selection_ok':None}
    assert all(ab.attribution_checks(case,row).values())
    for text in (case['oracle']['others'][0],case['oracle']['target']+' '+case['oracle']['others'][0],
                 case['oracle']['target']+' member_01'):
        assert not all(ab.attribution_checks(case,{**row,'messages':[{'text':text}]}).values())
    assert not all(ab.attribution_checks(case,{**row,'api_calls':[{'ok':False}]}).values())


def test_offline_cli_never_loads_environment_or_calls_provider(tmp_path,monkeypatch):
    def forbidden(*a,**kw):raise AssertionError('offline I/O')
    monkeypatch.setattr(ab.config_utils,'load_dotenv',forbidden)
    monkeypatch.setattr(ab.native_chat,'complete',forbidden)
    output=tmp_path/'run'
    asyncio.run(ab.main(['--output',str(output)]))
    m=json.loads((output/'manifest.json').read_text())
    assert m['planned']==80 and not m['live'] and m['qq_sends']==m['private_history_reads']==0
    assert json.loads((output/'results.json').read_text())==[]
    with pytest.raises(FileExistsError):asyncio.run(ab.main(['--output',str(output)]))


def test_native_transport_preserves_author_metadata(monkeypatch):
    import httpx
    monkeypatch.setenv('UNSET_TEST_KEY','invented')
    messages=[{'role':'user','name':'member_R4','content':'虚构留言'}]
    def handler(request):
        assert json.loads(request.content)['messages']==messages
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'收到'}}]})
    result=asyncio.run(native_chat.complete(messages,[],config=config(),transport=httpx.MockTransport(handler)))
    assert result.ok


@pytest.mark.parametrize('arm', ['evidence_first', 'clean_locator'])
def test_locator_failure_remains_recorded_and_does_not_hide_originals(arm):
    _,_,p=fixture();calls=[]
    async def complete(messages,tools,**kwargs):
        calls.append(deepcopy(messages))
        if kwargs.get('json_output'):
            return native_chat.Turn(False,reason='timeout')
        return turn('K7P2。')
    adapter=ab.Adapter(arm,p,complete=complete)
    result=asyncio.run(adapter(p.messages,p.tools,config=config(),allow_tools=True))
    assert result.ok and adapter.selection_ok is False
    assert adapter.calls[0]['reason']=='timeout' and adapter.calls[1]['ok']
    assert calls[1]==p.messages and adapter.selected==[]


def test_natural_summary_does_not_claim_semantic_pass_or_overwrite_review(tmp_path):
    suite=ev.load_suite();case=next(c for c in suite['cases'] if c['id']=='same_display_name')
    row={'run_id':'one','arm':'baseline','case':case['id'],'reason':'','seconds':1,'api_calls':[],
         'machine_pass':True,'attribution_checks':{'completed':True},'messages':[{'text':'虚构输出'}],
         'selected_messages':None}
    review=[{'run_id':'one','attribution':'fail','naturalness':2,'reviewer':'human','notes':'keep'}]
    for name,value in [('results.json',[row]),('suite.json',suite),('review.json',review),
                       ('manifest.json',{'arms':['baseline'],'runs_per_arm':1,'split':'natural'})]:
        ev.write_json(tmp_path/name,value)
    ab.summarize(tmp_path)
    assert '基础检查通过（非语义）' in (tmp_path/'summary.md').read_text()
    assert json.loads((tmp_path/'review.json').read_text())==review
