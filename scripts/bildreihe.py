#!/usr/bin/env python3
"""Bildreihe einer Folge zum Anschauen, in Sekunden statt Minuten (rendert nur einzelne Bilder).

  python3 scripts/bildreihe.py story/episodes/EP01.json --out /tmp/reihe.png              20 Bilder ueber die ganze Folge
  python3 scripts/bildreihe.py story/episodes/EP01.json --out /tmp/s05.png --szene s05    8 Bilder einer Szene, gross
  python3 scripts/bildreihe.py ... --zeiten 0 1.5 12                                      bestimmte Sekunden
Ohne --stimme werden die Zeiten geschaetzt (reicht fuer die Bildpruefung)."""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from render import engine, regie  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--out", required=True)
    ap.add_argument("--anzahl", type=int, default=20)
    ap.add_argument("--szene")
    ap.add_argument("--zeiten", type=float, nargs="*")
    ap.add_argument("--stimme", action="store_true")
    a = ap.parse_args()
    zeiten, breite, spalten = a.zeiten, 270, 10
    if a.szene:
        plan = regie.plane(regie.lade(a.episode), stimme=a.stimme)
        p = next((p for p in plan["szenen"] if p["s"]["id"] == a.szene), None)
        if not p:
            raise SystemExit("Szene nicht gefunden")
        zeiten, breite, spalten = [p["t0"] + p["dauer"] * (k + 0.5) / 8 for k in range(8)], 400, 4
    b = engine.standbilder(a.episode, zeiten=zeiten, anzahl=a.anzahl, stimme=a.stimme)
    if zeiten and not a.szene:
        breite, spalten = 400, 4
    kl = [cv2.resize(x[1], (breite, breite * 16 // 9), interpolation=cv2.INTER_AREA) for x in b]
    for k, (z, _) in zip(kl, b):
        cv2.putText(k, f"{z:.1f}s", (8, k.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    while len(kl) % spalten:
        kl.append(np.zeros_like(kl[0]))
    cv2.imwrite(a.out, np.vstack([np.hstack(kl[i:i + spalten]) for i in range(0, len(kl), spalten)]))
    print(f"{len(b)} Bilder -> {a.out}")


if __name__ == "__main__":
    main()
