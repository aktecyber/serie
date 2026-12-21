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
`text`, `regel_karte`, `funk`, `wahl_rad`, dazu:
- `zahl`: grosse Einsatz-Zahl, z. B. `{"type":"zahl","wert":"03:12","zeile":"Um drei Uhr zwoelf"}`
- `funk_display`: Anzeige des Funkgeraets, `{"type":"funk_display","zeit":"03:12","kennung":"Leitstelle","akku":0.2,"signal":2}`
- `nachricht`: Handy-Nachricht, `{"type":"nachricht","absender":"Leitstelle","text":"Alles in Ordnung bei Ihnen?"}`
Der Zaehler "NACHT nn/100" kommt automatisch ueber das Folgenfeld `nacht`.

## Grenzen
- Hook (`voice` der ersten Szene): höchstens 10 Wörter.
- Gesamte Sprechtext: 150–260 Wörter (ca. 60–100 Sekunden).

# Optionale Szenenfelder (Renderer)
- `tempo`: ruhig | normal | schnell (Schnittlaenge 3,0 / 2,4 / 1,5 s)
- `licht`: unruhig (Flackern)
- `sprecher`: mika | brandt (Stimmfilter)
- Folgenfeld `nacht`: Zaehler "NACHT nn/100" oben im Bild

- `kamera`: weit | normal | nah | tief | schwenk (Zoom, Hoehe und Schwenk der Kamera in der Szene; sinnvoll wechseln)
