"""Local, pinned PJSK assets and original-font caption composition; no network."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import io
import json
import math
from pathlib import Path
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .fun_commands import InputError

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'pjsk'
SCALE = 3
CANVAS = (296 * SCALE, 256 * SCALE)
MIN_SIZE = 18
MAX_TEXT = 80
MAX_LINES = 4


@lru_cache(maxsize=1)
def catalog():
    manifest = json.loads((ASSETS / 'manifest.json').read_text(encoding='utf-8'))
    return {item['id']: item for item in manifest['templates']}


@lru_cache(maxsize=1)
def characters():
    groups = {}
    for item in catalog().values():
        groups.setdefault(item['character_id'], []).append(item)
    return groups


def help_text():
    names = '\n'.join(f'{number:02d} · {items[0]["character_name"]}（{len(items)}个动作）'
                      for number, items in characters().items())
    return (f'PJSK 贴纸 · {len(characters())}个角色 / {len(catalog())}张模板\n'
            '/贴纸 角色编号 → 动作编号预览图\n'
            '/贴纸 角色编号 动作编号 → 无字模板\n'
            '/贴纸 角色编号 动作编号 文字 → 加字贴纸\n'
            '例如：/贴纸 01 02 今天也要加油\n\n'
            + names + '\n\n'
            '01与1等效；旧单层编号用法已改为角色＋动作。'
            '正文支持换行，最多80字、4行；放不下会提示缩短。'
            '每人间隔5秒，每群同时制作一张。')


@dataclass(frozen=True)
class Request:
    character_id: int
    action_id: int | None = None
    caption: str = ''


def parse(content):
    """Two positional IDs; after the action ID all remaining content is literal."""
    value = str(content or '').replace('\r\n', '\n').strip()
    if not value:
        return None
    match = re.fullmatch(r'([0-9]{1,2})(?:\s+([0-9]{1,2})(?:\s+([\s\S]*))?)?', value)
    if not match:
        raise InputError('用法：/贴纸 角色编号 动作编号 文字；只填角色编号查看动作图。')
    character_id = int(match[1])
    items = characters().get(character_id)
    if items is None:
        raise InputError(f'角色编号无效，请使用01–{len(characters()):02d}；发送 /贴纸 查看列表。')
    action_id = int(match[2]) if match[2] is not None else None
    if action_id is not None and not 1 <= action_id <= len(items):
        raise InputError(f'该角色动作编号为01–{len(items):02d}；发送 /贴纸 {character_id:02d} 查看动作图。')
    caption = (match[3] or '').strip()
    if len(caption) > MAX_TEXT:
        raise InputError('文字最多80个字符，请缩短后再试。')
    if len(caption.split('\n')) > MAX_LINES:
        raise InputError('文字最多4行，请合并或缩短后再试。')
    if any(unicodedata.category(c).startswith('C') and c != '\n' for c in caption):
        raise InputError('文字包含无法绘制的控制字符或组合 Emoji，请去掉后再试。')
    return Request(character_id, action_id, caption)


def reply_label(request):
    name = characters()[request.character_id][0]['character_name']
    prefix = f'贴纸 {request.character_id:02d}'
    if request.action_id is None:
        return (f'{name} · 动作目录\n'
                f'/贴纸 {request.character_id:02d} 01 → 无字预览\n'
                f'/贴纸 {request.character_id:02d} 01 文字 → 生成贴纸')
    return f'{prefix} {request.action_id:02d} · {name}' + (' · 模板预览' if not request.caption else '')


def render_request(request):
    items = characters()[request.character_id]
    if request.action_id is not None:
        return render(items[request.action_id - 1]['id'], request.caption)
    # One bounded image for the character, never a burst of separate previews.
    sheet = Image.new('RGBA', (960, math.ceil(len(items) / 4) * 224), 'white')
    draw = ImageDraw.Draw(sheet)
    for index, item in enumerate(items):
        x, y = (index % 4) * 240, (index // 4) * 224
        with Image.open(io.BytesIO(_verified_bytes(item))) as source:
            tile = ImageOps.contain(source.convert('RGBA'), (222, 192), Image.Resampling.LANCZOS)
        sheet.alpha_composite(tile, (x + (240 - tile.width) // 2, y))
        draw.text((x + 120, y + 193), f'{item["action_id"]:02d}', font=_face(0, 9),
                  anchor='mt', fill='#222222')
    out = io.BytesIO()
    sheet.save(out, format='PNG')
    return out.getvalue()


def _verified_bytes(item):
    # Only checked-in manifest entries reach this function, never user paths.
    data = (ASSETS / item['file']).read_bytes()
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        raise RuntimeError('sticker_asset_mismatch')
    return data


@lru_cache(maxsize=1)
def _fonts():
    manifest = json.loads((ASSETS / 'manifest.json').read_text(encoding='utf-8'))
    result = []
    # Same fallback order as the upstream Canvas font family.
    for name in ('YurukaStd.ttf', 'ShangShouFangTangTi.ttf'):
        item = next(item for item in manifest['fonts'] if item['file'] == name)
        ranges = []
        for span in item['charset'].split():
            parts = span.split('-')
            ranges.append((int(parts[0], 16), int(parts[-1], 16)))
        result.append((_verified_bytes(item), tuple(a for a, _ in ranges), tuple(b for _, b in ranges)))
    return result


@lru_cache(maxsize=512)
def _font_index(char):
    for index, (_, starts, ends) in enumerate(_fonts()):
        pos = bisect_right(starts, ord(char)) - 1
        if pos >= 0 and ord(char) <= ends[pos]:
            return index
    raise InputError('配套字体无法显示部分字符或 Emoji，请换成常用中日文、字母或标点。')


@lru_cache(maxsize=12)
def _face(index, size):
    return ImageFont.truetype(io.BytesIO(_fonts()[index][0]), size * SCALE)


def _runs(text):
    runs = []
    for char in text:
        index = _font_index(char)
        if runs and runs[-1][0] == index:
            runs[-1] = (index, runs[-1][1] + char)
        else:
            runs.append((index, char))
    return runs


def _width(text, size):
    return sum(_face(index, size).getlength(value) for index, value in _runs(text))


def _wrap(text, size, max_width):
    lines = []
    for para in text.split('\n'):
        line = ''
        for char in para:
            if line and _width(line + char, size) > max_width:
                lines.append(line)
                line = ''
            line += char
        lines.append(line)
    return lines


def caption_layer(text, template):
    """Measure glyph ink and rotation before placing; never clip/drop characters."""
    for char in text:
        if char != '\n':
            _font_index(char)
    # Prefer fewer lines before shrinking into a lopsided last single character.
    # User-supplied line breaks remain mandatory.
    for line_budget in range(len(text.split('\n')), MAX_LINES + 1):
        for size in range(min(47, template['text']['s']), MIN_SIZE - 1, -1):
            stroke = max(2, round(size * .095)) * SCALE
            lines = _wrap(text, size, 270 * SCALE - 2 * stroke)
            if len(lines) > line_budget:
                continue
            # Render into a generous temporary layer, retaining original baseline metrics.
            layer = Image.new('RGBA', (1000, 1200))
            draw = ImageDraw.Draw(layer)
            baseline = size * SCALE * 2
            for line in lines:
                x = (layer.width - _width(line, size)) / 2
                for index, value in _runs(line):
                    face = _face(index, size)
                    draw.text((x, baseline), value, font=face, anchor='ls', fill=template['color'],
                              stroke_width=stroke, stroke_fill='white')
                    x += face.getlength(value)
                baseline += round(size * SCALE * 1.22)
            bounds = layer.getbbox()
            if not bounds:
                raise InputError('请填写可见文字，或只发送编号查看模板。')
            layer = layer.crop(bounds).rotate(-template['text']['r'] * .1 * 180 / math.pi,
                resample=Image.Resampling.BICUBIC, expand=True)
            bounds = layer.getbbox()
            layer = layer.crop(bounds)
            if layer.width <= 280 * SCALE and layer.height <= 140 * SCALE:
                return layer, size
    raise InputError('这些文字在模板上放不下，请缩短或减少换行；不会截断你的文字。')


def render(number, caption=''):
    template = catalog()[number]
    with Image.open(io.BytesIO(_verified_bytes(template))) as source:
        source.load()
        tile = ImageOps.contain(source.convert('RGBA'), CANVAS, Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', CANVAS)
    canvas.alpha_composite(tile, ((canvas.width - tile.width) // 2, (canvas.height - tile.height) // 2))
    if caption:
        layer, size = caption_layer(caption, template)
        x = round(template['text']['x'] * SCALE - layer.width / 2)
        x = max(6 * SCALE, min(x, canvas.width - 6 * SCALE - layer.width))
        y = max(6 * SCALE, round((template['text']['y'] - size) * SCALE))
        canvas.alpha_composite(layer, (x, y))
    canvas.info.clear()
    out = io.BytesIO()
    canvas.save(out, format='PNG')
    return out.getvalue()
