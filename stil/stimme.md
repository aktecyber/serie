# Serienstimme

Nicht die Stimme des Kanalinhabers. Freie Stimme, ausdrücklich zur Nutzung freigegeben.

## Entscheidung
- Engine: **Piper** (offline, läuft ohne GPU in GitHub Actions).
- Erzähler (Mika): `de_DE-thorsten-high`. Lizenz der Stimme: CC0 (Datensatz Thorsten-Voice, vom Sprecher zur freien Nutzung veröffentlicht). Alternativ `de_DE-thorsten_emotional-medium` für Szenen mit mehr Ausdruck.
- Frau Brandt (Funk): eine zweite freie Stimme (z. B. `de_DE-kerstin-low`, CC0), dazu ein Funk-Filter (schmales Frequenzband, leichtes Rauschen).
- Kennzeichnung: In der Beschreibung "Stimme: Thorsten-Voice (CC0), KI-generiert"; KI-Kennzeichnung beim Upload setzen.

## Sprechweise
- Ruhig, dunkel, eher langsam (Sprechtempo etwa 0,9 bis 1,0), kurze Sätze, Pausen vor Regelsätzen.
- Text nach Sätzen aufteilen und einzeln sprechen, damit die Betonung stabil bleibt.
- Nachbearbeitung mit FFmpeg: Hochpass tiefe Frequenzen weg, kleine Raumwirkung, Lautstärke auf etwa -16 LUFS.

## Offen (Test steht aus)
- Piper klingt bei den Thorsten-Stimmen gut verständlich, aber teils flach. Vor der ersten Folge ein Probesatz mit Nachbearbeitung prüfen.
- Falls die Stimme zu flach wirkt: `Thorsten-Voice/Kokoro` (deutsche Feinabstimmung) prüfen, aber erst nach Klärung der Lizenz.
- Nur Stimmen verwenden, deren Nutzung ausdrücklich erlaubt ist. Keine geklonten Stimmen Dritter, keine Stimm-Referenzdateien im Repo.

## Entscheidung (21.12.2026)
- Hauptstimme: **Kokoro-Deutsch, Thorsten-Feintuning** (Apache-2.0, Datensatz CC0), CPU-tauglich. Tempo 0,95 (`VOICE_SPEED`), Epoche per `KOKORO_EPOCH` (Standard Epoche 5, Alternative `ep10`).
- Rueckfall: Piper (Thorsten), wenn Kokoro nicht laedt. Umschalten mit `VOICE_ENGINE=piper`.
- Beschreibung nennt: "Stimme: Thorsten-Voice (CC0), KI-generiert"; KI-Kennzeichnung beim Upload setzen.
- Hoertest steht noch aus (Workflow "Stimmen-Test"); Auswahl ist eine Einschaetzung, kein Hoerbefund.
