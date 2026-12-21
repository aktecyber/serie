"""Wortweise Untertitel: höchstens 3 Wörter, aktuelles Wort in Lampenorange."""
import re

from . import palette as P
from . import text as T
from .draw import OW
from .overlays import SAFE, _scaled, ease_out_back

MAX_W = OW - 2 * SAFE
WARN = {"NIE", "NIEMALS", "NICHT", "KEIN", "KEINE", "STOPP", "RENN", "LAUF"}


def words_timing(text, t0, t1):
    """Verteilt die Wörter nach Länge (plus Pausen bei Satzzeichen) auf [t0, t1]."""
    text = text.replace("|", " ")       # "|" = Sprechpause, kein Wort
    words = text.split()
    if not words:
        return []
    weights = []
    for w in words:
        wt = len(re.sub(r"\W", "", w)) + 2
        if w.endswith((".", "!", "?")):
            wt += 5
        elif w.endswith((",", ";", ":", "–", "-")):
            wt += 2
        weights.append(wt)
    total = float(sum(weights))
    out, t = [], t0
    for w, wt in zip(words, weights):
        d = (t1 - t0) * wt / total
        out.append((w, t, t + d))
        t += d
    return out


def groups(words):
    """Gruppen mit höchstens 3 Wörtern, Umbruch nach Satzzeichen."""
    out, cur = [], []
    for item in words:
        cur.append(item)
        if len(cur) == 3 or item[0].endswith((".", "!", "?", ",")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


class CaptionTrack:
    _cache = {}

    def __init__(self, words):
        self.groups = groups(words)

    @classmethod
    def _sprite(cls, labels, cur, max_size=124):
        key = (tuple(labels), cur, max_size)
        if key in cls._cache:
            return cls._cache[key]
        size = max_size
        while size > 64:
            width = T.measure(" ".join(labels), size) + 2 * 14
            if width <= MAX_W:
                break
            size -= 6
        parts = [[(w, P.LIGHT if i == cur else (P.DANGER if re.sub(r"\W", "", w) in WARN else P.TEXT))
                  for i, w in enumerate(labels)]]
        spr = T.sprite(parts, size, stroke=9, pad=14)
        cls._cache[key] = spr
        return spr

    def draw(self, frame, t, y=1280, max_size=124):
        for g in self.groups:
            if g[0][1] - 0.02 <= t < g[-1][2]:
                cur = 0
                for i, (_, a, b) in enumerate(g):
                    if a - 0.02 <= t < b:
                        cur = i
                        break
                else:
                    cur = len(g) - 1
                labels = [w.upper() for w, _, _ in g]
                spr = self._sprite(labels, cur, max_size)
                k = ease_out_back((t - g[cur][1]) / 0.12)
                spr = _scaled(spr, 0.9 + 0.1 * k)
                h, w = spr.shape[:2]
                T.blend(frame, spr, (OW - w) // 2, y - h // 2, 1.0)
                return
