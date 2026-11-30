"""Public last-success model card; no provider requests or private data."""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path
import re

from . import admin_view, matching


def recent_chat_fallbacks(path: Path) -> dict | None:
    """Count unique chat requests with a failed primary followed by a fallback call."""
    rolled = re.compile(re.escape(path.name) + r"\.(?:(\d{4})-(\d{2})-(\d{2})|(\d+))(?:\.gz)?$")
    requests = {}
    try:
        files = []
        for file in path.parent.iterdir():
            if file == path:
                files.append(((0, 0), file))
            elif match := rolled.fullmatch(file.name):
                year, month, day, rotation = match.groups()
                order = (1, int(rotation)) if rotation else (2, -int(year + month + day))
                files.append((order, file))
        if not files:
            return None
        for file_index, (_, file) in enumerate(sorted(files)):
            opener = gzip.open if file.suffix == '.gz' else open
            with opener(file, 'rt', encoding='utf-8') as stream:
                for line_index, line in enumerate(stream):
                    if '"model_call"' not in line or '"direct_reply_agent"' not in line:
                        continue
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue  # The active append may not yet have finished.
                    event = record.get('event', {})
                    key, phase = event.get('interaction_id'), event.get('phase')
                    if (event.get('stat') != 'model_call' or event.get('purpose') != 'direct_reply_agent'
                            or not isinstance(key, str) or not re.fullmatch(r'[0-9a-f]{20}', key)
                            or phase not in {'primary', 'fallback'}):
                        continue
                    ts = record.get('ts', '')
                    position = (-file_index, line_index)
                    row = requests.setdefault(key, {'last_seen': position, 'failed_at': None, 'fallback_at': None})
                    row['last_seen'] = max(row['last_seen'], position)
                    if phase == 'primary' and event.get('ok') is False:
                        row['failed_at'] = min(row['failed_at'], ts) if row['failed_at'] else ts
                    if phase == 'fallback':
                        row['fallback_at'] = max(row['fallback_at'], ts) if row['fallback_at'] else ts
            if len(requests) >= 100:
                break
        recent = sorted(requests.values(), key=lambda r: r['last_seen'], reverse=True)[:100]
        switched = sum(bool(r['failed_at'] and r['fallback_at'] and r['failed_at'] <= r['fallback_at']) for r in recent)
        return {'requests': len(recent), 'fallback_requests': switched}
    except (OSError, EOFError, UnicodeError):
        return None


def is_stat_command(text: str) -> bool:
    return any(matching.exact_normalized_match(text, word) for word in ('/stat', 'stat'))


def render(snapshot: dict, *, fallback_usage: dict | None = None,
           search_enabled: bool = False, image_enabled: bool = False,
           voice_enabled: bool = False, draw_enabled: bool = False,
           proactive_enabled: bool = False, proactive_threshold: int = 70) -> str:
    lines = ['当前状态', '']
    models = snapshot.get('models', {})
    for kind, label in [('text', '文本模型'), ('vision', '识图模型'), ('image', '生图模型')]:
        model = models.get(kind)
        if model:
            model = admin_view.safe_display_value(model)
            model = ' '.join(model.split()).replace('[', '［').replace(']', '］')
        else:
            model = '记录暂不可读' if snapshot.get('ledger_unavailable') else '暂无成功记录'
        duration = snapshot.get('durations_ms', {}).get(kind)
        latency = (f'｜耗时 {duration / 1000:.1f} 秒' if models.get(kind)
                   and type(duration) in (int, float) and math.isfinite(duration) and duration >= 0 else '')
        lines.append(f'{label}：{model}{latency}')
    count = fallback_usage['requests'] if fallback_usage else 0
    lines.extend(['', f"近{count}次聊天请求主模型失败转备用：{fallback_usage['fallback_requests'] / count:.0%}"
                  if count else '近100次聊天请求主模型失败转备用：暂无数据'])
    features = [('联网', search_enabled), ('识图', image_enabled), ('语音', voice_enabled), ('生图', draw_enabled)]
    lines.extend(['', '本群功能：' + ' / '.join(name + ('开' if enabled else '关') for name, enabled in features)])
    lines.append(f'主动发言：{"开" if proactive_enabled else "关"}｜阈值 {proactive_threshold}/100')
    return '\n'.join(lines)
