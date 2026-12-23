"""Grosse Einblendungen: Regelzettel, Funkgeraet, Handy, Uhr, Geld, Zahl. Fuellen die Bildmitte (y 480..1400)."""
import math

import cairocffi as cairo

from . import text as T
from .draw import AUS, OH, OW, ellipse, glow, kurve, linie, misch, poly, rect, rrect, rrect_pfad, src, vgrad
from .hud import AMBER, EIS, GRUEN, ROT, WEISS, back, breite, ease, text, zeit_text

CX = OW / 2


def _ein(t, d=0.26):
    return back(t / d)


class Insert:
    dunkel = 0.5

    def __init__(self, spec):
        self.s = spec

    def zeichne(self, c, t, laut, raus=0.0):
        """raus: 0 = da, 1 = weg (Abgang)"""
        rect(c, 0, 0, OW, OH, "#060A14", self.dunkel * ease(t / 0.2) * (1 - raus))
        c.save()
        c.translate(CX, 930 + 1200 * ease(raus) + (1 - _ein(t)) * -900)
        c.rotate(math.radians(0.8 * math.sin(t * 1.3)))
        self.bild(c, t, laut)
        c.restore()


class Regel(Insert):
    """{"typ":"regel","nummer":1,"text":"..."}: Zettel, Text erscheint wortweise."""

    def bild(self, c, t, laut):
        txt = self.s["text"].upper()
        g = 78
        z = T.wrap(txt, g, 640)
        while len(z) > 6 and g > 48:
            g -= 6
            z = T.wrap(txt, g, 640)
        h = 250 + len(z) * g * 1.2
        c.rotate(math.radians(-2.2))
        poly(c, [(-392, -h / 2 + 14), (392, -h / 2 + 22), (404, h / 2 + 18), (-384, h / 2 + 24)], "#000000", 0.35)
        poly(c, [(-400, -h / 2), (396, -h / 2 + 8), (390, h / 2 - 6), (330, h / 2 + 6), (-396, h / 2)], "#F6EDD3", rand=AUS, rb=8)
        for i in range(int((h - 210) / 58)):
            rect(c, -372, -h / 2 + 208 + i * 58, 742, 3, "#BFD0DC", 0.8)
        rect(c, -396, -h / 2 + 6, 26, h - 12, "#D7263D")
        poly(c, [(-86, -h / 2 - 34), (92, -h / 2 - 44), (98, -h / 2 + 24), (-80, -h / 2 + 32)], "#E8D28A", 0.85, rand=misch("#E8D28A", "#0A0F1A", 0.4), rb=3)
        k = 0.4 + 0.6 * back((t - 0.12) / 0.2)
        text(c, f"REGEL {self.s.get('nummer', '')}".strip(), 0, -h / 2 + 118, 126, "#D7263D", k=k, a=1 if t > 0.12 else 0)
        n, tempo = 0, float(self.s.get("tempo", 0.13))
        for i, zeile in enumerate(z):
            ww = zeile.split()
            ges = breite(zeile, g)
            x = -ges / 2 + 10
            for w in ww:
                b = breite(w, g)
                tt = t - 0.3 - n * tempo
                if tt > 0:
                    rot = w.strip(".,!?:") in ("NICHT", "NIE", "NIEMALS", "KEIN", "KEINE", "STIRBST")
                    text(c, w, x + b / 2, -h / 2 + 246 + i * g * 1.2, g, "#D7263D" if rot else "#1B2230", k=0.8 + 0.2 * back(tt / 0.12))
                x += b + breite(" ", g)
                n += 1


class Funk(Insert):
    """{"typ":"funk","anzeige":"LEITSTELLE","status":"an|spricht|name|aus"}"""

    def bild(self, c, t, laut):
        st = self.s.get("status", "an")
        an = st != "aus"
        if st in ("name", "spricht"):
            c.translate(4 * math.sin(t * 70) * min(1, laut * 2), 0)
        linie(c, [(118, -370), (118, -540)], 46, AUS)
        linie(c, [(118, -370), (118, -536)], 32, "#2B3344")
        rrect(c, -150, -440, 74, 90, 14, "#59657A", rand=AUS, rb=9)
        rrect(c, -232, -390, 464, 880, 58, "#3E4A60", rand=AUS, rb=11)
        rrect(c, -206, -366, 60, 830, 30, "#FFFFFF", 0.08)
        rrect(c, -186, -340, 372, 236, 20, "#0D1826" if not an else "#123A2C", rand=AUS, rb=9)
        if an:
            f = ROT if st == "name" else GRUEN
            z = T.wrap(self.s.get("anzeige", "KANAL 1").upper(), 62, 330)[:2]
            for i, zz in enumerate(z):
                text(c, zz, 0, -264 + i * 66 - (len(z) - 1) * 24, 62, f)
            pts = [(-160 + i * 10, -152 + (6 + 46 * laut) * math.sin(i * 1.1 + t * 24) * math.sin(i * 0.31 + 1)) for i in range(33)]
            linie(c, pts, 7, f)
            glow(c, 0, -222, 330, f, 0.22 + 0.25 * laut)
        led = ROT if st in ("name", "spricht") else "#2B3344"
        ellipse(c, 158, -62, 17, 17, led, rand=AUS, rb=6)
        if st in ("name", "spricht"):
            glow(c, 158, -62, 100, ROT, 0.7)
        for r in range(7):
            for k in range(8):
                ellipse(c, -134 + k * 38, 0 + r * 38, 9, 9, "#1A2130")
        rrect(c, -120, 300, 240, 74, 20, "#59657A", rand=AUS, rb=8)
        text(c, "SPRECHEN", 0, 338, 40, "#1A2130")
        for x in (-126, 0, 126):
            ellipse(c, x, 430, 27, 27, "#D7403A" if x < 0 else "#59657A", rand=AUS, rb=7)


class FunkLeer(Insert):
    """{"typ":"funk_leer"}: Rueckseite, Batteriefach springt auf und ist leer."""

    def bild(self, c, t, laut):
        auf = ease((t - 0.35) / 0.3)
        linie(c, [(-118, -370), (-118, -540)], 46, AUS)
        linie(c, [(-118, -370), (-118, -536)], 32, "#2B3344")
        rrect(c, -232, -390, 464, 880, 58, "#4A5770", rand=AUS, rb=11)
        rrect(c, -80, -350, 160, 150, 20, "#2B3344", rand=AUS, rb=8)
        rrect(c, -170, -150, 340, 520, 26, "#0A0F18", rand=AUS, rb=10)
        for i in range(3):
            y = -92 + i * 158
            rrect(c, -138, y - 52, 276, 118, 30, "#151D2B", rand="#2B3650", rb=5)
            pts = [(-124 + (j % 2) * 34, y - 34 + j * 11) for j in range(8)]
            linie(c, pts, 7, "#C9D2DE")
            rect(c, 112, y - 24, 14, 62, "#D9A441")
            text(c, "+", 60, y + 10, 56, "#3A4866")
        c.save()
        c.translate(0 + 330 * auf, -150 + 560 * auf * auf)
        c.rotate(math.radians(38 * auf))
        rrect(c, -176, -6, 352, 532, 28, "#59657A", rand=AUS, rb=10)
        for i in range(5):
            rect(c, -70, 40 + i * 24, 140, 9, "#3E4A60")
        text(c, "BATTERIE", 0, 300, 58, "#2B3344")
        c.restore()
        if t > 0.85:
            k = back((t - 0.85) / 0.16)
            c.save()
            c.rotate(math.radians(-10))
            rrect(c, -190, 20, 380, 170, 18, "#0A0F18", 0.75, rand=ROT, rb=14)
            text(c, "LEER", 0, 108, 150, ROT, k=0.6 + 0.4 * k)
            c.restore()


class Handy(Insert):
    """{"typ":"handy","absender":"Schwester","nachrichten":["...",{"ich":"..."}]}"""

    def bild(self, c, t, laut):
        rrect(c, -270, -500, 540, 1010, 64, "#10151F", rand=AUS, rb=10)
        rrect(c, -244, -470, 488, 950, 42, "#22304A")
        rrect(c, -244, -470, 488, 132, 42, "#2F4468")
        rect(c, -244, -400, 488, 62, "#2F4468")
        ellipse(c, -186, -398, 40, 40, AMBER, rand=AUS, rb=5)
        text(c, self.s.get("absender", "?")[:1].upper(), -186, -396, 46, "#161B26")
        text(c, self.s.get("absender", "Unbekannt").upper(), -130, -396, 46, WEISS, mitte=False)
        y = -300
        for i, n in enumerate(self.s.get("nachrichten", [])):
            ich = isinstance(n, dict)
            n = n["ich"] if ich else n
            tt = t - 0.35 - i * float(self.s.get("takt", 1.0))
            if tt < 0:
                break
            z = T.wrap(n, 46, 330)
            w = max(breite(q, 46) for q in z) + 52
            h = len(z) * 56 + 40
            c.save()
            c.translate((220 - w / 2) if ich else (-220 + w / 2), y + h / 2)
            s = 0.5 + 0.5 * back(tt / 0.2)
            c.scale(s, s)
            rrect(c, -w / 2, -h / 2, w, h, 26, "#3E8E6A" if ich else "#F1F4F8", rand=AUS, rb=5)
            for k, q in enumerate(z):
                text(c, q, 0, (k - (len(z) - 1) / 2) * 56, 46, WEISS if ich else "#161B26")
            c.restore()
            y += h + 24


class Uhr(Insert):
    """{"typ":"uhr","von":"03:12","bis":"22:00"}: Zeiger drehen sich (zurueck oder vor)."""

    def bild(self, c, t, laut):
        def m(s):
            h, mm = s.split(":")
            return int(h) * 60 + int(mm)
        a, b = m(self.s.get("von", "00:00")), m(self.s.get("bis", "00:00"))
        d = b - a
        if self.s.get("rueck"):
            d = -((a - b) % (24 * 60))
        elif d < 0:
            d += 24 * 60
        u = ease((t - 0.1) / float(self.s.get("dauer", 0.9)))
        jetzt = a + d * u
        ellipse(c, 14, 24, 356, 356, "#000000", 0.35)
        ellipse(c, 0, 0, 360, 360, "#C9853F", rand=AUS, rb=11)
        ellipse(c, 0, 0, 308, 308, "#F5F0DE", rand=AUS, rb=8)
        for i in range(12):
            w = i * math.pi / 6
            linie(c, [(262 * math.sin(w), -262 * math.cos(w)), (290 * math.sin(w), -290 * math.cos(w))], 15 if i % 3 == 0 else 8, "#1B2230")
        for r, w, b_ in ((168, jetzt / 720 * 2 * math.pi, 24), (246, jetzt / 60 * 2 * math.pi, 14)):
            linie(c, [(0, 0), (r * math.sin(w), -r * math.cos(w))], b_, "#1B2230")
        ellipse(c, 0, 0, 20, 20, "#D7263D", rand=AUS, rb=6)
        rrect(c, -190, 392, 380, 140, 26, "#0C1220", rand=AMBER, rb=7)
        text(c, zeit_text(jetzt), 0, 468, 116, AMBER)


class Zahl(Insert):
    """{"typ":"zahl","wert":"100.000 €","zeile":"FÜR 100 NÄCHTE","farbe":"gruen"}: zaehlt hoch, wenn eine Zahl drin ist."""
    dunkel = 0.42

    def bild(self, c, t, laut):
        farbe = {"gruen": GRUEN, "rot": ROT, "eis": EIS}.get(self.s.get("farbe"), AMBER)
        wert = str(self.s["wert"])
        ziff = wert.replace(".", "").split(" ")[0]
        if ziff.isdigit() and len(ziff) >= 3 and ":" not in wert:
            n = int(int(ziff) * ease((t - 0.05) / 0.6))
            txt = f"{n:,}".replace(",", ".") if "." in wert else str(n)
            wert_t = " ".join([txt] + wert.split(" ")[1:])
        else:
            wert_t = wert
        g = 240
        while breite(wert, g) > 800:
            g -= 10
        if self.s.get("bild") == "geld":
            for i in range(9):
                tt = t - 0.05 * i
                if tt > 0:
                    x, y = -260 + (i % 3) * 260 + 14 * ((i * 7) % 3 - 1), 440 - (i // 3) * 74 - (1 - back(tt / 0.25)) * 300
                    rrect(c, x - 130, y - 60, 260, 118, 10, "#5FAE74", rand=AUS, rb=7)
                    rrect(c, x - 112, y - 44, 224, 86, 6, "#86CF98", rand="#3E7D50", rb=4)
                    ellipse(c, x, y, 34, 34, "#5FAE74", rand="#3E7D50", rb=4)
                    text(c, "€", x, y + 2, 44, "#F2FBF4")
                    rect(c, x - 88, y - 60, 28, 118, "#F1E3B0")
        text(c, wert_t, 0, 30, g, farbe, 18, k=1 + 0.10 * math.exp(-max(0, t - 0.62) * 9) * (t > 0.6))
        if self.s.get("zeile"):
            z = self.s["zeile"].upper()
            gz = min(72, int(72 * 800 / max(800, breite(z, 72))))
            text(c, z, 0, 30 + g * 0.72, gz, WEISS, 11, a=ease((t - 0.25) / 0.2))


class Foto(Insert):
    """{"typ":"foto","unterschrift":"NACHTWÄCHTER 1974","figuren":[{"wer":"falsch"}]}: Polaroid mit Figuren."""

    def __init__(self, spec):
        super().__init__(spec)
        from . import figuren as F
        self.f = []
        n = max(1, len(spec.get("figuren", [])))
        for i, s in enumerate(spec.get("figuren", [{"wer": "falsch"}])):
            f = F.Figur({**s, "id": f"foto{i}"})
            f.x, f.y = (i - (n - 1) / 2) * 330 / max(1, n * 0.55), 0
            f.ziel_x = f.x
            self.f.append(f)

    def bild(self, c, t, laut):
        from . import figuren as F
        c.rotate(math.radians(3))
        rrect(c, -330, -430, 660, 860, 14, "#F7F3E8", rand=AUS, rb=9)
        c.save()
        rrect_pfad(c, -290, -390, 580, 620, 6)
        c.clip()
        vgrad(c, -290, -390, 580, 620, "#B79E73", "#7C6644")
        for f in self.f:
            f.schritt_dt(t, 1 / 30)
        c.save()
        c.translate(0, 330)
        c.scale(0.78, 0.78)
        for f in self.f:
            F.zeichne(c, f, t, "farbe")
            F.zeichne(c, f, t, "glut")
        c.restore()
        rect(c, -290, -390, 580, 620, "#8A6A3A", 0.28)
        c.restore()
        z = self.s.get("unterschrift", "")
        text(c, z.upper(), 0, 330, min(62, int(62 * 560 / max(560, breite(z.upper(), 62)))), "#1B2230")


TYPEN = {"regel": Regel, "funk": Funk, "funk_leer": FunkLeer, "handy": Handy, "uhr": Uhr, "zahl": Zahl, "foto": Foto}


def baue(spec):
    return TYPEN[spec["typ"]](spec)
