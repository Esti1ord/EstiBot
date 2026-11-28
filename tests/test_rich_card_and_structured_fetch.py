import asyncio
import base64
import json
import time

import httpx
import pytest

from qq_hermes_bridge import group_file_reader as files
from qq_hermes_bridge.message_content import extract_public_urls
from qq_hermes_bridge.page_fetch import PageFetchConfig, SafePageFetcher


def segment(kind, **data):
    return {'type': kind, 'data': data}


def test_card_urls_are_ordered_bounded_and_deduplicated():
    card = {'meta': {'detail_1': {'qqdocurl': 'https://b23.tv/abc', 'jumpUrl': 'https://example.org/video'}}}
    message = [segment('reply', url='https://ignored.org'), segment('json', data=json.dumps(card)),
               segment('share', source_url='https://example.org/share'),
               segment('markdown', content={'content': '[a](https://example.org/md)后文 https://example.org/raw'}),
               segment('text', text='https://b23.tv/abc https://example.org/text。）'),
               segment('xml', data='<msg><item webViewUrl="https://example.org/xml"/></msg>')]
    expected = ('https://b23.tv/abc', *(f'https://example.org/{name}' for name in ('video', 'share', 'md', 'raw', 'text', 'xml')))
    assert extract_public_urls(message) == expected
    assert extract_public_urls(message, limit=2) == expected[:2]
    assert extract_public_urls(message, limit=0) == ()


def public(host, port, **kwargs):
    return [(2, 1, 6, '', ('93.184.216.34', port))]


def private(host, port, **kwargs):
    return [(2, 1, 6, '', ('127.0.0.1', port))]


def fetch(url, handler, *, resolver=public, chars=8000, **kwargs):
    fetcher = SafePageFetcher(PageFetchConfig(enabled=True, max_excerpt_chars=chars),
                              transport=httpx.MockTransport(handler), resolver=resolver)
    return fetcher.fetch(url, '', deadline=time.monotonic() + 5, readable=True, **kwargs)


def test_bilibili_short_link_and_pagination():
    video = 'BV1xx411c7mD'
    calls = []

    def handle(request):
        calls.append(str(request.url))
        if request.url.host == 'b23.tv':
            return httpx.Response(302, headers={'location': 'https://www.bilibili.com/video/' + video})
        return httpx.Response(200, json={'code': 0, 'data': {'title': '测试', 'owner': {'name': '作者'},
            'bvid': video, 'pubdate': 60000, 'duration': 12, 'stat': {'view': 123},
            'desc': 'a' * 520 + 'needle' + 'b' * 500, 'pages': [{'part': '第一'}, {'part': '第二'}]}})

    url = 'https://b23.tv/abc123'
    full = fetch(url, handle)
    assert calls == [url, 'https://api.bilibili.com/x/web-interface/view?bvid=' + video]
    assert full.ok and full.published_at == '1970-01-02'
    assert all(value in full.excerpt for value in ('测试', '作者', '播放 123', '12 秒', '第二'))
    page = fetch(url, handle, chars=300, offset=10, find='needle')
    assert page.match_found and page.offset == full.excerpt.index('needle') - 240
    assert page.total_chars == full.total_chars and page.next_offset == page.offset + 300
    assert page.excerpt == full.excerpt[page.offset:page.next_offset]


@pytest.mark.parametrize(('path', 'resource', 'snippet', 'date'), [
    ('', '', 'readme body', '2024-03-02'), ('/issues/42', '/issues/42', 'issue body', '2024-02-01'),
    ('/pull/42', '/pulls/42', 'issue body', '2024-02-01'), ('/blob/main/app.py', None, 'print(42)', '')])
def test_github(path, resource, snippet, date):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if resource is None:
            return httpx.Response(200, text='print(42)')
        if request.url.path.endswith('/readme'):
            return httpx.Response(200, json={'content': base64.b64encode(b'readme body').decode()})
        if not path:
            return httpx.Response(200, json={'full_name': 'owner/repo', 'description': 'test repo', 'pushed_at': date + 'T12:00:00Z'})
        return httpx.Response(200, json={'title': '#42', 'state': 'open', 'body': snippet, 'created_at': date, 'labels': [{'name': 'bug'}]})

    result = fetch('https://github.com/owner/repo' + path, handler)
    expected = ['https://raw.githubusercontent.com/owner/repo/main/app.py'] if resource is None else ['https://api.github.com/repos/owner/repo' + resource]
    if not path:
        expected.append(expected[0] + '/readme')
    assert calls == expected
    assert result.ok and snippet in result.excerpt and result.published_at == date


@pytest.mark.parametrize('blocked_host', ['', 'api.github.com', 'github.com'])
def test_fallback_and_independent_dns_checks(blocked_host):
    calls = []

    def handle(request):
        calls.append(request.url.host)
        if request.url.host == 'api.github.com':
            return httpx.Response(404)
        return httpx.Response(200, headers={'content-type': 'text/html'}, text='<p>fallback</p>')

    result = fetch('https://github.com/owner/repo', handle, resolver=lambda host, port, **kw:
                   (private if host == blocked_host else public)(host, port))
    if blocked_host == 'github.com':
        assert result.error_type == 'unsafe_address' and not calls
    else:
        assert result.ok and result.excerpt == 'fallback'
        assert calls == (['github.com'] if blocked_host else ['api.github.com', 'github.com'])


def pdf_bytes():
    stream = b'BT /F1 12 Tf 10 100 Td (Test PDF page) Tj ET\n'
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'endstream']
    result, offsets = bytearray(b'%PDF-1.4\n'), []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(b'%d 0 obj\n' % index + obj + b'\nendobj\n')
    start = len(result)
    result.extend(b'xref\n0 6\n0000000000 65535 f \n')
    for offset in offsets:
        result.extend(b'%010d 00000 n \n' % offset)
    return bytes(result) + b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % start


def read(reader, **args):
    return json.loads(asyncio.run(reader.execute({'file': 1, **args})))


def make_reader(name, handler, *, size=None, resolver=public, **kwargs):
    event = dict(group_id=7, message_id=123, message=[segment('file', name=name, size=size, url='https://files.example/share')])
    return files.GroupFileReader(files.records_for_event(event, [], 7), group_id=7, resolver=resolver,
                                 fetcher_transport=httpx.MockTransport(handler), **kwargs)


@pytest.mark.parametrize(('name', 'payload', 'snippet'), [('notes.txt', b'hello password=secret', 'hello [REDACTED]'),
    ('app.py', b'print(42)', 'print(42)'), ('document.pdf', pdf_bytes(), 'Test PDF page'),
    ('table.csv', '姓名,编号'.encode('gb18030'), '姓名,编号')])
def test_file_cache_and_recall(name, payload, snippet):
    calls, recalled = [], set()
    reader = make_reader(name, lambda request: calls.append(request) or httpx.Response(200, content=payload),
                         available=lambda mid: mid not in recalled)
    assert reader.catalog()[0] == dict(file=1, name=name, size=None, relation='current', readable=True)
    assert snippet in read(reader)['text']
    assert read(reader, offset=1)['text'].startswith(snippet[1:]) and len(calls) == 1
    recalled.add('123')
    assert read(reader)['error'] == 'recalled'


@pytest.mark.parametrize(('name', 'size', 'resolver', 'error'), [('a.txt', files.MAX_FILE_BYTES + 1, public, 'too_large'),
    ('a.zip', None, public, 'unsupported_file'), ('a.exe', None, public, 'unsupported_file'), ('a.txt', None, private, 'unsafe_address')])
def test_file_preflight(name, size, resolver, error):
    calls = []
    reader = make_reader(name, lambda req: calls.append(req), size=size, resolver=resolver)
    assert read(reader)['error'] == error and calls == []


def test_file_stream_without_declared_size_is_bounded():
    reader = make_reader('a.txt', lambda req: httpx.Response(200, stream=httpx.ByteStream(b'x' * (files.MAX_FILE_BYTES + 1))))
    assert read(reader)['error'] == 'too_large'


@pytest.mark.parametrize('target', ['/download', 'https://private.example/file', 'http://127.0.0.1/file'])
def test_redirect_rechecks_file_destination(target):
    requests, resolved = [], []

    def resolver(host, port, **kwargs):
        resolved.append(host)
        return (private if host == 'private.example' else public)(host, port)

    def handle(request):
        requests.append(str(request.url))
        if request.url.path == '/share':
            return httpx.Response(302, headers={'location': target})
        return httpx.Response(200, text='downloaded')

    result = read(make_reader('notes.txt', handle, resolver=resolver))
    if target == '/download':
        assert result['text'] == 'downloaded'
        assert requests == ['https://files.example/share', 'https://files.example/download']
        assert resolved == ['files.example', 'files.example']
    else:
        assert result['error'] == 'unsafe_address' and requests == ['https://files.example/share']


def test_file_text_redacts_provider_and_environment_secrets(monkeypatch):
    monkeypatch.setenv('SAMPLE_API_KEY', 'configured-value')
    assert files._extract('notes.txt', b'tvly-0123456789_- configured-value') == '[REDACTED] [REDACTED]'


def test_lazy_reply_scope_and_base64_resolution():
    event = dict(group_id=7, message=[segment('reply', id=123)])
    context = [dict(message_id=123, text='[文件：app.py；正文未读取]'), dict(group_id=8, message_id=111, text='[文件]')]
    records = files.records_for_event(event, context, 7)
    assert len(records) == 1 and records[0].relation == 'reply'
    calls = []

    async def resolve(group_id, file_id, busid, timeout):
        calls.append((group_id, file_id, busid))
        return {'data': {'base64': 'Y29kZQ=='}}

    for group in (8, 7):
        async def hydrate(mid):
            assert mid == '123'
            return {'data': dict(group_id=group, message_id=123, message=[segment('onlinefile', fileName='app.py', file_id='abc', busid=2)])}

        reader = files.GroupFileReader(records, group_id=7, fetch_message=hydrate, resolve_file_url=resolve)
        result = read(reader)
        if group == 8:
            assert result['error'] == 'scope_mismatch' and calls == []
        else:
            assert result['text'] == 'code' and calls == [(7, 'abc', 2)]
