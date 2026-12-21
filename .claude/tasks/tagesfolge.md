# Aufgabe: Tagesfolge Nachtschicht 100 (Vorlage; wird ueber `.claude/tasks/morgen.md` genutzt, dort gelten die Aenderungen)

Du arbeitest allein, niemand schaut zu. Entscheide selbst, frage nicht nach. Ergebnis ist immer eine Datei oder ein Commit.
Halte `.claude/CLAUDE.md` ein (oeffentliches Repo: keine Zugangsdaten, keine Sprechtexte kommender Folgen in Logs).

## 0. Vorbereiten
1. Repo `aktecyber/serie` sicherstellen (falls nicht vorhanden: add_repo mit access "push", dann klonen). `git pull --rebase origin main`.
2. Abhaengigkeiten, falls fehlend:
   `apt-get install -y -qq espeak-ng ffmpeg libcairo2`
   `pip install --break-system-packages -q cairocffi opencv-python-headless numpy Pillow soundfile huggingface_hub`
   `pip install --break-system-packages -q torch --index-url https://download.pytorch.org/whl/cpu`
   `pip install --break-system-packages -q "git+https://github.com/semidark/misaki.git@6d252a2e02f3b030f22f56686f1a73786c16ffc8" "git+https://github.com/semidark/kokoro.git"`
3. Lies: `.claude/CLAUDE.md`, `story/bible.md`, `story/state.json`, `story/recap.md`, `stil/stimme.md`, `schema/scene_format.md`, `feedback/latest.md` (falls vorhanden), `wissen/viralitaet.md` (falls vorhanden). Sonst nichts.
4. Ist die Folge des heutigen Tages (Europa/Berlin) schon in `votes/published.json` eingetragen: nichts tun, Bericht "bereits erledigt".

## 1. Abstimmung
- `votes/latest.json` lesen (nur wenn `state.last_episode` > 0). `winner` "A" oder "B" = Option der letzten Folge, die umgesetzt wird (auch wenn sie schlecht fuer Mika ausgeht). Bei `low_confidence` oder keinem Gewinner: waehle die Option, die die Geschichte spannender macht, und halte das in `state.notes` fest.

## 2. Folge schreiben
- Naechste Folge = `last_episode + 1`, `nacht.nr` gleich der Folgennummer.
- Pflichtaufbau: Hook (max. 10 Woerter, spricht den Zuschauer an), Regel der Nacht (Regelkarte), Test der Regel, eine falsche Faehrte (Zuschauer vermutet etwas, das nicht stimmt), Cliffhanger, Abstimmung mit zwei Optionen. 145-230 gesprochene Woerter (80-130 s). `|` im Sprechtext = Spannungspause (0,75 s).
- Bildsprache (Szenenfelder, siehe `schema/scene_format.md`): Die erste Szene bekommt ein Overlay `zahl` mit einer konkreten Zahl oder Uhrzeit aus dem Hook. Funk-Szenen bekommen `funk_display` (Uhrzeit, Akku, Signal) oder `nachricht`. Setze `kamera` pro Szene und wechsle mindestens 3 verschiedene Werte (weit, normal, nah, tief, schwenk): Establishing = weit, Spannung = nah, Bedrohung von unten = tief. Nie zwei Szenen hintereinander mit gleicher Kamera und gleichem Hintergrund.
- Szenen: mindestens 9, mehrere Figuren nur laut `story/bible.md` (Rohr 4 als Umriss, Mika). Hintergrund in jeder zweiten Szene wechseln.
- Muster und Neuheit: Der Validator verlangt ab Folge 2 das Bildmuster aus `stil/stellschrauben.json` (Abschnitt `muster`: Orte, Requisiten, Posen, Kameras, Einblendungen, Menge) und Neues gegenueber der Vorfolge: mindestens `neue_orte_min` Orte, die in der Vorfolge nicht vorkamen, ein neues Requisit, anderer Ort in Szene 1. Fuelle das Feld `neu` (z. B. `["Ort: wasserturm", "Requisit: schluessel", "Neue Regel 3"]`). Die Geschichte muss jede Folge etwas Neues zeigen (neuer Ort, neue Figur nach Bibel-Eintrag, neue Regel, neue Wendung), nicht dieselben Szenen wiederholen.
- Jede Szene mit Figur bekommt eine `pose` (Abwechslung, nie zweimal dieselbe hintereinander), mindestens 3 Szenen mit `requisiten` (z. B. funkgeraet, handy, zettel, tuer_spalt), mindestens 1 Szene mit `menge` oder Dorf-Figuren auf `dorf_strasse`/`hof_nebel`. Mindestens 5 verschiedene Orte pro Folge.
- Nur Figuren und Orte aus der Bibel und `schema/backgrounds.json`. Neue Figuren zuerst in die Bibel eintragen (nur Oeffentliches).
- Datei `story/episodes/EPnn.json` (Format siehe `schema/scene_format.md`; Figuren immer mit `x`, `hoehe` weglassen). Pruefen: `python3 scripts/validate_scene.py story/episodes/EPnn.json`.
- Datei `veroeffentlichung/EPnn.json`: `titel` (kein Spoiler), `beschreibung` (Kurzinhalt ohne Aufloesung, die zwei Optionen als "A: ..." und "B: ...", Satz "Fiktive Horror-Serie, komplett KI-generiert (Grafik und Stimme). Stimme: Thorsten-Voice (CC0).", 5 Hashtags), `tags`, `kommentar` (Abstimmungsaufruf, "Schreibt A oder B"), `publish_at` (heute 09:00 Europa/Berlin als UTC-ISO, z. B. 2026-12-22T08:00:00Z, Berechnung siehe morgen.md).

## 3. Produzieren und Uebergeben
- `python3 scripts/produce.py story/episodes/EPnn.json veroeffentlichung/EPnn.json`
- Schlaegt es fehl: Fehler lesen, als Techniker innerhalb von `techniker_guard.json` reparieren (nie `scripts/upload*`, `.github/workflows/upload*`, `.claude/CLAUDE.md`), einmal wiederholen. Danach noch Fehler: nichts hochladen, Bericht mit Ursache.
- Pruefe vor der Uebergabe 3 Standbilder (`ffmpeg -ss ... -frames:v 1`) auf: Figur sichtbar, Untertitel in der Mitte, kein "|" im Bild, Regelkarte lesbar.

## 4. Abschluss
- Warte bis zu 10 Minuten auf den Upload: `git fetch origin main` und pruefe, ob `votes/published.json` die neue Folge enthaelt (Upload-Workflow schreibt sie). Ohne Eintrag: Bericht "Upload nicht bestaetigt" (Actions-Log pruefen laesst der Nutzer).
- `story/state.json` (last_episode, open_decision = die zwei Optionen, relationships, notes) und `story/recap.md` (3-5 Saetze) aktualisieren. Dann `git pull --rebase origin main`, Folge-JSON, Veroeffentlichungs-JSON, State und Recap committen und pushen (erst jetzt, nach dem Upload; Spoiler-Schutz).
- Bericht in 3 Zeilen: Folgennummer, Laenge/Dateigroesse, Upload-Status. Kein Sprechtext.
