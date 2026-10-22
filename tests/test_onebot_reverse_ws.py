import asyncio

from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest

from qq_hermes_bridge.onebot_reverse_ws import ReverseOneBot, Session


def make_app():
    app = FastAPI()
    channel = ReverseOneBot()

    async def event(packet):
        # Waiting for an API response here must not block the receiver loop.
        response = await channel.call('get_status', {}, timeout=1)
        await channel.call('test_result', {'success': response.get('retcode') == 0}, timeout=1)

    @app.websocket('/ws')
    async def endpoint(ws: WebSocket):
        await channel.serve(ws, token='test-token', bot_id='42', enabled=True, on_event=event)

    return app, channel


def test_authentication_and_identity_are_required():
    app, _ = make_app()
    with TestClient(app) as client:
        for headers in ({}, {'Authorization': 'Bearer wrong', 'x-self-id': '42'},
                        {'Authorization': 'Bearer test-token', 'x-self-id': '99'}):
            with pytest.raises(WebSocketDisconnect):
                with client.websocket_connect('/ws', headers=headers):
                    pass


def test_events_and_api_responses_share_socket_without_deadlock():
    app, channel = make_app()
    with TestClient(app) as client:
        with client.websocket_connect('/ws', headers={
            'Authorization': 'Bearer test-token', 'x-self-id': '42',
        }) as ws:
            ws.send_json({'self_id': 42, 'post_type': 'message', 'message': []})
            call = ws.receive_json()
            assert call['action'] == 'get_status'
            ws.send_json({'echo': call['echo'], 'status': 'ok', 'retcode': 0, 'data': {}})
            next_call = ws.receive_json()
            assert next_call['params'] == {'success': True}
            ws.send_json({'echo': next_call['echo'], 'status': 'ok', 'retcode': 0})
    assert channel.session is None


def test_timeout_capacity_and_cancellation_clean_up():
    class Socket:
        async def send_json(self, value):
            pass

    async def run():
        channel = ReverseOneBot()
        assert (await channel.call('get_status', {}))['error'] == 'onebot_disconnected'
        channel.session = Session(Socket())
        assert (await channel.call('get_status', {}, timeout=.001))['error'] == 'onebot_timeout'
        assert not channel.session.pending
        task = asyncio.create_task(channel.call('get_status', {}))
        await asyncio.sleep(0)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        assert not channel.session.pending
        channel.session.pending = {str(i): asyncio.get_running_loop().create_future() for i in range(64)}
        assert (await channel.call('get_status', {}))['error'] == 'onebot_busy'

    asyncio.run(run())


def test_invalid_json_closes_and_clears_session():
    app, channel = make_app()
    with TestClient(app) as client:
        with client.websocket_connect('/ws', headers={
            'Authorization': 'Bearer test-token', 'x-self-id': '42',
        }) as ws:
            ws.send_text('{invalid')
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
    assert channel.session is None


def test_status_distinguishes_pending_heartbeat_and_stale_connection(monkeypatch):
    channel = ReverseOneBot()
    channel.session = Session(None)
    assert channel.status()["online_confirmed"] is False
    channel.session.connected_at = 0
    channel.session.online = True
    channel.session.status_at = 100
    monkeypatch.setattr("qq_hermes_bridge.onebot_reverse_ws.time.monotonic", lambda: 130)
    assert channel.status()["online_confirmed"] is True
    assert channel.status()["online"] is True
    monkeypatch.setattr("qq_hermes_bridge.onebot_reverse_ws.time.monotonic", lambda: 191)
    assert channel.status()["online"] is False
    assert channel.status()["heartbeat_stale"] is True


def test_missing_first_heartbeat_eventually_expires(monkeypatch):
    channel = ReverseOneBot()
    channel.session = Session(None, connected_at=100)
    monkeypatch.setattr("qq_hermes_bridge.onebot_reverse_ws.time.monotonic", lambda: 130)
    assert channel.status()["heartbeat_stale"] is False
    monkeypatch.setattr("qq_hermes_bridge.onebot_reverse_ws.time.monotonic", lambda: 191)
    assert channel.status()["online_confirmed"] is False
    assert channel.status()["heartbeat_stale"] is True


def test_observer_sees_connect_login_logout_disconnect_without_probes():
    app, channel = make_app()
    observed = []
    channel.on_status = observed.append
    with TestClient(app) as client:
        with client.websocket_connect('/ws', headers={
            'Authorization': 'Bearer test-token', 'x-self-id': '42',
        }) as ws:
            ws.send_json({'self_id': 42, 'post_type': 'meta_event', 'status': {'online': True}})
            ws.send_json({'self_id': 42, 'post_type': 'meta_event', 'status': {'online': False}})
            ws.send_json({'self_id': 42, 'post_type': 'message', 'message': []})
            # Existing test event starts an RPC; reading it synchronizes earlier heartbeats.
            ws.receive_json()
    assert [s['connected'] for s in observed] == [True, True, True, False]
    assert [s['online_confirmed'] for s in observed] == [False, True, True, False]
    assert [s['online'] for s in observed] == [False, True, False, False]


def test_observer_failure_does_not_break_socket():
    channel = ReverseOneBot()
    channel.on_status = lambda _: (_ for _ in ()).throw(OSError('invented'))
    channel._notify_status()
