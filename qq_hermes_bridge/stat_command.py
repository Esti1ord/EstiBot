"""Public, deterministic status card; no provider requests or private data."""
from __future__ import annotations

import math
import gzip
import json
from pathlib import Path
import re

from . import admin_view, matching


def recent_chat_fallbacks(path: Path) -> dict | None:
    """Reuse retained content-free events, counting requests rather than rounds."""
    rolled = re.compile(re.escape(path.name) + r"\.\d{4}-\d{2}-\d{2}(?:\.gz)?$")
    requests = {}
    try:
        files = [p for p in path.parent.iterdir() if p.name == path.name or rolled.fullmatch(p.name)]
        if not files:
            return None
        for file in files:
            opener = gzip.open if file.suffix == '.gz' else open
            with opener(file, 'rt', encoding='utf-8') as stream:
                for line in stream:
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
                    previous = requests.get(key, ('', False))
                    requests[key] = (max(previous[0], record.get('ts', '')), previous[1] or phase == 'fallback')
        recent = sorted(requests.values(), reverse=True)[:100]
        return {'requests': len(recent), 'fallback_requests': sum(fallback for _, fallback in recent)}
    except (OSError, EOFError, UnicodeError):
        return None


def is_stat_command(text: str) -> bool:
    return any(matching.exact_normalized_match(text, word) for word in ('/stat', 'stat'))


_LABELS = {'primary': '主模型', 'direct': '本群回答', 'direct_strong': '增强回答',
           'auxiliary': '后台模型', 'fallback': '备用模型', 'fallback2': '第二备用模型', 'vision': '识图模型',
           'vision_review': '深度识图', 'vision_fallback': '识图备用', 'image_generation': '生图模型'}
_STATES = {'available': '上次成功', 'unavailable': '上次失败', 'disabled': '未启用',
           'not_configured': '配置未就绪', 'unknown': '暂无调用记录',
           'stale': '上次结果未确认', 'cancelled': '上次已取消'}
_REASONS = {'timeout': '请求超时', 'transport_error': '连接失败', 'invalid_json': '返回内容不是有效 JSON',
            'empty_response': '模型返回空内容', 'invalid_response': '模型响应格式异常'}

_HTTP_ERRORS = {400: '请求参数错误', 401: '身份验证失败', 402: '付费或额度要求未满足',
                403: '访问被拒绝', 404: '请求资源不存在', 408: '请求超时',
                413: '请求内容过大', 422: '请求内容无法处理', 429: '请求受限',
                500: '服务内部错误', 502: '网关错误', 503: '服务暂不可用', 504: '网关超时'}


def _number(value: object) -> float | None:
    return float(value) if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def render(snapshot: dict, *, search_enabled: bool, image_enabled: bool,
           voice_enabled: bool, draw_enabled: bool = False, fallback_usage: dict | None = None) -> str:
    lines = ['当前状态', '']
    for row in snapshot.get('routes', []):
        label = _LABELS.get(row.get('role'))
        if label is None:
            continue
        model = admin_view.safe_display_value(row.get('model'))
        model = ' '.join(model.split()).replace('[', '［').replace(']', '］') or '未配置'
        status = row.get('status')
        detail = _STATES.get(status, '上次结果未确认')
        if status == 'unknown':
            if snapshot.get('ledger_unavailable'):
                detail = '记录暂不可读'
            elif row.get('last_at') is not None:
                detail = '上次结果未确认'
        if status == 'unavailable':
            code = row.get('last_http_status')
            reason = (f'HTTP {code}：{_HTTP_ERRORS.get(code, "请求失败")}' if type(code) is int and 400 <= code <= 599 else
                      _REASONS.get(row.get('last_reason'), '调用失败'))
            detail += f'（{reason}）'
        latency = _number(row.get('last_duration_ms'))
        if status in {'available', 'unavailable', 'cancelled'} and latency is not None:
            detail += f' · 耗时 {latency / 1000:.1f} 秒'
        lines.append(f'{label}：{model}｜{detail}')
    count = fallback_usage['requests'] if fallback_usage else 0
    lines.append('')
    lines.append(f"近{count}次聊天请求转备用：{fallback_usage['fallback_requests'] / count:.0%}"
                 if count else '近100次聊天请求转备用：暂无数据')
    lines.append('')
    features = [('联网', search_enabled), ('识图', image_enabled), ('语音', voice_enabled), ('生图', draw_enabled)]
    lines.append('本群功能：' + ' / '.join(name + ('开' if enabled else '关') for name, enabled in features))
    return '\n'.join(lines)
