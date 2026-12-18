"""Akzeptanztests je ux-session aus docs/UX.md gegen den Fake-Server."""

from __future__ import annotations

from helpers import (
    load_ux_spec,
    run_tool_tty,
    serve,
    tool_env,
)

PUA_RANGE = [chr(code) for code in range(0xE650, 0xE700)]


def _assert_no_pua(text: str) -> None:
    found = [char for char in text if char in PUA_RANGE]
    assert not found, f"PUA-Zeichen in Ausgabe: {[hex(ord(c)) for c in found]}"


def test_session_installation_und_suche_heilbronn(ux_spec, workspace):
    assert ux_spec.meta["install"] == "pipx install git+https://github.com/smlfg/fussball-cli"
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(["suche", "Heilbronn", "--limit", "5"], env)
    assert code == 0, out
    for expected in (
        "1) Aramäer Heilbronn",
        "2) ASV Heilbronn",
        "3) DJK-SB Heilbronn",
        "4) FC International Heilbronn",
        "5) FC Kirchhausen",
    ):
        assert expected in out, out
    assert "6)" not in out
    _assert_no_pua(out)


def test_session_suche_asv_exakt(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(["suche", "ASV Heilbronn"], env)
    assert code == 0, out
    assert "1) ASV Heilbronn" in out
    _assert_no_pua(out)


def test_session_mannschaften_asv(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(["mannschaften", "ASV Heilbronn"], env)
    assert code == 0, out
    assert "Mannschaften von ASV Heilbronn:" in out
    for expected in (
        "1) Herren - ASV Heilbronn",
        "2) D-Junioren - ASV Heilbronn I",
        "3) D-Junioren - ASV Heilbronn",
    ):
        assert expected in out, out
    _assert_no_pua(out)


def test_session_kommende_spiele_asv(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(
            ["spiele", "ASV Heilbronn", "--limit", "5"], env
        )
    assert code == 0, out
    assert "Kommende Spiele von ASV Heilbronn:" in out
    assert (
        "1) 19.12.2026 09:11  ASV Heilbronn 1 - SV Heilbronn am Leinbach I  "
        "[E-Junioren | Hallen-Bezirksturnier]"
    ) in out, out
    for expected in (
        "2) 19.12.2026 09:44  FC Kirchhausen - ASV Heilbronn 1",
        "3) 19.12.2026 10:17  TSV Heinsheim - ASV Heilbronn 1",
        "4) 19.12.2026 10:39  ASV Heilbronn 1 - TG Offenau 1",
        "5) 20.12.2026 11:31  ASV Heilbronn 3 - SGM Dahenfeld / Oedheim III",
    ):
        assert expected in out, out
    assert "6)" not in out
    _assert_no_pua(out)


def test_session_vergangene_spiele_herren(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(
            [
                "spiele",
                "ASV Heilbronn",
                "--mannschaft",
                "Herren",
                "--vergangene",
                "--limit",
                "3",
            ],
            env,
        )
    assert code == 0, out
    assert "Vergangene Spiele von ASV Heilbronn (Herren):" in out
    for expected in (
        "1) 29.11.2026 12:30  ASV Heilbronn - NK Croatia Heilbronn  2:2  [Kreisliga B]",
        "2) 21.11.2026 14:30  FC Kirchhausen - ASV Heilbronn  2:3  [Kreisliga B]",
        "3) 15.11.2026 12:30  ASV Heilbronn - SGM MassenbachHausen / SV Schluchtern II  8:0  [Kreisliga B]",
    ):
        assert expected in out, out
    assert "4)" not in out
    _assert_no_pua(out)


def test_session_tabelle_aram(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        code, out = run_tool_tty(["tabelle", "Aramäer Heilbronn"], env)
    assert code == 0, out
    assert "Tabelle für Aramäer Heilbronn (Herren):" in out
    assert "Pl. | Mannschaft | Sp. | G | U | V | Tore | Diff. | Pkt." in out
    for expected in (
        "1. Aramäer Heilbronn | 15 | 12 | 0 | 3 | 65:21 | +44 | 36",
        "2. SGM Krumme Ebene am Neckar | 15 | 10 | 3 | 2 | 37:22 | +15 | 33",
        "3. TSV Botenheim | 15 | 9 | 2 | 4 | 44:38 | +6 | 29",
    ):
        assert expected in out, out
    _assert_no_pua(out)
