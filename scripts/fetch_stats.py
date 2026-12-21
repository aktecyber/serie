#!/usr/bin/env python3
"""Holt Aufrufe, Likes und Kommentarzahl des letzten Videos (YouTube Data API, nur lesen).

Live:    YOUTUBE_API_KEY=... python3 scripts/fetch_stats.py --video-id ID --out data/stats.json
Offline: python3 scripts/fetch_stats.py --fixture tests/fixtures/video_stats_sample.json --out /tmp/s.json

Ergebnis: nur Zahlen und Zeiten, keine Namen. Ein nicht oeffentliches Video (privat, geplant, geloescht)
liefert mit API-Key keine Daten; dann steht "visible": false.
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/videos"


def fetch_live(video_id: str, key: str) -> dict | None:
    q = urllib.parse.urlencode({"part": "snippet,statistics", "id": video_id, "key": key})
    with urllib.request.urlopen(f"{API}?{q}", timeout=30) as r:
        items = json.load(r).get("items", [])
    return items[0] if items else None


def build(video_id: str, item: dict | None, now: datetime) -> dict:
    out = {"video_id": video_id, "visible": False, "views": 0, "likes": 0, "comments": 0,
           "published_at": None, "age_hours": None, "checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    if not item:
        return out
    st = item.get("statistics", {})
    pub = item.get("snippet", {}).get("publishedAt")
    out.update(visible=True, views=int(st.get("viewCount", 0)), likes=int(st.get("likeCount", 0)),
               comments=int(st.get("commentCount", 0)), published_at=pub)
    if pub:
        t = datetime.fromisoformat(pub.replace("Z", "+00:00"))
        out["age_hours"] = round((now - t).total_seconds() / 3600, 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-id", default="")
    ap.add_argument("--fixture")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    if a.fixture:
        item = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
        vid = a.video_id or item.get("id", "fixture")
    else:
        key = os.environ.get("YOUTUBE_API_KEY", "")
        if not key or not a.video_id:
            sys.exit("YOUTUBE_API_KEY und --video-id noetig")
        vid, item = a.video_id, fetch_live(a.video_id, key)
    res = build(vid, item, now)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Statistik: sichtbar={res['visible']}, Aufrufe={res['views']}")


if __name__ == "__main__":
    main()
