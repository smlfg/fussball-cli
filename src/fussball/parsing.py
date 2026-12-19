"""HTML-Parser für die fussball.de-Antworten."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

from .errors import AppError
from .fontdecode import FontDecoder

ZERO_WIDTH = "\u200b"
HINT_PHRASES = (
    "zu viele treffer",
    "suche einschränken",
    "eingabefehler",
)
NEXT_STEP_SEARCH = (
    "Suchbegriff präzisieren, z. B. `fussball suche \"<VEREIN>\"`."
)


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = value.replace(ZERO_WIDTH, "").replace("\xa0", " ").replace("\u202f", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize(value: str) -> str:
    return _fold_umlauts(clean_text(value).casefold())


def _fold_umlauts(value: str) -> str:
    return (
        value.replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )


def _tokens(value: str) -> list[str]:
    return re.findall(r"\w+", normalize(value))


def _source_hint(soup: BeautifulSoup) -> str | None:
    text = normalize(soup.get_text(" ", strip=True))
    for phrase in HINT_PHRASES:
        if phrase in text:
            return clean_text(soup.get_text(" ", strip=True))
    return None


def _raise_source_hint(soup: BeautifulSoup, next_step: str = NEXT_STEP_SEARCH) -> None:
    hint = _source_hint(soup)
    if hint:
        raise AppError(3, f"Quellhinweis statt Ergebnissen: {hint}", next_step)


def _path_from_href(href: str | None) -> str:
    if not href:
        return ""
    if href.startswith(("http://", "https://")):
        return urlsplit(href).path
    return href


def parse_search(html: bytes | str, query: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    _raise_source_hint(soup)
    section = soup.select_one("#club-search-results")
    text = normalize(soup.get_text(" ", strip=True))
    if section is None:
        if "keine ergebnisse gefunden" in text:
            return []
        raise AppError(
            3,
            "Quellantwort ohne Vereinssuche",
            "Erneut versuchen oder `fussball suche <NAME>` mit anderem Namen aufrufen.",
        )

    clubs: list[dict[str, Any]] = []
    for anchor in section.select("#clublist ul li a.image-wrapper"):
        href = _path_from_href(anchor.get("href"))
        match = re.search(r"/verein/([^/]+)/-/id/([^/?#]+)", href)
        name_el = anchor.select_one(".name")
        sub_el = anchor.select_one(".sub")
        name = clean_text(name_el.get_text(" ") if name_el else "")
        if not match or not name:
            continue
        clubs.append(
            {
                "name": name,
                "ort": clean_text(sub_el.get_text(" ") if sub_el else ""),
                "club_id": unquote(match.group(2)),
                "slug": unquote(match.group(1)),
            }
        )

    query_tokens = _tokens(query)
    ranked: list[tuple[int, int, dict[str, Any]]] = []
    for index, club in enumerate(clubs):
        hay_name = normalize(club["name"])
        hay_all = normalize(f"{club['name']} {club['ort']}")
        if query_tokens and not all(token in hay_all for token in query_tokens):
            continue
        query_norm = normalize(query)
        rank = 0 if hay_name == query_norm else 1
        ranked.append((rank, index, club))

    ranked.sort(key=lambda item: (item[0], item[1]))
    return [club for _, _, club in ranked]


def parse_teams(html: bytes | str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    _raise_source_hint(soup)
    text = normalize(soup.get_text(" ", strip=True))
    items = soup.select(".result .items .item")
    if not items:
        if "keine mannschaften gefunden" in text or "keine mannschaft" in text:
            return []
        raise AppError(
            3,
            "Quellantwort ohne Mannschaftsliste",
            "Erneut versuchen oder einen anderen Verein wählen.",
        )

    teams: list[dict[str, Any]] = []
    for item in items:
        anchor = item.select_one("h4 a")
        if anchor is None:
            continue
        href = _path_from_href(anchor.get("href"))
        match = re.search(
            r"/mannschaft/([^/]+)/-/saison/([^/]+)/team-id/([^/?#]+)", href
        )
        name = clean_text(anchor.get_text(" "))
        if not match or not name:
            continue
        altersklasse, mannschaft = (
            [part.strip() for part in name.split(" - ", 1)] + [""]
        )[:2]
        teams.append(
            {
                "name": name,
                "altersklasse": altersklasse,
                "mannschaft": mannschaft,
                "team_id": unquote(match.group(3)),
                "slug": unquote(match.group(1)),
                "saison": unquote(match.group(2)),
                "path": href,
            }
        )
    return teams


def _parse_headline(text: str) -> tuple[str | None, str | None, str | None]:
    date_match = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    time_match = re.search(r"(\d{1,2}):(\d{2})", text)
    date_iso = None
    time_value = None
    if date_match:
        day, month, year = (int(part) for part in date_match.groups())
        if 1 <= day <= 31 and 1 <= month <= 12:
            date_iso = f"{year:04d}-{month:02d}-{day:02d}"
    if time_match:
        hour, minute = (int(part) for part in time_match.groups())
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            time_value = f"{hour:02d}:{minute:02d}"
    altersklasse = None
    parts = [clean_text(part) for part in text.split("|")]
    if len(parts) >= 3:
        altersklasse = parts[1] or None
    return date_iso, time_value, altersklasse


def _club_name(row: Any) -> str:
    name_el = row.select_one(".club-name")
    return clean_text(name_el.get_text(" ") if name_el else "")


def parse_games(html: bytes | str, decoder: FontDecoder) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    _raise_source_hint(soup)
    decoder.decode_soup(soup)

    games: list[dict[str, Any]] = []
    headline = ""
    competition = None
    date_fallback = None
    time_fallback = None

    for row in soup.select("tr"):
        classes = row.get("class") or []
        if "row-headline" in classes:
            headline = clean_text(row.get_text(" "))
            competition = None
            date_fallback = None
            time_fallback = None
            continue
        if "row-competition" in classes:
            team_el = row.select_one(".column-team")
            competition = clean_text(team_el.get_text(" ")) if team_el else None
            date_el = row.select_one(".column-date")
            if date_el:
                fallback_text = clean_text(date_el.get_text(" "))
                date_fallback, time_fallback, _ = _parse_headline(fallback_text)
            continue

        club_cells = row.select(".column-club")
        if len(club_cells) < 2:
            continue
        home = _club_name(club_cells[0])
        guest = _club_name(club_cells[1])
        if not home or not guest:
            continue

        date_iso, time_value, altersklasse = _parse_headline(headline)
        date_iso = date_iso or date_fallback
        time_value = time_value or time_fallback
        if not date_iso:
            continue

        result = None
        hinweis = None
        score_el = row.select_one(".column-score")
        kennung = None
        if score_el:
            info_el = score_el.select_one(".info-text")
            if info_el:
                hinweis = clean_text(info_el.get_text(" ")) or None
            left = score_el.select_one(".score-left")
            right = score_el.select_one(".score-right")
            if left is not None and right is not None:
                left_text = clean_text(left.get_text(" "))
                right_text = clean_text(right.get_text(" "))
                if left_text.isdigit() and right_text.isdigit():
                    result = f"{left_text}:{right_text}"
            if result is None:
                match = re.search(r"(\d+)\s*:\s*(\d+)", clean_text(score_el.get_text(" ")))
                if match:
                    result = f"{match.group(1)}:{match.group(2)}"

        for anchor in row.select("a[href]"):
            match = re.search(r"/spiel/([^/?#]+)", _path_from_href(anchor.get("href")))
            if match:
                kennung = unquote(match.group(1))
                break

        wettbewerb = competition
        if not wettbewerb:
            parts = [clean_text(part) for part in headline.split("|")]
            if len(parts) >= 2:
                wettbewerb = parts[-1] or None

        games.append(
            {
                "datum": date_iso,
                "uhrzeit": time_value,
                "heim": home,
                "gast": guest,
                "wettbewerb": wettbewerb,
                "altersklasse": altersklasse,
                "ergebnis": result,
                "hinweis": hinweis,
                "kennung": kennung,
            }
        )

    if not games:
        text = normalize(soup.get_text(" ", strip=True))
        if "keine spiele vorhanden" in text or "keine spiele" in text:
            return []
        raise AppError(
            3,
            "Quellantwort ohne Spielplan",
            "Erneut versuchen oder `fussball suche <NAME>` aufrufen.",
        )
    return games


def parse_table_url(html: bytes | str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    _raise_source_hint(soup)
    for element in soup.select("[data-ajax-resource]"):
        resource = element.get("data-ajax-resource") or ""
        if "/ajax.team.table/" in resource:
            return _path_from_href(resource)
    for anchor in soup.select("a[href]"):
        href = _path_from_href(anchor.get("href"))
        if "/ajax.team.table/" in href:
            return href
    raise AppError(
        1,
        "nicht gefunden: keine Tabellen-URL auf der Mannschaftsseite",
        "Andere Mannschaft mit `--mannschaft <NAME>` wählen.",
    )


def parse_table(html: bytes | str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    _raise_source_hint(soup)
    text = normalize(soup.get_text(" ", strip=True))
    rows = soup.select("#team-fixture-league-tables tbody tr") or soup.select(
        "table tbody tr"
    )
    entries: list[dict[str, Any]] = []
    for row in rows:
        rank_el = row.select_one(".column-rank")
        name_el = row.select_one(".club-name")
        if rank_el is None or name_el is None:
            continue
        rank_match = re.search(r"\d+", clean_text(rank_el.get_text(" ")))
        if not rank_match:
            continue
        cells = row.find_all("td")
        club_index = None
        for index, cell in enumerate(cells):
            if cell.select_one(".club-name") is not None:
                club_index = index
                break
        if club_index is None:
            continue
        values = [clean_text(cell.get_text(" ")) for cell in cells[club_index + 1 :]]
        if len(values) < 7:
            continue
        spiele, siege, unentschieden, niederlagen, tore, diff, punkte = values[:7]
        tore = tore.replace(" ", "")
        try:
            diff_value = int(diff)
        except ValueError:
            diff_value = 0
        diff_text = f"+{diff_value}" if diff_value > 0 else str(diff_value)
        entries.append(
            {
                "platz": int(rank_match.group(0)),
                "mannschaft": clean_text(name_el.get_text(" ")),
                "spiele": int(spiele),
                "siege": int(siege),
                "unentschieden": int(unentschieden),
                "niederlagen": int(niederlagen),
                "tore": tore,
                "tordifferenz": diff_text,
                "punkte": int(punkte),
            }
        )

    if not entries:
        if "keine tabelle" in text:
            return []
        raise AppError(
            3,
            "Quellantwort ohne Tabelle",
            "Andere Mannschaft mit `--mannschaft <NAME>` wählen.",
        )
    return entries
