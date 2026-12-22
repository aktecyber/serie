"""Mechanische Qualitaetspruefung einer Folge gegen die Zielwerte (Referenz-Niveau). Gibt Maengel als Liste aus.
Aufruf: python3 scripts/qualitaet.py story/episodes/EP01.json [--out feedback/qualitaet.json]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

WPS = 1.77  # gesprochene Woerter pro Sekunde inkl. Pausen (EP01: 157 Woerter = 89 s)


def pruefe(ep: dict) -> dict:
    import validate_scene as V
    sc = ep.get("scenes", [])
    inv = V._inventar(ep)
    w = [len(s.get("voice", "").replace("|", " ").split()) for s in sc]
    total = sum(w)
    dauer = total / WPS
    t, regel_t = 0.0, None
    for s, n in zip(sc, w):
        if regel_t is None and any(o.get("type") == "regel_karte" for o in s.get("overlays", []) or []):
            regel_t = t
        t += n / WPS
    n_req = sum(len(s.get("requisiten", []) or []) for s in sc)
    n_over = sum(1 for s in sc for o in s.get("overlays", []) or [] if o.get("type") != "text")
    hook = w[0] if w else 0
    werte = {"szenen": len(sc), "woerter": total, "dauer_s": round(dauer), "orte": len(inv["orte"]), "posen": len(inv["posen"]),
             "requisiten": n_req, "kameras": len(inv["kameras"]), "einblendungen": n_over, "menge_szenen": inv["menge"],
             "hook_woerter": hook, "sek_pro_szene": round(dauer / max(len(sc), 1), 1),
             "regelkarte_ab_s": None if regel_t is None else round(regel_t, 1)}
    ziel = [("szenen", ">=", 11), ("dauer_s", ">=", 85), ("orte", ">=", 6), ("posen", ">=", 5), ("requisiten", ">=", 4),
            ("kameras", ">=", 4), ("einblendungen", ">=", 4), ("menge_szenen", ">=", 1), ("hook_woerter", "<=", 8),
            ("sek_pro_szene", "<=", 9)]
    maengel = []
    for k, op, z in ziel:
        v = werte[k]
        if (op == ">=" and v < z) or (op == "<=" and v > z):
            maengel.append({"wert": k, "ist": v, "soll": f"{op} {z}"})
    if werte["regelkarte_ab_s"] is None or werte["regelkarte_ab_s"] > 12:
        maengel.append({"wert": "regelkarte_ab_s", "ist": werte["regelkarte_ab_s"], "soll": "<= 12"})
    return {"werte": werte, "maengel": maengel}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--out")
    a = ap.parse_args()
    r = pruefe(json.loads(Path(a.episode).read_text(encoding="utf-8")))
    s = json.dumps(r, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(s, encoding="utf-8")
    print(s)


if __name__ == "__main__":
    main()
