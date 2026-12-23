# Stil der Serie (Format 2, seit 23.12.2026)

Die erste Optik (Silhouetten ohne Gesicht auf dunklem Grund) ist abgelöst: auf dem Handy nicht lesbar, keine Gefühle, Bild und Erzählung liefen nebeneinander her.

## Bildwelt
- Eigene, gezeichnete Zeichentrick-Optik: kräftige Umrisse, flache Farben, große Köpfe mit klarer Mimik. Kein Pixel-Art, keine KI-Bilder, keine 3D-Software.
- Orte sind farbig gemalt und werden danach beleuchtet: kühles Grundlicht, warme Lampen, Mikas Helmlampe als bewegter Lichtkegel. Dunkel ist erlaubt, unlesbar nicht: Gesichter immer erkennbar.
- Mika leuchtet immer heraus (oranger Warnanzug, gelber Helm). Bedrohliches ist blass oder schwarz mit leuchtenden Augen.
- Rohr 4: nur Augen, Finger, Grinsen. Nie ein ganzer Körper.
- Alles entsteht aus Code (`render/`), jede Figur und jeder Ort ist eigenes Design.

## Anzeigen
- Oben: Kopfzeile „NACHT n“. Darunter Untertitel, höchstens 3 Wörter, aktuelles Wort bernstein, Warnwörter rot, Funkstimmen mit Namensschild.
- Unten: Uhr, Restzeit bis 6 Uhr und Puls. Das ist der Spielstand der Serie und bleibt immer im Bild.
- Einblendungen füllen die Mitte und stehen 0,8 bis 3 Sekunden.
- Unterhalb von y 1560 nichts Wichtiges (dort liegt die Bedienung der App).

## Bewegung und Schnitt
- Schnitt im Mittel alle 1,5 bis 2,6 Sekunden, auf Wortanfang. Einstellungen wechseln zwischen weit, normal, halbnah, nah.
- Keine Einstellung ohne Bewegung: Kamera schiebt leicht, Figuren atmen, blinzeln, reagieren.

## Ton
- Musik in d-Moll, vier Spannungsstufen, weicht der Stimme aus. Stille ist ein Mittel, kein Fehler.
- Alles selbst erzeugt (`render/ton.py`). Lautheit −14 LUFS.
