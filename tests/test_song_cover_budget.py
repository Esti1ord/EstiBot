import asyncio
import threading
import time

import httpx
import pytest

from qq_hermes_bridge import song_cover, voice_output


@pytest.mark.parametrize('error', ['', 'unsafe_address', 'dns_error'])
def test_redirect_host_requires_verified_fake_ip(monkeypatch, error):
    monkeypatch.setattr(song_cover.socket, 'getaddrinfo', lambda host, port, **kw: [(None, None, None, None, ('198.18.0.16', port))])
    monkeypatch.setattr(song_cover.page_fetch, '_verify_fake_ip_host_via_doh', lambda host: error)
    assert song_cover._is_public_host('audio.bilivideo.com', 443) == (not error)


def test_failed_downloads_share_attempt_budget_across_sources(monkeypatch):
    attempted = []
    monkeypatch.setattr(song_cover, '_bili_search', lambda parsed: [(100, {'bvid': 'test'})])
    monkeypatch.setattr(song_cover, '_netease_search', lambda parsed: [(100, {'id': 1})])

    def bili(*args, **kwargs):
        attempted.append('bili')
        raise OSError('download failed')

    def netease(item):
        attempted.append('netease')

    def soundcloud(parsed, proxy):
        attempted.append('soundcloud-1')
        yield None
        attempted.append('soundcloud-2')
        yield b'raw', 'sc:42'

    monkeypatch.setattr(song_cover, '_ytdlp_download_url', bili)
    monkeypatch.setattr(song_cover, '_netease_fetch_item', netease)
    monkeypatch.setattr(song_cover, '_soundcloud_candidates', soundcloud)
    with pytest.raises(ValueError, match='^voice:not_found$'):
        list(song_cover.iter_song_candidates('invented song', max_attempts=3))
    assert attempted == ['bili', 'netease', 'soundcloud-1']
    assert list(song_cover.iter_song_candidates('invented song')) == [(b'raw', 'sc:42')]


def test_slow_download_returns_at_deadline_without_starting_more_work(monkeypatch):
    release, started, finished = threading.Event(), threading.Event(), threading.Event()
    source_lock = threading.Lock()
    monkeypatch.setattr(song_cover, '_SOURCE_WORK', source_lock)
    monkeypatch.setattr(song_cover, '_bili_search', lambda parsed: [(100, {'bvid': 'test'})])
    monkeypatch.setattr(song_cover, '_netease_search', lambda parsed: pytest.fail('started another search'))

    def download(*args, **kwargs):
        started.set()
        release.wait(3)
        finished.set()
        return b'late', 'bili:test'

    monkeypatch.setattr(song_cover, '_ytdlp_download_url', download)
    try:
        before = time.monotonic()
        with pytest.raises(ValueError, match='^voice:not_found$'):
            list(song_cover.iter_song_candidates('invented song', deadline_s=0.1))
        assert time.monotonic() - before < 1
        assert started.is_set() and not finished.is_set()
        with pytest.raises(ValueError, match='^voice:not_found$'):
            list(song_cover.iter_song_candidates('invented song'))
    finally:
        release.set()
    assert source_lock.acquire(timeout=1)
    source_lock.release()


@pytest.mark.parametrize(('payload', 'expected'), [
    ({'status': 'unavailable'}, 'unavailable'),
    ({'detail': 'unavailable'}, 'unavailable'),
    ({'detail': {'reason': 'unavailable'}}, 'unavailable'),
    ({'reason': 'unavailable'}, 'unavailable'),
    ({'status': 'busy'}, 'busy'),
    (None, 'busy'),
])
def test_singing_503_distinguishes_unavailable_from_busy(payload, expected):
    def send(request):
        assert request.url.path == '/sing'
        return httpx.Response(503, json=payload) if payload else httpx.Response(503, text='bad gateway')

    client = voice_output.Client(voice_output.Settings(enabled=True), transport=httpx.MockTransport(send))
    assert asyncio.run(client.sing('invented song')).status == expected
