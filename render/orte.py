"""Orte der Serie: farbig gemalte Buehnenbilder, dazu Lichtquellen, bewegte Details und Ankerpunkte.

Jeder Ort liefert:
  malen(c)        Kulisse (einmal gemalt, Weltkoordinaten 1680x2240, Boden bei FLOOR)
  ambient         Grundlicht (Farbe, Staerke)
  licht(t)        Liste von Lichtern: ("rund", x, y, r, farbe, staerke) / ("kegel", x, y, winkel, oeffnung, laenge, farbe, staerke)
  farbe(c, t) / glut(c, t)   bewegte Details vor/nach der Beleuchtung
  anker           Punkte fuer Kamera und Gegenstaende
"""
import math
import random

import cairocffi as cairo

from .draw import (AUS, FLOOR, PH, PW, ellipse, glow, hexc, hgrad, kurve, linie, misch, poly, rect, rrect, src, vgrad)
from . import text as T

O = 6                      # Umriss


def schrift(c, txt, x, y, size, farbe="#F2F2F2", a=1.0, mitte=True):
    spr = T.sprite([[(txt, farbe)]], size, stroke=0, pad=2)
    from .draw import bild
    bild(c, spr, x - spr.shape[1] / 2 if mitte else x, y, a)


# ---- Bausteine ----
def kachelwand(c, y0, y1, farbe, fuge, bw=110, bh=62, seed=1, x0=0, x1=PW, streu=0.10):
    rng = random.Random(seed)
    rect(c, x0, y0, x1 - x0, y1 - y0, fuge)
    y, reihe = y0, 0
    while y < y1:
        x = x0 - (bw / 2 if reihe % 2 else 0)
        while x < x1:
            f = misch(farbe, rng.choice(["#FFFFFF", "#0B1220"]), rng.random() * streu)
            a, b = max(x + 3, x0), min(x + bw - 3, x1)
            if b > a:
                rect(c, a, y + 3, b - a, min(bh - 6, y1 - y - 3), f)
            x += bw
        y += bh
        reihe += 1


def flecken(c, n, y0, y1, farbe, seed=1, a=0.16):
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.uniform(0, PW), rng.uniform(y0, y1)
        r = rng.uniform(30, 120)
        ellipse(c, x, y, r, r * rng.uniform(0.4, 0.9), farbe, a * rng.uniform(0.4, 1))
        if rng.random() < 0.5:
            rect(c, x - 5, y, 10, rng.uniform(60, 220), farbe, a * 0.8)


def boden(c, farbe, y=FLOOR - 70, art="platten", seed=2):
    vgrad(c, 0, y, PW, PH - y, misch(farbe, "#FFFFFF", 0.08), misch(farbe, "#060A12", 0.55))
    rect(c, 0, y, PW, 8, AUS)
    if art == "platten":
        for i in range(-8, 9):
            linie(c, [(PW / 2 + i * 150, y), (PW / 2 + i * 420, PH)], 4, misch(farbe, "#060A12", 0.45))
        for k in (0.10, 0.26, 0.5, 0.82):
            yy = y + (PH - y) * k
            rect(c, 0, yy, PW, 4, misch(farbe, "#060A12", 0.45))
    elif art == "gras":
        rng = random.Random(seed)
        for _ in range(240):
            x, yy = rng.uniform(0, PW), rng.uniform(y, PH)
            h = 14 + (yy - y) * 0.06
            linie(c, [(x, yy), (x + rng.uniform(-9, 9), yy - h)], 5, misch(farbe, rng.choice(["#9DB88A", "#0A1210"]), 0.35))
    elif art == "gitter":
        for i in range(0, PW, 60):
            linie(c, [(i, y), (PW / 2 + (i - PW / 2) * 2.4, PH)], 5, misch(farbe, "#060A12", 0.5))
        for k in range(12):
            yy = y + (PH - y) * (k / 12) ** 1.4
            rect(c, 0, yy, PW, 5, misch(farbe, "#060A12", 0.5))


def rohr(c, x0, y0, x1, y1, d, farbe, flansche=(0.12, 0.88)):
    waagrecht = abs(x1 - x0) > abs(y1 - y0)
    if waagrecht:
        x0, x1 = min(x0, x1), max(x0, x1)
        rect(c, x0, y0 - d / 2 - O, x1 - x0, d + 2 * O, AUS)
        vgrad(c, x0, y0 - d / 2, x1 - x0, d, misch(farbe, "#FFFFFF", 0.25), misch(farbe, "#0A0F1A", 0.45))
        rect(c, x0, y0 - d * 0.28, x1 - x0, d * 0.10, "#FFFFFF", 0.30)
        for f in flansche:
            fx = x0 + (x1 - x0) * f
            rrect(c, fx - 17, y0 - d / 2 - 14, 34, d + 28, 6, misch(farbe, "#1A2233", 0.2), rand=AUS, rb=O)
            for s in (-1, 1):
                ellipse(c, fx, y0 + s * d * 0.32, 5, 5, AUS)
    else:
        y0, y1 = min(y0, y1), max(y0, y1)
        rect(c, x0 - d / 2 - O, y0, d + 2 * O, y1 - y0, AUS)
        hgrad(c, x0 - d / 2, y0, d, y1 - y0, misch(farbe, "#FFFFFF", 0.2), misch(farbe, "#0A0F1A", 0.45))
        rect(c, x0 - d * 0.28, y0, d * 0.10, y1 - y0, "#FFFFFF", 0.26)
        for f in flansche:
            fy = y0 + (y1 - y0) * f
            rrect(c, x0 - d / 2 - 14, fy - 17, d + 28, 34, 6, misch(farbe, "#1A2233", 0.2), rand=AUS, rb=O)


def ventil(c, x, y, r, farbe="#D7403A", w=0.0):
    rrect(c, x - 9, y, 18, r * 1.5, 5, "#59657A", rand=AUS, rb=O)
    c.save()
    c.translate(x, y)
    c.rotate(w)
    ellipse(c, 0, 0, r, r, farbe, rand=AUS, rb=O)
    ellipse(c, 0, 0, r * 0.68, r * 0.68, misch(farbe, "#0A0F1A", 0.7), rand=AUS, rb=O - 1)
    for i in range(3):
        a = i * math.pi / 3
        linie(c, [(-r * 0.8 * math.cos(a), -r * 0.8 * math.sin(a)), (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a))], 13, AUS)
        linie(c, [(-r * 0.8 * math.cos(a), -r * 0.8 * math.sin(a)), (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a))], 7, farbe)
    ellipse(c, 0, 0, r * 0.2, r * 0.2, "#C9D2DE", rand=AUS, rb=4)
    c.restore()


def manometer(c, x, y, r, t=None, wert=0.4):
    ellipse(c, x, y, r, r, "#E9EDF0", rand=AUS, rb=O)
    c.new_path()
    src(c, "#D7403A")
    c.set_line_width(r * 0.16)
    c.arc(x, y, r * 0.72, math.radians(-30), math.radians(35))
    c.stroke()
    a = math.radians(-215 + 250 * wert + (7 * math.sin(t * 3.1 + x) if t is not None else 0))
    linie(c, [(x, y), (x + r * 0.66 * math.cos(a), y + r * 0.66 * math.sin(a))], r * 0.1, "#1B2230")
    ellipse(c, x, y, r * 0.12, r * 0.12, "#1B2230")


def schild(c, x, y, w, h, txt, farbe="#F2C230", tf="#1B2230", size=None):
    rrect(c, x - w / 2, y - h / 2, w, h, 10, farbe, rand=AUS, rb=O)
    size = size or int(h * 0.62)
    schrift(c, txt, x, y - size * 0.80, size, tf)


def haengelampe(c, x, y, farbe="#3F8F7F"):
    linie(c, [(x, 0), (x, y - 60)], 9, AUS)
    poly(c, [(x - 26, y - 66), (x + 26, y - 66), (x + 92, y), (x - 92, y)], farbe, rand=AUS, rb=O)
    poly(c, [(x - 20, y - 58), (x - 6, y - 58), (x - 40, y - 8), (x - 74, y - 8)], "#FFFFFF", 0.22)


def birne(c, x, y, an=1.0, farbe="#FFE9A8"):
    ellipse(c, x, y + 8, 30, 24, farbe, an)
    if an > 0.05:
        glow(c, x, y + 10, 230, farbe, 0.55 * an)


def tuer(c, x, y, w, h, farbe, griff=1, fenster=False):
    rect(c, x - w / 2 - 24, y - h - 24, w + 48, h + 24, misch(farbe, "#0A0F1A", 0.45))
    rrect(c, x - w / 2, y - h, w, h, 6, farbe, rand=AUS, rb=O + 2)
    for k in (0.10, 0.56):
        rrect(c, x - w * 0.36, y - h * (1 - k), w * 0.72, h * 0.34, 8, misch(farbe, "#0A0F1A", 0.14), rand=misch(farbe, "#0A0F1A", 0.5), rb=4)
    if fenster:
        rrect(c, x - w * 0.22, y - h * 0.86, w * 0.44, h * 0.22, 6, "#0C1626", rand=AUS, rb=O)
    ellipse(c, x + griff * w * 0.38, y - h * 0.48, 13, 13, "#E3B53C", rand=AUS, rb=5)


def fenster(c, x, y, w, h, himmel="#16294A", rahmen="#8A6A4C", sprossen=2):
    rrect(c, x - w / 2 - 20, y - h / 2 - 20, w + 40, h + 40, 8, rahmen, rand=AUS, rb=O)
    vgrad(c, x - w / 2, y - h / 2, w, h, himmel, misch(himmel, "#5E86B8", 0.35))
    for i in range(1, sprossen):
        rect(c, x - w / 2 + i * w / sprossen - 7, y - h / 2, 14, h, rahmen)
    rect(c, x - w / 2, y - 7, w, 14, rahmen)
    rrect(c, x - w / 2 - 34, y + h / 2 + 14, w + 68, 26, 6, misch(rahmen, "#FFFFFF", 0.12), rand=AUS, rb=O)


def kiste(c, x, y, s, farbe="#A87443"):
    rrect(c, x - s / 2, y - s, s, s, 5, farbe, rand=AUS, rb=O)
    for k in (0.33, 0.66):
        rect(c, x - s / 2 + 3, y - s * k, s - 6, 5, misch(farbe, "#0A0F1A", 0.45))
    linie(c, [(x - s * 0.42, y - s * 0.08), (x + s * 0.42, y - s * 0.92)], 13, misch(farbe, "#FFFFFF", 0.12))


def fass(c, x, y, w=130, h=190, farbe="#2F7F8C"):
    rrect(c, x - w / 2, y - h, w, h, 14, farbe, rand=AUS, rb=O)
    hgrad(c, x - w / 2 + 4, y - h + 6, w - 8, h - 12, "#FFFFFF", "#0A0F1A", 0.18, 0.4)
    for k in (0.3, 0.68):
        rect(c, x - w / 2, y - h * k, w, 9, AUS)


def mond(c, x, y, r):
    glow(c, x, y, r * 5, "#9FC0F0", 0.35)
    ellipse(c, x, y, r, r, "#F3EFD9")
    ellipse(c, x - r * 0.3, y - r * 0.2, r * 0.2, r * 0.16, "#D6D1B8")
    ellipse(c, x + r * 0.28, y + r * 0.3, r * 0.27, r * 0.2, "#D6D1B8")


def himmel(c, y1, oben="#0F2145", unten="#4C6EA0", seed=4):
    vgrad(c, 0, 0, PW, y1, oben, unten)
    rng = random.Random(seed)
    for _ in range(90):
        r = rng.uniform(1.5, 4)
        ellipse(c, rng.uniform(0, PW), rng.uniform(0, y1 * 0.7), r, r, "#EAF2FF", rng.uniform(0.3, 0.9))


def baeume(c, y, farbe, n=16, seed=3, h=(240, 460)):
    rng = random.Random(seed)
    for i in range(n):
        x = PW * (i + rng.uniform(-0.3, 0.3)) / (n - 1)
        hh = rng.uniform(*h)
        b = hh * 0.30
        for k in range(3):
            yy = y - hh * (0.18 + 0.27 * k)
            bb = b * (1 - 0.26 * k)
            poly(c, [(x - bb, yy), (x, yy - hh * 0.40), (x + bb, yy)], farbe)
        rect(c, x - 9, y - hh * 0.2, 18, hh * 0.2, farbe)


def haus(c, x, y, w, h, farbe, dach, fensterlicht, seed=0):
    rng = random.Random(seed)
    rect(c, x, y - h, w, h, farbe)
    linie(c, [(x, y), (x, y - h), (x + w, y - h), (x + w, y)], O, AUS)
    for k in range(1, 3):                       # Fachwerk
        rect(c, x, y - h * k / 3, w, 11, "#4A3226")
    linie(c, [(x + 8, y - h / 3), (x + w * 0.32, y - 4)], 11, "#4A3226")
    linie(c, [(x + w - 8, y - h / 3), (x + w * 0.68, y - 4)], 11, "#4A3226")
    poly(c, [(x - 26, y - h), (x + w / 2, y - h - w * 0.55), (x + w + 26, y - h)], dach, rand=AUS, rb=O)
    out = []
    for r in range(2):
        for s in range(2):
            fx, fy = x + w * (0.27 + 0.46 * s), y - h * (0.80 - 0.33 * r)
            an = rng.random() < fensterlicht
            rrect(c, fx - 32, fy - 34, 64, 74, 4, "#FFD27A" if an else "#22344E", rand=AUS, rb=5)
            rect(c, fx - 3, fy - 34, 6, 74, "#4A3226")
            if an:
                out.append((fx, fy))
    return out


def schaltpult(c, y, x0=170, x1=1510, farbe="#5E7F86"):
    """Pult auf Hoehe der Haende, mit Knoepfen."""
    poly(c, [(x0 + 60, y - 96), (x1 - 60, y - 96), (x1, y), (x0, y)], misch(farbe, "#FFFFFF", 0.14), rand=AUS, rb=O)
    rrect(c, x0, y, x1 - x0, FLOOR - 20 - y, 8, farbe, rand=AUS, rb=O)
    for i in range(4):
        w = (x1 - x0) / 4
        rrect(c, x0 + i * w + 22, y + 34, w - 44, FLOOR - 90 - y, 8, misch(farbe, "#0A0F1A", 0.16), rand=misch(farbe, "#0A0F1A", 0.5), rb=4)
        ellipse(c, x0 + i * w + w - 52, y + 90, 8, 8, "#E3B53C", rand=AUS, rb=3)
    rng = random.Random(8)
    for i in range(26):
        x = x0 + 110 + i * (x1 - x0 - 220) / 25
        for k in range(2):
            ellipse(c, x + (k * 8), y - 66 + k * 34, 9, 8, rng.choice(["#D7403A", "#E9EDF0", "#F2C230", "#3E4C60", "#3E4C60"]), rand=AUS, rb=3)


def led_reihe(c, t, y, x0, x1, n=9, seed=2):
    rng = random.Random(seed)
    for i in range(n):
        x = x0 + i * (x1 - x0) / (n - 1)
        f = rng.choice(["#FF5A4A", "#6BE58A", "#FFC247"])
        an = 0.35 + 0.65 * (math.sin(t * rng.uniform(1.5, 6) + i * 1.7) > 0)
        ellipse(c, x, y, 9, 9, f, an)
        glow(c, x, y, 42, f, 0.5 * an)


def tropfen(c, t, x, y0, y1, takt=1.6, versatz=0.0, farbe="#A8DCF5"):
    u = ((t + versatz) % takt) / 0.55
    if u < 1:
        y = y0 + (y1 - y0) * u * u
        c.new_path()
        c.move_to(x, y - 22)
        c.curve_to(x + 11, y, x + 9, y + 12, x, y + 12)
        c.curve_to(x - 9, y + 12, x - 11, y, x, y - 22)
        src(c, farbe)
        c.fill()
    elif u < 1.6:
        k = (u - 1) / 0.6
        c.save()
        c.translate(x, y1)
        c.scale(1, 0.32)
        c.new_path()
        c.arc(0, 0, 14 + 60 * k, 0, 2 * math.pi)
        c.restore()
        src(c, farbe, 0.8 * (1 - k))
        c.set_line_width(6)
        c.stroke()


def pfuetze(c, x, y, rx, ry):
    ellipse(c, x, y, rx, ry, "#5F93AD", 0.85, rand=misch("#5F93AD", "#0A0F1A", 0.5), rb=4)
    ellipse(c, x - rx * 0.25, y - ry * 0.25, rx * 0.4, ry * 0.25, "#CFEBF7", 0.55)


# ---- Orte ----
class Ort:
    ambient = ("#7E9CD8", 0.42)
    anker = {}
    rohr4 = None
    aussen = False

    def malen(self, c):
        raise NotImplementedError

    def licht(self, t):
        return []

    def farbe(self, c, t):
        pass

    def glut(self, c, t):
        pass


class EingangTor(Ort):
    """Werkstor von aussen: Backsteinbau, grosses Metalltor, Lampe darueber."""
    ambient = ("#7FA4E6", 0.52)
    aussen = True
    anker = {"tor": (1130, 1180), "schild": (840, 470)}

    def malen(self, c):
        himmel(c, 900)
        mond(c, 380, 330, 62)
        baeume(c, 1500, "#14253F", 9, 5, (380, 640))
        kachelwand(c, 520, FLOOR - 60, "#A65A44", "#5F3530", 118, 56, 3, 330, PW, 0.14)
        rect(c, 318, 520, 12, FLOOR - 580, AUS)
        rect(c, 300, 486, PW, 46, "#6E4A42")
        rect(c, 300, 526, PW, 7, AUS)
        flecken(c, 9, 600, 1300, "#3A1F1C", 4, 0.2)
        schild(c, 840, 640, 760, 116, "WASSERWERK NORDHANG", "#2E5E8C", "#F2F2F2", 66)
        tuer(c, 1130, FLOOR - 40, 430, 690, "#587587", -1)
        for k in range(2):
            rect(c, 1130 - 215 + 200 * k + 8, FLOOR - 720, 12, 670, misch("#587587", "#0A0F1A", 0.4))
        fenster(c, 590, 1010, 210, 240, "#1B2E4C", "#6E4A42")
        boden(c, "#5E6B66", FLOOR - 48, "platten")
        fass(c, 1530, FLOOR + 40)
        rrect(c, 1075, 742, 110, 34, 8, "#3E4C60", rand=AUS, rb=O)

    def licht(self, t):
        fl = 1.0 if math.sin(t * 9.1) * math.sin(t * 23) < 0.72 else 0.35
        return [("kegel", 1130, 770, math.pi / 2, 0.62, 1050, "#FFD28A", 1.0 * fl), ("rund", 1130, 790, 420, "#FFD28A", 0.8 * fl),
                ("rund", 380, 330, 900, "#9FC0F0", 0.35)]

    def glut(self, c, t):
        birne(c, 1130, 776, 1.0 if math.sin(t * 9.1) * math.sin(t * 23) < 0.72 else 0.25)


class HofNebel(Ort):
    """Hof hinter dem Werk mit Maschendrahtzaun, dahinter Wald."""
    ambient = ("#86A8E4", 0.58)
    aussen = True
    anker = {"zaun": (840, 1240)}

    def malen(self, c):
        himmel(c, 1300, "#0E1F42", "#5B7FB0", 7)
        mond(c, 1260, 360, 74)
        baeume(c, 1420, "#27446B", 17, 2, (330, 560))
        baeume(c, 1500, "#172C49", 12, 6, (420, 720))
        boden(c, "#55705E", FLOOR - 90, "gras")
        for x in range(60, PW + 1, 312):
            rrect(c, x - 13, 960, 26, FLOOR - 1010, 6, "#8794A6", rand=AUS, rb=O)
        c.save()
        c.rectangle(0, 1000, PW, FLOOR - 1070)
        c.clip()
        for i in range(-20, 48):
            linie(c, [(i * 52, 1000), (i * 52 + 520, 1520)], 3.4, "#A9B6C6", 0.55)
            linie(c, [(i * 52, 1000), (i * 52 - 520, 1520)], 3.4, "#A9B6C6", 0.55)
        c.restore()
        linie(c, [(0, 996), (PW, 996)], 10, "#A9B6C6")
        for x in range(0, PW, 90):
            linie(c, [(x, 978), (x + 45, 1000), (x + 90, 978)], 5, "#C3CDD9")
        schild(c, 470, 1130, 270, 96, "BETRETEN VERBOTEN", "#F2C230", "#1B2230", 40)

    def licht(self, t):
        return [("rund", 1260, 360, 1300, "#A9C6F5", 0.5)]


class DorfStrasse(Ort):
    ambient = ("#7F9FDD", 0.5)
    aussen = True
    anker = {"laterne": (1300, 900)}

    def malen(self, c):
        himmel(c, 1300, "#101F40", "#506FA3", 9)
        mond(c, 420, 300, 58)
        self.f = []
        for i, (x, w, h, f, d) in enumerate([(-60, 400, 700, "#C9B79A", "#7A3F38"), (330, 330, 560, "#A9B9A6", "#5A4438"),
                                             (660, 390, 780, "#D3C0A0", "#7A3F38"), (1050, 320, 600, "#B7A7B4", "#4C4A5C"), (1370, 400, 740, "#C4B59C", "#6B3A34")]):
            self.f += haus(c, x, 1480, w, h, f, d, 0.35, i + 3)
        boden(c, "#6A6F7C", FLOOR - 84, "platten")
        rrect(c, 1290, 860, 20, 720, 6, "#39435A", rand=AUS, rb=O)
        poly(c, [(1262, 870), (1338, 870), (1322, 770), (1278, 770)], "#39435A", rand=AUS, rb=O)

    def licht(self, t):
        return [("kegel", 1300, 830, math.pi / 2, 0.55, 1000, "#FFD28A", 0.95), ("rund", 1300, 830, 460, "#FFD28A", 0.8)] + \
               [("rund", x, y, 230, "#FFC870", 0.5) for x, y in getattr(self, "f", [])]

    def glut(self, c, t):
        rrect(c, 1284, 784, 32, 78, 5, "#FFF0BE")
        glow(c, 1300, 820, 260, "#FFDC8A", 0.6)
        for x, y in getattr(self, "f", []):
            glow(c, x, y, 120, "#FFC870", 0.3)


class Schaltraum(Ort):
    """Schaltraum: Pult mit Lampen, Rundinstrumente, Fenster in die Nacht."""
    ambient = ("#8FB0DE", 0.50)
    anker = {"pult": (840, 1190), "zettel": (1010, 1130), "fenster": (1240, 760)}

    def malen(self, c):
        kachelwand(c, 0, 1130, "#5FA08E", "#3E6E66", 132, 74, 5)
        rect(c, 0, 1010, PW, 26, "#E8D9A8")
        kachelwand(c, 1036, FLOOR - 70, "#3E7A74", "#2A5450", 132, 74, 6)
        flecken(c, 8, 300, 1000, "#24423F", 3, 0.18)
        for i in range(4):
            x = 300 + i * 176
            rrect(c, x - 76, 560, 152, 250, 12, "#C7D0CC", rand=AUS, rb=O)
            manometer(c, x, 644, 56, None, 0.2 + 0.18 * i)
            rect(c, x - 44, 724, 88, 14, "#3E4C60")
            for k in range(3):
                ellipse(c, x - 34 + k * 34, 772, 11, 11, ["#D7403A", "#F2C230", "#3E4C60"][k], rand=AUS, rb=3)
        fenster(c, 1250, 720, 330, 330, "#14264A", "#8A6A4C")
        rohr(c, 0, 440, PW, 440, 62, "#C9853F")
        schaltpult(c, 1210)
        boden(c, "#7C6B5A", FLOOR - 60)
        haengelampe(c, 840, 330)

    def licht(self, t):
        return [("kegel", 840, 330, math.pi / 2, 0.72, 1300, "#FFDFA0", 0.95), ("rund", 840, 360, 620, "#FFDFA0", 0.6),
                ("rund", 1250, 720, 480, "#7FA8F0", 0.4)]

    def farbe(self, c, t):
        for i in range(4):
            manometer(c, 300 + i * 176, 644, 56, t + i, 0.2 + 0.18 * i)

    def glut(self, c, t):
        birne(c, 840, 332)
        led_reihe(c, t, 1238, 330, 1350, 11)


class Funkbuero(Ort):
    """Kleines Funkbuero: Holz, Regal mit Funkanlage, Schreibtischlampe."""
    ambient = ("#8E9CCB", 0.45)
    anker = {"funkanlage": (1160, 960), "tisch": (1080, 1180)}

    def malen(self, c):
        rect(c, 0, 0, PW, FLOOR, "#8B6A50")
        for i in range(0, PW, 140):
            rect(c, i, 0, 6, FLOOR, "#5F4636")
            rect(c, i + 8, 0, 10, FLOOR, "#A5805F", 0.35)
        flecken(c, 7, 200, 1200, "#4A3328", 8, 0.18)
        fenster(c, 470, 720, 300, 360, "#13244A", "#5F4636")
        rrect(c, 850, 760, 640, 420, 14, "#4C5A6C", rand=AUS, rb=O)          # Funkanlage
        rrect(c, 890, 800, 250, 130, 8, "#101A28", rand=AUS, rb=O)
        for i in range(12):
            rect(c, 1180 + i * 22, 806, 10, 118, "#2B3544")
        for i in range(5):
            ellipse(c, 930 + i * 126, 1040, 38, 38, "#C9D2DE", rand=AUS, rb=O)
            linie(c, [(930 + i * 126, 1040), (930 + i * 126 + 24 * math.cos(i * 1.3), 1040 + 24 * math.sin(i * 1.3))], 7, "#1B2230")
        rrect(c, 760, 1180, 820, 40, 8, "#B98350", rand=AUS, rb=O)           # Tisch
        for x in (800, 1510):
            rrect(c, x, 1220, 32, FLOOR - 1250, 5, "#8F6238", rand=AUS, rb=O)
        rrect(c, 180, 1010, 420, 26, 6, "#B98350", rand=AUS, rb=O)
        for i in range(8):
            rrect(c, 196 + i * 46, 890 + (i * 37) % 40, 38, 120 - (i * 37) % 40, 4, ["#B5473C", "#3E6E8C", "#D3A640", "#4F7A56"][i % 4], rand=AUS, rb=5)
        boden(c, "#8A5F45", FLOOR - 60, "platten")
        linie(c, [(1420, 1180), (1450, 1040), (1370, 960)], 13, AUS)
        poly(c, [(1310, 930), (1392, 930), (1420, 1000), (1270, 1000)], "#3F8F7F", rand=AUS, rb=O)

    def licht(self, t):
        return [("kegel", 1345, 990, math.pi / 2, 0.8, 760, "#FFDFA0", 1.0), ("rund", 1345, 1000, 560, "#FFDFA0", 0.8),
                ("rund", 470, 720, 520, "#7FA8F0", 0.38), ("rund", 1010, 860, 420, "#79E0A6", 0.3)]

    def glut(self, c, t):
        ellipse(c, 1345, 1002, 40, 13, "#FFF3CF")
        pts = [(900 + i * 10, 866 + 30 * math.sin(i * 0.8 + t * 9) * math.sin(i * 0.23 + t * 2)) for i in range(24)]
        linie(c, pts, 6, "#7CF0AE")
        glow(c, 1015, 866, 170, "#7CF0AE", 0.3)


class Flur(Ort):
    """Langer Flur mit Tueren und Deckenlampen in Fluchtperspektive."""
    ambient = ("#86A3DA", 0.44)
    anker = {"ende": (840, 1010), "tuer": (400, 1200)}

    def malen(self, c):
        mx, my = 840, 1000
        rect(c, 0, 0, PW, PH, "#4E7E86")
        poly(c, [(0, 0), (PW, 0), (mx + 170, my - 230), (mx - 170, my - 230)], "#3E5F6A")
        poly(c, [(0, PH), (PW, PH), (mx + 170, my + 210), (mx - 170, my + 210)], "#8B7A62")
        poly(c, [(0, 0), (mx - 170, my - 230), (mx - 170, my + 210), (0, PH)], "#5F9A9A")
        poly(c, [(PW, 0), (mx + 170, my - 230), (mx + 170, my + 210), (PW, PH)], "#558E90")

        def p(seite, tiefe, hoehe):
            """tiefe 0 (vorn) .. 1 (hinten); hoehe 0 (Decke) .. 1 (Boden)"""
            x = (0 if seite < 0 else PW) * (1 - tiefe) + (mx + seite * 170) * tiefe
            o, u = 0 * (1 - tiefe) + (my - 230) * tiefe, PH * (1 - tiefe) + (my + 210) * tiefe
            return x, o + (u - o) * hoehe
        for s in (-1, 1):
            poly(c, [p(s, 0, .60), p(s, 1, .60), p(s, 1, .625), p(s, 0, .625)], "#E8D9A8")
            poly(c, [p(s, 0, .625), p(s, 1, .625), p(s, 1, 1), p(s, 0, 1)], "#2F5C66", 0.55)
            for a, b in ((0.16, 0.40), (0.56, 0.70), (0.80, 0.88)):
                poly(c, [p(s, a, .30), p(s, b, .30), p(s, b, 1), p(s, a, 1)], "#8C5A3E", rand=AUS, rb=O)
                m = (a + b) / 2
                poly(c, [p(s, a + (b - a) * .2, .37), p(s, a + (b - a) * .8, .37), p(s, a + (b - a) * .8, .52), p(s, a + (b - a) * .2, .52)], "#0F1C30", rand=AUS, rb=4)
                gx, gy = p(s, b - (b - a) * .14, .67)
                ellipse(c, gx, gy, 12 * (1 - m) + 3, 12 * (1 - m) + 3, "#E3B53C", rand=AUS, rb=3)
        for k in range(7):
            t0 = k / 7
            for s in (-1, 1):
                pass
            y = PH * (1 - t0) + (my + 210) * t0
            linie(c, [(0 * (1 - t0) + (mx - 170) * t0, y), (PW * (1 - t0) + (mx + 170) * t0, y)], 5 * (1 - t0) + 1.5, "#5C4F3E")
        for i in range(-6, 7):
            linie(c, [(mx + i * 28, my + 210), (mx + i * 330, PH)], 3.5, "#5C4F3E")
        rect(c, mx - 170, my - 230, 340, 440, "#1D3340")
        tuer(c, mx, my + 210, 150, 300, "#7A4B36", 1, True)
        for tiefe in (0.42, 0.68, 0.86):
            y = (my - 230) * tiefe
            b = 150 * (1 - tiefe) + 20
            poly(c, [(mx - b, y), (mx + b, y), (mx + b * .8, y + 26 * (1 - tiefe) + 4), (mx - b * .8, y + 26 * (1 - tiefe) + 4)], "#DCE6EA", rand=AUS, rb=4)
        flecken(c, 6, 500, 1300, "#1F3B44", 12, 0.16)

    def licht(self, t):
        a = 1.0 if (math.sin(t * 7.3) * math.sin(t * 19.7)) < 0.55 else 0.25
        return [("kegel", 840, 330, math.pi / 2, 0.85, 1300, "#DFF2FF", 0.72), ("rund", 840, 340, 640, "#DFF2FF", 0.5),
                ("rund", 840, 700, 420, "#DFF2FF", 0.55 * a)]

    def glut(self, c, t):
        a = 1.0 if (math.sin(t * 7.3) * math.sin(t * 19.7)) < 0.55 else 0.2
        rrect(c, 772, 326, 136, 13, 5, "#F6FCFF")
        glow(c, 840, 334, 260, "#CFEAFF", 0.4)
        rrect(c, 800, 527, 80, 8, 3, "#F6FCFF", a)
        glow(c, 840, 530, 130, "#CFEAFF", 0.4 * a)


class Pumpenhalle(Ort):
    """Pumpenhalle: vier nummerierte Rohre, aus dreien tropft es."""
    ambient = ("#7FA3DD", 0.46)
    anker = {f"rohr{i + 1}": (366 + i * 316, 1010) for i in range(4)}
    rohr4 = (366 + 3 * 316, 1010, 92)

    def malen(self, c):
        kachelwand(c, 0, FLOOR - 70, "#5B8C9E", "#38606F", 150, 84, 9)
        flecken(c, 10, 300, 1300, "#23414D", 6, 0.2)
        rohr(c, 0, 400, PW, 400, 104, "#C9853F", (0.2, 0.5, 0.8))
        rohr(c, 0, 566, PW, 566, 58, "#5C9E6E", (0.33, 0.7))
        for i in range(4):
            x = 366 + i * 316
            rohr(c, x, 440, x, 910, 92, "#C9853F" if i != 3 else "#8E5A48", (0.12, 0.62))
            ventil(c, x, 770, 52, "#D7403A" if i != 3 else "#7B2A2C")
            ellipse(c, x, 1010, 122, 122, "#A8703C" if i != 3 else "#7A4B3E", rand=AUS, rb=O + 2)
            for k in range(8):
                a = k * math.pi / 4 + 0.39
                ellipse(c, x + 107 * math.cos(a), 1010 + 107 * math.sin(a), 8, 8, AUS)
            ellipse(c, x, 1010, 92, 92, "#070B13", rand=AUS, rb=O)
            ellipse(c, x + 8, 1022, 74, 72, "#030509")
            schild(c, x, 1212, 108, 96, str(i + 1), "#F2C230" if i != 3 else "#D7403A", "#1B2230" if i != 3 else "#F2F2F2", 68)
        boden(c, "#6B7F86", FLOOR - 70, "gitter")
        for i in range(3):
            pfuetze(c, 366 + i * 316, FLOOR - 26, 96, 20)

    def licht(self, t):
        return [("kegel", 520, 300, math.pi / 2, 0.55, 1350, "#FFE0A6", 0.7), ("kegel", 1090, 300, math.pi / 2, 0.42, 1350, "#FFE0A6", 0.5),
                ("rund", 1314, 1010, 320, "#D7403A", 0.16)]

    def farbe(self, c, t):
        for i, (tk, v) in enumerate(((1.5, 0), (1.9, .6), (1.3, .9))):
            tropfen(c, t, 366 + i * 316, 1108, FLOOR - 26, tk, v)


class Rohrkeller(Ort):
    """Tief unten: Rohr 4 endet hier offen, grosse Muendung in der Mitte rechts."""
    ambient = ("#6F93C9", 0.36)
    anker = {"rohr4": (1130, 1010)}
    rohr4 = (1130, 1010, 196)

    def malen(self, c):
        kachelwand(c, 0, FLOOR - 60, "#6E6A78", "#45424E", 128, 60, 13, streu=0.13)
        flecken(c, 14, 100, 1400, "#24242E", 7, 0.24)
        rohr(c, 0, 330, PW, 330, 84, "#7E8C9C", (0.15, 0.55, 0.9))
        rohr(c, 0, 486, PW, 486, 46, "#A85B3E", (0.4, 0.75))
        rohr(c, 260, 520, 260, FLOOR, 74, "#5C8E7E", (0.3, 0.7))
        rohr(c, 420, 520, 420, FLOOR, 46, "#A85B3E", (0.5,))
        ventil(c, 260, 1010, 62)
        ellipse(c, 1130, 1010, 262, 262, "#7A5244", rand=AUS, rb=O + 3)
        ellipse(c, 1100, 980, 226, 226, "#9A6A54", 0.5)
        for k in range(14):
            a = k * 2 * math.pi / 14
            ellipse(c, 1130 + 229 * math.cos(a), 1010 + 229 * math.sin(a), 14, 14, "#3A2A28", rand=AUS, rb=4)
        ellipse(c, 1130, 1010, 196, 196, "#05080E", rand=AUS, rb=O + 1)
        ellipse(c, 1142, 1026, 164, 160, "#020306")
        schild(c, 1130, 690, 210, 96, "ROHR 4", "#D7403A", "#F2F2F2", 64)
        boden(c, "#5B5F6B", FLOOR - 60)
        pfuetze(c, 1090, FLOOR + 40, 250, 36)
        kiste(c, 90, FLOOR + 20, 180)

    def licht(self, t):
        fl = 0.75 + 0.25 * math.sin(t * 13) * math.sin(t * 5)
        return [("kegel", 620, 300, math.pi / 2, 0.5, 1300, "#FFD79A", 0.75 * fl), ("rund", 620, 330, 480, "#FFD79A", 0.45 * fl)]

    def farbe(self, c, t):
        tropfen(c, t, 960, 520, FLOOR + 30, 2.3, 0.4)

    def glut(self, c, t):
        birne(c, 620, 372, 0.75 + 0.25 * math.sin(t * 13) * math.sin(t * 5))


class SchachtOben(Ort):
    ambient = ("#7F9DD6", 0.46)
    anker = {"schacht": (840, 1430)}

    def malen(self, c):
        kachelwand(c, 0, FLOOR - 120, "#7B8A78", "#535F52", 140, 70, 17)
        flecken(c, 8, 200, 1300, "#2F3A30", 9, 0.2)
        tuer(c, 420, FLOOR - 120, 270, 560, "#4F6F8C", 1)
        rohr(c, 1240, 0, 1240, FLOOR - 120, 80, "#C9853F")
        boden(c, "#7A7F86", FLOOR - 120)
        ellipse(c, 840, FLOOR + 70, 330, 96, "#C9B04A", rand=AUS, rb=O + 2)
        ellipse(c, 840, FLOOR + 74, 280, 76, "#05080E", rand=AUS, rb=O)
        linie(c, [(760, FLOOR + 92), (760, 1290), (920, 1290), (920, FLOOR + 92)], 24, AUS)
        linie(c, [(760, FLOOR + 92), (760, 1290), (920, 1290), (920, FLOOR + 92)], 13, "#E3B53C")
        schild(c, 840, 800, 330, 110, "SCHACHT", "#F2C230", "#1B2230", 70)
        haengelampe(c, 840, 420, "#B5473C")

    def licht(self, t):
        return [("kegel", 840, 420, math.pi / 2, 0.62, 1300, "#FFE0A6", 1.0), ("rund", 840, 440, 520, "#FFE0A6", 0.5)]

    def glut(self, c, t):
        birne(c, 840, 422)


class SchachtUnten(Ort):
    ambient = ("#5E86BC", 0.34)
    anker = {"leiter": (840, 700), "tunnel": (840, 1130)}
    rohr4 = (840, 1130, 210)

    def malen(self, c):
        rect(c, 0, 0, PW, PH, "#3E4A52")
        kachelwand(c, 0, FLOOR - 40, "#5C6B70", "#39454A", 120, 84, 21, streu=0.14)
        ellipse(c, 840, 1130, 300, 300, "#77838A", rand=AUS, rb=O + 3)
        for k in range(16):
            a = k * 2 * math.pi / 16
            linie(c, [(840 + 214 * math.cos(a), 1130 + 214 * math.sin(a)), (840 + 296 * math.cos(a), 1130 + 296 * math.sin(a))], 5, "#39454A")
        ellipse(c, 840, 1130, 210, 210, "#04070C", rand=AUS, rb=O)
        for x in (1330, 1450):
            linie(c, [(x, 0), (x, FLOOR - 40)], 22, AUS)
            linie(c, [(x, 0), (x, FLOOR - 40)], 12, "#C9853F")
        for y in range(40, FLOOR - 60, 92):
            linie(c, [(1330, y), (1450, y)], 20, AUS)
            linie(c, [(1330, y), (1450, y)], 10, "#C9853F")
        vgrad(c, 0, FLOOR - 40, PW, PH - FLOOR + 40, "#4F8296", "#16303E")
        rect(c, 0, FLOOR - 40, PW, 8, AUS)

    def licht(self, t):
        return [("kegel", 1390, 0, math.pi / 2, 0.32, 1700, "#CFE6FF", 0.75)]

    def farbe(self, c, t):
        for i in range(5):
            y = FLOOR + 10 + i * 70
            o = 40 * math.sin(t * 1.3 + i)
            linie(c, [(120 + o + i * 90, y), (520 + o + i * 90, y)], 6, "#A8DCF5", 0.35)
            linie(c, [(900 - o + i * 60, y + 34), (1240 - o + i * 60, y + 34)], 6, "#A8DCF5", 0.3)
        tropfen(c, t, 500, 0, FLOOR + 40, 1.8)


class Kantine(Ort):
    ambient = ("#93A6D4", 0.5)
    anker = {"tisch": (980, 1230), "automat": (330, 1000)}

    def malen(self, c):
        rect(c, 0, 0, PW, FLOOR, "#D0B98A")
        kachelwand(c, 960, FLOOR - 70, "#E9E3D0", "#B9AF93", 96, 96, 22, streu=0.05)
        rect(c, 0, 944, PW, 18, "#B5473C")
        flecken(c, 6, 200, 900, "#8A7347", 10, 0.2)
        rrect(c, 200, 690, 270, FLOOR - 740, 14, "#B5473C", rand=AUS, rb=O)
        rrect(c, 226, 730, 160, 430, 8, "#16243A", rand=AUS, rb=O)
        for r in range(4):
            for k in range(3):
                rrect(c, 238 + k * 50, 752 + r * 102, 36, 64, 6, ["#F2C230", "#5C9E6E", "#E9EDF0", "#3E6E8C"][(r + k) % 4], rand=AUS, rb=4)
        rrect(c, 402, 800, 48, 120, 6, "#E9EDF0", rand=AUS, rb=5)
        fenster(c, 1240, 620, 340, 300, "#14264A", "#7A5B40")
        ellipse(c, 800, 480, 78, 78, "#F5F2E6", rand=AUS, rb=O + 2)
        linie(c, [(800, 480), (800, 428)], 8, AUS)
        linie(c, [(800, 480), (838, 492)], 9, AUS)
        boden(c, "#93715A", FLOOR - 60)
        for x in (760, 1240):
            rrect(c, x - 13, 1262, 26, FLOOR - 1240, 5, "#7D8BA3", rand=AUS, rb=O)
        rrect(c, 640, 1224, 720, 40, 10, "#5C9EA0", rand=AUS, rb=O)
        rrect(c, 1120, 1160, 52, 64, 6, "#F5F2E6", rand=AUS, rb=5)

    def licht(self, t):
        return [("kegel", 980, 0, math.pi / 2, 0.42, 1700, "#FFE9BE", 0.75), ("rund", 300, 940, 420, "#BFE0FF", 0.6), ("rund", 1240, 620, 480, "#7FA8F0", 0.35)]

    def glut(self, c, t):
        a = 0.35 if math.sin(t * 17) > 0.9 else 0.14
        rect(c, 226, 730, 160, 430, "#DFF0FF", a)
        for i in range(4):
            u = (t * 0.5 + i / 4) % 1
            kurve(c, (1146, 1150 - 90 * u), (1130, 1130 - 90 * u), (1160, 1112 - 90 * u), (1146, 1090 - 90 * u), 6, "#FFFFFF", 0.35 * (1 - u))


class Leitstelle(Ort):
    """Leitstelle von Frau Brandt: Monitorwand, gruen-blaues Licht."""
    ambient = ("#6E8FD0", 0.44)
    anker = {"monitor": (840, 640), "pult": (840, 1230)}

    def malen(self, c):
        vgrad(c, 0, 0, PW, FLOOR, "#2B3A5C", "#47618C")
        for r in range(2):
            for k in range(4):
                x, y = 210 + k * 320, 420 + r * 262
                rrect(c, x, y, 296, 238, 14, "#1C2434", rand=AUS, rb=O)
                rect(c, x + 16, y + 16, 264, 206, "#0F2A3C")
        rect(c, 0, 960, PW, 20, "#1C2434")
        boden(c, "#3E4C66", FLOOR - 60)
        self.vorn = True

    def licht(self, t):
        return [("rund", 840, 660, 1000, "#79C8E8", 0.62), ("rund", 840, 1200, 520, "#79E0C0", 0.35)]

    def farbe(self, c, t):
        pass

    def glut(self, c, t):
        rng = random.Random(5)
        for r in range(2):
            for k in range(4):
                x, y = 226 + k * 320, 436 + r * 262
                art = (r * 4 + k) % 4
                rect(c, x, y, 264, 206, "#1E6E84", 0.42)
                if art == 0:
                    for l in range(6):
                        rect(c, x + 16, y + 20 + l * 30, 60 + rng.randint(0, 150), 10, "#9BE8F0", 0.85)
                elif art == 1:
                    linie(c, [(x + 10 + i * 12, y + 110 + 50 * math.sin(i * 0.7 + t * 5) * math.sin(i * .2 + t)) for i in range(21)], 6, "#8CF0B4")
                elif art == 2:
                    ellipse(c, x + 132, y + 103, 80, 80, "#0F2A3C", rand="#8CF0B4", rb=5)
                    a = t * 2.2
                    linie(c, [(x + 132, y + 103), (x + 132 + 78 * math.cos(a), y + 103 + 78 * math.sin(a))], 6, "#8CF0B4")
                else:                               # Kamerabild: Tor
                    rect(c, x + 14, y + 130, 236, 60, "#9BE8F0", 0.35)
                    rect(c, x + 100, y + 50, 64, 90, "#9BE8F0", 0.55)
                    if int(t * 2) % 2:
                        ellipse(c, x + 236, y + 24, 9, 9, "#FF5A4A")

    def davor(self, c, t):
        """Pult vor der Figur."""
        rrect(c, 180, 1250, 1320, 420, 20, "#39496A", rand=AUS, rb=O + 1)
        poly(c, [(240, 1170), (1440, 1170), (1500, 1262), (180, 1262)], "#4C628C", rand=AUS, rb=O + 1)
        rng = random.Random(3)
        for i in range(24):
            ellipse(c, 300 + i * 47, 1216 + (i % 2) * 18, 10, 8, rng.choice(["#D7403A", "#F2C230", "#8CF0B4", "#1C2434"]), rand=AUS, rb=3)
        linie(c, [(1120, 1190), (1080, 1080)], 13, AUS)
        ellipse(c, 1074, 1066, 25, 32, "#1C2434", rand=AUS, rb=5)


class Wasserturm(Ort):
    ambient = ("#82A5E6", 0.55)
    aussen = True
    anker = {"turm": (1050, 640), "leiter": (1050, 1150)}

    def malen(self, c):
        himmel(c, 1500, "#0D1D3E", "#5678AB", 12)
        mond(c, 400, 420, 88)
        baeume(c, 1500, "#1B3252", 13, 8, (260, 460))
        for x in (850, 1250):
            linie(c, [(x, 860), (x + (60 if x > 1000 else -60), FLOOR - 60)], 40, AUS)
            linie(c, [(x, 860), (x + (60 if x > 1000 else -60), FLOOR - 60)], 26, "#8794A6")
        for y in (1040, 1240, 1420):
            linie(c, [(836, y), (1270, y - 90)], 12, "#59657A")
            linie(c, [(1270, y), (836, y - 90)], 12, "#59657A")
        rrect(c, 760, 470, 580, 420, 36, "#A65A44", rand=AUS, rb=O + 1)
        hgrad(c, 768, 478, 564, 404, "#FFFFFF", "#0A0F1A", 0.12, 0.42)
        for k in (0.3, 0.7):
            rect(c, 760, 470 + 420 * k, 580, 13, AUS)
        poly(c, [(730, 474), (1050, 250), (1370, 474)], "#5A4658", rand=AUS, rb=O + 1)
        schrift(c, "NORDHANG", 1050, 614, 110, "#F1E3C6", 0.9)
        rrect(c, 700, 884, 700, 26, 5, "#59657A", rand=AUS, rb=O)
        for x in (1016, 1088):
            linie(c, [(x, 900), (x, FLOOR - 60)], 10, "#C9853F")
        for y in range(930, FLOOR - 70, 58):
            linie(c, [(1016, y), (1088, y)], 9, "#C9853F")
        boden(c, "#4F6B5B", FLOOR - 80, "gras", 5)

    def licht(self, t):
        a = 0.9 if (t % 2.0) < 1.0 else 0.15
        return [("rund", 400, 420, 1200, "#A9C6F5", 0.5), ("rund", 1050, 250, 460, "#FF4A3A", 0.6 * a)]

    def glut(self, c, t):
        a = 1.0 if (t % 2.0) < 1.0 else 0.25
        ellipse(c, 1050, 238, 15, 15, "#FF5A4A", a)
        glow(c, 1050, 238, 170, "#FF4A3A", 0.7 * a)


class Lagerkeller(Ort):
    ambient = ("#7D97CB", 0.42)
    anker = {"regal": (1180, 900), "lampe": (700, 420)}

    def malen(self, c):
        kachelwand(c, 0, FLOOR - 60, "#8B7B6C", "#5C5046", 150, 78, 31)
        flecken(c, 9, 200, 1400, "#3A3028", 12, 0.2)
        for x0 in (120, 980):
            for x in (x0, x0 + 540):
                rrect(c, x, 520, 26, FLOOR - 560, 4, "#7D8BA3", rand=AUS, rb=O)
            for i, y in enumerate((760, 1010, 1260)):
                rrect(c, x0, y, 566, 26, 4, "#59657A", rand=AUS, rb=O)
                rng = random.Random(x0 + i)
                x = x0 + 86
                while x < x0 + 500:
                    if rng.random() < 0.5:
                        s = rng.randint(96, 150)
                        kiste(c, x, y, s, rng.choice(["#A87443", "#8F6238", "#B98350"]))
                        x += s + 16
                    else:
                        fass(c, x, y, 84, 136, rng.choice(["#2F7F8C", "#B5473C", "#5C9E6E"]))
                        x += 104
        boden(c, "#6F6459", FLOOR - 60)
        linie(c, [(830, 0), (830, 380)], 8, AUS)

    def licht(self, t):
        x = 830 + 40 * math.sin(t * 1.4)
        return [("kegel", x, 400, math.pi / 2 - 0.05 * math.sin(t * 1.4), 0.75, 1300, "#FFDFA0", 0.95), ("rund", x, 420, 520, "#FFDFA0", 0.6)]

    def glut(self, c, t):
        birne(c, 830, 390)


class MikasZimmer(Ort):
    ambient = ("#8A9BD4", 0.48)
    anker = {"bett": (450, 1260), "fenster": (1190, 700)}

    def malen(self, c):
        rect(c, 0, 0, PW, FLOOR, "#5D6FA0")
        for i in range(0, PW, 84):
            rect(c, i, 0, 34, FLOOR, "#677AAE")
        fenster(c, 1190, 700, 360, 440, "#14264A", "#C7B08A")
        mond(c, 1262, 610, 34)
        for x in (930, 1390):
            poly(c, [(x, 420), (x + 90, 420), (x + 74, 1010), (x - 10, 1010)], "#B5473C", rand=AUS, rb=O)
        rrect(c, 330, 520, 250, 320, 6, "#22344E", rand=AUS, rb=O)
        schrift(c, "100", 455, 560, 130, "#F2C230")
        rect(c, 372, 746, 166, 12, "#E9EDF0")
        boden(c, "#8A6A52", FLOOR - 60)
        rrect(c, 90, 1130, 60, 420, 12, "#8F6238", rand=AUS, rb=O)
        rrect(c, 110, 1310, 640, 180, 18, "#D9E0EA", rand=AUS, rb=O)
        rrect(c, 330, 1286, 424, 206, 22, "#3E6E8C", rand=AUS, rb=O)
        rrect(c, 150, 1262, 190, 88, 32, "#F5F2E6", rand=AUS, rb=O)
        rrect(c, 1170, 1180, 360, 32, 6, "#B98350", rand=AUS, rb=O)
        for x in (1196, 1482):
            rrect(c, x, 1212, 24, FLOOR - 1230, 4, "#8F6238", rand=AUS, rb=O)
        poly(c, [(1400, 1060), (1490, 1060), (1520, 1130), (1370, 1130)], "#F2C230", rand=AUS, rb=O)
        rrect(c, 1436, 1130, 18, 50, 3, "#59657A", rand=AUS, rb=5)

    def licht(self, t):
        return [("rund", 1445, 1130, 620, "#FFDFA0", 0.95), ("rund", 1190, 700, 620, "#8FB4F5", 0.5)]

    def glut(self, c, t):
        glow(c, 1445, 1120, 240, "#FFDC8A", 0.5)


REGISTRY = {
    "eingang_tor": EingangTor, "hof_nebel": HofNebel, "dorf_strasse": DorfStrasse, "schaltraum": Schaltraum,
    "funkbuero": Funkbuero, "flur": Flur, "pumpenhalle": Pumpenhalle, "rohrkeller": Rohrkeller,
    "schacht_oben": SchachtOben, "schacht_unten": SchachtUnten, "kantine": Kantine, "leitstelle": Leitstelle,
    "wasserturm": Wasserturm, "lagerkeller": Lagerkeller, "mikas_zimmer": MikasZimmer,
}
