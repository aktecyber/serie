#!/usr/bin/env python3
"""Prueft eine Folge (Format 2, schema/scene_format.md): Technik, Bildmuster, Dramaturgie, Neuheit.

  python3 scripts/validate_scene.py story/episodes/EP02.json     Exit 0 = ok, 1 = Fehler (Liste)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FIGUREN = {"mika", "brandt", "dorf", "kind", "menge", "falsch"}
SPRECHER = {"erzaehler", "brandt", "rohr4"}
BLICK = {"links", "rechts", "kamera", "hoch", "runter", "zurueck"}
ROHR = {"zu", "augen", "finger", "raus"}
UEBERGANG = {"zurueck", "schwarz", "wisch"}
SZENE = {"id", "ort", "text", "sprecher", "tempo", "spannung", "figuren", "requisiten", "beats", "uhr", "puls", "vor", "nach", "dauer", "kamera", "ziel", "licht",
         "rohr4", "wetter", "nebel", "uebergang", "filter", "filter_name", "untertitel", "ohne_anzeige"}
BEAT = {"bei", "plus", "wer", "pose", "mimik", "blick", "nach", "haelt", "lampe", "sichtbar", "gleichzeitig", "kamera", "ziel", "gleiten", "halten", "fahrt",
        "einblendung", "effekt", "dauer", "licht", "rohr4", "sfx", "uhr", "puls", "spannung"}
PFLICHT_INSERT = {"regel": ["text"], "handy": ["nachrichten"], "uhr": ["von", "bis"], "zahl": ["wert"], "foto": ["figuren"], "funk": [], "funk_leer": []}


def _listen():
    from render import figuren, orte, regie, ton
    from render.dinge import TYPEN
    return {"orte": set(orte.REGISTRY), "anker": {k: set(v.anker) | ({"rohr4"} if v.rohr4 else set()) for k, v in orte.REGISTRY.items()},
            "rohr4": {k for k, v in orte.REGISTRY.items() if v.rohr4}, "posen": set(figuren.POSEN), "mimik": set(figuren.MIMIK), "dinge": set(figuren.GEGENSTAENDE),
            "inserts": set(TYPEN), "kameras": set(regie.KAMERAS), "effekte": set(regie.EFFEKTE), "licht": set(regie.LICHT), "sfx": set(ton.EFFEKTE)}


def inventar(ep):
    inv = {"orte": [], "posen": set(), "mimik": set(), "inserts": [], "aktionen": 0, "schnitte": 0, "erster": None}
    for s in ep.get("szenen", []):
        inv["orte"].append(s.get("ort"))
        for f in s.get("figuren", []) or []:
            inv["posen"].add(f.get("pose", "steht"))
            inv["mimik"].add(f.get("mimik", "neutral"))
        for b in s.get("beats", []) or []:
            inv["aktionen"] += 1
            inv["schnitte"] += "kamera" in b
            if "pose" in b:
                inv["posen"].add(b["pose"])
            if "mimik" in b:
                inv["mimik"].add(b["mimik"])
            if b.get("einblendung"):
                inv["inserts"].append(b["einblendung"].get("typ"))
    inv["erster"] = inv["orte"][0] if inv["orte"] else None
    return inv


def technik(ep):
    from render import regie
    L, err = _listen(), []

    def e(sid, m):
        err.append(f"{sid}: {m}")
    if ep.get("format") != 2:
        return ["Feld 'format' muss 2 sein"]
    for k in ("folge", "titel", "nacht", "szenen", "wahl"):
        if not ep.get(k):
            err.append(f"Feld '{k}' fehlt")
    if err:
        return err
    o = ep["wahl"].get("optionen", [])
    if len(o) != 2 or any(not isinstance(x, dict) or not x.get("text") for x in o) or not ep["wahl"].get("frage"):
        err.append("wahl: 'frage' und genau zwei 'optionen' mit 'text' noetig")
    for x in o:
        if isinstance(x, dict) and len(x.get("text", "").split()) > 6:
            err.append(f"wahl: Option '{x['text']}' hat mehr als 6 Woerter")
    ids = set()
    for s in ep["szenen"]:
        sid = s.get("id", "?")
        if sid in ids:
            e(sid, "Szenen-id doppelt")
        ids.add(sid)
        for k in set(s) - SZENE:
            e(sid, f"unbekanntes Feld '{k}'")
        ort = s.get("ort")
        if ort not in L["orte"]:
            e(sid, f"Ort '{ort}' unbekannt")
            continue
        if not s.get("text") and not s.get("dauer"):
            e(sid, "weder 'text' noch 'dauer'")
        if s.get("sprecher", "erzaehler") not in SPRECHER:
            e(sid, f"Sprecher '{s['sprecher']}' unbekannt")
        if s.get("tempo", "normal") not in ("ruhig", "normal", "schnell"):
            e(sid, "tempo: ruhig, normal oder schnell")
        if s.get("uebergang") and s["uebergang"] not in UEBERGANG:
            e(sid, f"Uebergang '{s['uebergang']}' unbekannt")
        if re.search(r"\d", s.get("text", "")):
            e(sid, "Zahlen im gesprochenen Text ausschreiben (drei Uhr zwoelf)")
        fids = set()
        for f in s.get("figuren", []) or []:
            if f.get("wer") not in FIGUREN:
                e(sid, f"Figur '{f.get('wer')}' unbekannt")
            fids.add(f.get("id") or f.get("wer"))
            if f.get("wer") == "menge":
                fids |= {f"{f.get('id', 'menge')}{i}" for i in range(int(f.get("n", 7)))}
        rids = {r.get("id", r.get("typ")) for r in s.get("requisiten", []) or []}
        for r in s.get("requisiten", []) or []:
            if r.get("typ") not in L["dinge"]:
                e(sid, f"Requisit '{r.get('typ')}' unbekannt")
        woerter = [(w, 0, 0) for w in s.get("text", "").replace("|", " ").split()]
        cur = 0
        for n, b in enumerate([{"_kopf": 1, **{k: s[k] for k in ("licht", "rohr4", "kamera", "ziel") if k in s}}] + list(s.get("beats", []) or []) + [dict(f, _fig=1) for f in s.get("figuren", []) or []]):
            wo = f"{sid} Beat {n}"
            if "_kopf" not in b and "_fig" not in b:
                for k in set(b) - BEAT:
                    e(wo, f"unbekanntes Feld '{k}'")
                bei = b.get("bei", "start")
                if bei not in ("start", "ende"):
                    k = regie.finde(woerter, bei, cur)
                    if k is None:
                        e(wo, f"Wortanker '{bei}' steht nicht im Text")
                    elif k < cur:
                        e(wo, f"Wortanker '{bei}' kommt im Text vor dem vorigen Beat: Beats nach Textreihenfolge sortieren")
                    else:
                        cur = k
                if b.get("wer") and b["wer"] not in fids | rids:
                    e(wo, f"'{b['wer']}' ist nicht in der Szene")
            for feld, menge in (("pose", L["posen"]), ("mimik", L["mimik"]), ("blick", BLICK), ("kamera", L["kameras"]), ("effekt", L["effekte"]), ("licht", L["licht"]), ("rohr4", ROHR)):
                if b.get(feld) is not None and b[feld] not in menge:
                    e(wo, f"{feld} '{b[feld]}' unbekannt, erlaubt: {', '.join(sorted(menge))}")
            if b.get("haelt") and b["haelt"] not in L["dinge"]:
                e(wo, f"haelt '{b['haelt']}' unbekannt")
            if b.get("rohr4") and ort not in L["rohr4"]:
                e(wo, f"rohr4 gibt es am Ort {ort} nicht (nur {', '.join(sorted(L['rohr4']))})")
            if b.get("ziel") and b["ziel"] not in fids | rids | L["anker"][ort]:
                e(wo, f"Kameraziel '{b['ziel']}' unbekannt (Figuren, Requisiten oder Anker {', '.join(sorted(L['anker'][ort]))})")
            for x in ([b["sfx"]] if isinstance(b.get("sfx"), str) else b.get("sfx") or []):
                if x.split("*")[0] not in L["sfx"]:
                    e(wo, f"Geraeusch '{x}' unbekannt")
            i = b.get("einblendung")
            if i:
                if i.get("typ") not in L["inserts"]:
                    e(wo, f"Einblendung '{i.get('typ')}' unbekannt")
                else:
                    for k in PFLICHT_INSERT[i["typ"]]:
                        if not i.get(k):
                            e(wo, f"Einblendung {i['typ']}: '{k}' fehlt")
    return err


def dramaturgie(ep, pfad):
    """Harte Regeln fuer Aufbau, Dichte und Neuheit. Werte: stil/stellschrauben.json."""
    from render import look
    m, inv, err = look.muster(), inventar(ep), []
    sk = json.loads((ROOT / "stil" / "stellschrauben.json").read_text(encoding="utf-8")).get("skript", {})
    sz = ep["szenen"]
    text = " ".join(s.get("text", "") for s in sz).replace("|", " ")
    n = len(text.split())
    w = sk.get("sprechwoerter", {})
    if not w.get("min", 150) <= n <= w.get("max", 280):
        err.append(f"{n} gesprochene Woerter, erlaubt sind {w.get('min', 150)}-{w.get('max', 280)}")
    hook = re.split(r"[.!?|]", sz[0].get("text", ""))[0].split()
    if len(hook) > sk.get("hook_max_woerter", {}).get("wert", 7):
        err.append(f"Erster Satz hat {len(hook)} Woerter, erlaubt sind {sk.get('hook_max_woerter', {}).get('wert', 7)}")
    figs = {f.get("id") or f.get("wer") for f in sz[0].get("figuren", []) or []} | {r.get("id", r.get("typ")) for r in sz[0].get("requisiten", []) or []}
    erste = [b for b in sz[0].get("beats", []) if b.get("bei", "start") == "start"]
    if not any(b.get("einblendung") or b.get("rohr4") for b in erste) and any(b.get("kamera") and b.get("ziel") and b["ziel"] not in figs for b in erste):
        err.append("Erstes Bild zeigt nur einen leeren Ort: Figur, Gegenstand oder Einblendung ins erste Bild")
    erz = [s for s in sz if s.get("sprecher", "erzaehler") == "erzaehler"]
    if not any(re.search(r"\b(du|dein|deine|deinen|deiner|dich|dir)\b", s.get("text", ""), re.I) for s in sz[:2]):
        err.append("Die ersten zwei Szenen sprechen den Zuschauer nicht mit du/dein an")
    if any(re.search(r"\b(ich|mein|meine|mich|mir)\b", s.get("text", ""), re.I) for s in erz):
        err.append("Erzaehler sagt ich/mein: die Serie wird in der Du-Form erzaehlt")
    lang = [x for s in erz for x in re.split(r"[.!?|]", s.get("text", "")) if len(x.split()) > 13]
    if lang:
        err.append(f"{len(lang)} Saetze mit mehr als 13 Woertern: kuerzen")
    if not any((b.get("einblendung") or {}).get("typ") == "regel" for s in sz for b in s.get("beats", [])):
        err.append("Keine Regel-Einblendung")
    if not all("uhr" in s or any("uhr" in b for b in s.get("beats", [])) for s in sz[:1]) or not any("puls" in s or any("puls" in b for b in s.get("beats", [])) for s in sz[-3:]):
        err.append("Uhr (erste Szene) und Puls (Ende) muessen gesetzt sein")
    for ist, soll, was in ((len(set(inv["orte"])), m["orte_min"], "verschiedene Orte"), (inv["aktionen"], m["aktionen_min"], "Beats"),
                           (len(inv["inserts"]), m["einblendungen_min"], "Einblendungen"), (len(inv["mimik"]), m["mimik_min"], "Gesichtsausdruecke")):
        if ist < soll:
            err.append(f"Muster: {ist} {was}, verlangt sind {soll}")
    leer = [s["id"] for s in sz if len(s.get("text", "").split()) > 7 and len(s.get("beats", [])) < 3]
    if leer:
        err.append("Szenen mit zu wenig Handlung (unter 3 Beats): " + ", ".join(leer))
    if not [x for x in ep.get("neu", []) if str(x).strip()]:
        err.append("Feld 'neu' fehlt: was ist in dieser Folge neu?")
    vor = Path(pfad).parent / f"EP{int(ep['folge']) - 1:02d}.json"
    if vor.exists():
        v = json.loads(vor.read_text(encoding="utf-8"))
        if v.get("format") == 2:
            pv = inventar(v)
            neu = len(set(inv["orte"]) - set(pv["orte"]))
            if neu < m["neue_orte_min"]:
                err.append(f"Neuheit: nur {neu} Orte, die in der Vorfolge nicht vorkamen, verlangt sind {m['neue_orte_min']}")
            if inv["erster"] == pv["erster"]:
                err.append("Neuheit: erste Szene spielt am selben Ort wie die der Vorfolge")
    return err


def pruefe(pfad):
    ep = json.loads(Path(pfad).read_text(encoding="utf-8"))
    err = technik(ep)
    return err or dramaturgie(ep, pfad)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    err = pruefe(sys.argv[1])
    if err:
        print("FEHLER:\n- " + "\n- ".join(err))
        raise SystemExit(1)
    print("OK")


if __name__ == "__main__":
    main()
