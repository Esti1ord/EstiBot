"""Local, frequency-based group word clouds; no model or drawing API."""
from collections import Counter
from datetime import datetime, time, timedelta
import json
import re
import unicodedata
from functools import lru_cache
from zoneinfo import ZoneInfo

from . import chat_archive, fun_render

ZONE = ZoneInfo('Asia/Shanghai')
STOPWORDS = frozenset('的 了 是 在 我 你 他 她 它 我们 你们 他们 这个 那个 一个 这 那 就 都 也 又 和 与 或 而 但 但是 所以 因为 如果 然后 还有 还是 就是 不是 没有 什么 怎么 为什么 可以 可能 觉得 知道 现在 已经 真的 一下 一点 吗 呢 啊 吧 哦 嗯 the a an and or to of is are in on for it this that'.split())


def period_bounds(period, now):
    current = datetime.fromtimestamp(now, ZONE)
    today = datetime.combine(current.date(), time.min, ZONE)
    start = today - timedelta(days={'today': 0, 'yesterday': 1, 'last_7_days': 6}[period])
    end = today.timestamp() if period == 'yesterday' else now
    last = datetime.fromtimestamp(end - .001, ZONE).date()
    label = start.date().isoformat()
    if last > start.date():
        label += ' 至 ' + last.isoformat()
    return start.timestamp(), end, label


def message_text(row):
    """Only original ordinary message text; never attribute rich shares to sender."""
    details = json.loads(row['details']) if row['details'] else {}
    types = set(details.get('segment_types') or json.loads(row['types']))
    if row['shared'] or details.get('nodes') or types & {'forward', 'node', 'json', 'xml'}:
        return '', False
    body = details.get('text') or row['text']
    labels = {'face': '表情', 'mface': '表情包', 'file': '文件',
              'onlinefile': '文件', 'dice': '骰子', 'rps': '猜拳'}
    for kind in types - {'text'}:
        body = body.replace(chat_archive._placeholder(kind), ' ')
        if kind in labels:
            body = re.sub(r'\[' + labels[kind] + r'(?:[：；][^\]]*)?\]', ' ', body)
    body = unicodedata.normalize('NFKC', body).strip()
    if body.startswith('/'):
        return '', False
    body = re.sub(r'https?://\S+|www\.\S+', ' ', body, flags=re.I)
    # A detail supplement explicitly tells us when the stored body was clipped.
    return body.strip(), not bool(details.get('complete'))


@lru_cache(maxsize=1)
def tokenizer():
    import jieba
    return jieba.Tokenizer()


def frequencies(texts):
    segmenter = tokenizer()
    counts = Counter()
    for body in texts:
        for token in segmenter.cut(unicodedata.normalize('NFKC', body), HMM=False):
            token = token.strip().casefold()
            if (len(token) >= 2 and token not in STOPWORDS
                    and re.fullmatch(r'[a-z0-9\u3400-\u9fff]+', token)
                    and not token.isdecimal()):
                counts[token] += 1
    return Counter(dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))))


def render(snapshot):
    from wordcloud import WordCloud
    counts = frequencies(snapshot['texts'])
    if not counts:
        return None
    cloud = WordCloud(font_path=fun_render.font(24).path, width=904, height=510,
                      background_color='#f5f7fc', max_words=100, collocations=False, relative_scaling=1.0,
                      random_state=42, colormap='viridis').generate_from_frequencies(counts)
    return fun_render.png(cloud.to_image())
