"""Synthetic regressions for review M8 and request-owned pending cleanup."""
import asyncio
from collections import deque

import pytest

from test_direct_reply_inflight import load_bridge_module, configure_bridge, make_at_event
from qq_hermes_bridge import background_facts_adapters as adapters, background_facts_runtime


@pytest.mark.parametrize('length', [1200, 1201, 12000])
@pytest.mark.parametrize('route', ['direct', 'proactive', 'fallback'])
def test_long_query_still_retrieves_and_renders(monkeypatch, length, route):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = 975688631
    source = make_at_event(text='原始消息')
    selected = '咖啡 ' + '甲' * (length - 3)
    other = '不应替代快照'
    frame = bridge.build_runtime_conversation_frame(
        {'event': source}, route=bridge.dialogue_frame.DialogueRoute(
            'direct' if route == 'fallback' else route), trigger='at',
        current_user_text=selected if route == 'proactive' else other,
        prompt_user_text=selected if route == 'direct' else other)
    assert frame is not None
    captured = []

    class Service:
        def opaque_key(self, *_args):
            return 'speaker'

        def retrieve(self, query):
            captured.append(query)
            return adapters.adapt_existing_background(
                adapters.ExistingBackgroundInputs(group, knowledge='咖啡 无糖'),
                query, key_secret=b'only-synthetic-key-123456').bundle

    monkeypatch.setattr(bridge, 'background_fact_service_runtime', Service)
    monkeypatch.setattr(bridge, 'BACKGROUND_FACT_SETTINGS', background_facts_runtime.load_background_fact_settings(
        {'BACKGROUND_FACT_PROMPT_ENABLED': 'true'}, allowed_group_ids={group}))
    rendered = bridge.background_fact_context_for_prompt(
        source, selected if route == 'fallback' else other,
        route='direct' if route == 'fallback' else route,
        frame=None if route == 'fallback' else frame)
    assert '咖啡 无糖' in rendered
    assert len(captured) == 1
    assert captured[0].text == selected[:1200]
    assert captured[0].group_id == group


def test_pending_owner_removal_survives_new_turns_dual_caches_and_eviction():
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    bridge.remember_bot_pending_reply(group, '第一问', pending_id='first')
    bridge.remember_bot_pending_reply(group, '第二问', pending_id='second')
    bridge.remember_message_item(group, {'user_id': 1, 'name': '群友', 'text': '新消息'})
    bridge.replace_last_bot_pending_reply(group, '第一答', pending_id='first')
    for cache in (bridge.recent_messages_for_group(group), bridge._recent_messages):
        assert not any(x.get('pending_id') == 'first' for x in cache)
        assert any(x.get('pending_id') == 'second' for x in cache)
        assert any(x.get('text') == '新消息' for x in cache)
    # A group window can evict its marker while the compatibility cache retains it.
    cache = bridge.recent_messages_for_group(group)
    cache.remove(next(x for x in cache if x.get('pending_id') == 'second'))
    bridge.drop_last_bot_pending_reply(group, pending_id='second')
    assert not any(x.get('pending_id') == 'second' for x in bridge._recent_messages)
    bridge.drop_last_bot_pending_reply(group, pending_id='second')
    assert '第一答' in bridge.format_recent_context(group)
    assert '正在处理' not in bridge.format_recent_context(group)


@pytest.mark.parametrize('outcome', ['success', 'generation_error', 'suppressed', 'send_failed', 'send_error', 'cancel_generation', 'cancel_send'])
def test_direct_terminal_cleanup_is_request_owned(monkeypatch, outcome):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    source = make_at_event(group_id=group)
    started = asyncio.Event()
    blocked = asyncio.Event()

    async def no_search(*_args):
        if outcome == 'cancel_generation':
            started.set()
            await blocked.wait()
        return {'status': 'not_required'}

    def generate(*_args, **_kwargs):
        # Simulate a newer human message and another request in this group.
        bridge.remember_message_item(group, {'user_id': 2, 'name': '新群友', 'text': '生成期间新消息'})
        bridge.remember_bot_pending_reply(group, '其他请求', pending_id='other')
        if outcome == 'generation_error':
            raise ValueError('synthetic')
        return {'ok': True, 'reply': '最终正文'}

    async def send(*_args, **_kwargs):
        if outcome == 'cancel_send':
            started.set()
            await blocked.wait()
        if outcome == 'send_error':
            raise RuntimeError('synthetic')
        if outcome == 'send_failed':
            return ({'status': 'failed', 'retcode': 1}, False)
        return ({'ok': True, 'data': {'message_id': 88}}, outcome == 'suppressed')

    monkeypatch.setattr(bridge, 'orchestrate_direct_search', no_search)
    monkeypatch.setattr(bridge, 'generate_direct_reply', generate)
    monkeypatch.setattr(bridge, 'build_prompt', lambda *_a, **_k: 'synthetic prompt')
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    monkeypatch.setattr(bridge, 'OCR_INCLUDE_IN_PROMPT', False)

    async def run():
        task = asyncio.create_task(bridge.process_direct_reply_intent(group, {
            'event': source, 'user_text': '本轮问题', 'trigger': 'at'}))
        if outcome.startswith('cancel_'):
            await asyncio.wait_for(started.wait(), 2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        elif outcome == 'send_error':
            with pytest.raises(RuntimeError):
                await task
        else:
            await task

    asyncio.run(run())
    for cache in (bridge.recent_messages_for_group(group), bridge._recent_messages):
        pending = [x for x in cache if bridge.context_store.is_pending_bot_context_item(x)]
        assert all(x.get('pending_id') == 'other' for x in pending)
        if outcome != 'cancel_generation':
            assert len(pending) == 1
    bridge.drop_last_bot_pending_reply(group, pending_id='other')
    context = bridge.format_recent_context(group)
    assert '正在处理' not in context
    if outcome == 'success':
        assert '最终正文' in context
    elif outcome == 'generation_error':
        assert '没有生成有效正文' in context
        assert bridge.recent_messages_for_group(group)[-1]['message_id'] == '88'
    else:
        assert '最终正文' not in context


def test_pending_never_persists_or_enters_compaction(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = bridge.TARGET_GROUP_ID
    monkeypatch.setattr(bridge, 'CONTEXT_CACHE_FILE', tmp_path / 'cache.jsonl')
    monkeypatch.setattr(bridge, 'CONTEXT_MAX_MESSAGES', 1)
    monkeypatch.setattr(bridge, 'CONTEXT_SUMMARIZE_BATCH', 1)
    monkeypatch.setattr(bridge, 'CONTEXT_SUMMARIZE_ENABLED', False)
    monkeypatch.setattr(bridge, 'PROMPT_RENDERER', 'legacy')
    bridge.remember_bot_pending_reply(group, '不能成为历史', pending_id='first')
    bridge.save_context_cache()
    assert '不能成为历史' not in bridge.CONTEXT_CACHE_FILE.read_text()
    bridge.remember_message_item(group, {'user_id': 1, 'name': '群友', 'text': '新消息'})
    assert not bridge.context_summaries_for_group(group)
    bridge.CONTEXT_CACHE_FILE.write_text('{"group_id":%d,"user_id":"9","name":"Esti","role":"机器人，正在生成回复","text":"旧残留"}\n' % group)
    bridge.load_context_cache()
    assert not bridge.recent_messages_for_group(group)
