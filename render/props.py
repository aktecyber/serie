"""Requisiten in der Szene (in die Buehne gezeichnet, mit eigenem Leuchten): Funkgeraet, Handy, Zettel, Tuer-Spalt, Leuchte."""
import math

from . import palette as P
from .draw import cone, ellipse, glow, poly, rect, src

TYPEN = {"funkgeraet", "handy", "zettel", "tuer_spalt", "leuchte"}


def _flackern(q):
    return 0.75 + 0.25 * math.sin(q * 1.7) * math.cos(q * 0.9)


def draw_prop(c, spec, floor_y, plate_w, q=0):
    typ = spec.get("typ")
    if typ not in TYPEN:
        raise KeyError(f"Unbekanntes Requisit: {typ}")
    x = float(spec.get("x", 0.5)) * plate_w
    y = floor_y - float(spec.get("hoch", 0.0))
    fl = _flackern(q)
    if typ == "funkgeraet":
        rect(c, x - 60, y - 130, 120, 130, "#03060C")
        rect(c, x - 44, y - 112, 88, 48, "#0F2038")
        glow(c, x, y - 88, 190, P.ICE, 0.35 * fl)
        for i in range(4):
            rect(c, x - 40 + i * 22, y - 52, 14, 14, P.LIGHT if i == q % 4 else "#1B2A44", 0.9)
        rect(c, x + 30, y - 220, 6, 100, "#03060C")
    elif typ == "handy":
        poly(c, [(x - 36, y), (x + 36, y), (x + 30, y - 8), (x - 30, y - 8)], "#03060C")
        poly(c, [(x - 30, y - 8), (x + 30, y - 8), (x + 26, y - 14), (x - 26, y - 14)], "#16314F")
        glow(c, x, y - 12, 240, P.ICE, 0.5 * fl)
    elif typ == "zettel":
        poly(c, [(x - 70, y), (x + 70, y), (x + 56, y - 90), (x - 56, y - 90)], P.PAPER, 0.95)
        for i in range(3):
            rect(c, x - 44, y - 70 + i * 20, 82 - 10 * i, 5, "#14161C", 0.8)
        glow(c, x, y - 40, 160, P.LIGHT, 0.18)
    elif typ == "tuer_spalt":
        rect(c, x - 90, y - 420, 180, 420, "#03060C")
        rect(c, x - 6, y - 420, 12 + (q % 3) * 3, 420, P.LIGHT, 0.55 * fl)
        glow(c, x, y - 210, 260, P.LIGHT, 0.3 * fl)
        poly(c, [(x - 6, y), (x + 6, y), (x + 150, y + 90), (x - 150, y + 90)], P.LIGHT, 0.10 * fl)
    elif typ == "leuchte":
        rect(c, x - 5, y - 600, 10, 400, "#03060C")
        ellipse(c, x, y - 190, 40, 24, "#03060C", 1.0)
        glow(c, x, y - 180, 380, P.LIGHT, 0.5 * fl)
        cone(c, x, y - 180, math.pi / 2, 0.6, 900, P.LIGHT, 0.3 * fl)
