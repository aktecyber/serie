#!/usr/bin/env python3
"""Holt YouTube-Analytics (Sehdauer, Zuschauerbindung) der letzten Folge. Laeuft in GitHub Actions.

Live:    python3 scripts/fetch_analytics.py --video-id ID --published 2026-12-21 --out data/analytics.json
Alle:    python3 scripts/fetch_analytics.py --alle votes/published.json --out data/analytics_alle.json   (Videos der letzten 14 Tage, auch private)
Offline: python3 scripts/fetch_analytics.py --fixture tests/fixtures/analytics_sample.json --out /tmp/a.json
Schreibt nur Zahlen. YouTube liefert Analytics oft erst nach 1-2 Tagen; dann steht "available": false.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

API = "https://youtubeanalytics.googleapis.com/v2/reports"
METRICS = ["views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage",
           "likes", "shares", "subscribersGained"]


def token():
    d = urllib.parse.urlencode({"client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
                                "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", d), timeout=30))["access_token"]


def query(tok, channel, video_id, start, end, metrics, dimensions=None):
    q = {"ids": f"channel=={channel}", "startDate": start, "endDate": end, "metrics": metrics,
         "filters": f"video=={video_id}"}
    if dimensions:
        q["dimensions"] = dimensions
    req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(q)}", headers={"Authorization": f"Bearer {tok}"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def summarize_retention(rows):
    """rows: [[elapsedVideoTimeRatio, audienceWatchRatio], ...] -> Eckwerte und groesster Einbruch."""
    pts = sorted((float(a), float(b)) for a, b in rows)
    if not pts:
        return {}

    def at(x):
        return round(min(pts, key=lambda p: abs(p[0] - x))[1], 3)

    drops = [(pts[i][0], pts[i][1] - pts[i + 1][1]) for i in range(len(pts) - 1)]
    worst = max(drops, key=lambda d: d[1]) if drops else (0.0, 0.0)
    return {"bei_10": at(0.1), "bei_25": at(0.25), "bei_50": at(0.5), "bei_75": at(0.75), "bei_100": at(1.0),
            "groesster_einbruch_bei": round(worst[0], 2), "einbruch_staerke": round(worst[1], 3)}


def build(video_id, summary, retention_rows):
    out = {"video_id": video_id, "available": False}
    if summary and summary.get("rows"):
        names = [c["name"] for c in summary["columnHeaders"]]
        out.update(dict(zip(names, summary["rows"][0])))
        out["available"] = True
    if retention_rows:
        out["retention"] = summarize_retention(retention_rows)
    return out


def faellig(published, heute, tage=14):
    """Alle Videos der letzten Tage als (Eintrag, Startdatum), auch ersetzte und private."""
    ab = (heute - timedelta(days=tage)).isoformat()
    return [(e, e["time"][:10]) for e in published.get("episodes", []) if e.get("video_id") and e.get("time", "")[:10] >= ab]


def alle(published, bisher, holen, heute):
    """Ergaenzt je Video die neuesten Zahlen. Aeltere Werte bleiben, wenn nichts Neues kommt."""
    out = dict(bisher)
    nr = {}
    for e in published.get("episodes", []):
        nr[e["episode"]] = nr.get(e["episode"], 0) + 1
        e["_upload"] = nr[e["episode"]]
    for e, start in faellig(published, heute):
        try:
            neu = holen(e["video_id"], start)
        except urllib.error.HTTPError as x:
            neu = {"video_id": e["video_id"], "available": False, "fehler": f"HTTP {x.code}"}
        alt = out.get(e["video_id"], {})
        if neu.get("available") or not alt.get("available"):
            out[e["video_id"]] = {"folge": e["episode"], "upload_nr": e["_upload"], "stand": heute.isoformat(), **neu}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-id", default="")
    ap.add_argument("--published", default="")
    ap.add_argument("--fixture")
    ap.add_argument("--alle", help="votes/published.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.alle:
        ch, heute, ziel = os.environ.get("YOUTUBE_EXPECTED_CHANNEL_ID", ""), date.today(), Path(a.out)
        if not ch:
            sys.exit("YOUTUBE_EXPECTED_CHANNEL_ID noetig")
        tok, end = token(), heute.isoformat()

        def holen(vid, start):
            return build(vid, query(tok, ch, vid, start, end, ",".join(METRICS)),
                         query(tok, ch, vid, start, end, "audienceWatchRatio", "elapsedVideoTimeRatio").get("rows", []))
        bisher = json.loads(ziel.read_text(encoding="utf-8")) if ziel.exists() else {}
        res = alle(json.loads(Path(a.alle).read_text(encoding="utf-8")), bisher, holen, heute)
        ziel.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Analytics:", sum(bool(x.get("available")) for x in res.values()), "von", len(res), "Videos mit Zahlen, mit Abbruchkurve:", sum("retention" in x for x in res.values()))
        return
    if a.fixture:
        f = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
        res = build(f["video_id"], f["summary"], f["retention"]["rows"])
    else:
        ch = os.environ.get("YOUTUBE_EXPECTED_CHANNEL_ID", "")
        if not (a.video_id and a.published and ch):
            sys.exit("--video-id, --published und YOUTUBE_EXPECTED_CHANNEL_ID noetig")
        tok, end = token(), date.today().isoformat()
        try:
            s = query(tok, ch, a.video_id, a.published, end, ",".join(METRICS))
            r = query(tok, ch, a.video_id, a.published, end, "audienceWatchRatio", "elapsedVideoTimeRatio").get("rows", [])
            res = build(a.video_id, s, r)
        except urllib.error.HTTPError as e:
            res = {"video_id": a.video_id, "available": False, "fehler": f"HTTP {e.code}"}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Analytics: verfuegbar =", res.get("available"))


if __name__ == "__main__":
    main()
