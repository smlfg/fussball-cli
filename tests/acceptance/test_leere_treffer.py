"""Leere Treffer, Quellhinweise und ungültige Filterwerte."""

from __future__ import annotations

import json

import pytest

from helpers import (
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)

ASV_CLUB_ID = "00ES8GNAUG0000BKVV0AG08LVUPGND5I"

SEARCH_HEILBRONN = "/suche/-/text/Heilbronn"
TEAMS_ASV = f"/ajax.club.teams/-/action/search/id/{ASV_CLUB_ID}"
CLUB_NEXT_ASV = f"/ajax.club.next.games/-/id/{ASV_CLUB_ID}/mode/PAGE"
TABLE_ARAM = (
    "/ajax.team.table/-/saison/2627/staffel/"
    "031990GCKK000006VS5489BUVV628VP4-G/"
    "team-id/011MIET0MO000000VTVG0001VTR8C1K7"
)

EMPTY_CASES = [
    (
        "suche",
        ["suche", "Heilbronn"],
        SEARCH_HEILBRONN,
        "tests/fixtures/ux/suche_keine_treffer.html",
    ),
    (
        "mannschaften",
        ["mannschaften", "ASV Heilbronn"],
        TEAMS_ASV,
        "tests/fixtures/acceptance/mannschaften_keine.html",
    ),
    (
        "spiele",
        ["spiele", "ASV Heilbronn", "--limit", "1"],
        CLUB_NEXT_ASV,
        "tests/fixtures/acceptance/spiele_keine.html",
    ),
    (
        "tabelle",
        ["tabelle", "Aramäer Heilbronn"],
        TABLE_ARAM,
        "tests/fixtures/acceptance/tabelle_keine.html",
    ),
]

HINT_CASES = [
    (
        "suche",
        ["suche", "Heilbronn"],
        SEARCH_HEILBRONN,
        "tests/fixtures/acceptance/suche_zu_viele_treffer.html",
    ),
    (
        "mannschaften",
        ["mannschaften", "ASV Heilbronn"],
        TEAMS_ASV,
        "tests/fixtures/acceptance/mannschaften_hinweis.html",
    ),
    (
        "spiele",
        ["spiele", "ASV Heilbronn", "--limit", "1"],
        CLUB_NEXT_ASV,
        "tests/fixtures/acceptance/spiele_hinweis.html",
    ),
    (
        "tabelle",
        ["tabelle", "Aramäer Heilbronn"],
        TABLE_ARAM,
        "tests/fixtures/acceptance/tabelle_hinweis.html",
    ),
]


def _run_with_route(ux_spec, workspace, args, path, fixture):
    spec = spec_with(
        ux_spec,
        replace_paths={path: route(path, response=fixture)},
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        return run_tool([*args, "--json"], env)


def _assert_no_traceback(result):
    assert "Traceback" not in result.stderr, result.stderr
    assert "Traceback" not in result.stdout, result.stdout


@pytest.mark.parametrize(
    "befehl,args,path,fixture", EMPTY_CASES, ids=[c[0] for c in EMPTY_CASES]
)
def test_echte_leere_trefferliste_ist_exit_0_mit_anzahl_0(
    befehl, args, path, fixture, ux_spec, workspace
):
    result = _run_with_route(ux_spec, workspace, args, path, fixture)
    _assert_no_traceback(result)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    data = json.loads(result.stdout)
    assert data["befehl"] == befehl
    assert data["anzahl"] == 0


@pytest.mark.parametrize(
    "befehl,args,path,fixture", HINT_CASES, ids=[c[0] for c in HINT_CASES]
)
def test_quellhinweis_im_200_body_ist_fehler_ohne_anzahl_0(
    befehl, args, path, fixture, ux_spec, workspace
):
    result = _run_with_route(ux_spec, workspace, args, path, fixture)
    _assert_no_traceback(result)
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode != 0, text
    lower = text.lower()
    assert "nächster schritt" in lower or "naechster_schritt" in lower, text
    assert "zu viele treffer" in lower or "suche einschränken" in lower or "eingabefehler" in lower, text
    assert '"anzahl": 0' not in text and '"anzahl":0' not in text, text
    try:
        data = json.loads(result.stdout)
    except (ValueError, json.JSONDecodeError):
        data = None
    if isinstance(data, dict):
        assert data.get("anzahl") != 0, text


def test_watch_check_echte_leere_antwort_ist_keine_aenderung(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        replace_paths={
            CLUB_NEXT_ASV: route(
                CLUB_NEXT_ASV,
                response="tests/fixtures/acceptance/spiele_keine.html",
            )
        },
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        add = run_tool(["watch", "add", "ASV Heilbronn"], env)
        assert add.returncode == 0, add.stderr
        result = run_tool(["watch", "check", "--json"], env)
    _assert_no_traceback(result)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    data = json.loads(result.stdout)
    assert data["befehl"] == "watch"
    assert data["anzahl"] == 0


def test_watch_check_quellhinweis_ist_fehler_nicht_keine_neuen(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        replace_paths={
            CLUB_NEXT_ASV: route(
                CLUB_NEXT_ASV,
                response="tests/fixtures/acceptance/spiele_hinweis.html",
            )
        },
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        add = run_tool(["watch", "add", "ASV Heilbronn"], env)
        assert add.returncode == 0, add.stderr
        result = run_tool(["watch", "check", "--json"], env)
    _assert_no_traceback(result)
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode != 0, text
    assert "keine neuen" not in text.lower(), text
    assert '"anzahl": 0' not in text and '"anzahl":0' not in text, text
    assert "nächster schritt" in text.lower() or "naechster_schritt" in text.lower(), text


@pytest.mark.parametrize(
    "args,erlaubt",
    [
        (
            ["spiele", "ASV Heilbronn", "--richtung", "quer"],
            ("kommend", "vergangen"),
        ),
        (
            ["mannschaften", "ASV Heilbronn", "--typ", "quer"],
            ("herren", "frauen", "jugend", "alle"),
        ),
        (
            ["spiele", "ASV Heilbronn", "--ab", "2026-99-99"],
            ("JJJJ-MM-TT",),
        ),
        (
            ["spiele", "ASV Heilbronn", "--limit", "0"],
            ("1",),
        ),
        (
            ["suche", "Heilbronn", "--limit", "0"],
            ("1",),
        ),
    ],
)
def test_ungueltiger_filterwert_ist_exit_2(args, erlaubt, ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool([*args, "--json"], env)
    _assert_no_traceback(result)
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode == 2, text
    for value in erlaubt:
        assert value in text, f"{value!r} fehlt in nächstem Schritt:\n{text}"
    assert '"anzahl": 0' not in text and '"anzahl":0' not in text, text
    try:
        data = json.loads(result.stdout)
    except (ValueError, json.JSONDecodeError):
        data = None
    if isinstance(data, dict):
        assert data.get("anzahl") != 0, text
