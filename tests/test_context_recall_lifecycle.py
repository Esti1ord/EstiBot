import asyncio
from collections import deque
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


GROUP = 975688631


@pytest.fixture
def bridge(monkeypatch):
    runtime = load_bridge_module()
    configure_bridge(runtime)
    monkeypatch.setattr(runtime, 'ensure_reply_worker', Mock(return_value={'queued': True}))
    monkeypatch.setattr(runtime, 'meme_store', Mock())
    monkeypatch.setattr(runtime, 'MEME_STICKERS_ENABLED', False)
    return runtime


def recall(bridge, mid, gid=GROUP):
    return bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall',
                                        'group_id': gid, 'message_id': mid})


def test_recall_scrubs_queued_quotes_recent_and_compaction(bridge, monkeypatch):
    invalidate = Mock()
    monkeypatch.setattr(bridge.WEB_SEARCH_RUNTIME, 'invalidate_subject', invalidate)
    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_CONFIG', SimpleNamespace(enabled=True, formats=()))
    monkeypatch.setattr(bridge.CHAT_ARCHIVE_SERVICE, 'revoke_shared', Mock(return_value='error'))
    monkeypatch.setattr(bridge, 'log', Mock())
    monkeypatch.setattr(bridge, 'direct_reply_actions_active', lambda event: True)
    quoted = make_at_event(message_id=12)
    quoted['message'].insert(0, {'type': 'reply', 'data': {'id': '11', 'text': 'secret',
        'message': 'secret', 'name': 'secret', 'shared_message': {'body': 'secret'}}})
    original = {'message_id': '11', 'user_id': '70', 'text': 'secret'}
    surviving = {'message_id': '12', 'user_id': '71', 'text': 'keep', 'reply_to': '11',
                 'quote_preview': {'text': 'secret'}, 'shared_message': {'body': 'secret'}}
    bridge.recent_messages_for_group(GROUP).extend([original, surviving])
    bridge.context_summaries_for_group(GROUP).append('secret')
    pending = deque([[original, dict(surviving)]])
    bridge._context_compaction_pending_by_group[GROUP] = pending
    intent = {'event': quoted, 'trigger': 'at', 'user_text': 'keep'}
    bridge.enqueue_reply_intent(GROUP, intent)
    plain = {'event': {'message_id': '11'}}
    bridge._reply_queue_by_group[GROUP, 'direct'].append(plain)
    asyncio.run(recall(bridge, 11))
    assert plain['_trigger_recalled'] and not intent.get('_trigger_recalled')
    assert quoted['message'][0]['data'] == {'id': '11'}
    assert list(bridge.recent_messages_for_group(GROUP)) == [surviving]
    snapshot = intent['_reply_context_snapshot']
    assert 'secret' not in str((surviving, pending, snapshot.messages, snapshot.targets.catalog()))
    assert snapshot.summaries == '' and not bridge.context_summaries_for_group(GROUP)
    assert list(pending) == [[surviving]]
    bridge.meme_store.return_value.revoke_message.assert_called_once_with('11')
    invalidate.assert_called_once_with(GROUP, '11')
    bridge.log.assert_any_call({'type': 'archive_revoke_failed', 'group_id': GROUP})


def test_coalesced_edits_and_recalls_restore_latest_valid_trigger(bridge, monkeypatch):
    monkeypatch.setattr(bridge, 'DIRECT_COALESCE_WINDOW_MS', 1000)
    monkeypatch.setattr(bridge, 'direct_reply_actions_active', lambda event: True)
    for mid in (21, 22, 23):
        event = make_at_event(text=str(mid), message_id=mid)
        bridge.enqueue_reply_intent(GROUP, {'kind': 'direct', 'event': event, 'user_text': str(mid), 'trigger': 'at'})
    intent, = bridge._reply_queue_by_group[GROUP, 'direct']
    edited = make_at_event(text='edited', message_id=21)
    edited['message'].insert(1, {'type': 'at', 'data': {'qq': '333'}})
    asyncio.run(bridge.apply_edited_group_message(edited))
    assert 'edited' in bridge.reply_queue.coalesced_user_text_for_prompt(intent)
    asyncio.run(recall(bridge, 23))
    assert intent['event']['message_id'] == 22 and intent['_coalesced_count'] == 2
    asyncio.run(bridge.apply_edited_group_message({**edited, 'message_id': 22, 'message': 'ordinary'}))
    assert intent['event']['message_id'] == 21 and 'edited' in intent['user_text']
    targets = intent['_reply_action_targets']
    assert targets == intent['_reply_context_snapshot'].targets and targets.reply_required
    assert '333' in targets.mentioned_ids and targets.matches(edited)
    assert not intent.get('_trigger_recalled') and intent['_coalesced_count'] == 1
    asyncio.run(recall(bridge, 21))
    assert intent['_trigger_recalled'] and intent['_coalesced_count'] == 0


@pytest.mark.parametrize('recalled', [31, 32])
def test_recall_while_hydrating_quote(bridge, monkeypatch, recalled):
    event = make_at_event(message_id=32)
    event['message'].insert(0, {'type': 'reply', 'data': {'id': '31'}})

    async def hydrate(incoming, **kwargs):
        await recall(bridge, recalled)
        incoming['message'][0]['data']['text'] = 'stale quote'
        return 'resolved'

    monkeypatch.setattr(bridge.reply_resolution, 'hydrate_quotes', hydrate)
    result = asyncio.run(bridge.process_onebot_event(event))
    if recalled == 32:
        assert result['ignored'] == 'message_recalled' and not bridge.reply_queue_size(GROUP)
        assert bridge.recent_message_by_id(GROUP, '32') is None
    else:
        assert result['queued'] and event['message'][0]['data'] == {'id': '31'}
        assert 'quote_preview' not in bridge.recent_message_by_id(GROUP, '32')


def test_compaction_discards_result_after_recall(bridge, monkeypatch):
    bridge._context_compaction_pending_by_group[GROUP] = deque([[{'message_id': '33', 'text': 'secret'}]])
    monkeypatch.setattr(bridge, 'CONTEXT_SUMMARIZE_ENABLED', True)
    async def to_thread(function, *args):
        if function is bridge.summarize_context_messages:
            await recall(bridge, 33)
            return 'stale'
        return function(*args)
    monkeypatch.setattr(bridge.asyncio, 'to_thread', to_thread)
    asyncio.run(bridge.run_context_compaction_worker(GROUP))
    assert not bridge.context_summaries_for_group(GROUP)


def test_cancelled_worker_does_not_respawn(bridge, monkeypatch):
    monkeypatch.setattr(bridge, 'process_one_reply_intent', AsyncMock(side_effect=asyncio.CancelledError))
    monkeypatch.setattr(bridge, 'reply_queue_size', lambda group: 1)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(bridge.drain_reply_queue(GROUP))
    bridge.ensure_reply_worker.assert_not_called()


@pytest.mark.parametrize('gid', ['-100123', -100123, '800000000000100', True])
def test_invalid_onebot_recall_cannot_invalidate_group(bridge, gid):
    result = asyncio.run(bridge.process_qq_event({'post_type': 'notice', 'notice_type': 'message_recall',
                                                'group_id': gid, 'message_id': 1}))
    assert result['ignored'] and not bridge._recent_recalls
    bridge.meme_store.assert_not_called()
