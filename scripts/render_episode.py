#!/usr/bin/env python3
"""Folgen-JSON rendern: python3 scripts/render_episode.py story/episodes/EP01.json --out out/EP01.mp4"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from render.engine import render_episode  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("episode", help="Folgen-JSON")
    ap.add_argument("--out", required=True, help="Ausgabe-MP4")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--no-voice", action="store_true", help="ohne Sprachausgabe rendern")
    ap.add_argument("--limit", type=float, default=None, help="nur die ersten N Sekunden (Test)")
    ap.add_argument("--workdir", default=None)
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    render_episode(a.episode, a.out, fps=a.fps, voice=not a.no_voice,
                   limit_seconds=a.limit, workdir=a.workdir)


if __name__ == "__main__":
    main()
