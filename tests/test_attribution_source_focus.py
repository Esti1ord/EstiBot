"""Real-renderer source grounding and minimal locator contracts."""
import asyncio
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import attribution_ablation as ab, glm_chat_eval as ev, transcript_prompt as tp
from test_transcript_focus_wiring import focused
from test_cache_prefix_optimization import minimal_request
from test_quote_input_projection import quote, quoted_request
from test_answer_agent import turn
from test_glm_chat_eval import config


def focus_data(rendered):
    message=next(m for m in rendered.messages if m.content.startswith('【本轮前文原话】'))
    return json.loads(message.content.splitlines()[-1])


def test_projection_preserves_authors_and_uses_originals_not_nicknames():
    history=(tp.TranscriptTurn('同名','我自己的原话',account_label='a',message_id='10'),
             tp.TranscriptTurn('同名','另一个账号的原话',account_label='b',message_id='11'),
             tp.TranscriptTurn('Esti','给别人的旧回答',True,account_label='self',message_id='12',delivery={'addressee':'b'}),
             tp.TranscriptTurn('同名','乙明天去补牙，我替他问',account_label='a',message_id='13'))
    request=focused(minimal_request(summary=''))
    old=tp.render(request,history,initiator_account='a')
    new=tp.render(request,history,initiator_account='a',source_focus=True)
    data=focus_data(new)
    assert [r['message'] for r in data['same_author_candidates']]==['10','13']
    assert all(r['author']=='a' for r in data['same_author_candidates'])
    assert data['same_author_candidates'][-1]['text']=='乙明天去补牙，我替他问'
    assert not data['previous_self_candidate'] and data['current_author']=='a'
    # Entire original chronological transcript and system/persona prefix remain identical.
    assert [m for m in old.messages if not m.content.startswith('【本轮前文定位')]==[
        m for m in new.messages if not m.content.startswith('【本轮前文原话')]


def test_explicit_quote_stays_bound_to_other_author():
    q=quote();history=(tp.TranscriptTurn(q.author_name,q.text,account_label=q.account_label,message_id=q.message_id),)
    result=tp.render(focused(quoted_request((q,))),history,quotes=(q,),initiator_account='other',source_focus=True)
    data=focus_data(result)
    assert data['quoted_candidates'][0]['author']==q.account_label
    assert data['quoted_candidates'][0]['text']==q.text
    assert not data['same_author_candidates']


@pytest.mark.parametrize('pressure',['characters','messages'])
def test_eviction_reprojects_sources_without_resurrecting_dropped_records(monkeypatch,pressure):
    req=focused(minimal_request(summary=''))
    history=tuple(tp.TranscriptTurn('甲','原话内容。'*50,account_label='a',message_id=str(i)) for i in range(20))
    if pressure=='messages':monkeypatch.setattr(tp.pe,'MAX_PROMPT_MESSAGES',10)
    else:req=replace(req,total_budget_chars=len(tp.render(req,(),source_focus=True).compatibility_text)+800)
    result=tp.render(req,history,initiator_account='a',source_focus=True)
    visible={mid for mid,_ in tp.visible_history(history,result)}
    data=focus_data(result)
    assert all(r['message'] in visible for r in data['same_author_candidates'])
    assert len(result.compatibility_text)<=req.total_budget_chars
    assert len(result.messages)+tp.NATIVE_MESSAGE_RESERVE<=tp.pe.MAX_PROMPT_MESSAGES


def test_clipped_source_is_not_copied_as_complete_and_opt_out_stays_unchanged():
    req=focused(minimal_request(summary=''))
    history=(tp.TranscriptTurn('甲','很长的原话。'*1200,account_label='a',message_id='10'),)
    result=tp.render(req,history,initiator_account='a',source_focus=True)
    assert not focus_data(result)['same_author_candidates']
    disabled=tp.render(minimal_request(summary=''),history,initiator_account='a',source_focus=True)
    assert not any(m.content.startswith('【本轮前文原话') for m in disabled.messages)


def test_evaluator_uses_actual_renderer_path_and_keeps_oracle_out():
    suite=ev.load_suite();case=next(c for c in suite['cases'] if c['id']=='same_display_name')
    p=ev.prepare(suite,case,source_focus=True)
    source=next(s for s in p.controller.view_sources if s.slot=='turn_focus')
    data=json.loads(source.content.splitlines()[-1])
    assert [r['message'] for r in data['same_author_candidates']]==['110']
    assert case['review_criteria'][0] not in json.dumps(p.messages,ensure_ascii=False)


def test_clean_locator_has_single_message_namespace_without_chat_instructions():
    suite=ev.load_suite();case=next(c for c in suite['cases'] if c['id']=='explicit_quote_over_latest')
    p=ev.prepare(suite,case);calls=[]
    async def complete(messages,tools,**kwargs):
        calls.append(messages)
        if kwargs.get('json_output'):
            return turn(json.dumps({'message_ids':[case['quote']]}))
        return turn('正文')
    adapter=ab.Adapter('clean_locator',p,complete=complete)
    result=asyncio.run(adapter(p.messages,p.tools,config=config(),allow_tools=True))
    assert result.ok and adapter.selection_ok and len(calls)==2
    assert calls[0][0]=={'role':'system','content':ab.LOCATOR_RULE}
    assert len(calls[0])==2
    data=json.loads(calls[0][1]['content'])
    assert data['current']['text']==case['current'] and data['current']['quoted_messages']==[case['quote']]
    assert data['messages']==adapter.records
    assert all(m in calls[1] for m in p.messages)  # Full answering context remains.


def test_metadata_scope_replaces_only_view_reading_guide():
    suite=ev.load_suite();case=next(c for c in suite['cases'] if c['id']=='same_display_name')
    p=ev.prepare(suite,case);adapter=ab.Adapter('metadata_scope',p)
    new,tools=adapter.project(p.messages,p.tools)
    assert tools==p.tools and len(new)==len(p.messages)
    changed=[(a,b) for a,b in zip(p.messages,new) if a!=b]
    assert len(changed)==1
    old,current=changed[0]
    assert old['content'].startswith(ev.conversation_view.READING_GUIDE)
    assert current['content'].startswith(ab.METADATA_READING_GUIDE)
    assert old['content'][len(ev.conversation_view.READING_GUIDE):]==current['content'][len(ab.METADATA_READING_GUIDE):]


def test_http_observation_keeps_status_without_provider_error_text():
    from qq_hermes_bridge.native_chat import Turn
    suite=ev.load_suite();case=suite['cases'][0];p=ev.prepare(suite,case)
    async def complete(*args,**kwargs):return Turn(False,reason='http_status',diagnostics={'http_status':503,'provider_error':'private'})
    adapter=ab.Adapter('baseline',p,complete=complete)
    asyncio.run(adapter(p.messages,p.tools,config=config(),allow_tools=True))
    assert adapter.calls[0]['http_status']==503
    assert 'private' not in json.dumps(adapter.calls)+json.dumps(adapter.wire)


def test_independent_pair_changes_only_current_author_and_keeps_rubrics_local():
    suite=ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_grounding_holdout.json')
    north,south=suite['cases'][:2]
    assert north['history']==south['history'] and north['current']==south['current']
    assert north['sender']!=south['sender'] and north['sender_name']==south['sender_name']
    for case in suite['cases']:
        prepared=ev.prepare(suite,case,source_focus=True)
        adapter=ab.Adapter('clean_locator',prepared)
        assert case['review_criteria'][0] not in json.dumps(prepared.messages,ensure_ascii=False)
        assert [r['text'] for r in adapter.records]==[r['text'] for r in case['history']]


def test_directory_names_removes_only_redundant_historical_names():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_directory_holdout.json')
    for case in suite['cases']:
        prepared = ev.prepare(suite, case)
        adapter = ab.Adapter('directory_names', prepared)
        projected, schemas = adapter.project(prepared.messages, prepared.tools)
        assert schemas == prepared.tools
        directory = {label: name for _, _, name, label in prepared.controller.targets.people}
        for original, candidate in zip(prepared.messages, projected, strict=True):
            before = ab.history_record(original)
            if before is None or before['name'] != directory[before['author']]:
                assert candidate == original
            else:
                assert ab.history_record(candidate) == {k: v for k, v in before.items() if k != 'name'}
                assert candidate['content'].split(' {', 1)[0] == original['content'].split(' {', 1)[0]
    for first, second in (suite['cases'][:2], suite['cases'][2:4]):
        assert first['history'] == second['history']
        assert first['current'] == second['current'] and first['sender'] != second['sender']


def test_live_answer_loop_compacts_history_before_provider_and_retains_old_control():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_directory_holdout.json')
    case = suite['cases'][0]
    prepared = ev.prepare(suite, case)
    captured = []
    async def complete(messages, tools, **kwargs):
        captured.append(messages)
        return turn('靠窗。')
    asyncio.run(ev.evaluate(case, prepared, config(), complete=complete))
    control = ab.Adapter('baseline', prepared)
    restored, _ = control.project(captured[0], [])
    records = [ab.history_record(m) for m in captured[0] if ab.history_record(m)]
    assert len(records) == len(control.records)
    assert all('name' not in row for row in records)
    assert [ab.history_record(m) for m in restored if ab.history_record(m)] == control.records
    assert any('本轮可选发送目录' in m['content'] for m in captured[0])


def test_current_author_experiment_marks_reporter_by_account_and_preserves_quote():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_speaker_holdout.json')
    for case in suite['cases']:
        prepared = ev.prepare(suite, case)
        production = ab.Adapter('directory_names', prepared)
        regular, tools = production.project(prepared.messages, prepared.tools)
        candidate, schemas = ab.Adapter('current_author_field', prepared).project(regular, tools)
        assert schemas == tools
        for before, after in zip(regular, candidate, strict=True):
            row = ab.history_record(before)
            if row and row['author'] == production.current_author:
                assert ab.history_record(after) == {**row, 'from_current_author': True}
            else:
                assert before == after


def test_continuation_arm_changes_one_clause_on_the_actual_provider_request():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_continuation.json')
    case = suite['cases'][0]
    captured = []
    async def complete(messages, tools, **kwargs):
        captured.append((messages, tools))
        return turn('铜铃。')
    wires = []
    for arm in ('directory_names', 'reply_ownership'):
        prepared = ev.prepare(suite, case)
        adapter = ab.Adapter(arm, prepared, complete=complete)
        captured.clear()
        asyncio.run(ev.evaluate(case, prepared, config(), complete=adapter))
        wires.append(captured[0])
    (old, tools), (new, schemas) = wires
    assert tools == schemas and old[1:] == new[1:]
    assert old[0]['content'].count('不编造经历或结果。') == 1
    assert old[0]['content'].replace('不编造经历或结果。', '整段回复沿用原资料中的经历归属和实际结果。') == new[0]['content']


def test_window_retains_quotes_author_recent_and_exposes_lookup_for_older_words():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_speaker_confirm.json')
    case = next(c for c in suite['cases'] if c.get('quote'))
    prepared = ev.prepare(suite, case)
    arm = ab.Adapter('history_window', prepared)
    projected, _ = arm.project(prepared.messages, prepared.tools)
    records = [ab.history_record(m) for m in projected if ab.history_record(m)]
    assert [r['message'] for r in records] == [r['message'] for r in arm.records]
    hidden = [r for r in records if 'text' not in r]
    assert hidden and all(r['lookup_message_id'] == r['message'] for r in hidden)
    for original, row in zip(arm.records, records):
        if row['message'] == case['quote'] or row['author'] == arm.current_author or row in records[-12:]:
            assert row['text'] == original['text']


def test_speaker_blocks_preserve_every_original_and_each_authors_order():
    suite = ev.load_suite(ev.ROOT / 'tests/fixtures/attribution_paired_jokes.json')
    prepared = ev.prepare(suite, suite['cases'][0])
    base = ab.Adapter('directory_names', prepared)
    original, schemas = base.project(prepared.messages, prepared.tools)
    projected, new_schemas = ab.Adapter('speaker_blocks', prepared).project(original, schemas)
    groups = [m for m in projected if m['content'].startswith('同一作者的历史原话 ')]
    assert groups and schemas == new_schemas
    assert [m for m in projected if m not in groups] == [m for m in original if not ab.history_record(m)]
    expected = [m for m in original if ab.history_record(m)]
    count = 0
    for group in groups:
        header, body = group['content'].split('\n', 1)
        author = json.loads(header.split(' ', 1)[1])['author']
        parts = [m['content'] for m in expected if ab.history_record(m)['author'] == author]
        assert body == '\n'.join(parts)
        count += len(parts)
    assert count == len(expected)


@pytest.mark.parametrize("peer_name,real_at,failure,expected", [
    ("青豆", True, False, ["specialist"]),
    ("青豆", True, True, ["specialist", "regular"]),
    ("青豆", False, False, ["regular"]),
    ("豆青", True, False, ["regular"]),
])
def test_same_name_route_through_direct_entry(monkeypatch, peer_name, real_at, failure, expected):
    from test_conversation_controller_runtime import configure
    from test_direct_reply_inflight import make_at_event
    from test_reply_actions import GROUP
    from qq_hermes_bridge import native_chat
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_SAME_NAME_MODEL", "specialist")
    monkeypatch.setenv("INVENTED_ROUTE_KEY", "test")
    primary = dict(provider="custom", base_url="https://synthetic.invalid/v1",
                   model="regular", api_key_env="INVENTED_ROUTE_KEY")
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: primary)
    monkeypatch.setattr(bridge, "text_fallback_routes", lambda _: [(dict(primary, model="specialist"), "fallback")])
    event = make_at_event(message_id=601, nickname="青豆")
    if not real_at:
        event["message"] = event["message"][1:]
    bridge.recent_messages_for_group(GROUP).extend([
        dict(message_id="599", user_id=111, name="青豆", text="我选蓝色。"),
        dict(message_id="600", user_id=222, name=peer_name, text="我选绿色。"),
    ])
    seen = []
    async def complete(messages, tools, *, config, **kw):
        seen.append((config.model, config.usage_phase))
        if failure and len(seen) == 1:
            return native_chat.Turn(False, reason="http_status", diagnostics={"http_status": 503})
        return turn("蓝色。")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    prompt = bridge.build_prompt(event, "我选的哪个？")
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "我选的哪个？"))
    assert [m for m, phase in seen[:len(expected)]] == expected
    assert seen[0][1] == "primary"
    if failure:
        assert seen[1][1] == "fallback"
