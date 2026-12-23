"""Regie: Folgen-JSON -> Zeitplan. Loest Wortanker auf, setzt automatische Schnitte und Geraeusche, berechnet Uhr und Puls."""
import json
import math
import re
from pathlib import Path

import numpy as np

from . import look as LOOK
from . import stimme as S

FPS = 30
VOR, NACH = 0.10, 0.20
KAMERAS = {"weit": 0.88, "normal": 1.0, "halbnah": 1.42, "nah": 2.0, "ganznah": 2.7, "detail": 1.6}
EFFEKTE = {"wackeln", "blitz", "rot", "glitch", "flackern", "stille"}
LICHT = {"an", "aus", "rot", "flackern"}
INSERT_SFX = {"regel": [(0.0, "papier", .9), (0.14, "stempel", .8)], "funk": [(0.0, "funk_an", .8)], "funk_leer": [(0.0, "klick", .8), (0.33, "klick", 1.0), (0.85, "schlag", .9)],
              "handy": [(0.0, "pop", .5), (0.35, "ping", .8)], "uhr": [(0.0, "zurueck", .8)], "zahl": [(0.0, "pop", .7), (0.6, "stempel", .5)], "foto": [(0.0, "papier", .9)]}


def norm(w):
    return re.sub(r"[^\wäöüß]", "", w.lower())


def finde(woerter, phrase, ab=0):
    """Index des ersten Worts der Phrase, ab Position ab (sonst von vorn). None = nicht da."""
    p = [norm(x) for x in phrase.split() if norm(x)]
    w = [norm(x[0]) for x in woerter]
    if not p:
        return None
    for start in (ab, 0):
        for i in range(start, len(w) - len(p) + 1):
            if w[i:i + len(p)] == p:
                return i
    return None


def minuten(s):
    h, m = str(s).split(":")
    return int(h) * 60 + int(m)


def wahl_szene(ep, letzte):
    w = ep["wahl"]
    a, b = w["optionen"]
    txt = f"{w['frage']} A: {a.get('sprich', a['text'])} Oder B: {b.get('sprich', b['text'])}"
    return {"id": "wahl", "ort": letzte["ort"], "text": txt, "tempo": "normal", "spannung": 2, "nach": 2.6, "_wahl": w,
            "figuren": [], "beats": [{"bei": "start", "kamera": "normal"}], "licht": "aus"}


def plane(ep, stimme=True):
    look = LOOK.load()
    szenen = [dict(s) for s in ep["szenen"]]
    if ep.get("wahl"):
        szenen.append(wahl_szene(ep, szenen[-1]))
    t0, uhr, puls = 0.0, 22 * 60, 72.0
    plan, stimmen, sfx, kurve, stille = [], [], [], [], []
    keys_uhr, keys_puls = [], []
    vorher = None
    for i, s in enumerate(szenen):
        spr = s.get("sprecher", "erzaehler")
        text = s.get("text", "")
        tempo = s.get("tempo", "normal")
        audio, woerter, sd = None, [], 0.0
        vor = float(s.get("vor", VOR))
        if text:
            if stimme:
                audio, woerter = S.sprich(text, spr, tempo)
            if audio is None:
                woerter, sd = S.schaetze(text, tempo)
            else:
                sd = len(audio) / S.SR
            woerter = [(w, p + vor, q + vor) for w, p, q in woerter]
        dauer = max(float(s.get("dauer", 0.0)), vor + sd + float(s.get("nach", NACH)) if text else 1.0)
        dauer = round(dauer * FPS) / FPS
        # Beats
        beats, cur = [], 0
        for b in s.get("beats", []):
            b = dict(b)
            bei = b.get("bei", "start")
            if bei == "start":
                t = 0.0
            elif bei == "ende":
                t = vor + sd
            else:
                k = finde(woerter, bei, cur)
                if k is None:
                    raise ValueError(f"{s['id']}: Wortanker '{bei}' steht nicht im Text")
                t, cur = woerter[k][1] - 0.05, k
            b["t"] = min(max(0.0, t + float(b.get("plus", 0))), dauer - 0.03)
            beats.append(b)
        beats.sort(key=lambda b: b["t"])
        if not any(b["t"] <= 0.02 and "kamera" in b for b in beats):
            beats.insert(0, {"t": 0.0, "kamera": s.get("kamera", "normal"), **({"ziel": s["ziel"]} if s.get("ziel") else {})})
        ein = []                                              # Fenster, in denen eine Einblendung steht
        for k, b in enumerate(beats):
            if b.get("einblendung"):
                e = b["t"] + float(b["einblendung"].get("dauer_s", 99))
                for b2 in beats[k + 1:]:
                    if "einblendung" in b2:
                        e = min(e, b2["t"])
                        break
                b["bis"] = min(e, dauer)
                ein.append((b["t"], b["bis"]))
        if "_wahl" not in s:
            beats = _autoschnitt(s, beats, woerter, dauer, look["schnittlaenge_faktor"], ein)
        else:
            s["_ta"] = woerter[finde(woerter, "A")][1] if finde(woerter, "A") is not None else 0.8
            s["_tb"] = woerter[finde(woerter, "Oder B")][1] if finde(woerter, "Oder B") is not None else 2.0
        # Uhr / Puls
        for quelle, t in [(s, 0.0)] + [(b, b["t"]) for b in beats]:
            if "uhr" in quelle:
                uhr = minuten(quelle["uhr"])
                keys_uhr.append((t0 + t, uhr))
            if "puls" in quelle:
                puls = float(quelle["puls"])
                keys_puls.append((t0 + t, puls))
        # Ton
        if audio is not None:
            stimmen.append((t0 + vor, audio, spr))
            if spr == "brandt":
                sfx += [(t0 + max(0, vor - 0.12), "funk_an", .35, 0.1), (t0 + vor + sd, "funk_an", .28, 0.1)]
        kurve.append((t0, float(s.get("spannung", 1))))
        if vorher and vorher.get("ort") != s.get("ort") and "_wahl" not in s and "uebergang" not in s:
            sfx.append((t0 - 0.16, "wisch", .42, 0))
        if "_wahl" in s:
            sfx += [(t0 + 0.02, "schlag", .7, 0), (t0 + s["_ta"], "stempel", .7, -.4), (t0 + s["_tb"], "stempel", .7, .4), (t0 + s["_tb"] + .4, "pop", .6, 0)]
        for b in beats:
            t = t0 + b["t"]
            if "spannung" in b:
                kurve.append((t, float(b["spannung"])))
            if "effekt" in b and b["effekt"] == "stille":
                stille.append((t, t + float(b.get("dauer", 1.2))))
            if "sfx" in b:
                for n in ([b["sfx"]] if isinstance(b["sfx"], str) else b["sfx"] or []):
                    n, g = (n.split("*") + ["1"])[:2] if "*" in n else (n, 1)
                    sfx.append((t - (1.6 if n == "aufbau" else 0), n, float(g), 0))
                continue
            if b.get("einblendung"):
                for d, n, g in INSERT_SFX.get(b["einblendung"]["typ"], []):
                    sfx.append((t + d, "geld" if (n == "stempel" and b["einblendung"].get("bild") == "geld") else n, g, 0))
            if b.get("effekt") == "wackeln":
                sfx.append((t, "schlag", .8, 0))
            if b.get("licht") == "aus":
                sfx.append((t, "licht_aus", .9, 0))
            if b.get("rohr4") in ("finger", "raus"):
                sfx.append((t, "kratzen", .8, .2))
            if "nach" in b and b.get("wer"):
                sfx.append((t, "rennen" if b.get("pose") == "rennt" else "schritte", .45, 0))
        plan.append({"s": {k: v for k, v in s.items() if k != "beats"}, "beats": beats, "t0": t0, "dauer": dauer, "woerter": woerter, "sprecher": spr,
                     "huelle": S.huelle(audio, FPS) if audio is not None else np.zeros(1), "vor": vor, "kurve": float(s.get("spannung", 1))})
        t0 += dauer
        vorher = s
    total = t0
    n = int(round(total * FPS)) + 2
    zt = np.arange(n) / FPS
    uk = keys_uhr if keys_uhr and keys_uhr[0][0] <= 0.05 else [(0.0, 22 * 60)] + keys_uhr
    uhr_f = np.zeros(n)
    x = float(uk[0][1])
    ziel_i = np.searchsorted([k[0] for k in uk], zt, "right") - 1
    for i in range(n):
        z = uk[max(0, ziel_i[i])][1]
        d = (z - x + 720) % 1440 - 720
        x = z if abs(d) < 0.6 else x + math.copysign(max(0.6, abs(d) * 0.22), d)
        uhr_f[i] = x % 1440
    pk = keys_puls if keys_puls and keys_puls[0][0] <= 0.05 else [(0.0, 72.0)] + keys_puls
    pi = np.searchsorted([k[0] for k in pk], zt, "right") - 1
    pf, x = np.zeros(n), pk[0][1]
    for i in range(n):
        x += (pk[max(0, pi[i])][1] - x) * 0.055
        pf[i] = x + 1.6 * math.sin(zt[i] * 2.1) + 0.9 * math.sin(zt[i] * 5.3)
    phase = np.cumsum(pf / 60 / FPS)
    herz = [(zt[i], float(np.clip(0.22 + (pf[i] - 112) / 70, 0, 0.85))) for i in range(1, n) if int(phase[i]) != int(phase[i - 1]) and pf[i] > 112]
    return {"szenen": plan, "total": total, "stimmen": stimmen, "sfx": sfx, "kurve": sorted(kurve), "stille": stille, "herz": herz,
            "uhr": uhr_f, "puls": pf, "schlag": phase % 1.0, "look": look, "nacht": ep.get("nacht", {"nr": 1, "von": 100})}


WECHSEL = {"weit": "normal", "normal": "halbnah", "halbnah": "normal", "nah": "halbnah", "ganznah": "nah", "detail": "normal"}


def _autoschnitt(s, beats, woerter, dauer, faktor, ein):
    """Kein Bild laenger als etwa 2,6 s ohne Schnitt: dazwischen auf Satz- oder Wortanfang umschneiden."""
    lang = (2.3 if float(s.get("spannung", 1)) >= 2 else 2.8) * faktor
    cams = [b for b in beats if "kamera" in b]
    neu = []
    for i, b in enumerate(cams):
        ende = cams[i + 1]["t"] if i + 1 < len(cams) else dauer
        t, art, ziel = b["t"], b["kamera"], b.get("ziel")
        haupt = (s.get("figuren") or [{}])[0]
        haupt_id = haupt.get("id") or haupt.get("wer")
        while ende - t > lang * 1.45 and not b.get("halten"):
            wunsch = t + lang
            kand = [w[1] - 0.04 for k, w in enumerate(woerter) if t + lang * 0.6 < w[1] < min(ende - 0.9, t + lang * 1.5)]
            satz = [w[1] - 0.04 for k, w in enumerate(woerter) if k and woerter[k - 1][0][-1:] in ".!?," and t + lang * 0.6 < w[1] < min(ende - 0.9, t + lang * 1.5)]
            tt = min(satz or kand or [wunsch], key=lambda q: abs(q - wunsch))
            if ende - tt < 0.8:
                break
            if any(a - 0.1 < tt < e + 0.1 for a, e in ein):
                t = tt
                continue
            art = WECHSEL.get(art, "normal")
            n = {"t": tt, "kamera": art, "_auto": True}
            if art in ("halbnah", "nah") and haupt_id and haupt_id != "menge":
                n["ziel"] = haupt_id
            elif art == "detail" and ziel:
                n["ziel"] = ziel
            neu.append(n)
            t = tt
    out = beats + neu
    out.sort(key=lambda b: b["t"])
    return out


def lade(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
