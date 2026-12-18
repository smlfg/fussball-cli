"""Clientseitige Filter vor --limit mit echten Folgeseiten (matchplan loadmore)."""

from __future__ import annotations

import json

from helpers import (
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)

ASV_CLUB_ID = "00ES8GNAUG0000BKVV0AG08LVUPGND5I"
ASV_TEAM_ID = "011MIA89E8000000VTVG0001VTR8C1K7"

MATCHPLAN_ASV_HERREN = (
    "/ajax.team.matchplan.loadmore/-/datum-bis/2027-06-30/"
    "datum-von/2026-12-18/id/" + ASV_CLUB_ID + "/match-type/-1/"
    "mime-type/JSON/mode/PAGE/show-venues/false/team-id/" + ASV_TEAM_ID
)
PAGE1_FIXTURE = "tests/fixtures/acceptance/matchplan_seite1.json"
PAGE2_FIXTURE = "tests/fixtures/acceptance/matchplan_seite2.json"
PUA_RANGE = [chr(code) for code in range(0xE650, 0xE700)]


def _filter_limit_spec(ux_spec):
    # Reihenfolge wichtig: query_contains-Route für Seite 2 ("offset=10") zuerst,
    # sonst würde die Route ohne query_contains auch die Folgeseite bedienen.
    extra_first = [
        route(
            MATCHPLAN_ASV_HERREN,
            response=PAGE2_FIXTURE,
            content_type="application/json; charset=utf-8",
            query_contains="offset=10",
        ),
        route(
            MATCHPLAN_ASV_HERREN,
            response=PAGE1_FIXTURE,
            content_type="application/json; charset=utf-8",
        ),
        route(
            "/export.fontface/-/format/ttf/id/toxpv10d/type/font",
            response="tests/fixtures/ux/font_4kl5xxrp.ttf",
            content_type="font/ttf",
        ),
        route(
            "/export.fontface/-/format/ttf/id/b98uz1j4/type/font",
            response="tests/fixtures/ux/font_4kl5xxrp.ttf",
            content_type="font/ttf",
        ),
    ]
    return spec_with(ux_spec, extra_first=extra_first)


def _run_spiele(ux_spec, workspace, extra_args):
    spec = _filter_limit_spec(ux_spec)
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(
            ["spiele", "ASV Heilbronn", "--mannschaft", "Herren", *extra_args, "--json"],
            env,
        )
        requested = [(rec.path, rec.query) for rec in server.requests]
    return result, requested


def _parse(result):
    assert result.returncode == 0, f"Exit {result.returncode}\n{result.stdout}\n{result.stderr}"
    assert "Traceback" not in result.stderr
    data = json.loads(result.stdout)
    assert isinstance(data, dict)
    assert data.get("befehl") == "spiele"
    return data


def test_filter_ab_vor_limit_laedt_seite2(ux_spec, workspace):
    result, requested = _run_spiele(
        ux_spec,
        workspace,
        ["--ab", "2027-05-01", "--limit", "3"],
    )
    data = _parse(result)
    assert data["filter"]["ab"] == "2027-05-01"
    assert data["anzahl"] == 3
    spiele = data["spiele"]
    assert len(spiele) == 3
    assert [game["datum"] for game in spiele] == [
        "2027-05-02",
        "2027-05-09",
        "2027-05-15",
    ]
    for game in spiele:
        assert game["datum"] >= "2027-05-01", f"Filter verletzt: {game}"
    assert any("offset=10" in query for _, query in requested), requested
    assert any(
        path == MATCHPLAN_ASV_HERREN and "offset=10" not in query
        for path, query in requested
    ), requested
    assert not [c for c in result.stdout if c in PUA_RANGE]


def test_filter_bis_vor_limit_laedt_seite2(ux_spec, workspace):
    result, requested = _run_spiele(
        ux_spec,
        workspace,
        ["--bis", "2027-05-20", "--limit", "12"],
    )
    data = _parse(result)
    assert data["filter"]["bis"] == "2027-05-20"
    spiele = data["spiele"]
    assert len(spiele) == 12
    assert data["anzahl"] == 12
    for game in spiele:
        assert game["datum"] <= "2027-05-20", f"Filter verletzt: {game}"
    assert any("offset=10" in query for _, query in requested), requested


def test_limit_ohne_filter_ueber_seitengroesse_laedt_seite2(ux_spec, workspace):
    result, requested = _run_spiele(ux_spec, workspace, ["--limit", "15"])
    data = _parse(result)
    spiele = data["spiele"]
    assert data["anzahl"] == 15
    assert len(spiele) == 15
    keys = [(g["datum"], g["uhrzeit"], g["heim"], g["gast"]) for g in spiele]
    assert len(set(keys)) == 15
    assert [g["datum"] for g in spiele] == sorted(g["datum"] for g in spiele)
    assert any("offset=10" in query for _, query in requested), requested
