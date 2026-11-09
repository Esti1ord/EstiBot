"""Small original Pillow templates: no external asset packs, GPU or model calls."""
from __future__ import annotations

import io
import math
import socket
import time

import httpx
from PIL import Image, ImageDraw, ImageOps

from .fun_commands import InputError
from . import fun_render as art, page_fetch

TEMPLATES = {'加字', '上下', '震惊', '摸摸', '举牌'}
HELP = '''表情包工坊（/表情 或 /meme）
/表情 加字 今天也要加油
/表情 上下 计划很完美 | 现实很骨感
/表情 震惊 居然还有这种操作
/表情 摸摸 @某人
/表情 举牌 洛琪希老师最棒
加字、上下、震惊、摸摸：优先使用随命令附带的图片，其次引用图片，再用 @ 对象头像；都没有则用自己的头像。举牌只需配文。
摸摸生成动图，其他模板为静态图片。配文最多100字（摸摸最多20字）；“上下”用 | 分隔。'''


def parse(content):
    parts = content.split(maxsplit=1)
    if not parts or parts[0] not in TEMPLATES:
        raise InputError(HELP)
    name, text = parts[0], (parts[1] if len(parts) > 1 else '')
    if len(text) > 100:
        raise InputError('配文最多100字，请缩短后再试。')
    if name == '摸摸' and len(text) > 20:
        raise InputError('摸摸动图的配文最多20字。')
    text = art.clean(text, 100)
    if name == '上下' and ('|' not in text or not all(p.strip() for p in text.split('|', 1))):
        raise InputError('上下模板需要两句配文，例如：/表情 上下 计划很完美 | 现实很骨感')
    if not text and name != '摸摸':
        raise InputError('请在模板名后加上配文，例如：/表情 加字 今天也要加油')
    return name, text


def download(url, *, transport=None, resolver=socket.getaddrinfo):
    """Reuse the search fetcher's DNS-pinned SSRF boundary for binary downloads."""
    deadline = time.monotonic() + 12
    normalized = page_fetch._normalized_public_url(url)
    if normalized is None:
        raise InputError('图片地址不可用，请重新上传图片。')
    safe, host, port = normalized
    addresses, error = page_fetch._addresses_are_public(host, port, resolver)
    if error:
        raise InputError('图片地址不可用，请重新上传图片。')
    pinned = page_fetch._PinnedHTTPTransport({host: addresses}) if transport is None else transport
    with httpx.Client(transport=pinned, trust_env=False, follow_redirects=False,
                      headers={'Accept-Encoding': 'identity'}) as client:
        with client.stream('GET', safe, timeout=max(.1, deadline - time.monotonic())) as response:
            if response.status_code != 200 or response.headers.get('content-encoding', 'identity') != 'identity':
                raise InputError('图片下载失败，请重新上传图片。')
            chunks = bytearray()
            for chunk in response.iter_raw():
                if time.monotonic() > deadline or len(chunks) + len(chunk) > 8 * 1024 * 1024:
                    raise InputError('图片过大或下载超时，请换一张图片。')
                chunks.extend(chunk)
    return bytes(chunks)


def decode(raw):
    try:
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError
        with Image.open(io.BytesIO(raw)) as source:
            if source.format not in {'PNG', 'JPEG', 'WEBP', 'GIF'} or source.width * source.height > 16_000_000:
                raise ValueError
            source.seek(0)
            source.load()
            image = ImageOps.exif_transpose(source).convert('RGBA')
            base = Image.new('RGBA', image.size, 'white')
            base.alpha_composite(image)
            return base.convert('RGB')
    except Exception:
        raise InputError('这张图片暂时读不了，请使用普通 PNG、JPG、WebP 或 GIF 图片。') from None


def _caption(canvas, text, top, height, *, color='black', background='white'):
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, top, canvas.width, top + height), fill=background)
    size = 46
    while size > 18 and len(art.lines(text, canvas.width - 48, size, bold=True)) * int(size * 1.55) > height - 24:
        size -= 2
    rows = art.lines(text, canvas.width - 48, size, bold=True)
    y = top + (height - len(rows) * int(size * 1.55)) // 2
    for line in rows:
        x = (canvas.width - art.font(size, True).getlength(line)) / 2
        draw.text((x, y), line, fill=color, font=art.font(size, True))
        y += int(size * 1.55)


def render(name, text, raw=None):
    if name not in TEMPLATES:
        raise InputError(HELP)
    if name == '举牌':
        canvas = Image.new('RGB', (640, 600), '#e8edf9')
        draw = ImageDraw.Draw(canvas)
        draw.ellipse((188, 25, 452, 285), fill='#eee5db', outline='#465575', width=7)
        draw.ellipse((252, 112, 270, 140), fill='#33465a')
        draw.ellipse((372, 112, 390, 140), fill='#33465a')
        draw.arc((283, 158, 357, 206), 0, 180, fill='#465575', width=5)
        draw.rounded_rectangle((32, 266, 608, 556), radius=16, fill='white', outline='#465575', width=7)
        panel = Image.new('RGB', (556, 266), 'white')
        _caption(panel, text, 0, 266)
        canvas.paste(panel, (42, 276))
        for x in (44, 538):
            draw.rounded_rectangle((x, 280, x + 58, 335), radius=20, fill='#eee5db', outline='#465575', width=4)
        return art.png(canvas), 'png'
    image = decode(raw or b'')
    if name == '摸摸':
        head = ImageOps.fit(image, (200, 200), method=Image.Resampling.LANCZOS)
        frames = []
        for amount in (0, 10, 24, 32, 24, 10):
            canvas = Image.new('RGB', (320, 380), '#f1f4fb')
            w, h = 200 + amount, 200 - amount
            tile = head.resize((w, h), Image.Resampling.LANCZOS)
            mask = Image.new('L', (w, h))
            ImageDraw.Draw(mask).ellipse((0, 0, w, h), fill=255)
            canvas.paste(tile, ((320 - w) // 2, 260 - h), mask)
            d = ImageDraw.Draw(canvas)
            y = 32 + amount
            # Original simple hand silhouette; no third-party character assets.
            d.rounded_rectangle((115, y, 308, y + 40), radius=18, fill='#ffe0c4', outline='#c7a58f', width=3)
            for finger in range(4):
                x = 104 + finger * 24
                d.rounded_rectangle((x, y + 20, x + 26, y + 64 - finger * 3), radius=12, fill='#ffe0c4', outline='#c7a58f', width=2)
            _caption(canvas, text or '摸摸，辛苦啦', 274, 106, background='#f1f4fb')
            frames.append(canvas)
        out = io.BytesIO()
        frames[0].save(out, format='GIF', save_all=True, append_images=frames[1:], duration=90, loop=0, disposal=2)
        return out.getvalue(), 'gif'
    if name == '上下':
        top, bottom = text.split('|', 1)
        canvas = Image.new('RGB', (640, 840), 'white')
        tile = ImageOps.contain(image, (640, 480))
        canvas.paste(tile, ((640 - tile.width) // 2, 180 + (480 - tile.height) // 2))
        _caption(canvas, top.strip(), 0, 180)
        _caption(canvas, bottom.strip(), 660, 180)
    elif name == '震惊':
        canvas = Image.new('RGB', (640, 760), '#ffd34f')
        d = ImageDraw.Draw(canvas)
        for angle in range(0, 360, 15):
            a, b = math.radians(angle), math.radians(angle + 5)
            d.polygon([(320, 300), (320 + 1000 * math.cos(a), 300 + 1000 * math.sin(a)),
                       (320 + 1000 * math.cos(b), 300 + 1000 * math.sin(b))], fill='#35313b')
        canvas.paste(ImageOps.fit(image, (460, 460)), (90, 64))
        _caption(canvas, text, 560, 200, background='#ffd34f')
    else:
        tile = ImageOps.contain(image, (640, 640))
        canvas = Image.new('RGB', (640, tile.height + 200), 'white')
        canvas.paste(tile, ((640 - tile.width) // 2, 0))
        _caption(canvas, text, tile.height, 200)
    return art.png(canvas), 'png'
