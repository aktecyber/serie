# Nachtschicht 100 – automatische Story-Serie

Deutsche Regeln-Horror-Serie als Zeichentrick im Hochformat (1080x1920). 100 Nächte, die Zuschauer entscheiden per Kommentar, wie es weitergeht. Jedes Bild, jeder Ton und jede Figur entsteht aus dem Code in diesem Repo.

## Ablauf (ohne PC)
| Uhrzeit (Berlin) | Was | Wo |
|---|---|---|
| ca. 6:00 | Aufrufe, Analytics und Kommentare holen | GitHub Actions `votes.yml` |
| 7:00 | Auswerten, entscheiden, Folge schreiben, rendern, prüfen, übergeben | geplante Claude-Aufgabe, `.claude/tasks/morgen.md` |
| danach | Video hochladen, geplant für 9:00 | Actions `upload.yml` |
| nach 9:00 | Abstimmungs-Kommentar setzen | Actions `kommentar.yml` |

Unter 5.000 Aufrufen wird die Folge analysiert, verbessert und neu hochgeladen (bis zu 5 Fassungen, die vorige wird privat). Nach der fünften bleibt nur die beste öffentlich.

## Aufbau
- `render/regie.py` Zeitplan: Aktionen liegen auf dem gesprochenen Wort, automatische Schnitte, Uhr und Puls
- `render/figuren.py` Figuren mit Skelett, 22 Posen, 13 Gesichtsausdrücken, Gegenständen; Rohr 4
- `render/orte.py` 15 Orte mit Lichtquellen und beweglichen Details, `render/licht.py` Beleuchtung
- `render/dinge.py` große Einblendungen, `render/hud.py` Untertitel, Anzeige, Abstimmung
- `render/stimme.py` drei Stimmen mit Wortzeiten, `render/ton.py` Musik und Geräusche
- `render/engine.py` setzt alles zusammen

```
python3 scripts/validate_scene.py story/episodes/EP01.json    # Regeln
python3 scripts/qualitaet.py story/episodes/EP01.json         # Messwerte
python3 scripts/bildreihe.py story/episodes/EP01.json --out /tmp/reihe.png
python3 scripts/render_episode.py story/episodes/EP01.json --out out/EP01.mp4
python3 scripts/hoerprobe.py out/EP01.mp4 story/episodes/EP01.json
python3 -m unittest discover -s tests
```
Format: `schema/scene_format.md`. Welt und Figuren: `story/bible.md`. Stil: `stil/stil.md`.

## Öffentliches Repo
Keine Geheimnisse in Dateien, Folgen erst am Veröffentlichungstag. Details in `.claude/CLAUDE.md`. Lizenzen: `THIRD_PARTY.md`.
