"""Overlays: regel_karte, zaehler, funk, wahl_rad, text, cta (Abstimmung am Ende)."""
import math

import cairocffi as cairo
import cv2
import numpy as np

from . import palette as P
from . import text as T
from .draw import OH, OW, hexc, poly, rect, src, surface, to_array

SAFE = 130


def ease_out_back(t):
    t = min(max(t, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def _scaled(spr, s):
    if abs(s - 1.0) < 0.01:
        return spr
    h, w = spr.shape[:2]
    return cv2.resize(spr, (max(int(w * s), 1), max(int(h * s), 1)), interpolation=cv2.INTER_LINEAR)


def _rotated(spr, deg):
    h, w = spr.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    return cv2.warpAffine(spr, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


class Overlay:
    """Basisklasse: draw(frame, t, dur) mit t = Sekunden seit Szenenbeginn."""

    def draw(self, frame, t, dur):  # pragma: no cover
        raise NotImplementedError


class Zaehler(Overlay):
    def __init__(self, nr, von=100):
        self.spr = T.sprite([[(f"NACHT {nr:02d}/{von}", P.TEXT)]], 54, stroke=4)
        s, c = surface(36, 36, alpha=True)
        src(c, P.DANGER)
        c.arc(18, 18, 9, 0, 2 * math.pi)
        c.fill()
        self.dot = to_array(s)

    def draw(self, frame, t, dur):
        h, w = self.spr.shape[:2]
        x = (OW - w) // 2 + 20
        y = 150
        T.blend(frame, self.spr, x, y, 0.9)
        T.blend(frame, self.dot, x - 38, y + 14, 0.5 + 0.5 * (int(t * 2) % 2 == 0))


class RegelKarte(Overlay):
    def __init__(self, nummer, text):
        w = 860
        head = T.sprite([[(f"REGEL {nummer}", P.DANGER)]], 100, stroke=0)
        lines = T.wrap(str(text).upper(), 70, w - 150)
        body = T.sprite([[(ln, "#14161C")] for ln in lines], 70, stroke=0, align="left", line_gap=1.12)
        h = 40 + head.shape[0] + 8 + body.shape[0] + 50
        s, c = surface(w, h, alpha=True)
        src(c, "#000000", 0.45)
        c.rectangle(14, 18, w - 28, h - 28)
        c.fill()
        src(c, P.PAPER)
        c.rectangle(0, 0, w - 28, h - 28)
        c.fill()
        rect(c, 0, 0, 28, h - 28, P.DANGER)
        base = to_array(s)
        T.blend(base, head, 64, 40)
        T.blend(base, body, 64, 40 + head.shape[0] + 8)
        self.spr = base

    def draw(self, frame, t, dur):
        k = ease_out_back(t / 0.35)
        ang = -3.0 + 3.0 * (1 - ease_out(t / 0.35))
        spr = _rotated(_scaled(self.spr, 0.7 + 0.3 * k), ang)
        h, w = spr.shape[:2]
        fade = ease_out(t / 0.2) * (1.0 if dur - t > 0.3 else max(0.0, (dur - t) / 0.3))
        T.blend(frame, spr, (OW - w) // 2, 300 + int(30 * (1 - k)), fade)


class Funk(Overlay):
    def __init__(self, label="FUNK"):
        self.spr = T.sprite([[(label, P.LIGHT)]], 50, stroke=4)

    def draw(self, frame, t, dur):
        T.blend(frame, self.spr, (OW - self.spr.shape[1]) // 2, 360, 0.95)
        rng = np.random.default_rng(int(t * 15))
        xs = np.arange(SAFE + 60, OW - SAFE - 60, 7)
        amp = 46 * (0.4 + 0.6 * rng.random(len(xs))) * np.sin(xs * 0.05 + t * 9)
        pts = np.stack([xs, 480 + amp], axis=1).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(frame, [pts], False, (0x47, 0xB3, 0xFF), 3, cv2.LINE_AA)


class TextOverlay(Overlay):
    def __init__(self, text, y=560):
        lines = T.wrap(str(text).upper(), 104, OW - 2 * SAFE)
        self.spr = T.sprite([[(ln, P.TEXT)] for ln in lines], 104, stroke=8)
        s, c = surface(self.spr.shape[1], 20, alpha=True)
        rect(c, 0, 0, self.spr.shape[1], 14, P.DANGER)
        self.bar = to_array(s)
        self.y = y

    def draw(self, frame, t, dur):
        k = ease_out_back(t / 0.3)
        spr = _scaled(self.spr, 0.8 + 0.2 * k)
        h, w = spr.shape[:2]
        f = ease_out(t / 0.15)
        T.blend(frame, spr, (OW - w) // 2, self.y, f)
        T.blend(frame, _scaled(self.bar, 1.0), (OW - self.bar.shape[1]) // 2, self.y + h - 8, f)


class WahlRad(Overlay):
    def __init__(self, optionen, gewinner=0, titel=None):
        self.n = len(optionen)
        size = 680
        s, c = surface(size, size, alpha=True)
        cx = cy = size / 2
        r = size / 2 - 14
        seg = 2 * math.pi / self.n
        for i in range(self.n):
            a0 = -math.pi / 2 + i * seg
            src(c, P.DANGER if i % 2 == 0 else "#101A2C")
            c.move_to(cx, cy)
            c.arc(cx, cy, r, a0, a0 + seg)
            c.close_path()
            c.fill()
            src(c, "#04070D")
            c.set_line_width(6)
            c.move_to(cx, cy)
            c.line_to(cx + r * math.cos(a0), cy + r * math.sin(a0))
            c.stroke()
        src(c, "#04070D")
        c.set_line_width(14)
        c.arc(cx, cy, r, 0, 2 * math.pi)
        c.stroke()
        self.wheel = to_array(s)
        for i, opt in enumerate(optionen):
            lab = T.sprite([[(str(opt).upper()[:14], P.TEXT)]], 66, stroke=4)
            mid = -math.pi / 2 + (i + 0.5) * seg
            lx, ly = cx + r * 0.62 * math.cos(mid), cy + r * 0.62 * math.sin(mid)
            ang = -math.degrees(mid) + (180 if math.cos(mid) < 0 else 0)
            lab = _rotated_expand(lab, ang)
            T.blend(self.wheel, lab, lx - lab.shape[1] / 2, ly - lab.shape[0] / 2)
        s2, c2 = surface(80, 90, alpha=True)
        poly(c2, [(40, 86), (4, 6), (76, 6)], P.LIGHT)
        self.pointer = to_array(s2)
        self.final = (gewinner + 0.5) * 360.0 / self.n
        self.titel = T.sprite([[(titel.upper(), P.TEXT)]], 80, stroke=6) if titel else None

    def draw(self, frame, t, dur):
        spin = max(dur - 0.6, 0.5)
        k = ease_out(t / spin)
        ang = (360 * 3 + self.final) * k
        h, w = self.wheel.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
        rot = cv2.warpAffine(self.wheel, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        x, y = (OW - w) // 2, 500
        T.blend(frame, rot, x, y, ease_out(t / 0.2))
        T.blend(frame, self.pointer, (OW - 80) // 2, y - 40, 1.0)
        if self.titel is not None:
            T.blend(frame, self.titel, (OW - self.titel.shape[1]) // 2, y - 190, 1.0)


def _rotated_expand(spr, deg):
    h, w = spr.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    cos, sin = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
    m[0, 2] += nw / 2 - w / 2
    m[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(spr, m, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


class Cta(Overlay):
    """Abstimmungsfrage mit zwei Optionen (letzte Szene jeder Folge)."""

    def __init__(self, frage, optionen):
        self.frage = T.sprite([[(ln, P.TEXT)] for ln in T.wrap(frage.upper(), 96, OW - 2 * SAFE)], 96, stroke=7)
        self.cards = []
        for label, opt in zip(("A", "B"), optionen):
            txt = opt.split(":", 1)[-1].strip() if ":" in opt[:3] else opt
            lines = T.wrap(txt.upper(), 66, OW - 2 * SAFE - 150)
            body = T.sprite([[(ln, P.TEXT)] for ln in lines], 66, stroke=0, align="left")
            w, h = OW - 2 * SAFE, max(body.shape[0] + 50, 150)
            s, c = surface(w, h, alpha=True)
            src(c, "#0B1220", 0.92)
            c.rectangle(0, 0, w, h)
            c.fill()
            rect(c, 0, 0, 110, h, P.DANGER if label == "A" else P.LIGHT)
            card = to_array(s)
            let = T.sprite([[(label, "#04070D")]], 92, stroke=0)
            T.blend(card, let, 55 - let.shape[1] // 2, (h - let.shape[0]) // 2 - 6)
            T.blend(card, body, 140, (h - body.shape[0]) // 2)
            self.cards.append(card)
        self.hint = T.sprite([[("MEISTGELIKTER KOMMENTAR ENTSCHEIDET", P.LIGHT)]], 50, stroke=4)

    def draw(self, frame, t, dur):
        dim = ease_out(t / 0.4) * 0.55
        frame[:] = cv2.convertScaleAbs(frame, alpha=1.0 - dim)
        T.blend(frame, self.frage, (OW - self.frage.shape[1]) // 2, 360, ease_out(t / 0.3))
        y = 700
        for i, card in enumerate(self.cards):
            k = ease_out((t - 0.35 - 0.2 * i) / 0.3)
            T.blend(frame, card, SAFE + int(60 * (1 - k)), y, k)
            y += card.shape[0] + 40
        T.blend(frame, self.hint, (OW - self.hint.shape[1]) // 2, y + 20, ease_out((t - 1.0) / 0.4))


def build(spec):
    typ = spec.get("type")
    if typ == "regel_karte":
        return RegelKarte(spec.get("nummer", 1), spec.get("text", ""))
    if typ == "funk":
        return Funk(spec.get("label", "FUNK"))
    if typ == "text":
        return TextOverlay(spec.get("text", ""), spec.get("y", 560))
    if typ == "wahl_rad":
        return WahlRad(spec.get("optionen", ["A", "B"]), spec.get("gewinner", 0), spec.get("titel"))
    raise KeyError(f"Unbekanntes Overlay: {typ}")
