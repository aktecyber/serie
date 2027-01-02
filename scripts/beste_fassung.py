#!/usr/bin/env python3
"""Nennt die beste Fassung einer Folge: meiste Aufrufe.

  python3 scripts/beste_fassung.py --folge 3        gibt JSON aus: beste Video-ID und Vergleich

Es zaehlt nur das Ergebnis: je Video die hoechste gemessene Aufrufzahl (Git-Historie von data/stats.json), egal wie lange
die Fassung online war (Wunsch des Nutzers vom 02.01.2027). Gleichstand: mehr Likes, dann die neuere.
Exit 1, wenn eine Fassung keine Messung hat: dann wird nichts umgestellt.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def messungen():
    """Alle Staende von data/stats.json, aelteste zuerst."""
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        git("fetch", "-q", "--unshallow", "origin")
    return [json.loads(git("show", f"{c}:data/stats.json")) for c in git("log", "--reverse", "--format=%H", "--", "data/stats.json").split()]


def waehle(folge, published, staende):
    ids = [e["video_id"] for e in published.get("episodes", []) if e["episode"] == folge]
    top = {}
    for s in staende:
        if s.get("visible") and (s["video_id"] not in top or s["views"] >= top[s["video_id"]]["views"]):
            top[s["video_id"]] = s
    liste = [{"video_id": v, "aufrufe": top[v]["views"], "likes": top[v]["likes"], "stunden": top[v]["age_hours"]} if v in top
             else {"video_id": v, "aufrufe": None} for v in ids]
    fehlt = [x["video_id"] for x in liste if x["aufrufe"] is None]
    beste = None
    if liste and not fehlt:
        beste = max(enumerate(liste), key=lambda p: (p[1]["aufrufe"], p[1]["likes"], p[0]))[1]["video_id"]
    return {"folge": folge, "beste": beste, "fassungen": liste, "ohne_messung": fehlt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folge", type=int, required=True)
    a = ap.parse_args()
    res = waehle(a.folge, json.loads((ROOT / "votes/published.json").read_text(encoding="utf-8")), messungen())
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["beste"] else 1)


if __name__ == "__main__":
    main()
