"""Kommandozeilenschnittstelle für fussball-cli."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .commands import COMMANDS
from .errors import AppError

DESCRIPTION = (
    "FUSSBALL.DE im Terminal: Vereine suchen, Mannschaften, Spiele, "
    "Tabelle, iCal, Watch und Config (read-only, kein Login)."
)


class CliParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # noqa: D401 - argparse-Schnittstelle
        raise AppError(
            2,
            f"ungültige Eingabe: {message}",
            "`fussball --help` zeigt alle Befehle und Optionen.",
        )


def _add_json_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        action="store_true",
        help="JSON ausgeben (auch im Terminal)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = CliParser(prog="fussball", description=DESCRIPTION)
    parser.add_argument(
        "--version",
        action="version",
        version=f"fussball {__version__}",
    )
    _add_json_flag(parser)

    subparsers = parser.add_subparsers(dest="command", metavar="BEFEHL")

    suche = subparsers.add_parser("suche", help="Vereine per Name suchen")
    suche.add_argument("name", metavar="NAME", help="Suchbegriff, z. B. Heilbronn")
    suche.add_argument(
        "--limit", default=10, metavar="N", help="maximale Trefferzahl (Standard 10)"
    )
    _add_json_flag(suche)

    mannschaften = subparsers.add_parser(
        "mannschaften", help="Mannschaften eines Vereins auflisten"
    )
    mannschaften.add_argument(
        "verein", metavar="VEREIN", nargs="?", help="Vereinsname (sonst Config)"
    )
    mannschaften.add_argument(
        "--typ",
        default="alle",
        metavar="TYP",
        help="herren|frauen|jugend|alle (Standard alle)",
    )
    _add_json_flag(mannschaften)

    spiele = subparsers.add_parser(
        "spiele", help="kommende oder vergangene Spiele anzeigen"
    )
    spiele.add_argument(
        "verein", metavar="VEREIN", nargs="?", help="Vereinsname (sonst Config)"
    )
    spiele.add_argument(
        "--mannschaft", metavar="NAME", help="Mannschaft per Namen, z. B. Herren"
    )
    spiele.add_argument(
        "--vergangene", action="store_true", help="vergangene Spiele anzeigen"
    )
    spiele.add_argument(
        "--richtung",
        metavar="RICHTUNG",
        help="kommend|vergangen (Standard kommend)",
    )
    spiele.add_argument("--ab", metavar="JJJJ-MM-TT", help="frühestes Datum")
    spiele.add_argument("--bis", metavar="JJJJ-MM-TT", help="spätestes Datum")
    spiele.add_argument(
        "--limit", default=10, metavar="N", help="maximale Spielezahl (Standard 10)"
    )
    spiele.add_argument("--ical", metavar="PFAD", help="Spielplan als .ics speichern")
    _add_json_flag(spiele)

    tabelle = subparsers.add_parser("tabelle", help="aktuelle Ligatabelle anzeigen")
    tabelle.add_argument(
        "verein", metavar="VEREIN", nargs="?", help="Vereinsname (sonst Config)"
    )
    tabelle.add_argument(
        "--mannschaft", metavar="NAME", help="Mannschaft per Namen (Standard Herren)"
    )
    _add_json_flag(tabelle)

    watch = subparsers.add_parser("watch", help="gespeicherte Suchen beobachten")
    watch_actions = watch.add_subparsers(dest="watch_action", metavar="AKTION")
    watch_add = watch_actions.add_parser("add", help="Watch speichern")
    watch_add.add_argument("verein", metavar="VEREIN")
    watch_add.add_argument("--mannschaft", metavar="NAME")
    _add_json_flag(watch_add)
    watch_list = watch_actions.add_parser("list", help="Watches auflisten")
    _add_json_flag(watch_list)
    watch_check = watch_actions.add_parser("check", help="Watches prüfen")
    _add_json_flag(watch_check)
    watch_remove = watch_actions.add_parser("remove", help="Watch entfernen")
    watch_remove.add_argument("verein", metavar="VEREIN")
    watch_remove.add_argument("--mannschaft", metavar="NAME")
    _add_json_flag(watch_remove)
    _add_json_flag(watch)

    config = subparsers.add_parser("config", help="Standard-Verein/-Mannschaft verwalten")
    config_actions = config.add_subparsers(dest="config_action", metavar="AKTION")
    config_show = config_actions.add_parser("show", help="Konfiguration anzeigen")
    _add_json_flag(config_show)
    config_set = config_actions.add_parser("set", help="Konfiguration setzen")
    config_set.add_argument("--verein", metavar="NAME")
    config_set.add_argument("--mannschaft", metavar="NAME")
    _add_json_flag(config_set)
    config_reset = config_actions.add_parser("reset", help="Konfiguration löschen")
    _add_json_flag(config_reset)
    _add_json_flag(config)

    return parser


def _emit_error(error: AppError, json_mode: bool) -> int:
    sys.stderr.write(f"Fehler: {error.message}\n")
    sys.stderr.write(f"Nächster Schritt: {error.next_step}\n")
    if json_mode:
        payload = {
            "fehler": error.message,
            "naechster_schritt": error.next_step,
            "exit_code": error.code,
        }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return error.code


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    json_flag = False
    filtered: list[str] = []
    for argument in raw:
        if argument == "--json":
            json_flag = True
        else:
            filtered.append(argument)
    json_mode = json_flag or not sys.stdout.isatty()

    parser = build_parser()
    try:
        args = parser.parse_args(filtered)
        if not args.command:
            parser.print_help()
            return 0
        command = COMMANDS[args.command]
        payload, text = command(args, json_mode)
        if json_mode:
            sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        else:
            sys.stdout.write(text + "\n")
        return 0
    except AppError as error:
        return _emit_error(error, json_mode)
    except (KeyboardInterrupt, EOFError):
        sys.stderr.write("Abgebrochen.\n")
        return 130
    except BrokenPipeError:
        return 130
    except Exception as error:  # noqa: BLE001 - niemals Traceback ausgeben
        if __import__("os").environ.get("FUSSBALL_DEBUG"):
            raise
        return _emit_error(
            AppError(
                3,
                f"unerwarteter Fehler: {error.__class__.__name__}: {error}",
                "Erneut versuchen; bei Wiederholung `fussball --version` prüfen.",
            ),
            json_mode,
        )


if __name__ == "__main__":
    raise SystemExit(main())
