"""Figuren als Silhouetten mit Skelett-Posen: Mika (Helmlampe), Frau Brandt, Dorfbewohner, Menge, Rohr 4.

Jede Figur wird aus Gelenken gezeichnet (Beine und Arme mit Knie/Ellbogen). Eine Pose liefert pro Phase 0..1
die Gelenkwerte; die Engine zeichnet pro Szene ein paar Phasen vor (siehe engine.compose_plate).
Alles ist eigene Zeichnung in Code, keine fremden Figuren.
"""
import math
import random

import cairocffi as cairo

from . import palette as P
from .draw import cone, ellipse, glow, poly, rect, src

POSEN = ("steht", "geht", "rennt", "hockt", "zeigt", "weicht", "lauscht", "zittert", "greift")
PERIODE = {"steht": 4.0, "geht": 1.0, "rennt": 0.6, "hockt": 4.0, "zeigt": 3.0, "weicht": 2.0,
           "lauscht": 3.0, "zittert": 0.4, "greift": 2.0}


def pose_werte(name, ph):
    """Gelenkwerte in Einheiten von s (s = Hoehe/900), Winkel in Grad (0 = nach unten, + = nach vorn)."""
    sw = math.sin(2 * math.pi * ph)
    cw = math.cos(2 * math.pi * ph)
    p = {"bob": 0.0, "lean": 0.0, "hip_drop": 0.0, "kopf": (0.0, 0.0), "zittern": 0.0,
         "feet": [(-26.0, 0.0), (28.0, 0.0)], "arms": [(-4.0, 6.0), (6.0, 10.0)]}
    if name == "steht":
        p["bob"] = 5 * sw
        p["arms"] = [(-4 + 2 * sw, 6.0), (6 - 2 * sw, 10.0)]
    elif name == "geht":
        p["bob"] = -8 * abs(sw)
        p["feet"] = [(-26 - 85 * sw, max(0.0, -cw) * 40), (28 + 85 * sw, max(0.0, cw) * 40)]
        p["arms"] = [(24 * sw, 24 * sw + 14), (-24 * sw, -24 * sw + 14)]
    elif name == "rennt":
        p["bob"] = -22 * abs(sw)
        p["lean"] = 55.0
        p["hip_drop"] = 40.0
        p["feet"] = [(-30 - 170 * sw, max(0.0, -cw) * 120), (30 + 170 * sw, max(0.0, cw) * 120)]
        p["arms"] = [(60 * sw, 60 * sw + 70), (-60 * sw, -60 * sw + 70)]
    elif name == "hockt":
        p["hip_drop"] = 190.0
        p["lean"] = 30.0
        p["bob"] = 3 * sw
        p["feet"] = [(-60.0, 0.0), (70.0, 0.0)]
        p["arms"] = [(20.0, 70.0), (35.0, 80.0)]
    elif name == "zeigt":
        p["bob"] = 3 * sw
        p["arms"] = [(-6.0, 4.0), (88.0, 88.0 + 4 * sw)]
        p["kopf"] = (8.0, 0.0)
    elif name == "weicht":
        p["lean"] = -45.0 - 8 * sw
        p["feet"] = [(-40.0, 0.0), (50.0, 0.0)]
        p["arms"] = [(55.0, 100.0), (65.0, 105.0)]
        p["kopf"] = (-10.0, 4.0)
    elif name == "lauscht":
        p["lean"] = 14.0
        p["bob"] = 3 * sw
        p["arms"] = [(-4.0, 6.0), (40.0, 150.0)]       # Hand ans Ohr
        p["kopf"] = (14.0, 10.0)
    elif name == "zittert":
        p["zittern"] = 7.0 * math.sin(ph * 2 * math.pi * 9)
        p["arms"] = [(8.0, 30.0), (12.0, 34.0)]
        p["bob"] = 3 * sw
    elif name == "greift":
        p["lean"] = 28.0 + 8 * sw
        p["arms"] = [(-4.0, 6.0), (70 + 10 * sw, 85.0)]
        p["kopf"] = (14.0, 8.0)
    return p


def _ik(hx, hy, fx, fy, a, b, f):
    """Knie fuer zwei Segmente (Laengen a, b); das Knie knickt in Blickrichtung f."""
    dx, dy = fx - hx, fy - hy
    d = max(math.hypot(dx, dy), 1e-6)
    d = min(d, a + b - 1e-3)
    ux, uy = dx / max(math.hypot(dx, dy), 1e-6), dy / max(math.hypot(dx, dy), 1e-6)
    t = (a * a - b * b + d * d) / (2 * d)
    h = math.sqrt(max(a * a - t * t, 0.0))
    mx, my = hx + ux * t, hy + uy * t
    nx, ny = -uy, ux
    if nx * f < 0:
        nx, ny = -nx, -ny
    return mx + nx * h, my + ny * h


def _arm(c, sx, sy, t1, t2, f, s, w):
    r1, r2 = math.radians(t1), math.radians(t2)
    ex, ey = sx + f * math.sin(r1) * 165 * s, sy + math.cos(r1) * 165 * s
    hx, hy = ex + f * math.sin(r2) * 150 * s, ey + math.cos(r2) * 150 * s
    c.set_line_width(w * s)
    c.move_to(sx, sy)
    c.line_to(ex, ey)
    c.line_to(hx, hy)
    c.stroke()
    return hx, hy


def _kopfzeug(c, hx, hy, s, color, a, style, variant, f):
    if style == "mika":
        c.arc(hx, hy - 12 * s, 64 * s, math.pi, 2 * math.pi)
        c.fill()
        c.rectangle(hx - 70 * s, hy - 16 * s, 140 * s, 14 * s)
        c.fill()
    elif style == "brandt":
        c.arc(hx - f * 30 * s, hy - 58 * s, 30 * s, 0, 2 * math.pi)      # Haarknoten
        c.fill()
        c.set_line_width(10 * s)                                         # Headset
        c.arc(hx, hy - 4 * s, 62 * s, math.pi * 1.05, math.pi * 1.95)
        c.stroke()
        c.rectangle(hx + f * 44 * s - 6 * s, hy + 8 * s, 12 * s, 40 * s)
        c.fill()
    else:
        v = variant % 4
        if v == 0:      # Muetze
            c.arc(hx, hy - 8 * s, 58 * s, math.pi, 2 * math.pi)
            c.fill()
            c.rectangle(hx - 20 * s, hy - 14 * s, 100 * s * f if f > 0 else 100 * s * f, 12 * s)
            c.fill()
        elif v == 1:    # Kapuze
            c.arc(hx, hy + 6 * s, 76 * s, math.pi * 0.95, math.pi * 2.05)
            c.fill()
        elif v == 2:    # Hut
            c.rectangle(hx - 92 * s, hy - 40 * s, 184 * s, 12 * s)
            c.fill()
            c.rectangle(hx - 48 * s, hy - 98 * s, 96 * s, 62 * s)
            c.fill()
        # v == 3: unbedeckt


def _person(c, x, base, s, color, a, pose, ph, f, ox=0.0, style="mika", variant=0, breit=1.0):
    p = pose_werte(pose, ph)
    x = x + ox + p["zittern"] * s
    src(c, color, a)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    drop = p["hip_drop"] * s
    bob = p["bob"] * s
    hip_x, hip_y = x + p["lean"] * s * 0.35 * f, base - 400 * s + drop
    sh_x, sh_y = x + p["lean"] * s * f, base - 700 * s + drop * 0.9 + bob
    # Beine
    c.set_line_width(44 * s * breit)
    for fx_off, lift in p["feet"]:
        fx, fy = x + fx_off * s * f, base - 14 * s - lift * s
        kx, ky = _ik(hip_x + (fx_off * 0.25) * s * f, hip_y, fx, fy, 197 * s, 197 * s, f)
        c.move_to(hip_x + (fx_off * 0.25) * s * f, hip_y)
        c.line_to(kx, ky)
        c.line_to(fx, fy)
        c.stroke()
        c.move_to(fx, fy)
        c.line_to(fx + f * 40 * s, fy)
        c.stroke()
    # Arm hinten (vor dem Mantel gezeichnet)
    _arm(c, sh_x - f * 70 * s, sh_y + 10 * s, p["arms"][0][0], p["arms"][0][1], f, s, 36 * breit)
    # Mantel
    wide_top, wide_bot = 78 * breit, (112 if style != "brandt" else 138) * breit
    poly(c, [(sh_x - wide_top * s, sh_y), (sh_x + wide_top * s, sh_y),
             (hip_x + wide_bot * s, hip_y - 20 * s), (hip_x - wide_bot * s, hip_y - 20 * s)], color, a)
    src(c, color, a)
    # Arm vorn
    hxx, hyy = _arm(c, sh_x + f * 70 * s, sh_y + 10 * s, p["arms"][1][0], p["arms"][1][1], f, s, 36 * breit)
    # Hals, Kopf
    kx_off, ky_off = p["kopf"][0] * s * f, p["kopf"][1] * s
    c.set_line_width(40 * s)
    c.move_to(sh_x, sh_y - 20 * s)
    c.line_to(sh_x + kx_off * 0.5, sh_y - 60 * s + ky_off * 0.5)
    c.stroke()
    hx, hy = sh_x + kx_off, sh_y - 110 * s + ky_off
    c.arc(hx, hy, 54 * s, 0, 2 * math.pi)
    c.fill()
    _kopfzeug(c, hx, hy, s, color, a, style, variant, f)
    return hx, hy, hxx, hyy


def mika(c, x, base, h=900, facing=1, lamp=True, pose="steht", phase=0.0):
    s = h / 900.0
    _person(c, x, base, s, P.LIGHT, 0.55, pose, phase, facing, ox=-5 * facing, style="mika")
    hx, hy, _, _ = _person(c, x, base, s, P.BLACK, 1.0, pose, phase, facing, style="mika")
    if lamp:
        lx, ly = hx + facing * 62 * s, hy - 14 * s
        glow(c, lx, ly, 150 * s, "#F5D9A1", 0.8)
        cone(c, lx, ly, 0.10 if facing > 0 else math.pi - 0.10, 0.30, 1100 * s, P.LIGHT, 0.42)


def brandt(c, x, base, h=900, facing=1, pose="steht", phase=0.0):
    """Frau Brandt: lange Silhouette mit Headset, ruhig. Kein Licht, nur ein kuehler Rand."""
    s = h / 900.0
    _person(c, x, base, s, P.ICE, 0.35, pose, phase, facing, ox=-4 * facing, style="brandt", breit=0.95)
    _person(c, x, base, s, P.BLACK, 1.0, pose, phase, facing, style="brandt", breit=0.95)


def dorf(c, x, base, h=900, facing=1, pose="steht", phase=0.0, variante=0):
    s = h / 900.0
    _person(c, x, base, s, P.FOG, 0.30, pose, phase, facing, ox=-4 * facing, style="dorf", variant=variante)
    _person(c, x, base, s, "#03060C", 1.0, pose, phase, facing, style="dorf", variant=variante)


def menge(c, x, base, h=900, n=8, breite=0.9, plate_w=1296, phase=0.0, seed=7):
    """Reihen von Dorfbewohner-Silhouetten (hinten klein und dunkler), fuer volle Bilder."""
    rng = random.Random(seed)
    reihen = [(0.62, 0.55), (0.80, 0.8), (1.0, 1.0)]
    for rb, (sk, dunkel) in enumerate(reihen):
        k = max(1, int(round(n * (0.5 + 0.25 * rb))))
        for i in range(k):
            px = x - plate_w * breite / 2 + (i + 0.5 + rng.uniform(-0.3, 0.3)) * plate_w * breite / k
            hh = h * sk * rng.uniform(0.9, 1.08)
            by = base - (1 - sk) * 140
            ph = (phase + rng.random()) % 1.0
            _person(c, px, by, hh / 900.0, f"#{int(3 + 5 * (1 - dunkel)):02x}{int(6 + 8 * (1 - dunkel)):02x}{int(12 + 14 * (1 - dunkel)):02x}",
                    1.0, "steht", ph, rng.choice((-1, 1)), style="dorf", variant=rng.randrange(4))


def rohr4(c, x, base, h=900, phase=0.0, groesse=1.0):
    """Nie ganz sichtbar: ein langer dunkler Umriss und zwei Augen, wiegt sich leicht."""
    s = h / 900.0 * groesse
    sway = 30 * s * math.sin(2 * math.pi * phase)
    src(c, "#02040A", 0.92)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(120 * s)
    c.move_to(x - 40 * s, base)
    c.curve_to(x + 120 * s + sway, base - 300 * s, x - 160 * s - sway, base - 520 * s, x + sway * 0.5, base - 760 * s)
    c.stroke()
    ex, ey = x + sway * 0.5, base - 760 * s
    for dx in (-26, 26):
        glow(c, ex + dx * s, ey, 46 * s, "#DDE8FF", 0.7)
        ellipse(c, ex + dx * s, ey, 11 * s, 6 * s, "#F4F8FF", 1.0)


N_PHASEN = 8


def qphase(spec, t):
    """Phase der Figur zur Zeit t, auf N_PHASEN Stufen gerundet (Cache-Schluessel fuer die Engine)."""
    per = PERIODE.get(spec.get("pose", "steht"), 3.0) if spec.get("sprite") not in ("rohr4", "menge") else 3.0
    return int((t / per) * N_PHASEN) % N_PHASEN


def plate_key(specs, t):
    return tuple(qphase(sp, t) for sp in specs or [])


DRAWERS = {"mika", "brandt", "dorf", "menge", "rohr4"}


def draw_character(c, spec, floor_y, plate_w, phase=None, q=0):
    phase = q / N_PHASEN if phase is None else phase
    name = spec.get("sprite")
    if name not in DRAWERS:
        raise KeyError(f"Unbekannte Figur: {name}")
    x = float(spec.get("x", 0.5)) * plate_w
    h = float(spec.get("hoehe", 900))
    if h < 5:                       # Bruchteil der Plattenhoehe (z. B. 0.6)
        h *= 1500
    facing = -1 if spec.get("blick") == "links" else 1
    pose = spec.get("pose", "steht")
    if pose not in POSEN:
        raise KeyError(f"Unbekannte Pose: {pose}")
    if name == "mika":
        mika(c, x, floor_y, h, facing=facing, pose=pose, phase=phase)
    elif name == "brandt":
        brandt(c, x, floor_y, h, facing=facing, pose=pose, phase=phase)
    elif name == "dorf":
        dorf(c, x, floor_y, h, facing=facing, pose=pose, phase=phase, variante=int(spec.get("variante", 0)))
    elif name == "menge":
        menge(c, x, floor_y, h, n=int(spec.get("n", 8)), breite=float(spec.get("breite", 0.9)),
              plate_w=plate_w, phase=phase)
    elif name == "rohr4":
        rohr4(c, x, floor_y, h, phase=phase, groesse=float(spec.get("groesse", 1.0)))
