import httpx
import pytest

from qq_hermes_bridge import media, media_fetch, page_fetch


@pytest.mark.anyio
@pytest.mark.parametrize(('url', 'fake', 'real', 'error'), [
    ('https://multimedia.nt.qq.com.cn/download?id=1', '198.18.0.16', '43.139.252.171', ''),
    ('https://evil.test/img.png', '198.18.0.46', '10.0.0.8', 'unsafe_address'),
])
async def test_image_uses_verified_fake_ip(monkeypatch, url, fake, real, error):
    host = httpx.URL(url).host
    def answer(request):
        assert request.url.params['name'] == host
        records = [{'type': 1, 'data': real}] if request.url.params['type'] == '1' else []
        return httpx.Response(200, json={'Status': 0, 'Answer': records})

    async def send(self, request):
        assert not error
        assert request.url.host == fake
        assert request.headers['host'] == request.extensions['sni_hostname'] == host
        return httpx.Response(200, headers={'content-type': 'image/png'}, content=b'image')

    verify = page_fetch._verify_fake_ip_host_via_doh
    monkeypatch.setattr(page_fetch, '_verify_fake_ip_host_via_doh', lambda host, **kw: verify(host, transport=httpx.MockTransport(answer), **kw))
    monkeypatch.setattr(media_fetch.socket, 'getaddrinfo', lambda host, port, **kw: [(None, None, None, None, (fake, port))])
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', send)
    result = await media_fetch.fetch_onebot_image(media.MediaRef(index=0, type='image', url=url),
        onebot_http_url='http://onebot.local', timeout=1, max_bytes=1024, allowed_content_types={'image/png'})
    assert result.error == error
    assert result.content == (b'' if error else b'image')


@pytest.mark.anyio
@pytest.mark.parametrize('host', ['127.0.0.1', '10.0.0.2', '169.254.169.254', '[::1]'])
async def test_external_private_literal_is_rejected_even_with_mock_transport(host):
    ref = media.MediaRef(index=0, type='image', url=f'http://{host}:8070/image.png')
    result = await media_fetch.fetch_onebot_image(ref, onebot_http_url=f'http://{host}:8071',
        timeout=1, max_bytes=1024, allowed_content_types={'image/png'},
        transport=httpx.MockTransport(lambda request: pytest.fail('unsafe request was sent')))
    assert result.error == 'unsafe_address'


@pytest.mark.anyio
@pytest.mark.parametrize(('url', 'address', 'expected'), [
    ('https://images.example.test:8443/image.png', '10.0.0.4', 'unsafe_address'),
    ('https://images.example.test:8443/image.png', '8.8.8.8', ''),
    ('http://127.0.0.1:8070/image.png', None, ''),
])
async def test_live_transport_validates_and_pins_dns_except_for_onebot(monkeypatch, url, address, expected):
    dns_calls, requests = [], []

    def resolve(host, port, **kwargs):
        dns_calls.append((host, port))
        return [(None, None, None, None, (address, port))]

    async def send(self, request):
        requests.append(request)
        return httpx.Response(200, headers={'content-type': 'image/png'}, content=b'image')

    monkeypatch.setattr(media_fetch.socket, 'getaddrinfo', resolve)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, 'handle_async_request', send)
    result = await media_fetch.fetch_onebot_image(media.MediaRef(index=0, type='image', url=url),
        onebot_http_url='http://127.0.0.1:8070', access_token='onebot-token', timeout=1,
        max_bytes=1024, allowed_content_types={'image/png'})
    assert result.error == expected
    assert dns_calls == ([('images.example.test', 8443)] if address else [])
    if expected:
        assert not requests
    elif address:
        assert requests[0].url.host == address
        assert requests[0].headers['host'] == 'images.example.test:8443'
        assert requests[0].extensions['sni_hostname'] == 'images.example.test'
        assert 'authorization' not in requests[0].headers
    else:
        assert requests[0].headers['authorization'] == 'Bearer onebot-token'


@pytest.mark.anyio
async def test_fetch_onebot_image_downloads_url_with_same_origin_auth_header():
    requests = []
    ref = media.MediaRef(index=0, type="image", file_id="abc.image", url="http://onebot.local/media/abc.png")

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "image/png"}, content=b"png-bytes")

    result = await media_fetch.fetch_onebot_image(
        ref,
        onebot_http_url="http://onebot.local",
        access_token="secret-token",
        timeout=1,
        max_bytes=1024,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(handler),
    )

    assert result.status == "ok"
    assert result.content == b"png-bytes"
    assert result.content_type == "image/png"
    assert result.source_host == "onebot.local"
    assert requests[0].headers["authorization"] == "Bearer secret-token"


@pytest.mark.anyio
async def test_fetch_onebot_image_does_not_send_token_to_different_origin():
    requests = []
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/a.jpg")

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "image/jpeg"}, content=b"jpg")

    result = await media_fetch.fetch_onebot_image(
        ref,
        onebot_http_url="http://onebot.local",
        access_token="secret-token",
        timeout=1,
        max_bytes=1024,
        allowed_content_types={"image/jpeg"},
        transport=httpx.MockTransport(handler),
    )

    assert result.status == "ok"
    assert "authorization" not in requests[0].headers


@pytest.mark.anyio
async def test_fetch_onebot_image_rejects_unsupported_scheme_before_request():
    ref = media.MediaRef(index=0, type="image", url="file:///tmp/a.png")

    result = await media_fetch.fetch_onebot_image(
        ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=1024,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(lambda request: pytest.fail("request should not be sent")),
    )

    assert result.status == "error"
    assert result.error == "unsupported_url_scheme"
    assert result.content == b""


@pytest.mark.anyio
async def test_fetch_onebot_image_rejects_non_image_content_type():
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/not-image")

    result = await media_fetch.fetch_onebot_image(
        ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=1024,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(lambda request: httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=b"<html>")),
    )

    assert result.status == "error"
    assert result.error == "unsupported_content_type"
    assert result.content_type == "text/html"
    assert result.content == b""


@pytest.mark.anyio
async def test_fetch_onebot_image_enforces_declared_and_streamed_byte_limits():
    declared_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/declared.png")
    declared = await media_fetch.fetch_onebot_image(
        declared_ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=4,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(lambda request: httpx.Response(200, headers={"content-type": "image/png", "content-length": "5"}, content=b"")),
    )
    assert declared.status == "error"
    assert declared.error == "max_bytes_exceeded"

    streamed_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/streamed.png")
    streamed = await media_fetch.fetch_onebot_image(
        streamed_ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=4,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(lambda request: httpx.Response(200, headers={"content-type": "image/png"}, content=b"12345")),
    )
    assert streamed.status == "error"
    assert streamed.error == "max_bytes_exceeded"
    assert streamed.content == b""


@pytest.mark.anyio
async def test_fetch_onebot_image_accepts_six_to_sixteen_mib_and_rejects_above():
    expanded_limit = 16 * 1024 * 1024
    accepted_body = b"x" * (6 * 1024 * 1024 + 1)
    accepted_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/accepted.png")
    accepted = await media_fetch.fetch_onebot_image(
        accepted_ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=expanded_limit,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                headers={"content-type": "image/png"},
                content=accepted_body,
            )
        ),
    )

    rejected_ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/rejected.png")
    rejected = await media_fetch.fetch_onebot_image(
        rejected_ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=expanded_limit,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                headers={"content-type": "image/png"},
                content=b"x" * (expanded_limit + 1),
            )
        ),
    )

    assert accepted.status == "ok"
    assert accepted.content == accepted_body
    assert rejected.status == "error"
    assert rejected.error == "max_bytes_exceeded"
    assert rejected.content == b""


@pytest.mark.anyio
async def test_fetch_onebot_image_refuses_redirects():
    ref = media.MediaRef(index=0, type="image", url="https://cdn.example.test/a.png")

    result = await media_fetch.fetch_onebot_image(
        ref,
        onebot_http_url="http://onebot.local",
        timeout=1,
        max_bytes=1024,
        allowed_content_types={"image/png"},
        transport=httpx.MockTransport(lambda request: httpx.Response(302, headers={"location": "https://other.example/a.png"})),
    )

    assert result.status == "error"
    assert result.error == "redirect_not_followed"
    assert result.status_code == 302


def test_media_ref_log_summary_redacts_file_id_and_url_by_default():
    ref = media.MediaRef(index=2, type="image", file_id="very-sensitive-file-id", url="https://cdn.example.test/path/a.png?token=secret")

    summary = media_fetch.media_ref_log_summary(ref)

    assert summary == {
        "type": "image",
        "index": 2,
        "has_file_id": True,
        "has_url": True,
        "file_id_hash": media_fetch.short_hash("very-sensitive-file-id"),
        "url_host": "cdn.example.test",
    }
    assert "very-sensitive-file-id" not in str(summary)
    assert "token=secret" not in str(summary)
