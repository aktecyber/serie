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
- `views` < 5000 und `state.versuche[<episode>]` < 5 (fehlt = 1): **Fall NEUFASSUNG** (hoechstens 5 Fassungen je Folge).
- `views` < 5000 und Versuche >= 5: **Fall WEITER**: die fuenfte Fassung bleibt oeffentlich oben, nichts wird mehr privat gestellt oder neu hochgeladen; entschieden wird mit dem, was an Stimmen da ist (`votes/latest.json`; ohne gueltige Stimmen die spannendere Option). In `state.notes` vermerken.

## 2. Auswertung (Analyst)
Lies zusaetzlich `data/analytics.json`, `stil/stellschrauben.json` und `data/verlauf.json`.
1. Trage in `data/verlauf.json` beim Eintrag der letzten Fassung das `ergebnis` ein: Aufrufe, Likes, Kommentare, und falls `analytics.available`: `averageViewPercentage`, `averageViewDuration`, `retention` (bei_10, bei_25, bei_50, bei_75, groesster_einbruch_bei). Fehlen Analytics (YouTube liefert sie oft erst nach 1-2 Tagen), schreibe nur die Aufrufe und vermerke "ohne Analytics".
2. Pruefe die `hypothese` des letzten Eintrags, falls sie eine hatte: Hat sich die Zielzahl gegenueber dem Vorgaenger verbessert, behalte die Schraube. Sonst stelle sie in `stellschrauben.json` auf den alten Wert zurueck. Schreibe das Urteil in `ergebnis.urteil`.
3. **Qualitaetsanalyse (immer, zuerst):**
   a) `python3 scripts/qualitaet.py story/episodes/EP<nr>.json --out feedback/qualitaet.json` (Zahlen gegen Zielwerte, Maengel-Liste).
   b) Schaue dir die letzte Folge an: rendere 6 Standbilder (`python3 scripts/render_episode.py EP<nr> --out /tmp/x.mp4 --no-voice` falls verfuegbar, sonst die Szenen einzeln als Standbild) und lies sie mit dem Read-Werkzeug. Pruefe gegen die Checkliste in `stil/referenz_notizen.md`: Figur lebendig (Pose passt zur Szene)? Szene dicht genug (Menge, Requisit, Einblendung)? Kamera wechselt? Untertitel gross und lesbar? Zahl/Uhrzeit am Anfang? Ende mit zwei Abstimmungskarten? Ton abwechslungsreich?
   c) Lies bei vorhandenen Analytics und Kommentaren (nur Themen, keine Namen), wo Zuschauer abspringen oder was sie sich wuenschen.
   d) Schreibe eine **Maengelliste** (3-8 Punkte, konkret, nach Wirkung sortiert) in `feedback/latest.md` unter "Was besser sein soll".
   **Regel fuer die Aenderungen:** Liegen Analytics mit Bindungszahlen vor, aendere genau eine Schraube oder Code-Aenderung (damit die Wirkung messbar bleibt). Liegen keine Analytics vor (die ersten ein bis zwei Tage), ist keine Wirkung messbar: behebe stattdessen die **wichtigsten Maengel der Liste, bis zu drei**, als echte Verbesserung der Folge (Szenen, Bildelemente, Hook, Tempo, Ton, Look-Schrauben, bei Bedarf Code in `render/*`). Eine Neufassung, die sich nicht sichtbar von der Vorfassung unterscheidet (weniger als drei geaenderte Szenen oder keine behobenen Maengel), wird **nicht hochgeladen**.
   Waehle fuer die Aenderung nach der schwaechsten Zahl:
   - `retention.bei_10` unter 0.7: Hook kuerzer (`hook_max_woerter`) oder `regelkarte_spaetestens_sekunde` frueher.
   - Einbruch zwischen 0.25 und 0.6 der Laufzeit: `szenenzahl` runter oder `sprechwoerter` runter.
   - `averageViewPercentage` unter 40: `sprechwoerter` runter.
   - Viele Aufrufe, aber wenige Kommentare (unter 1 % der Aufrufe): `cliffhanger` wechseln oder Abstimmungsfrage zuspitzen.
   - Wenige Aufrufe trotz guter Bindung (bei_10 ueber 0.8): `titelmuster` wechseln.
   - Abfall schon in den ersten Sekunden trotz gutem Hook: `untertitel_groesse` hoeher oder `untertitel_y` weiter nach oben (Look-Schrauben).
   - Abspringen in ruhigen Szenen: `look.schnittlaenge_faktor` runter (z. B. 1.0 -> 0.8) oder `look.zoom_ruck` hoeher.
   - Bild wirkt zu matt oder zu dunkel (viele Zuschauer, aber kurze Sehdauer ohne Einbruchstelle): `look.nebel` oder `look.korn` runter.
   - Technik/Optik jenseits der Schrauben: Zeigt die Analyse eine Schwaeche, die keine Schraube abdeckt (z. B. fehlendes Bildelement wie eine Anzeige am Funkgeraet, andere Kameraart), darfst du als Techniker den Code in `render/*` aendern, in den Grenzen von `techniker_guard.json`. Das zaehlt als die eine Aenderung dieser Folge. Danach muessen `python3 -m unittest discover -s tests` und die 3-Standbilder-Pruefung bestehen, sonst Aenderung zuruecknehmen. Ideen dazu: `stil/referenz_notizen.md`.
   - Muster-Schrauben (Abschnitt `muster`): Abspringen in Szenen ohne Bewegung oder Requisit -> `posen_min`, `requisiten_min` oder `kameras_min` hoeher; Einbruch trotz Bewegung, Bild wirkt ueberladen -> diese Werte runter; Zuschauer springen bei Wiederholung ab -> `neue_orte_min` hoeher.
   - Ton-Schrauben (Abschnitt `ton`): `raumton`, `effekte`, `bass` (0-2). Beispiel: Zuschauer springen in ruhigen Szenen ab -> `effekte` hoeher; Ton wirkt zu laut oder hektisch -> runter.
   - Neue Bausteine (Ort, Figur, Requisit, Pose) als Code-Aenderung in `render/*` sind erlaubt und muessen in `story/bible.md` (nur Oeffentliches) und `schema/backgrounds.json` stehen; sie zaehlen als die eine Aenderung.
   Ohne Analytics: behebe die Maengel aus der Qualitaetsanalyse (siehe oben) und drehe zusaetzlich `titelmuster`. Ein Wert muss in `min`/`max` bzw. `optionen` bleiben. Look-Schrauben stehen im Abschnitt `look` von `stil/stellschrauben.json`.
4. Schreibe den neuen Wert in `stil/stellschrauben.json` und lege in `data/verlauf.json` den Eintrag fuer die kommende Fassung an (Stellschrauben komplett, `geaendert`: Name der Schraube und alter/neuer Wert, `hypothese`: ein Satz mit Zielzahl, `ergebnis`: null).
5. Schreibe `feedback/latest.md` (max. 25 Zeilen): Zahlen, Urteil ueber die letzte Hypothese, "Was besser sein soll" (Maengelliste), "Was ich geaendert habe" (Schraube/Code/Szenen), erwartete Wirkung. Keine Namen, keine Kommentartexte.

## 3. Skript
Regeln fuer Aufbau, Figuren, Dateien und Pruefung wie in `.claude/tasks/tagesfolge.md`, Abschnitt 2, mit diesen Aenderungen: Halte die Werte aus `stil/stellschrauben.json` ein (Hook-Woerter, Sprechwoerter, Regelkarte, Szenenzahl, Titelmuster, Cliffhanger-Art). `publish_at` = **heute 09:00 Europa/Berlin** als UTC-ISO. Berechnung:
`python3 -c "from datetime import datetime;from zoneinfo import ZoneInfo;t=datetime.now(ZoneInfo('Europe/Berlin')).replace(hour=9,minute=0,second=0,microsecond=0);print(t.astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%dT%H:%M:%SZ'))"`
Ist es spaeter als 08:50 Berlin, lasse `publish_at` weg (dann geht das Video sofort online).
- **ERFOLG**: `votes/latest.json` auswerten (Gewinner anwenden, wie in tagesfolge.md Abschnitt 1), naechste Folge = `last_episode + 1`.
- **WEITER**: naechste Folge wie bei ERFOLG; ohne Gewinner waehle die spannendere Option.
- **NEUFASSUNG**: gleiche Folgennummer, gleiche zwei Optionen, gleicher Kern. Besser machen: setze die Verbesserungen aus der Maengelliste (Abschnitt 2) um, Kern, Optionen und Ablauf der Geschichte bleiben gleich. Mit Analytics nur die eine gewaehlte Aenderung, ohne Analytics bis zu drei Verbesserungen. Neuer Hook (max. 8 Woerter, spricht den Zuschauer direkt an) und Regelkarte in den ersten 8 Sekunden gelten nur, wenn sie zu den Maengeln gehoeren. Ohne Spoiler. `story/episodes/EPnn.json` und `veroeffentlichung/EPnn.json` ueberschreiben.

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

Der Abstimmungs-Kommentar wird vom Upload automatisch gesetzt (mit Wiederholungen). Steht im Upload-Log `Kommentar: nicht gesetzt` oder fehlt die Zeile, schreibe das in den Bericht (der Nutzer postet ihn dann selbst oder startet den Workflow `Kommentar nachtragen`).

## 7. Abschluss
`story/state.json` aktualisieren: `last_episode`, `open_decision` (die zwei Optionen), `relationships`, `notes`, `versuche` (bei NEUFASSUNG um 1 erhoehen, bei neuer Folge `{"<nr>": 1}` setzen). `story/recap.md` (3-5 Saetze, nur bereits Veroeffentlichtes). Dann `git pull --rebase origin main`, Folge-JSON, Veroeffentlichungs-JSON, `feedback/latest.md`, `stil/stellschrauben.json`, `data/verlauf.json`, State und Recap committen und pushen (erst nach dem Upload; Spoiler-Schutz).
Bericht in 3 Zeilen: Fall (ERFOLG/NEUFASSUNG/WEITER), Folgennummer mit Aufrufen der Vorgaengerfolge, Upload-Status. Kein Sprechtext.

## 8. PROBELAUF (nur wenn im Auftrag)
Fuehre Abschnitt 0 komplett aus. Schreibe danach eine kurze Test-Folge `story/episodes/EP99.json` (nur lokal, nicht committen) mit Meta `veroeffentlichung/EP99.json`, validiere sie und produziere sie mit `--no-push`. Pruefe, ob `git push` nach `main` moeglich ist. Schreibe `data/probelauf.json` mit `{"ok": true/false, "schritte": {"installation": ..., "stimme_kokoro": ..., "render": ..., "push": ...}, "fehler": "...", "dauer_s": ...}` und pushe nur diese Datei. Kein Upload, keine Aktion, kein Aendern von State, Recap oder Veroeffentlichungsliste.
