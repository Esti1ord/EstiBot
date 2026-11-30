import asyncio
import io
import json
import threading
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from qq_hermes_bridge import song_cover, voice_output


def test_character_song_prefers_full_length_vinyl_not_preview_or_mashup():
    query = '《Staple Stable》 戦場ヶ原ひたぎ'
    title = 'staple stable-斋藤千和(战场原黑仪) 黑胶试听 hi-res'
    assert song_cover.candidate_score(query, title=title, duration=279) == 104
    for duration in (45, 89, None):
        assert song_cover.candidate_score(query, title=title, duration=duration) is None
    assert song_cover.candidate_score(query, title='【偽物語】二言目 × staple stable【化物語】', duration=279) is None


def test_song_spelling_normalization(monkeypatch):
    monkeypatch.setattr(song_cover, '_OPENCC', None)
    assert song_cover._norm('東戰戦場齋斎櫻桜語実暁楽涙恋偽化') == '东战战场斋斋樱樱语实晓乐泪恋伪化'
    for query in ('鹿乃 AIRONI', '《あいろに》 鹿乃'):
        assert song_cover.candidate_score(query, title='アイロニ（反语）- 鹿乃') == 100
    assert song_cover.candidate_score('《stable stable》', title='staple stable - 斎藤千和') == 100
    assert song_cover.candidate_score('《stable stable》', title='table tennis - 斎藤千和') is None


def test_cover_penalty_requires_title_evidence_and_respects_requested_singer():
    score = song_cover.candidate_score
    assert score('《アイロニ》 鹿乃', title='アイロニ 翻唱 - 鹿乃') == 94
    assert score('《アイロニ》 鹿乃', title='アイロニ 翻唱', extra='鹿乃') == 50
    assert score('《アイロニ》', title='アイロニ 翻唱 - 鹿乃') == 50


def test_speaker_recording_gets_no_studio_quality_bonus():
    query = '《挪威的森林》 伍佰'
    assert song_cover.candidate_score(query, title='在百万豪装录音棚大声听 伍佰《挪威的森林》【hi-res】') == 65
    assert song_cover.candidate_score(query, title='伍佰《挪威的森林》无损纯享') == 128


class SearchOpener:
    def __init__(self, respond):
        self.respond = respond
        self.keywords = []

    def open(self, url, data=None, **kwargs):
        keyword = parse_qs(data.decode())['s'][0] if data else parse_qs(urlsplit(url).query)['keyword'][0]
        self.keywords.append(keyword)
        return io.BytesIO(json.dumps(self.respond(keyword)).encode())


def test_bili_ranks_tagged_utaite_cd_above_plain_track(monkeypatch):
    items = [dict(bvid='BV1d14y1g7ZV', title='[4K Hi-Res] アイロニ（反语）- 鹿乃', tag='翻唱', duration=253),
             dict(bvid='BV1234567890', title='鹿乃 - アイロニ', duration=282)]
    opener = SearchOpener(lambda keyword: {'data': {'result': [dict(item, typename='音乐综合') for item in items]}})
    monkeypatch.setattr(song_cover, '_bili_opener', lambda: opener)
    ranked = song_cover._bili_search(song_cover._parse_query('《アイロニ》 鹿乃'))
    assert [(score, item['bvid']) for score, item in ranked] == [(128, 'BV1d14y1g7ZV'), (110, 'BV1234567890')]
    assert len(opener.keywords) == 1


@pytest.mark.parametrize('provider', ['bili', 'netease'])
def test_title_only_search_merges_unique_results(monkeypatch, provider):
    parsed = song_cover._parse_query('《Staple Stable》 戦場ヶ原ひたぎ')
    fallback = 'staple stable 无损' if provider == 'bili' else 'staple stable'

    def respond(keyword):
        titles = ['staple stable - 斋藤千和']
        if keyword == fallback:
            titles.append('staple stable - 斋藤千和 黑胶试听 hi-res')
        if provider == 'bili':
            return {'data': {'result': [dict(title=title, duration='4:39', bvid=f'BV{index:010d}')
                                        for index, title in enumerate(titles, 1)]}}
        return {'result': {'songs': [dict(name=title, duration=279000, id=index)
                                     for index, title in enumerate(titles, 1)]}}

    opener = SearchOpener(respond)
    if provider == 'bili':
        monkeypatch.setattr(song_cover, '_bili_opener', lambda: opener)
        ranked = song_cover._bili_search(parsed)
    else:
        monkeypatch.setattr(song_cover.request, 'build_opener', lambda *args: opener)
        ranked = song_cover._netease_search(parsed)
    assert parsed['raw'] in opener.keywords[:-1]
    assert opener.keywords[-1] == fallback and opener.keywords.count(fallback) == 1
    assert [score for score, _ in ranked] == [104, 86]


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


def test_classical_scoring_filters_light_orchestra_and_demotes_recitation_and_hifi_demos():
    score = song_cover.candidate_score
    assert score('《托塞利小夜曲》 托塞利', title='托塞利小夜曲', artist='新时代轻音乐团', structured=True) is None
    recitation = score('《小夜曲》 舒伯特', title='舒伯特 小夜曲 德语范读与示唱 Ständchen Schubert')
    vocal = score('《小夜曲》 舒伯特', title='弗洛雷兹演唱舒伯特艺术歌曲小夜曲Standchen')
    speaker_demo = score('《小夜曲》 舒伯特', title='【DS的HiFi精选】蔡琴《月光小夜曲》无损录制', artist='aperionaudio音响')
    assert vocal is not None and recitation is not None and speaker_demo is not None
    assert vocal > recitation > speaker_demo


def test_bili_search_refreshes_cookie_once_on_412(monkeypatch):
    from urllib.error import HTTPError
    resets = []
    calls = []

    class FlakyOpener:
        def open(self, url, data=None, **kwargs):
            calls.append(url)
            if len(calls) == 1:
                raise HTTPError(url, 412, 'Precondition Failed', {}, None)
            return io.BytesIO(json.dumps({
                'code': 0,
                'data': {'result': [dict(bvid='BV1aaDwY4ECy', title='无损音质 戴玉强&殷秀梅《桑塔·露琪亚》', duration='5:01', typename='音乐综合')]},
            }).encode())

    opener = FlakyOpener()
    monkeypatch.setattr(song_cover, '_bili_opener', lambda: opener)
    monkeypatch.setattr(song_cover, '_reset_bili_opener', lambda: resets.append(1))
    ranked = song_cover._bili_search(song_cover._parse_query('《桑塔露琪亚》'))
    assert len(resets) == 1
    assert ranked and ranked[0][1]['bvid'] == 'BV1aaDwY4ECy'


def test_candidate_source_budget_excludes_caller_processing_time(monkeypatch):
    monkeypatch.setattr(song_cover, '_bili_search', lambda parsed: [
        (120, {'bvid': 'BV1p2421M758'}),
        (118, {'bvid': 'BV1aaDwY4ECy'}),
    ])
    monkeypatch.setattr(song_cover, '_ytdlp_download_url', lambda url, track_key, **kw: (b'raw', track_key))
    seen = []
    for _, track_key in song_cover.iter_song_candidates('《桑塔露琪亚》', max_candidates=2, deadline_s=0.15):
        seen.append(track_key)
        time.sleep(0.20)
    assert seen == ['bili:BV1p2421M758', 'bili:BV1aaDwY4ECy']
