"""Behavioral history retrieval tests with invented temporary archives only."""
from datetime import datetime
import json
import os
import sqlite3

import pytest

from qq_hermes_bridge import answer_agent, answer_tools, chat_archive, history_query, memory_tools, speaker_identity


NOW = datetime.fromisoformat('2026-10-14T12:00:00+08:00').timestamp()


def setup(tmp_path, group=101):
    config = chat_archive.config_from_values('true', 'jsonl', str(tmp_path / 'archive'), '12000')
    archive = chat_archive.ChatArchive(config, now_fn=lambda: datetime.fromtimestamp(NOW, history_query.LOCAL_ZONE))
    keyer = lambda gid, ns, val: speaker_identity.opaque_key(b'invented-history-secret', gid, ns, val)
    tool = memory_tools.MemoryTools(config, group, keyer=keyer, now=NOW, bot_id='999')
    return archive, keyer, tool


def add(archive, text='历史测试', *, mid=1, user=22, name='甲', when=NOW-60, group=101, segments=None):
    event = {'group_id':group,'user_id':user,'self_id':999,'message_id':mid,'time':when,
             'sender':{'nickname':name},'message':segments if segments is not None else text}
    assert archive.archive_inbound(event,bot_id=999)=='stored'
    return event


def run(tool, action='search_history', **args):
    return json.loads(tool.execute({'action':action,**args}))


def test_unremembered_messages_are_searchable_without_creating_memory_database(tmp_path):
    archive, _, tool = setup(tmp_path)
    add(archive,'未进入事件记忆的采购约定')
    result=run(tool,query='采购 约定')
    assert len(result['results'])==1
    assert '未进入事件记忆' in result['results'][0]['text']
    assert result['coverage']['timezone'].startswith('Asia/Shanghai')
    assert not (tmp_path/'groups').exists()


def test_generated_image_prompt_search_keeps_mentions_and_deletion(tmp_path):
    archive, _, tool = setup(tmp_path)
    message = [{'type': 'at', 'data': {'qq': '22'}},
               {'type': 'image', 'data': {'file': 'base64://inventedpixels'}}]
    assert archive.archive_outbound(101, 999, message, {'message_id': 5},
                                    image_prompt='一只蓝色小猫，柔光') == 'stored'
    result = run(tool, query='蓝色小猫', mention='22', direction='outbound')
    assert len(result['results']) == 1
    assert '绘图提示词' in result['results'][0]['text']
    assert result['results'][0]['author'] == 'Esti（机器人自己）'
    for path in (tmp_path/'archive').rglob('*'):
        if path.is_file():
            assert b'base64' not in path.read_bytes() and b'inventedpixels' not in path.read_bytes()
    # Existing source deletion must remove both the description and its index row.
    for path in (tmp_path/'archive').rglob('*.jsonl'):
        path.unlink()
    assert not run(tool, query='蓝色小猫')['results']


def test_beijing_dates_cross_utc_midnight_and_exact_time(tmp_path):
    archive,_,tool=setup(tmp_path)
    early=datetime.fromisoformat('2026-10-14T00:15:00+08:00').timestamp()
    add(archive,'凌晨记录',when=early)
    add(archive,'前一天记录',mid=2,when=early-3600)
    result=run(tool,after='2026-10-14',before='2026-10-14')
    assert [r['text'] for r in result['results']]==['凌晨记录']
    assert run(tool,after='2026-10-14T00:00:00',before='2026-10-14T00:10:00')['results']==[]
    assert len(run(tool,after='2026-10-13T16:00:00Z',before='2026-10-13T16:30:00Z')['results'])==1


def test_accounts_renames_names_mentions_and_self_are_distinct(tmp_path):
    archive,keyer,tool=setup(tmp_path)
    add(archive,'同账号旧名',name='旧名',when=NOW-120)
    add(archive,'同账号新名',mid=2,name='新名')
    add(archive,'号码22只是正文',mid=3,user=33,name='新名')
    add(archive,mid=4,user=33,segments=[{'type':'at','data':{'qq':'999'}},{'type':'text','data':{'text':'叫机器人'}}])
    assert len(run(tool,speaker='22')['results'])==2
    label=keyer(101,'speaker','22')
    from qq_hermes_bridge.speaker_identity import account_label
    assert len(run(tool,speaker=account_label(label))['results'])==2
    assert len(run(tool,speaker='新名')['results'])==2
    assert len(run(tool,mention='999')['results'])==1
    assert archive.archive_outbound(101,999,'机器人自己的回复',{'message_id':5})=='stored'
    result=run(tool,speaker='999',direction='outbound')
    assert result['results'][0]['author']=='Esti（机器人自己）'
    assert run(tool,speaker='999',direction='inbound')['results']==[]


@pytest.mark.parametrize('query,expected',[
    ('键盘 采购',1),('键盘 AND 采购',1),('鼠标 OR 键盘',1),
    ('键盘 -采购',0),('"new keyboard"',1),('"new mouse"',0),
    ("' OR 1=1 --",0),('',1),
])
def test_literal_boolean_phrases_and_sql_parameters(tmp_path,query,expected):
    archive,_,tool=setup(tmp_path)
    add(archive,'键盘采购 new keyboard')
    # Unbalanced quote is an invalid query, not SQL to be executed.
    if query.startswith("' OR"):
        assert '参数无效' in tool.execute({'action':'search_history','query':query})
    else:
        assert len(run(tool,query=query)['results'])==expected


def test_literal_windows_paths_and_quoted_operator_words(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,r'路径 C:\Users\demo，以及字面词 OR')
    assert len(run(tool,query=r'C:\Users\demo')['results'])==1
    assert len(run(tool,query='"OR"')['results'])==1
    assert run(tool,query='"AND"')['results']==[]


def test_pagination_combined_conditions_and_old_keyword_match(tmp_path):
    archive,_,tool=setup(tmp_path)
    for i in range(35):
        add(archive,f'项目采购第{i}条',mid=i+1,when=NOW-500+i,user=22 if i%2==0 else 33)
    add(archive,'遥远的唯一匹配',mid=99,when=NOW-300*86400)
    result=run(tool,speaker='22',query='采购',limit=4,order='oldest')
    rows=result['results']
    while result['next_cursor']:
        result=run(tool,cursor=result['next_cursor'])
        rows.extend(result['results'])
    assert len(rows)==18 and len({r['message'] for r in rows})==18
    assert [r['text'] for r in rows][:2]==['项目采购第0条','项目采购第2条']
    assert len(run(tool,query='唯一匹配')['results'])==1
    first=run(tool,limit=1)
    assert '参数无效' in tool.execute({'action':'search_history','cursor':first['next_cursor'],'speaker':'other'})


def test_long_body_survives_short_original_and_can_be_read_in_pages(tmp_path):
    archive,_,tool=setup(tmp_path)
    text='前面的讨论。'*6000+'最终更正为北门'
    add(archive,text)
    original=next(archive.config.root.glob('101/*/*.jsonl'))
    assert len(json.loads(original.read_text())['text'])==12000
    result=run(tool,query='最终更正')
    assert '北门' in result['results'][0]['text']
    message=result['results'][0]['message']
    chunks=[];offset=0
    while True:
        page=run(tool,'query_history',message=message,offset=offset)
        chunks.append(page['result']['text'])
        if page['next_offset'] is None:break
        offset=page['next_offset']
    assert ''.join(chunks)==text and page['result']['complete']


def test_read_context_and_reply_chain_preserve_later_correction(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'先去东门',mid=1,when=NOW-120)
    add(archive,mid=2,when=NOW-100,user=33,segments=[{'type':'reply','data':{'id':'1'}},{'type':'text','data':{'text':'更正为北门'}}])
    add(archive,'无关话题',mid=3,when=NOW-80)
    anchor=run(tool,query='东门')['results'][0]['message']
    context=run(tool,'query_history',mode='context',message=anchor,before_count=0,after_count=2)
    assert len(context['results'])==3 and '北门' in context['results'][1]['text']
    replies=run(tool,'query_history',mode='replies',message=anchor)
    assert len(replies['results'])==1 and '北门' in replies['results'][0]['text']
    assert len(run(tool,reply_to=anchor)['results'])==1
    assert run(tool,'query_history',message='1')['result']['text']=='先去东门'


def test_forward_author_and_sharer_are_separate_and_link_type_search(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,segments=[{'type':'forward','data':{'content':[
        {'type':'node','data':{'user_id':44,'nickname':'转发作者','time':NOW-86400,'content':'原作者说北门'}}]}}])
    assert len(run(tool,scope='shared',forward_speaker='44',speaker='22')['results'])==1
    assert run(tool,speaker='44')['results']==[]
    assert run(tool,forward_speaker='22')['results']==[]
    ref=run(tool,forward_speaker='转发作者')['results'][0]['message']
    result=run(tool,'query_history',message=ref)['result']
    assert result['forward_authors'][0]['name']=='转发作者'
    assert '分享者' in result['source']
    add(archive,mid=2,segments=[{'type':'share','data':{'url':'https://example.com/reference','title':'历史资料'}}])
    assert len(run(tool,query='example.com',message_type='share')['results'])==1


def test_source_removal_replacement_and_index_rebuild(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'要被移除的原话')
    result=run(tool,query='移除');ref=result['results'][0]['message']
    path=next(archive.config.root.glob('101/*/*.jsonl'))
    path.unlink()
    assert run(tool)['results']==[]
    assert '不可读' in run(tool,'query_history',message=ref)['status']
    add(archive,'重新收到的另一条',mid=2)
    assert len(run(tool)['results'])==1
    index=tool._history.index.path
    index.unlink()
    assert len(run(tool)['results'])==1
    assert index.stat().st_mode&0o777==0o600


def test_index_updates_incrementally_and_duplicate_transport_is_one_message(tmp_path):
    archive,_,tool=setup(tmp_path)
    event=add(archive,'第一条')
    assert archive.archive_inbound(event,bot_id=999)=='skipped'
    assert chat_archive.ChatArchive(archive.config).archive_inbound(event,bot_id=999)=='skipped'
    assert len(run(tool)['results'])==1
    assert tool._history.index.bytes_read>0
    run(tool)
    assert tool._history.index.bytes_read==0
    add(archive,'第二条',mid=2)
    assert len(run(tool)['results'])==2


def test_forward_query_and_author_must_match_same_node(tmp_path):
    archive,_,tool=setup(tmp_path)
    nodes=[{'type':'node','data':{'user_id':44,'nickname':'甲','content':'确认北门'}},
           {'type':'node','data':{'user_id':55,'nickname':'乙','content':'确认南门'}}]
    add(archive,segments=[{'type':'forward','data':{'content':nodes}}])
    assert run(tool,query='北门',forward_speaker='55')['results']==[]
    assert len(run(tool,query='南门',forward_speaker='55')['results'])==1


def test_fetched_forward_metadata_and_local_find(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive, mid=88)
    add(archive,segments=[{'type':'reply','data':{'id':'88'}}, {'type':'at','data':{'qq':'67'}},
                          {'type':'forward','data':{'id':'remote'}}])
    expanded=[{'type':'forward','data':{'id':'remote','content':[
        {'type':'node','data':{'user_id':44,'nickname':'原作者','content':'旧讨论。'*5000+'最终北门'}}]}}]
    from qq_hermes_bridge import message_content
    text,complete=message_content.render_inline(expanded,max_chars=200000)
    assert archive.enrich_shared(101,'1',text,complete,message=expanded)=='stored'
    ref=run(tool,forward_speaker='44',reply_to='88',mention='67',query='北门')['results'][0]['message']
    result=run(tool,'query_history',message=ref,find='最终北门')
    assert result['offset']>12000 and '最终北门' in result['result']['text']
    assert result['result']['forward_authors'][0]['name']=='原作者'


def test_large_context_keeps_anchor_and_has_continuation(tmp_path):
    archive,_,tool=setup(tmp_path)
    for i in range(61):add(archive,('聊天正文。'*300)+f'消息{i}',mid=i+1,when=NOW-1000+i)
    result=run(tool,'query_history',mode='context',message='31',before_count=30,after_count=30)
    assert result['partial'] and result['continuation']
    assert any(r['message']==result['anchor'] for r in result['results'])


def test_embedded_cq_relationships_are_retained(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'父消息')
    add(archive,mid=2,segments=[{'type':'text','data':{'text':'[CQ:reply,id=1][CQ:at,qq=999]嵌入的回复'}}])
    assert len(run(tool,mention='999',reply_to='1')['results'])==1


def test_same_second_order_uses_received_source_position_not_handle_hash(tmp_path):
    archive,_,tool=setup(tmp_path)
    for i in range(8):add(archive,f'同一秒第{i}条',mid=i+1,when=NOW-60)
    result=run(tool,order='oldest',limit=3)
    rows=result['results']
    while result['next_cursor']:
        result=run(tool,cursor=result['next_cursor']);rows.extend(result['results'])
    assert [r['text'] for r in rows]==[f'同一秒第{i}条' for i in range(8)]
    result=run(tool,'query_history',mode='context',message='4',before_count=1,after_count=1)
    assert [r['text'] for r in result['results']]==['同一秒第2条','同一秒第3条','同一秒第4条']


def test_recall_invalidates_read_context_and_replies_even_in_warm_session(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'撤回这条')
    ref=run(tool)['results'][0]['message']
    assert archive.revoke_shared(101,'1')=='stored'
    assert run(tool)['results']==[]
    for mode in ('read','context','replies'):
        assert '不可读' in run(tool,'query_history',mode=mode,message=ref)['status']
    overlay=archive.config.root/'101'/'shared-recalled.jsonl'
    overlay.write_text('broken\n')
    assert '暂不可读' in tool.execute({'action':'search_history'})


def test_partial_recall_overlay_resumes_before_daily_rows(tmp_path, monkeypatch):
    archive, _, tool = setup(tmp_path)
    add(archive, mid=1)
    index = history_query.HistoryIndex(archive.config, 101)
    index.update()
    for mid in ('1', '2'):
        assert archive.revoke_shared(101, mid) == 'stored'
    add(archive, mid=2)
    inserted = []
    insert = index._insert

    def exhaust_budget(connection, path, raw, position):
        inserted.append(path.name)
        insert(connection, path, raw, position)
        index.bytes_read = 64 * 1024 * 1024

    monkeypatch.setattr(index, '_insert', exhaust_budget)
    assert index.connect_synced() is None
    assert inserted == ['shared-recalled.jsonl']
    connection = index.connect_synced()
    try:
        assert index.partial and inserted == ['shared-recalled.jsonl'] * 2
        assert not connection.execute(history_query.HistoryTools._select()).fetchall()
    finally:
        connection.close()


def test_partial_last_line_resumes_after_completed_append(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'完整的第一条')
    run(tool)
    path=next(archive.config.root.glob('101/*/*.jsonl'))
    original=path.read_bytes()
    value=json.loads(original)
    value.update(message_id='2',text='补齐的第二条')
    raw=(json.dumps(value,ensure_ascii=False)+'\n').encode()
    with path.open('ab') as f:f.write(raw[:20])
    result=run(tool)
    assert result['coverage']['partial'] and len(result['results'])==1
    with path.open('ab') as f:f.write(raw[20:])
    result=run(tool)
    assert not result['coverage']['partial'] and len(result['results'])==2


def test_old_rows_need_no_supplement_and_relations_are_unknown(tmp_path):
    archive,_,tool=setup(tmp_path)
    add(archive,'老格式记录')
    next(archive.config.root.glob('101/*/*.details')).unlink()
    result=run(tool)['results'][0]
    assert result['reply_to'] is None and result['complete'] is None
    assert run(tool,'query_history',mode='stats')['coverage']['indexed_messages']==1


def test_foreign_group_and_unsafe_index_are_not_read(tmp_path):
    archive,keyer,tool=setup(tmp_path)
    add(archive,'本群数据')
    foreign=memory_tools.MemoryTools(archive.config,202,keyer=keyer,now=NOW)
    assert '本群数据' not in foreign.execute({'action':'search_history'})
    run(tool)
    index=tool._history.index.path
    index.unlink();index.symlink_to(tmp_path/'outside')
    assert '暂不可读' in tool.execute({'action':'search_history'})
    assert not (tmp_path/'outside').exists()


def test_both_tools_have_native_schemas_and_cannot_select_other_group():
    tools=answer_tools.enabled_tools(web=False,memory=True,images=False)
    names={t['function']['name'] for t in tools}
    assert {'search_history','query_history'}<=names
    query=next(t for t in tools if t['function']['name']=='query_history')
    assert answer_agent.valid_arguments({'message':'h1','mode':'context','before_count':0},query)
    assert not answer_agent.valid_arguments({'message':'h1','group_id':202},query)
    assert not answer_agent.valid_arguments({'offset':True},query)


def test_invalid_read_never_selects_arbitrary_idless_message(tmp_path):
    archive,_,tool=setup(tmp_path)
    event=add(archive,'明确的消息')
    record=chat_archive.inbound_record({**event,'message_id':None},bot_id=999,max_text_chars=12000,
                                     now_fn=lambda:datetime.fromtimestamp(NOW,history_query.LOCAL_ZONE))
    assert archive._store(record)=='stored'
    assert '参数无效' in tool.execute({'action':'query_history'})
    assert '参数无效' in tool.execute({'action':'search_history','speaker':22})
    assert '参数无效' in tool.execute({'action':'search_history','group_id':202})
