# Nachtschicht 100 – Regeln für alle Agents

## Format
- Hochformat 1080x1920, 30 fps, Folgen 80–130 Sekunden.
- Wortweise Untertitel, höchstens 3 Wörter gleichzeitig, aktuelles Wort farbig.
- Wichtiges liegt in der mittleren Safe-Zone (je 130 px Rand links und rechts).
- Jede Folge endet mit einem Cliffhanger und einer Abstimmungsfrage (Option A oder B per Kommentar).

## Originalität
- Eigene Serie mit eigenem Namen, eigenen Figuren, eigener Story. Keine Figuren, Namen, Logos oder Szenen aus fremden Serien oder Spielen.
- Keine echten Personen, Vereine oder Marken.
- KI-Kennzeichnung beim Upload setzen.

## Konsistenz
- `story/bible.md` ist die einzige Quelle für Figuren und Regeln der Welt.
- `story/state.json` hält den Stand (Folgennummer, offene Entscheidungen, Beziehungen). Jede Folge aktualisiert ihn.
- Keine Figur, kein Ort und kein Hintergrund, die nicht in Bibel oder `schema/backgrounds.json` stehen.

## Token-Sparen
- Agents lesen nur die Dateien, die sie brauchen (Bibel, Zustand, letzte Folge).
- Agent-Ergebnis ist immer eine Datei, nie ein langer Chat-Text.
- Eskalation nur bei Fehlschlag: haiku → sonnet → opus, nie auf derselben Stufe wiederholen.

## Öffentliches Repo
- Dieses Repo ist öffentlich. Alles, was hier liegt, kann jeder lesen, auch Workflow-Logs.
- Keine Zugangsdaten, keine Telegram-IDs, keine Stimm-Referenzdateien, keine privaten Dateien.
- Folgen-JSON erst am Tag der Veröffentlichung erzeugen und pushen (Spoiler-Schutz). Die Story-Bibel ist öffentlich und enthält keine Geheimnisse der Handlung, die später kommen.
- Logs geben nie Sprechtext kommender Folgen aus.

## Geheimnisse
Zugangsdaten stehen nur in GitHub Secrets, nie in Dateien, Logs oder Chat.
