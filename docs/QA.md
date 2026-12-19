# Pflicht-QA fussball-cli (`fussball`)

- Datum: 19.12.2026
- Version: `fussball 0.1.0`
- Commit: `b05e98db10101135103b949678590768ab0d2717`
- Installation: `pipx install git+https://github.com/smlfg/fussball-cli` in `scratch/pipx` (Protokoll `scratch/qa/pipx-install.log`, `direct_url.json` zeigt o. g. Commit)
- Prüfart: Pflicht-QA durch separaten Prüfer, find -> file; keine Code-Änderungen
- Aufruf: ausschließlich über `PATH=$PWD/scratch/pipx/bin:$PATH fussball ...`

## Prüftabelle

| Prüfung | Befehl | Erwartet | Ergebnis | Beleg (gekürzt) |
|---|---|---|---|---|
| Frische pipx-Installation | `PATH=$PWD/scratch/pipx/bin:$PATH fussball --version` | Exit 0, Version, Commit b05e98d | OK | Log `done!`, `installed package fussball-cli 0.1.0`; `fussball 0.1.0`, Exit 0 |
| Hilfe und Version | `fussball --help`, `fussball --version`, `<sub> --help` | alle Exit 0 | OK | 6 Unterkommandos und Hauptbefehl Exit 0, `scratch/qa/live_extra.txt` |
| Schnellstart fake: Suche Ort | `script -qec 'fussball suche Heilbronn --limit 5' scratch/qa/fake_2.log` | 5 nummerierte Vereine, Text, Exit 0 | OK | `1) Aramäer Heilbronn` bis `5) FC Kirchhausen`, `COMMAND_EXIT_CODE="0"` |
| Schnellstart fake: Suche Name | `script -qec 'fussball suche "ASV Heilbronn"' scratch/qa/fake_3.log` | `1) ASV Heilbronn`, Exit 0 | OK | `1) ASV Heilbronn`, Exit 0 |
| Schnellstart fake: Mannschaften | `script -qec 'fussball mannschaften "ASV Heilbronn"' scratch/qa/fake_4.log` | Mannschaftsliste, Exit 0 | OK | `Mannschaften von ASV Heilbronn:` + 13 Einträge, Exit 0 |
| Schnellstart fake: Spiele kommend | `script -qec 'fussball spiele "ASV Heilbronn" --limit 5' scratch/qa/fake_5.log` | 5 Spiele, Umlaute/Zeiten sauber, Exit 0 | OK | `1) 19.12.2026 09:11 ASV Heilbronn 1 - SV Heilbronn am Leinbach I`, Exit 0 |
| Schnellstart fake: Spiele vergangen | `script -qec 'fussball spiele "ASV Heilbronn" --mannschaft "Herren" --vergangene --limit 3' scratch/qa/fake_6.log` | 3 Ergebnisse `2:2`, `2:3`, `8:0`, Exit 0 | OK | `1) 29.11.2026 12:30 ... 2:2 [Kreisliga B]`, Exit 0 |
| Schnellstart fake: Tabelle | `script -qec 'fussball tabelle "Aramäer Heilbronn"' scratch/qa/fake_7.log` | lesbare Tabelle, Exit 0 | OK | `1. Aramäer Heilbronn / 15 / 12 / 0 / 3 / 65:21 / +44 / 36`, Exit 0 |
| Schnellstart live: Suche Ort | `script -qec 'fussball suche Heilbronn --limit 5' scratch/qa/live_2.log` | echte Treffer, Exit 0 | OK | 5 Vereine `Aramäer Heilbronn` .. `FC Kirchhausen`, Exit 0 |
| Schnellstart live: Suche Name | `script -qec 'fussball suche "ASV Heilbronn"' scratch/qa/live_3.log` | `ASV Heilbronn`, Exit 0 | OK | `1) ASV Heilbronn`, Exit 0 |
| Schnellstart live: Mannschaften | `script -qec 'fussball mannschaften "ASV Heilbronn"' scratch/qa/live_4.log` | 13 Mannschaften, Exit 0 | OK | `Herren - ASV Heilbronn` + 12 Jugendteams, Exit 0 |
| Schnellstart live: Spiele kommend | `script -qec 'fussball spiele "ASV Heilbronn" --limit 5' scratch/qa/live_5.log` | 5 kommende Spiele, Exit 0 | FAIL | Exit 1: `nicht gefunden: unerwarteter Inhaltstyp unbekannt statt TTF`; siehe QA-FAILS F1 |
| Schnellstart live: Spiele vergangen | `fussball spiele "ASV Heilbronn" --mannschaft "Herren" --vergangene --limit 3` | 3 Ergebnisse, Exit 0 | FAIL | Exit 1: gleicher TTF-Content-Type-Fehler; siehe QA-FAILS F1 |
| Schnellstart live: Tabelle | `script -qec 'fussball tabelle "Aramäer Heilbronn"' scratch/qa/live_7.log` | echte Tabelle, Exit 0 | OK | `1. Aramäer Heilbronn / 15 / 12 / 0 / 3 / 65:21 / +44 / 36`, 16 Zeilen, Exit 0 |
| Live fremder Name: Suche | `fussball suche Botenheim --limit 5 --json` | Treffer TSV Botenheim, Exit 0 | OK | `anzahl 1`, `TSV Botenheim`, `74336 Brackenheim`, Exit 0 |
| Live fremder Name: Mannschaften | `fussball mannschaften "TSV Botenheim" --json` | Mannschaften, Exit 0 | OK | `anzahl 20`, `Herren Ü32`, `Herren`, `Herren II`, Exit 0 |
| Live fremder Name: Tabelle | `fussball tabelle "TSV Botenheim" --json` | Tabelle, Exit 0 | OK | Staffel `031990GCKK...`, 16 Einträge, TSV Botenheim Platz 3, Exit 0 |
| Live Filter `--typ` | `fussball mannschaften "ASV Heilbronn" --typ herren/jugend/frauen/alle --json` | jeder Treffer passt zum Typ | OK | herren 1 (nur Herren), jugend 12 (nur D-/E-Junioren), frauen 0, alle 13 = Summe; Exit 0 |
| Live Mannschaftsauswahl | `fussball tabelle "TSV Botenheim" --mannschaft "Herren - TSV Botenheim" --json`; `--mannschaft Herren` | exakter Name trifft; mehrdeutig Exit 2 mit Kandidaten | OK | exakter Name Exit 0; `Herren` mehrdeutig Exit 2 mit verfügbaren Namen |
| Live Spiele Mannschaft kommend | `fussball spiele "ASV Heilbronn" --mannschaft Herren --limit 3 --json` | Spiele, Exit 0 | FAIL | Exit 1: `unerwarteter Inhaltstyp text/html; charset=utf-8 statt JSON`; siehe QA-FAILS F2 |
| Live Watch prüfen | `fussball watch add "ASV Heilbronn"` + `fussball watch check --json` | Änderungsprüfung, Exit 0 | FAIL | add/list/remove Exit 0; check Exit 1 mit TTF-Content-Type-Fehler; siehe QA-FAILS F1 |
| Live Umlaut-Schreibweise | `fussball suche "aramäer heilbronn" --json`; `fussball mannschaften "aramäer heilbronn" --json` | Verein per Klein-/Umlautschreibung gefunden | OK | Suche `anzahl 1` Aramäer Heilbronn; Mannschaften `anzahl 7`, Exit 0 |
| Live Umlaut-Transliteration | `fussball suche "Aramaeer Heilbronn" --json`; `fussball mannschaften "Aramaeer Heilbronn" --json` | menschliche Tippvariante `ae` findet Aramäer Heilbronn | FAIL | Suche `anzahl 0` Exit 0; Mannschaften Exit 1 `nicht gefunden`; siehe QA-FAILS F3 |
| Live leere Suche | `fussball suche "QqzzxxUnbekanntVerein987654" --json` | Exit 0, `anzahl 0` | OK | `{"anzahl": 0, "vereine": []}`, Exit 0 |
| Live unbekannter Verein | `fussball mannschaften "QqzzxxUnbekanntVerein987654" --json` | Exit 1, nächster Schritt | OK | `nicht gefunden: Verein ...`, `Nächster Schritt: Suchbegriff prüfen...`, Exit 1 |
| Ungültige Filterwerte | `--limit 0`, `--limit abc`, `--typ quark`, `--richtung quer`, `--ab 2026-99-99`, `--ab > --bis`, `--vergangene --richtung kommend` | jeweils Exit 2 mit erlaubten Werten | OK | alle Exit 2, `Nächster Schritt: ...`, kein Traceback (`scratch/qa/live_errors.txt`) |
| Netzwerkfehler falsche Basis-URL | `FUSSBALL_BASE_URL=http://127.0.0.1:1 fussball suche Heilbronn --json` | Exit 3, Meldung + nächster Schritt, kein Traceback | OK | `Netzwerkfehler ... ConnectionError`, `Nächster Schritt: Internetverbindung prüfen...`, Exit 3 |
| JSON valid und Positionen | `fussball --json suche ...` und `fussball suche ... --json` im Pseudo-TTY, Tabelle/Config/Watch/Spiele | genau ein JSON-Objekt, Exit 0/2, kein Traceback | OK | je ein gültiges JSON-Objekt, auch im TTY und bei Usage-Fehlern (`scratch/qa/live_extra.txt`) |
| TTY-Text, keine PUA/Tracebacks | alle Pseudo-TTY-Logs und JSON-Dateien prüfen | Text im TTY, keine PUA U+E650..E6FF, kein Traceback | OK | Scan über `scratch/qa/*`: 0 PUA-Zeichen, 0 Traceback |
| Interaktive Mehrdeutigkeit | `script ... 'fussball mannschaften Heilbronn'` mit Eingabe `2`, `999`, EOF | Auswahl, Fehler Exit 2, EOF Exit 130, kein Traceback | OK | 2 -> ASV-Mannschaften Exit 0; 999 -> Exit 2; EOF -> `Abgebrochen.` Exit 130 |
| Fake Datumsfilter + Limit | `spiele ASV --mannschaft Herren --ab/--bis/--ab+--bis --limit 3/100 --json` | alle Treffer im Datumsbereich, Filter vor Limit, Seite 2 geladen | OK | ab 6 Treffer alle >= 2027-05-01; bis 14 alle <= 2027-05-20; range 3; ab+limit3 = 3 passende; 100 laedt Seite 2 (17 Treffer) |
| Fake Richtung/Mannschaft | `spiele ASV --richtung kommend/vergangen`, `--vergangene --richtung vergangen`, `--mannschaft Herren` | richtige Richtung, Sortierung, Teamfilter für alle Treffer | OK | kommend 10 aufsteigend, vergangen 10 absteigend mit Ergebnissen, `vergangene+vergangen` 3, Herren 17 alle ASV |
| Fake iCal-Export | `fussball spiele "ASV Heilbronn" --mannschaft Herren --vergangene --limit 3 --ical scratch/tmp/qa.ics --json` | VCALENDAR/VEVENT, DTSTART, SUMMARY, Exit 0 | OK | `BEGIN:VCALENDAR`, 3 VEVENTs, `DTSTART:20261129T123000`, `iCal gespeichert` |
| Fake Watch Ablauf | `watch add/list/check/remove` + geaenderte Spielplan-Fixture | Baseline 0, nach Änderung 1 geaendert, 0600 | OK | Baseline `anzahl 0`; nach Gast-Namensänderung `geaendert: NK Croatia Heilbronn Neu`; Rechte 600 |
| Config lokal | `config set/show/reset`, Dateirechte | Standard-Verein/-Mannschaft, 0600, Reset | OK | `config.json` 600, Verzeichnis 700; `mannschaften --typ herren` nutzt Config; Reset leert |
| Pytest-Suite | `scratch/venv/bin/pytest -q` | gruen | OK | `102 passed, 10 warnings in 95.42s` |
| UX-Gate unveraendert | `tests/harness/` nicht geaendert | Gate nicht aufgeweicht | OK | `git status` zeigt keine Aenderung an `tests/harness/` |

## Zählung

Ergebnis: 32/37 OK (5 FAIL-Zeilen, 3 Ursachen)

## Offene FAILs

1. F1: Live-Spiele und Live-Watch-Check scheitern am Font-Endpoint ohne `Content-Type`-Header (TTF ist valide, Magic `00 01 00 00`, 4852 Bytes, HTTP 200). Betroffen: drei Tabellenzeilen (`spiele` Verein kommend/vergangen, `spiele` Mannschaft vergangen, `watch check`).
2. F2: `fussball spiele <VEREIN> --mannschaft <NAME>` (kommend) scheitert live am Matchplan-Endpoint, weil die Quelle gueltiges JSON mit `Content-Type: text/html; charset=UTF-8` ausliefert.
3. F3: Umlaut-Transliteration `Aramaeer Heilbronn` wird nicht akzeptiert (`ae` statt `ä`), obwohl Namen umlaut-/schreibtolerant sein sollen.

Belege und Details stehen zusaetzlich in `scratch/QA-FAILS.md`; in dieser QA-Iteration wurde kein Code geaendert (find -> file).
