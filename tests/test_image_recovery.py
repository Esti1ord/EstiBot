import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import image_recovery, media, media_fetch, vision


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def fetch(ref, resolve, handler, timeout=1, max_bytes=1024):
    return await image_recovery.fetch_image_with_recovery(
        ref, resolve=resolve, timeout=timeout, max_bytes=max_bytes,
        onebot_http_url="http://onebot.test", access_token="invented-token",
        allowed_content_types={"image/png"}, transport=httpx.MockTransport(handler),
    )


@pytest.mark.anyio
@pytest.mark.parametrize("old_status", [None, 302, 307, 401, 403, 404, 410])
async def test_file_only_and_expired_link_recover_once(old_status):
    ref = media.MediaRef(1, "image", "opaque.image", "https://cdn.test/old" if old_status else "")
    actions, downloads = [], []

    async def resolve(file_id):
        actions.append(file_id)
        return {"status": "ok", "retcode": 0, "data": {"url": "https://cdn.test/fresh", "file": "/private/not-read"}}

    def handler(request):
        downloads.append(request.url.path)
        assert "authorization" not in request.headers
        if request.url.path == "/old":
            return httpx.Response(old_status)
        return httpx.Response(200, headers={"content-type": "image/png"}, content=b"image")

    result = await fetch(ref, resolve, handler)
    assert result.status == "ok" and result.content == b"image"
    assert result.ref is ref
    assert actions == ["opaque.image"]
    assert downloads == (["/old", "/fresh"] if old_status else ["/fresh"])


@pytest.mark.anyio
@pytest.mark.parametrize("status,content_type,body", [
    (200, "image/png", b"ok"), (200, "image/png", b"oversize"),
    (200, "text/html", b"x"), (301, "image/png", b""), (500, "image/png", b""),
])
async def test_success_and_terminal_failures_never_resolve(status, content_type, body):
    async def resolve(_):
        pytest.fail("unnecessary get_image")
    ref = media.MediaRef(0, "image", "opaque.image", "https://cdn.test/image")
    await fetch(ref, resolve, lambda _: httpx.Response(status, headers={"content-type": content_type}, content=body), max_bytes=3)


@pytest.mark.anyio
@pytest.mark.parametrize("response", [
    None, [], {}, {"status": "failed", "retcode": 0, "data": {"url": "https://cdn.test/new"}},
    {"status": "ok", "retcode": 1, "data": {}},
    {"status": "ok", "retcode": 0, "data": {"file": "/private/file", "base64": "c2VjcmV0"}},
    {"status": "ok", "retcode": 0, "data": {"url": 5}},
    {"status": "ok", "retcode": 0, "data": {"url": "https://cdn.test/old"}},
])
async def test_bad_resolution_does_not_fetch_again(response):
    async def resolve(_):
        return response
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(403)
    result = await fetch(media.MediaRef(0, "image", "opaque.image", "https://cdn.test/old"), resolve, handler)
    assert result.error == "http_error" and calls == ["/old"]


@pytest.mark.anyio
@pytest.mark.parametrize("file_id", ["", "/private/file", "../file", "file://private", "base64://abc", "..", "a\\b"])
async def test_no_local_file_resolution(file_id):
    async def resolve(_):
        pytest.fail("must not ask NapCat for a path")
    result = await fetch(media.MediaRef(0, "image", file_id), resolve, lambda _: pytest.fail("unexpected download"))
    assert result.error == "missing_url"


@pytest.mark.anyio
async def test_resolution_error_is_fixed_and_cancellation_propagates():
    async def broken(_):
        raise RuntimeError("private payload")
    ref = media.MediaRef(0, "image", "opaque.image")
    result = await fetch(ref, broken, lambda _: pytest.fail("unexpected download"))
    assert result.error == "missing_url"
    async def cancelled(_):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        await fetch(ref, cancelled, lambda _: pytest.fail("unexpected download"))


@pytest.mark.anyio
async def test_total_deadline_cancels_resolution():
    finished = []
    async def resolve(_):
        try:
            await asyncio.Event().wait()
        finally:
            finished.append(True)
    result = await fetch(media.MediaRef(0, "image", "opaque.image"), resolve, lambda _: pytest.fail("unexpected download"), timeout=.02)
    assert result.error == "timeout" and finished == [True]


@pytest.mark.anyio
@pytest.mark.parametrize("route", ["direct", "context"])
async def test_runtime_fetch_stage_uses_recovery(monkeypatch, route):
    from test_reply_to_bot import load_bridge_module
    bridge = load_bridge_module()
    calls = []
    async def recovered(ref, **kwargs):
        calls.append(kwargs["resolve"])
        return media_fetch.MediaFetchResult(ref, "error", error="missing_url")
    monkeypatch.setattr(bridge.image_recovery, "fetch_image_with_recovery", recovered)
    monkeypatch.setattr(bridge, "log", lambda *a: None)
    prepared, failure, _ = await bridge.fetch_and_prepare_ocr_media(media.MediaRef(0, "image", "opaque.image"), vision.MockVisionProvider(), route=route)
    assert prepared is None and failure.error == "missing_url"
    assert calls == [bridge.resolve_onebot_image]


@pytest.mark.anyio
@pytest.mark.parametrize("fresh_url,content_type,content,expected", [
    ("file:///private/image", "image/png", b"ok", "unsupported_url_scheme"),
    ("https://cdn.test/new", "text/html", b"bad", "unsupported_content_type"),
    ("https://cdn.test/new", "image/png", b"oversize", "max_bytes_exceeded"),
])
async def test_refreshed_url_keeps_download_constraints(fresh_url, content_type, content, expected):
    async def resolve(_):
        return {"status": "ok", "retcode": 0, "data": {"url": fresh_url}}
    result = await fetch(media.MediaRef(0, "image", "opaque.image"), resolve,
                         lambda _: httpx.Response(200, headers={"content-type": content_type}, content=content), max_bytes=3)
    assert result.error == expected and result.content == b""


@pytest.mark.anyio
async def test_original_and_refreshed_download_share_deadline(monkeypatch):
    calls = []
    async def download(ref, **kwargs):
        calls.append(ref.url)
        if len(calls) == 1:
            await asyncio.sleep(.02)
            return media_fetch.MediaFetchResult(ref, "error", status_code=403, error="http_error")
        await asyncio.Event().wait()
    async def resolve(_):
        return {"status": "ok", "retcode": 0, "data": {"url": "https://cdn.test/new"}}
    monkeypatch.setattr(media_fetch, "fetch_onebot_image", download)
    result = await fetch(media.MediaRef(0, "image", "opaque.image", "https://cdn.test/old"), resolve, None, timeout=.08)
    assert result.error == "timeout" and len(calls) == 2


@pytest.mark.anyio
@pytest.mark.parametrize("reverse", [True, False])
async def test_runtime_get_image_transport(monkeypatch, reverse):
    from test_reply_to_bot import load_bridge_module
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", reverse)
    monkeypatch.setattr(bridge, "ONEBOT_ACCESS_TOKEN", "invented-token")
    monkeypatch.setattr(bridge, "ONEBOT_HTTP_URL", "http://onebot.test")
    expected = {"status": "ok", "retcode": 0, "data": {"url": "https://cdn.test/image"}}
    async def call(action, params, **kwargs):
        assert action == "get_image" and params == {"file": "opaque.image"}
        assert kwargs["timeout"] == 3
        return expected
    def handler(request):
        assert request.url.path == "/get_image" and request.method == "POST"
        assert json.loads(request.content) == {"file": "opaque.image"}
        assert request.headers["authorization"] == "Bearer invented-token"
        return httpx.Response(200, json=expected)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "call", call)
    monkeypatch.setattr(bridge.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    assert await bridge.resolve_onebot_image("opaque.image") == expected


@pytest.mark.anyio
@pytest.mark.parametrize('status', [302, 307])
async def test_redirect_location_never_followed_and_fresh_url_stays_constrained(status):
    calls = []
    resolutions = []
    ref = media.MediaRef(0, 'image', 'opaque.image', 'http://onebot.test/old')
    async def resolve(file_id):
        resolutions.append(file_id)
        return {'status': 'ok', 'retcode': 0, 'data': {'url': 'https://cdn.test/fresh'}}
    def handler(request):
        calls.append(str(request.url))
        if request.url.path == '/old':
            assert request.headers['authorization'] == 'Bearer invented-token'
            return httpx.Response(status, headers={'location': 'http://127.0.0.1/never-follow'})
        assert request.url.host == 'cdn.test'
        assert 'authorization' not in request.headers
        return httpx.Response(200, headers={'content-type': 'image/png'}, content=b'new')
    result = await fetch(ref, resolve, handler)
    assert result.status == 'ok' and result.ref is ref
    assert len(calls) == 2 and resolutions == ['opaque.image']


@pytest.mark.anyio
async def test_repeated_redirect_stops_after_single_refresh():
    resolutions = []
    downloads = []
    async def resolve(file_id):
        resolutions.append(file_id)
        return {'status': 'ok', 'retcode': 0, 'data': {'url': 'https://cdn.test/new'}}
    def handler(request):
        downloads.append(request.url.path)
        return httpx.Response(307, headers={'location': 'https://cdn.test/other'})
    result = await fetch(media.MediaRef(0, 'image', 'opaque.image', 'https://cdn.test/old'), resolve, handler)
    assert result.error == 'redirect_not_followed'
    assert downloads == ['/old', '/new'] and len(resolutions) == 1
