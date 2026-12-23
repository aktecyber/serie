# Folgen-Format 2

Eine Folge ist eine JSON-Datei. Der Kern: **Beats**. Ein Beat ist eine Aktion im Bild, die genau auf einem gesprochenen Wort passiert. Was der Erzähler sagt, muss man im selben Moment sehen.

Vorbild: `schema/beispiel.json` (kurze Übungsszenen, nicht Teil der Serie). Prüfen: `python3 scripts/validate_scene.py <datei>`, messen: `python3 scripts/qualitaet.py <datei>`, ansehen: `python3 scripts/bildreihe.py <datei> --out /tmp/reihe.png` (Sekunden, kein Rendern).

## Kopf
```json
{"format": 2, "serie": "Nachtschicht 100", "folge": 2, "titel": "...", "nacht": {"nr": 2, "von": 100},
 "neu": ["Ort: wasserturm", "Regel 2", "Wendung: ..."],
 "szenen": [ ... ],
 "wahl": {"frage": "Was tust du?", "optionen": [
   {"text": "Du öffnest die Tür", "sprich": "Du öffnest die Tür.", "bild": {"pose": "greift", "mimik": "angst"}},
   {"text": "Du versteckst dich", "sprich": "Du versteckst dich.", "bild": {"pose": "hockt", "lampe": false, "mimik": "angst"}}]}}
```
`wahl` erzeugt das Schlussbild mit zwei Karten und die Ansage „Was tust du? A: … Oder B: …“ von selbst. Optionen: höchstens 6 Wörter, `bild` zeigt Mika bei dieser Handlung.

## Szene
| Feld | Bedeutung |
|---|---|
| `id` | `s01`, `s02`, … |
| `ort` | siehe Orte |
| `text` | gesprochener Text, 5–14 Wörter, kurze Sätze. Zahlen ausschreiben. Ein senkrechter Strich ist eine Spannungspause (0,55 s) |
| `sprecher` | `erzaehler` (Standard, Du-Form), `brandt` (Funkstimme), `rohr4` (ahmt Frau Brandt nach) |
| `tempo` | `ruhig`, `normal`, `schnell` |
| `spannung` | 0 (friedlich, Spieluhr), 1 (Puls, Uhrticken), 2 (Bass), 3 (Streicher, Dröhnen): steuert Musik und Schnitttempo |
| `uhr`, `puls` | Anzeige unten; bleiben stehen, bis ein neuer Wert kommt. Ruhepuls 70, Angst 120–140, Höhepunkt 160–175 |
| `figuren` | Liste: `{"wer": "mika", "x": 0.3, "pose": "steht", "mimik": "neutral", "blick": "rechts", "haelt": "zettel"}`; `x` 0 = linker, 1 = rechter Bildrand, kleiner 0 oder größer 1 = außerhalb (zum Hereinlaufen) |
| `requisiten` | Gegenstände in der Szene: `{"id": "zettel1", "typ": "zettel", "anker": "zettel", "groesse": 1.35}` oder mit `x` und `y` (y 1180 = Tischhöhe, 1540 = Boden) |
| `beats` | siehe unten |
| `rohr4` | Startzustand `zu`, `augen`, `finger`, `raus` (nur pumpenhalle, rohrkeller, schacht_unten) |
| `licht` | `an`, `aus`, `rot`, `flackern` |
| `vor`, `nach` | Sekunden vor und nach dem Sprechen (Standard 0,1 / 0,2). `nach` 0,5–1,5 für einen Moment, der wirken soll |
| `dauer` | Mindestlänge; nötig, wenn `text` fehlt |
| `uebergang` | `zurueck` (Zurückspulen), `schwarz`, `wisch` |
| `wetter` | `regen` |
| `filter` | `kamera` = Überwachungskamera, dazu `filter_name` |

## Beat
`{"bei": "Zettel", "kamera": "detail", "ziel": "zettel1"}`

- `bei`: Wort oder Wortgruppe aus `text`, dazu `start` und `ende`. Reihenfolge wie im Text. `plus`: Sekunden Versatz (auch negativ).
- **Figur** (`wer` = Figur, `menge`, `menge3` oder Requisit): `pose`, `mimik`, `blick`, `nach` (läuft zu x), `haelt` ("" = ablegen), `lampe`, `sichtbar`. Bei der Menge macht `gleichzeitig: true` alle synchron.
- **Kamera**: `kamera` + `ziel` (Figur, Requisit oder Ankerpunkt). Standard ist ein harter Schnitt; `gleiten: true` = weiche Fahrt, `halten: true` = keine automatischen Schnitte, `fahrt: 3` = schneller heranfahren.
- **Einblendung**: `einblendung: {...}` (null = weg), steht bis zum nächsten Einblendungs-Beat oder `dauer_s`.
- **Effekt**: `wackeln`, `blitz`, `rot`, `glitch`, `flackern`, `stille` (Musik weg, `dauer` in s).
- **Sonst**: `licht`, `rohr4`, `sfx` (Liste, Lautstärke mit `"schreck*0.6"`), `uhr`, `puls`, `spannung`.

Automatisch: Schnitt nach rund 2,8 s ohne Kamera-Beat, Schritte beim Laufen, Geräusche zu Einblendungen, Blinzeln, Atmen, Lippen bei Frau Brandt, Herzschlag ab Puls 112. Ein Beat mit eigenem `sfx` ersetzt seine automatischen Geräusche.

## Listen
- **Kamera**: `weit`, `normal`, `halbnah`, `nah`, `ganznah`, `detail`
- **Posen**: steht, geht, rennt, schleicht, hockt, kniet, sitzt, zeigt, greift, drueckt, haelt, funkt, leuchtet, lauscht, weicht, zittert, schultern, kopf_haelt, psst, winkt, arme_verschraenkt, haende_hoch
- **Mimik**: neutral, froh, laechelt, skeptisch, ernst, angst, schock, muede, wuetend, traurig, grinst, leer, zu
- **In der Hand / Requisiten**: funkgeraet, taschenlampe, zettel, handy, schluessel, kerze, foto, axt
- **Figuren**: mika, brandt, dorf (`nr` 0–7 für verschiedene Leute), kind, menge (`n`, `breite`, `tiefe`), falsch (der falsche Nachtwächter: Mikas Kleidung, schwarze Augen; erst nach Eintrag in der Bibel benutzen)
- **Geräusche**: schritt, schritte, rennen, tuer_zu, knarren, funk_an, rauschen, tropfen, klopfen, papier, stempel, wisch, pop, tick, ping, geld, zurueck, schlag, schreck, aufbau, licht_aus, klick, psst, atem, kratzen, herz, wasser, summen

| Ort | Ankerpunkte |
|---|---|
| eingang_tor | tor, schild |
| hof_nebel | zaun |
| dorf_strasse | laterne |
| schaltraum | pult, zettel, fenster |
| funkbuero | funkanlage, tisch |
| flur | ende, tuer |
| pumpenhalle | rohr1, rohr2, rohr3, rohr4 |
| rohrkeller | rohr4 (große Mündung) |
| schacht_oben / schacht_unten | schacht / leiter, tunnel, rohr4 |
| kantine | tisch, automat |
| leitstelle | monitor, pult |
| wasserturm | turm, leiter |
| lagerkeller | regal, lampe |
| mikas_zimmer | bett, fenster |

| Einblendung | Felder |
|---|---|
| `regel` | `nummer`, `text`, `tempo` (s pro Wort, 0,34 läuft mit der Stimme mit) |
| `funk` | `anzeige` (kurz), `status`: an, spricht, name (rot), aus |
| `funk_leer` | Rückseite des Funkgeräts |
| `handy` | `absender`, `nachrichten`: ["Text", {"ich": "Antwort"}], `takt` |
| `uhr` | `von`, `bis`, `rueck`, `dauer` |
| `zahl` | `wert`, `zeile`, `farbe` (gruen, rot, eis), `bild`: "geld" |
| `foto` | `unterschrift`, `figuren` |

## Was gute Folgen ausmacht
1. **Erstes Bild = Gefahr.** Kein Vorlauf. Erster Satz höchstens 7 Wörter, danach darf zurückgespult werden.
2. **Der Zuschauer weiß mehr als Mika.** Mindestens einmal sieht man etwas hinter ihm, das er nicht bemerkt.
3. **Jeder Satz hat ein Bild.** Nennt der Satz ein Ding, zeigt die Kamera das Ding auf genau diesem Wort.
4. **Mimik erzählt.** Bei jeder neuen Information ändert sich Mikas Gesicht.
5. **Stille vor dem Schreck.** `effekt: stille`, dann `sfx: ["schreck"]` mit `effekt: wackeln`.
6. **Wichtiges sagt der Erzähler.** Funkstimmen sind schlechter zu verstehen. Eine Information, an der die Wendung hängt, wiederholt der Erzähler.
7. **Letzte Szene öffnet, sie erklärt nicht.** Danach sofort die Wahl.
