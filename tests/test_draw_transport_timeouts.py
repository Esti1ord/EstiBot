"""Real loopback HTTP timing; invented pixels only, no provider or QQ calls."""
import asyncio
import base64
import contextlib
import io
import json
import time

import httpx
import pytest
from PIL import Image

from qq_hermes_bridge import draw_command, image_generation


def image_payload():
    output = io.BytesIO()
    Image.new('RGB', (16, 16), 'green').save(output, format='PNG')
    return json.dumps({'data': [{'b64_json': base64.b64encode(output.getvalue()).decode()}]}).encode()


@contextlib.asynccontextmanager
async def endpoint(mode):
    tasks, requests = set(), []
    async def handle(reader, writer):
        tasks.add(asyncio.current_task())
        try:
            headers = await reader.readuntil(b'\r\n\r\n')
            length = next(int(line.split(b':', 1)[1]) for line in headers.split(b'\r\n')
                          if line.lower().startswith(b'content-length:'))
            requests.append(json.loads(await reader.readexactly(length)))
            if mode == 'headers_stall':
                await asyncio.Event().wait()
            payload = image_payload()
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: '
                         + str(len(payload)).encode() + b'\r\n\r\n')
            await writer.drain()
            if mode == 'body_stall':
                await asyncio.Event().wait()
            if mode == 'disconnect':
                return
            step = max(1, len(payload) // 8)
            for start in range(0, len(payload), step):
                await asyncio.sleep(.05)
                writer.write(payload[start:start+step])
                await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()
            tasks.discard(asyncio.current_task())
    server = await asyncio.start_server(handle, '127.0.0.1', 0)
    try:
        yield f'http://127.0.0.1:{server.sockets[0].getsockname()[1]}', requests
    finally:
        server.close()
        pending = list(tasks)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        await server.wait_closed()


def configure(monkeypatch, base, **kwargs):
    monkeypatch.setenv('DRAW_TIMEOUT_TEST_KEY', 'invented')
    monkeypatch.setattr(image_generation.model_usage, 'record', lambda *a, **kw: None)
    route = image_generation.Route(base, 'DRAW_TIMEOUT_TEST_KEY', 'invented-image-model')
    return image_generation.Client(route, route, **kwargs)


def test_progress_resets_inactivity_and_group_owner_waits_for_completion(monkeypatch):
    async def run():
        async with endpoint('progress') as (base, requests):
            client = configure(monkeypatch, base, image_read_timeout=.2)
            owner = draw_command.SingleFlight()
            assert client.image_timeout is None and owner.timeout is None
            results = []
            async def process(job):
                results.append(await client.generate('invented scene'))
            async def failed(job, reason):
                pytest.fail(reason)
            event = {'group_id': 1, 'user_id': 2, 'message_id': 3}
            started = time.monotonic()
            assert owner.submit(event, 0, process, failed) == 'accepted'
            await asyncio.sleep(.25)
            assert owner.active is not None
            assert owner.submit({**event, 'message_id': 4}, 0, process, failed) == 'busy'
            await asyncio.wait_for(owner.task, 3)
            assert time.monotonic() - started > .2
            assert len(requests) == len(results) == 1 and owner.active is None
            with Image.open(io.BytesIO(results[0])) as image:
                assert image.size == (16, 16)
            await owner.close()
    asyncio.run(run())


@pytest.mark.parametrize('mode,reason,stage', [
    ('headers_stall', 'timeout', 'response_headers'),
    ('body_stall', 'timeout', 'response_body'),
    ('disconnect', 'transport_error', 'response_body'),
])
def test_stalled_or_broken_connection_fails_once_with_safe_stage(monkeypatch, mode, reason, stage):
    async def run():
        async with endpoint(mode) as (base, requests):
            client = configure(monkeypatch, base, image_read_timeout=.08)
            with pytest.raises(image_generation.GenerationError) as error:
                await asyncio.wait_for(client.generate('invented scene'), 3)
            assert str(error.value) == reason and error.value.stage == stage
            assert len(requests) == 1
    asyncio.run(run())


@pytest.mark.parametrize('error,stage', [(httpx.ConnectTimeout, 'connect'),
                                      (httpx.WriteTimeout, 'request_write'),
                                      (httpx.PoolTimeout, 'connection_pool')])
def test_connection_timeouts_are_distinct_from_waiting_for_image(monkeypatch, error, stage):
    def handler(request):
        assert request.extensions['timeout'] == {'connect': 10, 'read': 300, 'write': 30, 'pool': 10}
        raise error('private provider diagnostic')
    client = configure(monkeypatch, 'https://provider.test', transport=httpx.MockTransport(handler))
    with pytest.raises(image_generation.GenerationError) as caught:
        asyncio.run(client.generate('invented scene'))
    assert str(caught.value) == 'timeout' and caught.value.stage == stage


def test_shutdown_cancels_waiting_generation_and_releases_owner(monkeypatch):
    async def run():
        async with endpoint('headers_stall') as (base, requests):
            client = configure(monkeypatch, base)
            owner = draw_command.SingleFlight()
            async def process(job):
                await client.generate('invented scene')
            async def failed(*args):
                pytest.fail('shutdown must not report or retry a cancelled job')
            owner.submit({'group_id': 1, 'message_id': 2, 'user_id': 3}, 0, process, failed)
            async with asyncio.timeout(3):
                while not requests:
                    await asyncio.sleep(.01)
                await owner.close()
            assert owner.active is None and owner.task is None and len(requests) == 1
    asyncio.run(run())
