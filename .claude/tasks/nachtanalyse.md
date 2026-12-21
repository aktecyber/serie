# Aufgabe: Nachtanalyse Nachtschicht 100 (taeglich, geplante Claude-Aufgabe)

Du arbeitest allein. Ergebnis sind Dateien und ein Commit. `.claude/CLAUDE.md` gilt.
1. Repo `aktecyber/serie` pullen. Lies `votes/published.json`, `votes/latest.json`, `feedback/latest.md`, `wissen/*.md`.
2. Kennzahlen der letzten Folge holen (nur lesen): vidIQ-Tools `vidiq_video_stats`, `vidiq_video_comments`, `vidiq_comment_insights` fuer die `video_id` aus `published.json` (kostenlose Aufrufe bevorzugen, bei Credit-Kosten nur wenn Balance > 30 und hoechstens 10 Credits).
3. Auswerten: Haltequote/Abbrueche (falls verfuegbar), Kommentare (Lob, Kritik an Stimme/Grafik/Tempo), Abstimmungsbeteiligung.
4. Schreibe `feedback/latest.md` (max. 40 Zeilen): was lief gut, was schlecht, 3 konkrete Auftraege je an Skript, Stimme, Grafik. Keine Namen von Kommentierenden.
5. Aktualisiere bei klaren Erkenntnissen `wissen/<gebiet>.md` (story, grafik, stimme_sound, plattform) kurz mit Quelle/Datum (Datei bleibt unter 150 Zeilen).
6. Einmal pro Woche (Montag): `wissen/viralitaet.md` per Web-Recherche auffrischen (Hooks, Laengen, Formate, Sounds, Algorithmus).
7. Committen und pushen. Bericht in 3 Zeilen.
