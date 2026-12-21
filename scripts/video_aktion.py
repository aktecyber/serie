#!/usr/bin/env python3
"""Nachtschicht 100 - Aktion "Video auf privat stellen" (laeuft nur in GitHub Actions).

Liest aktion/aktion.json: {"aktion": "privat", "video_id": "...", "grund": "..."}.
Sicherheitsregeln:
- Nur die Aktion "privat" (umkehrbar). Loeschen gibt es hier nicht.
- Nur fuer die zuletzt veroeffentlichte Folge laut votes/published.json.
- Bricht ab, wenn der Kanal nicht der erwartete ist.
Gibt nie Zugangsdaten aus.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
AKTION = ROOT / "aktion" / "aktion.json"
PUBLISHED = ROOT / "votes" / "published.json"
WRITABLE = ("embeddable", "license", "privacyStatus", "publicStatsViewable",
            "selfDeclaredMadeForKids", "containsSyntheticMedia")


class AktionError(Exception):
    pass


def err_text(r):
    try:
        return f"HTTP {r.status_code}: {r.json().get('error', {}).get('message', '')[:200]}"
    except Exception:
        return f"HTTP {r.status_code}"


def token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        raise AktionError(f"Anmeldung fehlgeschlagen ({err_text(r)})")
    return r.json()["access_token"]


def check_channel(tok):
    exp = os.environ.get("YOUTUBE_EXPECTED_CHANNEL_ID", "").strip()
    if not exp:
        raise AktionError("YOUTUBE_EXPECTED_CHANNEL_ID fehlt")
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                     headers={"Authorization": f"Bearer {tok}"}, params={"part": "id", "mine": "true"})
    if r.status_code != 200 or exp not in [i["id"] for i in r.json().get("items", [])]:
        raise AktionError("Falscher Kanal oder Kanalabfrage fehlgeschlagen")


def make_private(tok, video_id):
    h = {"Authorization": f"Bearer {tok}"}
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=30, headers=h,
                     params={"part": "status", "id": video_id})
    items = r.json().get("items", []) if r.status_code == 200 else []
    if not items:
        raise AktionError(f"Video nicht gefunden ({err_text(r)})")
    status = {k: v for k, v in items[0]["status"].items() if k in WRITABLE}
    if status.get("privacyStatus") == "private":
        return "schon privat"
    status["privacyStatus"] = "private"          # publishAt bleibt weg
    r = requests.put("https://www.googleapis.com/youtube/v3/videos?part=status", timeout=30, headers=h,
                     json={"id": video_id, "status": status})
    if r.status_code != 200:
        raise AktionError(f"Aendern fehlgeschlagen ({err_text(r)})")
    return "auf privat gestellt"


def main():
    if not AKTION.exists():
        sys.exit("aktion/aktion.json fehlt")
    a = json.loads(AKTION.read_text(encoding="utf-8"))
    if a.get("aktion") != "privat":
        raise AktionError("Nur die Aktion 'privat' ist erlaubt")
    pub = json.loads(PUBLISHED.read_text(encoding="utf-8")) if PUBLISHED.exists() else {}
    vid = a.get("video_id", "")
    if not vid or vid != pub.get("video_id"):
        raise AktionError("Nur die zuletzt veroeffentlichte Folge darf geaendert werden")
    tok = token()
    check_channel(tok)
    print("Video", make_private(tok, vid))
    for e in pub.get("episodes", []):
        if e.get("video_id") == vid:
            e.update(privacy="private", ersetzt=True, ersetzt_am=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     grund=str(a.get("grund", ""))[:200])
    PUBLISHED.write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except AktionError as e:
        sys.exit(f"AKTION-FEHLER: {e}")
