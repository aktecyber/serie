"""Beleuchtung: kleine Lichtkarte (1/4 Groesse), mit der das farbige Bild multipliziert wird, plus sichtbare Strahlen."""
import math

import cairocffi as cairo
import cv2
import numpy as np

from .draw import OH, OW, flaeche, hexc

Q = 4
LW, LH = OW // Q, OH // Q


class Licht:
    def __init__(self):
        self.buf, self.s, self.c = flaeche(LW, LH)
        self.sbuf, self.ss, self.sc = flaeche(LW, LH)
        yy, xx = np.mgrid[0:LH, 0:LW].astype(np.float32)
        d = np.sqrt(((xx - LW / 2) / (LW * 0.72)) ** 2 + ((yy - LH * 0.5) / (LH * 0.66)) ** 2)
        v = np.clip(1.0 - 0.62 * np.clip(d - 0.42, 0, 1) ** 1.3, 0.3, 1.0)
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 4)
        x = np.arange(256, dtype=np.float32)          # helle Stellen sanft begrenzen, damit Gesichter Farbe behalten
        self.kurve = np.where(x < 104, x, 104 + (x - 104) * 0.44).astype(np.uint8)

    def rechne(self, frame, lichter, ambient, kam, hell=1.0, nebel=None):
        """kam = (z, cx, cy) Weltkamera. Skala: 128 = Originalfarbe."""
        z, cx, cy = kam
        c, sc = self.c, self.sc
        fa, st = ambient
        r, g, b, _ = hexc(fa)
        for k in (c, sc):
            k.save()
            k.set_operator(cairo.OPERATOR_SOURCE)
        k_ = 0.5 * st * 1.5 * hell
        c.set_source_rgb(min(1, r * k_), min(1, g * k_), min(1, b * k_))
        c.paint()
        sc.set_source_rgb(0, 0, 0)
        sc.paint()
        for k in (c, sc):
            k.set_operator(cairo.OPERATOR_ADD)
            k.scale(1 / Q, 1 / Q)
            k.translate(OW / 2, OH / 2)
            k.scale(z, z)
            k.translate(-cx, -cy)
        for l in lichter:
            if l[0] == "rund":
                _, x, y, rad, farbe, s = l
                s *= hell
                if s <= 0.01 or rad <= 1:
                    continue
                gr = cairo.RadialGradient(x, y, 0, x, y, rad)
                gr.add_color_stop_rgba(0, *hexc(farbe, min(1, s * 0.5)))
                gr.add_color_stop_rgba(0.5, *hexc(farbe, min(1, s * 0.5) * 0.42))
                gr.add_color_stop_rgba(1, *hexc(farbe, 0))
                c.set_source(gr)
                c.arc(x, y, rad, 0, 2 * math.pi)
                c.fill()
            else:
                _, x, y, ang, auf, lang, farbe, s = l
                s *= hell
                if s <= 0.01:
                    continue
                for ctx, a, brt in ((c, min(1, s * 0.5), 1.0), (sc, min(1, s * 0.20), 0.92)):
                    gr = cairo.RadialGradient(x, y, 0, x, y, lang)
                    gr.add_color_stop_rgba(0, *hexc(farbe, a))
                    gr.add_color_stop_rgba(0.55, *hexc(farbe, a * 0.62))
                    gr.add_color_stop_rgba(1, *hexc(farbe, 0))
                    ctx.set_source(gr)
                    ctx.move_to(x, y)
                    ctx.line_to(x + lang * math.cos(ang - auf * brt), y + lang * math.sin(ang - auf * brt))
                    ctx.arc(x, y, lang, ang - auf * brt, ang + auf * brt)
                    ctx.close_path()
                    ctx.fill()
        c.restore()
        sc.restore()
        self.s.flush()
        self.ss.flush()
        m = cv2.GaussianBlur(self.buf, (0, 0), 5)
        m = cv2.multiply(cv2.LUT(m, self.kurve), self.vig, scale=1 / 255.0)
        m = cv2.resize(m, (OW, OH), interpolation=cv2.INTER_LINEAR)
        cv2.multiply(frame, m, dst=frame, scale=1 / 128.0)
        s = self.sbuf
        if nebel is not None:
            nb = cv2.multiply(nebel, self.buf[:, :, :3], scale=1 / 110.0)
            s = s.copy()
            s[:, :, :3] = cv2.add(s[:, :, :3], nb)
        s = cv2.GaussianBlur(s, (0, 0), 4)
        s = cv2.resize(s, (OW, OH), interpolation=cv2.INTER_LINEAR)
        cv2.add(frame, s, dst=frame)
        return frame
