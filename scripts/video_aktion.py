#!/usr/bin/env python3
"""Nachtschicht 100 - Aktion "Sichtbarkeit aendern" (laeuft nur in GitHub Actions).

Liest aktion/aktion.json, zwei Aktionen:
  {"aktion": "privat", "video_id": "...", "grund": "..."}   letzte Fassung auf privat
  {"aktion": "beste", "folge": 3, "video_id": "..."}        diese Fassung oeffentlich, alle anderen Fassungen der Folge privat
Sicherheitsregeln:
- Beides ist umkehrbar. Loeschen gibt es hier nicht.
- "privat" nur fuer die zuletzt veroeffentlichte Folge laut votes/published.json.
- "beste" nur, wenn die Folge dort mindestens 5 Fassungen hat und das Video dazugehoert.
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
MIN_FASSUNGEN = 5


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


def set_privacy(tok, video_id, ziel):
    h = {"Authorization": f"Bearer {tok}"}
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=30, headers=h,
                     params={"part": "status", "id": video_id})
    items = r.json().get("items", []) if r.status_code == 200 else []
    if not items:
        raise AktionError(f"Video nicht gefunden ({err_text(r)})")
    status = {k: v for k, v in items[0]["status"].items() if k in WRITABLE}
    wort = {"private": "privat", "public": "oeffentlich"}[ziel]
    if status.get("privacyStatus") == ziel:
        return f"schon {wort}"
    status["privacyStatus"] = ziel               # publishAt bleibt weg
    r = requests.put("https://www.googleapis.com/youtube/v3/videos?part=status", timeout=30, headers=h,
                     json={"id": video_id, "status": status})
    if r.status_code != 200:
        raise AktionError(f"Aendern fehlgeschlagen ({err_text(r)})")
    return f"auf {wort} gestellt"


def jetzt():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def beste_waehlen(pub, a):
    """Prueft die Aktion "beste" und liefert (Siegerin, andere Fassungen)."""
    fassungen = [e for e in pub.get("episodes", []) if e.get("episode") == a.get("folge")]
    sieger = [e for e in fassungen if e.get("video_id") and e.get("video_id") == a.get("video_id")]
    if len(fassungen) < MIN_FASSUNGEN:
        raise AktionError(f"Folge hat erst {len(fassungen)} von {MIN_FASSUNGEN} Fassungen")
    if not sieger:
        raise AktionError("Video gehoert nicht zu dieser Folge")
    return sieger[0], [e for e in fassungen if e is not sieger[0]]


def beste(pub, a, setzen):
    """Erst die Siegerin oeffentlich, dann die anderen privat: So ist die Folge nie ganz offline."""
    sieger, andere = beste_waehlen(pub, a)
    print("Siegerin", setzen(sieger["video_id"], "public"))
    for k in ("ersetzt", "ersetzt_am", "grund"):
        sieger.pop(k, None)
    sieger.update(privacy="public", beste=True)
    for e in andere:
        print("Andere Fassung", setzen(e["video_id"], "private"))
        e.pop("beste", None)
        if not e.get("ersetzt"):
            e.update(ersetzt=True, ersetzt_am=jetzt(), grund="andere Fassung war besser")
        e["privacy"] = "private"
    if pub.get("episode") == sieger["episode"]:
        pub["video_id"] = sieger["video_id"]


def main():
    if not AKTION.exists():
        sys.exit("aktion/aktion.json fehlt")
    a = json.loads(AKTION.read_text(encoding="utf-8"))
    if a.get("aktion") not in ("privat", "beste"):
        raise AktionError("Nur die Aktionen 'privat' und 'beste' sind erlaubt")
    pub = json.loads(PUBLISHED.read_text(encoding="utf-8")) if PUBLISHED.exists() else {}
    if a["aktion"] == "beste":
        beste_waehlen(pub, a)                    # erst pruefen, dann anmelden
        tok = token()
        check_channel(tok)
        try:
            beste(pub, a, lambda v, ziel: set_privacy(tok, v, ziel))
        finally:                                 # auch bei Abbruch den echten Stand festhalten
            PUBLISHED.write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    vid = a.get("video_id", "")
    if not vid or vid != pub.get("video_id"):
        raise AktionError("Nur die zuletzt veroeffentlichte Folge darf geaendert werden")
    tok = token()
    check_channel(tok)
    print("Video", set_privacy(tok, vid, "private"))
    for e in pub.get("episodes", []):
        if e.get("video_id") == vid:
            e.update(privacy="private", ersetzt=True, ersetzt_am=jetzt(),
                     grund=str(a.get("grund", ""))[:200])
    PUBLISHED.write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except AktionError as e:
        sys.exit(f"AKTION-FEHLER: {e}")
