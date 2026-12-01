import asyncio
import json
import time
from dataclasses import replace

import httpx
import pytest

from estibot import draw_context, draw_command, image_generation, speaker_identity
from test_draw_command import configure
from test_reply_actions import GROUP


def test_context_separates_requester_mentions_quote_and_recent_authors():
    accounts = speaker_identity.GroupAccounts(1, '99')
    accounts.observe(10, '甲')
    accounts.observe(20, '甲')
    event = {'message_type': 'group', 'group_id': 1, 'user_id': 10, 'message_id': 50,
             'sender': {'nickname': '甲'}, 'message': [
                 {'type': 'reply', 'data': {'id': '40', 'qq': '20', 'name': '甲', 'text': '我想开一家书店'}},
                 {'type': 'text', 'data': {'text': '/draw 画我和'}},
                 {'type': 'at', 'data': {'qq': '20'}}]}
    items = [{'user_id': 20, 'name': '甲', 'message_id': 40, 'text': '我想开一家书店'},
             {'user_id': 10, 'name': '甲', 'message_id': 41, 'text': '我会带猫过去'},
             {'group_id': 2, 'user_id': 30, 'text': 'other-group-sentinel'}]
    raw = draw_context.render(event, items, accounts, quote=True, current_time='2026-11-06')
    data = json.loads(raw)
    assert accounts.label(10) in data['requester']
    assert accounts.label(20) in data['quote']['author']
    assert accounts.label(20) in data['mentions'][0]
    assert data['recent'][0]['account'] != data['recent'][1]['account']
    assert 'other-group-sentinel' not in raw
    with pytest.raises(ValueError, match='scope'):
        draw_context.render({**event, 'group_id': 2}, items, accounts, quote=False, current_time='')


def test_context_bounded_and_credentials_not_sent(monkeypatch):
    monkeypatch.setattr(draw_context, 'contains_authentication_secret', lambda text: 'private-credential' in text)
    event = {'message_type': 'group', 'group_id': 1, 'user_id': 1, 'message': []}
    items = [{'user_id': 2, 'name': '乙', 'text': 'x'*2000, 'message_id': i} for i in range(100)]
    items.append({'user_id': 3, 'name': '丙', 'text': 'private-credential', 'message_id': 101})
    text = draw_context.render(event, items, speaker_identity.GroupAccounts(1, '99'), quote=False, current_time='')
    assert len(text) <= 10000 and 'private-credential' not in text
    assert 0 < len(json.loads(text)['recent']) <= 20


def tool_response(name='search_history', args=None):
    return {'choices': [{'message': {'role': 'assistant', 'content': '', 'tool_calls': [
        {'id': 'lookup1', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args or {'query': '书店'})}}]}}]}


@pytest.mark.parametrize('lookup', [False, True])
def test_real_protocol_optional_one_lookup_then_final_prompt(monkeypatch, lookup):
    monkeypatch.setenv('DRAW_CONTEXT_TEST_KEY', 'invented')
    requests, executions = [], []
    def http(request):
        body = json.loads(request.content)
        requests.append(body)
        assert {t['function']['name'] for t in body['tools']} == draw_context.TOOL_NAMES
        if lookup and len(requests) == 1:
            return httpx.Response(200, json=tool_response())
        if lookup:
            assert body['tool_choice'] == 'none'
            assert body['messages'][-1]['role'] == 'tool'
            assert '旧书店' in body['messages'][-1]['content']
        return httpx.Response(200, json={'choices': [{'message': {'content': '两位卡通角色在旧书店里看书，柔和光线。'}}]})
    async def execute(name, args, remaining):
        executions.append((name, args))
        assert 5 < remaining <= 30
        return '原作者甲：我想开一家旧书店。'
    route = image_generation.Route('https://provider.test', 'DRAW_CONTEXT_TEST_KEY', 'deepseek-flash')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(http))
    result = asyncio.run(client.refine('画我俩的计划', context='private-context-sentinel', execute=execute))
    assert result == '两位卡通角色在旧书店里看书，柔和光线。'
    assert 'private-context-sentinel' not in result
    assert len(requests) == (2 if lookup else 1) and len(executions) == int(lookup)


@pytest.mark.parametrize('name,args', [('web_search', {'query': 'x'}), ('search_history', {'group_id': 2}),
                                     ('search_history', {'action': 'delete'}), ('search_history', [])])
def test_unsupported_tools_or_scope_arguments_never_execute(monkeypatch, name, args):
    route = image_generation.Route('https://provider.test', 'KEY', 'flash')
    client = image_generation.Client(route, route)
    async def post(*a, **kw):
        return {'result': '', 'message': tool_response(name, args)['choices'][0]['message']}
    async def execute(*a): pytest.fail('invalid action reached storage')
    monkeypatch.setattr(client, '_post', post)
    # Preserve an empty list rather than the fixture helper's default args.
    if isinstance(args, list):
        assert not draw_context.valid_arguments(name, args)
        return
    with pytest.raises(image_generation.GenerationError):
        asyncio.run(client.refine('画我', context='context', execute=execute))


def test_shared_deadline_no_fresh_budget_after_lookup(monkeypatch):
    route = image_generation.Route('https://provider.test', 'KEY', 'flash')
    client = image_generation.Client(route, route, rewrite_timeout=.08)
    calls = []
    async def post(*a, **kw):
        calls.append(kw['timeout'])
        await asyncio.sleep(.03 if len(calls) == 1 else .08)
        return {'result': '', 'message': tool_response()['choices'][0]['message']}
    async def execute(*a):
        await asyncio.sleep(.02)
        return '书店'
    monkeypatch.setattr(client, '_post', post)
    started = time.monotonic()
    with pytest.raises(image_generation.GenerationError):
        asyncio.run(client.refine('画我', context='context', execute=execute))
    assert time.monotonic()-started < .15
    assert len(calls) == 2 and calls[1] < calls[0]-.04


def test_source_revoked_during_lookup_never_calls_model_again(monkeypatch):
    client = image_generation.Client(image_generation.Route('', '', ''), image_generation.Route('', '', ''))
    active, calls = [True], []
    async def post(*a, **kw):
        calls.append(1)
        return {'result': '', 'message': tool_response()['choices'][0]['message']}
    async def execute(*a):
        active[0] = False
        return 'recalled-evidence'
    monkeypatch.setattr(client, '_post', post)
    with pytest.raises(image_generation.GenerationError):
        asyncio.run(client.refine('画我', context='context', execute=execute, available=lambda: active[0]))
    assert len(calls) == 1


def test_runtime_budget_includes_quote_lookup(monkeypatch):
    bridge, event = configure(monkeypatch)
    monkeypatch.setattr(draw_context, 'PREPARATION_SECONDS', .05)
    async def hydrate(*a, **kw):
        await asyncio.sleep(.1)
    async def refine(*a, **kw): pytest.fail('no budget remained for model')
    monkeypatch.setattr(bridge.reply_resolution, 'hydrate_quotes', hydrate)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        asyncio.run(bridge.prepare_draw_prompt(draw_command.Request(event, GROUP, 0), '小猫'))
    assert time.monotonic()-started < .15


def test_runtime_passes_only_group_snapshot_and_respects_memory_switch(monkeypatch):
    bridge, event = configure(monkeypatch)
    bridge.recent_messages_for_group(GROUP).append({'name': '乙', 'user_id': 22, 'text': 'local-bookstore', 'message_id': 10})
    bridge.recent_messages_for_group(GROUP+1).append({'name': '丙', 'user_id': 33, 'text': 'foreign-secret', 'message_id': 11})
    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_CONFIG', bridge.chat_archive.ArchiveConfig())
    async def refine(content, **kwargs):
        assert 'local-bookstore' in kwargs['context'] and 'foreign-secret' not in kwargs['context']
        assert kwargs['execute'] is None and 5 < kwargs['timeout'] <= 30
        return '具体画面'
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    assert asyncio.run(bridge.prepare_draw_prompt(draw_command.Request(event, GROUP, 0), '画我们')) == '具体画面'


@pytest.mark.parametrize('name', ['search_history', 'query_history'])
def test_runtime_lookup_uses_bound_group_owner_off_event_loop(tmp_path, monkeypatch, name):
    import threading
    bridge, event = configure(monkeypatch)
    loop_thread = threading.get_ident()
    reads, groups = [], []
    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_CONFIG', bridge.chat_archive.config_from_values('true', 'jsonl', str(tmp_path / 'archive'), '12000'))
    monkeypatch.setattr(bridge, 'memory_opaque_key', lambda *a: 'a' * 64)
    monkeypatch.setattr(bridge, 'image_memory_store', lambda gid: None)
    class Owner:
        def __init__(self, archive_config, group_id, **kwargs):
            assert archive_config is bridge.CHAT_ARCHIVE_CONFIG
            groups.append(group_id)
        def execute(self, action):
            assert threading.get_ident() != loop_thread
            reads.append(action)
            return '本群资料'
    monkeypatch.setattr(bridge.memory_tools, 'MemoryTools', Owner)
    payload = {'query': '书店'} if name == 'search_history' else {'message': '10'}
    async def refine(content, **kwargs):
        result = await kwargs['execute'](name, dict(payload), kwargs['timeout'])
        assert result == '本群资料'
        return '书店中的卡通角色'
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    assert asyncio.run(bridge.prepare_draw_prompt(draw_command.Request(event, GROUP, 0), '画我')) == '书店中的卡通角色'
    assert set(groups) == {GROUP}
    assert reads == [{**payload, 'action': name}]


def test_provider_parallel_calls_execute_only_first_and_report_skips(monkeypatch):
    client = image_generation.Client(image_generation.Route('', '', ''), image_generation.Route('', '', ''))
    calls, read = [], []
    message = tool_response()['choices'][0]['message']
    message['tool_calls'].append({'id': 'lookup2', 'type': 'function',
        'function': {'name': 'query_history', 'arguments': '{"message":"10"}'}})
    async def post(route, body, **kwargs):
        calls.append(body)
        if len(calls) == 1:
            return {'result': '', 'message': message}
        tool_results = [m for m in body['messages'] if m['role'] == 'tool']
        assert len(tool_results) == 2
        assert tool_results[0]['content'] == '书店'
        assert tool_results[1]['tool_call_id'] == 'lookup2' and '未执行' in tool_results[1]['content']
        assert body['tool_choice'] == 'none'
        return {'result': '两位卡通角色在书店看书'}
    async def execute(name, args, remaining):
        read.append(name)
        return '书店'
    monkeypatch.setattr(client, '_post', post)
    assert asyncio.run(client.refine('画我俩', context='context', execute=execute)) == '两位卡通角色在书店看书'
    assert read == ['search_history'] and len(calls) == 2


def test_draw_context_includes_group_memory_and_recall_memory_tool():
    event = {'message_type': 'group', 'group_id': 1, 'user_id': 10, 'message_id': 9,
             'sender': {'card': '阿明'}, 'message': [{'type': 'text', 'data': {'text': '/draw 画一下老强开香槟'}}]}
    accounts = speaker_identity.GroupAccounts(1, '99')
    raw = draw_context.render(
        event, [], accounts, quote=False, current_time='2026-12-01',
        memory_graph_text='【本群长期记忆图谱】\n- [黑话/梗] 开香槟：提前庆祝结果翻车',
    )
    data = json.loads(raw)
    assert 'group_memory' in data
    assert '开香槟' in data['group_memory']
    assert 'recall_memory' in draw_context.TOOL_NAMES
    assert draw_context.valid_arguments('recall_memory', {'query': '老强 开香槟'})
    assert '保留锚点' in image_generation.EDIT_REFINE_POLICY
    assert '视觉化转译' in image_generation.REFINE_POLICY
