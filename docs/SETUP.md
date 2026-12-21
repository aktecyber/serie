# Einrichtung (einmalig, Nutzer)

1. **YouTube-Kanal** fuer die Serie anlegen. Kanal-ID notieren (YouTube Studio > Einstellungen > Kanal > Erweitert).
2. **Google Cloud**: neues Projekt, "YouTube Data API v3" aktivieren, OAuth-Client (Typ Desktop/Web) erstellen, Refresh-Token fuer den Serien-Kanal holen (Scope `youtube`; Kommentare brauchen ebenfalls diesen Scope).
   Hinweis: Uploads aus ungeprueften API-Projekten werden von YouTube auf "privat" gesetzt, bis das Projekt ein Audit besteht (Formular "YouTube API Services - Audit and Quota Extension"). Solange bleibt der Upload privat; oeffentlich schaltest du manuell oder nach bestandenem Audit.
3. **API-Key** (nur lesen) fuer Kommentare: im selben Projekt einen API-Schluessel erstellen (auf YouTube Data API v3 beschraenken).
4. **GitHub Secrets** im Repo `aktecyber/serie` (Settings > Secrets and variables > Actions):
   `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`, `YOUTUBE_EXPECTED_CHANNEL_ID`, `YOUTUBE_API_KEY`.
5. **Variable** `SERIE_LIVE` = `false` (Standard, Upload privat). Auf `true` stellen, wenn alles geprueft ist.
6. Optional TikTok ueber Buffer (`BUFFER_API_KEY`): spaeter, nach dem YouTube-Start.
