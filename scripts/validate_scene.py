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
PROPS = {"funkgeraet", "handy", "zettel", "tuer_spalt", "leuchte", "schluessel", "foto", "kerze"}
POSEN = {"steht", "geht", "rennt", "hockt", "zeigt", "weicht", "lauscht", "zittert", "greift"}
FIGUREN = {"mika", "brandt", "dorf", "menge", "rohr4"}
KAMERAS = {"weit", "normal", "nah", "tief", "schwenk"}


def _pool():
    bg = set(json.loads((ROOT / "schema" / "backgrounds.json").read_text(encoding="utf-8"))["backgrounds"])
    return bg


def _inventar(data: dict) -> dict:
    inv = {"erste": None, "orte": set(), "props": set(), "overlays": set(), "figuren": set(), "posen": set(), "kameras": set(), "menge": 0}
    for s in data.get("scenes", []):
        inv["orte"].add(s.get("background"))
        inv["kameras"].add(s.get("kamera", "normal"))
        for ch in s.get("characters", []) or []:
            inv["figuren"].add(ch.get("sprite"))
            if ch.get("sprite") == "menge":
                inv["menge"] += 1
            if ch.get("sprite") != "rohr4":
                inv["posen"].add(ch.get("pose", "steht"))
        for p in s.get("requisiten", []) or []:
            inv["props"].add(p.get("typ"))
        for o in s.get("overlays", []) or []:
            inv["overlays"].add(o.get("type"))
    inv["erste"] = (data.get("scenes") or [{}])[0].get("background")
    return inv


def muster_fehler(data: dict, path: Path) -> list[str]:
    """Bildmuster (stil/stellschrauben.json, Abschnitt muster) und Neuheit gegenueber der Vorfolge. Ab Folge 2."""
    sys.path.insert(0, str(ROOT))
    from render import look
    m = look.muster()
    inv = _inventar(data)
    err = []
    n_req = sum(len(s.get("requisiten", []) or []) for s in data.get("scenes", []))
    n_over = sum(1 for s in data.get("scenes", []) for o in s.get("overlays", []) or [] if o.get("type") != "text")
    checks = [(len(inv["orte"]), m["orte_min"], "verschiedene Orte"), (n_req, m["requisiten_min"], "Requisiten"),
              (len(inv["posen"]), m["posen_min"], "verschiedene Posen"), (len(inv["kameras"]), m["kameras_min"], "Kameraarten"),
              (n_over, m["einblendungen_min"], "Einblendungen"), (inv["menge"], m["menge_min"], "Szenen mit Menge")]
    for have, need, what in checks:
        if have < need:
            err.append(f"Muster: {have} {what}, verlangt sind mindestens {need}")
    if not isinstance(data.get("neu"), list) or not [x for x in data["neu"] if str(x).strip()]:
        err.append("Neuheit: Feld 'neu' fehlt (Liste mit mindestens einem neuen Element der Geschichte)")
    prev = path.parent / f"EP{int(data.get('episode', 0)) - 1:02d}.json"
    if prev.exists():
        try:
            pv = _inventar(json.loads(prev.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pv = None
        if pv:
            frei = _pool() - pv["orte"]
            need = min(m["neue_orte_min"], len(frei))
            neu = len(inv["orte"] - pv["orte"])
            if neu < need:
                err.append(f"Neuheit: nur {neu} Orte, die in der Vorfolge nicht vorkamen, verlangt sind {need}")
            erste = data["scenes"][0].get("background") if data.get("scenes") else None
            if erste is not None and erste == pv["erste"]:
                err.append("Neuheit: erste Szene spielt am selben Ort wie die erste der Vorfolge")
            if inv["props"] and inv["props"] <= pv["props"] and (PROPS - pv["props"]):
                err.append("Neuheit: kein Requisit, das in der Vorfolge nicht vorkam")
    return err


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
    if scenes and isinstance(data.get("episode"), int) and data["episode"] >= 2:
        errors += muster_fehler(data, path)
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
