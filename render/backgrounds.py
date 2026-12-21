"""Die dreizehn Orte der Serie als Code-Zeichnungen (flache Silhouetten, eine Lichtquelle)."""
import math
import random

import numpy as np

from . import palette as P
from .draw import (PW, PH, cone, ellipse, fogband, glow, hexc, poly, rect, src,
                   surface, to_array, vgrad)


def _sky(c, y_end, top="#05080F", bottom="#1B2A44"):
    vgrad(c, 0, 0, PW, y_end, top, bottom)


def _ground(c, y, top="#0B1220", bottom="#04070D"):
    vgrad(c, 0, y, PW, PH - y, top, bottom)


def _lamp(c, x, y, r=420, a=0.55, color=P.LIGHT, down=True):
    glow(c, x, y, r, color, a)
    if down:
        cone(c, x, y, math.pi / 2, 0.55, r * 2.2, color, a * 0.5)


def hof_nebel(c):
    _sky(c, 1500)
    glow(c, 930, 430, 260, P.ICE, 0.25)
    ellipse(c, 930, 430, 62, 62, "#C9D4E8", 0.35)
    poly(c, [(0, 1380), (260, 1300), (560, 1360), (900, 1270), (1296, 1350), (1296, 1700), (0, 1700)], "#070C16")
    rect(c, 140, 1130, 720, 640, "#0A101C")                 # Maschinenhaus
    rect(c, 640, 640, 150, 600, "#0A101C")                  # Turm
    rect(c, 620, 610, 190, 46, "#0A101C")
    rect(c, 90, 1090, 820, 52, "#080D18")                   # Dach
    for i in range(5):
        rect(c, 210 + i * 130, 1300, 70, 110, "#0F1829")    # dunkle Fenster
    rect(c, 330, 1330, 64, 86, P.LIGHT, 0.85)               # ein beleuchtetes Fenster
    glow(c, 362, 1372, 160, P.LIGHT, 0.35)
    _ground(c, 1700)
    for x in range(0, PW, 64):                              # Zaun
        rect(c, x, 1640, 8, 150, "#05080F")
    rect(c, 0, 1670, PW, 8, "#05080F")
    rect(c, 0, 1730, PW, 8, "#05080F")
    rect(c, 1000, 1000, 14, 780, "#03060C")                 # Laterne
    rect(c, 960, 990, 100, 18, "#03060C")
    _lamp(c, 1010, 1012, 440, 0.6)
    ellipse(c, 1010, 1790, 280, 46, P.LIGHT, 0.12)
    fogband(c, 1500, 260, 0.16)
    fogband(c, 1700, 300, 0.14)
    return 1800


def eingang_tor(c):
    vgrad(c, 0, 0, PW, PH, "#0E1626", "#05080F")
    for y in range(0, 1800, 120):                           # Betonfugen
        rect(c, 0, y, PW, 3, "#070C16")
    rect(c, 330, 860, 640, 940, "#05080F")                  # Tor
    rect(c, 640, 860, 16, 940, "#0D1424")
    rect(c, 330, 860, 640, 14, "#0D1424")
    rect(c, 560, 1260, 24, 90, "#1B2A44")                   # Griff
    rect(c, 716, 1260, 24, 90, "#1B2A44")
    rect(c, 560, 940, 180, 120, "#070C16")                  # kleines Fenster
    glow(c, 650, 1000, 120, P.ICE, 0.12)
    rect(c, 600, 760, 100, 26, "#03060C")                   # Lampe über dem Tor
    _lamp(c, 650, 800, 520, 0.6)
    _ground(c, 1800, "#0B1220", "#03060C")
    ellipse(c, 650, 1800, 420, 60, P.LIGHT, 0.14)
    fogband(c, 1650, 300, 0.14)
    return 1850


def flur(c):
    vx, vy = 648, 1050
    vgrad(c, 0, 0, PW, PH, "#0A101C", "#04070D")
    poly(c, [(0, 0), (vx - 90, vy - 120), (vx - 90, vy + 150), (0, PH)], "#0D1526")      # Wand links
    poly(c, [(PW, 0), (vx + 90, vy - 120), (vx + 90, vy + 150), (PW, PH)], "#0B1222")    # Wand rechts
    poly(c, [(0, PH), (vx - 90, vy + 150), (vx + 90, vy + 150), (PW, PH)], "#080D18")    # Boden
    poly(c, [(0, 0), (PW, 0), (vx + 90, vy - 120), (vx - 90, vy - 120)], "#05080F")      # Decke
    rect(c, vx - 90, vy - 120, 180, 270, "#020409")                                      # Flurende
    for k, (t, w) in enumerate([(0.15, 150), (0.38, 100), (0.6, 60)]):                   # Türen
        for side in (-1, 1):
            xo = vx + side * (90 + (1 - t) * 520)
            h = 600 * (1 - t) + 100
            rect(c, xo - w / 2 * (1 - t), vy - h * 0.55, w * (1 - t) + 20, h, "#050810")
    for t in (0.1, 0.35, 0.58, 0.76):                                                   # Deckenlampen
        y = vy - 120 + (1 - t) * 300
        glow(c, vx, y, 300 * (1 - t) + 60, P.LIGHT, 0.5 * (1 - t) + 0.1)
        ellipse(c, vx, y, 80 * (1 - t) + 14, 10, "#F5D9A1", 0.8)
    ellipse(c, vx, 1900, 260, 90, P.LIGHT, 0.10)
    fogband(c, 1200, 500, 0.14)
    return 1950


def schaltraum(c):
    vgrad(c, 0, 0, PW, PH, "#101A2C", "#05080F")
    rect(c, 70, 520, 330, 560, "#05080F")                   # Fenster
    glow(c, 235, 800, 230, P.ICE, 0.12)
    rect(c, 232, 520, 8, 560, "#101A2C")
    rect(c, 70, 790, 330, 8, "#101A2C")
    rect(c, 680, 880, 460, 380, "#03060C")                  # Monitor
    rect(c, 700, 900, 420, 340, "#0F2038")
    glow(c, 910, 1070, 420, P.ICE, 0.45)
    for i in range(7):                                      # Kurven auf dem Bildschirm
        rect(c, 720, 940 + i * 44, 80 + (i * 53) % 260, 6, P.ICE, 0.7)
    rect(c, 60, 1450, 1180, 360, "#03060C")                 # Pult
    poly(c, [(60, 1450), (1240, 1450), (1200, 1400), (110, 1400)], "#080D18")
    rng = random.Random(7)
    for i in range(46):
        x = 110 + i * 24
        col = rng.choice([P.LIGHT, P.LIGHT, P.DANGER, P.ICE])
        rect(c, x, 1470 + rng.randint(0, 3) * 26, 10, 10, col, 0.9)
        glow(c, x + 5, 1475, 40, col, 0.18)
    rect(c, 620, 1230, 20, 180, "#03060C")                  # Mikro-Arm
    rect(c, 640, 480, 14, 360, "#03060C")                   # Hängelampe
    _lamp(c, 647, 860, 420, 0.5)
    _ground(c, 1810, "#0A101C", "#03060C")
    fogband(c, 1600, 300, 0.1)
    return 1860


def funkbuero(c):
    vgrad(c, 0, 0, PW, PH, "#0F1829", "#05080F")
    for i in range(7):                                      # Jalousie
        rect(c, 760, 380 + i * 40, 420, 14, "#1B2A44", 0.8)
    glow(c, 970, 520, 280, P.ICE, 0.10)
    rect(c, 80, 700, 380, 14, "#03060C")                    # Regal
    rect(c, 80, 1000, 380, 14, "#03060C")
    for i in range(6):
        rect(c, 100 + i * 58, 540, 38, 160, "#0A1220")
        rect(c, 100 + i * 58, 840, 38, 160, "#0A1220")
    rect(c, 90, 1500, 1120, 300, "#03060C")                 # Tisch
    rect(c, 700, 1290, 340, 220, "#080D18")                 # Funkgerät
    ellipse(c, 770, 1400, 50, 50, "#0F1829")
    ellipse(c, 770, 1400, 12, 12, P.LIGHT, 0.9)
    rect(c, 860, 1330, 150, 120, "#03060C")
    for i in range(6):
        rect(c, 870, 1340 + i * 18, 130, 4, "#16233A")
    rect(c, 1010, 880, 8, 420, "#03060C")                   # Antenne
    rect(c, 300, 1390, 10, 120, "#03060C")                  # Schreibtischlampe
    poly(c, [(250, 1390), (350, 1390), (320, 1330), (280, 1330)], "#03060C")
    glow(c, 300, 1440, 360, P.LIGHT, 0.5)
    cone(c, 300, 1400, math.pi / 2 + 0.2, 0.7, 700, P.LIGHT, 0.3)
    _ground(c, 1790, "#0A101C", "#03060C")
    fogband(c, 1650, 300, 0.1)
    return 1850


def kantine(c):
    vgrad(c, 0, 0, PW, PH, "#101A2C", "#05080F")
    for x in range(0, PW, 96):                              # Wandfliesen
        rect(c, x, 300, 2, 1300, "#0B1426")
    for y in range(300, 1600, 96):
        rect(c, 0, y, PW, 2, "#0B1426")
    ellipse(c, 250, 560, 90, 90, "#03060C")                 # Uhr
    ellipse(c, 250, 560, 78, 78, "#0D1526")
    rect(c, 247, 500, 6, 62, "#6B7B95")
    rect(c, 250, 556, 44, 6, "#6B7B95")
    rect(c, 60, 1380, 1180, 36, "#05080F")                  # Tisch
    rect(c, 120, 1416, 24, 380, "#05080F")
    rect(c, 1150, 1416, 24, 380, "#05080F")
    rect(c, 60, 1620, 1180, 22, "#04070D")                  # Bank
    rect(c, 480, 1290, 90, 90, "#0A1220")                   # Becher, Kanne
    rect(c, 740, 1270, 60, 110, "#0A1220")
    for x in (420, 880):                                    # Hängelampen
        rect(c, x - 3, 0, 6, 700, "#03060C")
        poly(c, [(x - 60, 760), (x + 60, 760), (x + 26, 700), (x - 26, 700)], "#03060C")
        _lamp(c, x, 770, 380, 0.5)
    _ground(c, 1800, "#0A101C", "#03060C")
    fogband(c, 1650, 280, 0.09)
    return 1850


def pumpenhalle(c):
    vgrad(c, 0, 0, PW, PH, "#0D1627", "#04070D")
    for i in range(3):                                      # waagerechte Rohre
        y = 520 + i * 150
        rect(c, 0, y, PW, 90, "#060A14")
        rect(c, 0, y + 8, PW, 8, "#16233A", 0.7)
        for x in range(120, PW, 380):
            rect(c, x, y - 14, 30, 118, "#03060C")
    for x in (240, 760):                                    # Pumpen
        rect(c, x, 1060, 200, 740, "#050912")
        rect(c, x - 20, 1020, 240, 60, "#03060C")
        ellipse(c, x + 100, 1300, 70, 70, "#0B1426")
        ellipse(c, x + 100, 1300, 20, 20, P.DANGER, 0.9)
        glow(c, x + 100, 1300, 90, P.DANGER, 0.3)
    rect(c, 0, 1000, PW, 14, "#03060C")                     # Laufsteg + Geländer
    for x in range(0, PW, 80):
        rect(c, x, 920, 6, 90, "#03060C")
    rect(c, 0, 920, PW, 6, "#03060C")
    for x in (400, 1000):
        rect(c, x - 3, 0, 6, 330, "#03060C")
        _lamp(c, x, 340, 420, 0.5)
    _ground(c, 1800, "#0A101C", "#03060C")
    ellipse(c, 648, 1820, 560, 40, P.ICE, 0.07)
    fogband(c, 1600, 300, 0.12)
    return 1850


def rohrkeller(c):
    vx, vy = 648, 1150
    vgrad(c, 0, 0, PW, PH, "#0B1426", "#03060C")
    poly(c, [(0, 300), (vx, vy - 330), (PW, 300), (PW, 0), (0, 0)], "#05080F")           # Gewölbe
    for k in range(5):                                                                    # Rohre links/rechts
        for side in (-1, 1):
            x0 = vx + side * (680 - k * 40)
            y0 = 380 + k * 250
            c.save()
            src(c, "#060A14")
            c.set_line_width(46 - k * 4)
            c.move_to(x0, y0)
            c.line_to(vx + side * 90, vy - 80 + k * 20)
            c.stroke()
            src(c, "#16233A", 0.5)
            c.set_line_width(4)
            c.move_to(x0, y0 - 14)
            c.line_to(vx + side * 90, vy - 94 + k * 20)
            c.stroke()
            c.restore()
    ellipse(c, vx, vy, 150, 190, "#010204")                 # Rohrmündung, dunkel
    ellipse(c, vx, vy, 168, 208, "#0D1526", 0.35)
    poly(c, [(0, PH), (vx - 150, vy + 190), (vx + 150, vy + 190), (PW, PH)], "#070C16")  # Boden
    for px, py, w in ((300, 1750, 340), (900, 1850, 300)):                                # Pfützen
        ellipse(c, px, py, w, 40, "#16233A", 0.7)
    rect(c, 290, 0, 5, 520, "#03060C")                      # Glühbirne
    ellipse(c, 292, 540, 22, 28, "#F5D9A1", 0.95)
    _lamp(c, 292, 540, 520, 0.6)
    ellipse(c, 292, 1760, 150, 22, P.LIGHT, 0.35)           # Spiegelung
    fogband(c, 1500, 400, 0.14)
    return 1900


def schacht_oben(c):
    cx, cy = 648, 1500
    vgrad(c, 0, 0, PW, PH, "#0A101C", "#04070D")
    _ground(c, 1100, "#0F1829", "#05080F")
    for i in range(9):                                      # Ringe nach unten
        t = i / 9
        ellipse(c, cx, cy + t * 40, 560 * (1 - t * 0.8), 190 * (1 - t * 0.8),
                P.MID if i % 2 == 0 else "#0B1426", 1.0 - t * 0.2)
    ellipse(c, cx, cy + 50, 150, 52, "#010204")
    for i in range(7):                                      # Leitersprossen
        y = cy - 70 + i * 26
        rect(c, cx + 250 - i * 20, y, 120 - i * 10, 7, "#3A4A66", 0.9 - i * 0.1)
    rect(c, 1100, 900, 12, 620, "#03060C")                  # Laterne
    _lamp(c, 1106, 900, 480, 0.55)
    fogband(c, 1200, 380, 0.12)
    return 1720


def schacht_unten(c):
    vgrad(c, 0, 0, PW, PH, "#04070D", "#0A101C")
    rect(c, 240, 0, 816, PH, "#080D18")                     # Schachtwände
    for y in range(0, PH, 70):
        rect(c, 240, y, 816, 3, "#0E1626")
    for y in range(0, PH, 140):
        rect(c, 240 + (y // 140 % 2) * 40, y, 3, 70, "#0E1626")
    ellipse(c, 648, 120, 210, 110, "#9FB6D6", 0.55)         # Himmel oben
    glow(c, 648, 160, 520, P.ICE, 0.25)
    for side in (-1, 1):                                    # Leiter
        rect(c, 648 + side * 70, 120, 10, 1700, "#2A3B55")
    for y in range(260, 1800, 90):
        rect(c, 578, y, 140, 8, "#2A3B55")
    ellipse(c, 648, 1860, 380, 70, "#0F2038")               # Wasser
    ellipse(c, 648, 1860, 260, 40, P.ICE, 0.18)
    rect(c, 240, 1500, 140, 200, "#010204")                 # Rohr in der Wand
    ellipse(c, 380, 1600, 40, 100, "#010204")
    fogband(c, 1500, 380, 0.15)
    return 1900


def dorf_strasse(c):
    """Strasse im Dorf unterhalb des Werks: Laternen, Fachwerkhaeuser, Nebel."""
    _sky(c, 1500, "#05080F", "#15233B")
    glow(c, 260, 380, 240, P.ICE, 0.22)
    ellipse(c, 260, 380, 56, 56, "#C9D4E8", 0.35)
    for i, (x, w, h) in enumerate([(0, 340, 980), (330, 300, 820), (640, 380, 1060), (1010, 320, 900)]):
        rect(c, x, 1620 - h, w, h, "#070C16")
        poly(c, [(x - 20, 1620 - h), (x + w / 2, 1620 - h - 150), (x + w + 20, 1620 - h)], "#05080F")
        for fy in range(1620 - h + 120, 1500, 230):
            lit = (i + fy // 230) % 3 == 0
            rect(c, x + 60, fy, 70, 100, P.LIGHT if lit else "#0F1829", 0.85 if lit else 1.0)
            if lit:
                glow(c, x + 95, fy + 50, 150, P.LIGHT, 0.25)
            rect(c, x + w - 150, fy, 70, 100, "#0F1829")
    _ground(c, 1620, "#0B1220", "#03060C")
    for x in (230, 780):                                    # Laternen
        rect(c, x, 1000, 14, 700, "#03060C")
        rect(c, x - 40, 990, 94, 16, "#03060C")
        _lamp(c, x + 7, 1012, 420, 0.6)
        ellipse(c, x + 7, 1740, 260, 40, P.LIGHT, 0.12)
    fogband(c, 1450, 260, 0.16)
    fogband(c, 1700, 280, 0.12)
    return 1780


def mikas_zimmer(c):
    """Mikas Zimmer: Bett, Fenster, Schreibtisch mit Handy-Licht."""
    vgrad(c, 0, 0, PW, PH, "#101A2C", "#05080F")
    rect(c, 760, 480, 400, 520, "#05080F")                  # Fenster
    rect(c, 955, 480, 10, 520, "#101A2C")
    rect(c, 760, 730, 400, 10, "#101A2C")
    glow(c, 960, 740, 280, P.ICE, 0.14)
    rect(c, 50, 1330, 560, 360, "#070C16")                  # Bett
    rect(c, 50, 1270, 560, 90, "#0D1626")
    ellipse(c, 150, 1270, 100, 50, "#16233A")
    rect(c, 800, 1360, 440, 38, "#03060C")                  # Schreibtisch
    rect(c, 820, 1398, 26, 330, "#03060C")
    rect(c, 1190, 1398, 26, 330, "#03060C")
    rect(c, 1000, 1330, 120, 30, "#0F2038")                 # Handy
    glow(c, 1060, 1330, 260, P.ICE, 0.4)
    rect(c, 300, 560, 220, 300, "#0A1220")                  # Poster-Flaeche
    rect(c, 320, 580, 180, 260, "#111C30")
    _lamp(c, 330, 420, 360, 0.35)
    _ground(c, 1700, "#0A101C", "#03060C")
    fogband(c, 1600, 260, 0.08)
    return 1790


def leitstelle(c):
    """Leitstelle (nur Andeutung): Monitorwand, Funkpult, kaltes Licht."""
    vgrad(c, 0, 0, PW, PH, "#0B1424", "#05080F")
    for r in range(3):
        for k in range(4):
            x, y = 90 + k * 290, 430 + r * 250
            rect(c, x, y, 250, 200, "#03060C")
            rect(c, x + 10, y + 10, 230, 180, "#0F2038")
            for l in range(5):
                rect(c, x + 24, y + 28 + l * 30, 60 + (r * 40 + k * 70 + l * 53) % 130, 6, P.ICE, 0.7)
            glow(c, x + 125, y + 100, 220, P.ICE, 0.18)
    rect(c, 60, 1400, 1180, 380, "#03060C")                 # Funkpult
    poly(c, [(60, 1400), (1240, 1400), (1190, 1350), (110, 1350)], "#080D18")
    rng = random.Random(11)
    for i in range(40):
        x = 110 + i * 27
        rect(c, x, 1430 + rng.randint(0, 2) * 28, 12, 12, rng.choice([P.ICE, P.LIGHT, P.DANGER]), 0.9)
    rect(c, 900, 1280, 12, 150, "#03060C")                  # Mikrofon
    ellipse(c, 906, 1270, 36, 20, "#03060C")
    _ground(c, 1780, "#0A101C", "#03060C")
    fogband(c, 1620, 260, 0.08)
    return 1830



def wasserturm(c):
    """Wasserturm hinter dem Werk: Leiter, Gelaender, Mond."""
    _sky(c, 1500, "#04070D", "#18263F")
    glow(c, 980, 330, 260, P.ICE, 0.25)
    ellipse(c, 980, 330, 60, 60, "#D6DEEE", 0.45)
    rect(c, 470, 520, 360, 300, "#05080F")                  # Behaelter
    poly(c, [(450, 520), (650, 400), (850, 520)], "#04070D")
    for x in (500, 640, 780):                               # Stuetzen
        rect(c, x - 10, 820, 20, 860, "#03060C")
    for y in range(900, 1650, 90):                          # Leiter
        rect(c, 560, y, 160, 8, "#03060C")
    rect(c, 560, 820, 8, 860, "#03060C")
    rect(c, 712, 820, 8, 860, "#03060C")
    rect(c, 470, 800, 360, 10, "#03060C")
    glow(c, 650, 860, 220, P.DANGER, 0.12)
    _ground(c, 1680, "#0A101C", "#03060C")
    fogband(c, 1500, 300, 0.18)
    return 1760


def lagerkeller(c):
    """Lagerkeller: Regale, Kisten, eine nackte Lampe."""
    vgrad(c, 0, 0, PW, PH, "#0D1626", "#04070D")
    for i in range(3):
        rect(c, 80 + i * 380, 600, 300, 12, "#03060C")
        rect(c, 80 + i * 380, 900, 300, 12, "#03060C")
        rect(c, 80 + i * 380, 1200, 300, 12, "#03060C")
        rect(c, 80 + i * 380, 600, 12, 700, "#03060C")
        rect(c, 368 + i * 380, 600, 12, 700, "#03060C")
        for k in range(3):
            rect(c, 110 + i * 380 + k * 90, 810, 70, 90, "#0A1220")
            rect(c, 130 + i * 380 + k * 90, 1110, 70, 90, "#101C30")
    rect(c, 640, 380, 10, 260, "#03060C")
    _lamp(c, 645, 650, 500, 0.5)
    _ground(c, 1700, "#0A101C", "#03060C")
    fogband(c, 1600, 260, 0.1)
    return 1780


REGISTRY = {
    "hof_nebel": hof_nebel, "eingang_tor": eingang_tor, "flur": flur,
    "schaltraum": schaltraum, "funkbuero": funkbuero, "kantine": kantine,
    "pumpenhalle": pumpenhalle, "rohrkeller": rohrkeller,
    "schacht_oben": schacht_oben, "schacht_unten": schacht_unten,
    "dorf_strasse": dorf_strasse, "mikas_zimmer": mikas_zimmer, "leitstelle": leitstelle, "wasserturm": wasserturm, "lagerkeller": lagerkeller,
}

_cache = {}


def render_background(name):
    """Liefert (BGR-Bild PH x PW, Boden-y). Wird zwischengespeichert."""
    if name not in REGISTRY:
        raise KeyError(f"Unbekannter Hintergrund: {name}")
    if name not in _cache:
        s, c = surface(PW, PH)
        floor = REGISTRY[name](c)
        _cache[name] = (to_array(s)[:, :, :3].copy(), floor)
    img, floor = _cache[name]
    return img.copy(), floor
