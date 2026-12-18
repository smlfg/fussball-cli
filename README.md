# fussball-cli

Offizielles DFB-Portal FUSSBALL.DE im Terminal: Vereine per Name suchen,
Mannschaften auflisten, kommende und vergangene Spiele mit Anstoßzeiten und
Ergebnissen anzeigen, Spielplan als iCal exportieren, Ligatabelle zeigen und
Watch für neue Ergebnisse/Spielplan-Änderungen. Read-only, kein Login.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/fussball-cli
fussball suche Heilbronn --limit 5
fussball mannschaften "ASV Heilbronn"
fussball spiele "ASV Heilbronn" --limit 5
fussball tabelle "Aramäer Heilbronn"
```

## Bedienung

- `fussball suche <NAME> [--limit N]` – Vereine per Name suchen.
- `fussball mannschaften <VEREIN> [--typ herren|frauen|jugend|alle]` – Mannschaften eines Vereins.
- `fussball spiele <VEREIN> [--mannschaft NAME] [--vergangene] [--limit N] [--ical PFAD]` – Spiele anzeigen/exportieren.
- `fussball tabelle <VEREIN> [--mannschaft NAME]` – aktuelle Ligatabelle.
- `fussball watch [add|list|check|remove]` – gespeicherte Suchen beobachten.
- `fussball config [show|set|reset]` – Standard-Verein/-Mannschaft lokal speichern.

Verein und Mannschaft werden immer per Name angegeben (keine internen IDs).
`--json` funktioniert vor und nach dem Unterkommando, auch im TTY.
Die Basis-URL lässt sich über `FUSSBALL_BASE_URL` überschreiben.

## Entwicklung

```bash
python3 tests/harness/ux_check.py . --spec-only
python3 -m venv scratch/venv
scratch/venv/bin/pytest -q
```

Die UX-Spezifikation liegt in [docs/UX.md](docs/UX.md).
