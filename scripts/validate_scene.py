#!/usr/bin/env python3
"""Prueft ein Folgen-JSON gegen schema/scene_format.md. Ohne Abhaengigkeiten.

Aufruf: python3 scripts/validate_scene.py story/episodes/EP01.json
Exit-Code 0 = ok, 1 = Fehler.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


OVERLAYS = {"text", "regel_karte", "funk", "wahl_rad", "zahl", "funk_display", "nachricht"}
PROPS = {"funkgeraet", "handy", "zettel", "tuer_spalt", "leuchte"}
POSEN = {"steht", "geht", "rennt", "hockt", "zeigt", "weicht", "lauscht", "zittert", "greift"}
FIGUREN = {"mika", "brandt", "dorf", "menge", "rohr4"}
KAMERAS = {"weit", "normal", "nah", "tief", "schwenk"}


def words(text: str) -> int:
    return len(text.replace("|", " ").split())


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Datei nicht lesbar: {exc}"]

    allowed = set(
        json.loads((ROOT / "schema" / "backgrounds.json").read_text(encoding="utf-8"))["backgrounds"]
    )

    for key in ("series", "episode", "title", "scenes", "cta"):
        if key not in data:
            errors.append(f"Folge: Feld '{key}' fehlt")
    scenes = data.get("scenes", [])
    if not isinstance(scenes, list) or len(scenes) < 6:
        errors.append("Folge: mindestens 6 Szenen noetig")
        scenes = scenes if isinstance(scenes, list) else []

    options = data.get("cta", {}).get("options", []) if isinstance(data.get("cta"), dict) else []
    if len(options) != 2:
        errors.append("cta: genau 2 Optionen noetig")

    seen: set[str] = set()
    total_words = 0
    for i, scene in enumerate(scenes):
        sid = scene.get("id", f"#{i + 1}")
        if sid in seen:
            errors.append(f"{sid}: id doppelt")
        seen.add(sid)
        for key in ("background", "voice", "seconds"):
            if key not in scene:
                errors.append(f"{sid}: Feld '{key}' fehlt")
        if scene.get("background") not in allowed:
            errors.append(f"{sid}: Hintergrund '{scene.get('background')}' nicht erlaubt")
        secs = scene.get("seconds")
        if not isinstance(secs, (int, float)) or not 2 <= secs <= 20:
            errors.append(f"{sid}: seconds muss 2-20 sein")
        for ov in scene.get("overlays", []) or []:
            if ov.get("type") not in OVERLAYS:
                errors.append(f"{sid}: Overlay-Typ '{ov.get('type')}' unbekannt")
        for ch in scene.get("characters", []) or []:
            if ch.get("sprite") not in FIGUREN:
                errors.append(f"{sid}: Figur '{ch.get('sprite')}' unbekannt")
            if ch.get("pose", "steht") not in POSEN:
                errors.append(f"{sid}: Pose '{ch.get('pose')}' unbekannt")
        for pr in scene.get("requisiten", []) or []:
            if pr.get("typ") not in PROPS:
                errors.append(f"{sid}: Requisit '{pr.get('typ')}' unbekannt")
        if scene.get("kamera", "normal") not in KAMERAS:
            errors.append(f"{sid}: kamera '{scene.get('kamera')}' unbekannt")
        total_words += words(scene.get("voice", ""))
        if i == 0 and words(scene.get("voice", "")) > 10:
            errors.append(f"{sid}: Hook hat mehr als 10 Woerter")

    if scenes and not 145 <= total_words <= 230:
        errors.append(f"Sprechtext hat {total_words} Woerter, erlaubt sind 145-230")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print("Aufruf: validate_scene.py <folge.json>")
        return 1
    errors = validate(Path(sys.argv[1]))
    if errors:
        print("FEHLER:")
        for e in errors:
            print(" -", e)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
