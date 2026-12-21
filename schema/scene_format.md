# Szenen-JSON (eine Datei pro Folge)

```json
{
  "series": "Serienname",
  "episode": 1,
  "title": "Kurztitel",
  "scenes": [
    {
      "id": "s01",
      "background": "bedroom_night",
      "characters": [{"sprite": "hero", "x": 0.5, "anim": "idle"}],
      "overlays": [{"type": "text", "text": "Etwas Wichtiges"}],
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
`text`, `scoreboard`, `chat`, `check`, `counter`, `popup`. Der Renderer implementiert sie nach und nach.

## Grenzen
- Hook (`voice` der ersten Szene): höchstens 10 Wörter.
- Gesamte Sprechtext: 150–450 Wörter (ca. 60–180 Sekunden).
