import asyncio
import importlib.util
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient

from qq_hermes_bridge.onebot_reverse_ws import ReverseOneBot


def test_replacement_socket_retains_new_session_and_receives_rpc():
    app = FastAPI()
    channel = ReverseOneBot()

    async def ignore(event):
        pass

    @app.websocket('/ws')
    async def endpoint(ws: WebSocket):
        await channel.serve(ws, token='token', bot_id='42', enabled=True, on_event=ignore)

    @app.get('/probe')
    async def probe():
        return await channel.call('get_status', {}, timeout=.02)

    headers = {'Authorization': 'Bearer token', 'x-self-id': '42'}
    with TestClient(app) as client:
        with client.websocket_connect('/ws', headers=headers):
            with client.websocket_connect('/ws', headers=headers) as new:
                new.send_json({'post_type': 'meta_event', 'self_id': 42,
                               'status': {'online': True}})
                # HTTP request synchronizes processing and checks the new RPC path.
                result = client.get('/probe').json()
                assert result['error'] == 'onebot_timeout'
                assert new.receive_json()['action'] == 'get_status'
                assert channel.status()['online']
                assert channel.status()['connected']
    assert channel.session is None


def test_runtime_send_uses_reverse_transport_without_http(monkeypatch):
    spec = importlib.util.spec_from_file_location('bridge_ws_test', Path(__file__).resolve().parents[1] / 'bridge.py')
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    calls = []

    async def call(action, params):
        calls.append((action, params))
        return {'status': 'ok', 'retcode': 0, 'data': {'message_id': 1}}

    async def forbidden(*args, **kwargs):
        raise AssertionError('HTTP must not be used')

    monkeypatch.setattr(bridge, 'ONEBOT_REVERSE_WS_ENABLED', True)
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, 'call', call)
    monkeypatch.setattr(bridge.outbound, 'send_group_msg', forbidden)
    monkeypatch.setattr(bridge, 'archive_outbound_message', lambda *args: None)
    result = asyncio.run(bridge.send_group_msg(123, 'invented'))
    assert result['retcode'] == 0
    assert calls == [('send_group_msg', {'group_id': 123, 'message': 'invented'})]
