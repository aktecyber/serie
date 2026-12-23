#!/usr/bin/env python3
"""Misst eine Folge gegen die Zielwerte (strenger als der Validator) und nennt Maengel, wichtigste zuerst.

  python3 scripts/qualitaet.py story/episodes/EP01.json [--out feedback/qualitaet.json] [--stimme]
Mit --stimme zaehlen die echten Sprechzeiten, sonst Schaetzwerte."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# Wert: (Vergleich, Ziel, was zu tun ist)
ZIEL = {
    "hook_woerter": ("<=", 7, "Ersten Satz kuerzen, Gefahr sofort nennen"),
    "erste_aktion_s": ("<=", 1.6, "In den ersten Sekunden muss im Bild etwas passieren"),
    "laengste_einstellung_s": ("<=", 4.2, "Zu lange ohne Schnitt: Kamera-Beat ergaenzen"),
    "sek_pro_schnitt": ("<=", 2.6, "Mehr Kamera-Beats"),
    "sek_pro_aktion": ("<=", 1.1, "Mehr Beats: Mimik, Pose, Geraeusch genau auf dem Wort"),
    "regel_ab_s": ("<=", 28, "Regel frueher zeigen"),
    "einblendungen": (">=", 5, "Mehr grosse Einblendungen (Funk, Zettel, Zahl, Handy, Foto)"),
    "orte": (">=", 6, "Mehr Ortswechsel"),
    "mimik": (">=", 7, "Mehr verschiedene Gesichtsausdruecke"),
    "posen": (">=", 9, "Mehr verschiedene Posen"),
    "puls_spanne": (">=", 60, "Puls muss im Lauf der Folge deutlich steigen"),
    "spannung_max": (">=", 3, "Hoehepunkt mit spannung 3 fehlt"),
    "stille_momente": (">=", 1, "Vor dem groessten Schreck eine Stille (effekt stille)"),
    "dauer_s": (">=", 75, "Zu kurz"),
    "dauer_s_max": ("<=", 125, "Zu lang: Saetze streichen"),
}


def pruefe(ep, stimme=False):
    import validate_scene as V
    from render import regie
    plan, inv = regie.plane(ep, stimme=stimme), V.inventar(ep)
    ende = plan["total"]
    cams = sorted({round(p["t0"] + b["t"], 2) for p in plan["szenen"] for b in p["beats"] if "kamera" in b} | {ende})
    fenster = [(p["t0"] + b["t"], p["t0"] + b["bis"]) for p in plan["szenen"] for b in p["beats"] if b.get("einblendung")]
    luecken = [b - a for a, b in zip(cams, cams[1:]) if b < plan["szenen"][-1]["t0"] + 0.1 and not any(x < b and y > a for x, y in fenster)]
    aktionen = [p["t0"] + b["t"] for p in plan["szenen"][:-1] for b in p["beats"] if set(b) & {"wer", "einblendung", "effekt", "rohr4", "sfx"} or "kamera" in b]
    regel = [p["t0"] + b["t"] for p in plan["szenen"] for b in p["beats"] if (b.get("einblendung") or {}).get("typ") == "regel"]
    spann = [float(s.get("spannung", 1)) for s in ep["szenen"]] + [float(b["spannung"]) for s in ep["szenen"] for b in s.get("beats", []) if "spannung" in b]
    w = {"hook_woerter": len(re.split(r"[.!?|]", ep["szenen"][0].get("text", ""))[0].split()), "erste_aktion_s": round(min([a for a in aktionen if a > 0.05] or [99]), 2),
         "laengste_einstellung_s": round(max(luecken or [0]), 1), "sek_pro_schnitt": round(ende / max(1, len(cams)), 2), "sek_pro_aktion": round(ende / max(1, len(aktionen)), 2),
         "regel_ab_s": round(regel[0], 1) if regel else None, "einblendungen": len(inv["inserts"]), "orte": len(set(inv["orte"])), "mimik": len(inv["mimik"]), "posen": len(inv["posen"]),
         "puls_spanne": round(float(plan["puls"].max() - plan["puls"].min())), "spannung_max": max(spann), "stille_momente": len(plan["stille"]), "dauer_s": round(ende, 1)}
    m = []
    for k, (op, z, rat) in ZIEL.items():
        v = w.get("dauer_s" if k == "dauer_s_max" else k)
        if v is None or (op == ">=" and v < z) or (op == "<=" and v > z):
            m.append({"wert": k, "ist": v, "soll": f"{op} {z}", "tun": rat})
    return {"werte": w, "maengel": m}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--out")
    ap.add_argument("--stimme", action="store_true")
    a = ap.parse_args()
    s = json.dumps(pruefe(json.loads(Path(a.episode).read_text(encoding="utf-8")), a.stimme), ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(s, encoding="utf-8")
    print(s)


if __name__ == "__main__":
    main()
