# Pixel-Serie – automatische Story-Videos

Vollautomatische Pixel-Art-Story-Serie (Hochformat 1080x1920). Läuft ohne PC auf GitHub Actions.

## Ablauf pro Folge
1. **Story-Agent** (Opus) liest `story/bible.md` und `story/state.json`, plant die Folge und das Cliffhanger-Ende.
2. **Schreib-Agent** (Sonnet) schreibt `story/episodes/EPxx.json` (Szenen-JSON, Format: `schema/scene_format.md`).
3. **Check-Agent** (Haiku) und `scripts/validate_scene.py` prüfen das JSON (Pflichtfelder, Wortzahl, erlaubte Hintergründe).
4. **Render** (Actions, `render.yml`): Pixel-Szenen, Stimme, Whisper-Untertitel, Sound, ffmpeg.
5. **Upload**: noch nicht eingebaut. Kommt erst nach Freigabe (Vorschau mit Stopp-Knopf, wie bei AkteCyber).

## Token-Regel (Modell-Stufen)
| Aufgabe | Modell |
|---|---|
| Story-Bibel, Folgenplan, Cliffhanger, Abnahme | opus |
| Folgen-JSON, Engine-Code, Sprites | sonnet |
| JSON-Prüfung, Formatierung, Dateiarbeit | haiku |

Die Agents stehen in `.claude/agents/`. Aufbau angelehnt an das MIT-Projekt tokentrim (siehe `THIRD_PARTY.md`).

## Öffentliches Repo
Das Repo ist öffentlich (Actions-Minuten kostenlos). Dafür gilt: keine Geheimnisse in Dateien, Folgen erst am Veröffentlichungstag pushen. Details in `.claude/CLAUDE.md`.

## Status
Grundgerüst. Offen: Thema und Serienname, Sprites, Renderer, Upload.
