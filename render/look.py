"""Look-Stellschrauben (Optik/Technik) aus stil/stellschrauben.json, Abschnitt "look".

Fehlt die Datei oder ein Wert, gelten die Standardwerte (= bisheriges Aussehen). Werte werden auf min/max begrenzt.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "untertitel_y": (0.667, 0.40, 0.85),       # Hoehe der Untertitel als Anteil der Bildhoehe
    "untertitel_groesse": (124, 64, 150),      # groesste Schriftgroesse in px
    "schnittlaenge_faktor": (1.0, 0.6, 1.5),   # Vielfaches der Schnittlaenge (kleiner = schnellere Schnitte)
    "zoom_ruck": (0.05, 0.0, 0.12),            # Staerke des kurzen Zooms beim Schnitt
    "nebel": (1.0, 0.0, 1.6),                  # Nebelstaerke
    "korn": (1.0, 0.0, 2.0),                   # Filmkorn
}


def load(path=None):
    p = Path(path) if path else ROOT / "stil" / "stellschrauben.json"
    try:
        raw = json.loads(p.read_text(encoding="utf-8")).get("look", {})
    except (OSError, ValueError):
        raw = {}
    out = {}
    for k, (d, lo, hi) in DEFAULTS.items():
        v = raw.get(k, {}).get("wert", d) if isinstance(raw.get(k), dict) else d
        try:
            v = float(v)
        except (TypeError, ValueError):
            v = d
        out[k] = min(max(v, lo), hi)
    return out


MUSTER = {"orte_min": 5, "requisiten_min": 3, "posen_min": 4, "kameras_min": 3,
          "einblendungen_min": 3, "menge_min": 1, "neue_orte_min": 2}
TON = {"raumton": (1.0, 0.0, 2.0), "effekte": (1.0, 0.3, 1.6), "bass": (1.0, 0.0, 1.6)}


def _section(name, path=None):
    p = Path(path) if path else ROOT / "stil" / "stellschrauben.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get(name, {})
    except (OSError, ValueError):
        return {}


def muster(path=None):
    raw, out = _section("muster", path), {}
    for k, d in MUSTER.items():
        e = raw.get(k) if isinstance(raw.get(k), dict) else {}
        try:
            v = int(e.get("wert", d))
        except (TypeError, ValueError):
            v = d
        out[k] = min(max(v, int(e.get("min", 0))), int(e.get("max", 99)))
    return out


def ton(path=None):
    raw, out = _section("ton", path), {}
    for k, (d, lo, hi) in TON.items():
        try:
            v = float((raw.get(k) or {}).get("wert", d))
        except (TypeError, ValueError):
            v = d
        out[k] = min(max(v, lo), hi)
    return out
