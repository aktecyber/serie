"""Musik, Raumton und Effekte: komplett selbst erzeugt (keine fremden Dateien). Stereo, 44.1 kHz.

Musik: d-Moll, 84 Schlaege/min. Ebenen nach Spannung (0..3) der Szene:
0 Flaeche + Spieluhr | 1 dazu Puls und Uhrticken | 2 dazu Bassfigur | 3 dazu Streicher-Cluster und tiefes Droehnen"""
import json
import re
import subprocess
import zlib
from functools import lru_cache

import numpy as np

SR = 44100
BPM = 84.0
BEAT = 60 / BPM


def _t(d):
    return np.arange(int(SR * d)) / SR


def _filt(a, art, f, n=2):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(n, f, art, fs=SR, output="sos"), a, axis=0).astype(np.float32)


def _rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


@lru_cache(maxsize=4)
def _hall(d=2.4, hell=3800):
    r = _rng("hall")
    t = _t(d)
    ir = r.standard_normal((len(t), 2)) * np.exp(-t * 6.9 / d)[:, None]
    ir = _filt(ir.astype(np.float32), "lowpass", hell)
    ir = _filt(ir, "highpass", 160)
    ir[:int(0.012 * SR)] = 0
    return ir / np.sqrt((ir ** 2).sum(0)).max()


def hall(st, d=2.4, hell=3800):
    from scipy.signal import oaconvolve
    ir = _hall(d, hell)
    return np.stack([oaconvolve(st[:, i], ir[:, i])[:len(st)] for i in (0, 1)], 1).astype(np.float32)


def _saw(f, t, n=14):
    x = np.zeros_like(t)
    for k in range(1, n + 1):
        if f * k > 9000:
            break
        x += np.sin(2 * np.pi * f * k * t) / k
    return x * 0.6


def _env(t, an, ab):
    return np.minimum(1, t / max(an, 1e-4)) * np.exp(-np.maximum(0, t - an) * ab)


# ---- Effekte ----
def _hit(f0, f1, ab, d, rausch=0.0, name="x"):
    t = _t(d)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * ab)
    if rausch:
        x += _rng(name).standard_normal(len(t)) * np.exp(-t * ab * 5) * rausch
    return x


def _klang(name):
    r = _rng(name)
    if name == "schritt":
        t = _t(0.22)
        x = _hit(150, 70, 26, 0.22, 0.25, name) + _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (900, 3200)) * np.exp(-t * 60) * 0.7
        return x * 0.6, 0.25
    if name == "schritte":
        x = np.zeros(int(SR * 2.0))
        for k in range(4):
            s, _ = _klang("schritt")
            i = int(k * 0.46 * SR)
            x[i:i + len(s)] += s * (0.85 + 0.15 * (k % 2))
        return x, 0.25
    if name == "rennen":
        x = np.zeros(int(SR * 1.9))
        for k in range(8):
            s, _ = _klang("schritt")
            i = int(k * 0.21 * SR)
            x[i:i + len(s)] += s
        return x, 0.3
    if name == "tuer_zu":
        t = _t(1.7)
        x = _hit(120, 42, 5.5, 1.7, 0.9, name)
        for f, a, g in ((211, 6, .30), (347, 8, .22), (523, 10, .14), (811, 13, .10)):
            x += np.sin(2 * np.pi * f * t) * np.exp(-t * a) * g
        return x * 0.95, 0.5
    if name == "knarren":
        t = _t(1.3)
        f = 130 + 90 * t + 30 * np.sin(2 * np.pi * 2.2 * t)
        g = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.86).astype(np.float32)
        x = _filt(g * r.uniform(0.5, 1, len(t)).astype(np.float32), "bandpass", (500, 2600)) * np.sin(np.pi * t / 1.3) ** 0.6
        return x * 1.3, 0.4
    if name == "funk_an":
        t = _t(0.42)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (900, 5200))
        x = n * (np.exp(-t * 7) * 0.8) + np.sin(2 * np.pi * 1450 * t) * (t < 0.07) * 0.35
        return x, 0.08
    if name == "rauschen":
        t = _t(1.3)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (700, 6000))
        g = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 11 * t) * np.sin(2 * np.pi * 3.1 * t))
        return n * g * np.minimum(1, t * 30) * np.minimum(1, (1.3 - t) * 6) * 0.8, 0.1
    if name == "tropfen":
        t = _t(0.35)
        f = 1500 * np.exp(-t * 7) + 620
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(t, 0.002, 17) * 0.55, 0.9
    if name == "klopfen":
        x = np.zeros(int(SR * 2.1))
        for k in range(3):
            t = _t(0.7)
            h = _hit(170, 88, 15, 0.7, 0.35, name)
            for f, a, g in ((292, 11, .55), (468, 14, .38), (731, 18, .24), (1180, 24, .14)):
                h += np.sin(2 * np.pi * f * t) * np.exp(-t * a) * g
            i = int(k * 0.52 * SR)
            x[i:i + len(h)] += h * (0.7 + 0.15 * k)
        return x * 0.72, 0.75
    if name == "papier":
        t = _t(0.45)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (2200, 9000))
        g = np.abs(np.interp(t, np.linspace(0, .45, 16), r.uniform(0.05, 1, 16)))
        return n * g * np.sin(np.pi * t / 0.45) * 0.7, 0.05
    if name == "stempel":
        return _hit(230, 62, 11, 0.6, 0.8, name) * 0.95, 0.2
    if name == "wisch":
        t = _t(0.42)
        n = r.standard_normal(len(t)).astype(np.float32)
        x = sum(_filt(n, "bandpass", (f, f * 2.1)) * np.exp(-((t - c) / 0.07) ** 2) for f, c in ((400, .10), (1000, .18), (2300, .25)))
        return x * 0.9, 0.12
    if name == "pop":
        t = _t(0.13)
        return np.sin(2 * np.pi * (520 + 900 * t / .13) * t) * np.exp(-t * 26) * 0.6, 0.05
    if name == "tick":
        t = _t(0.06)
        return (np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 130) + r.standard_normal(len(t)) * np.exp(-t * 300) * 0.4) * 0.5, 0.15
    if name == "ping":
        t = _t(0.9)
        return (np.sin(2 * np.pi * 1175 * t) + 0.5 * np.sin(2 * np.pi * 1760 * t)) * _env(t, 0.003, 7) * 0.4, 0.3
    if name == "geld":
        x = np.zeros(int(SR * 1.2))
        for k, f in enumerate((1568, 2093, 2637, 3136)):
            t = _t(0.7)
            i = int(k * 0.07 * SR)
            x[i:i + len(t)] += (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 9) * 0.26
        return x, 0.25
    if name == "zurueck":                       # Zurueckspulen
        t = _t(0.95)
        f = 260 + 1500 * (t / .95) ** 1.5 + 130 * np.sin(2 * np.pi * 27 * t)
        x = _filt(_saw(1, np.cumsum(f) / SR, 6).astype(np.float32), "bandpass", (300, 4200)) * 0.55
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (1500, 7000)) * 0.3
        return (x + n) * np.minimum(1, t * 20) * np.minimum(1, (.95 - t) * 14), 0.1
    if name == "schlag":                        # grosser Treffer
        t = _t(2.4)
        x = np.sin(2 * np.pi * np.cumsum(36 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.3)
        return np.tanh(x * 1.7) * 0.9 + _filt(r.standard_normal(len(t)).astype(np.float32), "lowpass", 900) * np.exp(-t * 16) * 0.8, 0.45
    if name == "schreck":                       # Streicher-Cluster + Treffer
        t = _t(1.9)
        x = sum(_saw(f * (1 + 0.004 * np.sin(2 * np.pi * (5 + i) * t + i).mean()), t + 0.0004 * np.sin(2 * np.pi * (6 + i * .7) * t), 9) for i, f in enumerate((587, 622, 659, 880, 932, 1245)))
        x = _filt(x.astype(np.float32), "highpass", 420) * np.minimum(1, t * 90) * np.exp(-t * 2.1) * 0.24
        s, _ = _klang("schlag")
        x[:len(x)] += s[:len(x)] * 0.7
        return x, 0.5
    if name == "aufbau":                        # Anstieg 1.6 s
        t = _t(1.6)
        u = t / 1.6
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (500, 5000)) * u ** 3 * 0.8
        x = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * u ** 2)) / SR) for f in (146.8, 155.6, 220)) * u ** 2.4 * 0.24
        return (n + x) * np.minimum(1, (1.6 - t) * 60), 0.3
    if name == "licht_aus":
        t = _t(1.1)
        x = np.sin(2 * np.pi * np.cumsum(420 * np.exp(-t * 4) + 40) / SR) * np.exp(-t * 3.2) * 0.55
        k = _hit(1200, 300, 60, 0.1, 1.0, name) * 0.8
        x[:len(k)] += k
        return x, 0.3
    if name == "klick":
        x = np.zeros(int(SR * 0.16))
        for k in (0, 0.07):
            t = _t(0.05)
            i = int(k * SR)
            x[i:i + len(t)] += (np.sin(2 * np.pi * 1900 * t) + r.standard_normal(len(t)) * .6) * np.exp(-t * 150) * 0.6
        return x, 0.12
    if name == "psst":
        t = _t(0.85)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (2800, 8500))
        return n * np.minimum(1, t * 14) * np.minimum(1, (0.85 - t) * 5) * 0.75, 0.55
    if name == "atem":
        t = _t(1.5)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (350, 1900))
        return n * (np.exp(-((t - .4) / .2) ** 2) + 0.8 * np.exp(-((t - 1.05) / .24) ** 2)) * 0.6, 0.2
    if name == "kratzen":
        t = _t(1.4)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (1600, 6800))
        g = np.maximum(0, np.sin(2 * np.pi * 2.6 * t)) ** 1.5 * (0.6 + 0.4 * np.sin(2 * np.pi * 61 * t))
        return n * g * 0.95, 0.5
    if name == "herz":
        x = np.zeros(int(SR * 0.62))
        for off, a in ((0, 1.0), (0.19, 0.72)):
            h = _hit(92, 44, 17, 0.36)
            i = int(off * SR)
            x[i:i + len(h)] += h * a
        return x * 0.95, 0.05
    if name == "wasser":
        t = _t(1.4)
        n = _filt(r.standard_normal(len(t)).astype(np.float32), "bandpass", (350, 2400))
        return n * np.exp(-t * 3) * np.minimum(1, t * 40) * (1 + .5 * np.sin(2 * np.pi * 9 * t)) * 0.9, 0.5
    if name == "summen":
        t = _t(1.6)
        x = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((100, .5), (200, .3), (300, .2), (600, .08)))
        return x * (np.sin(2 * np.pi * 7 * t) * np.sin(2 * np.pi * 2.3 * t) > -0.3) * np.minimum(1, t * 20) * np.minimum(1, (1.6 - t) * 8) * 0.5, 0.15
    raise KeyError(name)


EFFEKTE = ("schritt schritte rennen tuer_zu knarren funk_an rauschen tropfen klopfen papier stempel wisch pop tick ping geld zurueck "
           "schlag schreck aufbau licht_aus klick psst atem kratzen herz wasser summen").split()


@lru_cache(maxsize=64)
def effekt(name):
    x, h = _klang(name)
    return np.asarray(x, np.float32), h


def _lege(ziel, x, t0, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(ziel) - i)
    if n <= 0:
        return
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    ziel[i:i + n, 0] += x[:n] * g * l
    ziel[i:i + n, 1] += x[:n] * g * r


# ---- Musik ----
AKKORDE = [(146.8, 174.6, 220.0, 329.6), (116.5, 174.6, 233.1, 293.7), (98.0, 146.8, 233.1, 293.7), (110.0, 164.8, 220.0, 277.2)]
MELODIE = [(0, 587.3), (1.5, 698.5), (2.5, 659.3), (4, 440.0), (6, 554.4), (7.5, 587.3), (8, 466.2), (10, 587.3), (11.5, 523.3), (12, 440.0), (14, 415.3)]


def musik(total, kurve):
    """kurve: [(zeit, spannung)] stufig. -> Stereo"""
    n = int(SR * total)
    t = np.arange(n) / SR
    zz = np.array([k[0] for k in kurve] + [total + 1])
    ww = np.array([k[1] for k in kurve] + [kurve[-1][1]], float)
    sp = ww[np.clip(np.searchsorted(zz, t, "right") - 1, 0, len(ww) - 1)]
    k = int(SR * 0.7)
    c = np.cumsum(np.concatenate([np.full(k, sp[0]), sp]))
    sp = ((c[k:] - c[:-k]) / k).astype(np.float32)                       # weicher Uebergang
    e = [np.clip(sp - i + 1, 0, 1) for i in range(4)]                     # Ebenen
    out = np.zeros((n, 2), np.float32)
    nass = np.zeros((n, 2), np.float32)
    takt = 4 * BEAT
    # Flaeche
    for b in range(int(total / takt) + 1):
        ak = AKKORDE[(b // 2) % 4]
        d = takt + 1.2
        tt = _t(d)
        h = np.minimum(1, tt / 1.0) * np.minimum(1, (d - tt) / 1.2)
        for i, f in enumerate(ak):
            x = (_saw(f * 0.9985, tt, 7) + _saw(f * 1.0021, tt, 7)) * h * 0.05
            _lege(nass, _filt(x.astype(np.float32), "lowpass", 900), b * takt, 0.8, (-0.5, 0.4, -0.2, 0.6)[i])
    nass *= (0.75 + 0.25 * e[1])[:, None]
    # Spieluhr (leise Szenen)
    uhr = np.zeros((n, 2), np.float32)
    for b in range(0, int(total / BEAT) + 1, 16):
        for off, f in MELODIE:
            tt = _t(1.6)
            x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 9)) * np.exp(-tt * 3.6) * 0.075
            _lege(uhr, x, (b + off) * BEAT, 1.0, 0.35 * np.sin(off * 2))
    nass += uhr * np.clip(1.25 - 0.55 * sp, 0, 1)[:, None]
    # Puls (Achtel) + Ticken
    puls = np.zeros((n, 2), np.float32)
    tick, _ = effekt("tick")
    for i in range(int(total / (BEAT / 2)) + 1):
        ak = AKKORDE[(int(i * BEAT / 2 / takt) // 2) % 4]
        tt = _t(0.24)
        x = _filt(_saw(ak[0] / 2, tt, 10).astype(np.float32), "lowpass", 420) * np.exp(-tt * 13) * (0.42 if i % 2 == 0 else 0.28)
        _lege(puls, x, i * BEAT / 2)
        if i % 2 == 0:
            _lege(puls, tick, i * BEAT / 2, 0.10 if i % 4 else 0.15, 0.4 if i % 4 else -0.4)
    out += puls * e[1][:, None] * 0.9
    # Bassfigur
    bass = np.zeros((n, 2), np.float32)
    for i in range(int(total / BEAT) + 1):
        ak = AKKORDE[(int(i * BEAT / takt) // 2) % 4]
        if i % 4 in (0, 3):
            tt = _t(0.7)
            x = np.tanh(np.sin(2 * np.pi * np.cumsum(ak[0] / 4 * (1 + 0.6 * np.exp(-tt * 30))) / SR) * 1.8) * np.exp(-tt * 5) * 0.42
            _lege(bass, x, i * BEAT + (BEAT / 2 if i % 4 == 3 else 0))
    out += bass * e[2][:, None]
    # Cluster + Droehnen
    cl = np.zeros(n)
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 9.5 * t)
    for f in (440, 466.2, 622.3, 659.3):
        cl += _saw(f, t + 0.0006 * np.sin(2 * np.pi * 5.1 * t + f), 5)
    nass += _filt((cl * trem * 0.030).astype(np.float32), "bandpass", (500, 3200))[:, None] * (e[3] ** 1.5)[:, None]
    dr = np.sin(2 * np.pi * 36.7 * t) * 0.22 + np.sin(2 * np.pi * 73.6 * t + np.sin(2 * np.pi * .23 * t)) * 0.10
    out += (dr * (0.35 * e[1] + 0.65 * e[3])).astype(np.float32)[:, None]
    return out * 0.8 + nass * 0.35 + hall(nass) * 0.75


def raumton(total, seed=5):
    r = np.random.default_rng(seed)
    n = int(SR * total)
    x = np.zeros((n, 2), np.float32)
    ras = _filt(r.standard_normal((n, 2)).astype(np.float32), "lowpass", 340) * 0.05
    x += ras
    tr, _ = effekt("tropfen")
    z = 1.8
    while z < total:
        _lege(x, tr, z, r.uniform(0.05, 0.13), r.uniform(-0.8, 0.8))
        z += r.uniform(2.6, 6.0)
    return x


def mische(total, stimmen, effekte, kurve, herz, stille=(), stell=None):
    """stimmen [(t, audio, sprecher)], effekte [(t, name, laut, pan)], herz [t...], stille [(von, bis)] Musikpause. -> Stereo"""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    st = {"musik": 1.0, "raumton": 1.0, "effekte": 1.0, "bass": 1.0} | (stell or {})
    n = int(SR * total)
    sprache = np.zeros((n, 2), np.float32)
    hv = np.zeros((n, 2), np.float32)
    for t0, a, wer in stimmen:
        _lege(sprache, a, t0, {"brandt": 1.0, "rohr4": 1.0}.get(wer, 1.0), {"brandt": 0.12, "rohr4": -0.15}.get(wer, 0.0))
        _lege(hv, a, t0, 0.55 if wer == "rohr4" else 0.06)
    mus = musik(total, kurve)
    raum = raumton(total)
    fx, fxh = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    for t0, name, g, pan in effekte:
        x, h = effekt(name)
        g = g * (st["bass"] if name in ("schlag", "herz") else 1.0)
        _lege(fx, x, t0, g, pan)
        _lege(fxh, x, t0, g * h, pan)
    hz, _ = effekt("herz")
    for t0, g in herz:
        _lege(fx, hz, t0, g * st["bass"])
    # Musik weicht der Stimme
    env = uniform_filter1d(maximum_filter1d(np.abs(sprache[:, 0]), 2600)[::4], 2200)
    env = np.interp(np.arange(n), np.arange(len(env)) * 4, env)
    duck = 1 - 0.58 * np.clip(env / 0.22, 0, 1)
    pause = np.ones(n, np.float32)
    for a, b in stille:
        t = np.arange(n) / SR
        pause = np.minimum(pause, np.clip(np.maximum((a - t) / 0.12, (t - b) / 0.5), 0.0, 1))
    m = (sprache * 1.0 + hall(hv + fxh * st["effekte"] * 0.6) * 0.62 + fx * 0.60 * st["effekte"]
         + mus * (0.62 * st["musik"] * duck * pause)[:, None] + raum * st["raumton"])
    m = np.tanh(m * 0.95 / max(1.0, np.percentile(np.abs(m), 99.97)))
    return m.astype(np.float32)


def schreibe(path, data):
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(data, -1, 1) * 32767).astype("<i2").tobytes())


def normalisiere(ein, aus, ziel=-14.0, tp=-3.0):
    """Zwei-Pass-Lautheit (EBU R128)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(ein), "-af", f"loudnorm=I={ziel}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return False
    d = json.loads(m.group(0))
    gain = ziel - float(d["input_i"])
    af = f"volume={gain:.2f}dB,alimiter=limit={10 ** (tp / 20):.3f}:level=disabled:attack=4:release=60"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ein), "-af", af, "-ar", str(SR), "-ac", "2", str(aus)], capture_output=True)
    return r.returncode == 0
