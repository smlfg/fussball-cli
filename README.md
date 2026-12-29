# fussball-cli

FUSSBALL.DE im Terminal: Vereine per Name suchen, Mannschaften auflisten,
kommende und vergangene Spiele mit dekodierten Anstoßzeiten und Ergebnissen
anzeigen, Spielplan als iCal exportieren, Ligatabelle anzeigen, Watch für neue
Ergebnisse/Änderungen und lokale Standard-Konfiguration. Read-only, kein Login.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/fussball-cli
fussball suche Heilbronn --limit 5
fussball suche "ASV Heilbronn"
fussball mannschaften "ASV Heilbronn"
fussball spiele "ASV Heilbronn" --limit 5
fussball spiele "ASV Heilbronn" --mannschaft "Herren" --vergangene --limit 3
fussball tabelle "Aramäer Heilbronn"
```

Die Installation per `pipx` legt den Befehl `fussball` in den PATH. Verein und
Mannschaft werden immer per Name angegeben, nie als interne ID.

## Befehle

- `fussball suche <NAME> [--limit N]` – Vereine per Name suchen.
- `fussball mannschaften [VEREIN] [--typ herren|frauen|jugend|alle]` –
  Mannschaften eines Vereins.
- `fussball spiele [VEREIN] [--mannschaft NAME] [--vergangene] [--richtung kommend|vergangen] [--ab JJJJ-MM-TT] [--bis JJJJ-MM-TT] [--limit N] [--ical PFAD]`
  – kommende/vergangene Spiele anzeigen, nach Mannschaft/Datum filtern,
  iCal exportieren. Filter werden vor `--limit` angewendet.
- `fussball tabelle [VEREIN] [--mannschaft NAME]` – aktuelle Ligatabelle
  (Standard: 1. Herren bzw. erste Mannschaft mit Tabelle).
- `fussball watch [add|list|check|remove]` – gespeicherte Vereine/Mannschaften
  auf neue Ergebnisse oder Spielplan-Änderungen prüfen.
- `fussball config [show|set|reset]` – Standard-Verein/-Mannschaft speichern.

Beispiele:

```bash
fussball spiele "ASV Heilbronn" --ab 2026-12-19 --limit 5
fussball spiele "ASV Heilbronn" --ical spielplan.ics
fussball watch add "ASV Heilbronn" --mannschaft "Herren"
fussball watch check
fussball config set --verein "ASV Heilbronn" --mannschaft "Herren"
fussball spiele --limit 5
```

Globales `--json` funktioniert vor und nach dem Unterkommando (auch im TTY):
`fussball --json suche "ASV Heilbronn"` und
`fussball suche "ASV Heilbronn" --json`. Ohne `--json` und außerhalb eines
Terminals (Pipe/Agent) ist die Ausgabe ebenfalls JSON; im Terminal erscheint
lesbarer Text. `fussball --version` und `fussball --help` enden mit Exit 0.

## Konfiguration

- `FUSSBALL_BASE_URL` – Basis-URL (Standard `https://www.fussball.de`), z. B.
  für Tests gegen einen Fake-Server.
- `FUSSBALL_HEUTE=JJJJ-MM-TT` – nur für deterministische Tests: setzt das
  heutige Datum.
- `FUSSBALL_CONFIG_DIR` bzw. `$XDG_CONFIG_HOME/fussball` bzw.
  `~/.config/fussball` – Config-Verzeichnis mit `config.json` und `watch.json`
  (Dateirechte 0600, keine Secrets, kein Login).

## Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | Erfolg, auch echte 0 Treffer / leere Liste |
| 1 | Fehler/nicht gefunden (404, 410, unerwarteter Redirect, falscher Content-Type, Schreibfehler, kaputte Config) |
| 2 | Usage: falsche Argumente oder ungültiger Filterwert |
| 3 | Netzwerk-/Quellfehler oder Quellhinweis statt Ergebnissen |
| 4 | Login nötig o. ä. (reserviert, wird nicht verwendet) |

## Hinweis

Dieses Tool ist inoffiziell und steht in keiner Verbindung zum DFB oder zu
FUSSBALL.DE. Es nutzt ausschließlich öffentlich abrufbare, lesende Seiten und
Ajax-Endpunkte; es gibt kein Login und keine schreibenden Aktionen. Die
Struktur der Website kann sich ändern. Vollständiges Interface:
[INTERFACE.md](INTERFACE.md), Anforderungen: [ANFORDERUNGEN.md](ANFORDERUNGEN.md).

## Verifikation

Offline-Gate (pytest acceptance/harness, pii_guard), JSON-Verdict auf stdout:

```bash
python3 scripts/verify_gate.py
```

Git-Hook aktivieren: `git config core.hooksPath .githooks`

## Lizenz

MIT (Copyright smlfg) – siehe [LICENSE](LICENSE).
