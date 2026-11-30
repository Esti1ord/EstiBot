import asyncio

import pytest

from qq_hermes_bridge.reply_resolution import hydrate_quotes


@pytest.mark.parametrize('result,expected', [('valid', 'resolved'), ('foreign', 'scope_mismatch'),
                                             ('private', 'scope_mismatch'), ('timeout', 'timeout')])
def test_embedded_quote_without_sender_checks_scope(result, expected):
    event = {'group_id': 10, 'message_type': 'group', 'message': [
        {'type': 'reply', 'data': {'id': '9', 'text': 'embedded', 'shared_message': {'secret': True}}}]}
    calls = []

    async def fetch(mid):
        calls.append(mid)
        if result == 'timeout':
            raise TimeoutError
        return {'status': 'ok', 'retcode': 0, 'data': {'group_id': 20 if result == 'foreign' else 10,
                'message_type': 'private' if result == 'private' else 'group', 'message_id': 9,
                'sender': {'user_id': 7, 'nickname': 'sender'}}}

    assert asyncio.run(hydrate_quotes(event, cached=lambda *args: None, fetch=fetch)) == expected
    assert calls == ['9']
    data = event['message'][0]['data']
    if expected == 'scope_mismatch':
        assert data == {'id': '9'}
    elif expected == 'resolved':
        assert data['qq'] == '7' and data['name'] == 'sender' and 'embedded' in data['text']
    else:
        assert data['text'] == 'embedded' and 'qq' not in data
