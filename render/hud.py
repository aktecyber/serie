"""Anzeigen ueber dem Bild: Kopfzeile, Uhr + Puls, Untertitel, Abstimmungskarten. Zeichnet in Bildkoordinaten (1080x1920)."""
import math
import re
from functools import lru_cache

import cairocffi as cairo

from . import figuren as F
from . import text as T
from .draw import AUS, FLOOR, OH, OW, ellipse, flaeche, glow, kurve, linie, misch, poly, rect, rrect, rrect_pfad, src, vgrad

AMBER, ROT, GRUEN, WEISS, EIS = "#FFC23C", "#FF4B4B", "#5BE08A", "#FFFFFF", "#8FD0FF"
WARN = {"nie", "niemals", "nicht", "kein", "keine", "keiner", "stopp", "renn", "lauf", "tot", "stirbst", "leer", "antworte", "blut"}


@lru_cache(maxsize=900)
def _surf(txt, size, farbe, stroke):
    spr = T.sprite([[(txt, farbe)]], size, stroke=stroke, pad=stroke + 4)
    h, w = spr.shape[:2]
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h, data=bytearray(spr.tobytes()), stride=w * 4), w, h, stroke + 4


def text(c, txt, x, y, size, farbe=WEISS, stroke=0, a=1.0, mitte=True, k=1.0):
    """Text mit Mitte (x, y) bzw. linkem Rand x. k = Skalierung um die Mitte."""
    s, w, h, pad = _surf(txt, int(size), farbe, stroke)
    oben = pad + size * 0.80              # optische Mitte der Versalien (Anton)
    c.save()
    c.translate(x + (0 if mitte else w / 2 - pad), y)
    if k != 1.0:
        c.scale(k, k)
    c.set_source_surface(s, -w / 2, -oben)
    if a >= 0.999:
        c.paint()
    else:
        c.paint_with_alpha(max(0, a))
    c.restore()


def breite(txt, size):
    return T.measure(txt, int(size))


def back(u):
    u = max(0.0, min(1.0, u))
    return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---- Kopfzeile + Uhr/Puls ----
def kopfzeile(c, nr, von):
    a, b = f"NACHT {nr}", "NACHTSCHICHT 100"
    wa, wb = breite(a, 36) + 34, breite(b, 36)
    x = (OW - wa - 16 - wb) / 2
    rrect(c, x, 176, wa, 56, 14, AMBER, rand=AUS, rb=4)
    text(c, a, x + wa / 2, 203, 36, "#161B26")
    text(c, b, x + wa + 16, 203, 36, WEISS, 4, mitte=False)


def zeit_text(m):
    m = int(round(m)) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def rest_text(m):
    r = (6 * 60 - int(round(m))) % (24 * 60)
    return f"NOCH {r // 60}:{r % 60:02d} STUNDEN"


def herz(c, x, y, r, farbe):
    c.new_path()
    c.move_to(x, y + r)
    c.curve_to(x - r * 1.7, y - r * 0.1, x - r * 0.9, y - r * 1.25, x, y - r * 0.35)
    c.curve_to(x + r * 0.9, y - r * 1.25, x + r * 1.7, y - r * 0.1, x, y + r)
    src(c, farbe)
    c.fill()


def _ekg(u):
    u %= 1.0
    if 0.10 < u < 0.16:
        return -0.18
    if 0.20 <= u < 0.23:
        return 0.22
    if 0.23 <= u < 0.27:
        return -1.0
    if 0.27 <= u < 0.31:
        return 0.55
    if 0.42 < u < 0.52:
        return -0.22 * math.sin((u - 0.42) * math.pi / 0.10)
    return 0.0


def anzeige(c, t, minuten, puls, schlag, y=1496, farbe_uhr=None):
    """Uhr links, Puls rechts. schlag = Phase des Herzschlags (0..1)."""
    farbe = GRUEN if puls < 95 else (AMBER if puls < 125 else ROT)
    x0, w, h = 190, 700, 124
    rrect(c, x0, y - h / 2, w, h, 26, "#0C1220", 0.93, rand=farbe if puls >= 125 else "#3A4A66", rb=5)
    tag = rest_text(minuten)
    wt = breite(tag, 27) + 36
    rrect(c, OW / 2 - wt / 2, y - h / 2 - 23, wt, 44, 12, "#24324C", rand="#0C1220", rb=4)
    text(c, tag, OW / 2, y - h / 2 - 2, 27, "#CFE0FA")
    text(c, zeit_text(minuten), x0 + 146, y + 8, 82, farbe_uhr or AMBER)
    rect(c, x0 + 286, y - 34, 4, 76, "#2C3A54")
    k = 1 + 0.28 * math.exp(-schlag * 6)
    herz(c, x0 + 344, y + 6, 25 * k, farbe)
    c.save()
    c.rectangle(x0 + 386, y - 46, 168, 96)
    c.clip()
    src(c, farbe)
    c.set_line_width(5.5)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for i in range(57):
        xx = x0 + 386 + i * 3
        yy = y + 8 + 36 * _ekg(schlag + (i - 40) / 42)
        (c.move_to if i == 0 else c.line_to)(xx, yy)
    c.stroke()
    c.restore()
    text(c, str(int(round(puls))), x0 + w - 78, y + 8, 68, farbe)


# ---- Untertitel ----
def gruppen(woerter, maxn=3):
    out, cur = [], []
    for w in woerter:
        cur.append(w)
        zeichen = sum(len(x[0]) for x in cur)
        if len(cur) == maxn or w[0].endswith((".", "!", "?", ",", ":", "…")) or zeichen > 17:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


NAMEN = {"brandt": ("FRAU BRANDT", EIS), "rohr4": ("???", ROT), "mika": ("DU", AMBER)}


class Untertitel:
    def __init__(self, woerter, sprecher="erzaehler", groesse=118, y=350):
        self.g = gruppen(woerter)
        self.sprecher, self.groesse, self.y = sprecher, groesse, y

    def zeichne(self, c, t):
        akt = None
        for i, g in enumerate(self.g):
            ende = self.g[i + 1][0][1] if i + 1 < len(self.g) else g[-1][2] + 0.25
            if g[0][1] - 0.03 <= t < min(ende - 0.03, g[-1][2] + 0.6):
                akt = g
        if not akt:
            return
        labels = [w[0].upper().replace("„", "").replace("“", "") for w in akt]
        size = self.groesse
        zeilen = [list(range(len(labels)))]
        while breite(" ".join(labels), size) > 850 and size > 92:
            size -= 6
        if breite(" ".join(labels), size) > 850 and len(labels) > 1:
            zeilen = [[0], list(range(1, len(labels)))] if len(labels[0]) >= sum(map(len, labels[1:])) - 2 else [list(range(len(labels) - 1)), [len(labels) - 1]]
            size = self.groesse - 8
            while max(breite(" ".join(labels[i] for i in z), size) for z in zeilen) > 850 and size > 56:
                size -= 6
        akz = NAMEN.get(self.sprecher, (None, AMBER))[1]
        y = self.y
        name = NAMEN.get(self.sprecher)
        if name:
            wn = breite(name[0], 34) + 34
            rrect(c, OW / 2 - wn / 2, 248, wn, 52, 12, name[1], rand=AUS, rb=4)
            text(c, name[0], OW / 2, 273, 34, "#121826")
            y += 52
        sp = breite(" ", size) * 1.25
        for zn, z in enumerate(zeilen):
            ges = sum(breite(labels[i], size) for i in z) + sp * (len(z) - 1)
            x = OW / 2 - ges / 2
            for i in z:
                b = breite(labels[i], size)
                t0, t1 = akt[i][1], akt[i][2]
                if t >= t0 - 0.03:
                    aktuell = t < (akt[i + 1][1] - 0.03 if i + 1 < len(akt) else 1e9)
                    roh = re.sub(r"\W", "", labels[i]).lower()
                    farbe = ROT if roh in WARN else (akz if aktuell else WEISS)
                    k = 0.82 + 0.18 * back((t - t0 + 0.03) / 0.13)
                    text(c, labels[i], x + b / 2, y + zn * size * 1.12, size, farbe, 13, k=k)
                x += b + sp


# ---- Abstimmung ----
class Wahl:
    """Zwei Bildkarten A/B, dazu ein Kommentarfeld, in dem A und B getippt werden."""

    def __init__(self, frage, optionen):
        self.frage = frage
        self.opt = []
        for i, o in enumerate(optionen):
            o = {"text": o} if isinstance(o, str) else dict(o)
            spec = dict(wer="mika", pose="steht", mimik="angst", **{}) | dict(o.get("bild") or ({"pose": "funkt", "haelt": "funkgeraet"} if i == 0 else {"pose": "schleicht", "lampe": False}))
            f = F.Figur({**spec, "id": f"wahl{i}", "x": 0.5, "blick": spec.get("blick", "rechts")})
            f.x, f.y = 0, 0
            f.ziel_x = 0
            self.opt.append((o["text"], f, spec.get("dunkel", not f.lampe)))

    def zeichne(self, c, t, dt, t_a=0.6, t_b=1.6):
        rect(c, 0, 0, OW, OH, "#060A14", 0.62 * ease(t / 0.25))
        k = 0.7 + 0.3 * back(t / 0.22)
        text(c, self.frage.upper(), OW / 2, 372, min(128, int(128 * 830 / max(830, breite(self.frage.upper(), 128)))), WEISS, 14, k=k)
        for i, (txt, f, dunkel) in enumerate(self.opt):
            ti = (t_a, t_b)[i]
            u = back((t - ti + 0.12) / 0.24)
            if t < ti - 0.12:
                continue
            for _ in range(1):
                f.schritt_dt(t, dt)
            farbe = (ROT, AMBER)[i]
            aktiv = (t >= ti and (i == 1 or t < t_b)) if t < t_b + 1.4 else (int(t * 1.6) % 2 == i)
            x, y, w, h = 104 + i * 442, 520, 430, 700
            c.save()
            c.translate(x + w / 2, y + h / 2)
            s = (0.6 + 0.4 * u) * (1.03 if aktiv else 0.98)
            c.scale(s, s)
            c.translate(-w / 2, -h / 2)
            rrect(c, 0, 0, w, h, 34, "#17223A", rand=farbe, rb=14 if aktiv else 8)
            c.save()
            rrect_pfad(c, 8, 8, w - 16, h - 210, 28)
            c.clip()
            vgrad(c, 0, 0, w, h, misch("#3C5F86", "#05080F", 0.75 if dunkel else 0.1), misch("#6F9CC4", "#05080F", 0.75 if dunkel else 0.15))
            for j in range(6):
                rect(c, 0, 90 * j, w, 4, "#0B1424", 0.3)
            c.save()
            c.translate(w / 2 - 26, h - 214 + 170)
            c.scale(0.80, 0.80)
            F.zeichne(c, f, t, "farbe")
            if dunkel:
                c.save()
                c.identity_matrix()
                c.restore()
            F.zeichne(c, f, t, "glut")
            c.restore()
            if dunkel:
                rect(c, 0, 0, w, h, "#05080F", 0.22)
            c.restore()
            rect(c, 8, h - 206, w - 16, 6, farbe)
            rrect(c, 22, 22, 112, 112, 26, farbe, rand=AUS, rb=6)
            text(c, "AB"[i], 78, 80, 92, "#121826")
            z = T.wrap(txt.upper(), 56, w - 50)[:3]
            g = 56 if len(z) < 3 else 46
            for n, zz in enumerate(z):
                text(c, zz, w / 2, h - 104 + (n - (len(z) - 1) / 2) * g * 1.14, g, WEISS)
            c.restore()
        # Kommentarfeld
        if t > t_b + 0.35:
            u = back((t - t_b - 0.35) / 0.25)
            y = 1344 + (1 - u) * 90
            rrect(c, 130, y - 52, 780, 104, 52, "#F4F6FA", rand=AUS, rb=6)
            ellipse(c, 190, y, 32, 32, "#FFC23C", rand=AUS, rb=4)
            ellipse(c, 190, y - 7, 11, 11, "#161B26")
            ellipse(c, 190, y + 20, 19, 12, "#161B26")
            p = t % 1.8
            tipp = "A" if p < 0.9 else "B"
            text(c, f"KOMMENTIERE {tipp}", 246, y + 2, 50, "#161B26", mitte=False)
            if int(t * 2.4) % 2:
                rect(c, 252 + breite(f"KOMMENTIERE {tipp}", 50), y - 26, 6, 52, ROT)
            text(c, "DIE MEISTEN LIKES ENTSCHEIDEN", OW / 2 - 20, y + 100, 44, AMBER, 7, a=ease((t - t_b - 0.6) / 0.3))


# ---- Filter ----
def ueberwachung(c, t, name="KAMERA 04"):
    for y in range(0, OH, 6):
        rect(c, 0, y, OW, 2, "#001008", 0.30)
    rect(c, 0, (t * 420) % OH, OW, 60, "#BFFFD8", 0.05)
    if int(t * 2) % 2 == 0:
        ellipse(c, 150, 560, 15, 15, "#FF4B4B")
    text(c, "REC", 180, 560, 42, WEISS, 5, mitte=False)
    text(c, name, 926 - breite(name, 42), 560, 42, WEISS, 5, mitte=False)
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x, y = (110 if sx > 0 else OW - 110), (500 if sy > 0 else 1390)
        linie(c, [(x + sx * 70, y), (x, y), (x, y + sy * 70)], 7, WEISS, 0.8)
