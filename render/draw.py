"""Zeichen-Helfer (cairo). Zwei Koordinatensysteme:
Bild  = 1080x1920 (Ausgabe), Welt = 1680x2240 (Buehne, Boden bei FLOOR). x in Szenen: 0..1 = sichtbarer Bereich bei Kamera "normal"."""
import math

import cairocffi as cairo
import numpy as np

OW, OH = 1080, 1920
PW, PH = 1680, 2240
FLOOR = 1560
AUS = "#0D1420"              # Umrisslinie


def wx(x):
    """Szenen-x (0..1) -> Welt-x."""
    return (PW - OW) / 2 + float(x) * OW


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def misch(a, b, k):
    a, b = hexc(a), hexc(b)
    return "#%02X%02X%02X" % tuple(int(round((a[i] * (1 - k) + b[i] * k) * 255)) for i in range(3))


def src(c, color, a=1.0):
    c.set_source_rgba(*hexc(color, a))


def rect(c, x, y, w, h, color, a=1.0):
    src(c, color, a)
    c.rectangle(x, y, w, h)
    c.fill()


def rrect_pfad(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def rrect(c, x, y, w, h, r, color, a=1.0, rand=None, rb=0):
    rrect_pfad(c, x, y, w, h, r)
    src(c, color, a)
    if rand and rb:
        c.fill_preserve()
        src(c, rand)
        c.set_line_width(rb)
        c.stroke()
    else:
        c.fill()


def poly(c, pts, color, a=1.0, rand=None, rb=0):
    src(c, color, a)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    if rand and rb:
        c.fill_preserve()
        src(c, rand)
        c.set_line_width(rb)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke()
    else:
        c.fill()


def ellipse(c, x, y, rx, ry, color, a=1.0, rand=None, rb=0):
    c.save()
    c.translate(x, y)
    c.scale(max(rx, 0.01), max(ry, 0.01))
    c.new_sub_path()
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()
    src(c, color, a)
    if rand and rb:
        c.fill_preserve()
        src(c, rand)
        c.set_line_width(rb)
        c.stroke()
    else:
        c.fill()


def linie(c, pts, breite, color, a=1.0, rund=True):
    src(c, color, a)
    c.set_line_width(breite)
    c.set_line_cap(cairo.LINE_CAP_ROUND if rund else cairo.LINE_CAP_BUTT)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.stroke()


def kurve(c, p0, p1, p2, p3, breite, color, a=1.0):
    src(c, color, a)
    c.set_line_width(breite)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(*p0)
    c.curve_to(*p1, *p2, *p3)
    c.stroke()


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


def bild(c, spr, x, y, a=1.0, sx=1.0, sy=None):
    """Vormultipliziertes BGRA-Sprite in einen cairo-Kontext malen."""
    h, w = spr.shape[:2]
    buf = np.ascontiguousarray(spr)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h, data=bytearray(buf.tobytes()), stride=w * 4)
    c.save()
    c.translate(x, y)
    c.scale(sx, sy if sy is not None else sx)
    c.set_source_surface(s, 0, 0)
    c.paint_with_alpha(a)
    c.restore()


def flaeche(w, h, alpha=False):
    """numpy-Puffer (h, w, 4) + cairo-Kontext darauf."""
    buf = np.zeros((h, w, 4), np.uint8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32 if alpha else cairo.FORMAT_RGB24, w, h, data=buf, stride=w * 4)
    c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_DEFAULT)
    return buf, s, c
