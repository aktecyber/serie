"""Stellschrauben aus stil/stellschrauben.json, auf erlaubte Grenzen begrenzt."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# name: (Standard, min, max)
LOOK = {"untertitel_groesse": (118, 84, 140), "untertitel_y": (350, 300, 520), "schnittlaenge_faktor": (1.0, 0.6, 1.6),
        "zoom_ruck": (0.05, 0.0, 0.12), "nebel": (1.0, 0.0, 2.0), "helligkeit": (1.0, 0.75, 1.35)}
TON = {"musik": (1.0, 0.0, 1.8), "raumton": (1.0, 0.0, 2.0), "effekte": (1.0, 0.3, 1.6), "bass": (1.0, 0.0, 1.6)}
MUSTER = {"orte_min": 5, "aktionen_min": 60, "einblendungen_min": 4, "mimik_min": 6, "neue_orte_min": 2}


def _lade(abschnitt, path=None):
    p = Path(path) if path else ROOT / "stil" / "stellschrauben.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get(abschnitt, {})
    except (OSError, ValueError):
        return {}


def _werte(tab, roh):
    out = {}
    for k, (d, lo, hi) in tab.items():
        try:
            v = float((roh.get(k) or {}).get("wert", d))
        except (TypeError, ValueError, AttributeError):
            v = d
        out[k] = min(max(v, lo), hi)
    return out


def load(path=None):
    return _werte(LOOK, _lade("look", path))


def ton(path=None):
    return _werte(TON, _lade("ton", path))


def muster(path=None):
    roh, out = _lade("muster", path), {}
    for k, d in MUSTER.items():
        e = roh.get(k) if isinstance(roh.get(k), dict) else {}
        try:
            v = int(e.get("wert", d))
        except (TypeError, ValueError):
            v = d
        out[k] = min(max(v, int(e.get("min", 0))), int(e.get("max", 99)))
    return out
