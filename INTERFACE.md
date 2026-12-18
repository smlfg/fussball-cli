# Interface: fussball-cli (`fussball`)

Konsolenbefehl: `fussball` (Package `fussball`, aufrufbar als `fussball` und
`python -m fussball`). Version: `fussball --version` (Exit 0). Hilfe:
`fussball --help` und `fussball <unterkommando> --help` (Exit 0).
Read-only, kein Login.

## Globales Verhalten

- Positional genannte Namen/Suchbegriffe statt IDs: Verein und Mannschaft
  werden immer per menschlichem Namen übergeben (Umlaute/Schreibweise tolerant,
  keine Club-ID/Team-ID nötig).
- `--json` gilt global und an jeder Position: `fussball --json <cmd> ...` und
  `fussball <cmd> ... --json` (auch bei verschachtelten Unterkommandos). Mit
  `--json` steht auf stdout genau ein JSON-Objekt (kein Traceback, keine
  Prompts auf stdout; Prompts auf stderr). Zusätzlich wird JSON ausgegeben,
  wenn stdout kein TTY ist (Pipe/Agent) und kein Text erzwungen wurde. Im TTY
  ohne `--json` erscheint lesbare Textausgabe.
- Fehlerausgaben nennen den nächsten Schritt, z. B.
  `Fehler: nicht gefunden: ...` und `Nächster Schritt: ...`. Keine Tracebacks,
  auch nicht bei Strg+C/EOF.
- Usage-/Subparser-Fehler liefern mit `--json` ebenfalls genau ein JSON-Objekt
  auf stdout.
- HTTP-Verhalten: GET, `follow_redirects=False`, Timeout 15 s, eigener
  User-Agent. Erst HTTP-Status und Content-Type prüfen, dann parsen.
  404/410/3xx/falscher Content-Type → Exit 1 „nicht gefunden“; Verbindungs-/
  Timeout-Fehler und 5xx/429 → Exit 3 „Netz/Quelle“.
- 200-Antworten mit Quellhinweis statt Ergebnissen (z. B. „zu viele Treffer“,
  „Suche einschränken“, „Eingabefehler“) → Exit 3 mit nächstem Schritt, nie
  `"anzahl": 0`. Nur ausdrückliche „keine Treffer“-Seiten (z. B.
  `Keine Ergebnisse gefunden.`, leere Ergebnisliste ohne Hinweis) → Exit 0 mit
  `"anzahl": 0`.
- Font-Obfuskierung: TTF je FID einmal laden und im Prozess cachen; Content-Type
  `text/html` oder fehlende/ungültige TTF-Magic → Exit 1 „nicht gefunden“.
  Ausgaben enthalten nie PUA-Zeichen (`U+E650`–`U+E6FF`); Null-Breite-Zeichen
  (`U+200B`) werden aus Namen entfernt.
- `FUSSBALL_HEUTE=JJJJ-MM-TT` überschreibt das Systemdatum nur für
  deterministische Tests (z. B. Datumsfilter, Saison-/Matchplan-Zeitraum).
  Ungültiges Format → Exit 2 mit Hinweis auf `JJJJ-MM-TT`.

## Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | Erfolg, auch echte 0 Treffer / leere Liste / nichts zu entfernen |
| 1 | Fehler: nicht gefunden bzw. unbrauchbare Detailantwort (HTTP 404, 410, unerwarteter Redirect 3xx, falscher Content-Type, unbekannter Verein/Mannschaftsname, fehlende Datei/ical-Schreibfehler, kaputte Config) |
| 2 | Usage: falsche Argumente/Flags, ungültiger Filterwert (`--limit 0`, `--typ`, `--richtung`, `--ab`/`--bis`), mehrdeutiger Name ohne TTY, fehlender Name ohne Config |
| 3 | Netzwerk/Quelle: Verbindungs-/Timeout-Fehler, HTTP 5xx/429, Quellhinweis im 200-Body statt Ergebnissen |
| 4 | Login nötig o. ä. (reserviert; dieses Tool ist read-only ohne Login und nutzt 4 nicht) |
| 130 | Abbruch durch Strg+C/EOF, ohne Traceback |

## Unterkommandos

### `fussball suche <NAME> [--limit N]`

Vereine per Name suchen.

- `<NAME>`: Pflicht, Suchbegriff (z. B. `"ASV Heilbronn"`, `Heilbronn`).
- `--limit N`: positive Ganzzahl, Standard 10; `0`, negativ oder nicht-numerisch
  → Exit 2 mit erlaubtem Wertebereich.
- Reihenfolge: exakte Treffer vor Präfix-/Teiltreffern; ähnliche Fremdnamen
  dürfen nicht vor exakten Treffern stehen; fremde Treffer werden nicht
  erfunden.
- Text (TTY):
  ```
  1) Aramäer Heilbronn
  2) ASV Heilbronn
  ```
  Echte 0 Treffer: `Keine Vereine gefunden.` (Exit 0).
- JSON:
  ```json
  {"befehl":"suche","suchbegriff":"Heilbronn","anzahl":2,
   "vereine":[{"platz":1,"name":"Aramäer Heilbronn","ort":"74223 Flein",
               "club_id":"00K479...","slug":"aramaeer-heilbronn-wuerttemberg"}]}
  ```
- Quellhinweis (z. B. „zu viele Treffer“, „Suche einschränken“) → Exit 3.

### `fussball mannschaften [VEREIN] [--typ herren|frauen|jugend|alle]`

Mannschaften eines Vereins auflisten.

- `[VEREIN]`: optional; ohne Angabe Standard-Verein aus Config (sonst Exit 2
  mit Hinweis auf `fussball config set --verein <NAME>`).
- `--typ`: `herren` | `frauen` | `jugend` | `alle` (Standard `alle`). Filter
  wird clientseitig auf die Mannschaftsliste angewendet; unbekannter Wert →
  Exit 2 mit erlaubten Werten.
- Unbekannter Verein → Exit 1 „nicht gefunden“ mit nächstem Schritt
  (z. B. Suchbegriff prüfen oder `fussball suche <NAME>`).
- Bei mehreren passenden Vereinen: im TTY klare nummerierte Auswahl/Hinweis;
  ohne TTY Exit 2 mit Kandidatenliste, nie stillschweigend ein falscher Verein.
  Exakter Name wird bevorzugt.
- Text (TTY):
  ```
  Mannschaften von ASV Heilbronn:
  1) Herren - ASV Heilbronn
  2) D-Junioren - ASV Heilbronn I
  ```
- JSON:
  ```json
  {"befehl":"mannschaften","verein":"ASV Heilbronn","typ":"alle","anzahl":13,
   "mannschaften":[{"platz":1,"name":"Herren - ASV Heilbronn",
                    "altersklasse":"Herren","mannschaft":"ASV Heilbronn",
                    "team_id":"011MIA...","slug":"asv-heilbronn-..."}]}
  ```
- Echte leere Mannschaftsliste → Exit 0, `"anzahl":0`. Quellhinweis im
  200-Body → Exit 3.

### `fussball spiele [VEREIN] [--mannschaft NAME] [--vergangene] [--richtung kommend|vergangen] [--ab JJJJ-MM-TT] [--bis JJJJ-MM-TT] [--limit N] [--ical PFAD]`

Kommende (Standard) oder vergangene Spiele anzeigen und optional als iCal
exportieren.

- `[VEREIN]`: optional, sonst Standard-Verein aus Config (fehlt beides → Exit 2
  mit Hinweis auf `fussball config set --verein <NAME>`).
- `--mannschaft NAME`: Mannschaft per menschlichem Namen aus der
  Mannschaftsliste (z. B. `Herren`, `D-Junioren - ASV Heilbronn I`); tolerante
  Zuordnung (Groß-/Kleinschreibung, Umlaute); unbekannt → Exit 1 „nicht gefunden“,
  mehrdeutig → Exit 2, jeweils mit verfügbaren Namen als nächstem Schritt.
- `--vergangene` bzw. `--richtung vergangen`: vergangene Spiele; Standard
  kommend. `--richtung` erlaubt nur `kommend|vergangen`; anderer Wert → Exit 2
  mit erlaubten Werten. `--vergangene` und `--richtung kommend` zusammen →
  Exit 2.
- `--ab JJJJ-MM-TT`, `--bis JJJJ-MM-TT`: inklusive Datumsfilter, clientseitig
  VOR `--limit`/Sortierung angewendet. Format `JJJJ-MM-TT`; ungültiges Datum
  oder `--ab > --bis` → Exit 2 mit Hinweis auf Format.
- `--limit N`: positive Ganzzahl (Standard 10); `0`/negativ/nicht-numerisch →
  Exit 2. Filter und Sortierung laufen vor dem Limit. Reichen die Treffer einer
  Seite nicht, werden echte Folgeseiten nachgeladen, bis N passende Treffer da
  sind oder die Quelle endet. Es werden keine Seiten erfunden.
- Datenabruf:
  - Verein ohne `--mannschaft`: kommend `/ajax.club.next.games/-/id/<CLUB_ID>/mode/PAGE`,
    vergangen `/ajax.club.prev.games/-/id/<CLUB_ID>/mode/PAGE` (Quelle liefert
    dort live nur Seite 1 mit bis zu 10 Spielen; `/offset/...` wird live
    ignoriert).
  - Mannschaft, vergangen: `/ajax.team.prev.games/-/mode/PAGE/team-id/<TEAM_ID>`
    (Seite 1, clientseitige Filter/Limit).
  - Mannschaft, kommend: `/ajax.team.matchplan.loadmore/-/datum-bis/<SAISONENDE>/datum-von/<HEUTE>/id/<CLUB_ID>/match-type/-1/mime-type/JSON/mode/PAGE/show-venues/false/team-id/<TEAM_ID>`
    (JSON `{"success":true,"html":"...","lastIndex":...,"final":...}`; Seite 1
    ohne Query, Folgeseiten mit `?offset=10`, `?offset=20`, … solange
    `final` false ist; `datum-von` = `FUSSBALL_HEUTE`/heute, `datum-bis` =
    30.06. der laufenden Saison, d. h. 30.06.<Jahr> bzw. 30.06.<Jahr+1> ab
    Juli). Inhalt-Type muss JSON sein, sonst Exit 1; `success=false` oder
    Quellhinweis → Exit 3.
- `--ical PFAD`: schreibt einen RFC-5545-Kalender (`.ics`, `VCALENDAR`,
  `VEVENT` je Spiel mit `UID`, `SUMMARY` „Heim - Gast“, `DTSTART` lokale
  Anstoßzeit, `DESCRIPTION` Wettbewerb) an `PFAD`; Fehler beim Schreiben →
  Exit 1 mit nächstem Schritt. Ausgabe/JSON nennt den Pfad zusätzlich.
- Ausgabe Text (TTY), kommend:
  ```
  Kommende Spiele von ASV Heilbronn:
  1) 19.12.2026 09:11  ASV Heilbronn 1 - SV Heilbronn am Leinbach I  [E-Junioren | Hallen-Bezirksturnier]
  ```
  mit `--mannschaft`: `Kommende Spiele von ASV Heilbronn (Herren):`; vergangen:
  `Vergangene Spiele von ASV Heilbronn (Herren):` und Ergebnis zwischen
  Begegnung und Wettbewerb (`... 2:2  [Kreisliga B]`). Fehlende Anstoßzeit:
  `--:--`; fehlendes Ergebnis: kein Ergebnis bzw. `-`.
- JSON:
  ```json
  {"befehl":"spiele","verein":"ASV Heilbronn","mannschaft":"Herren",
   "richtung":"vergangen","vergangene":true,
   "filter":{"ab":null,"bis":null},"limit":3,"anzahl":3,
   "spiele":[{"datum":"2026-11-29","uhrzeit":"12:30",
              "heim":"ASV Heilbronn","gast":"NK Croatia Heilbronn",
              "wettbewerb":"Kreisliga B","altersklasse":"Herren",
              "ergebnis":"2:2","hinweis":null,"kennung":"..."}]}
  ```
  `datum` ISO `JJJJ-MM-TT`, `uhrzeit` `HH:MM` oder `null`, `ergebnis` z. B.
  `"2:2"` oder `null`.
- Echte leere Spieleliste → Exit 0, `"anzahl":0`; Quellhinweis im 200-Body →
  Exit 3.

### `fussball tabelle [VEREIN] [--mannschaft NAME]`

Aktuelle Ligatabelle einer Mannschaft anzeigen.

- `[VEREIN]`: optional, sonst Standard-Verein aus Config.
- `--mannschaft NAME`: menschlicher Name; ohne Angabe wird die 1. Herren-
  Mannschaft bevorzugt (exakt „Herren“, nicht „Herren Ü32“), sonst die erste
  gefundene Mannschaft mit Tabelle.
- Ablauf: Mannschaftsliste → Mannschaftsseite
  `/mannschaft/<slug>/-/saison/<SAISON>/team-id/<TEAM_ID>` → exakte
  Tabellen-URL (`ajax.team.table/-/saison/<SAISON>/staffel/<STAFFEL>/team-id/<TEAM_ID>`)
  → Tabelle parsen. Redirect auf eine frühere Saison (3xx) → Exit 1 „nicht
  gefunden“.
- Text (TTY):
  ```
  Tabelle für Aramäer Heilbronn (Herren):
  Pl. | Mannschaft | Sp. | G | U | V | Tore | Diff. | Pkt.
  1. Aramäer Heilbronn | 15 | 12 | 0 | 3 | 65:21 | +44 | 36
  ```
- JSON:
  ```json
  {"befehl":"tabelle","verein":"Aramäer Heilbronn","mannschaft":"Herren",
   "staffel":"...","anzahl":14,
   "tabelle":[{"platz":1,"mannschaft":"Aramäer Heilbronn","spiele":15,
               "siege":12,"unentschieden":0,"niederlagen":3,
               "tore":"65:21","tordifferenz":"+44","punkte":36}]}
  ```
- Echte leere Tabelle → Exit 0, `"anzahl":0`; Quellhinweis → Exit 3.

### `fussball watch [add|list|check|remove]`

Gespeicherte Verein-/Mannschaftssuche auf neue Ergebnisse oder
Spielplan-Änderungen prüfen. Zustand in `watch.json` (siehe Config-Pfade),
Datei 0600, keine Secrets.

- `fussball watch` oder `fussball watch list`: Watches nummeriert auflisten.
  JSON: `{"befehl":"watch","aktion":"list","anzahl":N,"watches":[...]}`.
  Keine Watches → Exit 0, `"anzahl":0`.
- `fussball watch add <VEREIN> [--mannschaft NAME]`: Watch speichern (ohne
  Netzwerk). Doppelte Watches werden nicht dupliziert (Exit 0 mit Hinweis).
  JSON: `{"befehl":"watch","aktion":"add","anzahl":N,"watch":{...}}`.
- `fussball watch remove <VEREIN> [--mannschaft NAME]`: passenden Watch
  entfernen; idempotent (nichts gefunden → Exit 0, `"anzahl":0`).
- `fussball watch check`: je Watch kommende Spiele (und Ergebnisse) abrufen,
  mit letztem Snapshot vergleichen und neue Spiele/Ergebnis- oder
  Anstoßzeit-Änderungen melden; Snapshot danach speichern. Erster Check legt
  den Basissnapshot an. Text: `Neue Ergebnisse oder Änderungen:` bzw.
  `Keine neuen Ergebnisse oder Änderungen.`. JSON:
  `{"befehl":"watch","aktion":"check","anzahl":<Anzahl Änderungen>,
    "aenderungen":N,"watches":[{"verein":"...","mannschaft":null,
    "neu":[...],"geaendert":[...]}]}`.
  Echte leere Spieleantwort → Exit 0, `"anzahl":0`; Quellhinweis im 200-Body
  → Exit 3 mit nächstem Schritt (z. B. `fussball suche <VEREIN>`), niemals
  „keine neuen Ergebnisse“.
- Ein Watch mit unbekanntem Verein/Quellfehler → Exit 1/3 mit nächstem Schritt.

### `fussball config [show|set|reset]`

Standard-Verein/-Mannschaft lokal speichern (Datei 0600, kein Login/Passwort).

- `fussball config` oder `fussball config show`: aktuelle Werte anzeigen.
  Text: `Verein: ...` / `Mannschaft: ...` bzw. `Keine Konfiguration gesetzt.`.
  JSON: `{"befehl":"config","aktion":"show","verein":null,"mannschaft":null}`.
- `fussball config set [--verein NAME] [--mannschaft NAME]`: Werte setzen;
  mindestens eine Option nötig, sonst Exit 2 mit Hinweis auf die Flags.
  JSON: `{"befehl":"config","aktion":"set","verein":"...","mannschaft":"..."}`.
- `fussball config reset`: Werte löschen (idempotent), Exit 0.
  JSON: `{"befehl":"config","aktion":"reset","verein":null,"mannschaft":null}`.
- Kaputte Config-Datei → Exit 1 mit nächstem Schritt
  (`fussball config reset`), kein Traceback.

## Umgebungsvariablen

| Variable | Bedeutung |
|---|---|
| `FUSSBALL_BASE_URL` | Basis-URL, Standard `https://www.fussball.de`; muss `http://` oder `https://` sein, sonst Exit 2 mit nächstem Schritt |
| `FUSSBALL_HEUTE` | nur Test: heutiges Datum `JJJJ-MM-TT` für Datums-/Saisonlogik; ungültig → Exit 2 |
| `FUSSBALL_CONFIG_DIR` | überschreibt das Config-Verzeichnis (sonst `$XDG_CONFIG_HOME/fussball`, sonst `~/.config/fussball`) |
| `XDG_CONFIG_HOME` | Standard-Basis für Config-Verzeichnis, wenn `FUSSBALL_CONFIG_DIR` nicht gesetzt ist |

Es gibt keine Credential-Env-Variablen und kein Login.

## Config-Pfade

- Config-Verzeichnis: `FUSSBALL_CONFIG_DIR` → `$XDG_CONFIG_HOME/fussball` →
  `~/.config/fussball`. Verzeichnis mit Rechten 0700 anlegen.
- `config.json`: `{"verein": "ASV Heilbronn", "mannschaft": "Herren"}`,
  Dateirechte 0600.
- `watch.json`: `{"watches": [{"verein": "ASV Heilbronn",
  "mannschaft": null, "snapshot": {...}}]}`, Dateirechte 0600.

## Ausgabeformat (Text/JSON)

| Befehl | Text im TTY | JSON-Schlüssel (Auszug) |
|---|---|---|
| `suche` | nummerierte Vereinsnamen | `befehl`, `suchbegriff`, `anzahl`, `vereine[]` (`platz`, `name`, `ort`, `club_id`, `slug`) |
| `mannschaften` | Kopfzeile + nummerierte Namen | `befehl`, `verein`, `typ`, `anzahl`, `mannschaften[]` (`platz`, `name`, `altersklasse`, `mannschaft`, `team_id`, `slug`) |
| `spiele` | Kopfzeile + Spielzeilen | `befehl`, `verein`, `mannschaft`, `richtung`, `vergangene`, `filter`, `limit`, `anzahl`, `spiele[]` (`datum`, `uhrzeit`, `heim`, `gast`, `wettbewerb`, `altersklasse`, `ergebnis`, `hinweis`, `kennung`), ggf. `ical` |
| `tabelle` | Kopfzeile + Tabelle | `befehl`, `verein`, `mannschaft`, `staffel`, `anzahl`, `tabelle[]` (`platz`, `mannschaft`, `spiele`, `siege`, `unentschieden`, `niederlagen`, `tore`, `tordifferenz`, `punkte`) |
| `watch` | Klartextliste/Änderungen | `befehl`, `aktion`, `anzahl` (Liste: Watches; Check: Änderungen), `watches[]` bzw. `watch` |
| `config` | `Verein:`/`Mannschaft:` | `befehl`, `aktion`, `verein`, `mannschaft` |

Fehler in JSON-Form (stdout genau ein Objekt):
`{"fehler":"nicht gefunden: ...","naechster_schritt":"...","exit_code":1}` –
niemals `"anzahl": 0` bei Fehlern. In Textform gehen
`Fehler: ...`/`Nächster Schritt: ...` auf stderr.
