# Anforderungen: fussball-cli (`fussball`)

## Zweck

`fussball` macht das öffentliche DFB-Portal FUSSBALL.DE
(`https://www.fussball.de`) im Terminal nutzbar: Vereine per Name suchen,
Mannschaften eines Vereins auflisten, kommende und vergangene Spiele mit sauber
dekodierten Anstoßzeiten und Ergebnissen anzeigen, den Spielplan als iCal
(`.ics`) exportieren, die aktuelle Ligatabelle einer Mannschaft anzeigen,
gespeicherte Vereine/Mannschaften per Watch auf neue Ergebnisse oder
Spielplan-Änderungen prüfen und Standard-Verein/-Mannschaft lokal speichern.
Das Tool ist read-only, benötigt kein Login und verlangt von Menschen Namen
statt interner Club- oder Team-IDs.

## Nutzer-Aufgaben

- „Wann spielt ASV Heilbronn am Wochenende?“ → `fussball spiele "ASV Heilbronn" --limit 5`
- „Welche Mannschaften hat Aramäer Heilbronn?“ → `fussball mannschaften "Aramäer Heilbronn"`
- „Wie steht die erste Mannschaft in der Tabelle?“ → `fussball tabelle "Aramäer Heilbronn"`
- „Zeig mir die letzten Ergebnisse der Herren.“ → `fussball spiele "ASV Heilbronn" --mannschaft "Herren" --vergangene --limit 3`
- „Exportiere mir den Spielplan als .ics.“ → `fussball spiele "ASV Heilbronn" --ical spielplan.ics`
- „Sag mir, wenn sich Ergebnisse oder Anstoßzeiten ändern.“ → `fussball watch add "ASV Heilbronn"` und später `fussball watch check`
- „Merke ASV Heilbronn als Standard.“ → `fussball config set --verein "ASV Heilbronn" --mannschaft "Herren"`

## Nachfrage

Demand-Gate vom 18.12.2026 (Quelle:
`/home/box/cli-daily/demand-1218/demand.md`, Stand 18.12.2026): 77 GitHub-Repos
zu fussball.de, davon aktiv bis 17./18.12.2026 u. a. `gju/fubade-ics` (★6),
`Zetabytes/fussball_de_api` (★5, 09/2026),
`BuZZ-dEE/fussball-de-matchplan-grabber` (★5, 09/2026),
`sinisa-vasiljevic/heimspielplaner_fussball_de` (12/2026),
`CZ1979/fussball-de-widget` (12/2026),
`MyHomeTSV/fussball-widgets` (12/2026) und `tim-f-dev/football-ics`
(12/2026); dazu kommerzielle APIs (api-fussball, Crawlora MCP auf Glama) und
Einzelpakete auf npm (113 Downloads/Monat). Lücke: kein universelles
Open-Source-CLI auf GitHub/PyPI (`fussball-cli`/`fussballde` 404), kein
Open-Source-MCP, `maschinenlesbar-org` = 0.

## Datenquelle

- Offizielles DFB-Portal FUSSBALL.DE, `https://www.fussball.de`, Basis-URL per
  `FUSSBALL_BASE_URL` überschreibbar (Fake-Server in Tests).
- Lesende GET-Aufrufe auf öffentliche Seiten/Ajax-Endpunkte:
  - Vereinssuche: `/suche/-/text/<QUERY>` (HTML, Abschnitt
    `#club-search-results`).
  - Verein und Mannschaften: `/verein/<slug>/-/id/<CLUB_ID>`,
    `/ajax.club.teams/-/action/search/id/<CLUB_ID>`.
  - Spiele: `/ajax.club.next.games`, `/ajax.club.prev.games`,
    `/ajax.team.next.games`, `/ajax.team.prev.games`,
    `/ajax.team.matchplan.loadmore` (JSON, echte Folgeseiten via `?offset=10`).
  - Mannschaftsseite `/mannschaft/<slug>/-/saison/<SAISON>/team-id/<TEAM_ID>`
    und Tabellen-Endpunkt `/ajax.team.table/...`.
  - Font-Obfuskierung: `/export.fontface/-/format/ttf/id/<FID>/type/font`
    (TTF; mit `fontTools.ttLib.TTFont.getBestCmap()` dekodieren, je FID cachen,
    niemals PUA-Zeichen `U+E650`–`U+E6FF` roh ausgeben).
- `robots.txt` erlaubt `/`; `/*-service/` und `/tippy/` werden nie aufgerufen.
- Keine schreibenden Aktionen, kein Login, keine Zugangsdaten.

## Grenzen und Hinweise

- Inoffizielles, nicht von FUSSBALL.DE/DFB unterstütztes Tool; die
  HTML-/Ajax-Struktur kann sich jederzeit ändern.
- Nur lesend live getestet (18.12.2026, GET mit Browser-User-Agent, kein
  Captcha/Cloudflare). Live-Erkundung und Mitschnitte: `scratch/live/`.
- Read-only: kein Schreiben auf fussball.de, keine Buchungen, keine Logins.
  Lokale Schreibzugriffe betreffen nur Config/Watch-Datei (0600) und einen vom
  Nutzer genannten iCal-Pfad.
- Fehlende/geänderte Quellantworten gelten nie stillschweigend als leere
  Trefferliste: echte „keine Treffer“ → Exit 0 mit `anzahl` 0, Quellhinweise
  („zu viele Treffer“, „Suche einschränken“, Eingabefehler) → Fehler-Exit mit
  nächstem Schritt.
- Keine echten Personendaten in Repo, Fixtures oder Logs; Fixtures sind
  gekürzte öffentliche Live-Antworten mit Vereins-/Mannschaftsnamen.
- Lizenz: MIT (Copyright smlfg).
