"""Namen statt IDs: Treffer, Mehrdeutigkeit, unbekannt und Fremdnamen."""

from __future__ import annotations

import json
from urllib.parse import quote

from helpers import (
    REPO,
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)

SUCHE_HEILBRONN_FIXTURE = "tests/fixtures/ux/suche_heilbronn.html"
SUCHE_KEINE_FIXTURE = "tests/fixtures/ux/suche_keine_treffer.html"
UNBEKANNT = "QqzzxxUnbekanntVerein987654"


def _search_path(term: str) -> str:
    return "/suche/-/text/" + quote(term, safe="")


def test_verein_per_menschlichem_namen_trotz_slug(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(["suche", "ASV Heilbronn", "--json"], env)
        mannschaften = run_tool(["mannschaften", "ASV Heilbronn", "--json"], env)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["vereine"][0]["name"] == "ASV Heilbronn"
    assert mannschaften.returncode == 0, mannschaften.stderr
    teams = json.loads(mannschaften.stdout)
    assert teams["verein"] == "ASV Heilbronn"
    assert any(team["name"].startswith("Herren - ") for team in teams["mannschaften"])


def test_umlaut_name_wird_als_menschlicher_name_gefunden(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(["suche", "Aramäer Heilbronn", "--json"], env)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["vereine"][0]["name"] == "Aramäer Heilbronn"


def test_mehrdeutiger_name_ohne_tty_ist_exit_2_mit_kandidaten(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(["mannschaften", "Heilbronn", "--json"], env)
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode == 2, text
    assert "ASV Heilbronn" in text, text
    assert "Aramäer Heilbronn" in text, text
    assert "Traceback" not in text, text


def test_unbekannter_name_ist_exit_1_mit_naechstem_schritt(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        extra_last=[
            route(_search_path(UNBEKANNT), response=SUCHE_KEINE_FIXTURE),
        ],
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(["mannschaften", UNBEKANNT, "--json"], env)
    text = f"{result.stdout}\n{result.stderr}"
    lower = text.lower()
    assert result.returncode == 1, text
    assert "nicht gefunden" in lower, text
    assert "nächster schritt" in lower or "naechster_schritt" in lower, text
    assert "Traceback" not in text, text


def test_aehnlicher_fremdname_kein_treffer_und_nie_vor_passen(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        extra_last=[
            route(_search_path("ASV"), response=SUCHE_HEILBRONN_FIXTURE),
            route(
                _search_path("FSV Heilbronn"),
                response=SUCHE_HEILBRONN_FIXTURE,
            ),
        ],
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        asv = run_tool(["suche", "ASV", "--json"], env)
        fsv = run_tool(["suche", "FSV Heilbronn", "--json"], env)
    assert asv.returncode == 0, asv.stderr
    data = json.loads(asv.stdout)
    names = [verein["name"] for verein in data["vereine"]]
    assert names[0] == "ASV Heilbronn", names
    assert all("FSV" not in name and "TSV" not in name for name in names), names
    assert "FSV Heilbronn" not in names, names

    assert fsv.returncode == 0, fsv.stderr
    fsv_names = [verein["name"] for verein in json.loads(fsv.stdout)["vereine"]]
    assert fsv_names and fsv_names[0] == "FSV Heilbronn", fsv_names
    assert "ASV Heilbronn" not in fsv_names, fsv_names


def test_ux_und_readme_zeigen_namen_statt_ids():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    ux = (REPO / "docs" / "UX.md").read_text(encoding="utf-8")
    for text in (readme, ux):
        assert "ASV Heilbronn" in text
        assert "00ES8GNAUG0000BKVV0AG08LVUPGND5I" not in text
