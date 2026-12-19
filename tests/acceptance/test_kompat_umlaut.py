"""Live-Kompatibilität: Umlaut-Transliteration ae/oe/ue/ss."""

from __future__ import annotations

import json
from urllib.parse import quote

from helpers import (
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)


def test_umlaut_transliteration_ae_findet_verein(ux_spec, workspace):
    original = "/suche/-/text/" + quote("Aramaeer Heilbronn", safe="")
    spec = spec_with(
        ux_spec,
        extra_first=[
            route(original, response="tests/fixtures/ux/suche_keine_treffer.html"),
        ],
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        suche = run_tool(["suche", "Aramaeer Heilbronn", "--json"], env)
        mannschaften = run_tool(
            ["mannschaften", "Aramaeer Heilbronn", "--json"], env
        )
    suche_text = f"{suche.stdout}\n{suche.stderr}"
    assert suche.returncode == 0, suche_text
    assert "Traceback" not in suche_text, suche_text
    data = json.loads(suche.stdout)
    assert data["anzahl"] >= 1, suche_text
    assert data["vereine"][0]["name"] == "Aramäer Heilbronn", suche_text

    teams_text = f"{mannschaften.stdout}\n{mannschaften.stderr}"
    assert mannschaften.returncode == 0, teams_text
    assert "Traceback" not in teams_text, teams_text
    teams = json.loads(mannschaften.stdout)
    assert teams["verein"] == "Aramäer Heilbronn", teams_text
    assert teams["anzahl"] >= 1, teams_text
