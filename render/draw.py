"""Zeichen-Helfer (cairo) für Hintergründe, Figuren und Overlays."""
import math

import cairocffi as cairo
import numpy as np

OW, OH = 1080, 1920          # Ausgabegröße
PW, PH = 1296, 2304          # Bühne (20 % größer, Platz für Kamerafahrten)


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def surface(w, h, alpha=False):
    fmt = cairo.FORMAT_ARGB32 if alpha else cairo.FORMAT_RGB24
    s = cairo.ImageSurface(fmt, w, h)
    c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    return s, c


def to_array(s):
    """cairo-Fläche -> numpy (h, w, 4) BGRA (bei ARGB32 vormultipliziert)."""
    s.flush()
    w, h, stride = s.get_width(), s.get_height(), s.get_stride()
    buf = np.frombuffer(s.get_data(), dtype=np.uint8).reshape(h, stride // 4, 4)
    return buf[:, :w, :].copy()


def src(c, color, a=1.0):
    c.set_source_rgba(*hexc(color, a))


def rect(c, x, y, w, h, color, a=1.0):
    src(c, color, a)
    c.rectangle(x, y, w, h)
    c.fill()


def poly(c, pts, color, a=1.0):
    src(c, color, a)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.fill()


def ellipse(c, x, y, rx, ry, color, a=1.0):
    src(c, color, a)
    c.save()
    c.translate(x, y)
    c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()
    c.fill()


def vgrad(c, x, y, w, h, top, bottom, a1=1.0, a2=1.0):
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgba(0, *hexc(top, a1))
    g.add_color_stop_rgba(1, *hexc(bottom, a2))
    c.set_source(g)
    c.rectangle(x, y, w, h)
    c.fill()


def hgrad(c, x, y, w, h, left, right, a1=1.0, a2=1.0):
    g = cairo.LinearGradient(x, 0, x + w, 0)
    g.add_color_stop_rgba(0, *hexc(left, a1))
    g.add_color_stop_rgba(1, *hexc(right, a2))
    c.set_source(g)
    c.rectangle(x, y, w, h)
    c.fill()


def glow(c, x, y, r, color, a=0.6):
    """Weiches Licht (additiv)."""
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *hexc(color, a))
    g.add_color_stop_rgba(0.35, *hexc(color, a * 0.35))
    g.add_color_stop_rgba(1, *hexc(color, 0))
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()
    c.restore()


def cone(c, x, y, ang, spread, length, color, a=0.35):
    """Lichtkegel von (x, y) in Richtung ang (Bogenmaß)."""
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, length)
    g.add_color_stop_rgba(0, *hexc(color, a))
    g.add_color_stop_rgba(1, *hexc(color, 0))
    c.set_source(g)
    c.move_to(x, y)
    c.line_to(x + length * math.cos(ang - spread), y + length * math.sin(ang - spread))
    c.line_to(x + length * math.cos(ang + spread), y + length * math.sin(ang + spread))
    c.close_path()
    c.fill()
    c.restore()


def fogband(c, y, h, a=0.12, color="#2A3B55"):
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgba(0, *hexc(color, 0))
    g.add_color_stop_rgba(0.5, *hexc(color, a))
    g.add_color_stop_rgba(1, *hexc(color, 0))
    c.set_source(g)
    c.rectangle(0, y, PW, h)
    c.fill()
