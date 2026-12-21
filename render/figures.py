"""Figuren als Silhouetten: Mika (Helmlampe) und Rohr 4 (nur Umriss und Augenlicht)."""
import math

import cairocffi as cairo

from . import palette as P
from .draw import cone, ellipse, glow, poly, rect, src


def _body(c, x, base, s, color, a, ox=0.0, facing=1):
    src(c, color, a)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    # Beine
    c.set_line_width(44 * s)
    for dx in (-26, 28):
        c.move_to(x + ox + dx * s * 0.6, base - 400 * s)
        c.line_to(x + ox + dx * s, base - 14 * s)
        c.stroke()
    # Füße
    for dx in (-26, 28):
        c.move_to(x + ox + dx * s, base - 14 * s)
        c.line_to(x + ox + dx * s + facing * 40 * s, base - 14 * s)
        c.stroke()
    # Mantel
    poly(c, [(x + ox - 78 * s, base - 700 * s), (x + ox + 78 * s, base - 700 * s),
             (x + ox + 112 * s, base - 330 * s), (x + ox - 112 * s, base - 330 * s)], color, a)
    # Arme
    c.set_line_width(36 * s)
    c.move_to(x + ox - 80 * s, base - 690 * s)
    c.line_to(x + ox - 96 * s, base - 420 * s)
    c.stroke()
    c.move_to(x + ox + 80 * s, base - 690 * s)
    c.line_to(x + ox + 100 * s, base - 440 * s)
    c.stroke()
    # Hals, Kopf, Helm
    c.set_line_width(40 * s)
    c.move_to(x + ox, base - 720 * s)
    c.line_to(x + ox, base - 760 * s)
    c.stroke()
    src(c, color, a)
    c.arc(x + ox, base - 810 * s, 54 * s, 0, 2 * math.pi)
    c.fill()
    c.arc(x + ox, base - 822 * s, 64 * s, math.pi, 2 * math.pi)
    c.fill()
    c.rectangle(x + ox - 70 * s, base - 826 * s, 140 * s, 14 * s)
    c.fill()


def mika(c, x, base, h=900, facing=1, lamp=True):
    s = h / 900.0
    _body(c, x, base, s, P.LIGHT, 0.55, ox=-5 * facing, facing=facing)   # Randlicht
    _body(c, x, base, s, P.BLACK, 1.0, facing=facing)
    if lamp:
        lx, ly = x + facing * 62 * s, base - 826 * s
        glow(c, lx, ly, 150 * s, "#F5D9A1", 0.8)
        cone(c, lx, ly, 0.10 if facing > 0 else math.pi - 0.10, 0.30, 1100 * s, P.LIGHT, 0.42)


def rohr4(c, x, base, h=900):
    """Nie ganz sichtbar: ein langer dunkler Umriss und zwei Augen."""
    s = h / 900.0
    src(c, "#02040A", 0.92)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(120 * s)
    c.move_to(x - 40 * s, base)
    c.curve_to(x + 120 * s, base - 300 * s, x - 160 * s, base - 520 * s, x, base - 760 * s)
    c.stroke()
    ey = base - 760 * s
    for dx in (-26, 26):
        glow(c, x + dx * s, ey, 46 * s, "#DDE8FF", 0.7)
        ellipse(c, x + dx * s, ey, 11 * s, 6 * s, "#F4F8FF", 1.0)


DRAWERS = {"mika": mika, "rohr4": rohr4}


def draw_character(c, spec, floor_y, plate_w):
    name = spec.get("sprite")
    if name not in DRAWERS:
        raise KeyError(f"Unbekannte Figur: {name}")
    x = float(spec.get("x", 0.5)) * plate_w
    h = float(spec.get("hoehe", 900))
    if h < 5:                       # Bruchteil der Plattenhoehe (z. B. 0.6)
        h *= 1500
    kwargs = {}
    if name == "mika":
        kwargs["facing"] = -1 if spec.get("blick") == "links" else 1
    DRAWERS[name](c, x, floor_y, h, **kwargs)
