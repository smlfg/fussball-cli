"""Live-Kompatibilität: Font-Endpoint ohne Content-Type-Header."""

from __future__ import annotations

import json

from helpers import (
    route,
    run_tool,
    serve,
    spec_with,
    tool_env,
)

FONT_PREV_ASV_HERREN = "/export.fontface/-/format/ttf/id/0osfvfac/type/font"
PUA_RANGE = [chr(code) for code in range(0xE650, 0xE700)]


def test_font_ohne_content_type_wird_akzeptiert(ux_spec, workspace):
    spec = spec_with(
        ux_spec,
        replace_paths={
            FONT_PREV_ASV_HERREN: route(
                FONT_PREV_ASV_HERREN,
                response="tests/fixtures/ux/font_0osfvfac.ttf",
                content_type="",
            )
        },
    )
    with serve(spec) as server:
        env = tool_env(server.base_url, workspace)
        result = run_tool(
            [
                "spiele",
                "ASV Heilbronn",
                "--mannschaft",
                "Herren",
                "--vergangene",
                "--limit",
                "1",
                "--json",
            ],
            env,
        )
    text = f"{result.stdout}\n{result.stderr}"
    assert result.returncode == 0, text
    assert "Traceback" not in text, text
    data = json.loads(result.stdout)
    assert data["anzahl"] == 1, text
    assert data["spiele"][0]["ergebnis"] == "2:2", text
    assert not [char for char in text if char in PUA_RANGE], text
