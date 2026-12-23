"""Folgen-JSON -> Video (1080x1920, 30 fps). Szenen werden parallel gerendert und dann verbunden."""
import math
import os
import random
import subprocess
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np

from . import dinge, figuren, hud, orte, regie
from . import look as LOOK
from . import ton as TON
from .draw import FLOOR, OH, OW, PH, PW, ellipse, flaeche, linie, rect, wx
from .licht import Q, Licht

FPS = regie.FPS


def _baue_figuren(specs):
    figs, gruppen = [], {}
    for sp in specs or []:
        if sp["wer"] == "menge":
            n, b, x = int(sp.get("n", 7)), float(sp.get("breite", 1.1)), float(sp.get("x", 0.5))
            gid = sp.get("id", "menge")
            ids = []
            for i in range(n):
                hinten = i % 2
                f = figuren.Figur({"wer": "kind" if (n >= 6 and i == n - 2) else "dorf", "nr": i + int(sp.get("start", 0)), "id": f"{gid}{i}", "x": x + b * ((i + 0.5) / n - 0.5),
                                   "tiefe": float(sp.get("tiefe", -20)) - 46 * hinten, "groesse": (0.60 if (n >= 6 and i == n - 2) else 0.94 - 0.06 * hinten),
                                   "pose": sp.get("pose", "steht"), "mimik": sp.get("mimik", "leer"), "blick": sp.get("blick", "kamera"), "sichtbar": sp.get("sichtbar", True)})
                figs.append(f)
                ids.append(f)
                gruppen[f.id] = [f]
            gruppen[gid] = ids
        else:
            f = figuren.Figur(sp)
            figs.append(f)
            gruppen[f.id] = [f]
    return figs, gruppen


class Kamera:
    def __init__(self):
        self.z, self.cx, self.cy = 1.0, PW / 2, PH / 2
        self.t0, self.art, self.ziel, self.glatt, self.alt = 0.0, "normal", None, False, None
        self.fx = None

    def setze(self, b, t):
        self.alt = (self.z, self.cx, self.cy)
        self.t0, self.art, self.ziel = t, b["kamera"], b.get("ziel")
        self.glatt = bool(b.get("gleiten"))
        self.rein = float(b.get("fahrt", 1.0))
        self.fx = None

    def rechne(self, t, dt, punkt, ruck, mitte_x):
        """punkt = (x, y) des Ziels in Weltkoordinaten oder None"""
        u = t - self.t0
        z = regie.KAMERAS.get(self.art, 1.0) * (1 + 0.022 * self.rein * min(u, 4))
        if punkt:
            px, py = punkt
            self.fx = px if self.fx is None else self.fx + (px - self.fx) * min(1, dt * 5)
            cx = self.fx
            if self.art in ("normal", "weit"):
                cx = PW / 2 + (self.fx - PW / 2) * 0.35
                cy = PH / 2
            else:
                cy = py + (OH / 2 - (900 if self.art != "halbnah" else 800)) / z
        else:
            cx, cy = PW / 2 + (mitte_x - PW / 2) * 0.25, PH / 2
        if self.glatt and u < 0.7 and self.alt:
            k = hud.ease(u / 0.7)
            z = self.alt[0] * (1 - k) + z * k
            cx = self.alt[1] * (1 - k) + cx * k
            cy = self.alt[2] * (1 - k) + cy * k
        elif u < 0.4 and not self.glatt:
            z *= 1 + ruck * math.exp(-u / 0.07)
        cx += 5 * math.sin(t * 0.9) + 2.5 * math.sin(t * 2.3)
        cy += 4 * math.sin(t * 1.1 + 1)
        z = max(z, 0.862)
        hw, hh = OW / 2 / z, OH / 2 / z
        self.z, self.cx, self.cy = z, min(max(cx, hw), PW - hw), min(max(cy, hh), PH - hh)
        return self.z, self.cx, self.cy


def bilder_szene(p, plan, nur=None):
    """Generator: BGRX-Bild je Frame. nur = Menge von Bildnummern (Standbilder): andere werden nur weitergerechnet."""
    s, look = p["s"], plan["look"]
    ort = orte.REGISTRY[s["ort"]]()
    pbuf, ps, pc = flaeche(PW, PH)
    ort.malen(pc)
    ps.flush()
    figs, gruppen = _baue_figuren(s.get("figuren"))
    ro = figuren.Rohr4(*ort.rohr4) if ort.rohr4 else None
    if ro and s.get("rohr4"):
        ro.tu({"zustand": s["rohr4"]})
        ro.w.update(ro.z)
    dingel = []
    for i, r in enumerate(s.get("requisiten", [])):
        ax, ay = ort.anker.get(r.get("anker"), (wx(r.get("x", 0.5)), float(r.get("y", 1180))))
        dingel.append({"id": r.get("id", r["typ"]), "typ": r["typ"], "x": ax, "y": ay, "g": float(r.get("groesse", 1.4)), "w": float(r.get("winkel", 0)), "da": r.get("sichtbar", True)})
    licht = Licht()
    fr, frs, c = flaeche(OW, OH)
    kam = Kamera()
    rng = random.Random(zlib.crc32(s["id"].encode()))
    staub = [(rng.uniform(0, PW), rng.uniform(200, FLOOR), rng.uniform(2, 4.5), rng.uniform(0, 6.28), rng.uniform(8, 30)) for _ in range(46)]
    regen = [(rng.uniform(-60, OW), rng.uniform(0, OH), rng.uniform(.8, 1.3)) for _ in range(90)] if s.get("wetter") == "regen" else []
    nr = np.random.default_rng(3)
    nb = nr.random((34, 68)).astype(np.float32)
    nb = cv2.GaussianBlur(cv2.resize(np.hstack([nb, nb[:, :8]]), (OW // Q * 2 + 60, OH // Q), interpolation=cv2.INTER_CUBIC), (0, 0), 26)
    nb = np.clip((nb - nb.min()) / (nb.max() - nb.min()) * 1.15 - 0.22, 0, 1)
    dichte = look["nebel"] * float(s.get("nebel", 1.5 if ort.aussen else 0.7))
    nebel = (nb[:, :, None] * np.array([34, 27, 20], np.float32) * min(1.6, dichte)).astype(np.uint8)
    wahl = hud.Wahl(s["_wahl"]["frage"], s["_wahl"]["optionen"]) if s.get("_wahl") else None
    ut = None if wahl or not p["woerter"] or s.get("untertitel") is False else hud.Untertitel(p["woerter"], p["sprecher"], int(look["untertitel_groesse"]), int(look["untertitel_y"]))
    beats, bi = p["beats"], 0
    einb, einb_t0, einb_bis = None, 0.0, 0.0
    effekte, lz, lz_t = [], s.get("licht", "an"), -9.0
    n = int(round(p["dauer"] * FPS))
    g0 = int(round(p["t0"] * FPS))
    spr = p["sprecher"]
    warte = []                                   # zeitversetzte Aktionen (Menge)
    for i in range(n):
        t, dt = i / FPS, 1 / FPS
        while bi < len(beats) and beats[bi]["t"] <= t + 1e-6:
            b = beats[bi]
            bi += 1
            if "kamera" in b:
                kam.setze(b, t)
            if b.get("wer"):
                grp = gruppen.get(b["wer"], [])
                for k, f in enumerate(grp):
                    ver = 0.0 if len(grp) == 1 or b.get("gleichzeitig") else 0.05 * ((k * 5) % 7)
                    warte.append((t + ver, f, b))
                for d in dingel:
                    if d["id"] == b["wer"] and "sichtbar" in b:
                        d["da"] = b["sichtbar"]
            if "rohr4" in b and ro:
                ro.tu({"zustand": b["rohr4"]})
            if "einblendung" in b:
                if b["einblendung"]:
                    einb, einb_t0, einb_bis = dinge.baue(b["einblendung"]), t, b["bis"]
                else:
                    einb_bis = min(einb_bis, t)
            if "effekt" in b:
                effekte.append((b["effekt"], t, float(b.get("dauer", 0.6))))
            if "licht" in b:
                lz, lz_t = b["licht"], t
        for w in [w for w in warte if w[0] <= t + 1e-6]:
            w[1].tu(w[2])
        warte = [w for w in warte if w[0] > t + 1e-6]
        li = min(len(p["huelle"]) - 1, max(0, int((t - p["vor"]) * FPS)))
        laut = float(p["huelle"][li]) if p["vor"] <= t < p["vor"] + len(p["huelle"]) / FPS else 0.0
        for f in figs:
            f.spricht = f.id == spr or f.wer == spr
            f.schritt_dt(t, dt, laut)
        if ro:
            ro.schritt_dt(t, dt)
        punkt = None
        if kam.ziel in gruppen and gruppen[kam.ziel]:
            g = gruppen[kam.ziel]
            punkt = (sum(f.x for f in g) / len(g), g[len(g) // 2].kopf_welt()[1])
        elif kam.ziel in ort.anker:
            punkt = ort.anker[kam.ziel]
        else:
            for d in dingel:
                if d["id"] == kam.ziel:
                    punkt = (d["x"], d["y"])
        if punkt is None and kam.art in ("halbnah", "nah", "ganznah") and figs:
            punkt = figs[0].kopf_welt()
        mx = figs[0].x if len(figs) == 1 else PW / 2
        z, cx, cy = kam.rechne(t, dt, punkt, look["zoom_ruck"], mx)
        blitz = rot = 0.0
        glitch = False
        flack = 1.0
        for art, te, d in effekte:
            u = t - te
            if art == "wackeln" and u < 0.7:
                a = 30 * math.exp(-u * 6)
                cx += a * math.sin(u * 83)
                cy += a * math.cos(u * 71)
            elif art == "blitz" and u < 0.3:
                blitz = max(blitz, math.exp(-u * 14))
            elif art == "rot" and u < d + 0.3:
                rot = max(rot, 0.42 * min(1, (d + 0.3 - u) / 0.3) * (0.75 + 0.25 * math.sin(u * 12)))
            elif art == "glitch" and u < d:
                glitch = True
            elif art == "flackern" and u < d:
                flack = 0.25 if math.sin(u * 47) * math.sin(u * 19) > 0.05 else 1.0
        einb_da = einb is not None and t < einb_bis + 0.18
        if nur is not None and i not in nur:
            if wahl:
                for _, f, _ in wahl.opt:
                    f.schritt_dt(t, dt)
            continue
        hw, hh = OW / 2 / z, OH / 2 / z
        m = np.array([[z, 0, -z * (cx - hw)], [0, z, -z * (cy - hh)]], np.float32)
        cv2.warpAffine(pbuf, m, (OW, OH), dst=fr, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        frs.mark_dirty()

        def welt():
            c.save()
            c.translate(OW / 2, OH / 2)
            c.scale(z, z)
            c.translate(-cx, -cy)
        welt()
        ort.farbe(c, t)
        if ro:
            ro.zeichne(c, t, "farbe")
        reihe = sorted(figs, key=lambda f: f.y)
        for d in dingel:
            if d["da"]:
                c.save()
                c.translate(d["x"], d["y"])
                c.rotate(math.radians(d["w"]))
                c.scale(d["g"], d["g"])
                figuren._gegenstand(c, d["typ"], 0, 0, 0, t)
                c.restore()
        for f in reihe:
            figuren.zeichne(c, f, t, "farbe")
        if hasattr(ort, "davor"):
            ort.davor(c, t)
        for x, y, r, ph, v in staub:
            ellipse(c, (x + v * t) % PW, y + 24 * math.sin(t * 0.5 + ph), r, r, "#FFFFFF", 0.30 + 0.25 * math.sin(t * 1.4 + ph))
        c.restore()
        frs.flush()
        # Licht
        hell = look["helligkeit"] * flack
        amb = ort.ambient
        ls = []
        if lz == "aus":
            k = hud.ease((t - lz_t) / 0.12)
            amb = (amb[0], amb[1] * (1 - 0.62 * k))
            if k < 1:
                ls = [l[:-1] + (l[-1] * (1 - k),) for l in ort.licht(t)]
        elif lz == "rot":
            k = 0.62 + 0.38 * math.sin(t * 5.2)
            amb = ("#FF5A4A", 0.42 + 0.22 * k)
            ls = [("rund", PW / 2, 500, 1100, "#FF4A3A", 0.55 * k)]
        else:
            fl = 1.0
            if lz == "flackern":
                fl = 0.22 if math.sin(t * 31) * math.sin(t * 13.7) > 0.12 else 1.0
            ls = [l[:-1] + (l[-1] * fl,) for l in ort.licht(t)]
        for f in figs:
            ls += figuren.lichter(f)
        if ro and ro.w["augen"] > 0.1:
            ls.append(("rund", ro.x, ro.y, ro.r * 3.4, "#FFDF7A", 0.55 * ro.w["augen"] * (1 - ro.zu)))
        off = int((i + g0) * 0.5) % (OW // Q)
        licht.rechne(fr, ls, amb, (z, cx, cy), hell, nebel[:, off:off + OW // Q])
        frs.mark_dirty()
        welt()
        if lz != "aus":
            ort.glut(c, t)
        if ro:
            ro.zeichne(c, t, "glut")
        for f in reihe:
            figuren.zeichne(c, f, t, "glut")
        c.restore()
        for x, y, v in regen:
            yy = (y + t * 1900 * v) % (OH + 100) - 50
            linie(c, [(x + 30, yy - 74), (x, yy)], 3, "#BBD6FF", 0.34)
        if rot > 0:
            rect(c, 0, 0, OW, OH, "#FF1E1E", rot * 0.55)
        if blitz > 0:
            rect(c, 0, 0, OW, OH, "#FFFFFF", blitz * 0.85)
        if s.get("filter") == "kamera":
            hud.ueberwachung(c, t, s.get("filter_name", "KAMERA 04"))
        ueb = s.get("uebergang")
        if ueb == "schwarz" and t < 0.35:
            rect(c, 0, 0, OW, OH, "#000000", 1 - hud.ease(t / 0.35))
        if einb_da:
            einb.zeichne(c, t - einb_t0, laut, max(0.0, (t - einb_bis) / 0.18))
        frs.flush()
        if ueb == "wisch" and t < 0.16:
            k = int(180 * (1 - t / 0.16)) | 1
            fr[:] = cv2.blur(np.roll(fr, int(k * 2.2), axis=1), (k, 1))
        if glitch or (ueb == "zurueck" and t < 0.5) or s.get("filter") == "zurueck":
            r2 = random.Random(i * 7 + 1)
            for _ in range(9):
                y0 = r2.randint(0, OH - 60)
                h = r2.randint(14, 130)
                fr[y0:y0 + h] = np.roll(fr[y0:y0 + h], r2.randint(-90, 90), axis=1)
            fr[:, 12:, 2] = fr[:, :-12, 2].copy()
        frs.mark_dirty()
        # Anzeigen
        g = g0 + i
        if wahl:
            wahl.zeichne(c, t, dt, s["_ta"], s["_tb"])
        elif not s.get("ohne_anzeige"):
            hud.anzeige(c, t, plan["uhr"][g], plan["puls"][g], plan["schlag"][g])
        hud.kopfzeile(c, plan["nacht"]["nr"], plan["nacht"].get("von", 100))
        if ut:
            ut.zeichne(c, t)
        frs.flush()
        yield i, fr


def _ffmpeg(aus):
    return ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "7M", "-bufsize", "14M", "-g", "60", str(aus)]


def _render_szene(arg):
    p, plan, aus, grenze = arg
    cv2.setNumThreads(1)
    proc = subprocess.Popen(_ffmpeg(aus), stdin=subprocess.PIPE)
    k = 0
    for i, fr in bilder_szene(p, plan):
        if grenze is not None and p["t0"] + i / FPS >= grenze:
            break
        proc.stdin.write(fr.tobytes())
        k += 1
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg-Fehler in Szene {p['s']['id']}")
    return k


def render_episode(ep_path, out_mp4, voice=True, limit_seconds=None, workdir=None, log=print, kerne=None):
    ep = regie.lade(ep_path)
    plan = regie.plane(ep, stimme=voice)
    work = Path(workdir or tempfile.mkdtemp(prefix="nacht_"))
    work.mkdir(parents=True, exist_ok=True)
    total = min(plan["total"], float(limit_seconds)) if limit_seconds else plan["total"]
    auftraege = [(p, {k: v for k, v in plan.items() if k not in ("szenen", "stimmen")}, work / f"s{i:03d}.mp4", total) for i, p in enumerate(plan["szenen"]) if p["t0"] < total - 1e-6]
    kerne = kerne or os.cpu_count() or 1
    if kerne > 1 and len(auftraege) > 1:
        with ProcessPoolExecutor(kerne) as ex:
            tasks = {ex.submit(_render_szene, a): a for a in sorted(auftraege, key=lambda a: -a[0]["dauer"])}
            audio = _ton(plan, work)
            frames = sum(f.result() for f in tasks)
    else:
        audio = _ton(plan, work)
        frames = sum(_render_szene(a) for a in auftraege)
    lst = work / "liste.txt"
    lst.write_text("".join(f"file '{a[2]}'\n" for a in auftraege))
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-t", f"{frames / FPS:.3f}", "-movflags", "+faststart", str(out_mp4)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg (Verbinden): " + r.stderr[-300:])
    hat = bool(plan["stimmen"])
    if voice and not hat:
        log("Hinweis: keine Sprachausgabe verfuegbar, Video ohne Stimme.")
    log(f"Fertig: {out_mp4} ({frames} Bilder, {frames / FPS:.1f} s, Stimme: {'ja' if hat else 'nein'})")
    return {"frames": frames, "seconds": frames / FPS, "voice": hat}


def _ton(plan, work):
    m = TON.mische(plan["total"], plan["stimmen"], plan["sfx"], plan["kurve"], plan["herz"], plan["stille"], LOOK.ton())
    a, b = work / "mix.wav", work / "mix_norm.wav"
    TON.schreibe(a, m)
    return b if TON.normalisiere(a, b) else a


def standbilder(ep_path, zeiten=None, anzahl=18, stimme=False):
    """Bilder zu Zeitpunkten (s), ohne das ganze Video zu rendern. -> [(zeit, BGR)]"""
    plan = regie.plane(regie.lade(ep_path), stimme=stimme)
    if zeiten is None:
        zeiten = [plan["total"] * (k + 0.5) / anzahl for k in range(anzahl)]
    out = []
    for p in plan["szenen"]:
        nr = {int((z - p["t0"]) * FPS): z for z in zeiten if p["t0"] <= z < p["t0"] + p["dauer"]}
        if nr:
            for i, fr in bilder_szene(p, plan, set(nr)):
                out.append((nr[i], fr[:, :, :3].copy()))
    return sorted(out, key=lambda x: x[0])
