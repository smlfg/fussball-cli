"""Fehlerpfade: 404, 410, 302-Redirect und falscher Content-Type -> Exit 1."""

from __future__ import annotations

import json
import re

import pytest

from helpers import (
    ACCEPTANCE_FIXTURES,
    combined,
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)

ASV_CLUB_ID = "00ES8GNAUG0000BKVV0AG08LVUPGND5I"
ASV_TEAM_ID = "011MIA89E8000000VTVG0001VTR8C1K7"

TEAMS_ASV = f"/ajax.club.teams/-/action/search/id/{ASV_CLUB_ID}"
CLUB_NEXT_ASV = f"/ajax.club.next.games/-/id/{ASV_CLUB_ID}/mode/PAGE"
TABLE_ARAM = (
    "/ajax.team.table/-/saison/2627/staffel/"
    "031990GCKK000006VS5489BUVV628VP4-G/"
    "team-id/011MIET0MO000000VTVG0001VTR8C1K7"
)
MATCHPLAN_ASV_HERREN = (
    "/ajax.team.matchplan.loadmore/-/datum-bis/2027-06-30/"
    "datum-von/2026-12-18/id/" + ASV_CLUB_ID + "/match-type/-1/"
    "mime-type/JSON/mode/PAGE/show-venues/false/team-id/" + ASV_TEAM_ID
)
FONT_PREV_ASV_HERREN = "/export.fontface/-/format/ttf/id/0osfvfac/type/font"

CSS_HTML = "text/html; charset=utf-8"
JSON_CT = "application/json; charset=utf-8"

CASES = {
    "mannschaften": {
        "args": ["mannschaften", "ASV Heilbronn"],
        "path": TEAMS_ASV,
        "wrong_ct": JSON_CT,
        "watch": False,
    },
    "spiele_club": {
        "args": ["spiele", "ASV Heilbronn", "--limit", "1"],
        "path": CLUB_NEXT_ASV,
        "wrong_ct": JSON_CT,
        "watch": False,
    },
    "spiele_matchplan": {
        "args": [
            "spiele",
            "ASV Heilbronn",
            "--mannschaft",
            "Herren",
            "--limit",
            "1",
        ],
        "path": MATCHPLAN_ASV_HERREN,
        "wrong_ct": CSS_HTML,
        "watch": False,
    },
    "spiele_font": {
        "args": [
            "spiele",
            "ASV Heilbronn",
            "--mannschaft",
            "Herren",
            "--vergangene",
            "--limit",
            "1",
        ],
        "path": FONT_PREV_ASV_HERREN,
        "wrong_ct": CSS_HTML,
        "watch": False,
    },
    "tabelle": {
        "args": ["tabelle", "Aramäer Heilbronn"],
        "path": TABLE_ARAM,
        "wrong_ct": JSON_CT,
        "watch": False,
    },
    "watch_check": {
        "args": ["watch", "check"],
        "path": CLUB_NEXT_ASV,
        "wrong_ct": JSON_CT,
        "watch": True,
    },
}

ERROR_FORMS = ["404", "410", "302", "falscher_content_type"]


def _error_route(path: str, form: str, wrong_ct: str):
    if form == "404":
        return route(
            path,
            response="tests/fixtures/acceptance/fehler_200.html",
            status=404,
            content_type=CSS_HTML,
        )
    if form == "410":
        return route(
            path,
            response="tests/fixtures/acceptance/fehler_200.html",
            status=410,
            content_type=CSS_HTML,
        )
    if form == "302":
        return route(
            path,
            response="tests/fixtures/ux/suche_keine_treffer.html",
            status=302,
            content_type=CSS_HTML,
        )
    if form == "falscher_content_type":
        return route(
            path,
            response="tests/fixtures/acceptance/fehler_200.html",
            status=200,
            content_type=wrong_ct,
        )
    raise AssertionError(form)


def _assert_not_found(result, label: str) -> None:
    text = combined(result)
    lower = text.lower()
    assert result.returncode == 1, f"{label}: Exit {result.returncode}\n{text}"
    assert "nicht gefunden" in lower, f"{label}: 'nicht gefunden' fehlt\n{text}"
    assert ("nächster schritt" in lower) or ("naechster schritt" in lower), (
        f"{label}: nächster Schritt fehlt\n{text}"
    )
    assert "traceback" not in lower, f"{label}: Traceback\n{text}"
    assert not re.search(r'"anzahl"\s*:\s*0', text), (
        f"{label}: anzahl 0 bei Fehler\n{text}"
    )
    try:
        parsed = json.loads(result.stdout)
    except (ValueError, json.JSONDecodeError):
        parsed = None
    if isinstance(parsed, dict):
        assert parsed.get("anzahl") != 0, f"{label}: anzahl 0 bei Fehler\n{text}"


@pytest.mark.parametrize("case_id", list(CASES))
@pytest.mark.parametrize("form", ERROR_FORMS)
def test_fehlerpfad(case_id, form, ux_spec, workspace):
    case = CASES[case_id]
    error_route = _error_route(case["path"], form, case["wrong_ct"])
    spec = spec_with(ux_spec, replace_paths={case["path"]: error_route})
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        if case["watch"]:
            add = run_tool(["watch", "add", "ASV Heilbronn"], env)
            assert add.returncode == 0, combined(add)
        result = run_tool(case["args"], env)
    _assert_not_found(result, f"{case_id}/{form}")
