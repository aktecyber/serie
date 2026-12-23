"""Sprachausgabe mit Wortzeiten.

erzaehler / mika : Kokoro-Deutsch (Thorsten-Feintuning, Apache-2.0, Datensatz CC0), Wortzeiten exakt aus dem Modell
brandt           : Piper "kerstin" (Datensatz CC0) mit Funkklang
rohr4            : dieselbe Stimme wie Frau Brandt, tiefer, verstimmt, mit Fluestern (LPC-Rauschen) unterlegt
Rueckfall, wenn Kokoro fehlt: Piper thorsten. Zwischenspeicher: ~/.cache/nachtschicht
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
CACHE = Path(os.environ.get("NACHT_CACHE", Path.home() / ".cache" / "nachtschicht"))
TEMPO = {"ruhig": 0.98, "normal": 1.10, "schnell": 1.22}
PAUSE = {"satz": 0.17, "komma": 0.0, "strich": 0.55}
VERSION = "4"
_K = {}


def _saetze(text):
    """[(Satz, Pause danach)]. '|' = Spannungspause."""
    out = []
    for teil in re.split(r"(\|)", text):
        if teil == "|":
            if out:
                out[-1][1] = PAUSE["strich"]
            continue
        for s in re.split(r"(?<=[.!?…])\s+", teil.strip()):
            if s.strip():
                out.append([s.strip(), PAUSE["satz"]])
    return out


def _kokoro():
    if "pipe" not in _K:
        import torch
        from huggingface_hub import hf_hub_download
        from kokoro import KModel, KPipeline
        repo = "Thorsten-Voice/Kokoro"
        ep = os.environ.get("KOKORO_EPOCH", "")
        wf = f"model_{ep}.pth" if ep else "model.pth"
        vf = f"voices/thorsten_{ep}.pt" if ep else "voices/thorsten.pt"
        model = KModel(repo_id="hexgrad/Kokoro-82M", config=hf_hub_download(repo, "config.json"),
                       model=hf_hub_download(repo, wf)).eval()
        pipe = KPipeline(lang_code="d", repo_id="hexgrad/Kokoro-82M", model=model)
        g2p = pipe.g2p
        pipe.g2p = lambda t: (lambda r: (r[0].replace("\u028f", "y"), r[1]))(g2p(t))
        _K["pipe"], _K["voice"] = pipe, torch.load(hf_hub_download(repo, vf), map_location="cpu", weights_only=True)
    return _K["pipe"], _K["voice"]


def _verteile(woerter, t0, t1):
    g = [len(re.sub(r"\W", "", w)) + 2 for w in woerter]
    s, t, out = float(sum(g)) or 1, t0, []
    for w, x in zip(woerter, g):
        d = (t1 - t0) * x / s
        out.append([w, t, t + d])
        t += d
    return out


def _kokoro_satz(satz, tempo):
    """Satz -> (Audio 24 kHz, Wortzeiten in s)."""
    pipe, voice = _kokoro()
    audio, zeiten, off = [], [], 0.0
    rest = satz.split()
    for r in pipe(satz, voice=voice, speed=tempo):
        a = r.audio.numpy()
        n_w = len(r.graphemes.split())
        w, rest = rest[:n_w], rest[n_w:]
        d = r.output.pred_dur.numpy() * 600 / 24000.0
        ph = r.phonemes
        t = float(d[0])
        teile, start = [], None
        for ch, dd in zip(ph, d[1:]):
            if ch == " ":
                if start is not None:
                    teile.append((start, t))
                    start = None
            elif start is None:
                start = t
            t += float(dd)
        if start is not None:
            teile.append((start, t))
        if len(teile) == len(w):
            zeiten += [[x, off + p, off + q] for x, (p, q) in zip(w, teile)]
        else:
            zeiten += _verteile(w, off + float(d[0]), off + len(a) / 24000 - 0.12)
        audio.append(a)
        off += len(a) / 24000
    a = np.concatenate(audio).astype(np.float32)
    if len(zeiten) != len(satz.split()):
        zeiten = _verteile(satz.split(), 0.05, len(a) / 24000 - 0.1)
    return a, 24000, zeiten


def _piper_modell(name):
    if name == "kerstin":
        from huggingface_hub import hf_hub_download
        b = "de/de_DE/kerstin/low/de_DE-kerstin-low.onnx"
        hf_hub_download("rhasspy/piper-voices", b + ".json")
        return hf_hub_download("rhasspy/piper-voices", b)
    from huggingface_hub import hf_hub_download
    b = "de/de_DE/thorsten/high/de_DE-thorsten-high.onnx"
    hf_hub_download("rhasspy/piper-voices", b + ".json")
    return hf_hub_download("rhasspy/piper-voices", b)


def _piper_satz(satz, name, langsam):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "a.wav"
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "piper", "-m", _piper_modell(name), "-f", str(out), "--length-scale", str(langsam)],
                           input=satz.encode("utf-8"), capture_output=True, timeout=300)
        if r.returncode != 0 or not out.exists():
            raise RuntimeError("Piper: " + r.stderr.decode()[-200:])
        with wave.open(str(out), "rb") as w:
            sr = w.getframerate()
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    i = np.flatnonzero(np.abs(a) > 0.012)
    t0, t1 = (i[0] / sr, i[-1] / sr) if len(i) else (0, len(a) / sr)
    return a, sr, _verteile(satz.split(), t0, t1)


def _stutze(a, sr, zeiten, vor=0.03, nach=0.07):
    """Stille am Rand weg, Zeiten mitverschieben."""
    env = np.abs(a)
    i = np.flatnonzero(env > max(0.008, env.max() * 0.02))
    if not len(i):
        return a, zeiten
    s, e = max(0, i[0] - int(vor * sr)), min(len(a), i[-1] + int(nach * sr))
    d = s / sr
    return a[s:e], [[w, max(0, p - d), max(0.02, q - d)] for w, p, q in zeiten]


# ---- Klang ----
def _filt(a, art, f, n=4):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(n, f, art, fs=SR, output="sos"), a).astype(np.float32)


def _resample(a, sr, ziel=SR):
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(int(sr), ziel)
    return resample_poly(a, ziel // g, int(sr) // g).astype(np.float32)


def _komp(a, schwelle=0.16, ratio=3.0):
    """Einfacher Kompressor (Huellkurve 8 ms)."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    env = uniform_filter1d(maximum_filter1d(np.abs(a), 350), 700) + 1e-5
    g = np.where(env > schwelle, (schwelle + (env - schwelle) / ratio) / env, 1.0)
    return (a * g).astype(np.float32)


def _warm(a):
    """Erzaehler: Nahbesprechung (Tiefen), Praesenz, dezente Zischlaut-Daempfung."""
    a = _filt(a, "highpass", 68, 2)
    a = a + 0.40 * _filt(a, "lowpass", 190, 2) + 0.20 * _filt(a, "bandpass", (2400, 4800), 2) - 0.18 * _filt(a, "bandpass", (6300, 9500), 2)
    a = _komp(a / (np.abs(a).max() + 1e-6) * 0.8)
    return a / (np.abs(a).max() + 1e-6) * 0.86


def _funk(a, seed=1):
    """Funkklang, per Spracherkennung auf Verstaendlichkeit geprueft: Band nicht enger und Verzerrung nicht staerker machen."""
    rng = np.random.default_rng(seed)
    a = a / (np.abs(a).max() + 1e-6)
    a = a + 0.5 * _filt(a, "bandpass", (1800, 4200), 2)
    a = np.tanh(_filt(a, "bandpass", (220, 4600), 2) * 1.4)
    a /= np.abs(a).max() + 1e-6
    n = _filt(rng.standard_normal(len(a)).astype(np.float32), "bandpass", (700, 5200), 2)
    return _komp(a * 0.8 + n * 0.012)


def _fluestern(a, ordnung=36):
    """Stimme -> Fluestern: Klangfarbe per LPC, Anregung durch Rauschen."""
    from scipy.linalg import solve_toeplitz
    from scipy.signal import lfilter
    n, h = 1764, 441
    rng = np.random.default_rng(4)
    fen = np.hanning(n).astype(np.float32)
    out = np.zeros(len(a) + n, np.float32)
    pre = np.append(a[0], a[1:] - 0.94 * a[:-1])
    for i in range(0, len(a) - n, h):
        s = pre[i:i + n] * fen
        r = np.correlate(s, s, "full")[n - 1:n + ordnung]
        if r[0] < 1e-6:
            continue
        r[0] *= 1.001
        k = solve_toeplitz(r[:-1], r[1:])
        e = np.sqrt(max(r[0] - k @ r[1:], 0) / n)
        out[i:i + n] += lfilter([1], np.concatenate([[1], -k]), rng.standard_normal(n) * e).astype(np.float32) * fen
    return out[:len(a)] / (np.abs(out).max() + 1e-6)


def _rohr(a):
    """Rohr 4 ahmt Frau Brandt nach: gleiche Stimme, tiefer, leicht zittrig, Fluestern und Rohrhall."""
    a = a / (np.abs(a).max() + 1e-6)
    t = np.arange(len(a)) / SR
    pos = np.arange(len(a)) + 14 * np.sin(2 * np.pi * 4.3 * t) + 40 * np.sin(2 * np.pi * 0.7 * t)
    v = np.interp(pos, np.arange(len(a)), a).astype(np.float32)
    fl = _filt(_fluestern(a), "highpass", 900, 2)
    m = _filt(v, "lowpass", 4200, 2) + 0.3 * _filt(v, "bandpass", (1800, 4000), 2) + 0.35 * fl
    out = m.copy()
    for d, g in ((0.021, .20), (0.043, .17), (0.071, .13), (0.113, .10)):     # Metallrohr
        k = int(d * SR)
        out[k:] += m[:-k] * g
    return _komp(out / (np.abs(out).max() + 1e-6) * 0.9)


def sprich(text, sprecher="erzaehler", tempo="normal"):
    """-> (Audio mono 44.1 kHz, [(Wort, von, bis)]) oder (None, [])"""
    sch = hashlib.sha1(json.dumps([VERSION, text, sprecher, tempo, os.environ.get("KOKORO_EPOCH", "")]).encode()).hexdigest()[:20]
    f = CACHE / f"{sch}.npz"
    if f.exists():
        z = np.load(f, allow_pickle=False)
        return z["a"].astype(np.float32) / 32767, [(str(w), float(p), float(q)) for w, p, q in zip(z["w"], z["p"], z["q"])]
    if os.environ.get("NACHT_OHNE_STIMME"):
        return None, []
    teile, zeiten, off = [], [], 0.0
    saetze = _saetze(text)
    for i, (s, pause) in enumerate(saetze):
        if sprecher in ("brandt", "rohr4"):
            try:
                a, sr, zz = _piper_satz(s, "kerstin", {"ruhig": 1.25, "normal": 1.17, "schnell": 1.05}[tempo])
            except Exception as e:                       # noqa: BLE001
                print("Piper nicht verfuegbar, Frau Brandt wird aus der Erzaehlstimme abgeleitet:", type(e).__name__)
                a, sr, zz = _kokoro_satz(s, 0.86)
                sr = int(sr * 1.2)
                zz = [[w, p / 1.2, q / 1.2] for w, p, q in zz]
            if sprecher == "rohr4":
                sr = int(sr * 0.94)
                zz = [[w, p / 0.94, q / 0.94] for w, p, q in zz]
        else:
            tp = TEMPO.get(tempo, 1.1)
            if i == len(saetze) - 1:
                tp *= 0.97
            try:
                a, sr, zz = _kokoro_satz(s, tp)
            except Exception as e:                       # noqa: BLE001
                print("Kokoro nicht verfuegbar, Rueckfall auf Piper:", type(e).__name__)
                a, sr, zz = _piper_satz(s, "thorsten", 1.0)
        a, zz = _stutze(a, sr, zz)
        a = _resample(a, sr)
        teile.append(a)
        zeiten += [(w, off + p, off + q) for w, p, q in zz]
        off += len(a) / SR
        if i < len(saetze) - 1:
            teile.append(np.zeros(int(pause * SR), np.float32))
            off += int(pause * SR) / SR
    a = np.concatenate(teile)
    a = {"brandt": _funk, "rohr4": _rohr}.get(sprecher, _warm)(a)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, a=(np.clip(a, -1, 1) * 32767).astype(np.int16), w=np.array([z[0] for z in zeiten]),
                        p=np.array([z[1] for z in zeiten]), q=np.array([z[2] for z in zeiten]))
    return a, zeiten


def schaetze(text, tempo="normal"):
    """Wortzeiten ohne Sprachausgabe (fuer Standbilder und Tests)."""
    zeiten, off = [], 0.0
    for s, pause in _saetze(text):
        w = s.split()
        d = sum(len(x) + 1.6 for x in w) * 0.062 / TEMPO.get(tempo, 1.1) * 1.05
        zeiten += [tuple(z) for z in _verteile(w, off, off + d)]
        off += d + pause
    return zeiten, off


def huelle(a, fps=30):
    """Lautstaerke je Bild, 0..1"""
    n = SR // fps
    k = len(a) // n + 1
    p = np.zeros(k * n, np.float32)
    p[:len(a)] = np.abs(a)
    e = p.reshape(k, n).mean(1)
    return np.clip(e / (np.percentile(e, 95) + 1e-6), 0, 1)
