"""Public last-success model card; no provider requests or private data."""
from __future__ import annotations

from . import admin_view, matching


def is_stat_command(text: str) -> bool:
    return any(matching.exact_normalized_match(text, word) for word in ('/stat', 'stat'))


def render(snapshot: dict) -> str:
    lines = ['当前状态', '']
    models = snapshot.get('models', {})
    for kind, label in [('text', '文本模型'), ('vision', '识图模型'), ('image', '生图模型')]:
        model = models.get(kind)
        if model:
            model = admin_view.safe_display_value(model)
            model = ' '.join(model.split()).replace('[', '［').replace(']', '］')
        else:
            model = '记录暂不可读' if snapshot.get('ledger_unavailable') else '暂无成功记录'
        lines.append(f'{label}：{model}')
    return '\n'.join(lines)
