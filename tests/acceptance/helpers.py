"""Helfer für die Akzeptanztests von fussball-cli."""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
from pathlib import Path
from typing import Iterator, Sequence

REPO = Path(__file__).resolve().parents[2]
SCRATCH_TMP = REPO / "scratch" / "tmp"
HARNESS = REPO / "tests" / "harness"
ACCEPTANCE_FIXTURES = REPO / "tests" / "fixtures" / "acceptance"
UX_FIXTURES = REPO / "tests" / "fixtures" / "ux"
UX_MD = REPO / "docs" / "UX.md"

if str(HARNESS) not in sys.path:
    sys.path.insert(0, str(HARNESS))

from fake_server import FakeServer  # noqa: E402
from ux_session import PtySession, strip_ansi  # noqa: E402
from ux_spec import Route, UxSpec, parse  # noqa: E402


def load_ux_spec() -> UxSpec:
    spec = parse(UX_MD)
    assert not spec.errors, spec.errors
    return spec


def tool_env(
    base_url: str, workspace: Path, extra: dict[str, str] | None = None
) -> dict[str, str]:
    home = workspace / "home"
    xdg = workspace / "xdg"
    config_dir = workspace / "config"
    for directory in (home, xdg, config_dir, workspace / "tmp"):
        directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    pythonpath = os.pathsep.join(
        [str(HARNESS), str(REPO / "src"), str(REPO), env.get("PYTHONPATH", "")]
    ).strip(os.pathsep)
    env.update(
        {
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(xdg),
            "FUSSBALL_CONFIG_DIR": str(config_dir),
            "FUSSBALL_BASE_URL": base_url,
            "FUSSBALL_HEUTE": "2026-12-18",
            "TMPDIR": str(workspace / "tmp"),
            "PYTHONPATH": pythonpath,
            "PYTHONDONTWRITEBYTECODE": "1",
            "ACCEPTANCE_SANDBOX": "1",
            "ACCEPTANCE_NET_LOG": str(workspace / "net.log"),
        }
    )
    if extra:
        env.update(extra)
    return env


def run_tool(
    args: Sequence[str], env: dict[str, str], timeout: int = 20
) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "fussball", *args],
        env=env,
        cwd=str(REPO),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def run_tool_tty(
    args: Sequence[str], env: dict[str, str], timeout: int = 20
) -> tuple[int | None, str]:
    session = PtySession([sys.executable, "-m", "fussball", *args], env=env, cwd=REPO)
    try:
        code = session.wait_exit(timeout)
        transcript = strip_ansi(session.transcript)
    finally:
        session.close()
    return code, transcript


def route(
    path: str,
    *,
    response: str = "",
    status: int = 200,
    content_type: str = "text/html; charset=utf-8",
    query_contains: str | None = None,
) -> Route:
    return Route(
        method="GET",
        path=path,
        response=response,
        status=status,
        content_type=content_type,
        query_contains=query_contains,
    )


def spec_with(
    base: UxSpec,
    *,
    replace_paths: dict[str, Route] | None = None,
    extra_first: Sequence[Route] = (),
    extra_last: Sequence[Route] = (),
) -> UxSpec:
    """Kopie der UX-Spec mit zusätzlichen/ersetzten Routen für Fehler-/Grenzfälle."""
    replace_paths = replace_paths or {}
    kept = [r for r in base.routes if r.path not in replace_paths]
    routes = (
        list(extra_first)
        + list(replace_paths.values())
        + kept
        + list(extra_last)
    )
    return UxSpec(
        meta=dict(base.meta),
        sessions=list(base.sessions),
        routes=routes,
        formsteps=list(base.formsteps),
        errors=list(base.errors),
    )


@contextlib.contextmanager
def serve(spec: UxSpec) -> Iterator[FakeServer]:
    with FakeServer(spec, REPO) as server:
        yield server


def combined(result: subprocess.CompletedProcess) -> str:
    return f"{result.stdout}\n{result.stderr}"
