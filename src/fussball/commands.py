"""Unterkommandos für fussball-cli."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, unquote

from .client import Client
from .errors import AppError
from .fontdecode import FontDecoder
from .parsing import (
    clean_text,
    normalize,
    parse_games,
    parse_search,
    parse_table,
    parse_table_url,
    parse_teams,
)
from .storage import (
    load_config,
    load_watches,
    reset_config,
    save_config,
    save_watches,
)

NEXT_STEP_CONFIG = (
    "`fussball config set --verein \"<VEREIN>\"` ausführen oder den Verein als Argument angeben."
)
ALLOWED_TYP = ("herren", "frauen", "jugend", "alle")
ALLOWED_RICHTUNG = ("kommend", "vergangen")


def _is_interactive(json_mode: bool) -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty() and not json_mode


def _limit(value: Any) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = 0
    if number <= 0:
        raise AppError(
            2,
            f"ungültiger Wert für --limit: {value}",
            "Positive Ganzzahl ab 1 angeben, z. B. --limit 5.",
        )
    return number


def _iso_date(value: str, flag: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise AppError(
            2,
            f"ungültiges Datum für {flag}: {value}",
            "Datum im Format JJJJ-MM-TT angeben, z. B. 2026-12-19.",
        )
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise AppError(
            2,
            f"ungültiges Datum für {flag}: {value}",
            "Datum im Format JJJJ-MM-TT angeben, z. B. 2026-12-19.",
        ) from exc


def heute() -> date:
    value = os.environ.get("FUSSBALL_HEUTE")
    if value:
        return _iso_date(value, "FUSSBALL_HEUTE")
    return date.today()


def _season_end(today: date) -> date:
    if today.month >= 7:
        return date(today.year + 1, 6, 30)
    return date(today.year, 6, 30)


def _date_in_range(game: dict[str, Any], ab: date | None, bis: date | None) -> bool:
    try:
        game_date = date.fromisoformat(game["datum"])
    except (KeyError, TypeError, ValueError):
        return False
    if ab and game_date < ab:
        return False
    if bis and game_date > bis:
        return False
    return True


def _search_variants(name: str) -> list[str]:
    variants = [name]
    umlaut = (
        name.replace("ae", "ä")
        .replace("oe", "ö")
        .replace("ue", "ü")
        .replace("ss", "ß")
    )
    if umlaut != name:
        variants.append(umlaut)
    return variants


def search_clubs(client: Client, name: str) -> list[dict[str, Any]]:
    last_error: AppError | None = None
    saw_success = False
    for variant in _search_variants(name):
        path = "/suche/-/text/" + quote(variant, safe="")
        try:
            clubs = parse_search(client.get(path, expect="html"), variant)
        except AppError as exc:
            if exc.code == 1:
                last_error = exc
                continue
            raise
        saw_success = True
        if clubs:
            return clubs
    if saw_success:
        return []
    if last_error is not None:
        raise last_error
    return []


def resolve_club(
    client: Client,
    name: str,
    *,
    interactive: bool,
    json_mode: bool,
) -> dict[str, Any]:
    clubs = search_clubs(client, name)
    if not clubs:
        raise AppError(
            1,
            f"nicht gefunden: Verein {name!r}",
            "Suchbegriff prüfen oder `fussball suche <NAME>` mit anderem Namen aufrufen.",
        )
    exact = [club for club in clubs if normalize(club["name"]) == normalize(name)]
    if exact:
        return exact[0]
    if len(clubs) == 1:
        return clubs[0]
    candidates = ", ".join(club["name"] for club in clubs[:10])
    if interactive and not json_mode:
        sys.stderr.write("Mehrere Vereine gefunden:\n")
        for index, club in enumerate(clubs, start=1):
            sys.stderr.write(f"{index}) {club['name']}\n")
        sys.stderr.write("Nummer wählen: ")
        sys.stderr.flush()
        answer = input()
        try:
            choice = int(answer.strip())
        except ValueError as exc:
            raise AppError(
                2,
                f"ungültige Auswahl: {answer!r}",
                f"Nummer zwischen 1 und {len(clubs)} eingeben.",
            ) from exc
        if not 1 <= choice <= len(clubs):
            raise AppError(
                2,
                f"ungültige Auswahl: {choice}",
                f"Nummer zwischen 1 und {len(clubs)} eingeben.",
            )
        return clubs[choice - 1]
    raise AppError(
        2,
        f"mehrdeutig: {name!r} passt auf mehrere Vereine: {candidates}",
        "Genaueren Vereinsnamen angeben, z. B. `fussball mannschaften \"<VEREIN>\"`.",
    )


def fetch_teams(client: Client, club_id: str) -> list[dict[str, Any]]:
    path = f"/ajax.club.teams/-/action/search/id/{club_id}"
    return parse_teams(client.get(path, expect="html"))


def resolve_team(teams: list[dict[str, Any]], name: str) -> dict[str, Any]:
    wanted = normalize(name)
    exact = [team for team in teams if normalize(team["name"]) == wanted]
    if len(exact) == 1:
        return exact[0]
    altersklasse = [team for team in teams if normalize(team["altersklasse"]) == wanted]
    if len(altersklasse) == 1:
        return altersklasse[0]
    contains = [team for team in teams if wanted in normalize(team["name"])]
    if len(contains) == 1:
        return contains[0]
    available = ", ".join(team["name"] for team in teams[:15]) or "(keine)"
    if not exact and not altersklasse and not contains:
        raise AppError(
            1,
            f"nicht gefunden: Mannschaft {name!r}",
            f"Verfügbare Mannschaften: {available}",
        )
    raise AppError(
        2,
        f"mehrdeutig: Mannschaft {name!r}",
        f"Genaueren Namen wählen. Verfügbar: {available}",
    )


def _team_label(teams: list[dict[str, Any]], team: dict[str, Any]) -> str:
    return team.get("altersklasse") or team["name"]


def _club_or_config(args: Any, json_mode: bool) -> tuple[Client, dict[str, Any], str]:
    client = Client()
    name = getattr(args, "verein", None)
    config = load_config()
    if not name:
        name = config.get("verein")
    if not name:
        raise AppError(
            2,
            "kein Verein angegeben und kein Standard-Verein gesetzt",
            NEXT_STEP_CONFIG,
        )
    club = resolve_club(
        client, name, interactive=_is_interactive(json_mode), json_mode=json_mode
    )
    return client, club, name


def cmd_suche(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    limit = _limit(args.limit)
    client = Client()
    clubs = search_clubs(client, args.name)[:limit]
    vereine = [
        {
            "platz": index,
            "name": club["name"],
            "ort": club["ort"],
            "club_id": club["club_id"],
            "slug": club["slug"],
        }
        for index, club in enumerate(clubs, start=1)
    ]
    payload = {
        "befehl": "suche",
        "suchbegriff": args.name,
        "anzahl": len(vereine),
        "vereine": vereine,
    }
    if not vereine:
        return payload, "Keine Vereine gefunden."
    text = "\n".join(f"{club['platz']}) {club['name']}" for club in vereine)
    return payload, text


def cmd_mannschaften(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    typ = (args.typ or "alle").casefold()
    if typ not in ALLOWED_TYP:
        raise AppError(
            2,
            f"ungültiger Wert für --typ: {args.typ}",
            "Erlaubt sind: herren, frauen, jugend, alle.",
        )
    client, club, _ = _club_or_config(args, json_mode)
    teams = fetch_teams(client, club["club_id"])
    if typ == "herren":
        teams = [team for team in teams if normalize(team["altersklasse"]).startswith("herren")]
    elif typ == "frauen":
        teams = [team for team in teams if normalize(team["altersklasse"]).startswith("frauen")]
    elif typ == "jugend":
        teams = [
            team
            for team in teams
            if not normalize(team["altersklasse"]).startswith(("herren", "frauen"))
        ]

    mannschaften = [
        {
            "platz": index,
            "name": team["name"],
            "altersklasse": team["altersklasse"],
            "mannschaft": team["mannschaft"],
            "team_id": team["team_id"],
            "slug": team["slug"],
        }
        for index, team in enumerate(teams, start=1)
    ]
    payload = {
        "befehl": "mannschaften",
        "verein": club["name"],
        "typ": typ,
        "anzahl": len(mannschaften),
        "mannschaften": mannschaften,
    }
    if not mannschaften:
        return payload, f"Keine Mannschaften für {club['name']} gefunden."
    lines = [f"Mannschaften von {club['name']}:"]
    lines.extend(f"{team['platz']}) {team['name']}" for team in mannschaften)
    return payload, "\n".join(lines)


def _fetch_team_coming(
    client: Client,
    club_id: str,
    team_id: str,
    decoder: FontDecoder,
    limit: int,
    ab: date | None,
    bis: date | None,
) -> list[dict[str, Any]]:
    today = heute()
    base = (
        "/ajax.team.matchplan.loadmore/-/datum-bis/"
        f"{_season_end(today).isoformat()}/datum-von/{today.isoformat()}"
        f"/id/{club_id}/match-type/-1/mime-type/JSON/mode/PAGE"
        f"/show-venues/false/team-id/{team_id}"
    )
    games: list[dict[str, Any]] = []
    offset = 0
    while True:
        path = base + (f"?offset={offset}" if offset else "")
        body = client.get(path, expect="json")
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise AppError(
                1,
                "nicht gefunden: unbrauchbare Detailantwort (JSON)",
                "Erneut versuchen; die Quelle hat eventuell ihr Format geändert.",
            ) from exc
        if not isinstance(data, dict):
            raise AppError(
                1,
                "nicht gefunden: unbrauchbare Detailantwort (JSON)",
                "Erneut versuchen; die Quelle hat eventuell ihr Format geändert.",
            )
        if data.get("success") is False:
            raise AppError(
                3,
                "Quellhinweis statt Spielplan: success=false",
                "Erneut versuchen oder einen anderen Verein wählen.",
            )
        html = data.get("html") or ""
        if not html:
            break
        games.extend(parse_games(html, decoder))
        matching = [game for game in games if _date_in_range(game, ab, bis)]
        if len(matching) >= limit:
            break
        if data.get("final"):
            break
        offset += 10
        if offset > 1000:
            break
    return games


def _fetch_games(
    client: Client,
    club: dict[str, Any],
    team: dict[str, Any] | None,
    direction: str,
    decoder: FontDecoder,
    limit: int,
    ab: date | None,
    bis: date | None,
) -> list[dict[str, Any]]:
    if team is None:
        kind = "next" if direction == "kommend" else "prev"
        path = f"/ajax.club.{kind}.games/-/id/{club['club_id']}/mode/PAGE"
        return parse_games(client.get(path, expect="html"), decoder)
    if direction == "vergangen":
        path = f"/ajax.team.prev.games/-/mode/PAGE/team-id/{team['team_id']}"
        return parse_games(client.get(path, expect="html"), decoder)
    return _fetch_team_coming(
        client, club["club_id"], team["team_id"], decoder, limit, ab, bis
    )


def _german_date(value: str) -> str:
    try:
        return date.fromisoformat(value).strftime("%d.%m.%Y")
    except ValueError:
        return value


def _ical_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def write_ical(path: str, games: list[dict[str, Any]]) -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//fussball-cli//fussball.de//DE",
        "CALSCALE:GREGORIAN",
    ]
    for game in games:
        uid = game.get("kennung") or (
            f"{game['datum']}-{game['uhrzeit'] or '0000'}-"
            f"{game['heim']}-{game['gast']}"
        )
        uid = re.sub(r"[^A-Za-z0-9@._-]+", "-", uid)
        summary = f"{game['heim']} - {game['gast']}"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}@fussball-cli",
                f"DTSTAMP:{stamp}",
                f"SUMMARY:{_ical_escape(summary)}",
                f"DESCRIPTION:{_ical_escape(game.get('wettbewerb') or '')}",
            ]
        )
        if game.get("uhrzeit"):
            start = game["datum"].replace("-", "") + "T" + game["uhrzeit"].replace(":", "") + "00"
            lines.append(f"DTSTART:{start}")
        else:
            lines.append(f"DTSTART;VALUE=DATE:{game['datum'].replace('-', '')}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    try:
        Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:
        raise AppError(
            1,
            f"iCal-Datei nicht schreibbar: {path} ({exc.__class__.__name__})",
            "Schreibbaren Zielpfad angeben, z. B. --ical spielplan.ics.",
        ) from exc


def cmd_spiele(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    limit = _limit(args.limit)
    direction = "vergangen" if args.vergangene else "kommend"
    if args.richtung:
        if args.richtung not in ALLOWED_RICHTUNG:
            raise AppError(
                2,
                f"ungültiger Wert für --richtung: {args.richtung}",
                "Erlaubt sind: kommend, vergangen.",
            )
        if args.vergangene and args.richtung == "kommend":
            raise AppError(
                2,
                "--vergangene und --richtung kommend widersprechen sich",
                "Entweder --vergangene weglassen oder --richtung vergangen verwenden.",
            )
        direction = args.richtung

    ab = _iso_date(args.ab, "--ab") if args.ab else None
    bis = _iso_date(args.bis, "--bis") if args.bis else None
    if ab and bis and ab > bis:
        raise AppError(
            2,
            f"--ab {ab.isoformat()} liegt nach --bis {bis.isoformat()}",
            "Datumsbereich im Format JJJJ-MM-TT angeben, --ab vor --bis.",
        )

    client, club, _ = _club_or_config(args, json_mode)
    team = None
    team_label = None
    if args.mannschaft:
        teams = fetch_teams(client, club["club_id"])
        if not teams:
            raise AppError(
                1,
                f"nicht gefunden: keine Mannschaften für {club['name']}",
                "Anderen Verein wählen oder `fussball suche <NAME>` aufrufen.",
            )
        team = resolve_team(teams, args.mannschaft)
        team_label = _team_label(teams, team)

    decoder = FontDecoder(client)
    games = _fetch_games(
        client, club, team, direction, decoder, limit, ab, bis
    )
    filtered = [game for game in games if _date_in_range(game, ab, bis)]
    if direction == "kommend":
        filtered.sort(key=lambda game: (game["datum"], game.get("uhrzeit") or "00:00"))
    else:
        filtered.sort(
            key=lambda game: (game["datum"], game.get("uhrzeit") or "00:00"),
            reverse=True,
        )
    selected = filtered[:limit]

    if args.ical:
        write_ical(args.ical, selected)

    spiele = [
        {
            "datum": game["datum"],
            "uhrzeit": game["uhrzeit"],
            "heim": game["heim"],
            "gast": game["gast"],
            "wettbewerb": game["wettbewerb"],
            "altersklasse": game["altersklasse"],
            "ergebnis": game["ergebnis"],
            "hinweis": game["hinweis"],
            "kennung": game["kennung"],
        }
        for game in selected
    ]
    payload: dict[str, Any] = {
        "befehl": "spiele",
        "verein": club["name"],
        "mannschaft": team_label,
        "richtung": direction,
        "vergangene": direction == "vergangen",
        "filter": {
            "ab": ab.isoformat() if ab else None,
            "bis": bis.isoformat() if bis else None,
        },
        "limit": limit,
        "anzahl": len(spiele),
        "spiele": spiele,
    }
    if args.ical:
        payload["ical"] = args.ical

    label = "Vergangene" if direction == "vergangen" else "Kommende"
    title = f"{label} Spiele von {club['name']}"
    if team_label:
        title += f" ({team_label})"
    title += ":"
    if not spiele:
        return payload, f"{title}\nKeine Spiele gefunden."
    lines = [title]
    for index, game in enumerate(spiele, start=1):
        uhrzeit = game["uhrzeit"] or "--:--"
        base = (
            f"{index}) {_german_date(game['datum'])} {uhrzeit}  "
            f"{game['heim']} - {game['gast']}"
        )
        if direction == "vergangen":
            base += f"  {game['ergebnis'] or '-'}"
        base += f"  [{game['wettbewerb'] or ''}]"
        lines.append(base)
    if args.ical:
        lines.append(f"iCal gespeichert: {args.ical}")
    return payload, "\n".join(lines)


def cmd_tabelle(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    client, club, _ = _club_or_config(args, json_mode)
    teams = fetch_teams(client, club["club_id"])
    if not teams:
        raise AppError(
            1,
            f"nicht gefunden: keine Mannschaften für {club['name']}",
            "Anderen Verein wählen oder `fussball suche <NAME>` aufrufen.",
        )

    if args.mannschaft:
        candidates = [resolve_team(teams, args.mannschaft)]
    else:
        herren = [team for team in teams if normalize(team["altersklasse"]) == "herren"]
        others = [team for team in teams if team not in herren]
        candidates = herren + others

    decoder = FontDecoder(client)
    team = None
    entries: list[dict[str, Any]] = []
    table_path = ""
    for candidate in candidates:
        try:
            page = client.get(candidate["path"], expect="html")
            table_path = parse_table_url(page)
            table_html = client.get(table_path, expect="html")
            entries = parse_table(table_html)
        except AppError as exc:
            if exc.code == 1 and not args.mannschaft:
                continue
            raise
        team = candidate
        break

    if team is None:
        raise AppError(
            1,
            f"nicht gefunden: keine Tabelle für {club['name']}",
            "Mannschaft mit `--mannschaft <NAME>` wählen oder später erneut versuchen.",
        )

    staffel_match = re.search(r"/staffel/([^/]+)/", table_path)
    staffel = unquote(staffel_match.group(1)) if staffel_match else None
    team_label = _team_label(teams, team)
    payload = {
        "befehl": "tabelle",
        "verein": club["name"],
        "mannschaft": team_label,
        "staffel": staffel,
        "anzahl": len(entries),
        "tabelle": entries,
    }
    title = f"Tabelle für {club['name']} ({team_label}):"
    if not entries:
        return payload, f"{title}\nKeine Tabelle vorhanden."
    lines = [
        title,
        "Pl. | Mannschaft | Sp. | G | U | V | Tore | Diff. | Pkt.",
    ]
    for entry in entries:
        lines.append(
            f"{entry['platz']}. {entry['mannschaft']} | {entry['spiele']} | "
            f"{entry['siege']} | {entry['unentschieden']} | {entry['niederlagen']} | "
            f"{entry['tore']} | {entry['tordifferenz']} | {entry['punkte']}"
        )
    return payload, "\n".join(lines)


def _watch_key(game: dict[str, Any]) -> str:
    return game.get("kennung") or (
        f"{game['datum']}|{game['uhrzeit']}|{game['heim']}|{game['gast']}"
    )


def _snapshot(game: dict[str, Any]) -> dict[str, Any]:
    return {
        "datum": game["datum"],
        "uhrzeit": game["uhrzeit"],
        "heim": game["heim"],
        "gast": game["gast"],
        "ergebnis": game["ergebnis"],
    }


def cmd_watch(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    action = args.watch_action or "list"
    if action == "add":
        if not args.verein:
            raise AppError(
                2,
                "watch add braucht einen Verein",
                "Zum Beispiel `fussball watch add \"ASV Heilbronn\"`.",
            )
        watches = load_watches()
        duplicate = next(
            (
                watch
                for watch in watches
                if normalize(watch["verein"]) == normalize(args.verein)
                and normalize(watch.get("mannschaft") or "")
                == normalize(args.mannschaft or "")
            ),
            None,
        )
        if duplicate:
            watch = {
                "verein": duplicate["verein"],
                "mannschaft": duplicate.get("mannschaft"),
                "snapshot": duplicate.get("snapshot"),
            }
            payload = {
                "befehl": "watch",
                "aktion": "add",
                "anzahl": len(watches),
                "watch": watch,
            }
            return payload, f"Watch existiert bereits: {duplicate['verein']}"
        watch = {
            "verein": args.verein,
            "mannschaft": args.mannschaft,
            "snapshot": None,
        }
        watches.append(watch)
        save_watches(watches)
        payload = {
            "befehl": "watch",
            "aktion": "add",
            "anzahl": len(watches),
            "watch": watch,
        }
        suffix = f" ({args.mannschaft})" if args.mannschaft else ""
        return payload, f"Watch gespeichert: {args.verein}{suffix}"

    if action == "remove":
        if not args.verein:
            raise AppError(
                2,
                "watch remove braucht einen Verein",
                "Zum Beispiel `fussball watch remove \"ASV Heilbronn\"`.",
            )
        watches = load_watches()
        remaining = [
            watch
            for watch in watches
            if not (
                normalize(watch["verein"]) == normalize(args.verein)
                and normalize(watch.get("mannschaft") or "")
                == normalize(args.mannschaft or "")
            )
        ]
        removed = len(watches) - len(remaining)
        if removed:
            save_watches(remaining)
        payload = {
            "befehl": "watch",
            "aktion": "remove",
            "anzahl": removed,
        }
        if removed:
            return payload, f"Watch entfernt: {args.verein}"
        return payload, f"Kein passender Watch gefunden: {args.verein}"

    if action == "check":
        watches = load_watches()
        if not watches:
            payload = {
                "befehl": "watch",
                "aktion": "check",
                "anzahl": 0,
                "aenderungen": 0,
                "watches": [],
            }
            return payload, "Keine Watches gespeichert."
        client = Client()
        decoder = FontDecoder(client)
        results = []
        total = 0
        for watch in watches:
            club = resolve_club(
                client, watch["verein"], interactive=False, json_mode=json_mode
            )
            team = None
            if watch.get("mannschaft"):
                teams = fetch_teams(client, club["club_id"])
                team = resolve_team(teams, watch["mannschaft"])
            games = _fetch_games(
                client, club, team, "kommend", decoder, 1000, None, None
            )
            games += _fetch_games(
                client, club, team, "vergangen", decoder, 1000, None, None
            )
            snapshot = {_watch_key(game): _snapshot(game) for game in games}
            old = watch.get("snapshot")
            neu: list[dict[str, Any]] = []
            geaendert: list[dict[str, Any]] = []
            if isinstance(old, dict):
                for key, value in snapshot.items():
                    if key not in old:
                        neu.append(value)
                    elif old[key] != value:
                        geaendert.append(value)
            watch["snapshot"] = snapshot
            total += len(neu) + len(geaendert)
            results.append(
                {
                    "verein": club["name"],
                    "mannschaft": watch.get("mannschaft"),
                    "neu": neu,
                    "geaendert": geaendert,
                }
            )
        save_watches(watches)
        payload = {
            "befehl": "watch",
            "aktion": "check",
            "anzahl": total,
            "aenderungen": total,
            "watches": results,
        }
        if total == 0:
            return payload, "Keine neuen Ergebnisse oder Änderungen."
        lines = ["Neue Ergebnisse oder Änderungen:"]
        for result in results:
            for game in result["neu"] + result["geaendert"]:
                lines.append(
                    f"{result['verein']}: {_german_date(game['datum'])} "
                    f"{game['uhrzeit'] or '--:--'} {game['heim']} - {game['gast']} "
                    f"{game['ergebnis'] or ''}".rstrip()
                )
        return payload, "\n".join(lines)

    watches = load_watches()
    listed = [
        {
            "platz": index,
            "verein": watch["verein"],
            "mannschaft": watch.get("mannschaft"),
        }
        for index, watch in enumerate(watches, start=1)
    ]
    payload = {
        "befehl": "watch",
        "aktion": "list",
        "anzahl": len(listed),
        "watches": listed,
    }
    if not listed:
        return payload, "Keine Watches gespeichert."
    lines = ["Watches:"]
    for watch in listed:
        suffix = f" ({watch['mannschaft']})" if watch["mannschaft"] else ""
        lines.append(f"{watch['platz']}) {watch['verein']}{suffix}")
    return payload, "\n".join(lines)


def cmd_config(args: Any, json_mode: bool) -> tuple[dict[str, Any], str]:
    action = args.config_action or "show"
    if action == "set":
        if args.verein is None and args.mannschaft is None:
            raise AppError(
                2,
                "config set braucht --verein und/oder --mannschaft",
                "Zum Beispiel `fussball config set --verein \"ASV Heilbronn\"`.",
            )
        current = load_config()
        verein = args.verein if args.verein is not None else current.get("verein")
        mannschaft = (
            args.mannschaft
            if args.mannschaft is not None
            else current.get("mannschaft")
        )
        save_config(verein, mannschaft)
        payload = {
            "befehl": "config",
            "aktion": "set",
            "verein": verein,
            "mannschaft": mannschaft,
        }
        return payload, _config_text(verein, mannschaft)

    if action == "reset":
        reset_config()
        payload = {
            "befehl": "config",
            "aktion": "reset",
            "verein": None,
            "mannschaft": None,
        }
        return payload, "Konfiguration gelöscht."

    current = load_config()
    payload = {
        "befehl": "config",
        "aktion": "show",
        "verein": current.get("verein"),
        "mannschaft": current.get("mannschaft"),
    }
    return payload, _config_text(current.get("verein"), current.get("mannschaft"))


def _config_text(verein: str | None, mannschaft: str | None) -> str:
    if not verein and not mannschaft:
        return "Keine Konfiguration gesetzt."
    lines = []
    if verein:
        lines.append(f"Verein: {verein}")
    if mannschaft:
        lines.append(f"Mannschaft: {mannschaft}")
    return "\n".join(lines)


Command = Callable[[Any, bool], tuple[dict[str, Any], str]]

COMMANDS: dict[str, Command] = {
    "suche": cmd_suche,
    "mannschaften": cmd_mannschaften,
    "spiele": cmd_spiele,
    "tabelle": cmd_tabelle,
    "watch": cmd_watch,
    "config": cmd_config,
}
