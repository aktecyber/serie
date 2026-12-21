# Pipeline: Ablauf einer Folge

```
Kommentare ──► [1 Kommentar-Auswerter] ──► votes/latest.json
                                              │
                                              ▼
              [2 Story-Architekt] ◄── story/state.json + story/recap.md
                       │ plan_next.md          (+ Experte Story)
                       ▼
              [3 Skript-Autor] ──► story/episodes/EPxx.json ──► [Format-Prüfer]
                       │
                       ▼
              [4 Produzent] ── setzt ein: Grafik-Regie, Stimm-Regie, Schnitt-Regie
                       │          (jeweils mit Experte: Grafik / Stimme+Sound)
                       ▼
                 fertiges Video
                       │
                       ▼
              [5 Plattform-Agent] ── Tagestrends, Thumbnail, Beschreibung, Hashtags
                       │              (mit Experte Plattform)
                       ▼
              [6 Upload-Freigabe] ── Checkliste ──► Upload (Skript, nicht LLM)
                       │
        kurz vor nächstem Upload
                       ▼
              [7 Analyst] ── Kommentare + Kennzahlen ──► feedback/latest.md
                       │         Aufträge an Agents und Experten
                       ▼
              [9 Viralitäts-Scout] ── wöchentlich ──► wissen/viralitaet.md
                       │
                       ▼
              Experten aktualisieren wissen/*.md (wöchentlich, mit Quellen)

   [8 Techniker] ── liest Fehler aus Actions-Logs, darf Code reparieren (mit Leitplanken)
```

## Was läuft als Code, was als Claude
| Schritt | Umsetzung | Modell |
|---|---|---|
| Kommentare holen und Gewinner bestimmen | `scripts/fetch_comments.py` | keins |
| Auswerter prüft Ergebnis (Spam, zu wenig Stimmen) | Agent | haiku |
| Story-Plan | Agent | opus |
| Skript-JSON | Agent | sonnet |
| JSON prüfen | Skript + Agent | haiku |
| Produktion (Grafik, Stimme, Schnitt) | Produzent + Regie-Agents, Renderer als Code | sonnet |
| Trend, Thumbnail, Beschreibung | Agent | sonnet |
| Freigabe-Checkliste | Agent | haiku |
| Upload | Skript | keins |
| Analyse | Agent | sonnet |
| Viralitäts-Recherche (wöchentlich, vor den Experten) | Agent | sonnet |
| Experten-Update (wöchentlich) | Agent | sonnet |
| Technik-Reparatur | Agent, bei Misserfolg Eskalation | sonnet, dann opus |

## Gedächtnis der Story
- `story/state.json`: harte Fakten (Folgennummer, Beziehungen, offene Entscheidung).
- `story/recap.md`: fortlaufende Kurzfassung aller bisherigen Folgen (je Folge 3–5 Sätze). Der Skript-Autor liest Bibel, Zustand und Recap, nicht alle alten Folgen. Das spart Tokens und vergisst nichts.

## Freigaben
- Öffentlich hochgeladen wird nur, wenn die Repository-Variable `SERIE_LIVE` auf `true` steht und die Freigabe-Checkliste bestanden ist.
- Vorschau mit Stopp-Knopf vor dem Upload (wie bei AkteCyber, eigener Bot).
