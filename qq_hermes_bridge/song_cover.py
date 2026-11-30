"""Live source acquisition, relevance verification and cover mixing for the voice worker."""
from __future__ import annotations

from concurrent.futures import Future
from contextlib import redirect_stderr, redirect_stdout
from difflib import SequenceMatcher
import hashlib
import html
import http.cookiejar
import io
import json
import logging
import math
import os
from pathlib import Path
import re
import socket
import tempfile
import threading
import time
import unicodedata
from urllib import error, parse, request
import wave

import numpy as np

from . import page_fetch
from .voice_output import MAX_AUDIO_BYTES, MAX_AUDIO_SECONDS

try:
    import opencc as _opencc_mod
    _OPENCC = _opencc_mod.OpenCC('t2s')
except Exception:
    _OPENCC = None

_T2S_SRC = '澤鄧陳張學戀愛樂風雲夢淚語聲電動環鳥島時間歲華倫傑國粵詞曲譜鋼琴專輯現場無損純音樂試聽鈴聲說唱維茲爾發開門見過後裏體會頭長書車馬魚頁飛飯飲館駅點齊齒龍龜'
_T2S_DST = '泽邓陈张学恋爱乐风云梦泪语声电动环鸟岛时间岁华伦杰国粤词曲谱钢琴专辑现场无损纯音乐试听铃声说唱维兹尔发开门见过后里体会头长书车马鱼页飞饭饮馆驿点齐齿龙龟'
_T2S_SRC += '東戰戦齋斎櫻桜実暁楽涙恋偽化'
_T2S_DST += '东战战斋斋樱樱实晓乐泪恋伪化'
assert len(_T2S_SRC) == len(_T2S_DST)
_T2S_TABLE = str.maketrans(_T2S_SRC, _T2S_DST)

_MAX_SOURCE = 18 * 1024 * 1024
_SOURCE_WORK = threading.Lock()
_SOURCE_CONTEXT = threading.local()
_MIN_TRACK_SECONDS = 50.0
_MAX_TRACK_SECONDS = 420.0
_UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

_STOPWORDS = frozenset({
    '音乐', '歌曲', '原唱', '原唱版', '官方', '完整版', '高音质', '无损', '无损音质', '纯享', '纯享版',
    '唱一首', '来一首', '点一首', '点歌', '唱个', '来首', '唱首',
    'audio', 'official', 'music', 'video', 'mv', 'lyrics', 'lyric', 'hd', 'hq', 'flac', 'hires', 'ver', 'version',
})
_MODIFIERS = frozenset({
    'live', '现场', '现场版', '演唱会', '音乐节', '翻唱', '翻唱版', 'cover',
    '伴奏', '伴奏版', '纯伴奏', '纯音乐', 'instrumental', 'karaoke', 'dj', 'dj版', 'remix',
})
_INST_RE = re.compile(
    r'伴奏|纯音乐|纯伴奏|无人声|消音|卡拉ok|instrumental|off\s*vocal|backing\s*track|karaoke|'
    r'钢琴|指弹|吉他谱|吉他版|ギターカバー|电贝司|贝斯版|鼓谱|动态谱|动态鼓谱|完整示范|tab谱|'
    r'八音盒|唢呐|古筝|二胡|竹笛|口琴|小提琴|大提琴|\bpiano\b|\bcello\b|\bviolin\b|music\s*box|'
    r'guitar\s*cover|drum\s*cover|bass\s*cover|演奏|轻音乐',
    re.I,
)
_JUNK_RE = re.compile(
    r'教程|教学|教唱|乐理|解析|解说|评测|锐评|采访|花絮|reaction|串烧|合集|盘点|全收录|精选\d+首|歌单|'
    r'混剪|剪辑|\bmad\b|\bamv\b|movie\s*edit|剧情版|台词版|原声台词|名场面|'
    r'鬼畜|人力vocaloid|左右声道|铃声|歌切|未学会|如何在网易云|'
    r'【[^】]+】[^【】]*[×✕][^【】]*【[^】]+】|双声道|同步率',
    re.I,
)
_BAD_BILI_TYPES = frozenset({
    '演奏', '音乐教学', '影视剪辑', 'mad·amv', '短片·手书·配音', '手机游戏',
    '单机游戏', '网络游戏', '电子竞技', '搞笑', '鬼畜调教', '音mad', '人力vocaloid', '宅舞',
})
_PV_PENALTY_RE = re.compile(r'动画pv|电影pv|宣传片|预告|✖|清唱|acappella|a\s*cappella|范读|示唱|朗诵', re.I)
_REMIX_RE = re.compile(r'\bdj\b|dj版|\bremix\b|慢摇|喊麦|夜店|蹦迪|bootleg|mashup|填词版', re.I)
_FAKE_ORIG_RE = re.compile(r'[（(【\[]\s*原唱\s*[:：]?\s*[^）)】\]]+[）)】\]]')
_COVER_RE = re.compile(r'翻唱|\bcover\b|女声版|男声版|粤语版|中文版|日文版|英文版|合唱|填词|翻弹', re.I)
_LIVE_RE = re.compile(r'\blive\b|现场|演唱会|音乐节|\bmama\b', re.I)
_QUALITY_RE = re.compile(r'无损|hi-?res|flac|纯享|音频可视化|official|官方|录音棚|自投稿|原创歌曲|原盘', re.I)
_SPEAKER_REC_RE = re.compile(r'大声听|外放|音响试听|百万豪装|耳机试听|车载|hifi精选|音响', re.I)

_BILI_LOCK = threading.Lock()
_BILI_JAR: http.cookiejar.CookieJar | None = None
_BILI_READY_AT = 0.0
_ALLOWED_REDIRECT_SUFFIXES = (
    'music.163.com', '.music.126.net', '.163.com',
    'bilibili.com', '.bilibili.com', '.bilivideo.com', '.hdslb.com',
)


def _is_public_host(host: str, port: int) -> bool:
    addresses, _ = page_fetch._addresses_are_public(host, port, socket.getaddrinfo)
    return bool(addresses)


class _SafeRedirectHandler(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        hops = getattr(req, '_safe_redirects', 0) + 1
        if hops > 4:
            raise ValueError('redirect_limit')
        target = parse.urljoin(req.full_url, newurl)
        parsed = parse.urlsplit(target)
        host = (parsed.hostname or '').lower()
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        if (parsed.scheme not in {'http', 'https'} or parsed.username or parsed.password
                or not any(host == suffix or (suffix.startswith('.') and host.endswith(suffix))
                           for suffix in _ALLOWED_REDIRECT_SUFFIXES)
                or not _is_public_host(host, port)):
            raise ValueError('unsafe_redirect')
        redirected = super().redirect_request(req, fp, code, msg, headers, target)
        if redirected is not None:
            redirected._safe_redirects = hops
        return redirected


def _norm(value: str) -> str:
    cleaned = html.unescape(re.sub(r'<[^>]+>', '', value or ''))
    cleaned = unicodedata.normalize('NFKC', cleaned)
    if _OPENCC is not None:
        cleaned = _OPENCC.convert(cleaned)
    cleaned = cleaned.translate(_T2S_TABLE).casefold()
    return re.sub(r'\s+', ' ', cleaned).strip()


def _compact(value: str) -> str:
    return re.sub(r'[^a-z0-9\u3040-\u30ff\u3400-\u9fff]+', '', _norm(value))


def _key(value: str) -> str:
    return hashlib.sha256(_norm(value).encode()).hexdigest()[:24]


class SongCache:
    def __init__(self, cache_dir, limit=40):
        self._lock = threading.Lock()
        self.directory = Path(cache_dir).resolve()
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.directory.chmod(0o700)
        self.limit = int(limit)
        if self.limit < 1:
            raise ValueError('voice:cache_limit')
        index = self.directory / 'index.json'
        self.entries = json.loads(index.read_bytes()) if index.exists() else {}
        scrubbed = False
        for key, entry in self.entries.items():
            entry.setdefault('key', key)
            if 'track_key' in entry:
                entry.pop('track_key', None)
                scrubbed = True
            if len(entry.get('queries', ())) > 64:
                entry['queries'] = entry['queries'][-64:]
                scrubbed = True
        self._trim()
        if scrubbed:
            self._save()
        for wav_path in self.directory.glob('*.wav'):
            if re.fullmatch(r'[0-9a-f]{24}', wav_path.stem) and wav_path.stem not in self.entries:
                wav_path.unlink()

    def _write(self, name, data):
        with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as temp:
            try:
                temp.write(data)
                temp.close()
                os.replace(temp.name, self.directory / name)
            finally:
                Path(temp.name).unlink(missing_ok=True)

    def _save(self):
        self._write('index.json', json.dumps(self.entries).encode())

    def _get_by_hash_unlocked(self, key: str):
        entry = self.entries.get(key)
        if entry is None:
            return None
        try:
            data = (self.directory / (key + '.wav')).read_bytes()
        except FileNotFoundError:
            del self.entries[key]
            self._save()
            return None
        entry.update(last_used=time.time(), uses=entry['uses'] + 1)
        self._save()
        return data

    def _bind_unlocked(self, query: str, key: str):
        alias = _key(query)
        for entry in self.entries.values():
            if alias in entry['queries']:
                entry['queries'].remove(alias)
        queries = self.entries[key]['queries']
        queries.append(alias)
        if len(queries) > 64:
            del queries[:-64]
        self._save()

    def get_by_query(self, query):
        key = _key(query)
        with self._lock:
            for entry_key, entry in list(self.entries.items()):
                if key in entry['queries']:
                    return self._get_by_hash_unlocked(entry.get('key') or entry_key)
            return None

    def get_by_track(self, track_key):
        with self._lock:
            return self._get_by_hash_unlocked(_key(track_key))

    def bind(self, query, track_key):
        with self._lock:
            self._bind_unlocked(query, _key(track_key))

    def put(self, query, track_key, wav_bytes):
        key = _key(track_key)
        name = key + '.wav'
        with self._lock:
            self._write(name, wav_bytes)
            entry = self.entries.setdefault(key, dict(key=key, file=name, queries=[], uses=0))
            entry.pop('track_key', None)
            entry.update(last_used=time.time(), uses=entry['uses'] + 1)
            self._bind_unlocked(query, key)
            self._trim()

    def _trim(self):
        evicted = []
        while len(self.entries) > self.limit:
            oldest = min(self.entries, key=lambda item: (self.entries[item]['last_used'], self.entries[item]['uses']))
            del self.entries[oldest]
            evicted.append(oldest)
        if evicted:
            self._save()
        for old in evicted:
            (self.directory / (old + '.wav')).unlink(missing_ok=True)


def _tokenize(text: str) -> list[str]:
    parts = re.split(r'[\s\-—–/|｜·・:：,，、《》「」『』【】\[\]()（）"\'“”‘’!！?？~～]+', _norm(text))
    tokens = []
    for part in parts:
        token = _compact(part)
        if token and token not in _STOPWORDS and token not in tokens:
            tokens.append(token)
    non_mod = [tok for tok in tokens if tok not in _MODIFIERS]
    return non_mod or tokens


def _parse_query(query: str) -> dict:
    norm_q = _norm(query)
    bracket = re.search(r'[《「『]([^》」』]+)[》」』]', norm_q)
    core_title = _compact(bracket.group(1)) if bracket else ''
    remainder = (norm_q[:bracket.start()] + ' ' + norm_q[bracket.end():]) if bracket else norm_q
    tokens = _tokenize(remainder)
    if core_title:
        tokens = [tok for tok in tokens if tok != core_title]
    search_q = re.sub(r'[《》「」『』]+', ' ', norm_q)
    search_q = re.sub(r'^(唱一首|来一首|点一首|点歌|唱首|来首)\s*', '', search_q).strip()
    return {
        'raw': search_q or norm_q,
        'raw_core_title': bracket.group(1).strip() if bracket else '',
        'core_title': core_title,
        'tokens': tokens,
        'allow_inst': bool(_INST_RE.search(norm_q)),
        'allow_live': bool(_LIVE_RE.search(norm_q)),
        'allow_cover': bool(_COVER_RE.search(norm_q) or _REMIX_RE.search(norm_q)),
    }


def _kana_to_hiragana(text: str) -> str:
    return ''.join(chr(ord(char) - 0x60) if 'ァ' <= char <= 'ヶ' else char for char in text)


_ROMAJI = {
    prefix + vowel: kana for prefix, row in zip(
        ('', 'k', 'g', 's', 'z', 't', 'd', 'n', 'h', 'b', 'p', 'm', 'r'),
        ('あいうえお', 'かきくけこ', 'がぎぐげご', 'さしすせそ', 'ざじずぜぞ', 'たちつてと',
         'だぢづでど', 'なにぬねの', 'はひふへほ', 'ばびぶべぼ', 'ぱぴぷぺぽ', 'まみむめも', 'らりるれろ'),
    ) for vowel, kana in zip('aiueo', row)
}
_ROMAJI.update(shi='し', chi='ち', tsu='つ', fu='ふ', ji='じ', ya='や', yu='ゆ', yo='よ', wa='わ', wo='を')
_ROMAJI.update({prefix + vowel: base + small
                for prefix, base in zip(('ky', 'gy', 'sh', 'sy', 'j', 'zy', 'ch', 'ty', 'ny', 'hy', 'by', 'py', 'my', 'ry'),
                                        'きぎししじじちちにひびぴみり')
                for vowel, small in zip('auo', 'ゃゅょ')})


def _romaji_to_hiragana(token: str) -> str:
    result = []
    while token:
        if token.startswith('n') and (len(token) == 1 or token[1] not in 'aiueoy'):
            result.append('ん')
            token = token[1:]
        elif len(token) > 1 and token[0] == token[1] and token[0] not in 'aiueo':
            result.append('っ')
            token = token[1:]
        else:
            syllable = next((token[:size] for size in (3, 2, 1) if token[:size] in _ROMAJI), '')
            if not syllable:
                return ''
            result.append(_ROMAJI[syllable])
            token = token[len(syllable):]
    return ''.join(result)


def _has_token(token: str, norm_text: str, compact_text: str) -> bool:
    if not token:
        return False
    if token.isascii() and len(token) <= 3:
        return bool(re.search(rf'(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])', norm_text))
    if token in compact_text:
        return True
    if not token.isascii():
        return _kana_to_hiragana(token) in _kana_to_hiragana(compact_text)
    if token.isalpha():
        phonetic = _romaji_to_hiragana(token)
        if len(phonetic) >= 2 and phonetic in _kana_to_hiragana(compact_text):
            return True
    if len(token) >= 6:
        words = re.findall(r'[a-z0-9]+|[^\W_a-z0-9]+', norm_text)
        for start in range(len(words)):
            span = ''
            for index in range(start, len(words)):
                word = words[index]
                if not word.isascii() or len(span) + len(word) > len(token) + 1:
                    break
                span += word
                if len(span) >= len(token) - 1 and SequenceMatcher(None, token, span).ratio() >= 0.84:
                    return True
    return False


def candidate_score(
    query: str | dict,
    *,
    title: str,
    artist: str = '',
    extra: str = '',
    duration: float | None = None,
    structured: bool = False,
) -> int | None:
    parsed = query if isinstance(query, dict) else _parse_query(query)
    if not parsed['core_title'] and not parsed['tokens']:
        return None
    if duration is not None and not (_MIN_TRACK_SECONDS <= float(duration) <= _MAX_TRACK_SECONDS):
        return None
    norm_title = _norm(title)
    norm_artist = _norm(artist)
    norm_extra = _norm(extra)
    if not norm_title:
        return None
    inspect_meta = f'{norm_title} {norm_artist} {norm_extra}'
    if _JUNK_RE.search(norm_title) or ('试听' in norm_title and (duration is None or float(duration) < 90)):
        return None
    if not parsed['allow_inst'] and _INST_RE.search(inspect_meta):
        return None
    if not parsed['allow_cover'] and (_REMIX_RE.search(norm_title) or _FAKE_ORIG_RE.search(title or '')):
        return None

    clean_title = _norm(_FAKE_ORIG_RE.sub(' ', title or ''))
    compact_title = _compact(clean_title)
    norm_meta = norm_artist if structured else f'{norm_artist} {norm_extra}'.strip()
    compact_meta = _compact(norm_meta)
    norm_all = f'{clean_title} {norm_meta}'.strip()
    compact_all = _compact(norm_all)

    core = parsed['core_title']
    tokens = parsed['tokens']
    score = 100
    if core:
        if not _has_token(core, clean_title, compact_title):
            return None
        if tokens:
            target_norm = norm_meta if structured else norm_all
            target_compact = compact_meta if structured else compact_all
            matched = sum(_has_token(tok, target_norm, target_compact) for tok in tokens)
            needed = len(tokens) if len(tokens) <= 2 else math.ceil(0.75 * len(tokens))
            if matched < needed:
                if len(core) < 2 or (core.isascii() and len(core) < 4):
                    return None
                score = 86 + 6 * matched
    else:
        title_hits = sum(_has_token(tok, clean_title, compact_title) for tok in tokens)
        min_title_hits = 2 if len(tokens) >= 4 and all(tok.isascii() for tok in tokens[:2]) else 1
        if title_hits < min_title_hits:
            return None
        if structured and len(tokens) >= 2 and not any(_has_token(tok, norm_meta, compact_meta) for tok in tokens):
            return None
        all_hits = sum(_has_token(tok, norm_all, compact_all) for tok in tokens)
        needed = len(tokens) if len(tokens) <= 3 else math.ceil(0.75 * len(tokens))
        if all_hits < needed:
            return None

    if _SPEAKER_REC_RE.search(f'{norm_title} {norm_artist}'):
        score -= 45
    elif _QUALITY_RE.search(inspect_meta):
        score += 18
    if _PV_PENALTY_RE.search(norm_title):
        score -= 28
    primary = core or tokens[0]
    if f'《{primary}》' in norm_title or clean_title == primary:
        score += 10
    if _COVER_RE.search(norm_title):
        if parsed['allow_cover']:
            score += 18
        else:
            requested_artist = any(_has_token(tok, norm_artist, _compact(norm_artist)) or
                                   (core and _has_token(tok, clean_title, compact_title)) for tok in tokens)
            score -= 6 if requested_artist else 50
    if not parsed['allow_live'] and _LIVE_RE.search(inspect_meta):
        score -= 38
    elif parsed['allow_live'] and _LIVE_RE.search(inspect_meta):
        score += 32
    return score


def _parse_duration(value) -> float | None:
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    if isinstance(value, str) and ':' in value:
        parts = value.strip().split(':')
        if 2 <= len(parts) <= 3 and all(part.isdigit() for part in parts):
            total = 0
            for part in parts:
                total = total * 60 + int(part)
            return float(total)
    return None


def _decoded_duration(data: bytes, *, min_seconds: float = _MIN_TRACK_SECONDS) -> float:
    import av
    with av.open(io.BytesIO(data)) as source:
        duration = 0.0
        for frame in source.decode(audio=0):
            duration += frame.samples / frame.sample_rate
            if duration >= min_seconds + 5.0:
                return duration
    return duration


def _long_enough(data: bytes, *, expected_seconds: float | None = None) -> bool:
    duration = _decoded_duration(data, min_seconds=max(_MIN_TRACK_SECONDS, (expected_seconds or 0.0) * 0.72))
    if duration < _MIN_TRACK_SECONDS:
        return False
    if expected_seconds and expected_seconds >= 90.0 and duration < expected_seconds * 0.72:
        return False
    return True


def _source_timeout(limit: float) -> float:
    remaining = getattr(_SOURCE_CONTEXT, 'deadline', math.inf) - time.monotonic()
    if remaining <= 0:
        raise TimeoutError('voice:timeout')
    return min(limit, remaining)


def _search_keywords(parsed, ranked, initial, fallback_suffix=''):
    for keyword in initial:
        yield keyword
        if sum(score >= 100 for score, _ in ranked) >= 2:
            return
    core = parsed['raw_core_title']
    if core and core != parsed['raw']:
        yield core + fallback_suffix
    if not ranked:
        kana_parts = [_romaji_to_hiragana(tok) or tok if tok.isascii() and tok.isalpha() and len(tok) >= 4 else tok
                      for tok in parsed['raw'].split()]
        kana_query = ' '.join(kana_parts)
        if kana_query != parsed['raw']:
            yield ''.join(chr(ord(c) + 0x60) if '\u3041' <= c <= '\u3096' else c for c in kana_query)
            if not ranked:
                yield kana_query


def _netease_search(parsed: dict) -> list[tuple[int, dict]]:
    opener = request.build_opener(request.ProxyHandler({}), _SafeRedirectHandler())
    opener.addheaders = [('Referer', 'https://music.163.com/'), ('User-Agent', _UA)]
    ranked = []
    seen = set()
    for keyword in _search_keywords(parsed, ranked, [parsed['raw']]):
        form = parse.urlencode(dict(s=keyword, type=1, limit=10)).encode()
        with opener.open('https://music.163.com/api/search/get/web', form, timeout=_source_timeout(5)) as response:
            songs = (json.loads(response.read(512 * 1024)).get('result') or {}).get('songs') or []
        for song in songs[:10]:
            if song.get('fee') in {1, 4} or not song.get('id') or song['id'] in seen:
                continue
            dur = (song.get('duration') or 0) / 1000.0 if song.get('duration') else None
            artists = '/'.join(a.get('name', '') for a in song.get('artists', ()) if isinstance(a, dict))
            album = (song.get('album') or {}).get('name') or ''
            sc = candidate_score(parsed, title=song.get('name') or '', artist=artists, extra=album,
                                 duration=dur, structured=True)
            if sc is not None:
                seen.add(song['id'])
                ranked.append((sc, {**song, '_dur': dur, '_opener': opener}))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked


def _netease_fetch_item(song: dict) -> tuple[bytes, str] | None:
    sid = int(song['id'])
    opener = song['_opener']
    deadline = time.monotonic() + _source_timeout(12)
    buf = bytearray()
    with opener.open(f'https://music.163.com/song/media/outer/url?id={sid}.mp3', timeout=_source_timeout(6)) as response:
        ctype = response.headers.get('Content-Type', '')
        size = int(response.headers.get('Content-Length') or 0)
        if 'text/' in ctype or size > _MAX_SOURCE:
            return None
        while True:
            if time.monotonic() > deadline:
                return None
            chunk = response.read(min(65536, _MAX_SOURCE + 1 - len(buf)))
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > _MAX_SOURCE:
                return None
    data = bytes(buf)
    if len(data) >= 500_000 and _long_enough(data, expected_seconds=song.get('_dur')):
        return data, f'netease:{sid}'
    return None


def _reset_bili_opener() -> None:
    global _BILI_JAR, _BILI_READY_AT
    with _BILI_LOCK:
        _BILI_JAR, _BILI_READY_AT = None, 0.0


def _bili_opener() -> request.OpenerDirector:
    global _BILI_JAR, _BILI_READY_AT
    now = time.monotonic()
    with _BILI_LOCK:
        if _BILI_JAR is None or now - _BILI_READY_AT > 1800:
            jar = http.cookiejar.CookieJar()
            opener = request.build_opener(request.ProxyHandler({}), _SafeRedirectHandler(), request.HTTPCookieProcessor(jar))
            opener.addheaders = [('User-Agent', _UA), ('Referer', 'https://search.bilibili.com/')]
            with opener.open('https://www.bilibili.com/', timeout=_source_timeout(5)) as resp:
                resp.read(4096)
            _BILI_JAR, _BILI_READY_AT = jar, now
        opener = request.build_opener(request.ProxyHandler({}), _SafeRedirectHandler(), request.HTTPCookieProcessor(_BILI_JAR))
        opener.addheaders = [('User-Agent', _UA), ('Referer', 'https://search.bilibili.com/')]
        return opener


def _bili_search(parsed: dict) -> list[tuple[int, dict]]:
    opener = _bili_opener()
    refreshed = False
    seen_bvids: set[str] = set()
    ranked: list[tuple[int, dict]] = []
    keywords = [f"{parsed['raw']} 无损 纯享", f"{parsed['raw']} 无损", parsed['raw']] if not parsed['allow_live'] else [parsed['raw']]

    def fetch_page(qs: str) -> dict | None:
        nonlocal opener, refreshed
        url = f'https://api.bilibili.com/x/web-interface/search/type?{qs}'
        for _ in range(2):
            try:
                with opener.open(url, timeout=_source_timeout(5)) as resp:
                    payload = json.loads(resp.read(768 * 1024))
                if payload.get('code') == -412 and not refreshed:
                    refreshed = True
                    _reset_bili_opener()
                    opener = _bili_opener()
                    continue
                return payload
            except error.HTTPError as exc:
                if exc.code == 412 and not refreshed:
                    refreshed = True
                    _reset_bili_opener()
                    opener = _bili_opener()
                    continue
                return None
            except TimeoutError:
                if getattr(_SOURCE_CONTEXT, 'deadline', math.inf) <= time.monotonic():
                    raise
                return None
            except (error.URLError, OSError, json.JSONDecodeError):
                return None
        return None

    for keyword in _search_keywords(parsed, ranked, keywords, '' if parsed['allow_live'] else ' 无损'):
        qs = parse.urlencode({'search_type': 'video', 'keyword': keyword, 'page': 1})
        payload = fetch_page(qs)
        if not isinstance(payload, dict):
            continue
        items = (payload.get('data') or {}).get('result') or []
        for item in items[:16]:
            bvid = str(item.get('bvid') or '').strip()
            if not re.fullmatch(r'BV[0-9A-Za-z]{10}', bvid) or bvid in seen_bvids:
                continue
            typename = _norm(item.get('typename') or '')
            if not parsed['allow_inst'] and typename in _BAD_BILI_TYPES:
                continue
            seen_bvids.add(bvid)
            dur = _parse_duration(item.get('duration'))
            extra = f"{item.get('tag') or ''} {(item.get('description') or '')[:240]}"
            sc = candidate_score(parsed, title=item.get('title') or '', artist=item.get('author') or '',
                                 extra=extra, duration=dur, structured=False)
            if sc is not None:
                if typename == '音乐综合':
                    sc += 10
                elif typename == '动画综合':
                    sc -= 15
                ranked.append((sc, {'bvid': bvid, 'duration': dur}))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return ranked


def _ytdlp_download_url(url: str, track_key: str, *, proxy: str, timeout: int = 10) -> tuple[bytes, str] | None:
    from yt_dlp import YoutubeDL

    def check_size(progress):
        _source_timeout(timeout)
        if progress.get('downloaded_bytes', 0) > _MAX_SOURCE:
            raise ValueError('voice:size')
        if (progress.get('elapsed') or 0) > timeout * 2.2:
            raise TimeoutError('voice:timeout')

    logger = logging.Logger('song-download', logging.CRITICAL + 1)
    with tempfile.TemporaryDirectory() as directory:
        options = dict(
            proxy=proxy, socket_timeout=_source_timeout(timeout), quiet=True, no_warnings=True,
            noplaylist=True, playlist_items='1', logger=logger, ignoreerrors=False,
            retries=2, fragment_retries=2, extractor_retries=1, noprogress=True,
            fixup='never', cachedir=False, format='bestaudio[filesize<18M]/bestaudio',
            max_filesize=_MAX_SOURCE, progress_hooks=[check_size],
            outtmpl=str(Path(directory) / 'audio.%(ext)s'),
        )
        with YoutubeDL(options) as downloader:
            downloader.download([url])
        files = [p for p in Path(directory).glob('audio.*') if p.is_file() and not p.name.endswith('.part')]
        if not files:
            return None
        data = files[0].read_bytes()
        if 0 < len(data) <= _MAX_SOURCE and _long_enough(data):
            return data, track_key
    return None


def _soundcloud_candidates(parsed: dict, proxy: str):
    from yt_dlp import YoutubeDL

    logger = logging.Logger('song-sc-search', logging.CRITICAL + 1)
    options = dict(proxy=proxy, socket_timeout=_source_timeout(8), quiet=True, no_warnings=True, noplaylist=True,
                   extract_flat='in_playlist', logger=logger, ignoreerrors=True, retries=0, cachedir=False)
    with YoutubeDL(options) as downloader:
        info = downloader.extract_info(f"scsearch6:{parsed['raw']}", download=False) or {}
    scored = []
    for entry in info.get('entries') or ():
        if not entry or not entry.get('url'):
            continue
        raw_url = str(entry['url'])
        parsed_url = parse.urlsplit(raw_url)
        sc_host = (parsed_url.hostname or '').lower()
        if (parsed_url.scheme != 'https' or parsed_url.username or parsed_url.password
                or not (sc_host == 'soundcloud.com' or sc_host.endswith('.soundcloud.com'))):
            continue
        dur = _parse_duration(entry.get('duration'))
        sc = candidate_score(parsed, title=entry.get('title') or '',
                             artist=entry.get('uploader') or entry.get('channel') or '',
                             duration=dur, structured=False)
        if sc is not None:
            scored.append((sc, entry))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    for _, entry in scored[:2]:
        try:
            raw_url = str(entry['url'])
            raw_id = str(entry.get('id') or '')
            track_id = raw_id if re.fullmatch(r'[0-9]{1,20}', raw_id) else _key(raw_url)[:12]
            fetched = _ytdlp_download_url(raw_url, f'sc:{track_id}', proxy=proxy, timeout=9)
        except Exception:
            fetched = None
        yield fetched


def _source_call(deadline, operation, *args, **kwargs):
    result = Future()

    def run():
        _SOURCE_CONTEXT.deadline = deadline
        try:
            value = operation(*args, **kwargs)
        except BaseException as error:
            _SOURCE_WORK.release()
            result.set_exception(error)
        else:
            _SOURCE_WORK.release()
            result.set_result(value)

    with open(os.devnull, 'w', encoding='utf-8') as sink:
        if deadline <= time.monotonic() or not _SOURCE_WORK.acquire(blocking=False):
            raise TimeoutError('voice:timeout')
        with redirect_stdout(sink), redirect_stderr(sink):
            try:
                threading.Thread(target=run, daemon=True).start()
            except BaseException:
                _SOURCE_WORK.release()
                raise
            return result.result(timeout=max(0, deadline - time.monotonic()))


def iter_song_candidates(query: str, *, proxy: str = '', max_candidates: int = 2,
                         deadline_s: float = 30.0, max_attempts: int = 4):
    parsed = _parse_query(query)
    if not parsed['core_title'] and not parsed['tokens']:
        raise ValueError('voice:not_found')
    remaining = max(0.0, min(30.0, deadline_s))
    attempts = max(0, min(4, max_attempts))
    seen_tracks: set[str] = set()
    deferred: list[tuple[int, str, dict]] = []

    def available():
        return attempts > 0 and len(seen_tracks) < max_candidates and remaining > 0.0

    def call_source(operation, *args, **kwargs):
        nonlocal remaining
        started = time.monotonic()
        try:
            return _source_call(started + remaining, operation, *args, **kwargs)
        finally:
            remaining = max(0.0, remaining - (time.monotonic() - started))

    def fetch(operation, *args, **kwargs):
        nonlocal attempts
        attempts -= 1
        try:
            result = call_source(operation, *args, **kwargs)
        except Exception:
            return None
        if result and result[1] not in seen_tracks and remaining > 0.0:
            seen_tracks.add(result[1])
            return result
        return None

    def fetch_item(kind, item):
        if kind == 'netease':
            return fetch(_netease_fetch_item, item)
        bvid = item['bvid']
        return fetch(_ytdlp_download_url, f'https://www.bilibili.com/video/{bvid}',
                     f'bili:{bvid}', proxy='', timeout=12)

    for kind, search in (('bili', _bili_search), ('netease', _netease_search)):
        if not available():
            break
        try:
            ranked = call_source(search, parsed)
        except Exception:
            continue
        for score, item in ranked:
            if not available():
                break
            if score < 95:
                deferred.append((score, kind, item))
            elif fetched := fetch_item(kind, item):
                yield fetched

    for _, kind, item in sorted(deferred, key=lambda row: row[0], reverse=True):
        if not available():
            break
        if fetched := fetch_item(kind, item):
            yield fetched

    if available():
        candidates = iter(_soundcloud_candidates(parsed, proxy))
        exhausted = object()

        def next_candidate():
            return next(candidates, exhausted)

        while available():
            attempts -= 1
            try:
                result = call_source(next_candidate)
            except Exception:
                break
            if result is exhausted:
                break
            if result and result[1] not in seen_tracks and remaining > 0.0:
                seen_tracks.add(result[1])
                yield result

    if not seen_tracks:
        raise ValueError('voice:not_found')


def has_lead_vocals(voc_mono, inst_mono, sr: int = 44100) -> bool:
    vocal = np.asarray(voc_mono, dtype=np.float32)
    backing = np.asarray(inst_mono, dtype=np.float32)
    if vocal.ndim != 1 or vocal.size < sr * 4:
        return False
    frame = max(1, round(sr * 0.05))
    starts = np.arange(0, vocal.size, frame)
    counts = np.minimum(frame, vocal.size - starts)
    voc_rms = np.sqrt(np.add.reduceat(vocal ** 2, starts) / counts)
    voc_p90, voc_p95 = np.percentile(voc_rms, [90, 95])
    if voc_p90 < 0.005:
        return False
    if backing.size == vocal.size:
        inst_rms = np.sqrt(np.add.reduceat(backing ** 2, starts) / counts)
        inst_p90 = float(np.percentile(inst_rms, 90))
        if inst_p90 > 1e-4 and voc_p90 < 0.065 * inst_p90:
            return False
    active_ratio = float(np.mean(voc_rms > max(0.0035, 0.16 * voc_p95)))
    if active_ratio < 0.10:
        return False
    spectrum = np.abs(np.fft.rfft(vocal)) ** 2
    total_power = float(np.sum(spectrum))
    if total_power <= 1e-9:
        return False
    freqs = np.fft.rfftfreq(vocal.size, 1.0 / sr)
    vocal_band = (freqs >= 200.0) & (freqs <= 4000.0)
    return float(np.sum(spectrum[vocal_band])) / total_power >= 0.28


def decode_and_select_chorus(raw_bytes: bytes, *, clip_seconds: float = 35.0, target_sr: int = 44100) -> np.ndarray:
    import av
    resampler = av.AudioResampler(format='fltp', layout='stereo', rate=target_sr)
    blocks, total = [], 0
    try:
        with av.open(io.BytesIO(raw_bytes)) as source:
            for frame in source.decode(audio=0):
                for output in resampler.resample(frame):
                    total += output.samples
                    if total > 600 * target_sr:
                        raise ValueError('voice:not_found')
                    blocks.append(output.to_ndarray())
            blocks.extend(output.to_ndarray() for output in resampler.resample(None))
    except (ValueError, OSError, IndexError) as exc:
        raise ValueError('voice:not_found') from exc
    if not blocks or sum(block.shape[1] for block in blocks) < 12 * target_sr:
        raise ValueError('voice:not_found')
    stereo = np.concatenate(blocks, axis=1)
    length = stereo.shape[1]
    if length <= (clip_seconds + 2) * target_sr:
        return stereo
    hop, clip = round(0.5 * target_sr), round(clip_seconds * target_sr)
    freqs = np.fft.rfftfreq(hop, 1.0 / target_sr)
    voc_band = (freqs >= 260) & (freqs <= 3400)
    other_band = ((freqs >= 60) & (freqs < 260)) | ((freqs > 3400) & (freqs <= 9000))
    ds = max(1, round(target_sr / 11025))
    sr_ds = target_sr / ds
    min_lag, max_lag = max(1, int(sr_ds / 650)), max(2, int(sr_ds / 110))
    scores, breaths = [], []
    for start in range(0, length - hop + 1, hop):
        left, right = stereo[:, start:start + hop]
        mid_t = 0.5 * (left + right)
        side_t = 0.5 * (left - right)
        mid_f = np.abs(np.fft.rfft(mid_t)) ** 2
        side_f = np.abs(np.fft.rfft(side_t)) ** 2
        mv = float(np.sum(mid_f[voc_band]))
        sv = float(np.sum(side_f[voc_band]))
        other = float(np.sum(mid_f[other_band]))
        breaths.append(mv)
        center_dom = max(0.0, mv - 0.75 * sv) / (mv + sv + 0.35 * other + 1e-9)
        m_ds = mid_t[::ds]
        harm = 0.0
        sub_len = max(1, len(m_ds) // 3)
        for k in range(3):
            seg = m_ds[k * sub_len:(k + 1) * sub_len]
            seg = seg - np.mean(seg)
            norm = float(np.dot(seg, seg))
            if norm > 1e-6 and len(seg) > min_lag + 1:
                ac = np.correlate(seg, seg, mode='full')[len(seg) - 1:]
                hi = min(max_lag, len(ac))
                if hi > min_lag:
                    harm += max(0.0, float(np.max(ac[min_lag:hi])) / norm)
        harm /= 3.0
        rms = math.sqrt(float(np.mean(mid_t ** 2)) + 1e-12)
        hop_score = min(1.0, rms / 0.035) * center_dom * (0.35 + 0.65 * harm)
        if center_dom < 0.16 or rms < 0.012:
            hop_score -= 0.18
        scores.append(hop_score)
    windows = np.convolve(scores, np.ones(max(1, round(clip / hop))), mode='valid')
    last = min((length - clip) // hop, len(windows) - 1, int(length * .80 / hop))
    first = min(last, math.ceil(length * .12 / hop))
    best = first + int(np.argmax(windows[first:last + 1]))
    start = min(range(max(first, best - 3), min(last, best + 4) + 1), key=lambda pos: (breaths[pos], abs(pos - best))) * hop
    return stereo[:, start:start + clip]


def vocal_gate_envelope(voc_mono, sr: int = 44100) -> np.ndarray:
    samples = np.asarray(voc_mono, dtype=np.float32)
    if samples.size == 0:
        return np.ones(0, dtype=np.float32)
    hop = max(1, round(sr * 0.01))
    win = max(hop * 2, round(sr * 0.05))
    padded = np.pad(samples ** 2, (win // 2, win // 2))
    csum = np.concatenate(([0.0], np.cumsum(padded, dtype=np.float64)))
    idx = np.arange(0, samples.size, hop)
    end = np.minimum(idx + win, csum.size - 1)
    rms = np.sqrt(np.maximum(0.0, (csum[end] - csum[idx]) / np.maximum(1, end - idx)))
    p95 = float(np.percentile(rms, 95))
    if p95 < 1e-4:
        return np.ones(samples.size, dtype=np.float32)
    thresh = max(0.0032, 0.045 * p95)
    raw = np.clip((rms - thresh * 0.4) / (thresh * 0.9), 0.0, 1.0)
    dt = hop / sr
    atk = math.exp(-dt / 0.020)
    rel = math.exp(-dt / 0.140)
    env = np.empty_like(raw)
    cur = 0.0
    for i, val in enumerate(raw):
        cur = val + (cur - val) * (atk if val > cur else rel)
        env[i] = cur
    cur = 0.0
    for i in range(env.size - 1, -1, -1):
        cur = max(env[i], env[i] + (cur - env[i]) * atk)
        env[i] = cur
    return np.interp(np.arange(samples.size), idx, env).astype(np.float32)


def shape_converted_vocal(rvc_pcm, rvc_sr: int, ref_vocal, ref_sr: int, gate: np.ndarray) -> np.ndarray:
    import librosa
    vocal = np.asarray(rvc_pcm, dtype=np.float64) / (32768.0 if np.asarray(rvc_pcm).dtype.kind == 'i' else 1.0)
    if not vocal.size:
        return np.zeros(0, dtype=np.int16)
    ref = librosa.resample(np.asarray(ref_vocal, dtype=np.float32), orig_sr=ref_sr, target_sr=rvc_sr) if ref_sr != rvc_sr else np.asarray(ref_vocal, dtype=np.float32)
    count = min(vocal.size, ref.size)
    if count >= round(rvc_sr * 0.08):
        hop = max(1, round(rvc_sr * 0.02))
        win = max(hop * 2, round(rvc_sr * 0.08))
        r_in = librosa.feature.rms(y=ref[:count], frame_length=win, hop_length=hop)[0]
        r_out = librosa.feature.rms(y=vocal[:count].astype(np.float32), frame_length=win, hop_length=hop)[0]
        ratio = np.clip((r_in + 1e-4) / (r_out + 1e-4), 0.25, 1.55)
        dyn = np.interp(np.arange(vocal.size), np.arange(ratio.size) * hop, ratio)
        vocal *= (0.35 + 0.65 * dyn)
    if gate.size:
        gate_out = np.interp(np.arange(vocal.size), np.arange(gate.size) * (rvc_sr / ref_sr), gate)
        vocal *= gate_out
    return np.clip(vocal * 32767.0, -32768.0, 32767.0).astype(np.int16)


def compute_harmonic_shifts(voc_mono, sr, *, f0_values=None):
    import librosa
    samples = np.asarray(voc_mono, dtype=np.float32)
    if f0_values is not None:
        f0_arr = np.asarray(f0_values, dtype=np.float32)
        hop = max(1, round(samples.size / max(1, f0_arr.size)))
        starts = np.minimum(np.arange(f0_arr.size) * hop, max(0, samples.size - 1))
        counts = np.minimum(hop, samples.size - starts)
        rms = np.sqrt(np.add.reduceat(samples ** 2, starts) / np.maximum(1, counts))
        voiced = f0_arr[(f0_arr > 65.0) & (rms > max(0.005, 0.12 * float(np.percentile(rms, 95))))]
    else:
        pitches = librosa.yin(samples, fmin=65, fmax=800, sr=sr)
        energy = librosa.feature.rms(y=samples)[0]
        frames = librosa.util.frame(np.pad(samples, 1024), frame_length=2048, hop_length=512).T
        voiced_list = []
        for pitch, frame, level in zip(pitches, frames, energy):
            if not np.isfinite(pitch) or level <= max(1e-6, .1 * energy.max()):
                continue
            lag = round(sr / pitch)
            left, right = frame[:-lag], frame[lag:]
            if np.dot(left, right) > .55 * np.linalg.norm(left) * np.linalg.norm(right):
                voiced_list.append(pitch)
        voiced = np.asarray(voiced_list, dtype=np.float32)
    if not voiced.size:
        return 0, 0
    p15, p50, p95 = (float(v) for v in np.percentile(voiced, [15, 50, 95]))
    if p50 < 325.0 or p15 < 235.0:
        if p95 * 2.0 <= 575.0 and p50 * 2.0 >= 250.0:
            return 12, 0
        k_med = round(12.0 * math.log2(355.0 / p50))
        k_low = math.ceil(12.0 * math.log2(242.0 / max(p15, 80.0)))
        k_cap = math.floor(12.0 * math.log2(575.0 / p95))
        k = max(2, min(6, min(max(k_med, min(k_low, 5)), k_cap)))
        return k, k
    if p50 > 540.0 or p95 > 780.0:
        shift = max(-5, min(-1, round(12.0 * math.log2(420.0 / p50))))
        return shift, shift
    return 0, 0


def _normalize(samples, sr, target):
    frame = max(1, round(sr * .05))
    starts = np.arange(0, samples.size, frame)
    power = np.add.reduceat(samples ** 2, starts) / np.minimum(frame, samples.size - starts)
    active = power[power > max(1e-12, power.max() * .12 ** 2)]
    return samples * (target / np.sqrt(active.mean())) if active.size else samples


def _smooth_limit(samples: np.ndarray, sr: int, target_rms_db: float) -> bytes:
    freqs = np.fft.rfftfreq(samples.size, 1.0 / sr)
    samples = np.fft.irfft(np.fft.rfft(samples) * np.clip((freqs - 45.0) / 15.0, 0.0, 1.0), n=samples.size)
    frame = max(1, round(sr * 0.05))
    starts = np.arange(0, samples.size, frame)
    levels = np.sqrt(np.add.reduceat(samples ** 2, starts) / np.minimum(frame, samples.size - starts))
    active = levels[levels > 0.12 * levels.max()]
    if active.size:
        gain = min(10.0, (10.0 ** (target_rms_db / 20.0)) / max(float(np.median(active)), 1e-6))
        samples = samples * gain
    ceiling = 0.889
    peak = float(np.max(np.abs(samples)))
    if peak > ceiling:
        rel = math.exp(-1.0 / (sr * 0.08))
        atk = math.exp(-1.0 / (sr * 0.005))
        env = np.empty(samples.size, dtype=np.float64)
        mag = np.abs(samples)
        lvl = 1.0
        for i in range(samples.size):
            m = mag[i]
            bound = ceiling / m if m > ceiling else 1.0
            lvl = min(bound, 1.0 - (1.0 - lvl) * rel)
            env[i] = lvl
        lvl = 1.0
        for i in range(samples.size - 1, -1, -1):
            lvl = min(env[i], 1.0 - (1.0 - lvl) * atk)
            env[i] = lvl
        samples = samples * env
    return np.clip(np.rint(samples * 32767.0), -32768, 32767).astype('<i2').tobytes()


def mix_cover(rvc_pcm, rvc_sr, inst_mono, inst_sr, inst_shift, target_rms_db=-18.0) -> bytes:
    import librosa
    vocal = np.asarray(rvc_pcm)
    if rvc_sr is None or vocal.ndim != 1 or not vocal.size or not 8000 <= rvc_sr <= 96000:
        raise ValueError('voice:format')
    if vocal.size > MAX_AUDIO_SECONDS * rvc_sr:
        raise ValueError('voice:duration')
    if vocal.size * 2 + 44 > MAX_AUDIO_BYTES:
        raise ValueError('voice:size')
    vocal = vocal.astype(np.float64) / (32768 if vocal.dtype.kind == 'i' else 1)
    if np.any(vocal):
        freqs = np.fft.rfftfreq(vocal.size, 1.0 / rvc_sr)
        hp = np.clip((freqs - 65.0) / 25.0, 0.0, 1.0)
        lp = 0.5 * (1.0 + np.cos(np.pi * np.clip((freqs - 9500.0) / 4500.0, 0.0, 1.0))) if rvc_sr > 22000 else 1.0
        bell = 1.0 - 0.16 * np.exp(-((freqs - 4100.0) / 1100.0) ** 2)
        vocal = np.fft.irfft(np.fft.rfft(vocal) * (hp * lp * bell), n=vocal.size)
    backing = librosa.resample(np.asarray(inst_mono, dtype=np.float32), orig_sr=inst_sr, target_sr=rvc_sr)
    if inst_shift:
        if backing.size >= rvc_sr // 2:
            harm, perc = librosa.effects.hpss(backing, margin=1.35)
            backing = librosa.effects.pitch_shift(harm, sr=rvc_sr, n_steps=inst_shift) + perc
        else:
            backing = librosa.effects.pitch_shift(backing, sr=rvc_sr, n_steps=inst_shift)
    times = np.arange(round(.40 * rvc_sr)) / rvc_sr
    impulse = np.random.default_rng(42).normal(size=times.size) * np.exp(-times / .072)
    spectrum = np.fft.rfft(impulse)
    spectrum[np.fft.rfftfreq(times.size, 1 / rvc_sr) >= 4800] = 0
    impulse = np.fft.irfft(spectrum, n=times.size)
    impulse[times < .018] = 0
    size = 1 << (vocal.size + times.size - 2).bit_length()
    wet = np.fft.irfft(np.fft.rfft(vocal, size) * np.fft.rfft(impulse / np.linalg.norm(impulse), size), n=size)
    mix = _normalize(.88 * vocal + .12 * wet[:vocal.size], rvc_sr, .134)
    count = min(mix.size, backing.size)
    if count:
        mix[:count] += _normalize(backing[:count], rvc_sr, .080)
    for seconds, view in ((.35, mix), (.65, mix[::-1])):
        count = min(mix.size, round(seconds * rvc_sr))
        view[:count] *= np.linspace(0, 1, count)
    result = io.BytesIO()
    with wave.open(result, 'wb') as output:
        output.setparams((1, 2, rvc_sr, 0, 'NONE', 'not compressed'))
        output.writeframes(_smooth_limit(mix, rvc_sr, target_rms_db))
    return result.getvalue()
