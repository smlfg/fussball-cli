"""Globale Option --json funktioniert vor und nach jedem Unterkommando (auch TTY)."""

from __future__ import annotations

import json

import pytest

from helpers import (
    load_ux_spec,
    run_tool,
    run_tool_tty,
    serve,
    tool_env,
)

JSON_CASES = [
    ("suche", ["suche", "ASV Heilbronn"]),
    ("mannschaften", ["mannschaften", "ASV Heilbronn"]),
    ("spiele", ["spiele", "ASV Heilbronn", "--limit", "1"]),
    ("tabelle", ["tabelle", "Aramäer Heilbronn"]),
    ("watch_list", ["watch", "list"]),
    ("watch_add", ["watch", "add", "ASV Heilbronn"]),
    ("watch_remove", ["watch", "remove", "ASV Heilbronn"]),
    ("watch_check", ["watch", "check"]),
    ("config_show", ["config", "show"]),
    ("config_set", ["config", "set", "--verein", "ASV Heilbronn"]),
    ("config_reset", ["config", "reset"]),
]


def _only_json_object(text: str) -> dict:
    cleaned = text.strip()
    assert cleaned.startswith("{"), f"kein JSON-Objekt: {text!r}"
    decoder = json.JSONDecoder()
    try:
        obj, end = decoder.raw_decode(cleaned)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"kein parsebares JSON-Objekt: {text!r} ({exc})") from exc
    assert cleaned[end:].strip() == "", f"mehr als ein Objekt/Text danach: {text!r}"
    assert isinstance(obj, dict), f"JSON ist kein Objekt: {obj!r}"
    return obj


@pytest.mark.parametrize("case_id,args", JSON_CASES)
def test_json_beide_positionen(case_id, args, ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        if case_id == "watch_check":
            add = run_tool(["watch", "add", "ASV Heilbronn"], env)
            assert add.returncode == 0, add.stderr
        for prefix, label in (
            (["--json"], "vor dem Unterkommando"),
            (None, "nach dem Unterkommando"),
        ):
            cmd = (prefix + args) if prefix else (args + ["--json"])
            result = run_tool(cmd, env)
            assert result.returncode == 0, (
                f"{case_id} ({label}): Exit {result.returncode}\n"
                f"{result.stdout}\n{result.stderr}"
            )
            assert "Traceback" not in result.stderr
            obj = _only_json_object(result.stdout)
            assert isinstance(obj, dict)
            if case_id.startswith("watch"):
                assert obj.get("befehl") == "watch"
            elif case_id.startswith("config"):
                assert obj.get("befehl") == "config"
            else:
                assert obj.get("befehl") == case_id


def test_json_im_tty_vor_und_nach_unterkommando(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        for cmd in (
            ["--json", "suche", "ASV Heilbronn"],
            ["suche", "ASV Heilbronn", "--json"],
            ["--json", "config", "show"],
            ["config", "show", "--json"],
        ):
            code, out = run_tool_tty(cmd, env)
            assert code == 0, f"{cmd}: Exit {code} (tty)\n{out}"
            obj = _only_json_object(out)
            assert isinstance(obj, dict)


def test_json_auch_bei_usage_fehler(ux_spec, workspace):
    with serve(ux_spec) as server:
        env = tool_env(server.base_url, workspace)
        for cmd in (["--json", "suche"], ["suche", "--json"]):
            result = run_tool(cmd, env)
            assert result.returncode == 2, (
                f"{cmd}: Exit {result.returncode}\n{result.stdout}\n{result.stderr}"
            )
            assert "Traceback" not in result.stderr
            obj = _only_json_object(result.stdout)
            assert isinstance(obj, dict)
