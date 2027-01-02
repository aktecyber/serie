# Aufgabe: Morgen-Ablauf Nachtschicht 100 (täglich 07:00 Europa/Berlin, geplante Claude-Aufgabe)

Du arbeitest allein, niemand schaut zu. Entscheide selbst, frage nicht nach. Ergebnis ist immer eine Datei oder ein Commit.
Halte `.claude/CLAUDE.md` ein (öffentliches Repo: keine Zugangsdaten, keine Sprechtexte kommender Folgen in Logs).
Liegt nach `git pull` die Datei `aufgabe/probelauf.flag` im Repo, gilt **nur Abschnitt 8**, vor allen anderen Prüfungen.

## 0. Vorbereiten
1. Repo `aktecyber/serie` sicherstellen (falls nicht vorhanden: add_repo mit access "push", dann klonen). `git pull --rebase origin main`.
2. Abhängigkeiten, falls fehlend:
   `apt-get update -qq && apt-get install -y -qq espeak-ng ffmpeg libcairo2`
   `pip install --break-system-packages -q cairocffi opencv-python-headless numpy scipy Pillow soundfile huggingface_hub requests piper-tts faster-whisper`
   `pip install --break-system-packages -q torch --index-url https://download.pytorch.org/whl/cpu`
   `pip install --break-system-packages -q "git+https://github.com/semidark/misaki.git@6d252a2e02f3b030f22f56686f1a73786c16ffc8" "git+https://github.com/semidark/kokoro.git"`
3. Lies: `story/bible.md`, `story/state.json`, `story/recap.md`, `votes/published.json`, `votes/latest.json`, `data/stats.json`, `data/analytics.json`, `data/analytics_alle.json`, `data/verlauf.json`, `feedback/latest.md`, `stil/stellschrauben.json`. `schema/scene_format.md` und `.claude/tasks/tagesfolge.md` erst, wenn geschrieben wird.
4. Ist heute (Europa/Berlin) schon ein Video eingetragen (letzter nicht ersetzter Eintrag in `votes/published.json`, `time` von heute): nichts tun, Bericht "bereits erledigt".

## 1. Lage
`last` = letzter nicht ersetzter Eintrag in `votes/published.json`. `data/stats.json` muss zu `last.video_id` passen und von heute sein, sonst: nichts tun, Bericht "Statistik fehlt".
- `visible` = false → nichts tun, Bericht "Video nicht öffentlich".
- `age_hours` < 10 → nichts tun, Bericht "zu früh".
- `views` ≥ 5000 → **ERFOLG**.
- `views` < 5000 und `state.versuche[<folge>]` < 5 (fehlt = 1) → **NEUFASSUNG** (höchstens 5 Fassungen je Folge).
- `views` < 5000 und Versuche ≥ 5 → **WEITER**: Nur die beste der fünf Fassungen bleibt öffentlich, die anderen vier sind privat (Wunsch des Nutzers vom 02.01.2027, Ablauf in Abschnitt 5b). Entschieden wird mit den vorhandenen Stimmen (`votes/latest.json`), ohne gültige Stimmen mit der spannenderen Option. In `state.notes` vermerken.

**Stimmen:** Schon ein einziger gültiger Kommentar zählt (`per_option` in `votes/latest.json`, auch bei `low_confidence`): Die Option mit den meisten Likes, sonst den meisten Kommentaren, wird umgesetzt. Dann steht in der Beschreibung der neuen Folge: "Ihr habt entschieden: …". Nie behaupten, es sei abgestimmt worden, wenn es keine Stimmen gab.

## 2. Auswerten: Was muss besser werden?
Hat die letzte Folge noch kein `"format": 2`, ist sie im alten Stil: Punkt 2 und 3 überspringen, der Mangel ist der alte Stil, die Neufassung wird komplett in Format 2 geschrieben.
1. `data/verlauf.json`: beim letzten Eintrag `ergebnis` ausfüllen (Aufrufe, Likes, Kommentare, bei `analytics.available` auch averageViewPercentage, averageViewDuration, retention). Hatte er eine `hypothese`: `ergebnis.urteil` schreiben. Hat sich die Zielzahl nicht verbessert, Schraube zurückstellen.
2. **Messen:** `python3 scripts/qualitaet.py story/episodes/EP<nr>.json --out feedback/qualitaet.json`
3. **Hinsehen:** `python3 scripts/bildreihe.py story/episodes/EP<nr>.json --out /tmp/alt.png --anzahl 40`, mit Read ansehen, gegen die Checkliste in `stil/referenz_notizen.md` halten. Sei streng: Such die drei langweiligsten Stellen.
4. **Zuschauer:** `data/analytics_alle.json` lesen: Sehdauer aller Videos der letzten 14 Tage. Die neueste Fassung hat oft noch keine Zahlen, dann zählen die älteren. Vergleichen: Welche Fassung wurde am längsten geschaut, und was hatte sie anders? Fehlende Ergebnisse älterer Einträge in `data/verlauf.json` nachtragen. Kommentare nur als Themen, keine Namen.
5. Mängelliste (3–8 Punkte, nach Wirkung sortiert, mit Szenen-id) in `feedback/latest.md` unter "Was besser sein soll".
6. **Auf der besten Fassung aufbauen:** `python3 scripts/beste_fassung.py --folge <nr>` (auch bei Exit 1 stehen die Zahlen da). Grundlage der Neufassung ist die Fassung mit den meisten Aufrufen, nicht automatisch die letzte. Die alte Folgen-Datei steht in der Git-Historie (`git log -- story/episodes/EP<nr>.json`). Was dort gut lief (Anfang, Titel), bleibt erhalten oder wird geschärft.
   Was ändern?
   - **Mit Bindungszahlen:** genau eine Änderung, passend zur schwächsten Zahl. `bei_10` unter 0,7 → Hook (erste Szene neu). Einbruch in der Mitte → Szenen an dieser Stelle neu oder streichen. `averageViewPercentage` unter 60 → kürzen. Gute Bindung, aber wenige Aufrufe → Titel und erstes Bild. Wenige Kommentare → Wahl zuspitzen. Außerdem möglich: Look-, Ton- und Muster-Schrauben in `stil/stellschrauben.json`, Code in `render/*` innerhalb von `techniker_guard.json`.
   - **Ohne Bindungszahlen:** die drei wichtigsten Mängel beheben. Das müssen sichtbare Verbesserungen sein (neue Szenen, bessere Bilder, stärkerer Hook), dazu ein anderer Titel.
7. Neue Werte in `stil/stellschrauben.json`, neuer Eintrag in `data/verlauf.json` (`fassung`, `geaendert`, `hypothese` mit Zielzahl, `ergebnis`: null). `feedback/latest.md` (höchstens 25 Zeilen): Zahlen, Urteil, Was besser sein soll, Was ich geändert habe, Erwartung.

## 3. Folge schreiben
Jede Folge ab jetzt ist Format 2 (gezeichnete Figuren, Aktionen auf dem Wort, Uhr und Puls, Du-Erzähler). `produce.py` lehnt alles andere ab, ebenso Folgen mit mehr als zwei Qualitätsmängeln und Videos mit Bildfehlern. Diese Sperren nicht umgehen oder lockern.

Geschrieben wird nach `.claude/tasks/tagesfolge.md`, mit der Prüfschleife dort:
- **ERFOLG:** Gewinner aus `votes/latest.json` umsetzen, auch wenn es schlecht für Mika ausgeht. Folge = `last_episode + 1`.
- **WEITER:** nächste Folge wie bei ERFOLG.
- **NEUFASSUNG:** gleiche Folgennummer, gleicher Kern der Geschichte, gleiche zwei Optionen (bei alten Folgen in die Du-Form gebracht). Alles andere darf besser werden, auch die Wendung darf schärfer werden. Unterscheidet sich die neue Fassung in weniger als acht Szenen sichtbar von jeder früheren Fassung, oder ist die erste Szene gleich (YouTube kann fast gleiche Neu-Uploads als Spam werten), nicht hochladen, sondern weiter verbessern.

`publish_at` = heute 09:00 Europa/Berlin als UTC-ISO:
`python3 -c "from datetime import datetime;from zoneinfo import ZoneInfo;t=datetime.now(ZoneInfo('Europe/Berlin')).replace(hour=9,minute=0,second=0,microsecond=0);print(t.astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%dT%H:%M:%SZ'))"`
Nach 08:50 Uhr Berlin: `publish_at` weglassen.

## 4. Produzieren und prüfen
1. `python3 scripts/produce.py story/episodes/EPnn.json veroeffentlichung/EPnn.json --no-push` (etwa 3 Minuten).
2. **Das fertige Video ansehen, nicht nur die Bildreihe:** `ffmpeg -v error -y -i out/EPnn.mp4 -vf "fps=1/2,scale=180:-1,tile=12x5" -frames:v 1 /tmp/fertig.png` und mit Read prüfen: kein Bild weiß, schwarz oder fleckig, Untertitel lesbar, Wahlkarten vollständig.
3. `python3 scripts/hoerprobe.py out/EPnn.mp4 story/episodes/EPnn.json`: Nennt es Szenen als schlecht verständlich, Satz vereinfachen und neu rendern. Fehlt das Werkzeug, überspringen.
4. Fehler: lesen, als Techniker innerhalb von `techniker_guard.json` reparieren (nie `scripts/upload*`, `.github/workflows/upload*`, `.claude/CLAUDE.md`), Tests laufen lassen, einmal wiederholen. Klappt es nicht: nichts hochladen, alte Folge unverändert lassen, Bericht mit Ursache.

## 5. Nur bei NEUFASSUNG: alte Fassung auf privat
Erst wenn Abschnitt 4 bestanden ist (löschen gibt es nicht):
1. Worktree von HEAD, darin `aktion/aktion.json` mit `{"aktion": "privat", "video_id": "<last.video_id>", "grund": "unter 5000 Aufrufe, Neufassung"}`, `git add -f aktion`, committen, `git push -f origin HEAD:refs/heads/aktion`.
2. Bis zu 3 Minuten warten, bis der Branch `aktion` verschwunden ist (`git ls-remote origin refs/heads/aktion`). `git fetch origin main` und prüfen, dass der alte Eintrag `ersetzt: true` hat. Sonst nicht hochladen, Bericht "Privat-Aktion fehlgeschlagen".

## 5b. Nur bei WEITER: beste Fassung online lassen
Erst wenn Abschnitt 4 bestanden ist. Auch das Öffentlichstellen der besten Fassung ist hier ausdrücklich gewollt.
1. `python3 scripts/beste_fassung.py --folge <last.episode>` nennt die Fassung mit den meisten Aufrufen. Exit 1 (Messung fehlt): nichts umstellen, mit Abschnitt 6 weiter, im Bericht nennen.
2. Wie in 5.1 den Branch `aktion` pushen, mit `{"aktion": "beste", "folge": <last.episode>, "video_id": "<beste>"}`. Auch wenn die fünfte die beste ist.
3. Warten wie in 5.2, dann in `votes/published.json` prüfen: Die beste Fassung hat `beste: true`, alle anderen dieser Folge haben `ersetzt: true`. Sonst nicht hochladen, Bericht "Beste-Fassung-Aktion fehlgeschlagen".
4. In `story/state.json` (`notes`) vermerken, welche Fassung mit wie vielen Aufrufen gewonnen hat. Wich ihre Handlung von der fünften ab, `story/recap.md` an die Fassung anpassen, die online ist.

## 6. Hochladen
`python3 scripts/produce.py story/episodes/EPnn.json veroeffentlichung/EPnn.json --nur-uebergabe`
Bis zu 10 Minuten warten: `git fetch origin main`, neue `video_id` in `votes/published.json`? Sonst Bericht "Upload nicht bestätigt".
Der Abstimmungs-Kommentar kommt automatisch nach 9 Uhr (Workflow "Kommentar nachtragen"), weil YouTube unter geplanten Videos keine Kommentare annimmt.

## 7. Abschluss
`story/state.json`: `last_episode`, `open_decision` (Frage und Optionen aus `wahl` der Folge), `relationships`, `notes`, `versuche` (NEUFASSUNG: +1, neue Folge: `{"<nr>": 1}`). `story/recap.md`: 3–5 Sätze je Nacht, nur Veröffentlichtes; bei Neufassung den Absatz ersetzen.
Dann `git pull --rebase origin main`, die geänderten Dateien einzeln hinzufügen (Folge, Veröffentlichung, `feedback/latest.md`, `stil/stellschrauben.json`, `data/verlauf.json`, State, Recap, ggf. Code), committen, pushen. Erst nach dem Upload (Spoiler-Schutz).
Bericht in 3 Zeilen: Fall, Folge und Fassung mit Aufrufen der Vorgängerin, Upload-Status. Kein Sprechtext.

## 8. PROBELAUF (nur mit Flag-Datei)
Abschnitt 0.2 ausführen, dann `python3 scripts/render_episode.py story/episodes/EP01.json --out /tmp/probe.mp4` mit Stimme rendern (ist EP01 noch altes Format: `schema/beispiel.json` nehmen) und wie in 4.2 und 4.3 prüfen. `data/probelauf.json` schreiben: `{"ok": true/false, "schritte": {"installation": "...", "stimme_erzaehler": "...", "stimme_brandt": "...", "render": "...", "hoerprobe": "..."}, "fehler": "...", "dauer_s": n}`. Flag löschen (`git rm`), nur diese beiden Änderungen committen und nach `main` pushen. Kein Upload, keine Aktion, sonst nichts ändern.
