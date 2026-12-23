#!/usr/bin/env python3
"""Verstaendlichkeit pruefen: Video oder Tonspur per Spracherkennung (Whisper small, lokal) mitschreiben und mit dem Skript vergleichen.

  python3 scripts/hoerprobe.py out/EP01.mp4 story/episodes/EP01.json
Meldet je Szene den Anteil erkannter Woerter. Gibt bewusst nur Szenen-id und Prozent aus (keine Sprechtexte in Logs).
Braucht: pip install faster-whisper"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def norm(t):
    return re.sub(r"[^a-zäöüß ]", " ", t.lower()).split()


def aehnlich(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


def main():
    from faster_whisper import WhisperModel
    from render import regie
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-f", "f32le", "-ar", "16000", "-ac", "1", "-"], capture_output=True).stdout
    ton = np.frombuffer(raw, np.float32)
    plan = regie.plane(regie.lade(sys.argv[2]), stimme=True)
    m, schlecht = WhisperModel("small", device="cpu", compute_type="int8"), []
    for p in plan["szenen"]:
        soll = norm(p["s"].get("text", ""))
        if not soll:
            continue
        a, b = int(p["t0"] * 16000), int((p["t0"] + p["dauer"]) * 16000)
        x = np.concatenate([np.zeros(6000, np.float32), ton[a:b], np.zeros(6000, np.float32)])
        ist = norm(" ".join(s.text for s in m.transcribe(x, language="de")[0]))
        q = sum(any(aehnlich(w, v) > 0.7 for v in ist) for w in soll) / len(soll)
        print(f"{p['s']['id']}: {round(100 * q)} % ({p['sprecher']})")
        if q < 0.6 and p["sprecher"] != "rohr4":
            schlecht.append(p["s"]["id"])
    print("Schlecht verstaendlich: " + (", ".join(schlecht) or "keine"))


if __name__ == "__main__":
    main()
