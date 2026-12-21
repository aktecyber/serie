"""Ton: Sprachausgabe (Piper), Nachbearbeitung (ffmpeg), Drone und Soundeffekte (selbst erzeugt)."""
import os
import subprocess
import sys
import wave
import zlib
from pathlib import Path

import numpy as np

SR = 44100
VOICE_CHAIN = {
    "mika": "highpass=f=70,aecho=0.8:0.55:45:0.18,acompressor=threshold=-18dB:ratio=3",
    "brandt": ("asetrate=24700,aresample=44100,atempo=0.89,highpass=f=320,lowpass=f=3200,"
               "acompressor=threshold=-20dB:ratio=4,volume=1.1"),
}


def default_model():
    return os.environ.get("PIPER_MODEL", "assets/voice/de_DE-thorsten-high.onnx")


_KOKORO = {}


def _kokoro_speak(text, out_wav, speed):
    """Kokoro-Deutsch (Thorsten-Feintuning, Apache-2.0/CC0). Laedt Modell beim ersten Aufruf."""
    import numpy as np
    import soundfile as sf
    import torch
    if "pipe" not in _KOKORO:
        from huggingface_hub import hf_hub_download
        from kokoro import KModel, KPipeline
        repo = "Thorsten-Voice/Kokoro"
        ep = os.environ.get("KOKORO_EPOCH", "")          # "" = Standard (Epoche 5), sonst z. B. "ep10"
        wf = f"model_{ep}.pth" if ep else "model.pth"
        vf = f"voices/thorsten_{ep}.pt" if ep else "voices/thorsten.pt"
        cfg = hf_hub_download(repo, "config.json")
        model = KModel(repo_id="hexgrad/Kokoro-82M", config=cfg,
                       model=hf_hub_download(repo, wf)).eval()
        pipe = KPipeline(lang_code="d", repo_id="hexgrad/Kokoro-82M", model=model)
        g2p = pipe.g2p
        pipe.g2p = lambda t: (lambda r: (r[0].replace("\u028f", "y"), r[1]))(g2p(t))
        _KOKORO["pipe"] = pipe
        _KOKORO["voice"] = torch.load(hf_hub_download(repo, vf), map_location="cpu", weights_only=True)
    import re
    parts = [x.strip() for x in re.split(r"(?<=[.!?\u2026])\s+|\s*\|\s*", text) if x.strip()]
    marks = re.findall(r"(?<=[.!?\u2026])\s+|\s*\|\s*", text)
    out = []
    for k, sent in enumerate(parts):
        last = k == len(parts) - 1
        sp = speed * (0.93 if last else (0.97 if sent.endswith("?") else 1.0))   # Schlusssatz ruhiger
        a = np.concatenate([x for _, _, x in _KOKORO["pipe"](sent, voice=_KOKORO["voice"], speed=sp)])
        out.append(a)
        if not last:
            m = marks[k] if k < len(marks) else " "
            gap = 0.75 if "|" in m else (0.50 if sent.endswith(("\u2026", "...", ":")) else 0.30)
            out.append(np.zeros(int(24000 * gap), dtype=a.dtype))
    sf.write(str(out_wav), np.concatenate(out), 24000)
    return Path(out_wav).exists()


def _piper_speak(text, out_wav, model, length_scale):
    model = model or default_model()
    if not Path(model).exists():
        return False
    r = subprocess.run(
        [sys.executable, "-m", "piper", "-m", model, "-f", str(out_wav),
         "--length-scale", str(length_scale)],
        input=text.encode("utf-8"), capture_output=True, timeout=300)
    return r.returncode == 0 and Path(out_wav).exists()


def speak(text, out_wav, model=None, length_scale=1.08):
    """Text -> WAV. Engine per VOICE_ENGINE: kokoro (Standard) mit Rueckfall auf piper.
    Gibt True zurueck, wenn es geklappt hat."""
    engine = os.environ.get("VOICE_ENGINE", "kokoro")
    speed = float(os.environ.get("VOICE_SPEED", "0.95"))
    if engine == "kokoro":
        try:
            if _kokoro_speak(text, out_wav, speed):
                return True
        except Exception as e:
            print("Kokoro nicht verfuegbar, Rueckfall auf Piper:", type(e).__name__)
    try:
        return _piper_speak(text, out_wav, model, length_scale)
    except Exception:
        return False


def filter_voice(in_wav, out_wav, speaker="mika"):
    chain = VOICE_CHAIN.get(speaker, VOICE_CHAIN["mika"])
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(in_wav), "-af", chain,
                        "-ar", str(SR), "-ac", "1", str(out_wav)], capture_output=True)
    return r.returncode == 0


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        n, ch = w.getnframes(), w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
        return data


def write_wav(path, data):
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def duration(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


# ---- selbst erzeugte Klänge (keine fremden Dateien) -------------------------------------------
def _t(d):
    return np.arange(int(SR * d)) / SR


def drone(d, seed=3):
    rng = np.random.default_rng(seed)
    t = _t(d)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    x = (np.sin(2 * np.pi * 55.0 * t) * 0.5 + np.sin(2 * np.pi * 82.4 * t + 1) * 0.3
         + np.sin(2 * np.pi * 110.5 * t + 2) * 0.2) * lfo
    noise = rng.standard_normal(len(t)).astype(np.float32)
    k = np.ones(400) / 400.0
    noise = np.convolve(noise, k, mode="same") * 6.0
    return (x * 0.5 + noise * 0.25).astype(np.float32)


def _env(t, decay):
    return np.exp(-t * decay)


def sfx(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()) % 1000)
    if name == "klopfen":
        out = np.zeros(int(SR * 1.8), dtype=np.float32)
        for k in range(3):
            t = _t(0.25)
            hit = np.sin(2 * np.pi * (95 - 30 * t) * t) * _env(t, 22) + rng.standard_normal(len(t)) * 0.15 * _env(t, 60)
            i = int(SR * 0.5 * k)
            out[i:i + len(hit)] += hit
        return out * 0.9
    if name == "schlag":
        t = _t(1.4)
        return (np.sin(2 * np.pi * (60 - 20 * np.minimum(t, 0.5)) * t) * _env(t, 3.5)
                + rng.standard_normal(len(t)) * 0.3 * _env(t, 18)).astype(np.float32)
    if name == "rauschen":
        t = _t(1.2)
        n = rng.standard_normal(len(t))
        n = n - np.convolve(n, np.ones(8) / 8, mode="same")
        return (n * 0.35 * np.minimum(1, t * 20) * np.minimum(1, (1.2 - t) * 8)).astype(np.float32)
    if name == "tropfen":
        t = _t(0.3)
        return (np.sin(2 * np.pi * (1100 - 1800 * t) * t) * _env(t, 18) * 0.6).astype(np.float32)
    if name == "whoosh":
        t = _t(0.9)
        n = rng.standard_normal(len(t))
        n = np.convolve(n, np.ones(30) / 30, mode="same") * 5
        return (n * np.sin(np.pi * t / 0.9) ** 2 * 0.6).astype(np.float32)
    if name == "knarren":
        t = _t(1.6)
        f = 180 + 60 * np.sin(2 * np.pi * 3.2 * t) + 40 * np.sin(2 * np.pi * 7.1 * t)
        return (np.sign(np.sin(np.cumsum(2 * np.pi * f / SR))) * 0.18 * np.sin(np.pi * t / 1.6)).astype(np.float32)
    if name == "tick":
        t = _t(0.12)
        return (np.sin(2 * np.pi * 1800 * t) * _env(t, 60) * 0.5).astype(np.float32)
    if name == "ping":
        t = _t(0.7)
        return ((np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * _env(t, 7) * 0.35).astype(np.float32)
    if name == "piep":
        t = _t(0.5)
        gate = ((t % 0.16) < 0.09).astype(np.float32)
        return (np.sin(2 * np.pi * 980 * t) * gate * 0.3 * np.minimum(1, (0.5 - t) * 10)).astype(np.float32)
    if name == "stempel":
        t = _t(0.6)
        return (np.sin(2 * np.pi * (140 - 60 * np.minimum(t, 0.2) * 5) * t) * _env(t, 14) * 0.9
                + rng.standard_normal(len(t)) * 0.25 * _env(t, 45)).astype(np.float32)
    if name == "bass":
        t = _t(2.2)
        return (np.sin(2 * np.pi * (48 - 10 * np.minimum(t, 1.0)) * t) * _env(t, 1.6) * 0.95).astype(np.float32)
    if name == "riser":
        t = _t(2.4)
        n = np.convolve(rng.standard_normal(len(t)), np.ones(12) / 12, mode="same") * 4
        f = 90 + 380 * (t / 2.4) ** 2
        tone = np.sin(np.cumsum(2 * np.pi * f / SR))
        return ((tone * 0.4 + n * 0.25) * (t / 2.4) ** 2).astype(np.float32)
    if name == "herzschlag":
        out = np.zeros(int(SR * 2.4), dtype=np.float32)
        for k in range(3):
            for off, amp in ((0.0, 1.0), (0.22, 0.7)):
                t = _t(0.2)
                hit = np.sin(2 * np.pi * 58 * t) * _env(t, 24) * amp
                i = int(SR * (0.8 * k + off))
                out[i:i + len(hit)] += hit
        return out * 0.8
    return None


OVERLAY_SFX = {"zahl": "tick", "nachricht": "ping", "funk_display": "piep", "regel_karte": "stempel", "funk": "rauschen"}


def ambience(total, seed=5, drips=True):
    """Raumton: Lueftungsbrummen mit Schwebung, zufaellige Tropfen, ferne Schlaege. Alles selbst erzeugt."""
    rng = np.random.default_rng(seed)
    t = _t(total + 1)
    hum = (np.sin(2 * np.pi * 100 * t) * 0.5 + np.sin(2 * np.pi * 100.7 * t) * 0.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))
    track = (hum * 0.10).astype(np.float32)
    if drips:
        x = 2.0
        while x < total:
            s = sfx("tropfen") * rng.uniform(0.25, 0.5)
            i = int(x * SR)
            track[i:i + len(s)] += s[:max(0, len(track) - i)]
            x += rng.uniform(3.5, 7.5)
    return track


def mix(total, voice_clips, sfx_events, drone_level=0.12, sfx_level=0.45, voice_level=1.0, ton=None):
    """voice_clips: [(start_s, ndarray)], sfx_events: [(start_s, name)]."""
    n = int(SR * total) + SR
    track = np.zeros(n, dtype=np.float32)
    track += drone(total + 1) * drone_level
    ton = ton or {}
    track += ambience(total)[:n] * ton.get("raumton", 1.0)
    sfx_level *= ton.get("effekte", 1.0)
    for start, name in sfx_events:
        s = sfx(name)
        if s is None:
            continue
        if name in ("bass", "herzschlag"):
            s = s * ton.get("bass", 1.0)
        i = int(start * SR)
        track[i:i + len(s)] += s[:max(0, n - i)] * sfx_level
    for start, clip in voice_clips:
        i = int(start * SR)
        track[i:i + len(clip)] += clip[:max(0, n - i)] * voice_level
    peak = np.max(np.abs(track))
    if peak > 0.98:
        track = track / peak * 0.98
    return track[:int(SR * total)]


def normalize(in_wav, out_wav, target=-13.0, tp=-2.5):
    """Zwei-Pass-Lautheitsnormalisierung (EBU R128) fuer exakte Ziel-Lautheit."""
    import json, re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(in_wav), "-af",
                        f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return False
    d = json.loads(m.group(0))
    af = (f"loudnorm=I={target}:TP={tp}:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}"
          f":measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}"
          f":offset={d['target_offset']}:linear=true,alimiter=limit=0.84:level=disabled")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(in_wav), "-af", af,
                        "-ar", str(SR), "-ac", "1", str(out_wav)], capture_output=True)
    return r.returncode == 0
