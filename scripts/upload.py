#!/usr/bin/env python3
"""Nachtschicht 100 - Upload (laeuft nur in GitHub Actions, Zugangsdaten nur aus Secrets).

Liest upload/video.mp4 und upload/meta.json. Laedt auf YouTube (Shorts) und optional TikTok (Buffer).
Oeffentlich nur, wenn SERIE_LIVE=true, sonst privat. Bricht ab, wenn der Kanal nicht der erwartete ist.
Gibt nie Zugangsdaten oder Sprechtext aus.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "upload" / "video.mp4"
META = ROOT / "upload" / "meta.json"
PUBLISHED = ROOT / "votes" / "published.json"


class UploadError(Exception):
    pass


def err_text(r):
    try:
        return f"HTTP {r.status_code}: {r.json().get('error', {}).get('message', '')[:200]}"
    except Exception:
        return f"HTTP {r.status_code}"


def yt_token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        raise UploadError(f"YouTube-Anmeldung fehlgeschlagen ({err_text(r)})")
    return r.json()["access_token"]


def yt_check_channel(token):
    exp = os.environ.get("YOUTUBE_EXPECTED_CHANNEL_ID", "").strip()
    if not exp:
        raise UploadError("YOUTUBE_EXPECTED_CHANNEL_ID fehlt - Abbruch aus Sicherheitsgruenden")
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                     headers={"Authorization": f"Bearer {token}"}, params={"part": "id", "mine": "true"})
    if r.status_code != 200:
        raise UploadError(f"Kanalabfrage fehlgeschlagen ({err_text(r)})")
    ids = [i["id"] for i in r.json().get("items", [])]
    if exp not in ids:
        raise UploadError("FALSCHER KANAL - Upload abgebrochen")


def yt_upload(token, meta, privacy, publish_at=None):
    size = VIDEO.stat().st_size
    body = {"snippet": {"title": meta["titel"][:100], "description": meta["beschreibung"][:4900],
                        "tags": meta.get("tags", [])[:15], "categoryId": "24",
                        "defaultLanguage": "de", "defaultAudioLanguage": "de"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    if publish_at and privacy == "public":
        body["status"].update(privacyStatus="private", publishAt=publish_at)   # geplante Veroeffentlichung
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      timeout=60, json=body, headers={"Authorization": f"Bearer {token}",
                                                      "X-Upload-Content-Length": str(size),
                                                      "X-Upload-Content-Type": "video/mp4"})
    if r.status_code != 200 or "Location" not in r.headers:
        raise UploadError(f"YouTube-Upload nicht gestartet ({err_text(r)})")
    url, pos, fails, chunk = r.headers["Location"], 0, 0, 8 * 1024 * 1024
    with open(VIDEO, "rb") as f:
        while True:
            f.seek(pos)
            data = f.read(chunk)
            end = pos + len(data) - 1
            try:
                resp = requests.put(url, data=data, timeout=300, headers={
                    "Content-Length": str(len(data)), "Content-Type": "video/mp4",
                    "Content-Range": f"bytes {pos}-{end}/{size}"})
            except requests.RequestException:
                resp = None
            if resp is not None and resp.status_code in (200, 201):
                return resp.json()["id"]
            if resp is not None and resp.status_code == 308:
                rng = resp.headers.get("Range", "")
                pos = int(rng.split("-")[1]) + 1 if "-" in rng else 0
                fails = 0
                continue
            fails += 1
            if fails > 5 or (resp is not None and resp.status_code not in (500, 502, 503, 504)):
                raise UploadError(f"YouTube-Upload abgebrochen ({err_text(resp) if resp is not None else 'Netzwerk'})")
            time.sleep(2 ** fails)


def yt_comment(token, video_id, text):
    """Abstimmungs-Kommentar (anpinnen kann nur der Kanalinhaber in YouTube Studio). Mehrere Versuche, Fehlertext im Log."""
    for versuch in range(1, 6):
        r = requests.post("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", timeout=30,
                          headers={"Authorization": f"Bearer {token}"},
                          json={"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": text}}}})
        if r.status_code == 200:
            return True
        print(f"Kommentar Versuch {versuch}: HTTP {r.status_code} {err_text(r)}")
        time.sleep(20)
    return False


def main():
    if not VIDEO.exists() or not META.exists():
        sys.exit("upload/video.mp4 oder upload/meta.json fehlt")
    meta = json.loads(META.read_text(encoding="utf-8"))
    live = os.environ.get("SERIE_LIVE", "").strip().lower() == "true"
    privacy = "public" if live else "private"
    print(f"Folge {meta['episode']}: Upload als {privacy.upper()} ({VIDEO.stat().st_size // 1024} KB)")
    token = yt_token()
    yt_check_channel(token)
    vid = yt_upload(token, meta, privacy, meta.get("publish_at") if live else None)
    print("YouTube: hochgeladen, ID", vid)
    if meta.get("kommentar") and live and meta.get("publish_at"):
        print("Kommentar: folgt nach der Veroeffentlichung (Workflow 'Kommentar nachtragen')")
    elif meta.get("kommentar"):
        print("Kommentar:", "ok" if yt_comment(token, vid, meta["kommentar"]) else "nicht gesetzt")
    entry = {"episode": meta["episode"], "video_id": vid, "options": meta.get("options", []),
             "privacy": privacy, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    data = json.loads(PUBLISHED.read_text(encoding="utf-8")) if PUBLISHED.exists() else {}
    data.setdefault("episodes", []).append(entry)
    data.update(video_id=vid, episode=meta["episode"], options=entry["options"])
    PUBLISHED.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except UploadError as e:
        sys.exit(f"UPLOAD-FEHLER: {e}")
