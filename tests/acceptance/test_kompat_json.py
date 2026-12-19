"""Live-Kompatibilität: JSON-Body mit Content-Type text/html."""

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
FONT_MATCHPLAN = "/export.fontface/-/format/ttf/id/toxpv10d/type/font"

PAGE1_FIXTURE = "tests/fixtures/acceptance/matchplan_seite1.json"
FONT_FIXTURE = "tests/fixtures/ux/font_4kl5xxrp.ttf"


def test_json_body_mit_text_html_content_type_wird_akzeptiert(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        extra_first=[
            route(
                MATCHPLAN_ASV_HERREN,
                response=PAGE1_FIXTURE,
                content_type="text/html; charset=utf-8",
            ),
            route(
                FONT_MATCHPLAN,
                response=FONT_FIXTURE,
                content_type="font/ttf",
            ),
        ],
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(
            ["spiele", "ASV Heilbronn", "--mannschaft", "Herren", "--limit", "1", "--json"],
            env,
        )
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode == 0, text
    assert "Traceback" not in text, text
    data = json.loads(result.stdout)
    assert data["anzahl"] == 1, text
    assert data["spiele"], text
