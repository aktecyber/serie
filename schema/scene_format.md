# Szenen-JSON (eine Datei pro Folge)

```json
{
  "series": "Serienname",
  "episode": 1,
  "title": "Kurztitel",
  "scenes": [
    {
      "id": "s01",
      "background": "schaltraum",
      "characters": [{"sprite": "mika", "x": 0.5, "anim": "idle"}],
      "overlays": [{"type": "regel_karte", "nummer": 1, "text": "Antworte nie, wenn das Funkgerät deinen Namen sagt."}],
      "voice": "Gesprochener Satz in dieser Szene.",
      "sfx": ["ping"],
      "seconds": 5
    }
  ],
  "cta": {"question": "Wie geht es weiter?", "options": ["Option A", "Option B"]}
}
```

## Pflichtfelder
- Folge: `series`, `episode`, `title`, `scenes` (mindestens 6), `cta` mit genau 2 Optionen.
- Szene: `id` (eindeutig), `background` (aus `backgrounds.json`), `voice`, `seconds` (2–20).
- Optional: `characters`, `overlays`, `sfx`.

## Overlay-Typen
`text`, `regel_karte`, `zaehler`, `funk`, `wahl_rad`. Der Renderer implementiert sie nach und nach (siehe `stil/stil.md`).

## Grenzen
- Hook (`voice` der ersten Szene): höchstens 10 Wörter.
- Gesamte Sprechtext: 150–260 Wörter (ca. 60–100 Sekunden).

# Optionale Szenenfelder (Renderer)
- `tempo`: ruhig | normal | schnell (Schnittlaenge 3,0 / 2,4 / 1,5 s)
- `licht`: unruhig (Flackern)
- `sprecher`: mika | brandt (Stimmfilter)
- Folgenfeld `nacht`: Zaehler "NACHT nn/100" oben im Bild
