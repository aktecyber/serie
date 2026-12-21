"""Text als Bild (Pillow, Schrift Anton aus assets/fonts, Lizenz OFL)."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Anton-Regular.ttf"


@lru_cache(maxsize=64)
def font(size):
    return ImageFont.truetype(str(FONT_PATH), int(size))


def _hex(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def measure(text, size, spacing=0):
    f = font(size)
    return int(f.getlength(text) + spacing * max(len(text) - 1, 0))


def wrap(text, size, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if measure(t, size) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def sprite(parts, size, stroke=0, stroke_fill="#04070D", pad=None, line_gap=1.05, align="center"):
    """parts: Liste von Zeilen; jede Zeile = Liste (Wort, Farbe). Rückgabe BGRA (vormultipliziert)."""
    f = font(size)
    pad = pad if pad is not None else stroke + 6
    space = f.getlength(" ")
    widths = []
    for line in parts:
        widths.append(sum(f.getlength(w) for w, _ in line) + space * max(len(line) - 1, 0))
    w = int(max(widths) + 2 * pad)
    lh = int(size * line_gap)
    h = int(lh * len(parts) + 2 * pad + size * 0.25)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(parts):
        x = pad + ((max(widths) - widths[i]) / 2 if align == "center" else 0)
        y = pad + i * lh
        for word, color in line:
            d.text((x, y), word, font=f, fill=_hex(color), stroke_width=stroke,
                   stroke_fill=_hex(stroke_fill))
            x += f.getlength(word) + space
    return rgba_to_bgra_premul(np.array(img))


def rgba_to_bgra_premul(arr):
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    out = np.empty_like(arr)
    out[:, :, 0] = (arr[:, :, 2] * a[:, :, 0]).astype(np.uint8)
    out[:, :, 1] = (arr[:, :, 1] * a[:, :, 0]).astype(np.uint8)
    out[:, :, 2] = (arr[:, :, 0] * a[:, :, 0]).astype(np.uint8)
    out[:, :, 3] = arr[:, :, 3]
    return out


def blend(dst, spr, x, y, f=1.0):
    """Vormultipliziertes BGRA-Sprite auf BGR-Bild legen (in place)."""
    if f <= 0:
        return
    h, w = spr.shape[:2]
    x0, y0 = max(int(x), 0), max(int(y), 0)
    x1, y1 = min(int(x) + w, dst.shape[1]), min(int(y) + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    s = spr[y0 - int(y):y1 - int(y), x0 - int(x):x1 - int(x)]
    d = dst[y0:y1, x0:x1]
    a = s[:, :, 3:4].astype(np.float32) * (f / 255.0)
    ch = d.shape[2]
    out = d.astype(np.float32) * (1.0 - a) + s[:, :, :ch].astype(np.float32) * f
    d[:] = np.clip(out, 0, 255).astype(np.uint8)
