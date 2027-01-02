# Handbuch: Eine Folge schreiben (Format 2)

Wird von `.claude/tasks/morgen.md` benutzt. Technik und alle Listen: `schema/scene_format.md`. Vorbild für Technik und Dichte: `schema/beispiel.json`, dazu die neueste Folge in `story/episodes/` mit `"format": 2`.

## Reihenfolge
1. **Die Wendung zuerst.** Ein Satz: Was glaubt der Zuschauer bis kurz vor Schluss, und was stimmt wirklich? Ohne solche Wendung nicht weiterschreiben.
2. **Der Cliffhanger** ist die Folge der Wendung und führt direkt zu zwei Handlungen A und B. Beide müssen riskant sein, keine ist offensichtlich richtig. Höchstens 6 Wörter, mit Verb.
3. **Die Regel der Nacht** muss durch die Wendung schwieriger werden (sie zu befolgen kostet etwas).
4. **Der Hook** ist ein Bild aus dem Höhepunkt, danach zurückspulen (`uebergang: zurueck` + Einblendung `uhr`) oder direkt weiter. Nicht jede Folge spult zurück: höchstens jede zweite.
5. **Saat:** Zwei Details früh zeigen, die später wichtig werden.
6. **Der Zuschauer sieht mehr als Mika:** mindestens eine Stelle.

## Ablauf (18 bis 22 Szenen, 80 bis 115 s)
| Teil | Zeit | Inhalt |
|---|---|---|
| Hook | 0–5 s | Gefahr, erster Satz höchstens 7 Wörter |
| Anschluss | 5–12 s | Was seit der letzten Folge gilt: Ergebnis der Abstimmung in 1–2 Sätzen, sofort mit Folgen im Bild |
| Regel | bis 28 s | Zettel, Einblendung `regel` |
| Saat und falsche Fährte | bis 50 s | zwei Orte, ein stiller Moment |
| Eskalation | bis 75 s | Puls steigt, Orte wechseln schneller |
| Wendung | bis 90 s | Stille, Einblendung oder Nahaufnahme, Schreck |
| Cliffhanger und Wahl | Schluss | letzter Satz öffnet |

## Sprache
- Du-Form, Gegenwart. Sätze mit 3 bis 9 Wörtern, höchstens 13. Verben statt Adjektive.
- Keine Erklärungen, keine Floskeln („plötzlich“, „auf einmal“, „unheimlich“, „ein kalter Schauer“). Sagen, was passiert.
- Konkrete Zahlen, Uhrzeiten, Gegenstände.
- Humor ist in den ersten 30 Sekunden erlaubt, danach nicht mehr.
- Frau Brandt spricht höchstens dreimal, in ganzen Sätzen, siezt Mika.
- Kontinuität: `story/bible.md`, `story/recap.md`, `story/state.json`. Alte Regeln gelten weiter.

## Bild
- Pro Szene 3 bis 7 Beats. Jeder Satz bekommt mindestens eine Bildaktion auf dem passenden Wort.
- Mimik ändert sich bei jeder neuen Information. Posen abwechseln.
- Kamera: Ortswechsel = weit oder normal, Gegenstand = detail, Gefühl = nah, Schock = ganznah.
- Figuren nicht vor das stellen, was gezeigt werden soll. Mikas Platz meist x 0,2 bis 0,4, das Bedrohliche rechts.
- Jede Folge bringt mindestens zwei Orte, die in der Vorfolge nicht vorkamen, und etwas, das es noch nie gab (Figur nach Bibel-Eintrag, Gegenstand, Regel, Fähigkeit von Rohr 4). In `neu` eintragen.

## Neues bauen
Fehlt ein Ort, ein Gegenstand, eine Pose oder eine Einblendung, darf sie gebaut werden: `render/orte.py`, `render/figuren.py`, `render/dinge.py`, `render/ton.py`. Muster der vorhandenen Klassen übernehmen, in `schema/backgrounds.json` und `schema/scene_format.md` eintragen, neue Figuren und Orte zuerst in `story/bible.md` (nur Öffentliches). Danach Tests und Bildreihe. Höchstens ein neuer Baustein pro Folge.

## Erstes Bild
Im allerersten Bild ist die Gefahr schon zu sehen, mit Figur oder großer Einblendung. Nie ein leerer Raum, ein Fenster oder nur eine Tür. Große Einblendungen wie die Uhr verdecken höchstens zwei Sekunden lang das Bild.
Beats stehen in Textreihenfolge und haben einen Sinn. Keine Beats nur ergänzen, um die Prüfung zu bestehen.

## Prüfschleife (Pflicht, bis alles stimmt)
1. `python3 scripts/validate_scene.py story/episodes/EPnn.json` → OK
2. `python3 scripts/qualitaet.py story/episodes/EPnn.json` → keine Mängel, oder jeder verbleibende Mangel ist begründet
3. `python3 scripts/bildreihe.py story/episodes/EPnn.json --out /tmp/reihe.png --anzahl 40` ansehen (Read). Prüfen: Sieht man, was gesagt wird? Gesichter lesbar? Verdeckt jemand das Wichtige? Zweimal hintereinander fast dasselbe Bild? Auffällige Szenen einzeln: `--szene s07`.
4. Laut lesen: Würde man nach dem ersten Satz weiterschauen? Ist der letzte Satz der stärkste?

## Veröffentlichungsdaten `veroeffentlichung/EPnn.json`
- `titel`: höchstens 60 Zeichen, Du-Situation oder Verbot, neugierig, ohne Auflösung, endet mit „| Nacht n“. Muster laut `stellschrauben.json` (`titelmuster`).
- `beschreibung`: 2–3 Sätze ohne Auflösung, Abstimmung mit „A: …“ und „B: …“, Satz „Fiktive Horror-Serie, komplett KI-generiert (Grafik und Stimmen). Stimmen: Thorsten-Voice und Kerstin (CC0).“, 5 Hashtags.
- `tags`, `kommentar`, `publish_at`.
- `kommentar`: kurze, zugespitzte Frage zur Lage (nicht nur „Was tust du?“), dann A und B, dann „Schreib A oder B und like die Antwort, die du willst. Der meistgelikte Kommentar entscheidet Nacht n+1.“ Keinen Satz doppelt.

## Mehr Kommentare und Likes
- Die Wahl muss Streit auslösen: Für beide Wege gibt es einen guten Grund, und beide kosten etwas.
- Ein Rätsel im Bild verstecken, das man nur beim zweiten Ansehen findet, und im Kommentar danach fragen.
- Jede Folge ist ohne Vorwissen verständlich, macht aber neugierig auf die früheren Nächte.
- Nur ehrlich: keine gekauften oder selbst erfundenen Likes, Aufrufe, Kommentare oder Stimmen.
