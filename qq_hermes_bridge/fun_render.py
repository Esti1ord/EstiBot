"""CPU-only typography shared by local report and meme renderers."""
from functools import lru_cache
import io
import os
import unicodedata

from PIL import Image, ImageDraw, ImageFont


@lru_cache(maxsize=24)
def font(size, bold=False):
    path = os.getenv('FUN_FONT_PATH', '') or '/usr/share/fonts/opentype/noto/NotoSansCJK-' + ('Bold' if bold else 'Regular') + '.ttc'
    return ImageFont.truetype(path, size)


def clean(text, limit=1000):
    return ''.join(c for c in str(text or '') if c == '\n' or not unicodedata.category(c).startswith('C'))[:limit].strip()


def lines(text, width, size, *, bold=False):
    face = font(size, bold)
    result = []
    for para in clean(text, 4000).split('\n'):
        line = ''
        for char in para:
            if line and face.getlength(line + char) > width:
                result.append(line)
                line = ''
            line += char
        result.append(line)
    return result


def paragraph(draw, xy, text, width, size, *, fill='#253044', bold=False):
    x, y = xy
    for line in lines(text, width, size, bold=bold):
        draw.text((x, y), line, font=font(size, bold), fill=fill)
        y += int(size * 1.55)
    return y


def png(image):
    out = io.BytesIO()
    image.save(out, format='PNG')
    return out.getvalue()
