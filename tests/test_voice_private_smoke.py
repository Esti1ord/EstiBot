import asyncio
import io
import json
import wave

import httpx
from fastapi import FastAPI

from qq_hermes_bridge.voice_private_smoke import Probe, router


class Transport:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or {"status": "ok", "retcode": 0, "data": {"message_id": 42}}
        self.online = True

    def status(self):
        return {"online": self.online}

    async def call(self, action, params):
        self.calls.append((action, params))
        return self.result


def prepare(root):
    (root / "private-smoke.json").write_text(json.dumps({"user_id": 123456}))
    (root / "smoke").mkdir()
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\0\0" * 1600)
    (root / "smoke/short.wav").write_bytes(data.getvalue())


def test_status_disabled_missing_audio_and_offline_never_send(tmp_path):
    transport = Transport()
    probe = Probe(tmp_path, transport)
    assert not probe.status()["configured"]
    assert asyncio.run(probe.run("send", "short"))["status"] == "disabled"
    prepare(tmp_path)
    assert asyncio.run(probe.run("send", "numbers"))["status"] == "audio_unavailable"
    transport.online = False
    assert asyncio.run(probe.run("send", "short"))["status"] == "offline"
    assert not transport.calls


def test_private_only_one_send_and_own_receipt_recall(tmp_path):
    prepare(tmp_path)
    transport = Transport()
    probe = Probe(tmp_path, transport)

    async def run():
        results = await asyncio.gather(probe.run("send", "short"), probe.run("send", "short"))
        assert {r["status"] for r in results} == {"sent", "already_attempted"}
        assert transport.calls[0][0] == "send_private_msg"
        payload = transport.calls[0][1]
        assert set(payload) == {"user_id", "message"} and payload["user_id"] == 123456
        assert len(payload["message"]) == 1 and payload["message"][0]["type"] == "record"
        assert (await probe.run("recall", "short"))["status"] == "recalled"
        assert transport.calls[-1] == ("delete_msg", {"message_id": 42})
        assert (await probe.run("send", "short"))["status"] == "already_attempted"

    asyncio.run(run())
    receipt = tmp_path / "private-short.json"
    assert receipt.stat().st_mode & 0o777 == 0o600
    assert "base64" not in receipt.read_text()


def test_timeout_missing_receipt_and_rejection_never_retry(tmp_path):
    prepare(tmp_path)
    results = [
        {"status": "failed", "retcode": -1, "error": "onebot_timeout"},
        {"status": "ok", "retcode": 0, "data": {}},
        {"status": "failed", "retcode": 1200},
    ]
    for result, expected in zip(results, ("uncertain", "uncertain", "rejected")):
        transport = Transport(result)
        probe = Probe(tmp_path, transport)
        assert asyncio.run(probe.run("send", "short"))["status"] == expected
        # A new process/probe must respect the durable marker too.
        restarted = Probe(tmp_path, transport)
        assert asyncio.run(restarted.run("send", "short"))["status"] == "already_attempted"
        assert len(transport.calls) == 1
        (tmp_path / "private-short.json").unlink()


def test_changed_peer_cannot_recall_previous_receipt(tmp_path):
    prepare(tmp_path)
    transport = Transport()
    probe = Probe(tmp_path, transport)
    assert asyncio.run(probe.run("send", "short"))["status"] == "sent"
    (tmp_path / "private-smoke.json").write_text('{"user_id": 654321}')
    assert asyncio.run(probe.run("recall", "short"))["status"] == "no_recallable_receipt"
    assert len(transport.calls) == 1


def test_route_requires_loopback_nonempty_token_and_fixed_actions(tmp_path):
    prepare(tmp_path)
    transport = Transport()
    app = FastAPI()
    configured_token = "secret"
    app.include_router(router(Probe(tmp_path, transport), lambda: configured_token))

    async def run():
        nonlocal configured_token
        url = "/voice/private-smoke"
        local = httpx.ASGITransport(app=app, client=("127.0.0.1", 123))
        async with httpx.AsyncClient(transport=local, base_url="http://test") as client:
            assert (await client.get(url)).status_code == 401
            client.headers["Authorization"] = "Bearer secret"
            response = await client.get(url)
            assert response.json()["configured"]
            assert "123456" not in response.text
            assert (await client.post(url + "/send_group_msg/short")).json()["status"] == "invalid_request"
            assert (await client.post(url + "/send/unknown")).json()["status"] == "invalid_request"
            configured_token = ""
            assert (await client.get(url)).status_code == 401
            configured_token = "secret"
        remote = httpx.ASGITransport(app=app, client=("192.0.2.1", 123))
        async with httpx.AsyncClient(transport=remote, base_url="http://test",
                                     headers={"Authorization": "Bearer secret"}) as client:
            assert (await client.post(url + "/send/short")).status_code == 401
        assert not transport.calls

    asyncio.run(run())


def test_interruption_leaves_marker_before_dispatch(tmp_path):
    prepare(tmp_path)

    class CancelledTransport(Transport):
        async def call(self, action, params):
            assert json.loads((tmp_path / "private-short.json").read_text())["status"] == "uncertain"
            raise asyncio.CancelledError

    async def run():
        try:
            await Probe(tmp_path, CancelledTransport()).run("send", "short")
        except asyncio.CancelledError:
            pass
        transport = Transport()
        assert (await Probe(tmp_path, transport).run("send", "short"))["status"] == "already_attempted"
        assert not transport.calls

    asyncio.run(run())
