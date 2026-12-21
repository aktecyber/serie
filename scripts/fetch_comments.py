#!/usr/bin/env python3
"""Wertet die Abstimmung unter einem YouTube-Video aus.

Live:    YOUTUBE_API_KEY=... python3 scripts/fetch_comments.py --video-id ID --options "A,B" --out votes/latest.json
Offline: python3 scripts/fetch_comments.py --fixture tests/fixtures/comments_sample.json --options "Bruder,Agent" --out /tmp/v.json

Ein Kommentar zaehlt als Stimme, wenn er genau EINE Option als ganzes Wort nennt.
Gewinner = Option des meistgelikten gueltigen Kommentars. Bei Gleichstand entscheidet die
Summe der Likes, dann die Anzahl der Kommentare. Keine Namen oder Kanal-IDs im Ergebnis.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

MIN_VALID = 3
API = "https://www.googleapis.com/youtube/v3/commentThreads"


def fetch_live(video_id: str, key: str, max_pages: int = 5) -> list[dict]:
    items, token = [], None
    for _ in range(max_pages):
        params = {
            "part": "snippet",
            "videoId": video_id,
            "maxResults": 100,
            "order": "relevance",
            "textFormat": "plainText",
            "key": key,
        }
        if token:
            params["pageToken"] = token
        with urllib.request.urlopen(f"{API}?{urllib.parse.urlencode(params)}", timeout=30) as r:
            data = json.load(r)
        items += data.get("items", [])
        token = data.get("nextPageToken")
        if not token:
            break
    return items


def to_comments(items: list[dict]) -> list[tuple[str, int]]:
    out = []
    for it in items:
        s = it["snippet"]["topLevelComment"]["snippet"]
        out.append((s.get("textOriginal") or s.get("textDisplay", ""), int(s.get("likeCount", 0))))
    return out


def which_option(text: str, options: list[str]) -> int | None:
    hits = [
        i for i, o in enumerate(options)
        if re.search(rf"(?<!\w){re.escape(o.strip())}(?!\w)", text, re.IGNORECASE)
    ]
    return hits[0] if len(hits) == 1 else None


def evaluate(comments: list[tuple[str, int]], options: list[str]) -> dict:
    per = {o: {"comments": 0, "likes": 0} for o in options}
    best = None  # (likes, option, text)
    valid = 0
    for text, likes in comments:
        idx = which_option(text, options)
        if idx is None:
            continue
        valid += 1
        opt = options[idx]
        per[opt]["comments"] += 1
        per[opt]["likes"] += likes
        if best is None or likes > best[0]:
            best = (likes, opt, text)

    result = {"options": options, "per_option": per, "valid_comments": valid}
    if best is None:
        result.update(winner=None, low_confidence=True, fallback="autor_entscheidet")
        return result

    # Rangfolge: meistgelikter Einzelkommentar, dann Summe der Likes, dann Anzahl.
    top_likes = {o: 0 for o in options}
    for text, likes in comments:
        idx = which_option(text, options)
        if idx is not None:
            top_likes[options[idx]] = max(top_likes[options[idx]], likes)

    def score(o: str) -> tuple[int, int, int]:
        return (top_likes[o], per[o]["likes"], per[o]["comments"])

    ordered = sorted(options, key=score, reverse=True)
    tie = score(ordered[0]) == score(ordered[1])
    result.update(
        winner=None if tie else ordered[0],
        top_comment={"text": best[2][:200], "likes": best[0], "option": best[1]},
        low_confidence=valid < MIN_VALID or tie,
    )
    if tie or valid < MIN_VALID:
        result["fallback"] = "autor_entscheidet"
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-id")
    ap.add_argument("--fixture")
    ap.add_argument("--options", required=True, help="zwei Optionen, durch Komma getrennt")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    options = [o.strip() for o in a.options.split(",") if o.strip()]
    if len(options) != 2:
        print("Genau 2 Optionen noetig", file=sys.stderr)
        return 1
    if a.fixture:
        items = json.loads(Path(a.fixture).read_text(encoding="utf-8"))["items"]
    else:
        key = os.environ.get("YOUTUBE_API_KEY")
        if not key or not a.video_id:
            print("YOUTUBE_API_KEY und --video-id noetig (oder --fixture)", file=sys.stderr)
            return 1
        items = fetch_live(a.video_id, key)

    result = evaluate(to_comments(items), options)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("winner", "valid_comments", "low_confidence")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
