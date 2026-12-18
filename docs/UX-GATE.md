# UX-Gate Bericht

- Datum: 19.12.2026
- Repo: `smlfg/fussball-cli`
- Tool: `fussball`

## `ux_check.py`

Exit-Code: 0

| ID | Ergebnis | Befund |
|---|---|---|
| UX00 | PASS | 15 Request(s) am Fake-Server, keine Fremdverbindung |
| UX01 | PASS | docs/UX.md: 6 Sitzungen, 0 formsteps |
| UX02 | PASS | keine Credential-Env-Variablen gefunden |
| UX03 | PASS | --help, --version und 6 Unterkommandos mit Exit 0 |
| UX04 | PASS | 6 Unterkommandos ohne Pflicht-Option statt positional |
| UX05 | PASS | 6 Sitzungen ohne JSON/Traceback im TTY |
| UX06 | PASS | Schnellstart: 6 Tool-Befehle, Installation passt |
| UX07 | PASS | keine ux-formsteps, keine schreibende Aktion |
| UX08 | PASS | keine ux-formsteps, keine schreibende Aktion |
| UX09 | SKIP | keine schreibende Sitzung |

## `ux_session.py`

Exit-Code: 0

| Sitzung | Lauf | Ergebnis | Befund |
|---|---|---|---|
| Installation und Vereinssuche nach Ortsname | 1 | PASS | OK |
| Gezielte Vereinssuche per Name | 1 | PASS | OK |
| Mannschaften eines Vereins | 1 | PASS | OK |
| Kommende Spiele eines Vereins | 1 | PASS | OK |
| Vergangene Spiele einer Mannschaft mit Ergebnissen | 1 | PASS | OK |
| Aktuelle Ligatabelle einer Mannschaft | 1 | PASS | OK |
