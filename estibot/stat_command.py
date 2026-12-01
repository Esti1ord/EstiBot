"""Public last-success model card; no provider requests or private data."""
from __future__ import annotations

import gzip
import json
import math
from collections.abc import Mapping, Sequence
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


def format_uptime(seconds: float) -> str:
    minutes = int(seconds // 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    if days:
        return f'{days}天' + (f'{hours}小时' if hours else '')
    if hours:
        return f'{hours}小时' + (f'{minutes}分' if minutes else '')
    return f'{minutes}分钟' if minutes else '<1分钟'


def format_age(delta: float) -> str:
    if delta < 60:
        return '刚刚'
    if delta < 3600:
        return f'{int(delta // 60)}分钟前'
    if delta < 86400:
        return f'{int(delta // 3600)}小时前'
    return '昨天' if delta < 172800 else f'{int(delta // 86400)}天前'


def _finite(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _state(label: str | None, enabled: bool) -> str:
    return label if label in {'开', '关', '仅读网页', '熔断', '未就绪'} else ('开' if enabled else '关')


def render(snapshot: dict, *, fallback_usage: dict | None = None,
           search_enabled: bool = False, image_enabled: bool = False,
           voice_enabled: bool = False, draw_enabled: bool = False,
           proactive_enabled: bool = False, proactive_threshold: int = 70,
           uptime_seconds: float | int | None = None, now: float | None = None,
           busy_items: Sequence[str] = (), opt_out_minutes: int = 0,
           search_state: str | None = None, image_state: str | None = None, draw_state: str | None = None,
           extensions: Sequence[str] = (), group_counts: Mapping[str, int | None] | None = None) -> str:
    title = '当前状态'
    if _finite(uptime_seconds) and uptime_seconds >= 0:
        title += f'（运行 {format_uptime(uptime_seconds)}）'
    note = f'（暂退剩{opt_out_minutes}分钟）' if opt_out_minutes > 0 else ''
    lines = [title, '', f'运行态：{"·".join(busy_items) or "空闲"}｜主动发言：{"开" if proactive_enabled else "关"}'
             f'｜阈值 {proactive_threshold}/100{note}']
    models = snapshot.get('models', {})
    for kind, label in [('text', '文本模型'), ('vision', '识图模型'), ('image', '生图模型')]:
        model = models.get(kind)
        if model:
            model = admin_view.safe_display_value(model)
            model = ' '.join(model.split()).replace('[', '［').replace(']', '］')
            if kind == 'text':
                model += {'primary': '（主）', 'fallback': '（备）'}.get(snapshot.get('phases', {}).get(kind), '')
        else:
            model = '记录暂不可读' if snapshot.get('ledger_unavailable') else '暂无成功记录'
        duration = snapshot.get('durations_ms', {}).get(kind)
        latency = (f'｜耗时 {duration / 1000:.1f} 秒' if models.get(kind)
                   and type(duration) in (int, float) and math.isfinite(duration) and duration >= 0 else '')
        ts = snapshot.get('timestamps', {}).get(kind)
        age = f'｜{format_age(now - ts)}' if _finite(now) and _finite(ts) and now >= ts >= 0 else ''
        lines.append(f'{label}：{model}{latency}{age}')
    count = fallback_usage['requests'] if fallback_usage else 0
    lines.append(f"近{count}次聊天请求主模型失败转备用：{fallback_usage['fallback_requests'] / count:.0%}"
                 if count else '近100次聊天请求主模型失败转备用：暂无数据')
    features = (f'本群功能：联网{_state(search_state, search_enabled)} / 识图{_state(image_state, image_enabled)}'
                f' / 语音{"开" if voice_enabled else "关"} / 生图{_state(draw_state, draw_enabled)}')
    lines.extend(['', features + ('｜扩展：' + '·'.join(extensions) if extensions else '')])
    if group_counts is not None:
        context = f'上下文 {group_counts.get("context") or 0}条'
        summaries = group_counts.get('summaries') or 0
        items = [context + (f'(摘要{summaries})' if summaries > 0 else '')]
        for key, label in [('memories', '记忆'), ('reminders', '提醒'), ('memes', '表情')]:
            if group_counts.get(key) is not None:
                items.append(f'{label} {group_counts[key]}')
        items.append(f'屏蔽 {max(0, int(group_counts.get("blocked") or 0))}人')
        lines.append('本群记录：' + ' · '.join(items))
    return '\n'.join(lines)
