#!/usr/bin/env python3
"""Setzt den Abstimmungs-Kommentar unter das zuletzt veroeffentlichte Video, wenn er dort noch fehlt (laeuft in Actions).

Grund: Geplante Videos sind bis 9 Uhr privat, und YouTube nimmt unter privaten Videos keine Kommentare an.
Umgebung: YOUTUBE_*-Secrets, optional VID (Video-ID) und EP (Folgennummer)."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ziel(published, vid=None, ep=None):
    """(video_id, folge) des letzten nicht ersetzten Videos oder der Vorgabe."""
    if vid:
        return vid, int(ep or 1)
    offen = [e for e in published.get("episodes", []) if not e.get("ersetzt")]
    return (offen[-1]["video_id"], int(offen[-1]["episode"])) if offen else (None, None)


def schon_da(items, kanal):
    return any((i["snippet"]["topLevelComment"]["snippet"].get("authorChannelId") or {}).get("value") == kanal for i in items)


def main():
    import requests
    sys.path.insert(0, str(ROOT / "scripts"))
    import upload as U
    vid, ep = ziel(json.loads((ROOT / "votes" / "published.json").read_text(encoding="utf-8")), os.environ.get("VID"), os.environ.get("EP"))
    if not vid:
        print("Kein Video.")
        return
    token = U.yt_token()
    U.yt_check_channel(token)
    kopf = {"Authorization": f"Bearer {token}"}
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status", "id": vid}, headers=kopf, timeout=30)
    items = r.json().get("items", [])
    if not items or items[0]["status"]["privacyStatus"] != "public":
        print("Video ist noch nicht oeffentlich, spaeter erneut.")
        return
    r = requests.get("https://www.googleapis.com/youtube/v3/commentThreads", params={"part": "snippet", "videoId": vid, "maxResults": 100}, headers=kopf, timeout=30)
    if r.status_code == 200 and schon_da(r.json().get("items", []), os.environ["YOUTUBE_EXPECTED_CHANNEL_ID"]):
        print("Kommentar ist schon da.")
        return
    text = json.loads((ROOT / "veroeffentlichung" / f"EP{ep:02d}.json").read_text(encoding="utf-8"))["kommentar"]
    ok = U.yt_comment(token, vid, text)
    print("Kommentar:", "ok" if ok else "FEHLGESCHLAGEN")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
