# Nachtschicht 100 – automatische Story-Videos

Vollautomatische deutsche Regeln-Horror-Serie in dunkler 2D-Silhouetten-Optik (Hochformat 1080x1920). Läuft ohne PC auf GitHub Actions.

## Ablauf pro Folge
1. **Story-Agent** (Opus) liest `story/bible.md` und `story/state.json`, plant die Folge und das Cliffhanger-Ende.
2. **Schreib-Agent** (Sonnet) schreibt `story/episodes/EPxx.json` (Szenen-JSON, Format: `schema/scene_format.md`).
3. **Check-Agent** (Haiku) und `scripts/validate_scene.py` prüfen das JSON (Pflichtfelder, Wortzahl, erlaubte Hintergründe).
4. **Render** (Actions, `render.yml`): Silhouetten-Szenen (cairo, OpenCV), Piper-Stimme, Whisper-Untertitel, Sound, ffmpeg.
5. **Upload**: noch nicht eingebaut. Kommt erst nach Freigabe (Vorschau mit Stopp-Knopf, wie bei AkteCyber).

## Token-Regel (Modell-Stufen)
| Aufgabe | Modell |
|---|---|
| Story-Bibel, Folgenplan, Cliffhanger, Abnahme | opus |
| Folgen-JSON, Engine-Code, Grafik | sonnet |
| JSON-Prüfung, Formatierung, Dateiarbeit | haiku |

Die Agents stehen in `.claude/agents/`. Aufbau angelehnt an das MIT-Projekt tokentrim (siehe `THIRD_PARTY.md`).

## Öffentliches Repo
Das Repo ist öffentlich (Actions-Minuten kostenlos). Dafür gilt: keine Geheimnisse in Dateien, Folgen erst am Veröffentlichungstag pushen. Details in `.claude/CLAUDE.md`.

## Status
Thema, Stil und Stimme festgelegt (siehe `story/bible.md`, `stil/stil.md`, `stil/stimme.md`). Offen: Renderer, Stimmtest, Upload, Serienname prüfen.
