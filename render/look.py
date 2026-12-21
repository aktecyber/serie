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
