"""Gezeichnete Figuren mit Gesicht: Skelett, Posen, Mimik, weiche Uebergaenge.

Jede Figur ist ein Satz Zahlen (Gelenke + Mimik). Pro Bild laufen die Zahlen federnd auf die Zielwerte zu,
dadurch ist jeder Wechsel von Pose oder Mimik eine Bewegung. Gezeichnet wird in zwei Durchgaengen:
"farbe" (wird danach beleuchtet) und "glut" (leuchtet selbst: Lampen, Augen)."""
import math
import random
import zlib

import cairocffi as cairo

from .draw import AUS, FLOOR, ellipse, glow, hexc, kurve, linie, misch, poly, rect, rrect, rrect_pfad, src, wx

HOEHE = 760.0
OL = 7.0                 # Umrissbreite

# Winkel in Grad, 0 = haengt nach unten, + = nach vorn. n* = naher Arm, f* = ferner Arm (Oberarm, Ellbogen)
_BASIS = dict(hueft=0, lean=0, n1=6, n2=14, f1=-8, f2=16, nfx=-40, nfy=0, ffx=40, ffy=0, kopf=0, schulter=0, finger=0)
POSEN = {
    "steht": {},
    "geht": dict(lean=5),
    "rennt": dict(lean=16),
    "schleicht": dict(lean=14, hueft=48, n1=38, n2=62, f1=26, f2=70, kopf=-6),
    "hockt": dict(hueft=128, lean=14, n1=48, n2=48, f1=42, f2=40, nfx=-62, ffx=62),
    "kniet": dict(hueft=150, lean=20, n1=70, n2=20, f1=50, f2=40, nfx=-90, ffx=70),
    "sitzt": dict(hueft=70, n1=42, n2=44, f1=36, f2=46, nfx=70, ffx=104),
    "zeigt": dict(n1=92, n2=2, f1=-10, f2=22, lean=4, finger=1),
    "greift": dict(n1=76, n2=8, f1=24, f2=30, lean=10),
    "drueckt": dict(n1=84, n2=6, f1=78, f2=10, lean=15, nfx=-84, ffx=34),
    "haelt": dict(n1=34, n2=78, f1=-8, f2=22, kopf=6),
    "funkt": dict(n1=42, n2=98, f1=-4, f2=24, kopf=3),
    "leuchtet": dict(n1=78, n2=10, f1=-10, f2=30, lean=5),
    "lauscht": dict(n1=-120, n2=-130, f1=-6, f2=22, lean=8, kopf=9),
    "weicht": dict(lean=-15, n1=64, n2=66, f1=58, f2=70, nfx=-88, ffx=24, kopf=-6, schulter=10),
    "zittert": dict(n1=20, n2=112, f1=4, f2=116, kopf=7, schulter=14, hueft=10),
    "schultern": dict(n1=-34, n2=-74, f1=34, f2=74, schulter=16, kopf=-7),
    "kopf_haelt": dict(n1=-118, n2=-116, f1=118, f2=116, schulter=12, kopf=6),
    "psst": dict(n1=44, n2=132, f1=-6, f2=14, finger=1),
    "winkt": dict(n1=-148, n2=-16, f1=-8, f2=16),
    "arme_verschraenkt": dict(n1=16, n2=94, f1=2, f2=92, lean=-3),
    "haende_hoch": dict(n1=-140, n2=-26, f1=140, f2=26, schulter=14),
    "liegt_wach": dict(hueft=70, n1=20, n2=60, f1=16, f2=60, nfx=70, ffx=104),
}
WACKEL = {"zittert": 1.0, "weicht": 0.35, "kopf_haelt": 0.5}

_MBASIS = dict(auge=1.0, pup=1.0, bh=0.0, bw=0.0, ba=0.0, mo=0.0, mk=0.05, mb=1.0, schweiss=0.0, zahn=0.0, leer=0.0)
MIMIK = {
    "neutral": {},
    "froh": dict(mk=0.9, mo=0.28, bh=6, auge=0.92, zahn=1),
    "laechelt": dict(mk=0.7, bh=3, auge=0.9),
    "skeptisch": dict(auge=0.72, ba=15, bw=0.12, mk=-0.25, mb=0.75),
    "ernst": dict(bw=0.38, auge=0.8, mk=-0.18, bh=-5),
    "angst": dict(auge=1.18, pup=0.66, bh=9, bw=-0.42, mo=0.22, mk=-0.65, schweiss=1, zahn=1),
    "schock": dict(auge=1.42, pup=0.42, bh=20, bw=-0.2, mo=0.95, mk=-0.1, mb=0.72, schweiss=1),
    "muede": dict(auge=0.42, bh=-2, bw=-0.12, mk=-0.2),
    "wuetend": dict(auge=0.85, bw=0.62, bh=-9, mk=-0.6, mo=0.18, zahn=1),
    "traurig": dict(auge=0.85, bw=-0.5, bh=4, mk=-0.8),
    "grinst": dict(auge=1.2, pup=0.4, mk=1.0, mo=0.42, mb=1.55, zahn=1, bh=8),
    "leer": dict(auge=1.15, leer=1, mk=0.0),
    "zu": dict(auge=0.0, mk=-0.1),
}

STILE = {
    "mika": dict(haut="#F2BC8E", haar="#4A2C1C", jacke="#F5811F", hose="#34537A", schuh="#2A2F3B", helm="#FFD338", streifen="#F3F7D0"),
    "brandt": dict(haut="#EFC8AC", haar="#B9BDC9", jacke="#8E2F4C", hose="#3A3148", schuh="#241E2C", brille=True, headset=True, bluse="#F1E9DD"),
    "falsch": dict(haut="#AEBCC4", haar="#20242C", jacke="#8F6A48", hose="#2B3A4C", schuh="#1D2028", helm="#BFA24A", streifen="#B9C0AE", schwarz=True),
    "dorf": dict(haut="#A9B7B4", haar="#4B4F57", jacke="#4F5F5A", hose="#30363F", schuh="#1E2127", dorf=True),
    "kind": dict(haut="#B4BFBE", haar="#3B3431", jacke="#C9B23A", hose="#39424E", schuh="#1E2127", dorf=True, kapuze=True),
}
DORF_JACKEN = ["#4F5F5A", "#5B4A44", "#47526B", "#6A5B3C", "#5A3F4E", "#3F5A63", "#665F58"]
KOPFBED = ["muetze", "hut", "tuch", "kapuze", "haar", "glatze", "hut", "muetze"]


def _p(name):
    d = dict(_BASIS)
    d.update(POSEN.get(name, {}))
    return d


def _m(name):
    d = dict(_MBASIS)
    d.update(MIMIK.get(name, {}))
    return d


class Figur:
    """Zustand einer Figur in einer Szene."""

    def __init__(self, spec):
        self.id = spec.get("id") or spec["wer"]
        self.wer = spec["wer"]
        self.stil = dict(STILE.get(self.wer, STILE["dorf"]))
        self.nr = int(spec.get("nr", 0))
        if self.stil.get("dorf"):
            self.stil["jacke"] = spec.get("jacke") or (self.stil["jacke"] if self.wer == "kind" else DORF_JACKEN[self.nr % len(DORF_JACKEN)])
            self.stil["kopfbed"] = "kapuze" if self.wer == "kind" else KOPFBED[self.nr % len(KOPFBED)]
        self.x = wx(spec.get("x", 0.5))
        self.y = FLOOR + float(spec.get("tiefe", 0))
        self.ziel_x = self.x
        self.tempo = 300.0
        self.dir = -1 if spec.get("blick") == "links" else 1
        self.flip = float(self.dir)
        self.h = float(spec.get("groesse", 0.62 if self.wer == "kind" else 1.0))
        self.pose = spec.get("pose", "steht")
        self.mimik = spec.get("mimik", "leer" if self.stil.get("dorf") else "neutral")
        self.haelt = spec.get("haelt")
        self.lampe = bool(spec.get("lampe", self.wer == "mika"))
        self.spricht = False
        self.augen = (0.5, 0.0)          # Blickrichtung der Pupillen (-1..1), + = nach vorn
        self.front = 1.0 if spec.get("blick") == "kamera" else 0.0
        self.w = {**_p(self.pose), **_m(self.mimik), "ax": 0.5, "ay": 0.0, "front": self.front}
        self.v = {k: 0.0 for k in self.w}
        self.phase = (zlib.crc32(self.id.encode()) % 100) / 100
        self.rng = random.Random(zlib.crc32(self.id.encode()))
        self.blinz = 0.8 + self.rng.random() * 2.5
        self.schritt = 0.0
        self.sichtbar = spec.get("sichtbar", True)
        self.alpha = 1.0 if self.sichtbar else 0.0
        self.sprung = 0.0
        self.tropf = 0.0

    # ---- Aktionen ----
    def tu(self, b):
        if "pose" in b:
            self.pose = b["pose"]
        if "mimik" in b:
            neu = b["mimik"]
            if neu in ("schock",) and self.mimik != neu:
                self.sprung = 1.0
            self.mimik = neu
        if "haelt" in b:
            self.haelt = b["haelt"] or None
        if "blick" in b:
            r = b["blick"]
            self.front = 1.0 if r == "kamera" else 0.0
            if r in ("links", "rechts"):
                self.dir = -1 if r == "links" else 1
            self.augen = {"hoch": (0.3, -0.9), "runter": (0.3, 0.9), "zurueck": (-1.0, 0.0), "kamera": (0.0, 0.0)}.get(r, (0.5, 0.0))
        if "nach" in b:
            self.ziel_x = wx(b["nach"])
            self.tempo = 640.0 if b.get("pose") == "rennt" else (170.0 if b.get("pose") == "schleicht" else 330.0)
            if abs(self.ziel_x - self.x) > 5 and "blick" not in b:
                self.dir = 1 if self.ziel_x > self.x else -1
        if "lampe" in b:
            self.lampe = bool(b["lampe"])
        if "spricht" in b:
            self.spricht = bool(b["spricht"])
        if "sichtbar" in b:
            self.sichtbar = bool(b["sichtbar"])

    def schritt_dt(self, t, dt, laut=0.0):
        laeuft = abs(self.ziel_x - self.x) > 3
        pose = self.pose
        if laeuft:
            d = self.ziel_x - self.x
            self.x += math.copysign(min(abs(d), self.tempo * dt), d)
            if pose not in ("rennt", "schleicht", "geht"):
                pose = "geht"
        elif pose in ("geht", "rennt") and self.ziel_x != self.x:
            pose = "steht"
        ziel = {**_p(pose), **_m(self.mimik)}
        ziel["ax"], ziel["ay"], ziel["front"] = self.augen[0], self.augen[1], self.front
        if pose in ("geht", "rennt", "schleicht"):
            f = {"geht": 1.55, "rennt": 2.7, "schleicht": 0.85}[pose]
            self.schritt += f * dt
            a = 2 * math.pi * self.schritt
            weite, hub, arm = {"geht": (88, 34, 26), "rennt": (150, 86, 58), "schleicht": (70, 40, 6)}[pose]
            ziel["nfx"] = -10 + weite * math.sin(a)
            ziel["ffx"] = 10 - weite * math.sin(a)
            ziel["nfy"] = -hub * max(0, math.cos(a))
            ziel["ffy"] = -hub * max(0, -math.cos(a))
            ziel["hueft"] += 10 * abs(math.sin(a))
            if pose != "schleicht":
                ziel["n1"], ziel["f1"] = -arm * math.sin(a), arm * math.sin(a)
                ziel["n2"] = ziel["f2"] = 26 if pose == "geht" else 84
                if self.haelt and pose == "geht":
                    ziel["n1"], ziel["n2"] = 42, 58
        # Atmen
        ziel["schulter"] += 3.0 * math.sin(2 * math.pi * (t * 0.34 + self.phase))
        if self.spricht:
            ziel["mo"] = max(ziel["mo"], min(1.0, laut * 1.5) * 0.7)
            ziel["kopf"] += 3 * math.sin(t * 5.2)
        if pose == "winkt":
            ziel["n2"] += 24 * math.sin(t * 11)
        self.blinz -= dt
        if self.blinz < 0.13 and self.mimik not in ("schock", "leer", "grinst"):
            ziel["auge"] = 0.0
        if self.blinz < 0:
            self.blinz = 1.6 + self.rng.random() * 3.2
        for k, z in ziel.items():
            steif, daempf = (900.0, 52.0) if k in ("auge", "mo") else ((520.0, 38.0) if k in ("nfx", "ffx", "nfy", "ffy") else (230.0, 24.0))
            x, v = self.w.get(k, z), self.v.get(k, 0.0)
            for _ in range(2):
                v += (steif * (z - x) - daempf * v) * dt / 2
                x += v * dt / 2
            self.w[k], self.v[k] = x, v
        self.flip += (self.dir - self.flip) * min(1, dt * 16)
        self.alpha += ((1.0 if self.sichtbar else 0.0) - self.alpha) * min(1, dt * 9)
        self.sprung *= math.exp(-dt * 7)
        self.tropf = (self.tropf + dt * 0.9) % 1.0
        self._zitter = WACKEL.get(self.pose, 0.0) + (0.25 if self.mimik in ("angst", "schock") else 0.0)
        self._t = t

    # ---- Geometrie ----
    @property
    def s(self):
        return self.h * HOEHE / 760.0

    def kopf_welt(self):
        lean = math.radians(self.w["lean"])
        r = 345
        return (self.x + self.flip * self.s * math.sin(lean) * r,
                self.y + self.s * (-265 + self.w["hueft"] - math.cos(lean) * r))

    def hand_welt(self):
        (hx, hy), _ = self._hand
        return self.x + self.flip * self.s * hx, self.y + self.s * hy

    _hand = ((60, -300), 0.0)


def _ik(hx, hy, fx, fy, l1, l2, vorn=1):
    dx, dy = fx - hx, fy - hy
    d = min(max(math.hypot(dx, dy), 1e-3), l1 + l2 - 0.5)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx)
    k = base - a * vorn
    return hx + l1 * math.cos(k), hy + l1 * math.sin(k)


def _glied(c, pts, b, farbe):
    linie(c, pts, b + 2 * OL, AUS)
    linie(c, pts, b, farbe)
    dunkel = misch(farbe, "#101828", 0.28)
    linie(c, [(x - b * 0.27, y + b * 0.08) for x, y in pts], b * 0.36, dunkel, 0.6)


def _arm(c, sx, sy, a1, a2, farbe, haut, streifen, finger, hand=True):
    r1, r2 = math.radians(a1), math.radians(a1 + a2)
    ex, ey = sx + 104 * math.sin(r1), sy + 104 * math.cos(r1)
    hx, hy = ex + 92 * math.sin(r2), ey + 92 * math.cos(r2)
    if hand:
        if finger > 0.3:
            fx, fy = hx + 58 * math.sin(r2), hy + 58 * math.cos(r2)
            linie(c, [(hx, hy), (fx, fy)], 17 + 2 * OL, AUS)
            linie(c, [(hx, hy), (fx, fy)], 17, haut)
        ellipse(c, hx + 13 * math.sin(r2), hy + 13 * math.cos(r2), 25, 25, haut, rand=AUS, rb=OL)
    ux, uy = hx - 17 * math.sin(r2), hy - 17 * math.cos(r2)
    _glied(c, [(sx, sy), (ex, ey), (ux - 12 * math.sin(r2), uy - 12 * math.cos(r2))], 50, farbe)
    if streifen:
        mx, my = ex + 40 * math.sin(r2), ey + 40 * math.cos(r2)
        nx, ny = math.cos(r2), -math.sin(r2)
        linie(c, [(mx - nx * 21, my - ny * 21), (mx + nx * 21, my + ny * 21)], 15, streifen, rund=False)
    return hx + 14 * math.sin(r2), hy + 14 * math.cos(r2), a1 + a2


def _bein(c, hx, hy, fx, fy, farbe, schuh):
    kx, ky = _ik(hx, hy, fx, fy - 26, 120, 118)
    _glied(c, [(hx, hy), (kx, ky), (fx, fy - 26)], 62, farbe)
    c.new_path()
    rrect(c, fx - 36, fy - 44, 92, 44, 19, schuh, rand=AUS, rb=OL)
    rect(c, fx - 32, fy - 11, 84, 7, misch(schuh, "#FFFFFF", 0.25))


def _torso_pfad(c, st):
    c.move_to(-84, 8)
    c.curve_to(-92, -80, -88, -150, -70 - st * 0.2, -214 - st)
    c.curve_to(-40, -238 - st, 40, -238 - st, 70 + st * 0.2, -214 - st)
    c.curve_to(88, -150, 92, -80, 84, 8)
    c.curve_to(40, 20, -40, 20, -84, 8)
    c.close_path()


def _gegenstand(c, typ, hx, hy, winkel, t):
    """Kleiner Gegenstand in der Hand (Farb-Durchgang)."""
    c.save()
    c.translate(hx, hy)
    if typ == "funkgeraet":
        c.rotate(math.radians(-8))
        linie(c, [(18, -70), (18, -122)], 13, AUS)
        linie(c, [(18, -70), (18, -118)], 6, "#3B4252")
        rrect(c, -32, -78, 64, 112, 12, "#3F4A5E", rand=AUS, rb=6)
        rrect(c, -21, -64, 42, 26, 4, "#9CE0B0", rand="#222233", rb=2)
        for i in range(4):
            rect(c, -18, -24 + i * 11, 36, 5, "#222A38")
    elif typ == "taschenlampe":
        c.rotate(math.radians(90 - winkel))
        rrect(c, -30, -16, 84, 32, 9, "#59657A", rand=AUS, rb=6)
        rrect(c, 46, -24, 32, 48, 7, "#7D8BA3", rand=AUS, rb=6)
    elif typ == "zettel":
        c.rotate(math.radians(-10))
        poly(c, [(-44, -76), (44, -70), (40, 34), (-48, 28)], "#F4EBD2", rand=AUS, rb=5)
        rect(c, -34, -58, 44, 10, "#D7263D")
        for i in range(4):
            rect(c, -34, -36 + i * 15, 62 - 9 * (i % 2), 5, "#5A5648")
    elif typ == "handy":
        rrect(c, -27, -62, 54, 98, 10, "#1C2434", rand=AUS, rb=6)
        rrect(c, -20, -52, 40, 76, 4, "#8FC7FF")
    elif typ == "schluessel":
        ellipse(c, 0, 26, 20, 20, "#E3B53C", rand=AUS, rb=5)
        ellipse(c, 0, 26, 8, 8, "#5A4312")
        rrect(c, -6, 44, 12, 60, 3, "#E3B53C", rand=AUS, rb=4)
        rect(c, 4, 84, 18, 8, "#E3B53C")
    elif typ == "kerze":
        rrect(c, -13, -60, 26, 84, 5, "#F1E6C6", rand=AUS, rb=5)
        poly(c, [(-9, -62), (0, -98 - 6 * math.sin(t * 13)), (9, -62)], "#FFC247")
    elif typ == "foto":
        c.rotate(math.radians(6))
        rrect(c, -46, -64, 92, 84, 4, "#F5F0E2", rand=AUS, rb=5)
        rect(c, -37, -55, 74, 56, "#5D7C95")
        ellipse(c, -8, -28, 11, 11, "#22303E")
        rect(c, -20, -18, 24, 19, "#22303E")
    elif typ == "axt":
        c.rotate(math.radians(-24))
        linie(c, [(0, 90), (0, -110)], 24, AUS)
        linie(c, [(0, 90), (0, -110)], 13, "#A8703C")
        poly(c, [(0, -118), (66, -140), (78, -74), (0, -72)], "#B9C4CF", rand=AUS, rb=6)
    c.restore()


GEGENSTAENDE = {"funkgeraet", "taschenlampe", "zettel", "handy", "schluessel", "kerze", "foto", "axt"}


def _gesicht(c, f, st):
    w = f.w
    fr = max(0.0, min(1.0, w["front"]))
    dx = 27 * (1 - fr)
    haut = st["haut"]
    auge = max(0.0, w["auge"])
    leer = w["leer"] > 0.5
    # Wangen / Nase
    ellipse(c, dx - 52, 34, 17, 11, "#E2766A" if not st.get("dorf") and not st.get("schwarz") else "#7E8C8C", 0.35)
    ellipse(c, dx + 48, 34, 14, 11, "#E2766A" if not st.get("dorf") and not st.get("schwarz") else "#7E8C8C", 0.35)
    # Augen
    for seite, ex in ((-1, dx - 32), (1, dx + 30)):
        rx, ry = 21, 25 * min(auge, 1.5)
        if ry < 3:
            kurve(c, (ex - 19, 0), (ex - 8, 9), (ex + 8, 9), (ex + 19, 0), 6.5, AUS)
        else:
            ellipse(c, ex, 0, rx * (1 + 0.12 * max(0, auge - 1)), ry, "#11161F" if (leer or st.get("schwarz")) else "#FFFFFF", rand=AUS, rb=5)
            if not leer and not st.get("schwarz"):
                pr = 11.5 * w["pup"]
                px = ex + w["ax"] * 8.5
                py = w["ay"] * min(9, ry * 0.4)
                ellipse(c, px, py, pr, min(pr, ry * 0.9), "#1B2230")
                ellipse(c, px + 3.4, py - 4, 3.4, 3.4, "#FFFFFF")
            if auge < 0.95 and not st.get("brille"):
                c.save()
                ellipse(c, ex, 0, 0.1, 0.1, haut)
                c.rectangle(ex - 27, -34, 54, max(0, 34 - ry * 0.55))
                c.clip()
                ellipse(c, ex, 0, 23, 27, haut)
                c.restore()
                linie(c, [(ex - 20, -ry * 0.55), (ex + 20, -ry * 0.55)], 5.5, AUS)
        # Braue
        by = -40 - w["bh"] - (w["ba"] if seite == 1 else 0)
        k = w["bw"] * 26 * (-seite)
        if not st.get("kapuze"):
            linie(c, [(ex - 20, by - (k if seite == 1 else -k) * 0.5 * seite), (ex + 20, by + (k if seite == 1 else -k) * 0.5 * seite)], 9, misch(st["haar"], "#0A0D14", 0.35))
    kurve(c, (dx + 4, 12), (dx + 17, 20), (dx + 14, 28), (dx + 2, 27), 5.5, misch(haut, "#5A2A18", 0.5))
    # Mund
    mo, mk, mb = max(0, w["mo"]), w["mk"], w["mb"]
    mx, my, b = dx + 1, 56, 27 * mb
    if mo < 0.07:
        kurve(c, (mx - b, my - mk * 7), (mx - b * 0.4, my + mk * 11), (mx + b * 0.4, my + mk * 11), (mx + b, my - mk * 7), 6.5, AUS)
    else:
        h = 46 * mo
        oben, unten = my - mk * 9 - h * 0.35, my + h * 0.75 + mk * 7

        def pfad():
            c.new_path()
            c.move_to(mx - b, my - mk * 9)
            c.curve_to(mx - b * 0.6, oben + mk * 10, mx + b * 0.6, oben + mk * 10, mx + b, my - mk * 9)
            c.curve_to(mx + b * 0.8, unten + 6, mx - b * 0.8, unten + 6, mx - b, my - mk * 9)
            c.close_path()
        c.save()
        pfad()
        c.clip()
        rect(c, mx - 60, my - 70, 120, 150, "#4A141C")
        if f.mimik == "grinst" and w["zahn"] > 0.5:
            rect(c, mx - 60, my - 70, 120, 150, "#F4F4EC")
            for i in range(-4, 5):
                linie(c, [(mx + i * b / 4.5, my - 40), (mx + i * b / 4.5, my + 50)], 2.6, "#5A5A55")
            kurve(c, (mx - b, my - mk * 5), (mx - b * .4, my + mk * 14), (mx + b * .4, my + mk * 14), (mx + b, my - mk * 5), 3, "#5A5A55")
        else:
            ellipse(c, mx + 3, unten + 2, b * 0.62, h * 0.34, "#C8505A")
            if w["zahn"] > 0.5:
                rect(c, mx - b, oben - 14, 2 * b, 14 + h * 0.34 + 4, "#FFFFFF")
        c.restore()
        pfad()
        src(c, AUS)
        c.set_line_width(5.5)
        c.stroke()
    if w["schweiss"] > 0.4:
        for k, (sx, sy) in enumerate(((dx - 72, -8), (dx + 66, -26))):
            u = (f.tropf + 0.45 * k) % 1.0
            yy = sy + 62 * u
            c.move_to(sx, yy - 15)
            c.curve_to(sx + 10, yy, sx + 9, yy + 11, sx, yy + 11)
            c.curve_to(sx - 9, yy + 11, sx - 10, yy, sx, yy - 15)
            src(c, "#9ADCFF", 0.95 * (1 - u) ** 0.5)
            c.fill()


def _kopf(c, f, st):
    haut = st["haut"]
    fr = max(0.0, min(1.0, f.w["front"]))
    bed = st.get("kopfbed")
    if st.get("headset") or f.wer == "brandt":          # Dutt
        ellipse(c, -58, -74, 46, 42, st["haar"], rand=AUS, rb=OL)
    if bed == "kapuze":
        ellipse(c, -6, -8, 122, 126, misch(st["jacke"], "#0B0F18", 0.25), rand=AUS, rb=OL)
    # Hals
    rrect(c, -30, 62, 56, 60, 12, misch(haut, "#6A3420", 0.3), rand=AUS, rb=OL)
    # Kopf
    c.move_to(-88, -18)
    c.curve_to(-94, -126, 96, -126, 92, -14)
    c.curve_to(92, 54, 58, 100, 8, 102)
    c.curve_to(-48, 102, -84, 58, -88, -18)
    c.close_path()
    src(c, haut)
    c.fill_preserve()
    src(c, AUS)
    c.set_line_width(OL)
    c.stroke()
    # Schatten hinten
    c.save()
    c.move_to(-88, -18)
    c.curve_to(-94, -126, 96, -126, 92, -14)
    c.curve_to(92, 54, 58, 100, 8, 102)
    c.curve_to(-48, 102, -84, 58, -88, -18)
    c.clip()
    ellipse(c, -96, 20, 48, 110, misch(haut, "#6A3420", 0.45), 0.5)
    c.restore()
    # Ohr
    ox = -76 - 14 * fr
    ellipse(c, ox, 14, 17, 23, haut, rand=AUS, rb=OL - 1)
    kurve(c, (ox - 6, 6), (ox + 6, 6), (ox + 6, 22), (ox - 4, 24), 4, misch(haut, "#6A3420", 0.5))
    c.save()
    c.translate(0, 7)
    _gesicht(c, f, st)
    c.restore()
    if st.get("helm"):
        c.save()
        c.translate(0, -9)
        # Haaransatz
        c.move_to(-90, -20)
        c.curve_to(-96, -60, -70, -76, -30, -72)
        c.line_to(-60, -40)
        c.line_to(-66, -8)
        c.close_path()
        src(c, st["haar"])
        c.fill_preserve()
        src(c, AUS)
        c.set_line_width(5)
        c.stroke()
        # Helm
        c.move_to(-104, -52)
        c.curve_to(-108, -168, 104, -172, 102, -52)
        c.close_path()
        src(c, st["helm"])
        c.fill_preserve()
        src(c, AUS)
        c.set_line_width(OL)
        c.stroke()
        c.save()
        c.move_to(-104, -52)
        c.curve_to(-108, -168, 104, -172, 102, -52)
        c.clip()
        ellipse(c, -84, -58, 58, 90, misch(st["helm"], "#8A4B00", 0.5), 0.6)
        ellipse(c, 34, -122, 34, 13, "#FFFFFF", 0.5)
        c.restore()
        rrect(c, -20, -142, 34, 92, 14, misch(st["helm"], "#FFFFFF", 0.18), rand=AUS, rb=5)
        rrect(c, -112, -64, 246 - 24 * fr, 23, 11, misch(st["helm"], "#B06A00", 0.18), rand=AUS, rb=OL)
        lx = 56 * (1 - fr) + 4 * fr
        rrect(c, lx - 34, -124, 68, 52, 13, "#4B566B", rand=AUS, rb=6)
        ellipse(c, lx + 6, -98, 21, 21, "#FFF3C4" if f.lampe else "#7B8596", rand=AUS, rb=5)
        c.restore()
    elif bed in ("muetze", "hut", "tuch", "haar") or f.wer == "brandt":
        farbe = {"muetze": misch(st["jacke"], "#141A26", 0.35), "hut": "#3A332E", "tuch": misch(st["jacke"], "#D9CDB2", 0.35)}.get(bed, st["haar"])
        c.move_to(-94, -26)
        c.curve_to(-104, -142, 100, -146, 96, -30)
        c.curve_to(64, -70, 0, -82, -48, -50)
        c.curve_to(-70, -36, -74, -10, -78, 12)
        c.close_path()
        src(c, farbe)
        c.fill_preserve()
        src(c, AUS)
        c.set_line_width(OL)
        c.stroke()
        if bed == "hut":
            rrect(c, -84, -178, 166, 110, 26, farbe, rand=AUS, rb=OL)
            ellipse(c, 0, -70, 142, 21, farbe, rand=AUS, rb=OL)
            rect(c, -80, -98, 158, 16, "#151210")
        if bed == "muetze":
            rrect(c, -98, -76, 196, 34, 14, misch(farbe, "#FFFFFF", 0.12), rand=AUS, rb=OL)
    if st.get("brille"):
        dx = 27 * (1 - fr)
        for ex in (dx - 34, dx + 34):
            ellipse(c, ex, 6, 31, 30, "#DCEBFF", 0.93, rand="#232838", rb=6)
            poly(c, [(ex - 20, 20), (ex - 4, -18), (ex + 8, -18), (ex - 9, 27)], "#FFFFFF", 0.95)
        linie(c, [(dx - 4, -2), (dx + 4, -2)], 6, "#232838")
        linie(c, [(dx - 64, 2), (-74 - 14 * fr, 6)], 6, "#232838")
    if st.get("headset"):
        kurve(c, (-78, -6), (-90, -150), (84, -150), (80, -30), 13, AUS)
        kurve(c, (-78, -6), (-90, -150), (84, -150), (80, -30), 6, "#5C667C")
        ellipse(c, -78 - 14 * fr, 12, 23, 31, "#39435A", rand=AUS, rb=6)
        kurve(c, (-76 - 14 * fr, 36), (-60, 92), (-26, 96), (-8, 82), 7, "#39435A")
        ellipse(c, -6, 80, 11, 9, "#1C2230", rand=AUS, rb=3)


def zeichne(c, f, t, durchgang="farbe"):
    if f.alpha < 0.02:
        return
    w, st, s = f.w, f.stil, f.s
    flip = f.flip if abs(f.flip) > 0.12 else math.copysign(0.12, f.flip or 1)
    z = f._zitter
    jx = z * 3.2 * math.sin(t * 61 + f.phase * 9)
    huepf = -34 * f.sprung * abs(math.sin(min(1, f.sprung) * math.pi))
    c.save()
    c.translate(f.x + jx, f.y)
    c.scale(s * flip, s)
    if f.alpha < 0.98:
        c.push_group()
    hy = -265 + w["hueft"] + huepf
    if durchgang == "farbe":
        ellipse(c, 0, 4, 128, 19, "#04070D", 0.42)
        dunkel = lambda h: misch(h, "#0E1626", 0.24)
        # ferne Seite
        _bein(c, 34, hy + 6, w["ffx"], w["ffy"] + huepf, dunkel(st["hose"]), dunkel(st["schuh"]))
    c.save()
    c.translate(0, hy)
    c.rotate(math.radians(w["lean"]))
    schulter = w["schulter"]
    if durchgang == "farbe":
        _arm(c, 58, -196 - schulter, w["f1"], w["f2"], dunkel(st["jacke"]), dunkel(st["haut"]), dunkel(st["streifen"]) if st.get("streifen") else None, 0)
        c.restore()
        _bein(c, -34, hy + 6, w["nfx"], w["nfy"] + huepf, st["hose"], st["schuh"])
        c.save()
        c.translate(0, hy)
        c.rotate(math.radians(w["lean"]))
        # Rumpf
        _torso_pfad(c, schulter)
        src(c, st["jacke"])
        c.fill_preserve()
        c.save()
        c.clip()
        hx = st["jacke"]
        ellipse(c, -100, -90, 46, 170, misch(hx, "#101828", 0.4), 0.6)
        if st.get("streifen"):
            rect(c, -100, -92, 200, 24, st["streifen"])
            rect(c, -100, -46, 200, 24, st["streifen"])
            rect(c, -50, -240, 20, 150, st["streifen"])
            rect(c, 36, -240, 20, 150, st["streifen"])
            linie(c, [(12, -230), (12, 20)], 5, misch(hx, "#101828", 0.55))
        if st.get("bluse"):
            poly(c, [(-14, -240), (52, -240), (22, -120)], st["bluse"])
            for i in range(3):
                ellipse(c, 24, -92 + i * 36, 6, 6, "#E7C983")
        if st.get("dorf"):
            linie(c, [(10, -230), (10, 20)], 5, misch(hx, "#101828", 0.5))
            for i in range(4):
                ellipse(c, 22, -180 + i * 48, 6, 6, "#1A1D24")
        c.restore()
        _torso_pfad(c, schulter)
        src(c, AUS)
        c.set_line_width(OL)
        c.stroke()
        if f.wer in ("mika", "falsch"):
            rrect(c, -66, -14, 132, 21, 8, "#2A2F3B", rand=AUS, rb=5)
            if f.haelt != "funkgeraet":
                rrect(c, -86, -34, 32, 54, 7, "#3F4A5E", rand=AUS, rb=5)
                linie(c, [(-64, -34), (-64, -58)], 6, AUS)
    # Kopf
    c.save()
    c.translate(6, -300 - schulter * 0.6)
    c.rotate(math.radians(w["kopf"]))
    if durchgang == "farbe":
        if f.wer in ("mika", "falsch"):
            rrect(c, -56, 78, 112, 36, 15, misch(st["jacke"], "#101828", 0.2), rand=AUS, rb=OL)
        _kopf(c, f, st)
    else:
        fr = max(0.0, min(1.0, w["front"]))
        if st.get("helm") and f.lampe:
            lx = 56 * (1 - fr) + 10
            ellipse(c, lx, -107, 19, 19, "#FFF8DC")
            glow(c, lx, -107, 150, "#FFDC8A", 0.7)
        if w["leer"] > 0.5 and st.get("dorf"):
            dx = 27 * (1 - fr)
            for ex in (dx - 32, dx + 30):
                ellipse(c, ex, 7, 8.5, 9.5, "#FFF6C9")
                glow(c, ex, 7, 44, "#FFE9A0", 0.6)
        if st.get("schwarz"):
            dx = 27 * (1 - fr)
            for ex in (dx - 32, dx + 30):
                ellipse(c, ex + 3, 7, 5, 5, "#FF5A4A")
                glow(c, ex + 3, 7, 30, "#FF3A2A", 0.7)
        if st.get("brille"):
            dx = 27 * (1 - fr)
            for ex in (dx - 34, dx + 34):
                ellipse(c, ex, 6, 26, 25, "#CFE6FF", 0.42)
    c.restore()
    if durchgang == "farbe":
        # naher Arm zuletzt, Gegenstand davor
        ar, wi = math.radians(w["lean"]), 0
        nx0 = -58
        r1, r2 = math.radians(w["n1"]), math.radians(w["n1"] + w["n2"])
        hx_ = nx0 + 104 * math.sin(r1) + 106 * math.sin(r2)
        hy_ = -196 - schulter + 104 * math.cos(r1) + 106 * math.cos(r2)
        if f.haelt in GEGENSTAENDE and f.haelt not in ("taschenlampe",):
            _gegenstand(c, f.haelt, hx_, hy_, w["n1"] + w["n2"], t)
        _arm(c, nx0, -196 - schulter, w["n1"], w["n2"], st["jacke"], st["haut"], st.get("streifen"), w["finger"])
        if f.haelt == "taschenlampe":
            _gegenstand(c, f.haelt, hx_, hy_, w["n1"] + w["n2"], t)
        gx = hx_ * math.cos(ar) - hy_ * math.sin(ar)
        gy = hy + hx_ * math.sin(ar) + hy_ * math.cos(ar)
        f._hand = ((gx, gy), w["n1"] + w["n2"] - w["lean"])
    c.restore()
    if durchgang != "farbe" and f.haelt:
        (gx, gy), _ = f._hand
        if f.haelt == "kerze":
            glow(c, gx, gy - 80, 260, "#FFB84D", 0.6)
        elif f.haelt == "handy":
            rrect(c, gx - 20, gy - 52, 40, 76, 4, "#A9D6FF", 0.85)
            glow(c, gx, gy - 14, 170, "#7DB8FF", 0.4)
        elif f.haelt == "funkgeraet":
            ellipse(c, gx + 20, gy - 76, 5, 5, "#FF4A3A")
            glow(c, gx + 20, gy - 76, 44, "#FF4A3A", 0.7)
    if f.alpha < 0.98:
        c.pop_group_to_source()
        c.paint_with_alpha(f.alpha)
    c.restore()


def lichter(f):
    """Licht, das eine Figur mitbringt: (art, daten...). Weltkoordinaten."""
    out = []
    if f.alpha < 0.3:
        return out
    kx, ky = f.kopf_welt()
    out.append(("rund", kx, ky + 190 * f.s, 520 * f.s, "#C6D4F0", 0.36 if not f.stil.get("dorf") else 0.12))
    if f.stil.get("helm") and f.lampe:
        nick = math.radians(f.w["kopf"] * 0.8 + f.w["lean"] * 0.5 + f.w["ay"] * 14)
        ang = nick if f.flip > 0 else math.pi - nick
        lx, ly = kx + 62 * f.flip * f.s, ky - 98 * f.s
        out.append(("kegel", lx, ly, ang, 0.30, 1250, "#FFE2A0", 1.05))
        out.append(("rund", kx + 50 * f.flip, ky, 340 * f.s, "#FFE6B8", 0.55))
    (gx, gy), wi = f._hand
    hx, hy = f.x + f.flip * f.s * gx, f.y + f.s * gy
    if f.haelt == "taschenlampe":
        a = math.radians(90 - wi)
        ang = a if f.flip > 0 else math.pi - a
        out.append(("kegel", hx + 70 * f.flip * f.s, hy, ang, 0.26, 1300, "#EAF2FF", 1.2))
    elif f.haelt == "kerze":
        out.append(("rund", hx, hy - 80, 620, "#FFB455", 0.95))
    elif f.haelt == "handy":
        out.append(("rund", hx, hy - 20, 330, "#86BEFF", 0.75))
    return out


# ---- Rohr 4 ------------------------------------------------------------------------------------
class Rohr4:
    """Das Etwas im Rohr: schwarze Oeffnung, Augen, lange Finger. offen/augen/finger 0..1."""

    def __init__(self, x, y, r):
        self.x, self.y, self.r = x, y, r
        self.z = dict(augen=0.0, finger=0.0, naeher=0.0)
        self.w = dict(self.z)
        self.blinz = 2.0
        self.zu = 0.0

    def tu(self, b):
        st = b.get("zustand")
        self.z.update({"zu": dict(augen=0, finger=0, naeher=0), "augen": dict(augen=1, finger=0, naeher=0),
                       "finger": dict(augen=1, finger=1, naeher=0.35), "raus": dict(augen=1, finger=1, naeher=1)}.get(st, {}))

    def schritt_dt(self, t, dt):
        for k in self.w:
            self.w[k] += (self.z[k] - self.w[k]) * min(1, dt * (9 if k == "augen" else 3.2))
        self.blinz -= dt
        self.zu = 1.0 if self.blinz < 0.12 and self.z['finger'] < 0.5 else 0.0
        if self.blinz < 0:
            self.blinz = 2.4

    def zeichne(self, c, t, durchgang):
        x, y, r = self.x, self.y, self.r
        if durchgang == "farbe":
            n = self.w["finger"]
            if n > 0.02:
                for seite in (-1, 1):
                    for i in range(4):
                        a = math.radians(90 + seite * (28 + i * 21) + 2.4 * math.sin(t * 3 + i))
                        bx, by = x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86
                        l1 = r * (0.30 + 0.05 * (i % 2)) * n
                        gx, gy = bx + math.cos(a) * l1, by + math.sin(a) * l1
                        tx = gx + math.cos(a + seite * 0.5) * l1 * 0.95
                        ty = gy + math.sin(a) * l1 * 0.6 + r * 0.16 * n
                        pts = [(x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5), (bx, by), (gx, gy), (tx, ty)]
                        linie(c, pts[1:], r * 0.105 + 7, "#7F93B5", 0.55 * n)
                        linie(c, pts, r * 0.105, "#070A10")
                        ellipse(c, gx, gy, r * 0.066, r * 0.066, "#070A10")
                        poly(c, [(tx - r * 0.045, ty - r * 0.02), (tx + r * 0.045, ty - r * 0.02), (tx, ty + r * 0.12)], "#D5DCE8")
        else:
            a = self.w["augen"] * (1 - self.zu)
            if a > 0.03:
                g = 1 + 0.55 * self.w["naeher"]
                wob = 3 * math.sin(t * 1.7)
                for seite in (-1, 1):
                    ex, ey = x + seite * r * 0.27 * g + wob, y - r * 0.10
                    ellipse(c, ex, ey, r * 0.125 * g, r * 0.155 * g * a, "#FFF7D2")
                    ellipse(c, ex + wob * 0.6, ey, r * 0.036 * g, r * 0.12 * g * a, "#120A04")
                    glow(c, ex, ey, r * 0.62 * g, "#FFDF7A", 0.5 * a)
                if self.w["naeher"] > 0.7:
                    k = (self.w["naeher"] - 0.7) / 0.3
                    kurve(c, (x - r * 0.42, y + r * 0.22), (x - r * 0.2, y + r * (0.22 + 0.36 * k)), (x + r * 0.2, y + r * (0.22 + 0.36 * k)), (x + r * 0.42, y + r * 0.22), r * 0.05, "#FFF7D2", 0.9 * k)
