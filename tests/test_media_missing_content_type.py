import asyncio
from io import BytesIO

import httpx
import pytest
from PIL import Image
from qq_hermes_bridge import media, media_fetch


@pytest.mark.parametrize('fmt,mime', [('PNG', 'image/png'), ('JPEG', 'image/jpeg'), ('GIF', 'image/gif'), ('WEBP', 'image/webp')])
def test_missing_content_type_uses_bounded_image_signature(fmt, mime):
    data = BytesIO()
    Image.new('RGB', (2, 2)).save(data, format=fmt)
    ref = media.MediaRef(0, 'image', 'opaque', 'https://cdn.test/image')
    result = asyncio.run(media_fetch.fetch_onebot_image(ref, timeout=1, max_bytes=2048,
        onebot_http_url='', allowed_content_types={mime}, transport=httpx.MockTransport(
            lambda _: httpx.Response(200, content=data.getvalue()))))
    assert result.status == 'ok' and result.content_type == mime
    assert result.content == data.getvalue()


@pytest.mark.parametrize('body,headers,cap,expected', [
    (b'<html>not image</html>', {}, 1024, 'unsupported_content_type'),
    (b'\x89PNG\r\n\x1a\nxxxx', {}, 5, 'max_bytes_exceeded'),
    (b'\x89PNG\r\n\x1a\n', {'content-length': '5000'}, 1024, 'max_bytes_exceeded'),
    (b'\x89PNG\r\n\x1a\n', {'content-type': 'text/html'}, 1024, 'unsupported_content_type'),
    (b'GIF89a', {}, 1024, 'unsupported_content_type'),
])
def test_sniffing_preserves_type_and_byte_rejections(body, headers, cap, expected):
    result = asyncio.run(media_fetch.fetch_onebot_image(
        media.MediaRef(0, 'image', 'opaque', 'https://cdn.test/image'), timeout=1,
        max_bytes=cap, onebot_http_url='', allowed_content_types={'image/png'},
        transport=httpx.MockTransport(lambda _: httpx.Response(200, headers=headers, content=body))))
    assert result.error == expected and result.content == b''
