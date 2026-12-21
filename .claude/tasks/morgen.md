# Aufgabe: Morgen-Ablauf Nachtschicht 100 (taeglich 07:00 Europa/Berlin, geplante Claude-Aufgabe)

Du arbeitest allein, niemand schaut zu. Entscheide selbst, frage nicht nach. Ergebnis ist immer eine Datei oder ein Commit.
Halte `.claude/CLAUDE.md` ein (oeffentliches Repo: keine Zugangsdaten, keine Sprechtexte kommender Folgen in Logs).
Existiert im Repo (nach `git pull`) die Datei `aufgabe/probelauf.flag`, gilt **nur Abschnitt 8**: nichts wird hochgeladen oder veraendert ausser `data/probelauf.json`, und die Flag-Datei wird am Ende geloescht (`git rm`, committen, pushen). Das gilt vor allen anderen Pruefungen, auch vor 0.4.

## 0. Vorbereiten
1. Repo `aktecyber/serie` sicherstellen (falls nicht vorhanden: add_repo mit access "push", dann klonen). `git pull --rebase origin main`.
2. Abhaengigkeiten, falls fehlend:
   `apt-get update -qq && apt-get install -y -qq espeak-ng ffmpeg libcairo2`
   `pip install --break-system-packages -q cairocffi opencv-python-headless numpy Pillow soundfile huggingface_hub requests`
   `pip install --break-system-packages -q torch --index-url https://download.pytorch.org/whl/cpu`
   `pip install --break-system-packages -q "git+https://github.com/semidark/misaki.git@6d252a2e02f3b030f22f56686f1a73786c16ffc8" "git+https://github.com/semidark/kokoro.git"`
3. Lies: `.claude/CLAUDE.md`, `story/bible.md`, `story/state.json`, `story/recap.md`, `stil/stimme.md`, `schema/scene_format.md`, `votes/published.json`, `votes/latest.json`, `data/stats.json`, `feedback/latest.md` und `wissen/viralitaet.md` (falls vorhanden). Sonst nichts.
4. Heute (Europa/Berlin) schon eine Folge hochgeladen (letzter Eintrag in `votes/published.json`, nicht ersetzt, `time` ist von heute): nichts tun, Bericht "bereits erledigt".

## 1. Lage bestimmen
`last` = letzter nicht ersetzter Eintrag in `votes/published.json`. `data/stats.json` muss zu `last.video_id` passen und von heute sein, sonst: nichts tun, Bericht "Statistik fehlt".
- `visible` = false (Video privat oder noch nicht freigeschaltet): nichts tun, Bericht "Video nicht oeffentlich" (der Nutzer schaltet Folge 1 selbst frei).
- `age_hours` < 10: zu frueh, nichts tun, Bericht.
- `views` >= 5000: **Fall ERFOLG**.
- `views` < 5000 und `state.versuche[<episode>]` < 3 (fehlt = 1): **Fall NEUFASSUNG**.
- `views` < 5000 und Versuche >= 3: **Fall WEITER** (Schwelle aufgegeben, damit die Serie nicht stehen bleibt; in `state.notes` vermerken).

## 2. Auswertung
Schreibe `feedback/latest.md` (max. 15 Zeilen): Aufrufe, Likes, Kommentare, Abstimmungsstand aus `votes/latest.json`, 3 konkrete Lehren fuer Hook, Tempo, Regel. Keine Namen, keine Kommentartexte.

## 3. Skript
Regeln fuer Aufbau, Figuren, Dateien und Pruefung wie in `.claude/tasks/tagesfolge.md`, Abschnitt 2, mit diesen Aenderungen: `publish_at` = **heute 09:00 Europa/Berlin** als UTC-ISO. Berechnung:
`python3 -c "from datetime import datetime;from zoneinfo import ZoneInfo;t=datetime.now(ZoneInfo('Europe/Berlin')).replace(hour=9,minute=0,second=0,microsecond=0);print(t.astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%dT%H:%M:%SZ'))"`
Ist es spaeter als 08:50 Berlin, lasse `publish_at` weg (dann geht das Video sofort online).
- **ERFOLG**: `votes/latest.json` auswerten (Gewinner anwenden, wie in tagesfolge.md Abschnitt 1), naechste Folge = `last_episode + 1`.
- **WEITER**: naechste Folge wie bei ERFOLG; ohne Gewinner waehle die spannendere Option.
- **NEUFASSUNG**: gleiche Folgennummer, gleiche zwei Optionen, gleicher Kern. Besser machen: neuer Hook (max. 8 Woerter, spricht den Zuschauer direkt an), Regelkarte in den ersten 8 Sekunden, erste Szene kuerzer, Titel im Muster "Verbot in Grossbuchstaben + Uhrzeit" (z. B. "Antworte NIEMALS, wenn ..."), ohne Spoiler. Nutze die Lehren aus Abschnitt 2. `story/episodes/EPnn.json` und `veroeffentlichung/EPnn.json` ueberschreiben.

## 4. Produzieren
`python3 scripts/produce.py story/episodes/EPnn.json veroeffentlichung/EPnn.json --no-push`
Schlaegt es fehl: Fehler lesen, als Techniker innerhalb von `techniker_guard.json` reparieren (nie `scripts/upload*`, `.github/workflows/upload*`, `.claude/CLAUDE.md`), einmal wiederholen. Danach noch Fehler: nichts hochladen und die alte Folge unveraendert lassen, Bericht mit Ursache.
Pruefe 3 Standbilder (`ffmpeg -ss ... -frames:v 1`): Figur sichtbar, Untertitel in der Mitte, kein "|" im Bild, Regelkarte lesbar.

## 5. Nur bei NEUFASSUNG: alte Folge auf privat
Das Video wurde in Abschnitt 4 erfolgreich erzeugt. Jetzt die alte Folge umkehrbar verstecken (loeschen gibt es nicht):
1. Worktree von HEAD, darin `aktion/aktion.json` mit `{"aktion": "privat", "video_id": "<last.video_id>", "grund": "unter 5000 Aufrufe, Neufassung"}`, `git add -f aktion`, committen, `git push -f origin HEAD:refs/heads/aktion`.
2. Warte bis zu 3 Minuten, bis der Branch `aktion` verschwunden ist (`git ls-remote origin refs/heads/aktion`). Dann `git fetch origin main` und pruefe, dass der alte Eintrag in `votes/published.json` `ersetzt: true` hat. Sonst: nicht hochladen, Bericht "Privat-Aktion fehlgeschlagen" (Actions-Log pruefen laesst der Nutzer).

## 6. Hochladen
`python3 scripts/produce.py story/episodes/EPnn.json veroeffentlichung/EPnn.json --nur-uebergabe`
Warte bis zu 10 Minuten: `git fetch origin main` und pruefe, ob `votes/published.json` die neue Folge (neue `video_id`) enthaelt. Ohne Eintrag: Bericht "Upload nicht bestaetigt".

## 7. Abschluss
`story/state.json` aktualisieren: `last_episode`, `open_decision` (die zwei Optionen), `relationships`, `notes`, `versuche` (bei NEUFASSUNG um 1 erhoehen, bei neuer Folge `{"<nr>": 1}` setzen). `story/recap.md` (3-5 Saetze, nur bereits Veroeffentlichtes). Dann `git pull --rebase origin main`, Folge-JSON, Veroeffentlichungs-JSON, `feedback/latest.md`, State und Recap committen und pushen (erst nach dem Upload; Spoiler-Schutz).
Bericht in 3 Zeilen: Fall (ERFOLG/NEUFASSUNG/WEITER), Folgennummer mit Aufrufen der Vorgaengerfolge, Upload-Status. Kein Sprechtext.

## 8. PROBELAUF (nur wenn im Auftrag)
Fuehre Abschnitt 0 komplett aus. Schreibe danach eine kurze Test-Folge `story/episodes/EP99.json` (nur lokal, nicht committen) mit Meta `veroeffentlichung/EP99.json`, validiere sie und produziere sie mit `--no-push`. Pruefe, ob `git push` nach `main` moeglich ist. Schreibe `data/probelauf.json` mit `{"ok": true/false, "schritte": {"installation": ..., "stimme_kokoro": ..., "render": ..., "push": ...}, "fehler": "...", "dauer_s": ...}` und pushe nur diese Datei. Kein Upload, keine Aktion, kein Aendern von State, Recap oder Veroeffentlichungsliste.
