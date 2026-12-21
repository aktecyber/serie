# Stil der Serie

Entscheidung auf Grundlage der vidIQ-Recherche vom 21.12.2026 (TikTok/Reels, deutsche und englische Regeln-Horror-Serien). Kein Pixel-Art. Gewählt: dunkle, flache 2D-Silhouetten-Optik, weil sie im deutschen Horror-Segment am häufigsten vorkommt, per Code erzeugbar ist und zum Thema passt. Nicht belegt: ob genau diese Optik besser läuft als andere 2D-Stile. Test über die ersten 5–6 Folgen.

## Bildwelt
- Flache Vektor-Silhouetten (Scherenschnitt-Look) mit genau einer Lichtquelle pro Bild (Lampe, Taschenlampe, Monitor). Rest im Dunkel.
- 3 Ebenen mit Parallax (Hintergrund, Mitte, Vordergrund), dazu Nebelbänder, Filmkorn und Vignette.
- Figuren: Umrisse ohne Gesicht, nur Augenlicht oder Helmlampe. Rohr 4 nie vollständig, nur Umriss, Augenlicht, Geräusch.
- Rendern mit cairo (`cairocffi`) und OpenCV, keine 3D-Software, keine KI-Bilder.

## Farben
| Verwendung | Farbe |
|---|---|
| Tiefes Dunkel | `#0B1220` |
| Mittelton | `#16233A` |
| Nebel | `#2A3B55` |
| Warmes Licht | `#FFB347` |
| Gefahr / Regelbalken | `#D7263D` |
| Text | `#F2F2F2` |

## Bewegung und Schnitt
- Schnitt alle 2–3 Sekunden, dazwischen langsame Kamerafahrt (Push-in) und kurzer Zoom-Ruck beim Schnitt.
- Bei Spannung Schnitte etwas länger, bei Schreck kurz und hart.
- 1080x1920, 30 fps, Safe-Zone 130 px links und rechts.

## Untertitel
- Wortweise, höchstens 3 Wörter gleichzeitig, groß, in der Bildmitte.
- Aktuelles Wort in Lampenorange `#FFB347`, Regeln und Warnwörter in Rot.
- Zeiten aus der fertigen Tonspur (Whisper), Text aus dem Skript.

## Overlays
- `regel_karte`: großer Zettel mit Regelnummer und rotem Balken, ploppt auf.
- `zaehler`: "NACHT 07/100" oben.
- `funk`: Wellenlinie bei Funkverkehr, dazu Rauschen.
- `wahl_rad`: Auswahl-Rad als Einstieg und für Abstimmungs-Sequenz am Ende.
- `text`: einzelne Wörter oder kurze Sätze als Bildtext.

## Ton
- Dunkle Musik leise, ein Drone und tiefe Töne, Soundeffekte (Knarren, Wasser, Metall), Stille vor dem Cliffhanger.
- Sprecher laut vor Musik, Lautstärkeabgleich mit FFmpeg.
- Sound-Effekte nur aus freien Quellen (CC0), siehe `THIRD_PARTY.md`.
